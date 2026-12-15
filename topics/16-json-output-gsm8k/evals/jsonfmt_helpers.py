"""Tiny fake raw files for offline tests (the real ones live in the git-ignored data/raw/)."""

from __future__ import annotations

import json
from pathlib import Path

from jsonfmt.data import sha256

WORDS = ["Ann", "Bob", "Cid", "Dee", "Eve", "Fay", "Gus", "Hal", "Ivy", "Jon", "Kim", "Lou"]


def ll_row(i: int, salt: str) -> dict:
    words = [WORDS[(i + k) % len(WORDS)] + salt for k in range(4)]
    return {"question": f'Take the last letters of each words in "{" ".join(words)}" and concatenate them.',
            "answer": "".join(w[-1].lower() for w in words)}


def make_raw(raw: Path, n_gsm: int = 400, n_train: int = 80, n_test: int = 120, shared: int = 0) -> dict[str, str]:
    """Writes the three raw files; `shared` train rows copy a test question. Returns name -> sha256."""
    raw.mkdir(parents=True, exist_ok=True)
    gsm = [{"question": f"Tom has {i} apples and buys {i + 1} more. How many?", "answer": f"{i} + {i + 1}\n#### {2 * i + 1:,}"}
           for i in range(n_gsm)]
    (raw / "test.jsonl").write_text("".join(json.dumps(r) + "\n" for r in gsm), encoding="utf-8")
    test = [ll_row(i, "t" + str(i)) for i in range(n_test)]
    train = [ll_row(i, "r" + str(i)) for i in range(n_train)]
    for k in range(shared):
        train[k] = dict(test[k])
    (raw / "lastletter-test.json").write_text(json.dumps(test), encoding="utf-8")
    (raw / "lastletter-train.json").write_text(json.dumps(train), encoding="utf-8")
    return {name: sha256(raw / name) for name in ("test.jsonl", "lastletter-test.json", "lastletter-train.json")}
