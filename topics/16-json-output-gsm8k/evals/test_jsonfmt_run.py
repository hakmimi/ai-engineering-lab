import json

import httpx
import openai
import pytest

from jsonfmt import run
from jsonfmt.data import load_key, load_set
from jsonfmt.prompts import SCHEMA, build_prompt
from shared.llm import CallRecord


class FakeLLM:
    """Answers each prompt with the right GSM8K answer (looked up by question), records calls like llm_call does."""

    def __init__(self, reply=None, output_tokens=300, reasoning=100, fail_on=()):
        items = load_set("gsm8k", "main")
        key = load_key("gsm8k", "main")
        self.by_prompt = {q.question: key[q.id] for q in items}
        self.reply, self.output_tokens, self.reasoning, self.fail_on = reply, output_tokens, reasoning, fail_on
        self.calls = []

    def __call__(self, prompt, *, model, label, tracker, max_tokens, json_schema):
        self.calls.append({"prompt": prompt, "json_schema": json_schema, "max_tokens": max_tokens, "model": model})
        question = prompt.split("\n\n")[1]
        if question in self.fail_on:
            raise openai.APIConnectionError(request=httpx.Request("POST", "https://example.invalid"))
        tracker.add(CallRecord(label, model, 0.01, 200, self.output_tokens, 0, 0, self.reasoning))
        answer = self.by_prompt[question]
        if self.reply:
            return self.reply(answer)
        return f"steps\nAnswer: {answer}" if label == "level-1" else json.dumps({"reasoning": "r", "answer": answer})


@pytest.fixture
def key_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-not-real")
    monkeypatch.delenv("CLAIMS_MODEL", raising=False)


def _runs(tmp_path):
    return sorted((tmp_path / "runs").rglob("*.json"))


