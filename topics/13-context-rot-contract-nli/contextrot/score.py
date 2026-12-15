"""Score one repeat against the lawyers' key. API failures and unreadable answers are counted apart, never as wrong."""

from __future__ import annotations

from ndaflow.models import Answer


def _share(vals: list[bool]):
    return sum(vals) / len(vals) if vals else None


def score_repeat(results: dict[str, dict], key: dict[str, Answer], target_code: dict[str, str]) -> dict:
    """results[qid] = {"label", "cites", "error"}; qid = "doc_id:statement id".
    label_right / wrong_contract: over readable answers. evidence_found: readable answers whose gold has evidence,
    with at least one cite to a gold span of the target contract."""
    failed = [q for q, r in results.items() if r.get("error")]
    readable = [q for q, r in results.items() if not r.get("error") and r["label"] != "error"]
    with_gold = [q for q in readable if key[q].evidence]
    return {
        "n": len(readable),
        "label_right": _share([results[q]["label"] == key[q].label for q in readable]),
        "evidence_found": _share([any(c == target_code[q] and s in key[q].evidence for c, s in results[q]["cites"])
                                  for q in with_gold]),
        "wrong_contract": _share([any(c != target_code[q] for c, _ in results[q]["cites"]) for q in readable]),
        "unreadable": len(results) - len(failed) - len(readable),
        "failed": len(failed),
    }


def consistency(repeats: list[dict[str, dict]]):
    """Share of questions that got the same label in every repeat (questions failed in any repeat left out)."""
    if len(repeats) < 2:
        return None
    qids = [q for q in repeats[0] if all(q in r and not r[q].get("error") for r in repeats)]
    return _share([len({r[q]["label"] for r in repeats}) == 1 for q in qids])
