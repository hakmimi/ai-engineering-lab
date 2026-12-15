import re

import pytest

from shared.llm import Tracker
from tablefind.rerank import SYSTEM, rerank_prompt
from tablesearch import levels
from tablesearch.hybrid import build_index, ranking
from tablesearch.levels import LEVELS, SPEC, Ctx, run_level
from ts_helpers import FakeEmbedder, question, tables

Q = question("q7", "which column about topic 3")


class Echo:
    """Picks the first 7 ids shown in the prompt (or returns `reply`), and records the calls."""

    def __init__(self, reply=None):
        self.reply, self.calls = reply, []

    def __call__(self, prompt, *, cached_system="", label="", model=None, tracker=None, max_tokens=None, **kw):
        self.calls.append((label, prompt, cached_system))
        if self.reply is not None:
            return self.reply
        shown = re.findall(r"^Table: (\S+)$", prompt, re.M)
        return "<tables>\n" + "\n".join(shown[:7]) + "\n</tables>"


@pytest.fixture
def ctx(monkeypatch):
    emb = FakeEmbedder()
    return Ctx(build_index(tables(45), emb), emb, "m", Tracker())


def _ranked(ctx, method):
    return ranking(ctx.index, Q.text, ctx.embedder.embed([Q.text])[0], method)


def test_levels_and_spec():
    assert LEVELS == ("6", "7", "8")
    assert SPEC == {"6": ("embedding", 30), "7": ("hybrid", 20), "8": ("hybrid", 30)}


def test_shortlist_size_and_method(ctx, monkeypatch):
    monkeypatch.setattr(levels, "llm_call", Echo())
    for level, (method, n) in SPEC.items():
        a = run_level(level, Q, ctx)
        assert a["top20"] == _ranked(ctx, method)[:n] and len(a["top20"]) == n
        assert a["status"] == "ok" and a["picks"] == a["top20"][:7] and a["filled"] == 0


def test_prompt_is_topic06s(ctx, monkeypatch):
    llm = Echo()
    monkeypatch.setattr(levels, "llm_call", llm)
    a = run_level("8", Q, ctx)
    (label, prompt, system), = llm.calls
    assert label == "l8:q7" and system == SYSTEM
    assert prompt == rerank_prompt(Q.text, [ctx.index.cards[i] for i in a["top20"]])


def test_pick_outside_shortlist_is_made_up(ctx, monkeypatch):
    outside = _ranked(ctx, "embedding")[30]
    monkeypatch.setattr(levels, "llm_call", Echo(f"<tables>\n{outside}\n</tables>"))
    a = run_level("6", Q, ctx)
    assert outside in a["made_up"] and outside not in a["picks"]
    assert len(a["picks"]) == 7 and a["filled"] == 7 and a["picks"] == a["top20"][:7]


def test_unreadable_answer_is_error(ctx, monkeypatch):
    monkeypatch.setattr(levels, "llm_call", Echo("I think the projects table."))
    a = run_level("7", Q, ctx)
    assert a["status"] == "error" and a["picks"] == [] and len(a["top20"]) == 20