def test_dry_run_prints_estimate_and_calls_nothing(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    fake = FakeLLM()
    assert run.main(["--level", "2", "--data", "gsm8k", "--set", "heldout", "--dry-run",
                     "--runs-dir", str(tmp_path / "runs")], llm=fake) == 0
    out = capsys.readouterr().out
    assert "100 questions x 3 repeats" in out and "Estimated $" in out
    assert fake.calls == [] and _runs(tmp_path) == []


def test_limit_run_writes_one_smoke_file(tmp_path, key_env):
    fake = FakeLLM()
    assert run.main(["--level", "1", "--data", "gsm8k", "--set", "main", "--limit", "3", "--repeats", "1", "--yes",
                     "--runs-dir", str(tmp_path / "runs")], llm=fake) == 0
    [path] = _runs(tmp_path)
    r = json.loads(path.read_text(encoding="utf-8"))
    assert path.parent.name == "gsm8k-main" and r["limit"] == 3 and r["partial"] is False
    assert r["level"] == "1" and r["data"] == "gsm8k" and r["model"] == "gpt-6-luna"
    res = r["repeats"][0]["results"]
    assert len(res) == 3 and all(v["outcome"] == "right" for v in res.values())
    assert r["repeats"][0]["scores"]["right"] == 1.0
    assert all(v["calls"][0]["reasoning_tokens"] == 100 for v in res.values())
    assert r["cost_usd"] > 0 and r["prompt"]["format"].startswith("Work it out")


def test_every_prompt_is_its_own_items_prompt_and_level3_sends_schema(tmp_path, key_env):
    fake = FakeLLM()
    run.main(["--level", "3", "--data", "gsm8k", "--set", "main", "--limit", "4", "--repeats", "1", "--yes",
              "--runs-dir", str(tmp_path / "runs")], llm=fake)
    items = load_set("gsm8k", "main")[:4]
    assert sorted(c["prompt"] for c in fake.calls) == sorted(build_prompt(i.question, "3") for i in items)
    assert all(c["json_schema"] == SCHEMA and c["max_tokens"] == 2000 for c in fake.calls)


def test_api_error_is_recorded_and_the_run_goes_on(tmp_path, key_env):
    items = load_set("gsm8k", "main")[:3]
    fake = FakeLLM(fail_on={items[1].question})
    assert run.main(["--level", "2", "--data", "gsm8k", "--set", "main", "--limit", "3", "--repeats", "1", "--yes",
                     "--runs-dir", str(tmp_path / "runs")], llm=fake) == 0
    r = json.loads(_runs(tmp_path)[0].read_text(encoding="utf-8"))
    res = r["repeats"][0]["results"]
    assert res[items[1].id]["outcome"] == "api_error" and "APIConnectionError" in res[items[1].id]["error"]
    assert r["repeats"][0]["scores"]["counts"]["api_error"] == 1 and r["repeats"][0]["scores"]["right"] == 1.0


def test_our_own_bug_stops_the_run(tmp_path, key_env):
    def broken(prompt, **kw):
        raise KeyError("bug")

    with pytest.raises(KeyError):
        run.main(["--level", "1", "--data", "gsm8k", "--set", "main", "--limit", "2", "--repeats", "1", "--yes",
                  "--workers", "1", "--runs-dir", str(tmp_path / "runs")], llm=broken)
    [path] = _runs(tmp_path)  # still saved, marked partial
    assert json.loads(path.read_text(encoding="utf-8"))["partial"] is True


def test_budget_passed_mid_repeat_marks_partial_and_skips(tmp_path, key_env):
    fake = FakeLLM(output_tokens=1_500_000)  # $0.75 per call at gpt-6-luna prices
    run.main(["--level", "1", "--data", "gsm8k", "--set", "main", "--limit", "3", "--repeats", "1", "--yes",
              "--workers", "1", "--budget", "1.0", "--runs-dir", str(tmp_path / "runs")], llm=fake)
    r = json.loads(_runs(tmp_path)[0].read_text(encoding="utf-8"))
    outs = [v["outcome"] for v in r["repeats"][0]["results"].values()]
    assert r["partial"] is True and outs.count("skipped") == 1 and len(fake.calls) == 2


def test_estimate_over_budget_refuses(tmp_path, key_env):
    fake = FakeLLM()
    assert run.main(["--level", "1", "--data", "gsm8k", "--set", "heldout", "--budget", "0.0001", "--yes",
                     "--runs-dir", str(tmp_path / "runs")], llm=fake) == 2
    assert fake.calls == []


def test_estimate_formula():
    items = load_set("gsm8k", "main")
    est = run.estimate_cost_usd(items, "1", 3, "gpt-6-luna")
    by_hand = sum(((600 + len(i.question)) / 4 + 100) * 0.10 + 1000 * 0.50 for i in items) * 3 / 1e6
    assert est == pytest.approx(by_hand)


def test_measured_estimate_uses_newest_smoke_run_of_level_and_data(tmp_path, key_env):
    runs = tmp_path / "runs"
    run.main(["--level", "1", "--data", "gsm8k", "--set", "main", "--limit", "2", "--repeats", "1", "--yes",
              "--runs-dir", str(runs)], llm=FakeLLM())
    per_call = json.loads(_runs(tmp_path)[0].read_text(encoding="utf-8"))["cost_usd"] / 2
    assert run.measured_estimate("1", "gsm8k", 100, 3, runs) == pytest.approx(per_call * 300 * 1.5)
    assert run.measured_estimate("2", "gsm8k", 100, 3, runs) is None
    assert run.measured_estimate("1", "lastletter", 100, 3, runs) is None


def test_smoke_run_only_on_main_set(tmp_path, key_env):  # review fix 2
    fake = FakeLLM()
    assert run.main(["--level", "1", "--data", "gsm8k", "--set", "heldout", "--limit", "5", "--repeats", "1",
                     "--yes", "--runs-dir", str(tmp_path / "runs")], llm=fake) == 2
    assert fake.calls == [] and _runs(tmp_path) == []


def test_model_is_pinned_whatever_the_env_says(tmp_path, key_env, monkeypatch):  # review fix 4
    monkeypatch.setenv("CLAIMS_MODEL", "claude-haiku-5-5")
    fake = FakeLLM()
    run.main(["--level", "1", "--data", "gsm8k", "--set", "main", "--limit", "1", "--repeats", "1", "--yes",
              "--runs-dir", str(tmp_path / "runs")], llm=fake)
    assert fake.calls and {c["model"] for c in fake.calls} == {"gpt-6-luna"}  # the model actually called
    assert json.loads(_runs(tmp_path)[0].read_text(encoding="utf-8"))["model"] == "gpt-6-luna"
