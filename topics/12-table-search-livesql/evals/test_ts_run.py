import json
import re

import pytest

from tablesearch import levels, run
from ts_helpers import FakeEmbedder, question, tables

QS = [question("m-001", "topic 3 column"), question("m-002", "topic 5 column")]


def echo(prompt, **kw):
    shown = re.findall(r"^Table: (\S+)$", prompt, re.M)
    return "<tables>\n" + "\n".join(shown[:7]) + "\n</tables>"


@pytest.fixture
def setup(tmp_path, monkeypatch):
    ts = tables(45)
    monkeypatch.setattr(run, "load_questions", lambda s: QS)
    monkeypatch.setattr(run, "load_tables", lambda: ts)
    monkeypatch.setattr(run, "load_key", lambda s: {"m-001": {ts[0].id}, "m-002": {ts[1].id, ts[2].id}})
    monkeypatch.setattr(run, "make_embedder", lambda: FakeEmbedder())
    monkeypatch.setattr(run, "require_api_key", lambda model: None)
    return tmp_path / "runs", ts


def _files(runs):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(runs.rglob("level-*.json"))]


def test_estimate_scales_with_list_size(setup):
    _, ts = setup
    e6 = run.estimate_cost_usd("6", QS, ts, "gpt-6-luna", 3)
    e7 = run.estimate_cost_usd("7", QS, ts, "gpt-6-luna", 3)
    e8 = run.estimate_cost_usd("8", QS, ts, "gpt-6-luna", 3)
    assert e6 > e7 and e6 == pytest.approx(e8)


def test_dry_run_spends_nothing(setup):
    runs, _ = setup
    assert run.main(["--level", "6", "--set", "test", "--dry-run", "--runs-dir", str(runs)]) == 0
    assert _files(runs) == []


def test_run_saves_scored_run_with_fake_llm_and_embedder(setup, monkeypatch):
    runs, _ = setup
    monkeypatch.setattr(levels, "llm_call", echo)
    assert run.main(["--level", "8", "--yes", "--limit", "2", "--repeats", "2", "--runs-dir", str(runs)]) == 0
    (f,) = _files(runs)
    assert (f["level"], f["set"], f["limit"], f["partial"], f["n"]) == ("8", "main", 2, False, 2)
    assert len(f["repeats"]) == 2
    a = f["repeats"][0]["answers"]["m-001"]
    assert a["status"] == "ok" and len(a["top20"]) == 30 and len(a["picks"]) == 7


def test_api_failure_is_failed_not_scored(setup, monkeypatch):
    runs, _ = setup

    def boom(prompt, **kw):
        raise ConnectionError("down")

    monkeypatch.setattr(levels, "llm_call", boom)
    assert run.main(["--level", "7", "--yes", "--repeats", "1", "--runs-dir", str(runs)]) == 0
    a = _files(runs)[0]["repeats"][0]["answers"]["m-002"]
    assert a["status"] == "failed" and "down" in a["error"]
