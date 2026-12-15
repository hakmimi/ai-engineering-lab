import json

import openai
import pytest

from agentflow import run as af_run
from flow_helpers import FakeLLM, make_dbs
from pokayoke import run as runmod
from pokayoke.score import score_repeat
from sqlblame.warehouse import load_warehouse
from sqlloop.models import Question

QS = [Question(1, "shop", "How much did Ann spend?", "", "SELECT sum(total) FROM orders WHERE cid = 1", "simple"),
      Question(2, "shop", "How many customers?", "", "SELECT count(*) FROM Customer", "moderate")]
ANSWER_SUM = "<tool>answer</tool><database>shop</database><sql>SELECT sum(total) FROM orders WHERE cid = 1</sql>"


@pytest.fixture
def setup(tmp_path, monkeypatch):
    paths = make_dbs(tmp_path)
    path_of = lambda d: paths[d]
    cards = load_warehouse(["shop", "zoo"], path_of=path_of)
    monkeypatch.setattr(runmod, "load_set", lambda name: QS)
    monkeypatch.setattr(runmod, "load_cards", lambda: cards)
    monkeypatch.setattr(runmod, "db_path", path_of)
    monkeypatch.setattr(af_run, "db_path", path_of)
    monkeypatch.setattr(runmod, "require_api_key", lambda model: None)
    return tmp_path / "runs", monkeypatch, cards


class FakeAPIError(openai.APIError):
    def __init__(self, msg):
        Exception.__init__(self, msg)


def saved(runs_dir):
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(runs_dir.rglob("level-*.json"))]


def test_score_adds_agent_habits():
    base = {"error": "", "db": "shop", "sql": "SELECT 1", "final_error": "", "rows_hash": "h", "right": True,
            "cost_usd": 0.0, "seconds": 1.0, "calls": [], "handoff": False}
    checked = {**base, "steps": 2, "trace": [{"tool": "run_sql", "sql": "SELECT 1"}, {"tool": "answer", "sql": "SELECT 1"}]}
    at_once = {**base, "steps": 1, "trace": [{"tool": "answer", "sql": "SELECT 1"}], "rejected": 1}
    s = score_repeat({"1": checked, "2": at_once}, {"1": "shop", "2": "shop"})
    assert (s["ran_first"], s["answered_at_once"], s["rejected"]) == (0.5, 0.5, 1.0)
    s0 = score_repeat({"1": base}, {"1": "shop"})
    assert s0["ran_first"] is None and s0["answered_at_once"] is None and s0["rejected"] is None


def test_estimate_for_tool_levels_is_level_5s(setup):
    _, _, cards = setup
    for level in ("5n", "5g", "5ng"):
        assert runmod.estimate_cost_usd(level, QS, "gpt-6-luna", 3, cards) == af_run.estimate_cost_usd("5", QS, "gpt-6-luna", 3, cards)


def test_dry_run_spends_nothing(setup):
    runs_dir, mp, _ = setup
    mp.setattr(runmod, "llm_call", FakeLLM({}))
    assert runmod.main(["--level", "5g", "--set", "new", "--dry-run", "--runs-dir", str(runs_dir)]) == 0
    assert saved(runs_dir) == []


def test_run_with_fake_llm_saves_scored_run(setup):
    runs_dir, mp, _ = setup
    mp.setattr(runmod, "llm_call", FakeLLM({"agent": lambda p: ANSWER_SUM}))
    assert runmod.main(["--level", "5ng", "--yes", "--repeats", "2", "--limit", "2", "--runs-dir", str(runs_dir)]) == 0
    (run,) = saved(runs_dir)
    assert (run["level"], run["set"], run["limit"]) == ("5ng", "main", 2)
    s = run["repeats"][0]["scores"]
    assert s["right"] == 0.5 and s["ran_first"] == 0.0 and s["answered_at_once"] == 1.0 and s["rejected"] == 0.0
    assert run["consistency"]["n"] == 2


def test_api_error_is_kept_apart(setup):
    runs_dir, mp, _ = setup
    mp.setattr(runmod, "llm_call", FakeLLM({"agent": FakeAPIError("down")}))
    assert runmod.main(["--level", "5n", "--yes", "--repeats", "1", "--runs-dir", str(runs_dir)]) == 0
    s = saved(runs_dir)[0]["repeats"][0]["scores"]
    assert s["api_errors"] == 2 and s["right"] is None


def test_habits_count_only_answered_results():
    base = {"error": "", "db": "shop", "sql": "SELECT 1", "final_error": "", "rows_hash": "h", "right": True,
            "cost_usd": 0.0, "seconds": 1.0, "calls": [], "handoff": False}
    checked = {**base, "steps": 2, "trace": [{"tool": "run_sql", "sql": "SELECT 1"}, {"tool": "answer", "sql": "SELECT 1"}]}
    capped = {**base, "db": None, "sql": "", "stop": "cap", "steps": 8,
              "trace": [{"tool": "describe"}] * 8}  # hit the step cap: no answer
    at_once = {**base, "steps": 1, "trace": [{"tool": "answer", "sql": "SELECT 1"}]}
    s = score_repeat({"1": checked, "2": capped, "3": at_once}, {k: "shop" for k in "123"})
    assert (s["ran_first"], s["answered_at_once"]) == (0.5, 0.5)


def test_duplicate_qids_refused(setup, capsys):
    runs, mp, _ = setup
    mp.setattr(runmod, "load_set", lambda name: QS + [QS[0]])
    assert runmod.main(["--level", "0", "--set", "main", "--yes", "--runs-dir", str(runs)]) == 3
    assert "twice" in capsys.readouterr().out and saved(runs) == []
