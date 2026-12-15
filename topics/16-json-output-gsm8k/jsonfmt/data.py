"""Load a set and its key.

GSM8K (MIT): questions and key are committed (data/gsm8k_questions.json, data/key.json).
Last Letter (no licence): only row numbers are committed (data/sets.json); question and key are read from the
git-ignored raw file at load time, after its SHA-256 is checked.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from jsonfmt.paths import DATA_DIR, RAW_DIR, RAW_FILES

DATASETS = ("gsm8k", "lastletter")
SETS = ("main", "heldout")


@dataclass(frozen=True)
class Item:
    """What the run code may send: an opaque id and the question. No answer field."""

    id: str
    question: str


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_raw(name: str, raw_dir: Path = RAW_DIR, raw_files: dict = RAW_FILES) -> None:
    got = sha256(raw_dir / name)
    if got != raw_files[name]:
        raise ValueError(f"{name}: checksum {got} is not the pinned {raw_files[name]}")


def read_raw(name: str, raw_dir: Path = RAW_DIR, raw_files: dict = RAW_FILES) -> list[dict]:
    """The rows of a pinned raw file, checksum checked first. Data only: parsed as JSON, nothing executed."""
    check_raw(name, raw_dir, raw_files)
    text = (raw_dir / name).read_text(encoding="utf-8")
    if name.endswith(".jsonl"):
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def _entries(dataset: str, set_name: str, data_dir: Path) -> list[dict]:
    if dataset not in DATASETS or set_name not in SETS:
        raise ValueError(f"unknown set {dataset}-{set_name}")
    return json.loads((data_dir / "sets.json").read_text(encoding="utf-8"))[f"{dataset}-{set_name}"]


def _lastletter_rows(entries: list[dict], raw_dir: Path, raw_files: dict) -> list[dict]:
    files = {name: read_raw(name, raw_dir, raw_files) for name in sorted({e["file"] for e in entries})}
    return [files[e["file"]][e["row"]] for e in entries]


def load_set(dataset: str, set_name: str, data_dir: Path = DATA_DIR, raw_dir: Path = RAW_DIR,
             raw_files: dict = RAW_FILES) -> list[Item]:
    entries = _entries(dataset, set_name, data_dir)
    if dataset == "gsm8k":
        questions = json.loads((data_dir / "gsm8k_questions.json").read_text(encoding="utf-8"))
        return [Item(e["id"], questions[e["id"]]) for e in entries]
    rows = _lastletter_rows(entries, raw_dir, raw_files)
    return [Item(e["id"], r["question"]) for e, r in zip(entries, rows)]


def load_key(dataset: str, set_name: str, data_dir: Path = DATA_DIR, raw_dir: Path = RAW_DIR,
             raw_files: dict = RAW_FILES) -> dict[str, str]:
    """id -> answer, written by the dataset's authors. Never sent to the model."""
    entries = _entries(dataset, set_name, data_dir)
    if dataset == "gsm8k":
        key = json.loads((data_dir / "key.json").read_text(encoding="utf-8"))
        return {e["id"]: key[e["id"]] for e in entries}
    rows = _lastletter_rows(entries, raw_dir, raw_files)
    return {e["id"]: str(r["answer"]) for e, r in zip(entries, rows)}
