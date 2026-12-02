"""Retrieve passages for a question, applying the jurisdiction's licence policy.

Pipeline: candidate search (BM25, semantic or hybrid RRF) -> licence policy
filter -> rerank (term coverage for BM25, MMR diversity for dense modes).
"""

from dataclasses import dataclass

from sqlmodel import Session, select

from grounded.index.hybrid import Hit
from grounded.models.db import Chunk, Document
from grounded.retrieval.diversity import mmr
from grounded.retrieval.policy import JurisdictionPolicy
from grounded.retrieval.reranker import rerank


@dataclass
class RetrievedChunk:
    chunk_id: int
    document_id: int
    text: str
    page: int | None
    score: float
    title: str
    owner: str
    licence: str
    source_url: str
    bm25_rank: int | None = None
    semantic_rank: int | None = None
    bm25_score: float | None = None
    semantic_score: float | None = None


class Retriever:
    def __init__(self, session: Session, index):
        """``index`` is a HybridIndex, or a plain BM25Index (lexical only)."""
        self.session = session
        self.index = index

    def _candidates(self, question: str, depth: int, mode: str) -> list[Hit]:
        if hasattr(self.index, "search_detailed"):
            return self.index.search_detailed(question, depth, mode)
        return [
            Hit(cid, score, bm25_score=score, bm25_rank=rank)
            for rank, (cid, score) in enumerate(self.index.search(question, top_k=depth), start=1)
        ]

    def retrieve(
        self, question: str, policy: JurisdictionPolicy, top_k: int = 5, mode: str = "hybrid"
    ) -> tuple[list[RetrievedChunk], list[str]]:
        """Return (allowed passages, titles of documents excluded by policy)."""
        self.index.sync(self.session)
        hits = {h.chunk_id: h for h in self._candidates(question, top_k * 4, mode)}
        if not hits:
            return [], []

        rows = self.session.exec(
            select(Chunk, Document)
            .join(Document, Document.id == Chunk.document_id)
            .where(Chunk.id.in_(list(hits)))
        ).all()

        allowed: list[RetrievedChunk] = []
        excluded: set = set()
        for chunk, doc in rows:
            if not policy.is_licence_allowed(doc.licence):
                excluded.add(doc.title)
                continue
            hit = hits[chunk.id]
            allowed.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=doc.id,
                    text=chunk.text,
                    page=chunk.page,
                    score=hit.score,
                    title=doc.title,
                    owner=doc.owner,
                    licence=doc.licence,
                    source_url=doc.source_url,
                    bm25_rank=hit.bm25_rank,
                    semantic_rank=hit.semantic_rank,
                    bm25_score=hit.bm25_score,
                    semantic_score=hit.semantic_score,
                )
            )
        allowed.sort(key=lambda c: c.score, reverse=True)

        semantic = getattr(self.index, "semantic", None)
        if mode == "bm25" or semantic is None or not semantic.available:
            ranked = rerank(question, allowed)[:top_k]
        else:
            ranked = mmr(allowed, lambda a, b: semantic.similarity(a.chunk_id, b.chunk_id), top_k)
        return ranked, sorted(excluded)
