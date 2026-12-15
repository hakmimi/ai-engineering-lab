"""The only prompt text that differs from topic 09's agent. Everything else is topic 09's AGENT_INTRO, word for word."""

from __future__ import annotations

from agentflow.prompts import AGENT_INTRO

_LIST_OLD = "These are all its tables, as database.table with their columns:"
_LIST_NEW = "These are all its tables, grouped by database, with their columns. Use table names as they are, without the database name:"
_ANSWER_OLD = "gives your final query and ends the task"
ANSWER_DOC_CHECKED = ("runs your final query first: if it fails you see the error and keep going; "
                      "if it runs, it is your answer and the task ends")
assert _LIST_OLD in AGENT_INTRO and _ANSWER_OLD in AGENT_INTRO  # topic 09's text changed: fix these lines first

ANSWER_REJECTED = "Your answer was not accepted, because the query failed:\n{error}\nFix it and answer again."


def render_real_cards(cards) -> str:
    """Level 5n's table list: one block per database, real table names only (never `database.table`)."""
    lines = []
    for db in sorted({c.db_id for c in cards}):
        lines.append(f"-- database: {db}")
        lines += [f"{c.table}: " + ", ".join(f"{n} {t}".strip() for n, t in c.columns) for c in cards if c.db_id == db]
    return "\n".join(lines)


def agent_intro(real_names: bool, checked: bool) -> str:
    """Topic 09's AGENT_INTRO with only the requested changes. Still has {cards} and {max_steps} to fill."""
    text = AGENT_INTRO.replace(_LIST_OLD, _LIST_NEW) if real_names else AGENT_INTRO
    return text.replace(_ANSWER_OLD, ANSWER_DOC_CHECKED) if checked else text


AGENT_INTRO_REAL = agent_intro(real_names=True, checked=False)
