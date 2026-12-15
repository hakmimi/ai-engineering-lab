from contextrot.ask import ANSWER_TOKENS, majority_label, question_text, read_answer, system_text
from contextrot.packs import build, choose
from cr_helpers import contracts, key_for, statements
from ndaflow.models import Answer
from ndaflow.prompts import LABEL_RULES, ROLE

CS = contracts(30)
BY_ID = {c.doc_id: c for c in CS}
CH = choose(CS, 2026, "main")
T = CH["targets"][0]
PACK = build("2", T, BY_ID, CH, "main")


def _ans(label, evidence):
    return f"thinking...\n<answer><label>{label}</label><evidence>{evidence}</evidence></answer>"


def test_system_has_rules_then_pack_and_no_key():
    s = system_text(PACK)
    assert s.startswith(ROLE) and LABEL_RULES in s and "C99:12" in s and "C07" not in s
    assert s.endswith(PACK.text) and ANSWER_TOKENS == 4000
    assert T not in s and "nda-secret" not in s


def test_question_comes_after_pack():
    st = statements()[0]
    assert question_text(PACK, st) == f"Contract {PACK.target_code}: {st.text}"


def test_read_answer_cite_forms():
    tc = PACK.target_code
    other = next(c for c in PACK.codes if c != tc)
    n = int(tc[1:])
    got = read_answer(_ans("entailment", f"C{n}:2, {tc}-3, [{tc}:4], 5, {other}:0, {tc}:999, C99:1"), PACK)
    assert got == {"label": "entailment", "cites": [[tc, 2], [tc, 3], [tc, 4], [tc, 5], [other, 0]], "dropped": 2}


def test_not_mentioned_keeps_no_cites():
    assert read_answer(_ans("not_mentioned", f"{PACK.target_code}:2"), PACK) == {"label": "not_mentioned", "cites": [], "dropped": 0}


def test_unreadable_is_error():
    assert read_answer("entailment, I think", PACK)["label"] == "error"
    assert read_answer("<answer>entailment or contradiction</answer>", PACK)["label"] == "error"


def test_majority_label():
    key = key_for(["a", "b"])
    key["b"]["nda-2"] = Answer("entailment", [2])
    assert majority_label(key) == "entailment"


def test_cites_belong_to_the_contract_named_before_them():
    tc = PACK.target_code
    other = next(c for c in PACK.codes if c != tc)
    n = int(other[1:])
    got = read_answer(_ans("entailment", f"C{n} span 2, 3 and {tc}:4"), PACK)
    assert got["cites"] == [[other, 2], [other, 3], [tc, 4]]
    got = read_answer(_ans("entailment", f"{other}:2-4, {tc}:2-3"), PACK)
    assert got["cites"] == [[other, 2], [other, 3], [other, 4], [tc, 2], [tc, 3]]
    got = read_answer(_ans("entailment", f"{tc}:3 (Section 5.2)"), PACK)
    assert got["cites"] == [[tc, 3]]


def test_dropped_cites_are_counted():
    tc = PACK.target_code
    got = read_answer(_ans("entailment", f"{tc}:2, {tc}:999, C99:1"), PACK)
    assert got["cites"] == [[tc, 2]] and got["dropped"] == 2
