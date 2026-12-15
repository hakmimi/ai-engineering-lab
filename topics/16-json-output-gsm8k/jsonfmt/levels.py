"""One call per question. The model sees build_prompt(question) only: no id, no key."""

from __future__ import annotations

from jsonfmt.data import Item
from jsonfmt.prompts import SCHEMA, build_prompt
from shared.llm import Tracker

MAX_OUTPUT_TOKENS = 2000  # reasoning tokens count inside it; an answer that reaches it is "cut off"


def ask(item: Item, level: str, *, llm, model: str, tracker: Tracker) -> str:
    return llm(build_prompt(item.question, level), model=model, label=f"level-{level}", tracker=tracker,
               max_tokens=MAX_OUTPUT_TOKENS, json_schema=SCHEMA if level == "3" else None)
