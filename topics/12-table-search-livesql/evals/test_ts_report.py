from shared.runs import save_run
from tablefind.cards import card, summary_card
from tablefind.embed import normalize
from tablefind.joins import next_after_shortlist
from tablesearch.control import next3_summary
from tablesearch.report import build_charts, build_results
from ts_helpers import FakeEmbedder, question, tables


def test_5c_uses_level5_summary_search():
    ts, emb = tables(45), FakeEmbedder()
    summaries = {t.id: f"summary {i}" for i, t in enumerate(ts)}
    qs = [question("q1", "topic 3")]
    got = next3_summary(ts, summaries, qs, emb)
    ids = [t.id for t in ts]
    qv = emb.embed(["topic 3"])[0]
    s_vecs = [normalize(v) for v in emb.embed([summary_card(t, summaries[t.id]) for t in ts])]
    d_vecs = [normalize(v) for v in emb.embed([card(t, with_desc=True) for t in ts])]
    want = next_after_shortlist(qv, s_vecs, ids, normalized=True)
    assert got == {"q1": want} and len(want) == 3
    assert want != next_after_shortlist(qv, d_vecs, ids, normalized=True)  # the two searches differ here


def _answer(picks, shown):
    return {"picks": picks, "top20": shown, "made_up": [], "filled": 0, "status": "ok"}


def _run(answers, reps=3):
    one = {"answers": answers, "seconds": {q: 1.0 for q in answers}, "cost_usd": {q: 0.001 for q in answers},
           "calls": {q: 1 for q in answers}, "llm_seconds": {q: 0.9 for q in answers}, "errors": {}}
    return {"model": "gpt-6-luna", "limit": None, "partial": False, "n": len(answers), "cost_usd": 0.01,
            "repeats": [one] * reps}


def _world(tmp_path):
    keys = {"main": {f"m{i}": {"a.t1"} for i in range(170)}, "test": {f"t{i}": {"a.t1", "a.t2"} for i in range(160)}}
    good = lambda s: {q: _answer(["a.t1", "a.t2"] + [f"a.x{j}" for j in range(5)], ["a.t1", "a.t2"] + [f"a.y{j}" for j in range(28)]) for q in keys[s]}
    bad = lambda s: {q: _answer([f"a.x{j}" for j in range(7)], [f"a.y{j}" for j in range(20)]) for q in keys[s]}
    r06, r12 = tmp_path / "r06", tmp_path / "r12"
    for s in keys:
        save_run(r06, s, "3", _run(bad(s)), stamp="20261109-000001")
        save_run(r06, s, "5", _run(bad(s)), stamp="20261109-000002")
        save_run(r12, s, "6", _run(good(s)), stamp="20261215-000001")
    ceil = {s: {"embedding": {20: 0.5, 30: 0.6, 40: 0.7}, "bm25": {20: 0.1, 30: 0.2, 40: 0.3},
                "hybrid": {20: 0.55, 30: 0.65, 40: 0.75}} for s in keys}
    next3 = {q: ["a.t1", "a.z1", "a.z2"] for s in keys for q in keys[s]}
    return r12, r06, ceil, keys, next3


def test_results_rows(tmp_path):
    r12, r06, ceil, keys, next3 = _world(tmp_path)
    text = build_results(r12, r06, ceil, keys=keys, next3=next3)
    for name in ("3 · topic 06 (search 20, LLM picks 7)", "6 · search 30, LLM picks 7", "5 · Pinterest summaries (topic 06)",
                 "5c · 5 + 3 from search", "5j · 5 + 3 joined (topic 06)"):
        assert f"| {name} |" in text
    assert "| 7 · hybrid 20, LLM picks 7 | not run |" in text and "| 8 · hybrid 30, LLM picks 7 | not run |" in text
    main = text.split("## Held-out")[0]
    assert "| 6 · search 30, LLM picks 7 | 170 | 100% |" in main
    assert "| 3 · topic 06 (search 20, LLM picks 7) | 170 | 0% |" in main
    assert "| 5c · 5 + 3 from search | 170 | 100% |" in main  # main key needs only a.t1, which 5c adds from search


def test_ceiling_column_names_list_size(tmp_path):
    text = build_results(*_world(tmp_path)[:3], keys=_world(tmp_path)[3], next3=_world(tmp_path)[4])
    assert "Search ceiling (list shown)" in text and "Top-20 ceiling" not in text
    assert "Levels 6 and 8 show the LLM 30 tables" in text


def test_ceilings_table(tmp_path):
    r12, r06, ceil, keys, next3 = _world(tmp_path)
    text = build_results(r12, r06, ceil, keys=keys, next3=next3)
    assert "| Search | Top 20 | Top 30 | Top 40 |" in text
    assert "| embedding | 50% | 60% | 70% |" in text and "| hybrid | 55% | 65% | 75% |" in text and "| bm25 |" in text


def test_by_gold_size_and_noise_line(tmp_path):
    r12, r06, ceil, keys, next3 = _world(tmp_path)
    text = build_results(r12, r06, ceil, keys=keys, next3=next3)
    assert "| Level | 1 table | 2 tables | 3+ tables |" in text
    assert "one question is 0.6 points (main) / 0.6 points (held-out)" in text


def test_charts_written(tmp_path):
    r12, r06, ceil, keys, next3 = _world(tmp_path)
    paths = build_charts(r12, r06, ceil, tmp_path / "charts", keys=keys, next3=next3)
    assert sorted(p.name for p in paths) == ["all-found-by-level.svg", "ceiling-by-list-size.svg"]


def test_results_show_seconds(tmp_path):
    r12, r06, ceil, keys, next3 = _world(tmp_path)
    text = build_results(r12, r06, ceil, keys=keys, next3=next3)
    assert "| $ / question | s / question | LLM s |" in text
    assert "| 6 · search 30, LLM picks 7 | 170 | 100% |" in text and "| $0.00100 | 1.00 | 0.90 |" in text
