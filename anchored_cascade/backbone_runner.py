"""Run the frozen backbone on a cohort and emit its predictions plus the trigger manifest.

Backbone = BGE-M3 hybrid retrieval -> bge-reranker-v2-m3 -> AnswerAgent, exactly the archived
`run_rerank_baseline(pipeline, question, "hybrid_rerank")` path. Nothing else runs here.

Two outputs:
  backbone_rows.jsonl    one row per question: answer, selected + pool doc ids, calls, latency
  trigger_manifest.jsonl the NOT_FOUND subset, in the schema cascade_runner.py consumes

Gold is never loaded. Resumable: rows already present are skipped.
"""
from __future__ import annotations

import argparse
import contextlib
import inspect
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any, Iterator


class Counters:
    def __init__(self) -> None:
        self.retrieval_calls = 0
        self.generation_calls = 0


@contextlib.contextmanager
def instrument_search(pipeline: Any, counter: Counters) -> Iterator[None]:
    patched, seen = [], set()
    for name in ("sparse", "semantic"):
        backend = getattr(pipeline, name, None)
        if backend is None or id(backend) in seen or not hasattr(backend, "search"):
            continue
        seen.add(id(backend))
        original = backend.search

        def counted(*a: Any, _original=original, **k: Any):
            counter.retrieval_calls += 1
            return _original(*a, **k)
        backend.search = counted
        patched.append((backend, original))
    try:
        yield
    finally:
        for backend, original in patched:
            backend.search = original


@contextlib.contextmanager
def instrument_generation(counter: Counters) -> Iterator[None]:
    try:
        from cessa_phase1.llm.ollama_client import OllamaClient
    except Exception:
        yield
        return
    original = OllamaClient.generate

    def counted(self: Any, *a: Any, **k: Any):
        counter.generation_calls += 1
        return original(self, *a, **k)
    OllamaClient.generate = counted
    try:
        yield
    finally:
        OllamaClient.generate = original


