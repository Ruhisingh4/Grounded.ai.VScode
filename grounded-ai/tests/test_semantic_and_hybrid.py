import math

import pytest

from grounded.evaluation.benchmark import CASES, evaluate_case, run_benchmark
from grounded.index.hybrid import HybridIndex
from grounded.index.semantic import SemanticIndex
from grounded.retrieval.diversity import mmr

ROWS = [
    (1, "Fair use lets courts weigh purpose, nature, amount and market effect of copying."),
    (2, "A parody that comments on the original work can be a transformative fair use."),
    (3, "Intermediaries must disable access for twenty one days after a copyright complaint."),
    (4, "Takedown notices ask hosting platforms to remove infringing uploads quickly."),
    (5, "Creative Commons licences let authors grant permissions in advance."),
    (6, "The NoDerivatives element forbids sharing adapted or remixed versions."),
]


@pytest.fixture()
def semantic():
    index = SemanticIndex()
    index.build(ROWS)
    return index


def test_semantic_vectors_are_unit_length_and_low_rank(semantic):
    assert semantic.available
    assert 2 <= semantic.dims < len(semantic.vocab)
    for chunk_id, _ in ROWS:
        assert math.isclose(float(semantic.vector(chunk_id) @ semantic.vector(chunk_id)), 1.0, rel_tol=1e-6)


def test_semantic_search_ranks_the_relevant_passage_first(semantic):
    assert semantic.search("remixed adapted versions licence", 3)[0][0] == 6
    assert semantic.search("hosting platform takedown", 3)[0][0] in (3, 4)


def test_unknown_vocabulary_returns_nothing(semantic):
    assert semantic.embed("zebra quantum") is None
    assert semantic.search("zebra quantum") == []
    assert semantic.project_query("zebra quantum") is None


def test_projection_is_three_dimensional_and_bounded(semantic):
    points = semantic.points()
    assert len(points) == len(ROWS)
    for _, *xyz in points:
        assert len(xyz) == 3 and all(-1.0001 <= v <= 1.0001 for v in xyz)
    assert len(semantic.project_query("fair use parody")) == 3


def test_tiny_corpus_disables_semantic_search():
    index = SemanticIndex()
    index.build(ROWS[:1])
    assert not index.available and index.search("fair use") == []


def test_hybrid_fuses_both_rankers_with_rrf():
    index = HybridIndex()
    index.build(ROWS)
    hits = index.search_detailed("parody fair use", top_k=3, mode="hybrid")
    top = hits[0]
    assert top.chunk_id in (1, 2)
    assert top.bm25_rank and top.semantic_rank
    expected = 1 / (60 + top.bm25_rank) + 1 / (60 + top.semantic_rank)
    assert math.isclose(top.score, expected)
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)


def test_modes_use_the_right_ranker():
    index = HybridIndex()
    index.build(ROWS)
    assert all(h.semantic_rank is None for h in index.search_detailed("parody", 3, "bm25"))
    assert all(h.bm25_rank is None for h in index.search_detailed("parody", 3, "semantic"))
    with pytest.raises(ValueError):
        index.search_detailed("parody", 3, "magic")


class _Item:
    def __init__(self, name, score):
        self.name, self.score = name, score


def test_mmr_prefers_diverse_results():
    a, a_dup, b = _Item("a", 1.0), _Item("a-dup", 0.95), _Item("b", 0.8)
    same = {frozenset({"a", "a-dup"})}

    def similarity(x, y):
        return 1.0 if frozenset({x.name, y.name}) in same else 0.0

    assert [i.name for i in mmr([a, a_dup, b], similarity, 2, lambda_=0.5)] == ["a", "b"]
    assert [i.name for i in mmr([a, a_dup, b], similarity, 2, lambda_=1.0)] == ["a", "a-dup"]


def test_benchmark_case_metrics(client, session):
    from grounded.api.deps import get_index

    result = evaluate_case(session, get_index(), 0, "hybrid", k=5)
    assert result.hit and result.rank == 1
    assert result.reciprocal_rank == 1.0 and 0 < result.ndcg <= 1.0
    assert result.ranking and len(result.ranking) <= 5


def test_hybrid_is_at_least_as_good_as_bm25_on_the_benchmark(client, session):
    from grounded.api.deps import get_index

    report = run_benchmark(session, get_index(), k=5)
    assert report["hybrid"]["overall"]["mrr"] >= report["bm25"]["overall"]["mrr"]
    assert report["hybrid"]["overall"]["cases"] == len(CASES)
    assert report["hybrid"]["keyword"]["recall_at_k"] >= 0.9
