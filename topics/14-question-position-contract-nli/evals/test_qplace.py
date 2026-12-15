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


def test_spend_counts_every_run_file(tmp_path):
    from qplace.report import spend_lines
    from shared.runs import save_run
    runs = tmp_path / "runs"
    assert spend_lines(runs) == []
    full = {"limit": None, "partial": False, "repeats": [{"results": {}, "scores": {}}]}
    save_run(runs, "main", "A", full | {"limit": 1, "cost_usd": 0.03}, stamp="20261215-000001")
    save_run(runs, "main", "A", full | {"cost_usd": 0.11}, stamp="20261215-000002")
    save_run(runs, "test", "B", full | {"cost_usd": 0.16}, stamp="20261215-000003")
    text = "\n".join(spend_lines(runs))
    assert "3 run files: $0.30" in text and "largest single run $0.16" in text
    assert "1 run files are not in the tables" in text


def test_reference_defaults_to_topic_13_runs():
    from qplace.report import REFERENCE_RUNS
    assert REFERENCE_RUNS.parts[-2:] == ("13-context-rot-contract-nli", "runs")
