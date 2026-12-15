"""Run one level over a set and save a run file (runs/<set>/level-<L>-<stamp>.json). Topic 09's runner, with
topic 11's levels and sets.

From the repo root (PowerShell):
    $env:PYTHONPATH = ".;topics/05-evaluator-optimizer-text-to-sql;topics/07-text-to-sql-where-it-breaks;topics/09-agentic-patterns-bird;topics/11-poka-yoke-agent-bird"
    .venv\\Scripts\\python -m pokayoke.run --level 5g --set new --dry-run
    .venv\\Scripts\\python -m pokayoke.run --level 5g --limit 5 --repeats 1 --yes     (smoke run, never reported)
    .venv\\Scripts\\python -m pokayoke.run --level 5g --yes --set new
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from agentflow import run as af
from agentflow.run import API_ERRORS, RUN_TIMEOUT_S, SKIPPED, SMOKE_MARGIN, Ledger, _empty, gold_rows, load_cards, measured_estimate
from pokayoke.data import SETS, load_set
from pokayoke.levels import LEVELS, Ctx, solve
from pokayoke.paths import RUNS_DIR
from pokayoke.score import consistency, rows_hash, score_repeat
from shared.llm import Tracker, cost_usd, default_model, llm_call, load_env, require_api_key
from shared.runs import DEFAULT_CEILING_USD, over_ceiling, save_run, spent_so_far
from sqlloop.data import db_path
from sqlloop.execute import run_sql, same_result

AS_LEVEL_5 = {"5n": "5", "5g": "5", "5ng": "5"}  # the same calls as topic 09's agent, give or take a rejected answer


def estimate_cost_usd(level, questions, model, repeats, cards) -> float:
    return af.estimate_cost_usd(AS_LEVEL_5.get(level, level), questions, model, repeats, cards)


def _process(q, level: str, model: str, cards, gold, ledger: Ledger) -> dict:
    if ledger.over():
        return _empty(SKIPPED) | {"seconds": 0.0, "calls": [], "cost_usd": 0.0}
    ctx = Ctx(model, Tracker(), llm=llm_call)
    start = time.perf_counter()
    try:
        out = solve(q, level, ctx, cards, path_of=db_path)
        seconds = time.perf_counter() - start  # the level only; running and scoring the final SQL is not counted
        out.update(error="", final_error="", rows_hash="", n_rows=None, right=False)
        if out["db"] and out["sql"]:
            r = run_sql(db_path(out["db"]), out["sql"], timeout_s=RUN_TIMEOUT_S)
            out["final_error"] = r.error
            if r.rows is not None:
                out["rows_hash"], out["n_rows"] = rows_hash(r.rows), r.n_rows
                out["right"] = out["db"] == q.db_id and same_result(r.rows, gold)
    except API_ERRORS as exc:  # the SDK already retried; record and move on
        out, seconds = _empty(f"{type(exc).__name__}: {exc}"), time.perf_counter() - start
    finally:
        ledger.add(sum(cost_usd(r) for r in ctx.tracker.records))
    out["seconds"] = seconds
    out["calls"] = [asdict(r) for r in ctx.tracker.records]
    out["cost_usd"] = sum(cost_usd(r) for r in ctx.tracker.records)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run one level over a set of questions.")
    ap.add_argument("--level", required=True, choices=LEVELS)
    ap.add_argument("--set", default="main", choices=SETS, help="main (tuning allowed) or new (held out, unseen)")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--limit", type=int, default=None, help="only the first N questions (a smoke run, never reported)")
    ap.add_argument("--budget", type=float, default=1.0, help="refuse if the estimate is over this many USD; "
                                                              "stop starting questions once this much is spent")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--runs-dir", type=Path, default=RUNS_DIR)
    args = ap.parse_args(argv)

    load_env()
    model = default_model("small")
    questions = load_set(args.set)[: args.limit] if args.limit else load_set(args.set)
    twice = sorted({q.qid for q in questions if [x.qid for x in questions].count(q.qid) > 1})
    if twice:
        print(f"Question ids listed twice: {twice}. Results are keyed by id, so nothing run.")
        return 3
    cards = load_cards()
    spent = spent_so_far(args.runs_dir)

    estimate, how = estimate_cost_usd(args.level, questions, model, args.repeats, cards), "upper-side guess"
    measured = None if args.limit else measured_estimate(args.level, len(questions), args.repeats, args.runs_dir)
    if measured is not None:
        estimate, how = measured, f"measured in the smoke run, x{SMOKE_MARGIN}"
    print(f"Level {args.level} on {model}, {args.set} set: {len(questions)} questions x {args.repeats} repeats. "
          f"Estimated ${estimate:.2f} ({how}); spent so far ${spent:.2f} of ${DEFAULT_CEILING_USD:.0f}")
    if args.dry_run:
        return 0
    if estimate > args.budget:
        print(f"Over the ${args.budget:.2f} budget. Not running.")
        return 2
    if over_ceiling(spent, estimate):
        print(f"Would pass the ${DEFAULT_CEILING_USD:.0f} topic ceiling. Not running.")
        return 2
    gold, failed = gold_rows(questions)
    if failed:
        print("Gold SQL failed, nothing run:\n  " + "\n  ".join(failed))
        return 3
    require_api_key(model)
    if not args.yes and input("Run? [y/N] ").strip().lower() != "y":
        return 1

    db_of = {str(q.qid): q.db_id for q in questions}
    ledger = Ledger(min(args.budget, DEFAULT_CEILING_USD - spent))
    repeats, partial, done = [], False, False
    try:
        for i in range(args.repeats):
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                outs = list(pool.map(lambda q: _process(q, args.level, model, cards, gold[str(q.qid)], ledger), questions))
            results = {str(q.qid): o for q, o in zip(questions, outs)}
            s = score_repeat(results, db_of)
            repeats.append({"results": results, "scores": s})
            right = "-" if s["right"] is None else f"{s['right']:.0%}"
            print(f"  repeat {i + 1}: right {right}, api errors {s['api_errors']}, ${sum(o['cost_usd'] for o in outs):.4f}")
            if any(o["error"] == SKIPPED for o in outs):
                print(f"Passed the ${ledger.budget:.2f} budget inside the repeat. Stopping; the run is marked partial.")
                partial = True
                break
            if i + 1 < args.repeats and ledger.total / (i + 1) * (i + 2) > ledger.budget:
                print(f"The next repeat would pass the ${ledger.budget:.2f} budget. Stopping; the run is marked partial.")
                partial = True
                break
        done = True
    finally:  # a crash still leaves a record of the money spent (marked partial, never reported)
        run = {"model": model, "limit": args.limit, "partial": partial or not done, "questions": len(questions),
               "cost_usd": ledger.total, "repeats": repeats, "consistency": consistency([r["results"] for r in repeats])}
        path = save_run(args.runs_dir, args.set, args.level, run)
        print(f"Saved {path}. Spent ${ledger.total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
