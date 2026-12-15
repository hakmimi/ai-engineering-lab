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
