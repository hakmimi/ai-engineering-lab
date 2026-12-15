import pytest

from jsonfmt.score import score_answer, score_repeat


def sa(text, key="7", level="1", out=300, error="", dataset="gsm8k"):
    return score_answer(dataset, level, text, key, output_tokens=out, error=error)


def test_right_and_wrong():
    assert sa("x\nAnswer: 7")["outcome"] == "right"
    r = sa("x\nAnswer: 8")
    assert r["outcome"] == "wrong" and r["right"] is False and r["right_lenient"] is False


def test_cut_off_is_kept_apart_even_with_a_good_answer():
    r = sa("x\nAnswer: 7", out=2000)
    assert r["outcome"] == "cut_off" and r["right"] is False and r["right_lenient"] is None


def test_empty_reply_and_api_error_kept_apart():
    assert sa("   ")["outcome"] == "empty"
    r = sa("", error="APIError: boom")
    assert r["outcome"] == "api_error" and r["right_lenient"] is None


def test_format_broken_is_not_wrong_but_lenient_can_be_right():
    r = sa("```json\n{\"reasoning\": \"x\", \"answer\": \"7\"}\n```", level="2")
    assert r["outcome"] == "format_broken" and r["right"] is False and r["right_lenient"] is True
    assert r["strict"] is None and r["lenient"] == "7"


def _res(outcome, right_lenient=None, out=100, reasoning=60, cost=0.001, seconds=2.0):
    calls = [] if outcome == "skipped" else [{"output_tokens": out, "reasoning_tokens": reasoning}]
    return {"outcome": outcome, "right_lenient": right_lenient, "calls": calls, "cost_usd": cost, "seconds": seconds}


def test_score_repeat_math():
    results = {"a": _res("right", True), "b": _res("wrong", False), "c": _res("format_broken", True),
               "d": _res("cut_off", out=2000, reasoning=1900), "e": _res("api_error", cost=0.0)}
    results["e"]["calls"] = []
    s = score_repeat(results)
    assert s["n"] == 5 and s["counts"]["right"] == 1 and s["counts"]["api_error"] == 1
    assert s["right"] == pytest.approx(0.5)          # right / (right + wrong): format broken kept apart
    assert s["right_all"] == pytest.approx(0.2)      # right / every item
    assert s["right_lenient"] == pytest.approx(2 / 3)  # over right + wrong + format broken
    assert s["format_broken"] == pytest.approx(0.2)
    assert s["reasoning_tokens"] == pytest.approx((60 * 3 + 1900) / 4)
    assert s["visible_tokens"] == pytest.approx((40 * 3 + 100) / 4)
    assert s["cost"] == pytest.approx(0.004 / 5) and s["seconds"] == pytest.approx(2.0)


def test_score_repeat_no_answers_gives_none_rates():
    s = score_repeat({"a": _res("api_error")})
    assert s["right"] is None and s["right_lenient"] is None and s["right_all"] == 0.0


def test_bold_value_is_right_and_parser_gap_is_counted():  # review fix 1
    assert sa("x\nAnswer: **7**")["outcome"] == "right"
    results = {"a": _res("right", True), "b": _res("wrong", True), "c": _res("format_broken", True),
               "d": _res("wrong", False)}
    assert score_repeat(results)["lenient_only"] == 2
