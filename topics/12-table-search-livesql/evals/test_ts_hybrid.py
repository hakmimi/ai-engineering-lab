import pytest

from tablefind.cards import card
from tablefind.embed import cosine_top_k, normalize
from tablefind.search import BM25, tokens, top_k
from tablesearch.ceilings import ceilings
from tablesearch.hybrid import RRF_K, build_index, ranking, rrf
from ts_helpers import FakeEmbedder, question, tables


def test_rrf_scores_and_order():
    assert RRF_K == 60
    assert rrf([["a", "b", "c"], ["b", "c", "a"]]) == ["b", "a", "c"]


def test_rrf_ties_by_id_and_keeps_one_sided():
    assert rrf([["x"], ["y"]]) == ["x", "y"]
    assert rrf([["y"], ["x"]]) == ["x", "y"]
    assert "b" in rrf([["a", "b"], ["a"]])


def test_ranking_methods():
    ts, emb = tables(), FakeEmbedder()
    ix = build_index(ts, emb)
    q = "topic 3 column"
    qvec = emb.embed([q])[0]
    ids = [t.id for t in ts]
    rich = [card(t, with_desc=True) for t in ts]
    vecs = [normalize(v) for v in FakeEmbedder().embed(rich)]
    emb_rank = cosine_top_k(qvec, vecs, ids, len(ids), normalized=True)
    bm_rank = top_k(BM25([tokens(c) for c in rich]).scores(tokens(q)), ids, len(ids))
    assert ranking(ix, q, qvec, "embedding") == emb_rank
    assert ranking(ix, q, qvec, "bm25") == bm_rank
    assert ranking(ix, q, qvec, "hybrid") == rrf([bm_rank, emb_rank])
    assert len(ranking(ix, q, qvec, "hybrid")) == len(ids)


def test_ceilings_counts_gold_within_n():
    ts, emb = tables(4), FakeEmbedder()
    ix = build_index(ts, emb)
    qs = [question("q1", "a"), question("q2", "b")]
    qvecs = emb.embed(["a", "b"])
    r1 = ranking(ix, "a", qvecs[0], "embedding")
    r2 = ranking(ix, "b", qvecs[1], "embedding")
    key = {"q1": {r1[0]}, "q2": {r2[1]}}  # q1's gold is rank 1, q2's is rank 2
    got = ceilings(ix, qs, qvecs, key, sizes=(1, 2))
    assert got["embedding"] == {1: 0.5, 2: 1.0}
    assert set(got) == {"embedding", "bm25", "hybrid"}


def test_ceilings_refuse_api_calls():
    ts = tables(3)
    with pytest.raises(RuntimeError, match="cache_only"):
        build_index(ts, FakeEmbedder(missing={card(ts[1], with_desc=True)}))
