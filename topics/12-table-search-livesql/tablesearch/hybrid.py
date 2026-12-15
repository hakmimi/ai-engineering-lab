"""Search over topic 06's description cards: embedding, BM25, and both fused (reciprocal rank fusion).

RRF_K = 60 is the usual default (Cormack et al., 2009). It is fixed before any run and never tuned.
"""

from __future__ import annotations

from dataclasses import dataclass

from tablefind.cards import card
from tablefind.embed import cosine_top_k, normalize
from tablefind.search import BM25, tokens, top_k

RRF_K = 60
METHODS = ("embedding", "bm25", "hybrid")


def rrf(rankings: list[list[str]], k: int = RRF_K) -> list[str]:
    """Sum of 1 / (k + rank) over the rankings that list an id (rank from 1). Highest first; ties by id."""
    score: dict[str, float] = {}
    for ranked in rankings:
        for r, i in enumerate(ranked, 1):
            score[i] = score.get(i, 0.0) + 1.0 / (k + r)
    return sorted(score, key=lambda i: (-score[i], i))


@dataclass
class Index:
    ids: list[str]
    cards: dict[str, str]
    bm25: BM25
    vecs: list[list[float]]
    dbs: set[str]


def build_index(tables, embedder) -> Index:
    """Description cards for every table; BM25 on their words; their normalized embeddings (from the embedder)."""
    ids = [t.id for t in tables]
    rich = [card(t, with_desc=True) for t in tables]
    vecs = [normalize(v) for v in embedder.embed(rich)]
    return Index(ids, dict(zip(ids, rich)), BM25([tokens(c) for c in rich]), vecs, {t.db for t in tables})


def ranking(index: Index, qtext: str, qvec: list[float], method: str) -> list[str]:
    """The full ranking of every table for one question."""
    n = len(index.ids)
    emb = lambda: cosine_top_k(qvec, index.vecs, index.ids, n, normalized=True)  # noqa: E731
    bm = lambda: top_k(index.bm25.scores(tokens(qtext)), index.ids, n)  # noqa: E731
    if method == "embedding":
        return emb()
    if method == "bm25":
        return bm()
    if method == "hybrid":
        return rrf([bm(), emb()])
    raise ValueError(f"unknown method {method!r}")
