"""Split document text into overlapping passages."""

import re
from typing import List, Optional, Sequence, Tuple

_SPACES = re.compile(r"[ \t\r\f\v]+")
_BREAKS = re.compile(r"\s*\n\s*")


def _normalise(text: str) -> str:
    """Collapse runs of spaces, and keep single line breaks between lines/paragraphs."""
    return _BREAKS.sub("\n", _SPACES.sub(" ", text)).strip()


def _last_break(text: str, lo: int, hi: int) -> int:
    return max(text.rfind(" ", lo, hi), text.rfind("\n", lo, hi))


def chunk_text(text: str, max_length: int = 800, overlap: int = 120) -> List[str]:
    """Split text into chunks of at most ``max_length`` characters.

    Consecutive chunks share roughly ``overlap`` characters, and cuts are made
    on word boundaries where possible.
    """
    if max_length <= 0:
        raise ValueError("max_length must be positive")
    if not 0 <= overlap < max_length:
        raise ValueError("overlap must be >= 0 and smaller than max_length")

    text = _normalise(text)
    chunks: List[str] = []
    start, n = 0, len(text)
    while start < n:
        end = min(start + max_length, n)
        if end < n:
            cut = _last_break(text, start + max_length // 2, end + 1)
            if cut > start:
                end = cut
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        next_start = end - overlap
        if overlap:
            # begin the next chunk on a word boundary
            boundary = re.compile(r"\s").search(text, next_start, end)
            if boundary:
                next_start = boundary.end()
        start = max(next_start, start + 1)
    return chunks


def chunk_pages(
    pages: Sequence[Tuple[Optional[int], str]], max_length: int = 800, overlap: int = 120
) -> List[Tuple[Optional[int], str]]:
    """Chunk each page separately so every chunk keeps its page number."""
    out: List[Tuple[Optional[int], str]] = []
    for page, text in pages:
        out.extend((page, chunk) for chunk in chunk_text(text, max_length, overlap))
    return out
