"""One answer -> one outcome; one repeat -> rates. API errors, cut-offs, empty replies and broken formats are kept
apart, never counted as wrong."""

from __future__ import annotations

from jsonfmt.levels import MAX_OUTPUT_TOKENS
from jsonfmt.read import lenient_read, same, strict_read

OUTCOMES = ("right", "wrong", "format_broken", "cut_off", "empty", "api_error", "skipped")
KEPT_APART = ("cut_off", "empty", "api_error", "skipped")


def score_answer(dataset: str, level: str, text: str, key: str, *, output_tokens: int, error: str) -> dict:
    if error:
        outcome = "api_error"
    elif output_tokens >= MAX_OUTPUT_TOKENS:
        outcome = "cut_off"
    elif not (text or "").strip():
        outcome = "empty"
    else:
        outcome = None
    if outcome:
        return {"outcome": outcome, "strict": None, "lenient": None, "right": False, "right_lenient": None}
    strict, lenient = strict_read(level, text), lenient_read(dataset, text)
    if strict is None:
        outcome = "format_broken"
    else:
        outcome = "right" if same(dataset, strict, key) else "wrong"
    return {"outcome": outcome, "strict": strict, "lenient": lenient, "right": outcome == "right",
            "right_lenient": same(dataset, lenient, key)}


def _rate(num: int, den: int) -> float | None:
    return num / den if den else None


def _mean(vals: list[float]) -> float | None:
    return sum(vals) / len(vals) if vals else None


def score_repeat(results: dict[str, dict]) -> dict:
    rs = list(results.values())
    counts = {o: sum(r["outcome"] == o for r in rs) for o in OUTCOMES}
    n = len(rs)
    read = counts["right"] + counts["wrong"]
    lenient_pool = [r for r in rs if r["outcome"] in ("right", "wrong", "format_broken")]
    calls = [c for r in rs for c in r.get("calls", [])]
    done = [r for r in rs if r["outcome"] != "skipped"]
    return {
        "n": n,
        "counts": counts,
        "right": _rate(counts["right"], read),
        "right_all": _rate(counts["right"], n),
        "right_lenient": _rate(sum(bool(r["right_lenient"]) for r in lenient_pool), len(lenient_pool)),
        "lenient_only": sum(bool(r["right_lenient"]) and r["outcome"] != "right" for r in lenient_pool),
        "format_broken": _rate(counts["format_broken"], n),
        "reasoning_tokens": _mean([c.get("reasoning_tokens", 0) for c in calls]),
        "visible_tokens": _mean([c["output_tokens"] - c.get("reasoning_tokens", 0) for c in calls]),
        "cost": _mean([r.get("cost_usd", 0.0) for r in done]),
        "seconds": _mean([r.get("seconds", 0.0) for r in done]),
    }
