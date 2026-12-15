from types import SimpleNamespace

from qplace.run import layout


def test_only_question_placement_moves():
    pack = SimpleNamespace(text="C04, first span", target_code="C04")
    statement = SimpleNamespace(text="The NDA covers disclosures.")
    after, after_rules = layout(pack, statement, before=False)
    before, before_rules = layout(pack, statement, before=True)
    assert before_rules == after_rules
    assert after == "# The pack\n\nC04, first span\n\nContract C04: The NDA covers disclosures."
    assert before == "Contract C04: The NDA covers disclosures.\n\n# The pack\n\nC04, first span"
