"""Free: for each search and list size, the share of questions whose every needed table is in the top N.
No LLM. Embeddings come from topic 06's cache (cache_only), so this never spends money."""

from __future__ import annotations

from tablesearch.hybrid import METHODS, Index, ranking


def ceilings(index: Index, questions, qvecs, key: dict[str, set[str]], sizes=(20, 30, 40)) -> dict[str, dict[int, float]]:
    out = {}
    for method in METHODS:
        ranks = [ranking(index, q.text, v, method) for q, v in zip(questions, qvecs)]
        out[method] = {n: sum(key[q.qid] <= set(r[:n]) for q, r in zip(questions, ranks)) / len(questions) for n in sizes}
    return out
