"""results.md and charts/*.svg from the run files only (the newest full run per level, dataset and set).

    python -m jsonfmt.report
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonfmt.paths import CHARTS_DIR, DATA_DIR, RUNS_DIR, TOPIC_DIR
from jsonfmt.prompts import LEVELS, NAMES
from shared.charts import bar_chart, pct
from shared.runs import latest_run

SECTIONS = (("gsm8k", "heldout", "GSM8K, held-out set", 100), ("gsm8k", "main", "GSM8K, main set", 60),
            ("lastletter", "heldout", "Last Letter, held-out set", 100),
            ("lastletter", "main", "Last Letter, main set", 50))
HEAD = ("| Level | Right | Right, lowest–highest repeat | Right, all items | Right, lenient read | Format broken "
        "| Cut off | Empty | API errors | Reasoning tokens / call | Visible output tokens / call | $ / question "
        "| s / question | Lenient right, strict not |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def _avg(run: dict, key: str):
    vals = [r["scores"][key] for r in run["repeats"] if r["scores"].get(key) is not None]
    return sum(vals) / len(vals) if vals else None


def _p(v) -> str:
    return "–" if v is None else f"{v:.0%}"


def _n(v, fmt: str) -> str:
    return "–" if v is None else format(v, fmt)


def _count(run: dict, outcome: str) -> str:
    total = sum(r["scores"]["n"] for r in run["repeats"])
    return f"{sum(r['scores']['counts'][outcome] for r in run['repeats'])} of {total}"


def level_row(level: str, run: dict | None) -> str:
    if run is None:
        return f"| {NAMES[level]} | not run |" + " |" * 12
    vals = [r["scores"]["right"] for r in run["repeats"] if r["scores"].get("right") is not None]
    spread = f"{min(vals) * 100:.0f}–{max(vals) * 100:.0f}%" if vals else "–"
    cost = _avg(run, "cost")
    scores = [r["scores"] for r in run["repeats"]]
    lenient_only = "–"
    if all("lenient_only" in s for s in scores):
        lenient_only = f"{sum(s['lenient_only'] for s in scores)} of {sum(s['n'] for s in scores)}"
    return (f"| {NAMES[level]} | {_p(_avg(run, 'right'))} | {spread} | {_p(_avg(run, 'right_all'))} "
            f"| {_p(_avg(run, 'right_lenient'))} | {_p(_avg(run, 'format_broken'))} | {_count(run, 'cut_off')} "
            f"| {_count(run, 'empty')} | {_count(run, 'api_error')} | {_n(_avg(run, 'reasoning_tokens'), '.0f')} "
            f"| {_n(_avg(run, 'visible_tokens'), '.0f')} | {'–' if cost is None else f'${cost:.5f}'} "
            f"| {_n(_avg(run, 'seconds'), '.1f')} | {lenient_only} |")


def latest_runs(runs_dir: Path, dataset: str, split: str) -> dict:
    return {lv: latest_run(runs_dir, f"{dataset}-{split}", lv) for lv in LEVELS}


def spend_line(runs_dir: Path) -> str:
    """Money spent, from every run file (smoke and partial runs included), and the largest single run."""
    files = sorted(runs_dir.rglob("*.json")) if runs_dir.exists() else []
    costs = [float(json.loads(p.read_text(encoding="utf-8")).get("cost_usd", 0)) for p in files]
    return (f"Spend: ${sum(costs):.3f} over {len(costs)} run files, smoke and partial runs included. "
            f"The largest single run cost ${max(costs, default=0):.3f}.")


def quirk_ids(set_name: str, data_dir: Path = DATA_DIR) -> set[str]:
    """Last Letter ids whose published key takes one letter per two-word name (build_log's key check)."""
    log = json.loads((data_dir / "build_log.json").read_text(encoding="utf-8"))
    rows = {(m["file"], m["row"]) for m in log["lastletter_key_check"]["mismatches"]}
    sets = json.loads((data_dir / "sets.json").read_text(encoding="utf-8"))
    return {e["id"] for e in sets[set_name] if (e["file"], e["row"]) in rows}


def quirk_line(runs: dict, ids: set[str]) -> str:
    results = [res for r in runs.values() if r for rep in r["repeats"] for res in rep["results"].items()]
    wrong = [qid for qid, res in results if res["outcome"] == "wrong"]
    return (f"Two-word-name rows (the published key takes one letter per name): {len(ids)} of the questions. "
            f"Wrong answers on them: {sum(q in ids for q in wrong)} of {len(wrong)} wrong answers, all levels.")


def build_results(runs_dir: Path, data_dir: Path = DATA_DIR) -> str:
    models = sorted({r["model"] for ds, sp, _, _ in SECTIONS for r in latest_runs(runs_dir, ds, sp).values() if r})
    out = ["# 16 · Results", "",
           "Built by `python -m jsonfmt.report` from the run files only. Do not edit by hand.", "",
           f"Model: {', '.join(models) or '–'}. One call per question; levels share every prompt word except the format "
           "part. **Right** = the strict read (level 1: the last `Answer:` line; levels 2 and 3: the reply is one JSON "
           "object with an `answer` key) matches the key, out of the answers that could be read that way. **Right, all "
           "items** counts every question, so broken formats, cut-offs and errors count as not right. **Right, lenient "
           "read** uses one reader for every level (an `answer` key or an answer line anywhere, else the last number or "
           "4-letter word), out of the answers that were not cut off, empty or errors. If strict and lenient differ, "
           "the parser mattered. Format broken, cut off (2,000 output tokens), empty replies and API errors are kept "
           "apart, never scored as wrong. Rates are averaged over repeats.", "",
           "What the articles reported (their numbers, not ours): Tam et al., gpt-4o-mini on GSM8K: free text 94.57, "
           "format by instruction (FRI) 87.17, JSON-Mode 86.95, JSON-Schema 91.71. .txt, Llama-3-8B: GSM8K 0.77 free "
           "text vs 0.78 structured; "
           "Last Letter 0.73 vs 0.77.", ""]
    for ds, sp, title, n in SECTIONS:
        runs = latest_runs(runs_dir, ds, sp)
        out += [f"## {title} ({n} questions)", "", HEAD] + [level_row(lv, runs[lv]) for lv in LEVELS] + [""]
        if ds == "lastletter":
            out += [quirk_line(runs, quirk_ids(f"{ds}-{sp}", data_dir)), ""]
        moves = []
        for lv, r in runs.items():
            vals = [x["scores"]["right"] for x in (r or {}).get("repeats", []) if x["scores"].get("right") is not None]
            if len(vals) > 1:
                moves.append((max(vals) - min(vals), lv))
        if moves:
            move, lv = max(moves)
            out += [f"Noise floor: one question is {100 / n:.1f} points. Repeats of the same level moved by up to "
                    f"{move * 100:.0f} points (level {lv}), so smaller gaps between levels are not clear effects.", ""]
    out += [spend_line(runs_dir), ""]
    return "\n".join(out) + "\n"


def build_charts(runs_dir: Path, out_dir: Path = CHARTS_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cats = [NAMES[lv] for lv in LEVELS]
    panels, token_panels, top = [], [], 0.0
    for ds, sp, title, _ in SECTIONS:
        runs = latest_runs(runs_dir, ds, sp)
        panels.append((title, cats, [[_avg(r, "right"), _avg(r, "right_lenient")] if r else [None, None]
                                     for r in (runs[lv] for lv in LEVELS)]))
        if sp == "heldout":
            vals = [[_avg(r, "reasoning_tokens"), _avg(r, "visible_tokens")] if r else [None, None]
                    for r in (runs[lv] for lv in LEVELS)]
            top = max([top] + [v for row in vals for v in row if v is not None])
            token_panels.append((title, cats, vals))
    right = bar_chart("Does asking for JSON cost right answers?", "Share right, averaged over 3 repeats",
                      panels, [("Strict read", "s1"), ("Lenient read", "s2")], xmax=1.0, fmt=pct)
    tokens = bar_chart("Does JSON change how much the model thinks or writes?", "Tokens per call, held-out sets",
                       token_panels, [("Reasoning", "s1"), ("Visible output", "s2")], xmax=top or 1000.0,
                       fmt=lambda v: f"{v:.0f}")
    paths = [out_dir / "right.svg", out_dir / "tokens.svg"]
    for path, svg in zip(paths, (right, tokens)):
        path.write_text(svg, encoding="utf-8")
    return paths


def main() -> int:
    (TOPIC_DIR / "results.md").write_text(build_results(RUNS_DIR), encoding="utf-8")
    for p in build_charts(RUNS_DIR):
        print(f"Wrote {p.relative_to(TOPIC_DIR)}")
    print("Wrote results.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
