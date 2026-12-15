"""results.md and charts/*.svg from the run files only (the newest full run per level and set).

    python -m pokayoke.report
"""

from __future__ import annotations

import sys
from pathlib import Path

from agentflow.report import HEAD, _avg, _p, _spread, agent_paths
from pokayoke.levels import LEVELS
from pokayoke.paths import CHARTS_DIR, RUNS_DIR, TOPIC_DIR
from shared.charts import bar_chart, pct
from shared.runs import latest_run

NAMES = {"0": "0 · one prompt", "5": "5 · free agent", "5n": "5n · real names", "5g": "5g · checked answer",
         "5ng": "5ng · both"}
AGENT = ("5", "5n", "5g", "5ng")
TOOLS = ("5n", "5g", "5ng")
SETS = (("main", "Main set", "60 questions, 6 databases"),
        ("new", "New held-out set", "60 unseen questions, 5 other databases"))


def level_row(level: str, run: dict | None) -> str:
    """Topic 09's columns, with this topic's level names."""
    if run is None:
        return f"| {NAMES[level]} | not run |" + " |" * 11
    c = run.get("consistency") or {}
    cost, secs, calls = _avg(run, "cost"), _avg(run, "seconds_median") or _avg(run, "seconds"), _avg(run, "calls")
    errors = sum(r["scores"]["api_errors"] for r in run["repeats"])
    lo, hi = _spread(run)
    spread = "–" if lo is None else f"{lo * 100:.0f}–{hi * 100:.0f}%"
    return (f"| {NAMES[level]} | {_p(_avg(run, 'right'))} | {spread} | {_p(c.get('same'))} | {_p(c.get('right_all'))} "
            f"| {c.get('n', '–')} | {_p(_avg(run, 'right_db'))} | {_p(_avg(run, 'no_answer'))} | {_p(_avg(run, 'sql_errors'))} "
            f"| {'–' if cost is None else f'${cost:.5f}'} | {'–' if secs is None else f'{secs:.1f}'} "
            f"| {'–' if calls is None else f'{calls:.1f}'} | {errors} |")


def _same(run):
    return (run.get("consistency") or {}).get("same")


def _gap(a, b) -> str:
    return "–" if a is None or b is None else f"{(a - b) * 100:+.0f}"


def latest_runs(runs_dir: Path, set_name: str) -> dict:
    return {lv: latest_run(runs_dir, set_name, lv) for lv in LEVELS}


def _set_section(runs: dict, w: dict | None) -> list[str]:
    reps = ", ".join(f"{lv} {len(r['repeats'])}" for lv, r in runs.items() if r)
    out = [f"Repeats per level: {reps}.", "", HEAD] + [level_row(lv, runs[lv]) for lv in LEVELS] + [""]
    moves = [(hi - lo, lv) for lv, r in runs.items() if r and len(r["repeats"]) > 1 for lo, hi in [_spread(r)]
             if lo is not None]
    if moves:
        move, lv = max(moves)
        n = max(r["questions"] for r in runs.values() if r)
        out += [f"Noise floor: one question is {100 / n:.1f} points. Repeats of the same level moved by up to "
                f"{move * 100:.0f} points (level {lv}), so smaller gaps between levels are not clear effects.", ""]
    agents = [lv for lv in AGENT if runs[lv]]
    if agents:
        out += ["How the agent worked (averaged over repeats; API errors left out):", "",
                "| Level | Ran its query first | Answered at once | Answers sent back | Steps |", "|---|---|---|---|---|"]
        for lv in agents:
            r, steps = runs[lv], _avg(runs[lv], "steps")
            rej = _avg(r, "rejected")
            out.append(f"| {NAMES[lv]} | {_p(_avg(r, 'ran_first'))} | {_p(_avg(r, 'answered_at_once'))} "
                       f"| {'–' if rej is None else f'{rej:.2f}'} | {'–' if steps is None else f'{steps:.1f}'} |")
        out.append("")
        for lv in agents:
            paths = agent_paths(runs[lv])
            total = sum(n for _, n, _, _ in paths)
            if total:
                out += [f"{NAMES[lv]}, before answering (all repeats):", "",
                        "| Before answering, it | Answers | Right | SQL errors |", "|---|---|---|---|"]
                out += [f"| {p} | {n} of {total} ({n / total:.0%}) | {r / n:.0%} | {e / n:.0%} |" for p, n, r, e in paths]
                out.append("")
    five = runs.get("5")
    if five and w and w.get("right") is not None:
        out += [f"If the agent's `database.table` names had worked (level 5, offline rerun of its stored queries): "
                f"{w['prefix_failures']} answers failed on the prefix (the agent had run {w['run_before']} of these "
                f"queries before answering), {w['fixed']} of them would be right; right would be {_p(w['right'])} "
                f"instead of {_p(_avg(five, 'right'))}, same answer 3/3 {_p(w['same'])} instead of {_p(_same(five))}.", ""]
    for base, title in (("5", "Tool levels minus level 5, in points:"),
                        ("0", "Tool levels minus level 0 (one prompt), in points:")):
        b = runs.get(base)
        tools = [lv for lv in TOOLS if runs[lv]]
        if b and tools:
            out += [title, "", "| Level | Right | Same answer 3/3 |", "|---|---|---|"]
            out += [f"| {NAMES[lv]} | {_gap(_avg(runs[lv], 'right'), _avg(b, 'right'))} "
                    f"| {_gap(_same(runs[lv]), _same(b))} |" for lv in tools] + [""]
    return out


