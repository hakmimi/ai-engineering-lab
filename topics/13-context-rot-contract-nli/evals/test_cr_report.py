from contextrot.report import build_charts, build_results
from contextrot.score import score_repeat
from contextrot.spot_check import pick
from cr_helpers import key_for
from ndaflow.models import Answer
from shared.runs import save_run

DOCS = [f"d{i}" for i in range(4)]
SIDS = [f"nda-{j}" for j in range(17)]
KEY = {f"{d}:{s}": Answer("entailment" if j % 2 else "not_mentioned", [3] if j % 2 else [])
       for d in DOCS for j, s in enumerate(SIDS)}


def _run(right_share, wrong_cite=False):
    res = {}
    for i, (q, a) in enumerate(KEY.items()):
        ok = i < round(right_share * len(KEY))
        label = a.label if ok else ("contradiction")
        cites = [["C02", 3]] if wrong_cite and label != "not_mentioned" else [["C01", 3]] if label != "not_mentioned" else []
        res[q] = {"label": label, "cites": cites, "target": "C01", "error": "", "cost_usd": 0.001, "seconds": 2.0,
                  "input_tokens": 1000, "cached_tokens": 900}
    s = score_repeat(res, KEY, {q: "C01" for q in res})
    return {"model": "gpt-6-luna", "limit": None, "partial": False, "questions": 68, "cost_usd": 0.2,
            "repeats": [{"results": res, "scores": s}] * 3, "consistency": 1.0}


def _world(tmp_path):
    runs = tmp_path / "runs"
    save_run(runs, "main", "1", _run(0.75), stamp="20261215-000001")
    save_run(runs, "main", "4", _run(0.5, wrong_cite=True), stamp="20261215-000002")
    save_run(runs, "main", "4s", _run(0.25), stamp="20261215-000003")
    return runs


def test_results_rows_and_not_run(tmp_path):
    text = build_results(_world(tmp_path))
    for name in ("0 · most common label", "1 · NDA alone", "2 · 5 NDAs", "3 · 15 NDAs", "4 · 30 NDAs",
                 "2s · 5, shuffled", "3s · 15, shuffled", "4s · 30, shuffled"):
        assert f"| {name} |" in text
    assert "| 1 · NDA alone | 68 | 75% |" in text and "| 4 · 30 NDAs | 68 | 50% |" in text
    assert "| 2 · 5 NDAs | not run |" in text and "## Held-out set" in text


def test_noise_line_from_n(tmp_path):
    assert "one question is 1.5 points" in build_results(_world(tmp_path))


def test_cached_share_and_wrong_contract(tmp_path):
    text = build_results(_world(tmp_path))
    assert "Cached share" in text and "| 90% |" in text
    row = next(l for l in text.splitlines() if l.startswith("| 4 · 30 NDAs |"))
    assert "| 74% |" in row  # 50 of 68 readable answers cite C02 (every answer with cites)


def test_charts_written(tmp_path):
    paths = build_charts(_world(tmp_path), tmp_path / "charts")
    assert sorted(p.name for p in paths) == ["label-right-by-size.svg", "wrong-contract-by-size.svg"]


def test_spot_pick_10_and_10():
    key = {f"d{i}:nda-{j}": Answer(["entailment", "contradiction", "not_mentioned"][j % 3], [1] if j % 3 < 2 else [])
           for i in range(4) for j in range(17)}
    got = pick(key, 2026)
    assert len(got) == 20 and len(set(got)) == 20 and got == pick(key, 2026)
    assert sum(key[q].label == "not_mentioned" for q in got) == 10


def test_spend_counts_every_run_file(tmp_path):
    runs = _world(tmp_path)
    smoke = _run(0.75) | {"limit": 1, "cost_usd": 0.05}
    save_run(runs, "main", "1", smoke, stamp="20261215-000004")
    old = _run(0.75) | {"cost_usd": 0.3}
    save_run(runs, "test", "1", old, stamp="20261215-000005")
    save_run(runs, "test", "1", _run(0.75), stamp="20261215-000006")
    text = build_results(runs)
    assert "## Spend" in text
    assert "6 run files: $1.15" in text and "largest single run $0.30" in text
    assert "2 run files are not in the tables" in text
