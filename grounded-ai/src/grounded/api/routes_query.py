"""Question answering."""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from grounded.api.deps import get_index, get_session
from grounded.generation.answer import answer_question
from grounded.index.vector_store import BM25Index
from grounded.models.schemas import QueryRequest, QueryResponse

router = APIRouter(tags=["query"])


@router.post("/ask", response_model=QueryResponse)
def ask(
    request: QueryRequest,
    session: Session = Depends(get_session),
    index: BM25Index = Depends(get_index),
):
    try:
        return answer_question(
            session, index, request.question, request.jurisdiction, request.top_k
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
