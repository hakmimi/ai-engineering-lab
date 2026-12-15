r"""Run one question placement over one set and save a run file.

Topic 13's packs, prompt parts, answer reader and scorer are imported unchanged; only where the question sits moves.
Both layouts send the rules and answer format as `instructions` and the pack and question together as the input:
  A · question after:  pack, then question
  B · question before: question, then pack

From the repo root (PowerShell):
    $env:PYTHONPATH = ".;topics/02-prompt-vs-workflow-contract-nli;topics/13-context-rot-contract-nli;topics/14-question-position-contract-nli"
    .venv\Scripts\python -m qplace.run --level B --set main --dry-run
    .venv\Scripts\python -m qplace.run --level B --set main --packs 1 --repeats 1 --yes   # smoke: 1 pack
    .venv\Scripts\python -m qplace.run --level B --set main --yes                         # 4 packs x 17 x 3 repeats

The runs were made with this logic as hooks inside topic 13's `contextrot.run.main`. It was moved here, unchanged in
behavior, so topic 13's runner stays exactly as it ran topic 13.
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from pathlib import Path

from contextrot.ask import ANSWER_TOKENS, majority_label, question_text, read_answer, system_text
from contextrot.packs import SETS, build, load_choices
from contextrot.run import SMOKE_MARGIN, Ledger, estimate_cost_usd, measured_estimate
from contextrot.score import consistency, score_repeat
from ndaflow.data import load_answer_key, load_contracts, load_statements
from shared.llm import Tracker, cost_usd, llm_call, load_env, require_api_key
from shared.runs import DEFAULT_CEILING_USD, over_ceiling, save_run, spent_so_far

TOPIC = Path(__file__).resolve().parents[1]
RUNS = TOPIC / "runs"
MODEL = "gpt-6-luna"
LEVELS = ("0", "A", "B")
PACK_LEVEL = "2"  # topic 13's 5-NDA packs, in order
RUN_LABEL = "t14"


def layout(pack, statement, *, before):
    """(input, instructions): the rules stay in instructions; the pack and the question share the input."""
    rules, separator, pack_body = system_text(pack).partition("\n\n# The pack\n\n")
    if not separator:
        raise ValueError("Pack boundary missing from the shared prompt")
    document = "# The pack\n\n" + pack_body
    query = question_text(pack, statement)
    pieces = (query, document) if before else (document, query)
    return "\n\n".join(pieces), rules


LAYOUTS = {"A": partial(layout, before=False), "B": partial(layout, before=True)}


def _ask_pack(pack, doc: str, statements, model: str, ledger: Ledger, cache_key: str, place) -> dict:
    out = {}
    for s in statements:  # one after another, as in topic 13
        if not ledger.can_start():
            break
        tracker, start = Tracker(), time.perf_counter()
        try:
            prompt, instructions = place(pack, s)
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run one question placement over one set.")
    ap.add_argument("--level", required=True, choices=LEVELS)
    ap.add_argument("--set", default="main", choices=SETS)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--packs", type=int, default=None, help="only the first N target NDAs (smoke runs; the report ignores them)")
    ap.add_argument("--budget", type=float, default=1.0, help="stop starting new questions once this many USD are spent")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--runs-dir", type=Path, default=RUNS)
    a = ap.parse_args(argv)
    if a.repeats < 1 or a.workers < 1 or a.budget <= 0 or (a.packs is not None and a.packs < 1):
        ap.error("repeats, workers, budget and pack limit must be positive")
    if a.packs is not None and a.set != "main":
        ap.error("smoke runs use the main set")

    load_env()
    model = MODEL if a.level != "0" else "none"
    repeats = a.repeats if a.level != "0" else 1
    choice = load_choices(a.set)
    by_id = {c.doc_id: c for c in load_contracts(a.set)}
    statements = load_statements()
    targets = choice["targets"][: a.packs] if a.packs else choice["targets"]
    packs = [] if a.level == "0" else [build(PACK_LEVEL, t, by_id, choice, a.set) for t in targets]
    place = LAYOUTS.get(a.level)
    n_q = len(targets) * len(statements)

    estimate, how = estimate_cost_usd(a.level, packs, len(statements), repeats, model if packs else MODEL), "upper side, no cache"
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
    # never past the topic ceiling, even if the estimate was low
    ledger, reps, is_partial = Ledger(min(a.budget, DEFAULT_CEILING_USD - spent)), [], False
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    def save(partial_run: bool) -> Path:
        return save_run(a.runs_dir, a.set, a.level, {
            "model": model, "limit": a.packs, "partial": partial_run, "questions": n_q, "cost_usd": ledger.total,
            "repeats": reps, "consistency": consistency([r["results"] for r in reps])}, stamp=stamp)

    for i in range(repeats):
        if a.level == "0":
            label = majority_label(load_answer_key("main"))
            results = {q: {"label": label, "cites": [], "dropped": 0, "text": "", "target": "C01", "error": "",
                           "cost_usd": 0.0, "seconds": 0.0, "input_tokens": 0, "output_tokens": 0, "cached_tokens": 0}
                       for q in key}
        else:
            if not ledger.can_start():
                is_partial = True
                break
            with ThreadPoolExecutor(max_workers=a.workers) as pool:
                parts = list(pool.map(lambda pt: _ask_pack(pt[0], pt[1], statements, model, ledger,
                                                           f"{RUN_LABEL}-{a.set}-{a.level}-{pt[1]}", place),
                                      zip(packs, targets)))
            results = {q: r for part in parts for q, r in part.items()}
        s = score_repeat(results, {q: key[q] for q in results}, {q: r["target"] for q, r in results.items()})
        reps.append({"results": results, "scores": s})
        lr = "—" if s["label_right"] is None else f"{s['label_right']:.0%}"
        print(f"  repeat {i + 1}: label right {lr} (n {s['n']}), unreadable {s['unreadable']}, API failures {s['failed']}, "
              f"spent ${ledger.total:.4f}")
        if ledger.stopped or len(results) < n_q:
            is_partial = True
            print(f"  Budget of ${a.budget:.2f} reached: stopped. The run is marked partial.")
            break
        save(True)  # after every repeat, so a crash never loses what was spent
    path = save(is_partial)
    print(f"Saved {path}. Spent ${ledger.total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
