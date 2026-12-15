import pytest

from contextrot.score import consistency, score_repeat
from ndaflow.models import Answer

KEY = {"d1:nda-1": Answer("entailment", [2, 3]), "d1:nda-2": Answer("not_mentioned", []),
       "d2:nda-1": Answer("contradiction", [4]), "d2:nda-2": Answer("entailment", [5])}
TC = {q: "C03" for q in KEY}


def r(label, cites=(), error=""):
    return {"label": label, "cites": [list(c) for c in cites], "error": error}


def test_label_right_skips_unreadable_and_failed():
    res = {"d1:nda-1": r("entailment"), "d1:nda-2": r("error"), "d2:nda-1": r("", error="APIError"),
           "d2:nda-2": r("contradiction")}
    s = score_repeat(res, KEY, TC)
    assert (s["n"], s["label_right"], s["unreadable"], s["failed"]) == (2, 0.5, 1, 1)


def test_evidence_found_needs_target_gold_span():
    res = {"d1:nda-1": r("entailment", [("C03", 3)]), "d1:nda-2": r("not_mentioned"),
           "d2:nda-1": r("contradiction", [("C03", 9)]), "d2:nda-2": r("entailment", [("C03", 5)])}
    assert score_repeat(res, KEY, TC)["evidence_found"] == pytest.approx(2 / 3)  # over the 3 with gold evidence


def test_same_number_other_contract_is_not_evidence():
    res = {"d1:nda-1": r("entailment", [("C01", 2)])}
    s = score_repeat(res, {"d1:nda-1": KEY["d1:nda-1"]}, TC)
    assert s["evidence_found"] == 0.0 and s["wrong_contract"] == 1.0


def test_wrong_contract_share():
    res = {"d1:nda-1": r("entailment", [("C03", 2), ("C05", 1)]), "d1:nda-2": r("not_mentioned"),
           "d2:nda-1": r("error"), "d2:nda-2": r("entailment", [("C03", 5)])}
    assert score_repeat(res, KEY, TC)["wrong_contract"] == pytest.approx(1 / 3)


def test_consistency():
    a = {"q1": r("entailment"), "q2": r("contradiction")}
    b = {"q1": r("entailment"), "q2": r("not_mentioned")}
    assert consistency([a, b]) == 0.5 and consistency([a]) is None
