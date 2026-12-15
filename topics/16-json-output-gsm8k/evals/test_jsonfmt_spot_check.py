import json

from jsonfmt import build_data, spot_check
from jsonfmt.prompts import build_prompt
from jsonfmt_helpers import make_raw


def _make(tmp_path, break_key_row=None):
    raw, data = tmp_path / "raw", tmp_path / "data"
    sums = make_raw(raw)
    if break_key_row is not None:  # a published key that doesn't match the words (as the two-word names do)
        p = raw / "lastletter-train.json"
        rows = json.loads(p.read_text(encoding="utf-8"))
        rows[break_key_row]["answer"] = "zzzz"
        p.write_text(json.dumps(rows), encoding="utf-8")
        sums["lastletter-train.json"] = spot_check.sha256(p)
    build_data.main(raw_dir=raw, data_dir=data, raw_files=sums)
    out = tmp_path / "out"
    spot_check.main(data_dir=data, raw_dir=raw, raw_files=sums, out_dir=out)
    return raw, data, out, sums


def _rows(md):
    return [l for l in md.splitlines() if l.startswith("| ") and l.split("|")[1].strip().isdigit()]


def test_twenty_rows_with_empty_you_column(tmp_path):
    _, _, out, _ = _make(tmp_path)
    public = (out / "spot-check.md").read_text(encoding="utf-8")
    rows = _rows(public)
    assert len(rows) == 20
    assert all(r.split("|")[5].strip() == "" for r in rows)  # You column not marked


def test_public_sheet_holds_no_lastletter_text(tmp_path):
    raw, _, out, _ = _make(tmp_path)
    public = (out / "spot-check.md").read_text(encoding="utf-8")
    local = (out / "spot-check-lastletter.local.md").read_text(encoding="utf-8")
    words = [r["question"].split('"')[1] for f in ("lastletter-train.json", "lastletter-test.json")
             for r in json.loads((raw / f).read_text(encoding="utf-8"))]
    assert not [w for w in words if w in public]
    assert sum(w in local for w in words) == 10


def test_gsm8k_items_shown_as_the_model_sees_them_with_key(tmp_path):
    _, data, out, sums = _make(tmp_path)
    public = (out / "spot-check.md").read_text(encoding="utf-8")
    items = spot_check.gsm8k_rows(data, tmp_path / "raw", sums)
    picked = spot_check.pick_gsm8k(items)
    assert len(picked) == 10
    for it in picked:
        assert build_prompt(it["question"], "1") in public and f"**{it['key']}**" in public


def test_lastletter_items_whose_key_fails_the_check_are_always_shown(tmp_path):
    raw, data, out, _ = _make(tmp_path)
    sets = json.loads((data / "sets.json").read_text(encoding="utf-8"))
    row = sets["lastletter-main"][7]["row"]
    _, _, out, _ = _make(tmp_path / "again", break_key_row=row)
    local = (out / "spot-check-lastletter.local.md").read_text(encoding="utf-8")
    assert "zzzz" in local and "does not match" in local
