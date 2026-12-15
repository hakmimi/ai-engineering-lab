from collections import Counter

from contextrot import packs
from contextrot.packs import LEVELS, SIZE, build, choose
from cr_helpers import contracts

CS = contracts(30)
BY_ID = {c.doc_id: c for c in CS}


def test_levels_and_sizes():
    assert LEVELS == ("0", "1", "2", "3", "4", "2s", "3s", "4s")
    assert SIZE == {"1": 1, "2": 5, "3": 15, "4": 30} and packs.TARGETS == 4 and packs.SEED == 2026


def test_choose_is_seeded_and_nested():
    ch = choose(CS, 2026, "main")
    assert len(set(ch["targets"])) == 4 and ch == choose(list(reversed(CS)), 2026, "main")
    for t in ch["targets"]:
        assert sorted(ch["fillers"][t]) == sorted(c.doc_id for c in CS if c.doc_id != t)
        p = ch["place"][t]
        assert p["1"] == 0 and all(0 <= p[k] < SIZE[k] for k in ("2", "3", "4"))


def _pack(level, t_index=0):
    ch = choose(CS, 2026, "main")
    t = ch["targets"][t_index]
    return build(level, t, BY_ID, ch, "main"), t, ch


def test_pack_sizes_and_place():
    p, t, ch = _pack("2")
    assert len(p.codes) == 5 and p.codes[ch["place"][t]["2"]] == p.target_code
    shown = [s for s in p.text.split("## Contract ")[1:]]
    fillers = ch["fillers"][t][:4]
    others = [x for i, x in enumerate(shown) if p.codes[i] != p.target_code]
    assert [o.splitlines()[1] for o in others] == [f"[0] {BY_ID[f].spans[0]}" for f in fillers]
    one, _, _ = _pack("1")
    assert one.codes == ["C01"] and one.target_code == "C01"


def test_codes_are_opaque():
    p, _, _ = _pack("4")
    assert p.codes[:3] == ["C01", "C02", "C03"] and "## Contract C30" in p.text
    assert "doc0" not in p.text and "nda-secret" not in p.text


def test_shuffled_twin_keeps_target():
    a, t, _ = _pack("3")
    b, _, _ = _pack("3s")
    assert a.codes == b.codes and a.target_code == b.target_code
    i = a.codes.index(a.target_code)
    assert a.slots[i] == b.slots[i]
    fa = [s for j, sl in enumerate(a.slots) if j != i for s in sl]
    fb = [s for j, sl in enumerate(b.slots) if j != i for s in sl]
    assert Counter(x for _, x in fa) == Counter(x for _, x in fb) and fa != fb
    assert [len(s) for s in a.slots] == [len(s) for s in b.slots]
    assert all([sid for sid, _ in sl] == list(range(len(sl))) for j, sl in enumerate(b.slots) if j != i)
    target_text = {x for _, x in a.slots[i]}
    assert not target_text & {x for _, x in fb}


def test_empty_spans_skipped_ids_kept():
    p, t, _ = _pack("1")
    assert p.slots[0] == [(i, s) for i, s in enumerate(BY_ID[t].spans) if s]
    assert "[1] " not in p.text and "[2] nda" in p.text


def test_same_choice_file_for_level_and_twin():
    a, _, _ = _pack("4")
    b, _, _ = _pack("4s")
    assert a.target_code == b.target_code


def test_same_relative_depth_at_every_size_and_per_set_draw():
    ch = choose(CS, 2026, "main")
    for t in ch["targets"]:
        d = ch["depth"][t]
        assert 0 <= d <= 1 and all(ch["place"][t][k] == round(d * (SIZE[k] - 1)) for k in ("1", "2", "3", "4"))
    other = choose(CS, 2026, "test")
    assert other["targets"] == ch["targets"]  # the same ids here (fake data); targets come from the seed alone
    assert [other["depth"][t] for t in other["targets"]] != [ch["depth"][t] for t in ch["targets"]]
