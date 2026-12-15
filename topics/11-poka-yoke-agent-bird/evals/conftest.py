"""Topic 11's tests reuse topic 09's test helpers (FakeLLM, two tiny SQLite databases)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "09-agentic-patterns-bird" / "evals"))
