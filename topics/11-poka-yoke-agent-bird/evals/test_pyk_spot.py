import json

from pokayoke import data
from pokayoke.spot_check import pick, render


def test_spot_check_uses_main_set_only():
    main = data.load_set("main")
    chosen = pick(main)
    assert len(chosen) == 20
    assert [q.difficulty for q in chosen] == ["simple"] * 10 + ["challenging"] * 10
    assert {q.qid for q in chosen} <= {q.qid for q in main}
    new = {r["qid"] for r in json.loads((data.DATA_DIR / "new.json").read_text(encoding="utf-8"))}
    assert not {q.qid for q in chosen} & new
    assert pick(main) == chosen  # seed 2026, same every time


def test_render_shows_question_hint_gold_and_rows():
    q = data.load_set("main")[0]
    text = render([q], lambda q: [(1, "a"), (2, "b")] * 4)
    assert "| You |" in text and q.question in text and q.gold_sql in text
    assert "| 1 | a |" in text and text.count("| 2 | b |") == 2  # first 5 rows only: a, b, a, b, a
