"""Verbatim guard: measure word n-gram overlap with the sources and trim long quotes."""

import re
from typing import List, Optional, Sequence, Tuple

from grounded.retrieval.policy import JurisdictionPolicy

_WORD = re.compile(r"\S+")
_NON_WORD = re.compile(r"[^\w]")

Span = Tuple[int, int]  # inclusive token indices in the answer


def _normalise(token: str) -> str:
    return _NON_WORD.sub("", token.lower())


def _shared_runs(answer: Sequence[str], source: Sequence[str], min_len: int) -> List[Span]:
    """Maximal runs of consecutive answer tokens that also appear consecutively in source.

    Longest-common-substring dynamic programming over tokens: O(len(answer) * len(source)).
    """
    best_end = [0] * len(answer)
    prev = [0] * (len(source) + 1)
    for i, token in enumerate(answer):
        cur = [0] * (len(source) + 1)
        if token:
            for j, other in enumerate(source):
                if token == other:
                    cur[j + 1] = prev[j] + 1
                    if cur[j + 1] > best_end[i]:
                        best_end[i] = cur[j + 1]
        prev = cur

    spans = [(i - length + 1, i) for i, length in enumerate(best_end) if length >= min_len]
    # drop spans contained in a longer one
    spans.sort(key=lambda s: (s[0], -s[1]))
    maximal: List[Span] = []
    for start, end in spans:
        if maximal and start >= maximal[-1][0] and end <= maximal[-1][1]:
            continue
        maximal.append((start, end))
    return maximal


def _merge(spans: List[Span]) -> List[Span]:
    merged: List[Span] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


class VerbatimGuard:
    def __init__(self, max_quote_length: int = 25, min_ngram: int = 5):
        """
        Args:
            max_quote_length: longest run of words that may be copied verbatim from a source.
            min_ngram: shortest shared run that counts towards the overlap percentage.
        """
        self.max_quote_length = max_quote_length
        self.min_ngram = min_ngram

    def set_jurisdiction(self, jurisdiction: str) -> None:
        self.max_quote_length = JurisdictionPolicy(jurisdiction).quote_limit

    def calculate_overlap_percentage(self, answer: str, chunk: str) -> float:
        return self.overlap_against(answer, [chunk])

    def overlap_against(self, answer: str, chunks: Sequence[str]) -> float:
        """Percentage (0-100) of answer words inside an n-gram shared with any source."""
        tokens = [_normalise(t) for t in _WORD.findall(answer)]
        countable = sum(1 for t in tokens if t)
        if not countable:
            return 0.0
        covered = set()
        for chunk in chunks:
            source = [_normalise(t) for t in _WORD.findall(chunk)]
            for start, end in _shared_runs(tokens, source, self.min_ngram):
                covered.update(i for i in range(start, end + 1) if tokens[i])
        return round(100.0 * len(covered) / countable, 1)

    def apply(
        self, answer: str, chunks: Sequence[str], max_quote_length: Optional[int] = None
    ) -> Tuple[str, List[str]]:
        """Trim every verbatim run longer than the quote limit.

        Each such run keeps its first ``max_quote_length`` words followed by an ellipsis.
        Returns (guarded answer, list of the original over-long quotes).
        """
        limit = max_quote_length or self.max_quote_length
        matches = list(_WORD.finditer(answer))
        tokens = [_normalise(m.group()) for m in matches]

        long_runs: List[Span] = []
        for chunk in chunks:
            source = [_normalise(t) for t in _WORD.findall(chunk)]
            long_runs.extend(_shared_runs(tokens, source, limit + 1))
        if not long_runs:
            return answer, []

        pieces: List[str] = []
        quotes: List[str] = []
        cursor = 0
        for start, end in _merge(long_runs):
            quotes.append(answer[matches[start].start(): matches[end].end()])
            cut_from = matches[start + limit].start()
            pieces.append(answer[cursor:cut_from].rstrip())
            pieces.append(" …")
            cursor = matches[end].end()
        pieces.append(answer[cursor:])
        return "".join(pieces), quotes

    # Original API name
    def guard_answer(self, answer: str, chunks: List[str]) -> str:
        return self.apply(answer, chunks)[0]
