"""Summarize question placement from complete run files."""
import argparse
from pathlib import Path

from contextrot.report import SET_NAMES, summary
from qplace.run import RUNS, TOPIC
from shared.charts import bar_chart, pct
from shared.runs import latest_run

LABELS = {"0": "Most common label", "A": "Question after", "B": "Question before", "ref": "Topic 13 reference"}


def percentage(v):
    return "—" if v is None else f"{v:.1%}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-runs", type=Path)
    args = parser.parse_args()
    sections = ["# Results", "", "A and B move only the question. The topic 13 reference uses a different API layout.",
                "Accuracy and citation scores average the repeats. Cost and time are from the first repeat.", ""]
    panels = []
    for split, title in SET_NAMES.items():
        rows = {lv: latest_run(RUNS, split, lv) for lv in ("0", "A", "B")}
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
    (TOPIC / "results.md").write_text("\n".join(sections), encoding="utf-8")
    charts = TOPIC / "charts"
    charts.mkdir(exist_ok=True)
    (charts/"label-right.svg").write_text(bar_chart("Does question placement change accuracy?",
        "Same question and same five contracts in each comparison", panels, [("Label right", "s1")],
        xmax=1.0, fmt=pct), encoding="utf-8")


if __name__ == "__main__":
    main()
