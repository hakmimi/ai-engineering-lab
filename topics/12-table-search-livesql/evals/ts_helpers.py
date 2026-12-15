"""Tiny tables and a fake embedder for topic 12's tests. No network."""

from __future__ import annotations

import hashlib

from tablefind.data import Column, Question, Table


def tables(n: int = 45) -> list[Table]:
    out = []
    for i in range(n):
        db = "alpha" if i % 2 == 0 else "beta"
        name = f"t{i:02d}"
        cols = (Column(f"c{i}", "text", f"TEXT. Column about topic {i % 7}."),)
        out.append(Table(f"{db}.{name}", db, name, cols))
    return out


class FakeEmbedder:
    """Deterministic 8-number vectors from a hash of the text; raises on a text listed in `missing`."""

    def __init__(self, missing=()):
        self.cost_usd, self.missing, self.seen = 0.0, set(missing), []

    def embed(self, texts):
        out = []
        for t in texts:
            if t in self.missing:
                raise RuntimeError("1 texts not in the cache; cache_only never calls the API")
            self.seen.append(t)
            h = hashlib.sha256(t.encode("utf-8")).digest()
            out.append([b / 255 - 0.5 for b in h[:8]])
        return out


def question(qid: str, text: str) -> Question:
    return Question(qid, text)
