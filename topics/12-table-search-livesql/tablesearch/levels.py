"""The three paid levels. Only the search changes; the re-ranker is topic 06's level 3, word for word.

6  embedding top 30 -> LLM picks 7
7  hybrid (BM25 + embedding, RRF) top 20 -> LLM picks 7
8  hybrid top 30 -> LLM picks 7

Answers keep topic 06's shape. The key "top20" holds the shortlist actually shown (30 at levels 6 and 8), so topic
06's scorer works unchanged; its "ceiling" is then the ceiling of the list shown.
"""

from __future__ import annotations

from dataclasses import dataclass

from shared.llm import Tracker, llm_call
from tablefind.levels import RERANK_MAX_TOKENS
from tablefind.rerank import SYSTEM, fill, parse_picks, rerank_prompt
from tablesearch.hybrid import Index, ranking

LEVELS = ("6", "7", "8")
SPEC = {"6": ("embedding", 30), "7": ("hybrid", 20), "8": ("hybrid", 30)}  # (search, list size shown to the LLM)


@dataclass
class Ctx:
    index: Index
    embedder: object  # .embed(texts) -> vectors
    model: str
    tracker: Tracker


def run_level(level: str, q, ctx: Ctx) -> dict:
    method, n = SPEC[level]
    qvec = ctx.embedder.embed([q.text])[0]
    shortlist = ranking(ctx.index, q.text, qvec, method)[:n]
    cards = [ctx.index.cards[i] for i in shortlist]
    text = llm_call(rerank_prompt(q.text, cards), cached_system=SYSTEM, label=f"l{level}:{q.qid}",
                    model=ctx.model, tracker=ctx.tracker, max_tokens=RERANK_MAX_TOKENS)
    p = parse_picks(text, shortlist, dbs=ctx.index.dbs)
    if p.status != "ok":
        return {"picks": [], "top20": shortlist, "made_up": p.made_up, "filled": 0, "status": p.status}
    picks, filled = fill(p.ids, shortlist)
    return {"picks": picks, "top20": shortlist, "made_up": p.made_up, "filled": filled, "status": "ok"}
