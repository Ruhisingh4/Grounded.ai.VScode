"""In-memory BM25 index over the chunks table, in pure Python.

Each serverless instance keeps its own copy and re-syncs from the database
whenever the chunk table changes (detected by row count + max id), so uploads
and takedowns made on another instance are picked up on the next request.
"""

import math
import threading
from collections import Counter
from typing import Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlmodel import Session, select

from grounded.index.embedder import tokenize
from grounded.models.db import Chunk


class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._tf: Dict[int, Counter] = {}
        self._len: Dict[int, int] = {}
        self._df: Counter = Counter()
        self._postings: Dict[str, List[int]] = {}
        self._signature: Optional[Tuple[int, Optional[int]]] = None
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._tf)

    def build(self, rows: List[Tuple[int, str]]) -> None:
        tf: Dict[int, Counter] = {}
        lengths: Dict[int, int] = {}
        df: Counter = Counter()
        postings: Dict[str, List[int]] = {}
        for chunk_id, text in rows:
            counts = Counter(tokenize(text))
            tf[chunk_id] = counts
            lengths[chunk_id] = sum(counts.values())
            for term in counts:
                df[term] += 1
                postings.setdefault(term, []).append(chunk_id)
        self._tf, self._len, self._df, self._postings = tf, lengths, df, postings

    def sync(self, session: Session) -> None:
        """Rebuild from the database if the chunk table changed since the last build."""
        count, max_id = session.exec(select(func.count(Chunk.id), func.max(Chunk.id))).one()
        signature = (count, max_id)
        if signature == self._signature:
            return
        with self._lock:
            if signature == self._signature:
                return
            rows = list(session.exec(select(Chunk.id, Chunk.text)))
            self.build(rows)
            self._signature = signature

    def search(self, query: str, top_k: int = 5) -> List[Tuple[int, float]]:
        terms = set(tokenize(query))
        n_docs = len(self._tf)
        if not terms or not n_docs:
            return []
        avg_len = sum(self._len.values()) / n_docs or 1.0
        scores: Dict[int, float] = {}
        for term in terms:
            df = self._df.get(term, 0)
            if not df:
                continue
            idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
            for chunk_id in self._postings[term]:
                freq = self._tf[chunk_id][term]
                norm = freq + self.k1 * (1 - self.b + self.b * self._len[chunk_id] / avg_len)
                scores[chunk_id] = scores.get(chunk_id, 0.0) + idf * freq * (self.k1 + 1) / norm
        return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]


# Kept for backwards compatibility with the original module name.
VectorStore = BM25Index