def add_if_supported(cls: Any, values: dict) -> Any:
    params = inspect.signature(cls).parameters
    return cls(**{k: v for k, v in values.items() if k in params})


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument("--dataset-file", action="append", default=[], help="DATASET=PATH")
    p.add_argument("--source", default="untouched_test", help="label written into the trigger manifest")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--dense-model-name", default="models/hf/bge-m3-safetensors-complete")
    p.add_argument("--dense-device", default="cuda")
    p.add_argument("--dense-batch-size", type=int, default=64)
    p.add_argument("--reranker-model", default="models/hf/bge-reranker-v2-m3-complete")
    p.add_argument("--reranker-device", default=None)
    p.add_argument("--rerank-candidate-top-k", type=int, default=20)
    p.add_argument("--reranker-batch-size", type=int, default=8)
    p.add_argument("--reranker-max-length", type=int, default=512)
    p.add_argument("--hybrid-alpha", type=float, default=0.5)
    p.add_argument("--max-evidence", type=int, default=4)
    p.add_argument("--ollama-model", default="gemma4:latest")
    p.add_argument("--ollama-base-url", default="http://localhost:11434")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root))
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows_path = out / "backbone_rows.jsonl"
    manifest_path = out / "trigger_manifest.jsonl"
    status_path = out / "status.txt"
    try:
        from cessa_phase1.agents.answer_agent import AnswerAgent
        from cessa_phase1.config import PipelineConfig, RuntimeConfig
        from cessa_phase1.evaluation.benchmark_loader import load_benchmark
        from cessa_phase1.orchestration.pipeline import CESSAPipeline
        try:
            from cessa_phase1.evaluation.direct_and_rerank_baselines import run_rerank_baseline
        except ImportError:
            from cessa_phase1.evaluation.evaluator import _run_rerank_baseline as run_rerank_baseline

        dataset_files = {}
        for v in args.dataset_file:
            name, path = v.split("=", 1)
            p = Path(path)
            dataset_files[name.strip().lower()] = p if p.is_absolute() else root / p
        if not dataset_files:
            raise ValueError("at least one --dataset-file is required")

        runtime = add_if_supported(RuntimeConfig, {
            "verbose": False, "seed": int(args.seed), "use_ollama": True, "use_llm_repair": False,
            "ollama_model": args.ollama_model, "ollama_base_url": args.ollama_base_url,
            "dense_model_name": args.dense_model_name, "dense_device": args.dense_device,
            "dense_batch_size": int(args.dense_batch_size), "dense_normalize_embeddings": True,
            "dense_fallback_to_tfidf": False,
        })
        for k, v in {"reranker_model_name": args.reranker_model,
                     "rerank_candidate_top_k": int(args.rerank_candidate_top_k),
                     "baseline_candidate_top_k": int(args.rerank_candidate_top_k),
                     "hybrid_alpha": float(args.hybrid_alpha),
                     "reranker_batch_size": int(args.reranker_batch_size),
                     "reranker_max_length": int(args.reranker_max_length),
                     "reranker_device": args.reranker_device or args.dense_device}.items():
            setattr(runtime, k, v)
        pipeline_cfg = add_if_supported(PipelineConfig, {
            "enable_theme": False, "enable_episode": False, "max_evidence": int(args.max_evidence)})

        existing = set()
        if rows_path.exists():
            for l in rows_path.open(encoding="utf-8"):
                if l.strip():
                    r = json.loads(l)
                    existing.add((r["dataset"], r["example_id"]))

        (out / "run_manifest.json").write_text(json.dumps({
            "schema_version": "recover.backbone_run_manifest.v1",
            "role": "frozen backbone: BGE-M3 hybrid retrieval -> cross-encoder rerank -> AnswerAgent",
            "root": str(root), "dataset_files": {k: str(v) for k, v in dataset_files.items()},
            "seed": args.seed, "max_evidence": args.max_evidence,
            "dense_model_name": args.dense_model_name, "reranker_model": args.reranker_model,
            "rerank_candidate_top_k": args.rerank_candidate_top_k, "ollama_model": args.ollama_model,
            "gold_used": False, "python": sys.version, "platform": platform.platform(),
        }, indent=2, sort_keys=True), encoding="utf-8")

        def is_nf(v): return str(v or "").strip().upper() == "NOT_FOUND"

        total = processed = triggered = 0
        for dataset, path in sorted(dataset_files.items()):
            limit = None if args.limit <= 0 else int(args.limit)
            examples = load_benchmark(dataset, path, limit=limit, seed=args.seed, shuffle=False)
            total += len(examples)
            for ex in examples:
                key = (dataset, str(ex.example_id))
                if key in existing:
                    continue
                pipeline = CESSAPipeline(**{k: v for k, v in {
                    "corpus": ex.context_docs, "verbose": False,
                    "memory_dir": str(out / "memory" / dataset),
                    "enable_theme": False, "enable_episode": False, "use_ollama": True,
                    "pipeline_settings": pipeline_cfg, "runtime_settings": runtime,
                    "retrieval_mode": "hybrid_rerank", "support_extractor_type": "heuristic",
                }.items() if k in inspect.signature(CESSAPipeline.__init__).parameters})
                agent = add_if_supported(AnswerAgent, {
                    "verbose": False, "use_ollama": True,
                    "model": args.ollama_model, "base_url": args.ollama_base_url})

                c = Counters()
                t0 = time.perf_counter()
                with instrument_search(pipeline, c), instrument_generation(c):
                    ctx, state = run_rerank_baseline(pipeline, str(ex.question), "hybrid_rerank")
                    result = agent.answer(ctx, state)
                latency = (time.perf_counter() - t0) * 1000.0
                answer = str(getattr(result, "answer", "NOT_FOUND") or "NOT_FOUND").strip()
                selected = [str(getattr(i, "source_doc_id", "") or getattr(i, "evidence_id", ""))
                            for i in (getattr(state, "selected", []) or [])]
                sig = getattr(ctx, "query_signature", {}) or {}

                row = {"schema_version": "recover.backbone_row.v1", "dataset": dataset,
                       "example_id": str(ex.example_id), "question": str(ex.question),
                       "predicted_answer": answer, "triggered": is_nf(answer),
                       "selected_doc_ids": selected,
                       "pool_doc_ids": [str(d.source_doc_id) for d in ex.context_docs],
                       "pool_size": len(ex.context_docs),
                       "answer_type": sig.get("answer_type", "fact"),
                       "question_family": sig.get("question_family", "unknown"),
                       "retrieval_calls": c.retrieval_calls, "generation_calls": c.generation_calls,
                       "latency_ms": latency,
                       "answer_method": str(getattr(result, "method", "")),
                       "answer_reason": str(getattr(result, "reasoning", ""))[:300]}
                with rows_path.open("a", encoding="utf-8") as h:
                    h.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
                existing.add(key)
                processed += 1
                triggered += int(row["triggered"])
                if processed % 25 == 0 or row["triggered"]:
                    print(f"PROGRESS {dataset} {ex.example_id} processed={processed} "
                          f"triggered={triggered} nf={int(row['triggered'])}", flush=True)
                (out / "progress.json").write_text(json.dumps(
                    {"processed": processed, "rows": len(existing), "triggered": triggered,
                     "total_expected": total}, indent=2), encoding="utf-8")

        # rebuild the trigger manifest from every row on disk
        all_rows = [json.loads(l) for l in rows_path.open(encoding="utf-8") if l.strip()]
        with manifest_path.open("w", encoding="utf-8") as h:
            for r in all_rows:
                if not r["triggered"]:
                    continue
                h.write(json.dumps({
                    "source": args.source, "dataset": r["dataset"], "example_id": r["example_id"],
                    "question": r["question"], "incumbent_doc_ids": r["selected_doc_ids"],
                    "backbone_answer": r["predicted_answer"], "comparator": {},
                }, ensure_ascii=False, sort_keys=True) + "\n")

        n_trig = sum(1 for r in all_rows if r["triggered"])
        complete = len(all_rows) == total
        status = ("STATUS=PASS\nDECISION=BACKBONE_RUN_COMPLETE\n" if complete
                  else "STATUS=INCOMPLETE\nDECISION=RESUME_REQUIRED\n")
        status += (f"QUESTIONS={total}\nROWS={len(all_rows)}\nTRIGGERS={n_trig}\n"
                   f"TRIGGER_RATE={n_trig / max(1, len(all_rows)):.4f}\nGOLD_USED=NEVER\n")
        status_path.write_text(status, encoding="utf-8")
        print(status.strip())
        print(f"TRIGGER_MANIFEST={manifest_path}")
        return 0 if complete else 3
    except Exception as exc:
        status_path.write_text(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}\n", encoding="utf-8")
        import traceback
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