def build_results(runs_dir: Path, whatif: dict | None = None) -> str:
    """whatif: set -> agentflow.whatif.prefix_whatif(...) for level 5."""
    by_set = {s: latest_runs(runs_dir, s) for s, _, _ in SETS}
    models = sorted({r["model"] for runs in by_set.values() for r in runs.values() if r})
    out = ["# 11 · Results", "",
           "Built by `python -m pokayoke.report` from the run files only. Do not edit by hand.",
           f"Model: {', '.join(models) or '–'}. Right = the final query runs on the question's own database and returns "
           "the gold rows (order and duplicates ignored). Same answer 3/3 = all repeats end the same way. Rates are "
           "averaged over repeats; API errors are left out of them and counted.", ""]
    for set_name, title, what in SETS:
        out += [f"## {title} ({what})", ""]
        runs = by_set[set_name]
        out += _set_section(runs, (whatif or {}).get(set_name)) if any(runs.values()) else \
            [f"| {NAMES[lv]} | not run |" for lv in LEVELS] + [""]
    return "\n".join(out)


def build_charts(runs_dir: Path, out_dir: Path = CHARTS_DIR) -> list[Path]:
    runs = {s: latest_runs(runs_dir, s) for s, _, _ in SETS}
    if not any(r for by_level in runs.values() for r in by_level.values()):
        return []
    out_dir.mkdir(parents=True, exist_ok=True)
    series = [(title, cls) for (_, title, _), cls in zip(SETS, ("s1", "s2"))]
    cats = [NAMES[lv] for lv in LEVELS]
    vals = lambda get: [[get(runs[s][lv]) if runs[s][lv] else None for s, _, _ in SETS] for lv in LEVELS]
    charts = {
        "right-by-level.svg": bar_chart("Right answers", "Share of questions whose final SQL returns the gold rows",
                                        [("", cats, vals(lambda r: _avg(r, "right")))], series, 1.0, pct),
        "same-answer-by-level.svg": bar_chart("Same answer in all 3 runs",
                                              "Share of questions where the 3 repeats ended the same way",
                                              [("", cats, vals(_same))], series, 1.0, pct),
    }
    written = []
    for name, svg in charts.items():
        (out_dir / name).write_text(svg, encoding="utf-8")
        written.append(out_dir / name)
    return written


def agent_whatif(runs_dir: Path) -> dict:
    """The offline prefix rerun for each set's newest level-5 run (reads the BIRD databases, no model calls)."""
    from agentflow.run import gold_rows
    from agentflow.whatif import prefix_whatif
    from pokayoke.data import load_set
    from sqlloop.data import db_path

    out = {}
    for set_name, _, _ in SETS:
        run = latest_run(runs_dir, set_name, "5")
        if run:
            questions = load_set(set_name)
            gold, _ = gold_rows(questions)
            out[set_name] = prefix_whatif(run, gold, {str(q.qid): q.db_id for q in questions}, path_of=db_path)
    return out


def main() -> int:
    (TOPIC_DIR / "results.md").write_text(build_results(RUNS_DIR, agent_whatif(RUNS_DIR)), encoding="utf-8")
    print(f"Wrote {TOPIC_DIR / 'results.md'}")
    for p in build_charts(RUNS_DIR):
        print(f"Wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
