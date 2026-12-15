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
    "Cite evidence as contract:span, for example C99:12 for span 12 of a contract C99. Answer with one block:\n"
    "<answer><label>entailment, contradiction or not_mentioned</label>"
    "<evidence>contract:span, contract:span, ... or none</evidence></answer>"
)


def system_text(pack: Pack) -> str:
    return "\n\n".join([ROLE, "Below is a pack of NDAs. Each contract starts with its code; each span starts with its "
                        "number inside that contract.", LABEL_RULES, ANSWER_FORMAT, "# The pack", pack.text])


def question_text(pack: Pack, statement: Statement) -> str:
    return f"Contract {pack.target_code}: {statement.text}"


_TOKEN = re.compile(r"C(\d{1,3})|(\d+)\s*-\s*(\d+)|(\d+)")
MAX_RANGE = 30


def _raw_cites(evidence: str, target: str) -> list[tuple[str, int]]:
    """Left to right: a contract code sets the current contract (the asked one until a code appears); each number
    or a-b range after it belongs to that contract. Text in parentheses (section numbers) is ignored."""
    current, out = target, []
    for code, a, b, n in _TOKEN.findall(re.sub(r"\([^)]*\)", " ", evidence)):
        if code:
            current = f"C{int(code):02d}"
        elif n:
            out.append((current, int(n)))
        elif 0 <= int(b) - int(a) <= MAX_RANGE:
            out += [(current, i) for i in range(int(a), int(b) + 1)]
        else:
            out += [(current, int(a)), (current, int(b))]
    return out


def read_answer(text: str, pack: Pack) -> dict:
    """{"label", "cites": [[code, span id], ...], "dropped"}. Cites to spans or contracts that don't exist are
    dropped and counted; not_mentioned keeps no cites. No readable label: "error"."""
    block = extract_xml(text, "answer")
    label = read_label(block) if block else None
    if label is None:
        return {"label": "error", "cites": [], "dropped": 0}
    if label == "not_mentioned":
        return {"label": label, "cites": [], "dropped": 0}
    valid = {code: {i for i, _ in slot} for code, slot in zip(pack.codes, pack.slots)}
    cites, dropped = [], 0
    for code, span in _raw_cites(extract_xml(block, "evidence"), pack.target_code):
        if code in valid and span in valid[code]:
            if [code, span] not in cites:
                cites.append([code, span])
        else:
            dropped += 1
    return {"label": label, "cites": cites, "dropped": dropped}


def majority_label(key: dict[str, dict[str, Answer]]) -> str:
    counts = Counter(a.label for answers in key.values() for a in answers.values())
    return max(LABELS, key=lambda lab: (counts[lab], -LABELS.index(lab)))
