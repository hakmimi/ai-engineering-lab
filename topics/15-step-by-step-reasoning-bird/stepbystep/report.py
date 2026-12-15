"""Build the reasoning-prompt report from complete runs."""
from statistics import mean

from shared.charts import bar_chart, pct
from shared.runs import latest_run
from stepbystep.run import RUNS, TOPIC

LEVEL_NAMES = {"1": "Plain", "2": "Step by step", "3": "Three examples"}


def rate(items):
    eligible = [item for item in items if item["outcome"] not in ("api_error", "unreadable", "unscored")]
    return sum(item["outcome"] == "right" for item in eligible) / len(eligible) if eligible else None


def fmt(v):
    return "—" if v is None else f"{v:.1%}"


def main():
    lines = ["# Results", "", "Scores are from complete runs. Unreadable answers and API errors are counted separately.",
             "An executable query is right if it returns the gold rows. SQL errors count against the run.",
             "Same answer compares normalized database rows on questions yielding rows in every repeat.", ""]
    panels = []
    for split, title in (("main", "Main set"), ("heldout", "New held-out set")):
        lines += [f"## {title}", "",
                  "| Prompt | Right | Repeat range | Simple | Moderate | Challenging | Same rows | SQL errors | Unreadable | API errors | Reasoning tokens | Visible tokens | Seconds/call | USD/call |",
                  "|" + "---|" * 14]
        chart = []
        excluded_references = None
        for level, name in LEVEL_NAMES.items():
            run = latest_run(RUNS, split, level)
            if not run:
                lines.append(f"| {name} | not run |" + " |" * 12)
                chart.append([None])
                continue
            repeats = [rep["results"] for rep in run["repeats"]]
            items = [i for rep in repeats for i in rep.values()]
            reference_errors = set(run.get("reference_errors", {}))
            if excluded_references is not None and reference_errors != excluded_references:
                raise ValueError(f"Reference failures differ between prompts on {split}")
            excluded_references = reference_errors
            scored = [[item for qid, item in rep.items() if qid not in reference_errors] for rep in repeats]
            vals = [v for rep in scored if (v := rate(rep)) is not None]
            value = mean(vals) if vals else None
            chart.append([value])
            spread = f"{min(vals):.1%}–{max(vals):.1%}" if vals else "—"
            diff = [fmt(rate([i for rep in scored for i in rep if i.get("difficulty") == d]))
                    for d in ("simple", "moderate", "challenging")]
            comparable = [[rep[qid].get("fingerprint") for rep in repeats] for qid in repeats[0]
                          if all(qid in rep and rep[qid].get("fingerprint") for rep in repeats)]
            same = f"{sum(len(set(r)) == 1 for r in comparable)} of {len(comparable)}"
            errors = [sum(i["outcome"] == kind for i in items) for kind in ("sql_error", "unreadable", "api_error")]
            calls = [call for item in items for call in item.get("calls", [])]
            reasoning = mean(c["reasoning_tokens"] for c in calls) if calls else 0
            visible = mean(c["output_tokens"] - c["reasoning_tokens"] for c in calls) if calls else 0
            seconds = mean(c["seconds"] for c in calls) if calls else 0
            cost = sum(i["cost_usd"] for i in items) / len(items)
            fields = [name, fmt(value), spread, *diff, same, *errors, f"{reasoning:.1f}", f"{visible:.1f}",
                      f"{seconds:.2f}", f"{cost:.5f}"]
            lines.append("| " + " | ".join(map(str, fields)) + " |")
        lines.append("")
        if excluded_references:
            ids = ", ".join(sorted(excluded_references, key=int))
            lines += [f"Published reference SQL failed to execute for question {ids}. Its calls are "
                      "included in cost and operational counts and excluded from accuracy.", ""]
        panels.append((title, list(LEVEL_NAMES.values()), chart))
    (TOPIC / "results.md").write_text("\n".join(lines), encoding="utf-8")
    charts = TOPIC / "charts"
    charts.mkdir(exist_ok=True)
    (charts / "right.svg").write_text(bar_chart("Does 'think step by step' help write SQL?",
        "Execution accuracy against the benchmark's answer key", panels, [("Right", "s1")], 1.0, pct),
        encoding="utf-8")


if __name__ == "__main__":
    main()
