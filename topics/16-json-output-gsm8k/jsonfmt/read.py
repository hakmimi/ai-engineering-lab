"""Reading the final answer out of a reply.

strict_read: what each level asked for. Level 1: the last `Answer:` line. Levels 2 and 3: the whole reply is a JSON
object with an `answer` key. Anything else is "format broken" (None), kept apart, never scored as wrong.
lenient_read: one reader for every level (the .txt point about parsers): an `answer` key anywhere, else an
"answer:" line anywhere (any case, markdown stripped), else the last number (GSM8K) or last 4-letter word (Last Letter).
"""

from __future__ import annotations

import json
import re

_ANSWER_LINE = re.compile(r"^[ \t]*Answer:[ \t]*(.+?)[ \t]*$", re.MULTILINE)
_LOOSE_LINE = re.compile(r"answer\s*[:：]\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
_KEY = re.compile(r'"answer"\s*:\s*(?:"((?:[^"\\]|\\.)*)"|(-?[\d.,]+))')
_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_WORD4 = re.compile(r"\b[A-Za-z]{4}\b")
_PLAIN_NUMBER = re.compile(r"^-?(\d+\.?\d*|\.\d+)$")


def _as_text(v) -> str:
    return v if isinstance(v, str) else json.dumps(v)


def strict_read(level: str, text: str) -> str | None:
    if level == "1":
        found = _ANSWER_LINE.findall(text or "")
        return found[-1] if found else None
    try:
        obj = json.loads((text or "").strip())
    except ValueError:
        return None
    if isinstance(obj, dict) and "answer" in obj:
        return _as_text(obj["answer"])
    return None


def _json_answer(text: str) -> str | None:
    body = re.sub(r"```(?:json)?", "", text)
    start, end = body.find("{"), body.rfind("}")
    if 0 <= start < end:
        try:
            obj = json.loads(body[start:end + 1])
            if isinstance(obj, dict) and "answer" in obj:
                return _as_text(obj["answer"])
        except ValueError:
            pass
    found = _KEY.findall(body)
    if found:
        s, n = found[-1]
        return s if s or not n else n
    return None


def _last(pattern: re.Pattern, text: str) -> str | None:
    found = pattern.findall(text or "")
    return found[-1] if found else None


def lenient_read(dataset: str, text: str) -> str | None:
    text = text or ""
    value = _json_answer(text)
    if value is None:
        value = _last(_LOOSE_LINE, re.sub(r"[*_]", "", text))
    if value is not None:
        if dataset == "gsm8k":
            if norm(dataset, value) is not None:
                return value
            without_note = re.sub(r"\s+\([^()]*\)\s*$", "", value)
            return _last(_NUMBER, without_note) or value
        if norm(dataset, value) is None or not re.fullmatch(r"[a-z]{4}", norm(dataset, value)):
            return _last(_WORD4, value) or value
        return value
    return _last(_NUMBER, text) if dataset == "gsm8k" else _last(_WORD4, text)


def norm(dataset: str, s: str | None) -> str | None:
    if s is None:
        return None
    if dataset == "gsm8k":
        value = s.strip().strip("$").strip()
        value = re.sub(r"\\boxed\{([^{}]+)\}", r"\1", value)
        value = value.removeprefix(r"\(").removesuffix(r"\)")
        t = re.sub(r"[,$\s]", "", value.strip("*_\x60").removesuffix("."))
        if not _PLAIN_NUMBER.match(t):
            return None
        x = float(t)
        return str(int(x)) if x.is_integer() else str(x)
    value = s.strip().removesuffix(".").strip("*_")
    value = value.removeprefix(r"\(").removesuffix(r"\)")
    t = re.sub(r"[\s\"'\x60]", "", value).lower()
    return t or None


def same(dataset: str, answer: str | None, key: str) -> bool:
    a = norm(dataset, answer)
    return a is not None and a == norm(dataset, key)
