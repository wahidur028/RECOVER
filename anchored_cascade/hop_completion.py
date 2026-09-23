"""Local hop completion: find the missing evidence document inside the already-retrieved pool.

Anchored and monotone: the incumbent documents are never removed. Candidates are the pool
documents not in the incumbent set. They are ranked by a cross-encoder conditioned on the
question AND the incumbent evidence, with title-linked documents (whose title is mentioned
in the incumbent text) ranked first. No retrieval call and no LLM call is made.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any


def tnorm(t: Any) -> str:
    t = str(t or "").lower()
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


@dataclass
class HopResult:
    added: list = field(default_factory=list)          # EvidenceItems added
    ranked_ids: list = field(default_factory=list)     # pool doc ids in final rank order
    linked_ids: list = field(default_factory=list)
    cross_encoder_pairs: int = 0
    latency_ms: float = 0.0
    query: str = ""


class LocalHopCompleter:
    def __init__(self, reranker: Any, snippet_chars: int = 220, link_first: bool = True):
        self.reranker = reranker
        self.snippet_chars = int(snippet_chars)
        self.link_first = bool(link_first)

    def build_query(self, question: str, incumbents: list) -> str:
        snippet = " ".join(f"{d.source_doc_id}: {str(d.text)[: self.snippet_chars]}" for d in incumbents)
        return f"{question}\nAlready known: {snippet}"

    def complete(self, question: str, incumbents: list, pool: list, k_add: int) -> HopResult:
        t0 = time.perf_counter()
        inc_ids = {tnorm(d.source_doc_id) for d in incumbents}
        candidates = [d for d in pool if tnorm(d.source_doc_id) not in inc_ids]
        res = HopResult(query=self.build_query(question, incumbents))
        if not candidates or k_add <= 0:
            res.latency_ms = (time.perf_counter() - t0) * 1000.0
            return res
        inc_text = tnorm(" ".join(str(d.text) for d in incumbents))
        linked = {tnorm(d.source_doc_id) for d in candidates
                  if tnorm(d.source_doc_id) and tnorm(d.source_doc_id) in inc_text}
        scores = self.reranker.score(res.query, candidates)
        res.cross_encoder_pairs = len(candidates)
        order = [d for _, d in sorted(zip(scores, candidates), key=lambda x: -x[0])]
        if self.link_first and linked:
            order = [d for d in order if tnorm(d.source_doc_id) in linked] + \
                    [d for d in order if tnorm(d.source_doc_id) not in linked]
        res.ranked_ids = [str(d.source_doc_id) for d in order]
        res.linked_ids = sorted(linked)
        res.added = order[:k_add]
        res.latency_ms = (time.perf_counter() - t0) * 1000.0
        return res
