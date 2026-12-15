import json
from collections import Counter
from pathlib import Path

import pytest

from pokayoke import data
from sqlloop import data as d05

NEW = Path(data.DATA_DIR) / "new.json"


def _pool():
    rows, i = [], 0
    for db in list(data.HELD_DBS) + ["formula_1"]:
        for diff in ("simple", "moderate", "challenging"):
            for _ in range(25):
                i += 1
                rows.append({"question_id": i, "db_id": db, "question": f"q{i}", "evidence": "", "SQL": "SELECT 1",
                             "difficulty": diff})
    return rows


def test_draw_new_mix_and_seed():
    pool, used = _pool(), {1, 2, 3, 30, 31}
    a = data.draw_new(pool, used)
    assert len(a) == 60
    assert Counter(r["difficulty"] for r in a) == Counter(data.MIX)
    assert all(r["db_id"] in data.HELD_DBS for r in a)
    assert not {r["qid"] for r in a} & used
    assert a == data.draw_new(list(reversed(pool)), used)  # same seed, same draw, whatever the input order


def test_draw_new_maps_bird_fields():
    row = {"question_id": 5, "db_id": "superhero", "question": "Q", "evidence": "E", "SQL": "S", "difficulty": "simple"}
    pool = [row] + [dict(row, question_id=100 + i, difficulty=d) for i, d in
                    enumerate(["simple"] * 30 + ["moderate"] * 30 + ["challenging"] * 12)]
    got = [r for r in data.draw_new(pool, set()) if r["qid"] == 5]
    assert got in ([], [{"qid": 5, "db_id": "superhero", "question": "Q", "evidence": "E", "gold_sql": "S",
                         "difficulty": "simple"}])
    assert set(data.draw_new(pool, set())[0]) == {"qid", "db_id", "question", "evidence", "gold_sql", "difficulty"}


@pytest.mark.skipif(not NEW.exists(), reason="new.json not built yet")
def test_new_set_is_fresh_and_on_heldout_dbs():
    rows = json.loads(NEW.read_text(encoding="utf-8"))
    old = {q.qid for q in d05.load_set("main") + d05.load_set("test")}
    assert len(rows) == 60
    assert Counter(r["difficulty"] for r in rows) == Counter(data.MIX)
    assert {r["db_id"] for r in rows} <= set(data.HELD_DBS)
    assert not {r["qid"] for r in rows} & old


def test_load_set_main_is_topic05_main():
    assert data.load_set("main") == d05.load_set("main")
    assert data.SETS == ("main", "new")


def test_draw_new_drops_duplicate_ids():
    pool = _pool()
    twins = pool + [dict(r) for r in pool]  # BIRD Mini-Dev lists some question_ids twice
    got = data.draw_new(twins, set())
    assert len({r["qid"] for r in got}) == len(got) == 60
    assert got == data.draw_new(pool, set())


@pytest.mark.skipif(not NEW.exists(), reason="new.json not built yet")
def test_new_set_has_unique_ids():
    rows = json.loads(NEW.read_text(encoding="utf-8"))
    assert len({r["qid"] for r in rows}) == len(rows) == 60
