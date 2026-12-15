"""The stop 3 sheet: 10 GSM8K + 10 Last Letter main-set items, each exactly as the model sees it (level 1; levels 2
and 3 differ only in the last line), with the published key.

    python -m jsonfmt.spot_check

spot-check.md is committed (GSM8K is MIT). Last Letter has no licence, so its items go to the git-ignored
spot-check-lastletter.local.md; the committed sheet lists only their ids and row numbers.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from jsonfmt.build_data import gsm8k_answer, lastletter_expected
from jsonfmt.data import read_raw, sha256  # noqa: F401  (sha256 re-exported for tests)
from jsonfmt.paths import DATA_DIR, RAW_DIR, RAW_FILES, TOPIC_DIR
from jsonfmt.prompts import FORMAT, build_prompt

SEED = 2026
LOCAL_NAME = "spot-check-lastletter.local.md"


def _sets(data_dir: Path) -> dict:
    return json.loads((data_dir / "sets.json").read_text(encoding="utf-8"))


def gsm8k_rows(data_dir: Path, raw_dir: Path, raw_files: dict | None) -> list[dict]:
    raw = read_raw("test.jsonl", raw_dir, raw_files or RAW_FILES)
    return [{"id": e["id"], "row": e["row"], "question": raw[e["row"]]["question"],
             "solution": raw[e["row"]]["answer"], "key": gsm8k_answer(raw[e["row"]]["answer"])}
            for e in _sets(data_dir)["gsm8k-main"]]


def lastletter_rows(data_dir: Path, raw_dir: Path, raw_files: dict | None) -> list[dict]:
    entries = _sets(data_dir)["lastletter-main"]
    files = {f: read_raw(f, raw_dir, raw_files or RAW_FILES) for f in {e["file"] for e in entries}}
    out = []
    for e in entries:
        r = files[e["file"]][e["row"]]
        expected = lastletter_expected(r["question"])
        out.append({"id": e["id"], "file": e["file"], "row": e["row"], "question": r["question"],
                    "key": str(r["answer"]), "expected": expected,
                    "check": expected == str(r["answer"]).strip().lower()})
    return out


def pick_gsm8k(rows: list[dict]) -> list[dict]:
    """The 5 shortest and the 5 longest worked solutions (a proxy for easiest and hardest)."""
    by_len = sorted(rows, key=lambda r: (len(r["solution"]), r["id"]))
    return sorted(by_len[:5] + by_len[-5:], key=lambda r: r["id"])


def pick_lastletter(rows: list[dict], n: int = 10, seed: int = SEED) -> list[dict]:
    """Every item whose key fails the mechanical check, then a seeded draw from the rest."""
    flagged = [r for r in rows if not r["check"]]
    rest = sorted((r for r in rows if r["check"]), key=lambda r: r["id"])
    picked = flagged[:n] + random.Random(seed).sample(rest, max(0, n - len(flagged)))
    return sorted(picked, key=lambda r: r["id"])


def _block(prompt: str) -> str:
    return "```text\n" + prompt + "\n```"


def render(gsm: list[dict], ll: list[dict]) -> tuple[str, str]:
    head = ["# Topic 16 spot check: 10 GSM8K + 10 Last Letter items from the main set", "",
            "**What to check:** for each **GSM8K** item, is the number in the key the right final answer to the "
            "question? For each **Last Letter** item, is the key the last letters of the four names, in order?", "",
            "Fill in **You** with ✓ (agree) or ✗ (disagree) and add a note for every ✗. The key itself is not changed; "
            "disagreements go in the README's limitations. A ✗ that shows a class of bad items means that class "
            "leaves all sets (and the sets are drawn again), never a single edited label.", "",
            "Each item is shown exactly as the model sees it at level 1. Levels 2 and 3 send the same text with a "
            "different last line:", "", "> " + FORMAT["2"], "",
            f"**Last Letter has no licence**, so its items are not in git: they are in `{LOCAL_NAME}` next to this "
            "file (git-ignored, made by `python -m jsonfmt.spot_check`). Mark them there or here.", "",
            "GSM8K: the 5 main-set items with the shortest worked solution and the 5 with the longest. Last Letter: "
            "every main-set item whose key is not the last letters of the quoted words split at spaces (a two-word "
            "name), then a seeded draw (2026).", "",
            "| # | Item | Group | Dataset says | You | Note |", "|---|---|---|---|---|---|"]
    rows = [f"| {k} | [{g['id']}](#{g['id']}) | GSM8K (test row {g['row']}) | **{g['key']}** |  |  |"
            for k, g in enumerate(gsm, 1)]
    rows += [f"| {k} | {r['id']} | Last Letter ({r['file'].split('-')[1].split('.')[0]} row {r['row']}"
             f"{', two-word name?' if not r['check'] else ''}) | in `{LOCAL_NAME}` |  |  |"
             for k, r in enumerate(ll, len(gsm) + 1)]
    body = []
    for g in gsm:
        body += ["---", "", f"## {g['id']}", "", _block(build_prompt(g["question"], "1")), "",
                 f"Key (GSM8K authors, the number after `####`): **{g['key']}**", "",
                 "The authors' worked solution:", "", _block(g["solution"]), ""]
    public = "\n".join(head + rows + [""] + body)

    lhead = ["# Topic 16 spot check, Last Letter part (local only: not in git, the dataset has no licence)", "",
             "| # | Item | Dataset says | Last letters of the words | You | Note |", "|---|---|---|---|---|---|"]
    lrows = [f"| {k} | [{r['id']}](#{r['id']}) | **{r['key']}** | {r['expected']}"
             f"{'' if r['check'] else ' (does not match)'} |  |  |" for k, r in enumerate(ll, len(gsm) + 1)]
    lbody = []
    for r in ll:
        note = ("matches the last letters of the quoted words" if r["check"] else
                f"does not match the last letters of the quoted words split at spaces ({r['expected']}): "
                "one of the names has two words")
        lbody += ["---", "", f"## {r['id']}", "", f"`{r['file']}` row {r['row']}", "",
                  _block(build_prompt(r["question"], "1")), "", f"Key (published): **{r['key']}**. Check: {note}.", ""]
    return public, "\n".join(lhead + lrows + [""] + lbody)


def main(data_dir: Path = DATA_DIR, raw_dir: Path = RAW_DIR, raw_files: dict | None = None,
         out_dir: Path = TOPIC_DIR) -> int:
    gsm = pick_gsm8k(gsm8k_rows(data_dir, raw_dir, raw_files))
    ll = pick_lastletter(lastletter_rows(data_dir, raw_dir, raw_files))
    public, local = render(gsm, ll)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "spot-check.md").write_text(public, encoding="utf-8")
    (out_dir / LOCAL_NAME).write_text(local, encoding="utf-8")
    print(f"Wrote spot-check.md ({len(gsm)} GSM8K) and {LOCAL_NAME} ({len(ll)} Last Letter, "
          f"{sum(not r['check'] for r in ll)} with a two-word name)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
