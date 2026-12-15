"""Where topic 13 keeps its files. The NDAs, statements and key come from topic 02 through ndaflow.data."""

from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = TOPIC_DIR / "data"
RUNS_DIR = TOPIC_DIR / "runs"
CHARTS_DIR = TOPIC_DIR / "charts"
