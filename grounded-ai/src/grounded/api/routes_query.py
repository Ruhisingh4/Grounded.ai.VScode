from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

class QueryRequest(BaseModel):
    question: str
    jurisdiction: Optional[str] = None
    top_k: Optional[int] = 5

class Citation(BaseModel):
    title: str
    owner: str
    licence: str
    page: Optional[int] = None

class ComplianceInfo(BaseModel):
    sources: List[Citation]
    licences: List[str]
    overlap_pct: float
    trimmed_quotes: List[str]
    excluded_docs: List[str]

class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]
    compliance: ComplianceInfo

@router.post("/ask", response_model=QueryResponse)
async def ask_question(request: QueryRequest):
    # Placeholder for the actual implementation
    raise HTTPException(status_code=501, detail="Not implemented yet")

@router.get("/health")
async def health_check():
    return {"status": "healthy"}