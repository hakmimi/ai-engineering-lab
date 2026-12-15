"""One-off: draw the four sets from the pinned raw files (data/raw/, git-ignored).

    python -m jsonfmt.build_data

Split first, then draw, seed 2026. GSM8K test.jsonl is shuffled once and cut in two halves: main 60 from the first,
held-out 100 from the second. Last Letter: main 50 from train.json (rows whose question is also in test.json are
left out), held-out 100 from test.json. Writes sets.json (row numbers), gsm8k_questions.json and key.json (GSM8K only;
Last Letter has no licence, so none of its text is written) and build_log.json.
"""

from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

from jsonfmt.data import read_raw
from jsonfmt.paths import DATA_DIR, RAW_DIR, RAW_FILES

SEED = 2026
SIZES = {"gsm8k-main": 60, "gsm8k-heldout": 100, "lastletter-main": 50, "lastletter-heldout": 100}
PREFIX = {"gsm8k-main": "gm", "gsm8k-heldout": "gh", "lastletter-main": "lm", "lastletter-heldout": "lh"}


def gsm8k_answer(solution: str) -> str:
    if "####" not in solution:
        raise ValueError("no #### line")
    return solution.rsplit("####", 1)[1].strip()


def draw(rows: list[int], n: int, seed: int) -> list[int]:
    if len(rows) < n:
        raise ValueError(f"only {len(rows)} rows, need {n}")
    return sorted(random.Random(seed).sample(sorted(rows), n))


def split_and_draw(rows: int | list[int], n_main: int, n_held: int, seed: int = SEED) -> tuple[list[int], list[int]]:
    """rows: a row count or the usable row numbers. Shuffled once by seed, cut in two halves, then drawn."""
    rows = list(range(rows)) if isinstance(rows, int) else sorted(rows)
    random.Random(seed).shuffle(rows)
    n_rows = len(rows)
    half = n_rows // 2
    return draw(rows[:half], n_main, seed), draw(rows[half:], n_held, seed + 1)


def lastletter_expected(question: str) -> str | None:
    """The last letters of the quoted words, lower case: a mechanical check of the published key (never a new key)."""
    m = re.search(r'"([^"]+)"', question)
    return "".join(w[-1].lower() for w in m.group(1).split()) if m else None


def _entries(name: str, file: str, rows: list[int]) -> list[dict]:
    width = 2 if SIZES[name] < 100 else 3
    return [{"id": f"{PREFIX[name]}{k + 1:0{width}d}", "file": file, "row": r} for k, r in enumerate(rows)]


def main(raw_dir: Path = RAW_DIR, data_dir: Path = DATA_DIR, raw_files: dict = RAW_FILES) -> int:
    data_dir.mkdir(parents=True, exist_ok=True)
    gsm = read_raw("test.jsonl", raw_dir, raw_files)
    ll_test = read_raw("lastletter-test.json", raw_dir, raw_files)
    ll_train = read_raw("lastletter-train.json", raw_dir, raw_files)
    log = {"seed": SEED, "raw_files": {}, "rows": {"test.jsonl": len(gsm), "lastletter-test.json": len(ll_test),
                                                    "lastletter-train.json": len(ll_train)},
           "skipped": {name: [] for name in SIZES}, "pools": {}}
    for name in raw_files:
        log["raw_files"][name] = {"sha256": raw_files[name], "bytes": (raw_dir / name).stat().st_size}

    # GSM8K: rows without a #### answer can't be scored; they are left out before the split (logged)
    usable = []
    for i, r in enumerate(gsm):
        try:
            gsm8k_answer(r["answer"])
            usable.append(i)
        except ValueError as exc:
            log["skipped"]["gsm8k-main"].append({"row": i, "reason": str(exc)})
    g_main, g_held = split_and_draw(usable, SIZES["gsm8k-main"], SIZES["gsm8k-heldout"], SEED)
    log["pools"]["gsm8k"] = {"main_half": len(usable) // 2, "heldout_half": len(usable) - len(usable) // 2}
    sets = {"gsm8k-main": _entries("gsm8k-main", "test.jsonl", g_main),
            "gsm8k-heldout": _entries("gsm8k-heldout", "test.jsonl", g_held)}

    # Last Letter: a train question that also sits in test.json never goes into main
    test_qs = {r["question"] for r in ll_test}
    train_rows = []
    for i, r in enumerate(ll_train):
        if r["question"] in test_qs:
            log["skipped"]["lastletter-main"].append({"row": i, "reason": "question also in test.json"})
        else:
            train_rows.append(i)
    log["pools"]["lastletter"] = {"main": len(train_rows), "heldout": len(ll_test)}
    sets["lastletter-main"] = _entries("lastletter-main", "lastletter-train.json",
                                       draw(train_rows, SIZES["lastletter-main"], SEED))
    sets["lastletter-heldout"] = _entries("lastletter-heldout", "lastletter-test.json",
                                          draw(list(range(len(ll_test))), SIZES["lastletter-heldout"], SEED + 1))

    check = {"checked": 0, "match": 0, "mismatches": []}
    for file, rows in (("lastletter-train.json", ll_train), ("lastletter-test.json", ll_test)):
        for i, r in enumerate(rows):
            check["checked"] += 1
            if lastletter_expected(r["question"]) == str(r["answer"]).strip().lower():
                check["match"] += 1
            else:
                check["mismatches"].append({"file": file, "row": i})
    log["lastletter_key_check"] = check

    questions = {e["id"]: gsm[e["row"]]["question"] for name in ("gsm8k-main", "gsm8k-heldout") for e in sets[name]}
    key = {e["id"]: gsm8k_answer(gsm[e["row"]]["answer"]) for name in ("gsm8k-main", "gsm8k-heldout") for e in sets[name]}
    dump = lambda obj: json.dumps(obj, indent=1, ensure_ascii=False) + "\n"
    (data_dir / "sets.json").write_text(dump(sets), encoding="utf-8")
    (data_dir / "gsm8k_questions.json").write_text(dump(questions), encoding="utf-8")
    (data_dir / "key.json").write_text(dump(key), encoding="utf-8")
    (data_dir / "build_log.json").write_text(dump(log), encoding="utf-8")
    for name, entries in sets.items():
        print(f"{name}: {len(entries)} items; skipped {len(log['skipped'][name])}")
    print(f"Last Letter key check: {check['match']} of {check['checked']} match the quoted words' last letters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
