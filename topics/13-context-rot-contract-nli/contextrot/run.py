r"""Run one level over one set and save a run file.

From the repo root (PowerShell):
    $env:PYTHONPATH = ".;topics/02-prompt-vs-workflow-contract-nli;topics/13-context-rot-contract-nli"
    .venv\Scripts\python -m contextrot.run --level 4 --set main --dry-run
    .venv\Scripts\python -m contextrot.run --level 4 --set main --packs 1 --repeats 3 --yes   # smoke: 1 pack, cache measured
    .venv\Scripts\python -m contextrot.run --level 4 --set main --yes                         # 4 packs x 17 x 3 repeats

A pack's 17 questions are sent one after another (the pack is then read from the prompt cache); packs run in parallel.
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

from contextrot.ask import ANSWER_TOKENS, majority_label, question_text, read_answer, system_text
from contextrot.packs import LEVELS, SETS, build, load_choices
from contextrot.paths import RUNS_DIR
from contextrot.score import consistency, score_repeat
from ndaflow.data import load_answer_key, load_contracts, load_statements
from shared.llm import PRICES, Tracker, cost_usd, default_model, llm_call, load_env, require_api_key
from shared.runs import DEFAULT_CEILING_USD, over_ceiling, save_run, spent_so_far

SMOKE_MARGIN = 1.5


def estimate_cost_usd(level: str, packs, n_statements: int, repeats: int, model: str) -> float:
    """Upper side: no cache discount, characters / 4 as tokens, output at the ANSWER_TOKENS cap."""
    if level == "0":
        return 0.0
    p = PRICES[model]
    per_call_out = ANSWER_TOKENS * p["output"] / 1_000_000
    return repeats * n_statements * sum(len(system_text(pk)) / 4 * p["input"] / 1_000_000 + per_call_out for pk in packs)


def measured_estimate(level: str, n_questions: int, repeats: int, runs_dir: Path) -> float | None:
    """Newest complete smoke run (limit set, not partial) of this level: cost per answered question x n x repeats x 1.5.
    Smoke runs use --repeats 3, so the prompt cache is in the measurement."""
    best = None
    for path in runs_dir.rglob(f"level-{level}-*.json") if runs_dir.exists() else []:
        r = json.loads(path.read_text(encoding="utf-8"))
        if r.get("limit") is not None and not r.get("partial") and (best is None or path.name > best[0]):
            best = (path.name, r)
    if best is None:
        return None
    answered = sum(not x.get("error") for rep in best[1]["repeats"] for x in rep["results"].values())
    return best[1]["cost_usd"] / answered * n_questions * repeats * SMOKE_MARGIN if answered else None


class Ledger:
    """Money spent in this command, shared by the threads; no new question starts once it reaches the budget."""

    def __init__(self, budget: float):
        self.budget, self.total, self.lock, self.stopped = budget, 0.0, threading.Lock(), False

    def can_start(self) -> bool:
        with self.lock:
            self.stopped |= self.total >= self.budget
            return not self.stopped

    def add(self, usd: float) -> None:
        with self.lock:
            self.total += usd


def _ask_pack(pack, doc: str, statements, model: str, ledger: Ledger, cache_key: str = "",
              layout=None) -> dict:
    system, out = system_text(pack), {}
    for s in statements:  # one after another: the pack is a shared cacheable prefix
        if not ledger.can_start():
            break
        tracker, start = Tracker(), time.perf_counter()
        try:
            prompt, instructions = (question_text(pack, s), system) if layout is None else layout(pack, s)
            text = llm_call(prompt, cached_system=instructions, model=model, tracker=tracker,
                            label=f"l{pack.level}:{pack.target_code}:{s.sid}", max_tokens=ANSWER_TOKENS,
                            cache_key=cache_key or None)
            ans, error = read_answer(text, pack), ""
        except Exception as exc:  # the SDK already retried: an outage, not a model mistake
            text, ans, error = "", {"label": "", "cites": [], "dropped": 0}, f"{type(exc).__name__}: {exc}"[:300]
        cost = sum(cost_usd(r) for r in tracker.records)
        ledger.add(cost)
        out[f"{doc}:{s.sid}"] = {**ans, "text": text, "target": pack.target_code, "error": error, "cost_usd": cost,
                                 "output_tokens": sum(r.output_tokens for r in tracker.records),
                                 "seconds": time.perf_counter() - start,
                                 "input_tokens": sum(r.input_tokens + r.cache_read_tokens for r in tracker.records),
                                 "cached_tokens": sum(r.cache_read_tokens for r in tracker.records)}
    return out


def main(argv: list[str] | None = None, *, levels=LEVELS, runs_dir=RUNS_DIR, pack_levels=None,
         layouts=None, model_name=None, run_label="t13") -> int:
    ap = argparse.ArgumentParser(description="Run one context-rot level over one set.")
    ap.add_argument("--level", required=True, choices=levels)
    ap.add_argument("--set", default="main", choices=SETS)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--packs", type=int, default=None, help="only the first N target NDAs (smoke runs; the report ignores them)")
    ap.add_argument("--budget", type=float, default=1.0, help="stop starting new questions once this many USD are spent")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--runs-dir", type=Path, default=runs_dir)
    a = ap.parse_args(argv)
    if a.repeats < 1 or a.workers < 1 or a.budget <= 0 or (a.packs is not None and a.packs < 1):
        ap.error("repeats, workers, budget and pack limit must be positive")
    if layouts and a.packs is not None and a.set != "main":
        ap.error("smoke runs use the main set")

    load_env()
    model = (model_name or default_model("small")) if a.level != "0" else "none"
    repeats = a.repeats if a.level != "0" else 1
    choice = load_choices(a.set)
    by_id = {c.doc_id: c for c in load_contracts(a.set)}
    statements = load_statements()
    targets = choice["targets"][: a.packs] if a.packs else choice["targets"]
    pack_level = (pack_levels or {}).get(a.level, a.level)
    layout = (layouts or {}).get(a.level)
    packs = [] if a.level == "0" else [build(pack_level, t, by_id, choice, a.set) for t in targets]
    n_q = len(targets) * len(statements)

    estimate, how = estimate_cost_usd(a.level, packs, len(statements), repeats, model if packs else "gpt-6-luna"), "upper side, no cache"
    measured = None if a.packs or a.level == "0" else measured_estimate(a.level, n_q, repeats, a.runs_dir)
    if measured is not None:
        estimate, how = measured, f"measured in the smoke run, x{SMOKE_MARGIN}"
    spent = spent_so_far(a.runs_dir)
    tokens = sum(len(system_text(p)) // 4 for p in packs) // max(1, len(packs))
    print(f"Level {a.level} ({model}), {a.set} set: {len(targets)} packs (~{tokens:,} tokens each) x {len(statements)} "
          f"statements x {repeats} repeats. Estimated ${estimate:.3f} ({how}); spent so far ${spent:.3f} of ${DEFAULT_CEILING_USD:.0f}")
    if a.dry_run:
        return 0
    if estimate > a.budget:
        print(f"The estimate is over --budget ${a.budget:.2f}. Run the smoke run first, or use --packs. Not running.")
        return 3
    if over_ceiling(spent, estimate, DEFAULT_CEILING_USD):
        print(f"That would pass the ${DEFAULT_CEILING_USD:.2f} topic ceiling. Not running.")
        return 2
    if packs:
        require_api_key(model)
    if not a.yes and input("Run? [y/N] ").strip().lower() != "y":
        return 1

    raw_key = load_answer_key(a.set)
    key = {f"{d}:{sid}": ans for d in targets for sid, ans in raw_key[d].items()}
    ledger, reps, partial = Ledger(min(a.budget, DEFAULT_CEILING_USD - spent)), [], False
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    def save(is_partial: bool) -> Path:
        return save_run(a.runs_dir, a.set, a.level, {
            "model": model, "limit": a.packs, "partial": is_partial, "questions": n_q, "cost_usd": ledger.total,
            "repeats": reps, "consistency": consistency([r["results"] for r in reps])}, stamp=stamp)

    for i in range(repeats):
        if a.level == "0":
            label = majority_label(load_answer_key("main"))
            results = {q: {"label": label, "cites": [], "dropped": 0, "text": "", "target": "C01", "error": "",
                           "cost_usd": 0.0, "seconds": 0.0, "input_tokens": 0, "output_tokens": 0, "cached_tokens": 0}
                       for q in key}
        else:
            if not ledger.can_start():
                partial = True
                break
            with ThreadPoolExecutor(max_workers=a.workers) as pool:
                parts = list(pool.map(lambda pt: _ask_pack(pt[0], pt[1], statements, model, ledger,
                                                           f"{run_label}-{a.set}-{a.level}-{pt[1]}", layout), zip(packs, targets)))
            results = {q: r for part in parts for q, r in part.items()}
        s = score_repeat(results, {q: key[q] for q in results}, {q: r["target"] for q, r in results.items()})
        reps.append({"results": results, "scores": s})
        lr = "—" if s["label_right"] is None else f"{s['label_right']:.0%}"
        print(f"  repeat {i + 1}: label right {lr} (n {s['n']}), unreadable {s['unreadable']}, API failures {s['failed']}, "
              f"spent ${ledger.total:.4f}")
        if ledger.stopped or len(results) < n_q:
            partial = True
            print(f"  Budget of ${a.budget:.2f} reached: stopped. The run is marked partial.")
            break
        save(True)  # after every repeat, so a crash never loses what was spent
    path = save(partial)
    print(f"Saved {path}. Spent ${ledger.total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
