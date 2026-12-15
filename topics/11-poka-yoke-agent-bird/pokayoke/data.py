"""The two question sets.

main: topic 05's main set, unchanged (tuning allowed), so main-set numbers compare with topic 09.
new:  60 BIRD Mini-Dev questions nobody has used, on the 5 held-out databases, drawn once with seed 2026.
      Topic 09's held-out set is where the table-name failure was found, so testing the fix on it would be tuning.

    python -m pokayoke.data      (writes data/new.json and data/build_log.json; prints counts only)
"""

from __future__ import annotations

import json
import random
from collections import Counter

from pokayoke.paths import DATA_DIR
from sqlloop import data as d05
from sqlloop.models import Question

SETS = ("main", "new")
HELD_DBS = ("card_games", "financial", "student_club", "superhero", "toxicology")
MIX = {"simple": 18, "moderate": 30, "challenging": 12}  # the same mix as topic 05's sets
SEED = 2026


def _question(row: dict) -> dict:
    return {"qid": row["question_id"], "db_id": row["db_id"], "question": row["question"], "evidence": row["evidence"],
            "gold_sql": row["SQL"], "difficulty": row["difficulty"]}


def _unique(rows) -> list[dict]:
    return list({r["question_id"]: r for r in rows}.values())


def draw_new(rows: list[dict], used: set[int], seed: int = SEED) -> list[dict]:
    """Unused questions on the held-out databases, MIX per difficulty, sorted by id before drawing.
    BIRD Mini-Dev lists a few question_ids twice (identical rows); each id enters the pool once."""
    pool = sorted(_unique(r for r in rows if r["db_id"] in HELD_DBS and r["question_id"] not in used),
                  key=lambda r: r["question_id"])
    rng = random.Random(seed)
    out = []
    for diff, n in MIX.items():
        out += rng.sample([r for r in pool if r["difficulty"] == diff], n)
    return [_question(r) for r in out]


def load_set(name: str) -> list[Question]:
    if name not in SETS:
        raise ValueError(f"unknown set {name!r}")
    if name == "main":
        return d05.load_set("main")
    rows = json.loads((DATA_DIR / "new.json").read_text(encoding="utf-8"))
    return [Question(**r) for r in rows]


def main() -> int:
    rows = json.loads((d05.RAW_DIR / "mini_dev_sqlite.json").read_text(encoding="utf-8"))
    used = {q.qid for q in d05.load_set("main") + d05.load_set("test")}
    new = draw_new(rows, used)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "new.json").write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")
    held = [r for r in rows if r["db_id"] in HELD_DBS and r["question_id"] not in used]
    pool = Counter(r["difficulty"] for r in _unique(held))
    dupes = sorted(q for q, n in Counter(r["question_id"] for r in held).items() if n > 1)
    log = {"duplicate_ids_in_raw": dupes, "duplicates": "rows repeated in mini_dev_sqlite.json; each id kept once",
           "seed": SEED, "mix": MIX, "held_dbs": list(HELD_DBS), "pool_size": dict(pool),
           "excluded": "every qid in topic 05's main.json and test.json",
           "source": "topics/05-evaluator-optimizer-text-to-sql/data/raw/mini_dev_sqlite.json"}
    (DATA_DIR / "build_log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(f"new.json: {len(new)} questions, {dict(Counter(r['difficulty'] for r in new))}; pool {dict(pool)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
