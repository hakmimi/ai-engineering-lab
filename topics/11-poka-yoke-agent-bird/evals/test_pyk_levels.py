import pytest

from agentflow import levels as af
from agentflow.prompts import AGENT_INTRO
from flow_helpers import FakeLLM, make_dbs
from pokayoke.levels import LEVELS, Ctx, solve
from pokayoke.prompts import AGENT_INTRO_REAL, ANSWER_DOC_CHECKED, ANSWER_REJECTED, render_real_cards
from sqlblame.warehouse import load_warehouse, render_cards
from sqlloop.models import Question

Q = Question(7, "shop", "How much did Ann spend?", "Ann is customer 1", "SELECT 'GOLD-MARK' FROM orders", "DIFF-MARK")
SQL_SUM = "<sql>SELECT sum(total) FROM orders WHERE cid = 1</sql>"
ANSWER_SUM = "<tool>answer</tool><database>shop</database>" + SQL_SUM
ANSWER_PREFIXED = "<tool>answer</tool><database>shop</database><sql>SELECT * FROM shop.orders</sql>"


@pytest.fixture
def world(tmp_path):
    paths = make_dbs(tmp_path)
    path_of = lambda d: paths[d]
    return load_warehouse(["shop", "zoo"], path_of=path_of), path_of


def run(level, replies, world, mod=solve):
    cards, path_of = world
    llm = FakeLLM(replies)
    out = mod(Q, level, Ctx("m", llm=llm), cards, path_of=path_of)
    return out, llm


def test_levels_listed():
    assert LEVELS == ("0", "5", "5n", "5g", "5ng")


def test_0_and_5_are_topic09_unchanged(world):
    steps = ["<tool>run_sql</tool><database>shop</database><sql>SELECT total FROM orders</sql>", ANSWER_SUM]
    for level, replies in (("5", {"agent": steps}), ("0", {"write": "<database>shop</database>" + SQL_SUM})):
        ours, llm1 = run(level, {k: list(v) if isinstance(v, list) else v for k, v in replies.items()}, world)
        theirs, llm2 = run(level, {k: list(v) if isinstance(v, list) else v for k, v in replies.items()}, world, af.solve)
        assert ours == theirs and llm1.calls == llm2.calls


def test_real_cards_have_no_db_prefix(world):
    text = render_real_cards(world[0])
    assert "-- database: shop" in text and "orders: oid INTEGER, cid INTEGER, total REAL" in text
    assert "shop.orders" not in text and "zoo.animal" not in text


def test_5n_system_prompt_differs_only_in_the_table_list(world):
    _, llm = run("5n", {"agent": [ANSWER_SUM]}, world)
    system = llm.calls[0][2]
    head, tail = AGENT_INTRO.split("{cards}")
    assert render_real_cards(world[0]) in system and render_cards(world[0]) not in system
    assert tail.format(max_steps=af.AGENT_MAX_STEPS) in system
    assert "grouped by database" in system and "as database.table" not in system


def test_5n_prefixed_answer_is_final_and_fails(world):
    out, _ = run("5n", {"agent": [ANSWER_PREFIXED]}, world)
    assert (out["stop"], out["steps"], out["sql"]) == ("answer", 1, "SELECT * FROM shop.orders")


def test_5ng_rejects_prefixed_sql_then_accepts_fixed(world):
    out, llm = run("5ng", {"agent": [ANSWER_PREFIXED, ANSWER_SUM]}, world)
    assert ANSWER_REJECTED.split("{error}")[0].strip() in llm.calls[1][1] and "no such table" in llm.calls[1][1]
    assert (out["stop"], out["steps"], out["rejected"], out["sql"]) == (
        "answer", 2, 1, "SELECT sum(total) FROM orders WHERE cid = 1")
    (rej,) = out["rejections"]
    assert (rej["step"], rej["sql"]) == (1, "SELECT * FROM shop.orders") and "no such table" in rej["error"]


def test_5g_last_step_failing_answer_is_final(world):
    bad = [f"<tool>answer</tool><database>shop</database><sql>SELECT nope{i} FROM orders</sql>" for i in range(10)]
    out, _ = run("5g", {"agent": bad}, world)
    assert (out["stop"], out["steps"], out["rejected"], out["sql"]) == ("answer", 10, 9, "SELECT nope9 FROM orders")


def test_5g_empty_result_is_accepted(world):
    out, _ = run("5g", {"agent": ["<tool>answer</tool><database>shop</database><sql>SELECT * FROM orders WHERE 0</sql>"]}, world)
    assert (out["stop"], out["steps"], out["rejected"]) == ("answer", 1, 0)


def test_5g_intro_documents_the_check(world):
    _, g = run("5g", {"agent": [ANSWER_SUM]}, world)
    _, n = run("5n", {"agent": [ANSWER_SUM]}, world)
    assert ANSWER_DOC_CHECKED in g.calls[0][2] and ANSWER_DOC_CHECKED not in n.calls[0][2]
    assert render_cards(world[0]) in g.calls[0][2]  # 5g keeps topic 09's table list


def test_new_levels_never_show_gold_or_difficulty(world):
    for level in ("5n", "5g", "5ng"):
        _, llm = run(level, {"agent": ["<tool>describe</tool><database>shop</database>", ANSWER_PREFIXED, ANSWER_SUM]}, world)
        for _label, prompt, system in llm.calls:
            assert "GOLD-MARK" not in prompt + system and "DIFF-MARK" not in prompt + system
