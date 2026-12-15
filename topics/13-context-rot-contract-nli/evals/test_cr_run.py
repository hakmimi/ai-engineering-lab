import json
import re
import threading
import time

import pytest

from contextrot import run
from contextrot.packs import choose
from cr_helpers import contracts, key_for, statements
from shared.llm import CallRecord

CS = contracts(30)
CH = choose(CS, 2026, "main")


class FakeLLM:
    def __init__(self, reply="<answer><label>entailment</label><evidence>{code}:2</evidence></answer>", fail=False,
                 usd_tokens=1000):
        self.reply, self.fail, self.tokens = reply, fail, usd_tokens
        self.calls, self.active, self.lock, self.overlap, self.keys = [], {}, threading.Lock(), False, []

    def __call__(self, prompt, *, cached_system="", model=None, label="", tracker=None, max_tokens=None, cache_key=None, **kw):
        code = re.match(r"Contract (C\d+):", prompt).group(1)
        pack = (cached_system[-200:], code)
        with self.lock:
            self.overlap |= self.active.get(pack, 0) > 0
            self.active[pack] = self.active.get(pack, 0) + 1
            self.calls.append((pack, prompt))
            self.keys.append((pack, cache_key))
        time.sleep(0.002)
        with self.lock:
            self.active[pack] -= 1
        if self.fail:
            raise ConnectionError("down")
        tracker.add(CallRecord(label, model, 0.01, self.tokens, 100, 0, 9 * self.tokens))
        return self.reply.format(code=code)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    sts = statements()
    monkeypatch.setattr(run, "load_contracts", lambda s: CS)
    monkeypatch.setattr(run, "load_statements", lambda: sts)
    monkeypatch.setattr(run, "load_answer_key", lambda s: key_for([c.doc_id for c in CS]))
    monkeypatch.setattr(run, "load_choices", lambda s: CH)
    monkeypatch.setattr(run, "require_api_key", lambda m: None)
    return tmp_path / "runs", monkeypatch


def saved(runs):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(runs.rglob("level-*.json"))]


def test_level0_is_free_and_one_repeat(setup):
    runs, mp = setup
    mp.setattr(run, "llm_call", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no calls at level 0")))
    assert run.main(["--level", "0", "--yes", "--runs-dir", str(runs)]) == 0
    (f,) = saved(runs)
    assert len(f["repeats"]) == 1 and f["cost_usd"] == 0 and f["questions"] == 8
    assert {r["label"] for r in f["repeats"][0]["results"].values()} == {"entailment"}


def test_pack_questions_sequential_in_order(setup):
    runs, mp = setup
    llm = FakeLLM()
    mp.setattr(run, "llm_call", llm)
    assert run.main(["--level", "3s", "--yes", "--repeats", "1", "--workers", "4", "--runs-dir", str(runs)]) == 0
    assert not llm.overlap and len(llm.calls) == 8
    by_pack = {}
    for pack, prompt in llm.calls:
        by_pack.setdefault(pack, []).append(prompt.split(": ", 1)[1])
    assert all(v == [s.text for s in statements()] for v in by_pack.values()) and len(by_pack) == 4


def test_run_saves_scored_run(setup):
    runs, mp = setup
    mp.setattr(run, "llm_call", FakeLLM())
    assert run.main(["--level", "2", "--yes", "--repeats", "2", "--runs-dir", str(runs)]) == 0
    (f,) = saved(runs)
    assert (f["level"], f["set"], f["partial"], f["limit"], f["questions"]) == ("2", "main", False, None, 8)
    s = f["repeats"][0]["scores"]
    assert s["label_right"] == 0.5 and s["evidence_found"] == 1.0 and s["wrong_contract"] == 0.0
    r = next(iter(f["repeats"][0]["results"].values()))
    assert r["cached_tokens"] == 9000 and r["input_tokens"] == 10000 and f["consistency"] == 1.0
    assert r["text"].startswith("<answer>") and r["output_tokens"] == 100 and r["dropped"] == 0


def test_api_error_kept_apart(setup):
    runs, mp = setup
    mp.setattr(run, "llm_call", FakeLLM(fail=True))
    assert run.main(["--level", "1", "--yes", "--repeats", "1", "--runs-dir", str(runs)]) == 0
    s = saved(runs)[0]["repeats"][0]["scores"]
    assert s["failed"] == 8 and s["n"] == 0 and s["label_right"] is None


def test_budget_stop_marks_partial(setup):
    runs, mp = setup
    mp.setattr(run, "llm_call", FakeLLM(usd_tokens=10_000_000))  # $1 per call
    assert run.main(["--level", "4", "--yes", "--repeats", "3", "--budget", "1.5", "--workers", "1",
                     "--runs-dir", str(runs)]) == 0
    (f,) = saved(runs)
    assert f["partial"] is True and len(f["repeats"]) == 1 and len(f["repeats"][0]["results"]) < 8


def test_dry_run_spends_nothing(setup, capsys):
    runs, _ = setup
    assert run.main(["--level", "4", "--set", "test", "--dry-run", "--runs-dir", str(runs)]) == 0
    assert saved(runs) == [] and "Estimated $" in capsys.readouterr().out


def test_smoke_takes_first_packs(setup):
    runs, mp = setup
    mp.setattr(run, "llm_call", FakeLLM())
    assert run.main(["--level", "2", "--yes", "--repeats", "1", "--packs", "1", "--runs-dir", str(runs)]) == 0
    f = saved(runs)[0]
    assert f["limit"] == 1 and f["questions"] == 2 and all(q.startswith(CH["targets"][0]) for q in f["repeats"][0]["results"])


def test_measured_estimate_from_complete_smoke(tmp_path):
    from shared.runs import save_run
    runs = tmp_path / "runs"
    assert run.measured_estimate("4", 68, 3, runs) is None
    res = {f"q{i}": {"label": "entailment", "error": ""} for i in range(4)} | {"q9": {"label": "", "error": "x"}}
    save_run(runs, "main", "4", {"limit": 1, "partial": False, "cost_usd": 0.12, "repeats": [{"results": res}] * 3},
             stamp="20261215-000001")
    save_run(runs, "main", "4", {"limit": 1, "partial": True, "cost_usd": 0.01, "repeats": [{"results": res}]},
             stamp="20261215-000002")
    assert run.measured_estimate("4", 68, 3, runs) == pytest.approx(0.12 / 12 * 68 * 3 * run.SMOKE_MARGIN)
    assert run.measured_estimate("4s", 68, 3, runs) is None


def test_one_cache_key_per_pack(setup):
    runs, mp = setup
    llm = FakeLLM()
    mp.setattr(run, "llm_call", llm)
    assert run.main(["--level", "2", "--yes", "--repeats", "1", "--runs-dir", str(runs)]) == 0
    keys = {}
    for pack, key in llm.keys:
        keys.setdefault(pack, set()).add(key)
    assert all(len(v) == 1 and None not in v for v in keys.values()) and len({k for v in keys.values() for k in v}) == 4
