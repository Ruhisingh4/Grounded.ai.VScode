"""Retrieve passages for a question, applying the jurisdiction's licence policy."""

from dataclasses import dataclass

from sqlmodel import Session, select

from grounded.index.bm25 import BM25Index
from grounded.models.db import Chunk, Document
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


class Retriever:
    def __init__(self, session: Session, index: BM25Index):
        self.session = session
        self.index = index

    def retrieve(
        self, question: str, policy: JurisdictionPolicy, top_k: int = 5
    ) -> tuple[list[RetrievedChunk], list[str]]:
        """Return (allowed passages, titles of documents excluded by policy)."""
        self.index.sync(self.session)
        hits = self.index.search(question, top_k=top_k * 4)
        if not hits:
            return [], []

        scores = dict(hits)
        rows = self.session.exec(
            select(Chunk, Document)
            .join(Document, Document.id == Chunk.document_id)
            .where(Chunk.id.in_(list(scores)))
        ).all()

        allowed: list[RetrievedChunk] = []
        excluded: set = set()
        for chunk, doc in rows:
            if not policy.is_licence_allowed(doc.licence):
                excluded.add(doc.title)
                continue
            allowed.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=doc.id,
                    text=chunk.text,
                    page=chunk.page,
                    score=scores[chunk.id],
                    title=doc.title,
                    owner=doc.owner,
                    licence=doc.licence,
                    source_url=doc.source_url,
                )
            )
        return rerank(question, allowed)[:top_k], sorted(excluded)
