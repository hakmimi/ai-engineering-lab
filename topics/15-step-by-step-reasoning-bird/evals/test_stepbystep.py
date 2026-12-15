from sqlloop.models import Question
from stepbystep.report import rate
from stepbystep.run import answer, prompt


def test_step_by_step_changes_one_instruction():
    q = Question(qid=1, db_id="db", question="How many?", evidence="Use table t",
                 gold_sql="SELECT 99", difficulty="simple")
    plain = prompt(q, "1", [])
    step = prompt(q, "2", [])
    assert plain.replace("Put only the final query", "Think step by step, then put only the final query") == step
    assert q.gold_sql not in plain
    assert q.gold_sql not in step


def test_examples_appear_before_the_question_without_test_answer():
    q = Question(qid=1, db_id="db", question="How many?", evidence="", gold_sql="SELECT 99", difficulty="simple")
    e = Question(qid=2, db_id="other", question="Total?", evidence="Hint", gold_sql="SELECT 98", difficulty="moderate")
    text = prompt(q, "3", [e])
    assert text.index(e.gold_sql) < text.index(q.question)
    assert q.gold_sql not in text


def test_generated_sets_exclude_prior_eval_items():
    from pathlib import Path

    import pytest
    from pokayoke.data import load_set
    from sqlloop import data
    from stepbystep.run import sets_and_examples

    raw = Path(__file__).resolve().parents[4] / "ai-engineering-lab" / "topics" / (
        "05-evaluator-optimizer-text-to-sql/data/raw"
    )
    if not (raw / "mini_dev_sqlite.json").exists():
        pytest.skip("BIRD benchmark data not present")
    main, heldout, examples = sets_and_examples(raw)
    excluded = {q.qid for q in data.load_set("main") + data.load_set("test") + load_set("new")}
    assert len({q.qid for q in heldout}) == len(main) == 60
    assert excluded.isdisjoint(q.qid for q in heldout)
    assert excluded.isdisjoint(q.qid for q in examples)
    assert len({q.db_id for q in examples}) == 3
    assert {q.difficulty for q in examples} == {"simple", "moderate", "challenging"}
    assert {q.db_id for q in examples}.isdisjoint(q.db_id for q in heldout)


def test_missing_reference_does_not_turn_answer_into_mistake(tmp_path):
    import sqlite3

    db = tmp_path / "test.sqlite"
    sqlite3.connect(db).close()
    q = Question(qid=1, db_id="db", question="How many?", evidence="",
                 gold_sql="SELECT 99", difficulty="simple")
    result = answer(q, "1", [], db, "Schema", None,
                    llm=lambda *args, **kwargs: "<sql>SELECT 1</sql>")
    assert result["outcome"] == "unscored"
    assert result["fingerprint"]
    assert rate([result, {"outcome": "right"}]) == 1


def test_plain_prompt_has_no_think_line_and_step_adds_exactly_one():  # review: "plain" = topic 05 level 0 minus <thoughts>
    q = Question(qid=1, db_id="db", question="How many?", evidence="", gold_sql="SELECT 99", difficulty="simple")
    plain, step = prompt(q, "1", []), prompt(q, "2", [])
    assert "<thoughts>" not in plain and "think" not in plain.lower()
    assert step.count("Think step by step") == 1 and "<thoughts>" not in step
    assert "Put only the final query (one SELECT statement) in <sql></sql>." in plain


def test_smoke_run_on_heldout_is_refused(tmp_path):
    import pytest
    from stepbystep.run import main

    with pytest.raises(SystemExit):
        main(["--raw", str(tmp_path), "--level", "1", "--set", "heldout", "--limit", "5", "--dry-run"])


def test_heldout_and_examples_share_no_question_text_with_earlier_sets():  # by text, not only by id
    import json
    from pathlib import Path

    from pokayoke.data import load_set
    from sqlloop import data
    from stepbystep.run import TOPIC

    norm = lambda s: " ".join(s.lower().split())
    earlier = {norm(q.question) for q in data.load_set("main") + data.load_set("test") + load_set("new")}
    heldout = json.loads((TOPIC / "data" / "heldout.json").read_text(encoding="utf-8"))
    assert len(heldout) == 60 and earlier.isdisjoint(norm(q["question"]) for q in heldout)
    raw = Path(__file__).resolve().parents[4] / "ai-engineering-lab" / "topics" / (
        "05-evaluator-optimizer-text-to-sql/data/raw/mini_dev_sqlite.json")
    if raw.exists():
        rows = {r["question_id"]: r for r in json.loads(raw.read_text(encoding="utf-8"))}
        examples = json.loads((TOPIC / "data" / "examples.json").read_text(encoding="utf-8"))
        texts = {norm(rows[i]["question"]) for i in examples}
        assert earlier.isdisjoint(texts) and texts.isdisjoint(norm(q["question"]) for q in heldout)


def test_spend_line_counts_every_run_file_smoke_runs_included(tmp_path):
    import json

    from stepbystep.report import spend_line

    for folder, name, cost, limit in (("main", "level-1-a.json", 0.002, 5), ("main", "level-1-b.json", 0.04, None),
                                      ("heldout", "level-2-c.json", 0.03, None)):
        (tmp_path / folder).mkdir(exist_ok=True)
        (tmp_path / folder / name).write_text(json.dumps({"cost_usd": cost, "limit": limit}), encoding="utf-8")
    line = spend_line(tmp_path)
    assert "$0.072" in line and "3 run files" in line and "$0.040" in line
