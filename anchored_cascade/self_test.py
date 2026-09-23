"""Dependency-free tests for the Anchored Recovery Cascade package (no models, no network)."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hop_completion import LocalHopCompleter, tnorm  # noqa: E402
from reader import GroundedReader, question_options  # noqa: E402


@dataclass
class Doc:
    source_doc_id: str
    text: str


class FakeReranker:
    def __init__(self, scores):
        self.scores = scores
    def score(self, query, docs):
        return [self.scores.get(d.source_doc_id, 0.0) for d in docs]


class FakeClient:
    def __init__(self, outputs):
        self.outputs = list(outputs); self.calls = 0
    def generate(self, prompt, system="", seed=42):
        self.calls += 1
        return self.outputs.pop(0)


class FakeLegacy:
    def _clean_answer(self, a):
        a = str(a or "").strip().strip('"')
        return "NOT_FOUND" if not a or a.lower().startswith("not_found") else a
    def _canonicalize_answer_for_em(self, a, q, t):
        return a.strip(" .")


def test_question_options():
    assert question_options("Which film has the director born first, Once A Gentleman or The Girl In White?") == ["Once A Gentleman", "The Girl In White"]
    assert question_options("Who is the mother of the director of film X?") == []


def test_hop_completion_monotone_and_link_first():
    inc = [Doc("Film A", "Film A is a 1930 film directed by James Cruze."), Doc("Film B", "Film B was directed by John Sturges.")]
    pool = inc + [Doc("James Cruze", "James Cruze (1884-1942) was an American director."), Doc("Zebra", "unrelated"), Doc("John Sturges", "John Sturges (1910-1992)")]
    hc = LocalHopCompleter(FakeReranker({"Zebra": 9.0, "James Cruze": 1.0, "John Sturges": 2.0}), link_first=True)
    r = hc.complete("Which film has the director born first, Film A or Film B?", inc, pool, k_add=2)
    assert [d.source_doc_id for d in r.added] == ["John Sturges", "James Cruze"], r.added   # linked docs first despite Zebra's score
    assert r.cross_encoder_pairs == 3 and not any(d.source_doc_id in {"Film A", "Film B"} for d in r.added)
    r2 = LocalHopCompleter(FakeReranker({"Zebra": 9.0}), link_first=False).complete("q", inc, pool, 1)
    assert r2.added[0].source_doc_id == "Zebra"


def test_reader_grounding_and_retry():
    docs = [Doc("Ernest I", "Ernest I, Prince of Anhalt-Dessau (died Dessau, 12 June 1516), was a German prince.")]
    rd = GroundedReader(FakeClient(["Support: Ernest I, Prince of Anhalt-Dessau (died Dessau, 12 June 1516)\nAnswer: 12 June 1516"]), FakeLegacy())
    r = rd.read("When did John's father die?", docs, "time", "when")
    assert r.answer == "12 June 1516" and r.grounded and r.quote_found and r.generation_calls == 1
    rd = GroundedReader(FakeClient(["Support: none\nAnswer: 1999"]), FakeLegacy())
    r = rd.read("When?", docs, "time", "when")
    assert r.answer == "NOT_FOUND" and r.reason == "rejected_ungrounded" and r.notes["rejected_answer"] == "1999"
    rd = GroundedReader(FakeClient(["Support: NOT_FOUND\nAnswer: NOT_FOUND", "Support: x\nAnswer: 12 June 1516"]), FakeLegacy())
    r = rd.read("When?", docs, "time", "when")
    assert r.answer == "12 June 1516" and r.generation_calls == 2 and r.notes.get("recovered_by_retry")
    rd = GroundedReader(FakeClient(["Support: Film A directed by Cruze (1884). Film B by Sturges (1910).\nAnswer: film a"]), FakeLegacy())
    r = rd.read("Which film has the director born first, Film A or Film B?", [Doc("Film A", "Film A directed by Cruze (1884)."), Doc("Film B", "Film B by Sturges (1910).")], "title", "which")
    assert r.answer == "Film A"   # snapped to the named option
    rd = GroundedReader(FakeClient(["Support: s\nAnswer: 12 June 1516", "no"]), FakeLegacy(), verify=True)
    r = rd.read("When?", docs, "time", "when")
    assert r.answer == "NOT_FOUND" and r.reason == "rejected_by_verifier" and r.generation_calls == 2


def test_tnorm():
    assert tnorm("Occhio, Malocchio!") == "occhio malocchio"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print(f"{name}=PASS")
    print("SELF_TEST=PASS")
