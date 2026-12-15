"""The prompt (fixed text, then the pack, then the question) and reading the answer.

The fixed text and the pack go in llm_call's cached_system part, so a pack's 17 questions share one cacheable prefix;
the question is the only thing after it.
"""

from __future__ import annotations

import re
from collections import Counter

from contextrot.packs import Pack
from ndaflow.levels import read_label
from ndaflow.models import LABELS, Answer, Statement
from ndaflow.prompts import LABEL_RULES, ROLE
from shared.llm import extract_xml

ANSWER_TOKENS = 4000

ANSWER_FORMAT = (
    "## Answer format\n"
    "Each question names one contract from the pack and one statement. Judge only that contract. "
    "Cite evidence as contract:span, for example C07:12. Answer with one block:\n"
    "<answer><label>entailment, contradiction or not_mentioned</label>"
    "<evidence>C07:12, C07:14, or none</evidence></answer>"
)


def system_text(pack: Pack) -> str:
    return "\n\n".join([ROLE, "Below is a pack of NDAs. Each contract starts with its code; each span starts with its "
                        "number inside that contract.", LABEL_RULES, ANSWER_FORMAT, "# The pack", pack.text])


def question_text(pack: Pack, statement: Statement) -> str:
    return f"Contract {pack.target_code}: {statement.text}"


_CITE = re.compile(r"(?:C(\d{1,2})\s*[:\-.]\s*)?(\d+)")


def read_answer(text: str, pack: Pack) -> dict:
    """{"label", "cites": [[code, span id], ...]}. A bare number is a span of the asked contract; cites to spans or
    contracts that don't exist are dropped; not_mentioned keeps no cites. No readable label: "error"."""
    block = extract_xml(text, "answer")
    label = read_label(block) if block else None
    if label is None:
        return {"label": "error", "cites": []}
    if label == "not_mentioned":
        return {"label": label, "cites": []}
    valid = {code: {i for i, _ in slot} for code, slot in zip(pack.codes, pack.slots)}
    cites = []
    for code_n, span in _CITE.findall(extract_xml(block, "evidence")):
        code = f"C{int(code_n):02d}" if code_n else pack.target_code
        cite = [code, int(span)]
        if code in valid and cite[1] in valid[code] and cite not in cites:
            cites.append(cite)
    return {"label": label, "cites": cites}


def majority_label(key: dict[str, dict[str, Answer]]) -> str:
    counts = Counter(a.label for answers in key.values() for a in answers.values())
    return max(LABELS, key=lambda lab: (counts[lab], -LABELS.index(lab)))
