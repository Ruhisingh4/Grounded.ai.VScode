"""Map inline [n] markers in an answer to source metadata."""

import re
from collections.abc import Sequence

_MARKER = re.compile(r"\[(\d+)\]")


def format_citation(title: str, owner: str, licence: str, page: int | None = None) -> str:
    page_part = f", p. {page}" if page else ""
    owner_part = f" by {owner}" if owner else ""
    return f"{title}{page_part}{owner_part}, licensed under {licence}"


def referenced_indices(answer: str, n_sources: int) -> list[int]:
    """Source numbers cited in the answer, in order of first appearance (valid ones only)."""
    seen: list[int] = []
    for match in _MARKER.finditer(answer):
        index = int(match.group(1))
        if 1 <= index <= n_sources and index not in seen:
            seen.append(index)
    return seen


def build_citations(answer: str, chunks: Sequence) -> list[dict]:
    indices = referenced_indices(answer, len(chunks))
    return [
        {
            "index": i,
            "document_id": chunks[i - 1].document_id,
            "title": chunks[i - 1].title,
            "owner": chunks[i - 1].owner,
            "licence": chunks[i - 1].licence,
            "source_url": chunks[i - 1].source_url,
            "page": chunks[i - 1].page,
        }
        for i in indices
    ]
