"""Where topic 12 keeps its files. Questions, tables, key and topic 06's runs come through tablefind."""

from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = TOPIC_DIR / "data"
RUNS_DIR = TOPIC_DIR / "runs"
CHARTS_DIR = TOPIC_DIR / "charts"
RUNS06_DIR = TOPIC_DIR.parent / "06-text-to-sql-table-retrieval" / "runs"
CACHE06_DIR = TOPIC_DIR.parent / "06-text-to-sql-table-retrieval" / "cache"
