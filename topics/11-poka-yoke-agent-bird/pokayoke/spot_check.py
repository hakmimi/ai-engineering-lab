"""spot-check.md: 10 simple + 10 challenging main-set questions with BIRD's gold SQL and its first rows.
Never the new held-out set: nobody looks at it before the runs.

    python -m pokayoke.spot_check
"""

from __future__ import annotations

import random
from typing import Callable

from pokayoke.data import SEED, load_set
from pokayoke.paths import TOPIC_DIR
from sqlloop.data import db_path
from sqlloop.execute import run_sql

ROWS = 5


def pick(questions) -> list:
    rng = random.Random(SEED)
    out = []
    for diff in ("simple", "challenging"):
        out += sorted(rng.sample([q for q in questions if q.difficulty == diff], 10), key=lambda q: q.qid)
    return out


def _gold_rows(q) -> list[tuple]:
    r = run_sql(db_path(q.db_id), q.gold_sql, timeout_s=30.0)
    return r.rows or [("(error: " + r.error + ")",)]


def _cell(v) -> str:
    return str(v).replace("|", "\\|").replace("\n", " ")[:60]


def render(chosen, rows_of: Callable = _gold_rows) -> str:
    out = ["# Topic 11 spot check: 10 simple + 10 challenging questions from the main set", "",
           "**What to check:** does BIRD's gold SQL answer the question as asked (with the hint), and do its rows look "
           "right? These are BIRD's labels, used in topics 05, 07 and 09; the new held-out set is not shown on purpose.",
           "", "Fill in **You** with ✓ (agree) or ✗ (disagree) and add a note for every ✗. The key itself is not "
           "changed; disagreements go in the README's limitations.", "",
           "| # | Item | Difficulty | Database | You | Note |", "|---|---|---|---|---|---|"]
    out += [f"| {i} | [q{q.qid}](#q{q.qid}) | {q.difficulty} | {q.db_id} |  |  |" for i, q in enumerate(chosen, 1)]
    for q in chosen:
        rows = rows_of(q)[:ROWS]
        out += ["", "---", "", f"## q{q.qid}", "", f"**Question:** {q.question}", "", f"**Hint:** {q.evidence or '(none)'}",
                "", "**Gold SQL (BIRD):**", "", "```sql", q.gold_sql, "```", "", f"**First {ROWS} gold rows:**", ""]
        width = max((len(r) for r in rows), default=1)
        out += ["| " + " | ".join(f"c{j + 1}" for j in range(width)) + " |", "|" + "---|" * width]
        out += ["| " + " | ".join(_cell(v) for v in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def main() -> int:
    path = TOPIC_DIR / "spot-check.md"
    path.write_text(render(pick(load_set("main"))), encoding="utf-8")
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
