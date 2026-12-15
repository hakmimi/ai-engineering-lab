r"""Packs: the target NDA alone or among other NDAs of the same set, in order or with the others' sentences shuffled.

    python -m contextrot.packs      (writes data/choices.json: targets, filler orders, places; ids only)
"""

from __future__ import annotations

import json
import random
import sys
from dataclasses import dataclass

from ndaflow.data import load_contracts
from ndaflow.models import Contract
from contextrot.paths import DATA_DIR

LEVELS = ("0", "1", "2", "3", "4", "2s", "3s", "4s")
SIZE = {"1": 1, "2": 5, "3": 15, "4": 30}  # NDAs per pack; "Ns" has the same size as "N"
SETS = ("main", "test")
SEED = 2026
TARGETS = 4


def choose(contracts: list[Contract], seed: int, set_name: str) -> dict:
    """4 targets; per target one random order of the other NDAs (packs take a prefix), and one relative depth
    (0 = first, 1 = last), drawn per set, so the asked NDA sits at the same depth at every pack size: place and size
    are not mixed up."""
    ids = sorted(c.doc_id for c in contracts)
    rng = random.Random(seed)
    targets = rng.sample(ids, TARGETS)
    fillers = {t: rng.sample([i for i in ids if i != t], len(ids) - 1) for t in targets}
    deep = random.Random(f"{seed}:{set_name}:depth")
    depth = {t: round(deep.random(), 4) for t in targets}
    place = {t: {k: round(depth[t] * (SIZE[k] - 1)) for k in SIZE} for t in targets}
    return {"seed": seed, "targets": targets, "fillers": fillers, "depth": depth, "place": place}


def load_choices(set_name: str) -> dict:
    return json.loads((DATA_DIR / "choices.json").read_text(encoding="utf-8"))[set_name]


@dataclass
class Pack:
    level: str
    target_code: str
    codes: list[str]
    slots: list[list[tuple[int, str]]]  # per contract: (span id, text), empty spans left out
    text: str


def _spans(c: Contract) -> list[tuple[int, str]]:
    return [(i, s) for i, s in enumerate(c.spans) if s]


def build(level: str, target: str, by_id: dict[str, Contract], choice: dict, set_name: str) -> Pack:
    base = level.rstrip("s")
    k, where = SIZE[base], choice["place"][target][base]
    fillers = choice["fillers"][target][: k - 1]
    order = fillers[:where] + [target] + fillers[where:]
    slots = [_spans(by_id[d]) for d in order]
    if level.endswith("s"):  # pool the fillers' sentences, shuffle, deal back with each slot's count; renumber
        others = [j for j in range(k) if j != where]
        pool = [s for j in others for _, s in slots[j]]
        random.Random(f"{SEED}:{set_name}:{target}:{base}").shuffle(pool)
        for j in others:
            n = len(slots[j])
            slots[j], pool = list(enumerate(pool[:n])), pool[n:]
    codes = [f"C{i:02d}" for i in range(1, k + 1)]
    text = "\n\n".join(f"## Contract {c}\n" + "\n".join(f"[{i}] {s}" for i, s in sl) for c, sl in zip(codes, slots))
    return Pack(level, codes[where], codes, slots, text)


def main() -> int:
    out = {s: choose(load_contracts(s), SEED, s) for s in SETS}
    (DATA_DIR / "choices.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("Wrote choices.json: " + ", ".join(f"{s} targets {out[s]['targets']}" for s in SETS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
