"""Topic 14's runner, offline: a fake llm_call, fake NDAs. No network."""

import inspect
import json
import re

import pytest

from contextrot import run as t13_run
from contextrot.ask import system_text
from contextrot.packs import choose
from ndaflow.models import Answer, Contract, Statement
from qplace import run
from shared.llm import CallRecord
from shared.runs import save_run

CS = [Contract(f"doc{i:03d}", f"nda-{i}.pdf", [f"NDA {i}", "", *(f"nda{i} clause {j}." for j in range(2, 6))])
      for i in range(30)]
CH = choose(CS, 2026, "main")
STS = [Statement("nda-1", "Sharing", "Receiving Party may share with employees."),
       Statement("nda-2", "Reverse engineering", "Receiving Party shall not reverse engineer.")]


class FakeLLM:
    def __init__(self, usd_tokens=1000):
        self.calls, self.tokens = [], usd_tokens

    def __call__(self, prompt, *, cached_system="", model=None, label="", tracker=None, max_tokens=None, cache_key=None, **kw):
        self.calls.append({"input": prompt, "instructions": cached_system, "model": model, "label": label, "key": cache_key})
        code = re.search(r"Contract (C\d+):", prompt).group(1)
        tracker.add(CallRecord(label, model, 0.01, self.tokens, 100, 0, 0))
        return f"<answer><label>entailment</label><evidence>{code}:2</evidence></answer>"


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "load_contracts", lambda s: CS)
    monkeypatch.setattr(run, "load_statements", lambda: STS)
    monkeypatch.setattr(run, "load_answer_key", lambda s: {
        c.doc_id: {"nda-1": Answer("entailment", [2]), "nda-2": Answer("not_mentioned", [])} for c in CS})
    monkeypatch.setattr(run, "load_choices", lambda s: CH)
    monkeypatch.setattr(run, "require_api_key", lambda m: None)
    return tmp_path / "runs", monkeypatch


def saved(runs):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(runs.rglob("level-*.json"))]


@pytest.mark.parametrize("level,before", [("A", False), ("B", True)])
def test_layout_moves_only_the_question(setup, level, before):
    runs, mp = setup
    llm = FakeLLM()
    mp.setattr(run, "llm_call", llm)
    assert run.main(["--level", level, "--yes", "--repeats", "1", "--runs-dir", str(runs)]) == 0
    assert len(llm.calls) == 8
    for c in llm.calls:
        code = re.search(r"Contract (C\d+):", c["input"]).group(1)
        assert "# The pack" not in c["instructions"] and "Answer format" in c["instructions"]
        assert c["input"].startswith("Contract ") is before and c["input"].startswith("# The pack") is not before
        assert c["model"] == "gpt-6-luna" and c["label"].startswith("l2:" + code)
        assert re.fullmatch(rf"t14-main-{level}-doc\d{{3}}", c["key"])
    (f,) = saved(runs)
    assert (f["level"], f["set"], f["partial"], f["questions"]) == (level, "main", False, 8)
    assert f["repeats"][0]["scores"]["label_right"] == 0.5


def test_a_and_b_send_the_same_text(setup):
    runs, mp = setup
    got = {}
    for level in ("A", "B"):
        llm = FakeLLM()
        mp.setattr(run, "llm_call", llm)
        run.main(["--level", level, "--yes", "--repeats", "1", "--workers", "1", "--runs-dir", str(runs / level)])
        got[level] = sorted((c["instructions"], tuple(sorted(c["input"].split("\n\n")))) for c in llm.calls)
    assert got["A"] == got["B"]


def test_pack_is_topic_13s_five_nda_pack(setup):
    runs, mp = setup
    llm = FakeLLM()
    mp.setattr(run, "llm_call", llm)
    run.main(["--level", "A", "--yes", "--repeats", "1", "--packs", "1", "--runs-dir", str(runs)])
    from contextrot.packs import build
    pack = build("2", CH["targets"][0], {c.doc_id: c for c in CS}, CH, "main")
    assert llm.calls[0]["input"].startswith("# The pack\n\n" + pack.text)
    assert llm.calls[0]["instructions"] + "\n\n# The pack\n\n" + pack.text == system_text(pack)


def test_level0_is_free(setup):
    runs, mp = setup
    mp.setattr(run, "llm_call", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no calls at level 0")))
    assert run.main(["--level", "0", "--yes", "--runs-dir", str(runs)]) == 0
    (f,) = saved(runs)
    assert f["cost_usd"] == 0 and len(f["repeats"]) == 1 and f["model"] == "none"


def test_budget_never_passes_the_topic_ceiling(setup):
    runs, mp = setup
    save_run(runs, "main", "A", {"limit": 1, "partial": False, "cost_usd": 4.5, "repeats": []}, stamp="20261215-000001")
    mp.setattr(run, "llm_call", FakeLLM(usd_tokens=1_000_000))  # $0.10 per call
    mp.setattr(run, "measured_estimate", lambda *a: 0.01)
    assert run.main(["--level", "B", "--yes", "--repeats", "3", "--budget", "1", "--workers", "1",
                     "--runs-dir", str(runs)]) == 0
    f = [r for r in saved(runs) if r["level"] == "B"][0]
    # $0.50 left under the $5 ceiling: 5 calls of about $0.10, not the 8 a $1 budget would allow
    assert f["partial"] is True and len(f["repeats"][0]["results"]) == 5 and f["cost_usd"] < 0.51


@pytest.mark.parametrize("args", [["--repeats", "0"], ["--workers", "0"], ["--budget", "0"], ["--packs", "0"],
                                  ["--packs", "1", "--set", "test"]])
def test_bad_arguments_stop_before_spending(setup, args):
    runs, mp = setup
    mp.setattr(run, "llm_call", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no calls")))
    with pytest.raises(SystemExit):
        run.main(["--level", "A", "--yes", "--runs-dir", str(runs), *args])


def test_topic_13_runner_has_no_topic_14_hooks():
    assert list(inspect.signature(t13_run.main).parameters) == ["argv"]
    assert list(inspect.signature(t13_run._ask_pack).parameters)[-1] == "cache_key"
