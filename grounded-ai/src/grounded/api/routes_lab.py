"""Model lab: the 3-D embedding map, live search and the retrieval benchmark."""

import time

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from grounded.api.deps import get_index, get_session
from grounded.evaluation.benchmark import CASES, evaluate_case, run_benchmark
from grounded.generation.answer import describe_hit, preview, query_point
from grounded.index.hybrid import MODES, HybridIndex
from grounded.models.db import Chunk, Document
from grounded.models.schemas import EvalCaseRequest, SearchRequest
from grounded.retrieval.policy import JurisdictionPolicy
from grounded.retrieval.retriever import Retriever

router = APIRouter(tags=["lab"])


@router.get("/map")
def embedding_map(session: Session = Depends(get_session), index: HybridIndex = Depends(get_index)):
    """Every chunk as a point in the 3-D PCA projection of the latent semantic space."""
    index.sync(session)
    coords = {cid: (x, y, z) for cid, x, y, z in index.semantic.points()}
    rows = session.exec(select(Chunk, Document).join(Document, Document.id == Chunk.document_id)).all()
    documents: dict[int, dict] = {}
    points = []
    for chunk, doc in rows:
        documents.setdefault(doc.id, {"id": doc.id, "title": doc.title, "licence": doc.licence})
        if chunk.id in coords:
            x, y, z = coords[chunk.id]
            points.append(
                {
                    "chunk_id": chunk.id,
                    "document_id": doc.id,
                    "title": doc.title,
                    "licence": doc.licence,
                    "position": chunk.position,
                    "x": x,
                    "y": y,
                    "z": z,
                    "preview": preview(chunk.text, 200),
                }
            )
    return {
        "semantic": index.semantic.available,
        "dims": index.semantic.dims,
        "vocabulary": len(index.semantic.vocab),
        "documents": sorted(documents.values(), key=lambda d: d["id"]),
        "points": points,
    }


@router.post("/search")
def search(
    request: SearchRequest,
    session: Session = Depends(get_session),
    index: HybridIndex = Depends(get_index),
):
    """Retrieval only (no generation, not audited): used for live search-as-you-type."""
    start = time.perf_counter()
    chunks, excluded = Retriever(session, index).retrieve(
        request.query, JurisdictionPolicy(request.jurisdiction), request.top_k, request.mode
    )
    return {
        "mode": request.mode,
        "ms": round((time.perf_counter() - start) * 1000, 2),
        "results": [describe_hit(i, c) for i, c in enumerate(chunks, start=1)],
        "excluded_docs": excluded,
        "query_point": query_point(index, request.query),
    }


@router.get("/eval/cases")
def eval_cases():
    return {
        "modes": list(MODES),
        "cases": [
            {
                "index": i,
                "question": c.question,
                "jurisdiction": c.jurisdiction,
                "expected": list(c.expected),
                "kind": c.kind,
            }
            for i, c in enumerate(CASES)
        ],
    }


@router.post("/eval/case")
def eval_case(
    request: EvalCaseRequest,
    session: Session = Depends(get_session),
    index: HybridIndex = Depends(get_index),
):
    """Score one benchmark case under one retrieval mode (the UI streams these live)."""
    if request.index >= len(CASES):
        raise HTTPException(404, "No such benchmark case")
    return evaluate_case(session, index, request.index, request.mode, request.k)


@router.get("/eval/run")
def eval_run(k: int = 5, session: Session = Depends(get_session), index: HybridIndex = Depends(get_index)):
    """The whole benchmark under every mode in one call."""
    report = run_benchmark(session, index, k=max(1, min(k, 10)))
    return {mode: {key: v for key, v in r.items() if key != "results"} for mode, r in report.items()}
