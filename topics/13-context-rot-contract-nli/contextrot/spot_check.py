r"""The author's spot check (stop 3): 10 labelled + 10 not_mentioned main-set questions with the lawyers' answers.

    python -m contextrot.spot_check      (writes spot-check.md)
"""

from __future__ import annotations

import random
import sys

from contextrot.packs import SEED, load_choices
from contextrot.paths import TOPIC_DIR
from ndaflow.data import load_answer_key, load_contracts, load_statements


def pick(key: dict, seed: int = SEED) -> list[str]:
    rng = random.Random(seed)
    labelled = sorted(q for q, a in key.items() if a.label != "not_mentioned")
    nm = sorted(q for q, a in key.items() if a.label == "not_mentioned")
    return sorted(rng.sample(labelled, 10)) + sorted(rng.sample(nm, 10))


def main() -> int:
    targets = load_choices("main")["targets"]
    raw = load_answer_key("main")
    key = {f"{d}:{sid}": a for d in targets for sid, a in raw[d].items()}
    by_id = {c.doc_id: c for c in load_contracts("main")}
    st = {s.sid: s for s in load_statements()}
    qs = pick(key)
    lines = ["# Topic 13 spot check: 20 main-set questions with the lawyers' answers", "",
             "**What to check:** does the lawyers' label (and evidence) fit the statement and the NDA text? These are "
             "ContractNLI's labels, also used in topics 02 and 03. The held-out set is not shown.", "",
             "Fill in **You** with ✓ (agree) or ✗ (disagree) and add a note for every ✗. The key is not changed; "
             "disagreements go in the README's limitations.", "",
             "| # | Item | Statement | Lawyers' label | You | Note |", "|---|---|---|---|---|---|"]
    for i, q in enumerate(qs, 1):
        d, sid = q.split(":")
        lines.append(f"| {i} | [{q}](#{d}-{sid}) | {st[sid].short} | {key[q].label} |  |  |")
    for q in qs:
        d, sid = q.split(":")
        a = key[q]
        lines += ["", f"## {d}-{sid}", "", f"**NDA** {d} · **Statement:** {st[sid].text}", "",
                  f"**Lawyers' label:** {a.label}", ""]
        if a.evidence:
            lines += ["**Evidence spans:**", ""] + [f"> [{i}] {by_id[d].spans[i]}" for i in a.evidence]
        else:
            lines.append("No evidence spans (the NDA does not address it).")
    (TOPIC_DIR / "spot-check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote spot-check.md ({len(qs)} questions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
