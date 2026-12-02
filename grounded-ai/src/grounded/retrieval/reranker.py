"""Light reranking on top of BM25: reward passages that cover more of the query's terms."""

from typing import List, TypeVar

from grounded.index.embedder import tokenize

T = TypeVar("T")


def rerank(query: str, hits: List[T]) -> List[T]:
    """Reorder hits (objects with ``text`` and ``score``) by score x query-term coverage."""
    terms = set(tokenize(query))
    if not terms:
        return hits

    def adjusted(hit) -> float:
        coverage = len(terms & set(tokenize(hit.text))) / len(terms)
        return hit.score * (1.0 + coverage)

    for hit in hits:
        hit.score = adjusted(hit)
    return sorted(hits, key=lambda h: h.score, reverse=True)
