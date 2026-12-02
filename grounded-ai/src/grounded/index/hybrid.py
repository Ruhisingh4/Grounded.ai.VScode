"""Hybrid retrieval: BM25 (lexical) + LSA (semantic), fused with Reciprocal Rank Fusion.

RRF scores each passage by sum(1 / (k + rank)) over the rankers that returned it
(Cormack et al., 2009). It needs no score calibration between the two very
different scoring functions, and it rewards passages both rankers agree on.
"""

import threading
from dataclasses import dataclass

from sqlalchemy import func
from sqlmodel import Session, select

from grounded.index.bm25 import BM25Index
from grounded.index.semantic import SemanticIndex
from grounded.models.db import Chunk

MODES = ("bm25", "semantic", "hybrid")


@dataclass
class Hit:
    chunk_id: int
    score: float
    bm25_score: float | None = None
    bm25_rank: int | None = None
    semantic_score: float | None = None
    semantic_rank: int | None = None


class HybridIndex:
    def __init__(self, rrf_k: int = 60, depth: int = 50):
        self.rrf_k = rrf_k
        self.depth = depth  # candidates each ranker contributes to the fusion
        self.bm25 = BM25Index()
        self.semantic = SemanticIndex()
        self._signature: tuple | None = None
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self.bm25)

    def build(self, rows: list[tuple[int, str]]) -> None:
        self.bm25.build(rows)
        self.semantic.build(rows)

    def sync(self, session: Session) -> None:
        """Rebuild both indexes when the chunk table changes (row count + max id)."""
        signature = tuple(session.exec(select(func.count(Chunk.id), func.max(Chunk.id))).one())
        if signature == self._signature:
            return
        with self._lock:
            if signature == self._signature:
                return
            self.build(list(session.exec(select(Chunk.id, Chunk.text))))
            self._signature = signature

    def search(self, query: str, top_k: int = 5, mode: str = "hybrid") -> list[tuple[int, float]]:
        return [(h.chunk_id, h.score) for h in self.search_detailed(query, top_k, mode)]

    def search_detailed(self, query: str, top_k: int = 5, mode: str = "hybrid") -> list[Hit]:
        if mode not in MODES:
            raise ValueError(f"mode must be one of {', '.join(MODES)}")
        depth = max(top_k, self.depth)
        lexical = self.bm25.search(query, depth) if mode != "semantic" else []
        dense = self.semantic.search(query, depth) if mode != "bm25" else []

        hits: dict[int, Hit] = {}
        for rank, (cid, score) in enumerate(lexical, start=1):
            hits[cid] = Hit(cid, 0.0, bm25_score=round(score, 4), bm25_rank=rank)
        for rank, (cid, score) in enumerate(dense, start=1):
            hit = hits.setdefault(cid, Hit(cid, 0.0))
            hit.semantic_score, hit.semantic_rank = round(score, 4), rank

        for hit in hits.values():
            if mode == "bm25":
                hit.score = hit.bm25_score or 0.0
            elif mode == "semantic":
                hit.score = hit.semantic_score or 0.0
            else:
                hit.score = sum(1.0 / (self.rrf_k + r) for r in (hit.bm25_rank, hit.semantic_rank) if r)
        return sorted(hits.values(), key=lambda h: h.score, reverse=True)[:top_k]
