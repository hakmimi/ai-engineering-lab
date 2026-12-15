"""Summarize question placement from complete run files.

    python -m qplace.report [--reference-runs <topic 13 runs folder>]
"""
import argparse
import json
from pathlib import Path

from contextrot.report import SET_NAMES, summary
from qplace.run import RUNS, TOPIC
from shared.charts import bar_chart, pct
from shared.runs import latest_run, spent_so_far

REFERENCE_RUNS = TOPIC.parent / "13-context-rot-contract-nli" / "runs"  # git-ignored: copy them in if missing
LEVELS = ("0", "A", "B")
LABELS = {"0": "Most common label", "A": "Question after", "B": "Question before", "ref": "Topic 13 reference"}


def percentage(v):
    return "—" if v is None else f"{v:.1%}"


def spend_lines(runs_dir: Path) -> list[str]:
    """Money over every run file of this topic: smoke, failed, partial and replaced runs count too."""
    files = sorted(runs_dir.rglob("level-*.json")) if runs_dir.exists() else []
    if not files:
        return []
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in files]
    used = {(s, lv, r["created"]) for s in SET_NAMES for lv in LEVELS if (r := latest_run(runs_dir, s, lv))}
    left_out = sum((r["set"], r["level"], r["created"]) not in used for r in runs)
    return ["## Spend", "", f"All {len(files)} run files: ${spent_so_far(runs_dir):.2f}; largest single run "
            f"${max(r['cost_usd'] for r in runs):.2f} (topic ceiling $5, $1 per run). {left_out} run files are not in the "
            "tables (smoke runs, partial runs, and full runs replaced by a newer one); their cost is counted here. "
            "The topic 13 reference row was paid for in topic 13.", ""]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-runs", type=Path, default=REFERENCE_RUNS)
    args = parser.parse_args()
    sections = ["# Results", "", "A and B move only the question. The topic 13 reference uses a different API layout.",
                "Accuracy and citation scores average the repeats. Cost and time are from the first repeat.", ""]
    panels = []
    for split, title in SET_NAMES.items():
        rows = {lv: latest_run(RUNS, split, lv) for lv in LEVELS}
        rows["ref"] = latest_run(args.reference_runs, split, "2") if args.reference_runs else None
        sections += [f"## {title}", "",
                     "| Layout | n | Label right | Repeat range | Evidence found | Wrong-contract citations | Unreadable | API failures | Cached input | USD/question | Seconds/question |",
                     "|" + "---|" * 11]
        values = {}
        for level, run in rows.items():
            if run is None:
                sections.append(f"| {LABELS[level]} | not run |" + " |" * 9)
                continue
            s = summary(run)
            raw = [rep["scores"]["label_right"] for rep in run["repeats"]]
            raw = [value for value in raw if value is not None]
            spread = f"{min(raw):.1%}–{max(raw):.1%}" if raw else "—"
            values[level] = s["label_right"]
            sections.append(f"| {LABELS[level]} | {s['n']:.0f} | {percentage(s['label_right'])} | {spread} | "
                            f"{percentage(s['evidence_found'])} | {percentage(s['wrong_contract'])} | {s['unreadable']:.1f} | "
                            f"{s['failed']:.1f} | {percentage(s['cached'])} | {s['usd']:.5f} | {s['seconds']:.2f} |")
        if values.get("A") is not None and values.get("B") is not None:
            sections += ["", f"Before minus after: {(values['B'] - values['A']) * 100:+.1f} points."]
        sections.append("")
        panels.append((title, [LABELS[k] for k in LABELS], [[values.get(k)] for k in LABELS]))
    (TOPIC / "results.md").write_text("\n".join(sections + spend_lines(RUNS)), encoding="utf-8")
    charts = TOPIC / "charts"
    charts.mkdir(exist_ok=True)
    (charts/"label-right.svg").write_text(bar_chart("Does question placement change accuracy?",
        "Same question and same five contracts in each comparison", panels, [("Label right", "s1")],
        xmax=1.0, fmt=pct), encoding="utf-8")


if __name__ == "__main__":
    main()
