"""Topic 09's scores per repeat, plus the agent's habits: did it run its final query before answering?"""

from __future__ import annotations

from agentflow import score as af
from agentflow.whatif import ran_before_answering

consistency, rows_hash = af.consistency, af.rows_hash


def _rate(vals: list[bool]):
    return sum(vals) / len(vals) if vals else None


def score_repeat(results: dict, db_of: dict) -> dict:
    """agentflow's keys, plus (agent levels only, API errors left out; the two habits over answered runs only):
    ran_first: the agent itself ran this exact final query with run_sql before answering;
    answered_at_once: it answered on step 1; rejected: answers sent back per question (5g / 5ng)."""
    s = af.score_repeat(results, db_of)
    agent = [o for o in results.values() if not o.get("error") and "trace" in o]
    answered = [o for o in agent if o.get("db") and o.get("sql")]  # a run that hit the step cap has no answer
    gated = [o["rejected"] for o in agent if "rejected" in o]
    s["ran_first"] = _rate([ran_before_answering(o) for o in answered])
    s["answered_at_once"] = _rate([o.get("steps") == 1 for o in answered])
    s["rejected"] = sum(gated) / len(gated) if gated else None
    return s
