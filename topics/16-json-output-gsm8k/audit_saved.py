"""Summarize the public outcome ledger or verify it against local saved runs."""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

TOPIC = Path(__file__).resolve().parent
NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
FIELDS = ("split", "run", "item", "arm", "repeat", "outcome", "lenient",
          "number_tokens", "json_shape", "answer_type")


def shape(text):
    try:
        obj = json.loads(text)
    except ValueError:
        return "invalid", ""
    if not isinstance(obj, dict) or set(obj) != {"answer", "reasoning"}:
        return "other", ""
    status = "expected" if isinstance(obj["reasoning"], str) else "reasoning-type"
    answer = obj["answer"]
    kind = "string" if isinstance(answer, str) else "number" if type(answer) in (int, float) else "other"
    return status, kind


def saved_rows(directory):
    for path in sorted(directory.glob("*/*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        if run["limit"] is not None or run["partial"]:
            continue
        arm = str(run["level"])
        for repeat, record in enumerate(run["repeats"]):
            for item, result in record["results"].items():
                layout, kind = ("", "") if arm == "1" else shape(result["text"])
                values = (
                    run["set"], path.name, item, arm, repeat, result["outcome"],
                    int(bool(result["right_lenient"])),
                    len(NUMBER.findall(result["strict"] or "")), layout, kind,
                )
                yield dict(zip(FIELDS, map(str, values)))


def report(rows):
    by_arm = defaultdict(Counter)
    by_item = defaultdict(list)
    compliance = Counter()
    recovery = Counter()
    for row in rows:
        split, arm = row["split"], row["arm"]
        strict = row["outcome"] == "right"
        lenient = row["lenient"] == "1"
        counters = by_arm[split, arm]
        counters["attempts"] += 1
        counters["strict"] += strict
        counters["lenient"] += lenient
        counters[row["outcome"]] += 1
        by_item[split, row["item"]].append(lenient)
        if arm != "1":
            compliance[arm, row["json_shape"], row["answer_type"]] += 1
        if split.startswith("gsm8k"):
            recovery["to_right"] += lenient and not strict
            recovery["to_wrong"] += strict and not lenient
            recovery["one_number"] += lenient and not strict and row["number_tokens"] == "1"

    for group, counts in sorted(by_arm.items()):
        print(*group, dict(counts))
    paired = defaultdict(Counter)
    for (split, item), outcomes in by_item.items():
        if len(outcomes) != 9:
            raise ValueError(f"{split}/{item} has {len(outcomes)} outcomes instead of nine")
        label = "all" if all(outcomes) else "mixed" if any(outcomes) else "none"
        paired[split][label] += 1
    for split, counts in sorted(paired.items()):
        print(split, dict(counts))
    print("GSM8K scoring changes", dict(recovery))
    print("JSON shape and answer type", dict(compliance))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, help="Verify against a local Topic 16 runs directory")
    args = parser.parse_args()
    with (TOPIC / "data/follow_up_outcomes.csv").open(encoding="utf-8", newline="") as ledger:
        rows = list(csv.DictReader(ledger))
    if args.runs is not None:
        order = lambda row: tuple(row[field] for field in FIELDS)
        if sorted(saved_rows(args.runs), key=order) != sorted(rows, key=order):
            raise SystemExit("Local full runs differ from the public ledger")
        print(f"Verified {len(rows)} rows against the full local runs")
    report(rows)


if __name__ == "__main__":
    main()
