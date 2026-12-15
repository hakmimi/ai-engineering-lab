"""The one prompt: a task line, the question, one format part. Only the format part changes between levels, and
levels 2 and 3 share it word for word (the .txt critique: same words except the format)."""

from __future__ import annotations

LEVELS = ("1", "2", "3")
NAMES = {"1": "1 · free text", "2": "2 · JSON by instruction", "3": "3 · strict JSON schema"}

TASK_LINE = "Solve the problem below."
_JSON = ("Work it out step by step. Reply with only a JSON object with two keys, in this order: "
         "`reasoning` (your working) and `answer` (the final answer only).")
FORMAT = {
    "1": "Work it out step by step, then end with one last line: `Answer: <the final answer only>`.",
    "2": _JSON,
    "3": _JSON,  # the API also enforces SCHEMA
}

# Level 3 only. Reasoning first, as both articles do; `answer` is a string at every level, so one scorer reads all.
SCHEMA = {
    "name": "answer",
    "schema": {
        "type": "object",
        "properties": {"reasoning": {"type": "string"}, "answer": {"type": "string"}},
        "required": ["reasoning", "answer"],
        "additionalProperties": False,
    },
}


def build_prompt(question: str, level: str) -> str:
    return f"{TASK_LINE}\n\n{question}\n\n{FORMAT[level]}"
