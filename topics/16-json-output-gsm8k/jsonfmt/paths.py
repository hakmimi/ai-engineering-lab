"""Where topic 16 keeps its files, and the pinned raw files (git-ignored, untrusted data: read only, never run)."""

from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = TOPIC_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
RUNS_DIR = TOPIC_DIR / "runs"
CHARTS_DIR = TOPIC_DIR / "charts"

# local name -> SHA-256 of the file downloaded 2026-12-15 from the pinned URL (see data/NOTICE.md)
RAW_FILES = {
    "test.jsonl": "3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14",
    "lastletter-test.json": "60495b96896bc6fc0b7f758cc209af2ea976334562670e40c6c31f81d35b06ec",
    "lastletter-train.json": "50726a0d6fd1382e7c2bef27a8414351a5e47bdc561798450750f482961e4bf8",
}
