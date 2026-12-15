from jsonfmt.report import build_charts, build_results
from jsonfmt.score import score_repeat
from shared.runs import save_run


def _repeat(n_right, n_wrong, n_broken=0, lenient_broken_right=0):
    res = {}
    for k in range(n_right):
        res[f"r{k}"] = {"outcome": "right", "right_lenient": True}
    for k in range(n_wrong):
        res[f"w{k}"] = {"outcome": "wrong", "right_lenient": False}
    for k in range(n_broken):
        res[f"b{k}"] = {"outcome": "format_broken", "right_lenient": k < lenient_broken_right}
    for r in res.values():
        r.update(calls=[{"output_tokens": 500, "reasoning_tokens": 300}], cost_usd=0.0002, seconds=3.0)
    return {"results": res, "scores": score_repeat(res)}


def _save(runs, set_name, level, repeats, stamp, **extra):
    run = {"model": "gpt-6-luna", "limit": None, "partial": False, "questions": 10, "cost_usd": 0.01,
           "repeats": repeats} | extra
    save_run(runs, set_name, level, run, stamp=stamp)


def test_no_runs_says_not_run_everywhere(tmp_path):
    md = build_results(tmp_path / "runs")
    assert md.count("not run") == 12  # 3 levels x 4 sections
    paths = build_charts(tmp_path / "runs", tmp_path / "charts")
    assert {p.name for p in paths} == {"right.svg", "tokens.svg"}
    assert "not run" in (tmp_path / "charts" / "right.svg").read_text(encoding="utf-8")


def test_full_run_numbers_in_table(tmp_path):
    runs = tmp_path / "runs"
    _save(runs, "gsm8k-heldout", "2", [_repeat(8, 2), _repeat(6, 2, 2, 1), _repeat(9, 1)], "20270101-000000")
    md = build_results(runs)
    section = md.split("## GSM8K, held-out set")[1].split("## ")[0]
    row = [l for l in section.splitlines() if l.startswith("| 2 ·")][0]
    cells = [c.strip() for c in row.strip("|").split("|")]
    # right: (0.8 + 0.75 + 0.9) / 3 = 81.7%; spread 75-90; right all: (0.8+0.6+0.9)/3 = 76.7%
    assert cells[1] == "82%" and cells[2] == "75–90%" and cells[3] == "77%"
    # lenient: (0.8 + 7/10 + 0.9) / 3 = 80%; format broken (0 + 0.2 + 0) / 3 = 6.7%
    assert cells[4] == "80%" and cells[5] == "7%"
    assert cells[9] == "300" and cells[10] == "200"
    assert md.count("not run") == 11


def test_smoke_and_partial_runs_ignored(tmp_path):
    runs = tmp_path / "runs"
    _save(runs, "lastletter-main", "1", [_repeat(5, 5)], "20270101-000001", limit=5)
    _save(runs, "lastletter-main", "1", [_repeat(5, 5)], "20270101-000002", partial=True)
    assert build_results(runs).count("not run") == 12


def test_chart_has_bars_for_a_run(tmp_path):
    runs = tmp_path / "runs"
    _save(runs, "gsm8k-heldout", "1", [_repeat(9, 1)] * 3, "20270101-000000")
    build_charts(runs, tmp_path / "charts")
    svg = (tmp_path / "charts" / "right.svg").read_text(encoding="utf-8")
    assert "90%" in svg and "not run" in svg


def test_report_shows_lenient_only_count(tmp_path):  # review fix 1
    runs = tmp_path / "runs"
    _save(runs, "gsm8k-main", "1", [_repeat(6, 2, 2, 1)] * 3, "20270101-000000")
    md = build_results(runs)
    assert "Lenient right, strict not" in md
    row = [l for l in md.split("## GSM8K, main set")[1].splitlines() if l.startswith("| 1 ·")][0]
    assert row.rstrip("| ").endswith("3 of 30")


def test_spend_line_counts_every_run_file_smoke_runs_included(tmp_path):
    runs = tmp_path / "runs"
    _save(runs, "gsm8k-main", "1", [_repeat(1, 0)], "20270101-000000", limit=5, cost_usd=0.002)
    _save(runs, "gsm8k-main", "1", [_repeat(1, 0)] * 3, "20270101-000100", cost_usd=0.03)
    _save(runs, "lastletter-heldout", "2", [_repeat(1, 0)] * 3, "20270101-000200", cost_usd=0.04, partial=True)
    md = build_results(runs)
    assert "Spend: $0.072 over 3 run files, smoke and partial runs included. The largest single run cost $0.040." in md


def test_lastletter_misses_on_two_word_name_rows_are_counted(tmp_path):
    import json

    data = tmp_path / "data"
    data.mkdir()
    sets = {"lastletter-heldout": [{"id": "r0", "file": "t.json", "row": 7}, {"id": "w0", "file": "t.json", "row": 8}],
            "lastletter-main": [], "gsm8k-main": [], "gsm8k-heldout": []}
    (data / "sets.json").write_text(json.dumps(sets), encoding="utf-8")
    log = {"lastletter_key_check": {"mismatches": [{"file": "t.json", "row": 8}]}}
    (data / "build_log.json").write_text(json.dumps(log), encoding="utf-8")
    runs = tmp_path / "runs"
    _save(runs, "lastletter-heldout", "1", [_repeat(1, 1)] * 3, "20270101-000000")
    md = build_results(runs, data_dir=data)
    section = md.split("## Last Letter, held-out set")[1].split("## ")[0]
    assert ("Two-word-name rows (the published key takes one letter per name): 1 of the questions. "
            "Wrong answers on them: 3 of 3 wrong answers, all levels.") in section
