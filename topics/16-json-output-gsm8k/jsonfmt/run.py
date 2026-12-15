"""Run one level on one dataset and set; save a run file (runs/<data>-<set>/level-<L>-<stamp>.json).

From the repo root (PowerShell):
    $env:PYTHONPATH = ".;topics/16-json-output-gsm8k"
    .venv\\Scripts\\python -m jsonfmt.run --level 2 --data gsm8k --set main --dry-run
    .venv\\Scripts\\python -m jsonfmt.run --level 2 --data gsm8k --set main --limit 5 --repeats 1 --yes   (smoke run, never reported)
    .venv\\Scripts\\python -m jsonfmt.run --level 2 --data gsm8k --set heldout --yes
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

import anthropic
import openai

from jsonfmt.data import DATASETS, SETS, Item, load_key, load_set
from jsonfmt.levels import MAX_OUTPUT_TOKENS, ask
from jsonfmt.paths import RUNS_DIR
from jsonfmt.prompts import FORMAT, LEVELS, SCHEMA, TASK_LINE
from jsonfmt.score import score_answer, score_repeat
from shared.llm import PRICES, Tracker, cost_usd, llm_call, load_env, require_api_key
from shared.runs import DEFAULT_CEILING_USD, over_ceiling, save_run, spent_so_far

FIXED_CHARS = 600  # task line, format part and layout, upper side
SCHEMA_TOKENS = 100
OUTPUT_TOKENS_PER_CALL = 1000  # assumed, not measured; the smoke run replaces it
SMOKE_MARGIN = 1.5
API_ERRORS = (openai.OpenAIError, anthropic.AnthropicError)  # anything else is our bug: the run stops
SKIPPED = "skipped: over budget"


def estimate_cost_usd(items: list[Item], level: str, repeats: int, model: str) -> float:
    """Upper side: characters / 4 as tokens plus the schema, a 1,000-token answer every call, no cache."""
    p = PRICES[model]
    per = [((FIXED_CHARS + len(i.question)) / 4 + SCHEMA_TOKENS) * p["input"] + OUTPUT_TOKENS_PER_CALL * p["output"]
           for i in items]
    return sum(per) * repeats / 1_000_000


def measured_estimate(level: str, dataset: str, n_items: int, repeats: int, runs_dir: Path) -> float | None:
    """Cost per call from the newest smoke run (limit set) of this level and dataset, x n x repeats x margin."""
    best = None
    for set_name in SETS:
        folder = runs_dir / f"{dataset}-{set_name}"
        for path in folder.glob(f"level-{level}-*.json") if folder.exists() else []:
            run = json.loads(path.read_text(encoding="utf-8"))
            if run.get("limit") is not None and run.get("repeats") and (best is None or path.name > best[0]):
                best = (path.name, run)
    if best is None:
        return None
    run = best[1]
    calls = run["questions"] * len(run["repeats"])
    return run["cost_usd"] / calls * n_items * repeats * SMOKE_MARGIN if calls else None


class Ledger:
    """Money spent in this command, shared by the worker threads; new questions stop once it passes the budget."""

    def __init__(self, budget: float):
        self.budget, self.total, self._lock = budget, 0.0, threading.Lock()

    def add(self, usd: float) -> None:
        with self._lock:
            self.total += usd

    def over(self) -> bool:
        with self._lock:
            return self.total > self.budget


def _skipped() -> dict:
    return {"text": "", "outcome": "skipped", "strict": None, "lenient": None, "right": False, "right_lenient": None,
            "error": SKIPPED, "seconds": 0.0, "calls": [], "cost_usd": 0.0}


def _process(item: Item, level: str, dataset: str, key: str, model: str, llm, ledger: Ledger) -> dict:
    if ledger.over():
        return _skipped()
    tracker = Tracker()
    text, error = "", ""
    start = time.perf_counter()
    try:
        text = ask(item, level, llm=llm, model=model, tracker=tracker)
    except API_ERRORS as exc:  # the SDK already retried; record and move on
        error = f"{type(exc).__name__}: {exc}"
    finally:
        ledger.add(sum(cost_usd(r) for r in tracker.records))
    seconds = time.perf_counter() - start
    out_tokens = sum(r.output_tokens for r in tracker.records)
    scored = score_answer(dataset, level, text, key, output_tokens=out_tokens, error=error)  # the key is used here only
    return {"text": text, **scored, "error": error, "seconds": seconds,
            "calls": [asdict(r) for r in tracker.records], "cost_usd": sum(cost_usd(r) for r in tracker.records)}


def main(argv: list[str] | None = None, *, llm=llm_call) -> int:
    ap = argparse.ArgumentParser(description="Run one level on one dataset and set.")
    ap.add_argument("--level", required=True, choices=LEVELS)
    ap.add_argument("--data", required=True, choices=DATASETS)
    ap.add_argument("--set", default="main", choices=SETS, help="main (tuning allowed) or heldout (never tuned)")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--limit", type=int, default=None, help="only the first N questions (a smoke run, never reported)")
    ap.add_argument("--budget", type=float, default=1.0, help="refuse if the estimate is over this many USD; "
                                                              "stop starting questions once this much is spent")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--runs-dir", type=Path, default=RUNS_DIR)
    args = ap.parse_args(argv)
    if args.set == "heldout" and args.limit is not None:
        print("Limited smoke runs must use the main set.")
        return 2

    load_env()
    model = "gpt-6-luna"
    items = load_set(args.data, args.set)
    items = items[: args.limit] if args.limit else items
    set_name = f"{args.data}-{args.set}"
    spent = spent_so_far(args.runs_dir)

    estimate, how = estimate_cost_usd(items, args.level, args.repeats, model), "upper-side guess"
    measured = None if args.limit else measured_estimate(args.level, args.data, len(items), args.repeats, args.runs_dir)
    if measured is not None:
        estimate, how = measured, f"measured in the smoke run, x{SMOKE_MARGIN}"
    print(f"Level {args.level} on {model}, {set_name}: {len(items)} questions x {args.repeats} repeats. "
          f"Estimated ${estimate:.3f} ({how}); spent so far ${spent:.2f} of ${DEFAULT_CEILING_USD:.0f}")
    if args.dry_run:
        return 0
    if estimate > args.budget:
        print(f"Over the ${args.budget:.2f} budget. Not running.")
        return 2
    if over_ceiling(spent, estimate):
        print(f"Would pass the ${DEFAULT_CEILING_USD:.0f} topic ceiling. Not running.")
        return 2
    require_api_key(model)
    if not args.yes and input("Run? [y/N] ").strip().lower() != "y":
        return 1

    key = load_key(args.data, args.set)
    ledger = Ledger(min(args.budget, DEFAULT_CEILING_USD - spent))
    repeats, partial, done = [], False, False
    try:
        for i in range(args.repeats):
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                outs = list(pool.map(lambda it: _process(it, args.level, args.data, key[it.id], model, llm, ledger),
                                     items))
            results = {it.id: o for it, o in zip(items, outs)}
            s = score_repeat(results)
            repeats.append({"results": results, "scores": s})
            c = s["counts"]
            right = "-" if s["right"] is None else f"{s['right']:.0%}"
            print(f"  repeat {i + 1}: right {right}, format broken {c['format_broken']}, cut off {c['cut_off']}, "
                  f"empty {c['empty']}, api errors {c['api_error']}, ${sum(o['cost_usd'] for o in outs):.4f}")
            if c["skipped"]:
                print(f"Passed the ${ledger.budget:.2f} budget inside the repeat. Stopping; the run is marked partial.")
                partial = True
                break
            if i + 1 < args.repeats and ledger.total / (i + 1) * (i + 2) > ledger.budget:
                print(f"The next repeat would pass the ${ledger.budget:.2f} budget. Stopping; the run is marked partial.")
                partial = True
                break
        done = True
    finally:  # a crash still leaves a record of the money spent (marked partial, never reported)
        run = {"model": model, "data": args.data, "split": args.set, "limit": args.limit,
               "partial": partial or not done, "questions": len(items), "cost_usd": ledger.total,
               "max_output_tokens": MAX_OUTPUT_TOKENS,
               "prompt": {"task_line": TASK_LINE, "format": FORMAT[args.level],
                          "json_schema": SCHEMA if args.level == "3" else None},
               "repeats": repeats}
        path = save_run(args.runs_dir, set_name, args.level, run)
        print(f"Saved {path}. Spent ${ledger.total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
