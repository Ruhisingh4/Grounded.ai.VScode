"""Maximal Marginal Relevance (Carbonell & Goldstein, 1998).

Picks passages one at a time, trading relevance to the question against
similarity to passages already picked, so the answer draws on several distinct
sources instead of near-duplicate chunks of one document.
"""

from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def mmr(
    candidates: list[T],
    similarity: Callable[[T, T], float],
    top_k: int,
    lambda_: float = 0.7,
) -> list[T]:
    """Reorder ``candidates`` (objects with ``score``, best first) by MMR."""
    if len(candidates) <= 1:
        return candidates[:top_k]
    best = max(c.score for c in candidates) or 1.0
    remaining = list(candidates)
    picked: list[T] = []
    while remaining and len(picked) < top_k:

        def gain(c: T) -> float:
            redundancy = max((similarity(c, p) for p in picked), default=0.0)
            return lambda_ * (c.score / best) - (1 - lambda_) * redundancy

        choice = max(remaining, key=gain)
        picked.append(choice)
        remaining.remove(choice)
    return picked
