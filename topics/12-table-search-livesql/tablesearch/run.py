r"""Run one paid level over one set and save a run file (topic 06's shape, so its scorer and report helpers work).

From the repo root (PowerShell):
    $env:PYTHONPATH = ".;topics/06-text-to-sql-table-retrieval;topics/12-table-search-livesql"
    .venv\Scripts\python -m tablesearch.run --level 6 --set main --dry-run
    .venv\Scripts\python -m tablesearch.run --level 6 --set main --limit 5 --repeats 3 --yes     # smoke run (3 repeats: the cache is measured too)
    .venv\Scripts\python -m tablesearch.run --level 6 --set main --yes                           # 3 repeats
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from shared.llm import PRICES, Tracker, cost_usd, load_env, require_api_key
from shared.runs import DEFAULT_CEILING_USD, over_ceiling, save_run, spent_so_far
from tablefind.cards import card
from tablefind.data import SETS, load_key, load_questions, load_tables
from tablefind.embed import EMBED_MODEL, EMBED_USD_PER_M
from tablefind.levels import RERANK_MAX_TOKENS
from tablefind.rerank import SYSTEM
from tablefind.run import make_embedder, rerank_model
from tablefind.score import score
from tablesearch.hybrid import build_index
from tablesearch.levels import LEVELS, SPEC, Ctx, run_level
from tablesearch.paths import RUNS_DIR


def estimate_cost_usd(level: str, questions, tables, model: str, repeats: int) -> float:
    """Upper side, topic 06's formula: characters / 4 as tokens, output at the max_tokens cap, no cache discount,
    every card and question embedded as a miss (in practice all are in topic 06's cache)."""
    n = SPEC[level][1]
    cards = [card(t, with_desc=True) for t in tables]
    total = (sum(len(c) for c in cards) + sum(len(q.text) for q in questions)) / 4 * EMBED_USD_PER_M / 1_000_000
    avg_card, p = sum(len(c) for c in cards) / len(cards), PRICES[model]
    for q in questions:
        tokens_in = (len(SYSTEM) + len(q.text) + n * avg_card) / 4
        total += repeats * (tokens_in * p["input"] + RERANK_MAX_TOKENS * p["output"]) / 1_000_000
    return total


SMOKE_MARGIN = 1.5  # as topic 09: the smoke run's cost per question and repeat, plus half again


def measured_estimate(level: str, n_items: int, repeats: int, runs_dir: Path) -> float | None:
    """From the newest complete smoke run (limit set, not partial) of this level: cost per answered question and
    repeat (API failures cost nothing, so they are left out) x n x repeats x margin.
    Run the smoke run with --repeats 3, so the provider's prompt cache on repeats 2-3 is in the measurement."""
    best = None
    for path in runs_dir.rglob(f"level-{level}-*.json") if runs_dir.exists() else []:
        r = json.loads(path.read_text(encoding="utf-8"))
        if r.get("limit") is not None and not r.get("partial") and (best is None or path.name > best[0]):
            best = (path.name, r)
    if best is None:
        return None
    answered = sum(a["status"] != "failed" for rep in best[1]["repeats"] for a in rep["answers"].values())
    return best[1]["cost_usd"] / answered * n_items * repeats * SMOKE_MARGIN if answered else None


def _failed(error: str) -> dict:
    return {"picks": [], "top20": None, "made_up": [], "filled": 0, "status": "failed", "error": error}


def _run_repeat(level: str, questions, ctx: Ctx, budget_left: float, workers: int) -> tuple[dict, bool]:
    lock, stopped, spent = threading.Lock(), threading.Event(), [0.0]
    out: dict[str, dict] = {}

    def one(q) -> None:
        with lock:
            if spent[0] >= budget_left:
                stopped.set()
                return
        qctx = Ctx(ctx.index, ctx.embedder, ctx.model, Tracker())
        start = time.perf_counter()
        try:
            ans = run_level(level, q, qctx)
        except Exception as exc:  # the SDK already retried: an outage, not a re-ranker mistake
            ans = _failed(f"{type(exc).__name__}: {exc}"[:300])
        cost = sum(cost_usd(r) for r in qctx.tracker.records)
        with lock:
            spent[0] += cost
            out[q.qid] = {"answer": ans, "seconds": time.perf_counter() - start, "cost_usd": cost,
                          "calls": len(qctx.tracker.records), "llm_seconds": sum(r.seconds for r in qctx.tracker.records)}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, questions))
    return out, stopped.is_set()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run one table-search level over one set of questions.")
    ap.add_argument("--level", required=True, choices=LEVELS)
    ap.add_argument("--set", default="main", choices=SETS)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--limit", type=int, default=None, help="only the first N questions (smoke runs; the report ignores them)")
    ap.add_argument("--budget", type=float, default=1.0, help="stop starting new questions once this many USD are spent")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--runs-dir", type=Path, default=RUNS_DIR)
    a = ap.parse_args(argv)

    load_env()  # before rerank_model(): RERANK_MODEL may be set only in .env
    model = rerank_model()
    questions = load_questions(a.set)[: a.limit] if a.limit else load_questions(a.set)
    tables = load_tables()
    estimate, how = estimate_cost_usd(a.level, questions, tables, model, a.repeats), "upper side"
    measured = None if a.limit else measured_estimate(a.level, len(questions), a.repeats, a.runs_dir)
    if measured is not None:
        estimate, how = measured, f"measured in the smoke run, x{SMOKE_MARGIN}"
    spent = spent_so_far(a.runs_dir)
    method, n = SPEC[a.level]
    print(f"Level {a.level} ({method} top {n} -> {model} picks 7), {a.set} set: {len(questions)} questions x {a.repeats} "
          f"repeats. Estimated ${estimate:.3f} ({how}); spent so far ${spent:.3f} of ${DEFAULT_CEILING_USD:.0f}")
    if a.dry_run:
        return 0
    if estimate > a.budget:
        print(f"The estimate is over --budget ${a.budget:.2f}. Raise --budget or use --limit. Not running.")
        return 3
    if over_ceiling(spent, estimate, DEFAULT_CEILING_USD):
        print(f"That would pass the ${DEFAULT_CEILING_USD:.2f} topic ceiling. Not running.")
        return 2
    require_api_key("text-embedding")
    require_api_key(model)
    if not a.yes and input("Run? [y/N] ").strip().lower() != "y":
        return 1

    embedder = make_embedder()
    ctx = Ctx(build_index(tables, embedder), embedder, model, Tracker())
    embedder.embed([q.text for q in questions])  # before the threads: they then only read the cache
    total = embedder.cost_usd
    key = load_key(a.set)
    reps, partial = [], False
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    def save(is_partial: bool) -> Path:
        return save_run(a.runs_dir, a.set, a.level, {
            "model": model, "embed_model": EMBED_MODEL, "search": method, "shortlist": n, "limit": a.limit,
            "partial": is_partial, "n": len(questions), "cost_usd": total, "repeats": reps}, stamp=stamp)

    for i in range(a.repeats):
        if total >= a.budget:
            partial = True
            print(f"  Budget of ${a.budget:.2f} reached before repeat {i + 1}. The run is marked partial.")
            break
        res, stopped = _run_repeat(a.level, questions, ctx, a.budget - total, a.workers)
        total += sum(r["cost_usd"] for r in res.values())
        answers = {q: r["answer"] for q, r in res.items()}
        reps.append({
            "answers": answers,
            "seconds": {q: r["seconds"] for q, r in res.items()},
            "cost_usd": {q: r["cost_usd"] for q, r in res.items()},
            "calls": {q: r["calls"] for q, r in res.items()},
            "llm_seconds": {q: r["llm_seconds"] for q, r in res.items()},
            "errors": {q: r["answer"]["error"] for q, r in res.items() if r["answer"].get("error")},
        })
        s = score(answers, {q: key[q] for q in answers})
        print(f"  repeat {i + 1}: all found {s.all_found:.0%}, recall {s.recall:.0%}, ceiling of the {n} shown "
              f"{s.ceiling:.0%}, made up {s.made_up:.0%}, errors {s.errors}, API failures {s.failed}"
              if s.ceiling is not None else f"  repeat {i + 1}: API failures {s.failed}")
        save(True)  # after every repeat, so a crash never loses what was spent
        if stopped:
            partial = True
            print(f"  Budget of ${a.budget:.2f} reached: stopped. The run is marked partial.")
            break

    path = save(partial)
    print(f"Saved {path}. Spent ${total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
