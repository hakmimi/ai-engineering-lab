r"""5c, the control for topic 06's level 5j: level 5's 7 picks plus ranks 21-23 of level 5's own search (summary
cards), so 10 tables like 5j, also from outside the 20 the LLM saw. If 5j beats 5c, the gain is the join links,
not just handing over 3 more tables. Free: answers from topic 06's saved level-5 runs, embeddings from its cache.

    python -m tablesearch.control      # writes data/next3_summary.json (cache only, no API calls)
"""

from __future__ import annotations

import json
import sys

from tablefind.cards import summary_card
from tablefind.data import SETS, load_questions, load_summaries, load_tables
from tablefind.embed import Embedder, normalize
from tablefind.joins import next_after_shortlist
from tablesearch.paths import CACHE06_DIR, DATA_DIR


def next3_summary(tables, summaries: dict[str, str], questions, embedder) -> dict[str, list[str]]:
    ids = [t.id for t in tables]
    vecs = [normalize(v) for v in embedder.embed([summary_card(t, summaries[t.id]) for t in tables])]
    qvecs = embedder.embed([q.text for q in questions])
    return {q.qid: next_after_shortlist(v, vecs, ids, normalized=True) for q, v in zip(questions, qvecs)}


def main() -> int:
    embedder = Embedder(CACHE06_DIR, cache_only=True)
    questions = [q for s in SETS for q in load_questions(s)]
    out = next3_summary(load_tables(), load_summaries(), questions, embedder)
    (DATA_DIR / "next3_summary.json").write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Wrote next3_summary.json for {len(out)} questions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
