from pokayoke.report import build_charts, build_results
from shared.runs import save_run


def _result(right, steps=None, ran=False, rejected=None, error=""):
    r = {"db": "shop", "sql": "SELECT 1", "stop": "answer", "handoff": False, "error": error, "final_error": "",
         "rows_hash": "h" if right else "x", "n_rows": 1, "right": right, "cost_usd": 0.001, "seconds": 2.0, "calls": [{}]}
    if steps is not None:
        trace = ([{"tool": "run_sql", "sql": "SELECT 1"}] if ran else []) + [{"tool": "answer", "sql": "SELECT 1"}]
        r.update(steps=steps, trace=trace)
    if rejected is not None:
        r["rejected"] = rejected
    return r


def _run(rights, agent=False, gated=False, spread=0.0):
    from pokayoke.score import consistency, score_repeat
    repeats = []
    for i in range(3):
        res = {str(k): _result(v, steps=(2 if k == 0 else 1) if agent else None, ran=agent and k == 0,
                               rejected=(1 if gated and k == 0 else 0) if gated else None)
               for k, v in enumerate(rights)}
        s = score_repeat(res, {k: "shop" for k in res})
        s["right"] = s["right"] + (spread if i == 0 else 0)
        repeats.append({"results": res, "scores": s})
    return {"model": "gpt-6-luna", "limit": None, "partial": False, "questions": len(rights), "cost_usd": 0.01,
            "repeats": repeats, "consistency": consistency([r["results"] for r in repeats])}


def _write(tmp_path):
    runs = tmp_path / "runs"
    save_run(runs, "main", "0", _run([True, True, False, True]), stamp="20261215-000001")
    save_run(runs, "main", "5", _run([True, False, False, False], agent=True, spread=0.05), stamp="20261215-000002")
    save_run(runs, "main", "5ng", _run([True, True, False, True], agent=True, gated=True), stamp="20261215-000003")
    return runs


def test_results_has_both_sets_every_level_and_not_run(tmp_path):
    text = build_results(_write(tmp_path))
    assert "## Main set (60 questions, 6 databases)" in text
    assert "## New held-out set (60 unseen questions, 5 other databases)" in text
    for name in ("0 · one prompt", "5 · free agent", "5n · real names", "5g · checked answer", "5ng · both"):
        assert f"| {name} |" in text
    assert "| 5n · real names | not run |" in text


def test_results_tables(tmp_path):
    text = build_results(_write(tmp_path))
    assert "| Level | Ran its query first | Answered at once | Answers sent back | Steps |" in text
    assert "| 5 · free agent | 25% | 75% | – | 1.2 |" in text
    assert "| 5ng · both | 25% | 75% | 0.25 | 1.2 |" in text
    assert "Tool levels minus level 5, in points:" in text and "| 5ng · both | +48 |" in text
    assert "Tool levels minus level 0 (one prompt), in points:" in text and "| 5ng · both | +0 |" in text
    assert "Noise floor: one question is 25.0 points" in text and "up to 5 points (level 5)" in text


def test_whatif_line_for_level_5(tmp_path):
    w = {"main": {"prefix_failures": 3, "run_before": 0, "fixed": 2, "right": 0.5, "same": 0.9}}
    text = build_results(_write(tmp_path), w)
    assert "If the agent's `database.table` names had worked" in text and "3 answers failed on the prefix" in text


def test_charts_written(tmp_path):
    paths = build_charts(_write(tmp_path), tmp_path / "charts")
    assert sorted(p.name for p in paths) == ["right-by-level.svg", "same-answer-by-level.svg"]
    assert "5ng · both" in paths[0].read_text(encoding="utf-8")


def test_noise_line_uses_the_question_count(tmp_path):
    text = build_results(_write(tmp_path))
    assert "one question is 25.0 points" in text
