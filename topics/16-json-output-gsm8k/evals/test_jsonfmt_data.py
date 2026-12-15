import dataclasses
import json

import pytest

from jsonfmt import build_data
from jsonfmt.data import Item, load_key, load_set
from jsonfmt.paths import DATA_DIR, RAW_DIR
from jsonfmt_helpers import make_raw


def _build(tmp_path, **kw):
    raw, data = tmp_path / "raw", tmp_path / "data"
    sums = make_raw(raw, **kw)
    assert build_data.main(raw_dir=raw, data_dir=data, raw_files=sums) == 0
    return raw, data, sums


def test_gsm8k_answer_takes_text_after_hashes():
    assert build_data.gsm8k_answer("Step one\nStep two\n#### 1,080") == "1,080"
    with pytest.raises(ValueError):
        build_data.gsm8k_answer("no final line")


def test_split_and_draw_no_overlap_and_seeded():
    main, held = build_data.split_and_draw(1319, 60, 100, 2026)
    assert len(main) == 60 and len(held) == 100
    assert not set(main) & set(held)
    assert all(0 <= r < 1319 for r in main + held)
    assert (main, held) == build_data.split_and_draw(1319, 60, 100, 2026)
    assert main == sorted(main) and held == sorted(held)


def test_build_writes_no_lastletter_text(tmp_path):
    raw, data, _ = _build(tmp_path)
    texts = [r["question"] for name in ("lastletter-test.json", "lastletter-train.json")
             for r in json.loads((raw / name).read_text(encoding="utf-8"))]
    words = {t.split('"')[1] for t in texts}  # the four-word string is the item's content
    written = "".join(p.read_text(encoding="utf-8") for p in data.rglob("*") if p.is_file())
    assert written
    assert not [w for w in words if w in written]


def test_lastletter_overlap_removed_from_main_pool(tmp_path):
    raw, data, sums = _build(tmp_path, n_train=60, n_test=110, shared=10)
    main = load_set("lastletter", "main", data_dir=data, raw_dir=raw, raw_files=sums)
    held = load_set("lastletter", "heldout", data_dir=data, raw_dir=raw, raw_files=sums)
    test_questions = {r["question"] for r in json.loads((raw / "lastletter-test.json").read_text(encoding="utf-8"))}
    assert len(main) == 50 and len(held) == 100
    assert not {i.question for i in main} & test_questions
    log = json.loads((data / "build_log.json").read_text(encoding="utf-8"))
    assert len(log["skipped"]["lastletter-main"]) == 10


def test_load_set_has_no_answer_and_key_is_separate(tmp_path):
    raw, data, sums = _build(tmp_path)
    assert [f.name for f in dataclasses.fields(Item)] == ["id", "question"]
    for ds in ("gsm8k", "lastletter"):
        for s in ("main", "heldout"):
            items = load_set(ds, s, data_dir=data, raw_dir=raw, raw_files=sums)
            key = load_key(ds, s, data_dir=data, raw_dir=raw, raw_files=sums)
            assert set(key) == {i.id for i in items}
    q = load_set("gsm8k", "main", data_dir=data, raw_dir=raw, raw_files=sums)[0]
    n = int(q.question.split()[2])
    assert load_key("gsm8k", "main", data_dir=data, raw_dir=raw, raw_files=sums)[q.id] == f"{2 * n + 1:,}"


def test_load_lastletter_fails_on_checksum_change(tmp_path):
    raw, data, sums = _build(tmp_path)
    p = raw / "lastletter-test.json"
    p.write_text(p.read_text(encoding="utf-8").replace("Ann", "Anz", 1), encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        load_set("lastletter", "heldout", data_dir=data, raw_dir=raw, raw_files=sums)


def test_build_log_records_checksums_and_key_check(tmp_path):
    _, data, sums = _build(tmp_path)
    log = json.loads((data / "build_log.json").read_text(encoding="utf-8"))
    assert log["seed"] == 2026
    assert {f: v["sha256"] for f, v in log["raw_files"].items()} == sums
    assert log["lastletter_key_check"]["mismatches"] == []


@pytest.mark.skipif(not (DATA_DIR / "sets.json").exists(), reason="sets not built")
def test_real_sets_sizes_and_disjoint():
    sets = json.loads((DATA_DIR / "sets.json").read_text(encoding="utf-8"))
    assert {k: len(v) for k, v in sets.items()} == {"gsm8k-main": 60, "gsm8k-heldout": 100,
                                                     "lastletter-main": 50, "lastletter-heldout": 100}
    rows = lambda k: {r["row"] for r in sets[k]}
    assert not rows("gsm8k-main") & rows("gsm8k-heldout")
    ids = [r["id"] for v in sets.values() for r in v]
    assert len(ids) == len(set(ids))
    if (RAW_DIR / "lastletter-test.json").exists():
        main = {i.question for i in load_set("lastletter", "main")}
        held = {i.question for i in load_set("lastletter", "heldout")}
        assert not main & held


@pytest.mark.skipif(not (RAW_DIR / "lastletter-test.json").exists(), reason="raw files not downloaded")
def test_no_lastletter_text_in_topic_files():  # review fix 3: stop 2 keeps Last Letter text out of git
    from jsonfmt.data import read_raw
    from jsonfmt.paths import TOPIC_DIR

    pairs = set()
    for name in ("lastletter-test.json", "lastletter-train.json"):
        for r in read_raw(name):
            words = r["question"].split('"')[1].split()
            pairs |= {f"{a} {b}" for a, b in zip(words, words[1:])}
    skip = {"raw", "runs", "__pycache__"}
    files = [p for p in TOPIC_DIR.rglob("*") if p.is_file() and not skip & set(p.relative_to(TOPIC_DIR).parts)
             and p.suffix in (".md", ".json", ".py", ".html", ".svg") and not p.name.endswith(".local.md")]
    hits = [(p.name, w) for p in files for w in pairs if w in p.read_text(encoding="utf-8")]
    assert hits == []
