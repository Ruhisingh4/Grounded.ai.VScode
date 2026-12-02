"""Answer a question end to end: retrieve -> generate -> verbatim guard -> cite -> audit."""

import re
from typing import List, Optional, Sequence

from sqlmodel import Session

from grounded.compliance.audit_log import log_event
from grounded.config import settings
from grounded.generation.citations import build_citations
from grounded.generation.llm import LLMClient
from grounded.generation.prompts import build_system_prompt, build_user_prompt
from grounded.generation.verbatim_guard import VerbatimGuard
from grounded.index.embedder import tokenize
from grounded.index.vector_store import BM25Index
from grounded.retrieval.policy import JurisdictionPolicy
from grounded.retrieval.retriever import RetrievedChunk, Retriever

NOT_FOUND = "I could not find this in the library."

_SENTENCE = re.compile(r"\n+|(?<=[.!?;])\s+(?=[A-Z0-9\"'(])")


def _best_window(words: List[str], terms: set, size: int) -> str:
    """The ``size``-word excerpt of a sentence containing the most query terms."""
    if len(words) <= size:
        return " ".join(words)
    word_terms = [set(tokenize(w)) for w in words]
    best_start, best_key = 0, (-1, 0)
    for start in range(len(words) - size + 1):
        window = word_terms[start:start + size]
        hits = len(terms & set().union(*window))
        lead = next((i for i, t in enumerate(window) if t & terms), size)
        # most query terms first; on ties, start at the first match so the
        # words that follow it (usually the actual answer) are kept
        key = (hits, -lead)
        if key > best_key:
            best_start, best_key = start, key
    excerpt = " ".join(words[best_start:best_start + size])
    prefix = "… " if best_start > 0 else ""
    suffix = " …" if best_start + size < len(words) else ""
    return prefix + excerpt + suffix


def extractive_answer(
    question: str, chunks: Sequence[RetrievedChunk], quote_limit: int = 25, max_quotes: int = 3
) -> str:
    """Fallback when no LLM is configured: short, attributed quotations.

    Each quote is the part of a matching source sentence (at most ``quote_limit``
    words) that best covers the question, so it stays inside the quote limit.
    """
    terms = set(tokenize(question))
    if not terms:
        return NOT_FOUND
    candidates = []
    for rank, chunk in enumerate(chunks, start=1):
        for sentence in _SENTENCE.split(chunk.text):
            sentence = sentence.strip()
            if sentence.startswith("#") or len(sentence.split()) < 5:
                continue  # skip headings and fragments
            excerpt = _best_window(sentence.split(), terms, quote_limit)
            matched = len(terms & set(tokenize(excerpt)))
            if matched:
                # prefer stronger matches, then higher-ranked sources
                candidates.append((matched / len(terms), -rank, excerpt, rank))
    if not candidates:
        return NOT_FOUND
    candidates.sort(reverse=True)
    picked, seen = [], set()
    for _, _, excerpt, rank in candidates:
        if excerpt in seen:
            continue
        seen.add(excerpt)
        picked.append(f'- "{excerpt}" [{rank}]')
        if len(picked) == max_quotes:
            break
    return "Relevant passages from the library:\n" + "\n".join(picked)


def answer_question(
    session: Session,
    index: BM25Index,
    question: str,
    jurisdiction: Optional[str] = None,
    top_k: Optional[int] = None,
    llm: Optional[LLMClient] = None,
) -> dict:
    policy = JurisdictionPolicy(jurisdiction or settings.jurisdiction)
    llm = llm or LLMClient()
    quote_limit = settings.quote_limit or policy.quote_limit

    chunks, excluded = Retriever(session, index).retrieve(
        question, policy, top_k or settings.top_k
    )

    mode = "none"
    if not chunks:
        text = NOT_FOUND
    else:
        text = llm.generate(build_system_prompt(quote_limit), build_user_prompt(question, chunks))
        mode = llm.mode if text else "extractive"
        if not text:
            text = extractive_answer(question, chunks, quote_limit)

    guard = VerbatimGuard(max_quote_length=quote_limit)
    sources_text = [c.text for c in chunks]
    guarded, trimmed = guard.apply(text, sources_text)
    overlap = guard.overlap_against(guarded, sources_text)
    citations = build_citations(guarded, chunks) if text != NOT_FOUND else []

    cited_docs: List[int] = []
    for c in citations:
        if c["document_id"] not in cited_docs:
            cited_docs.append(c["document_id"])
    log_event(
        session,
        "query",
        None,
        {
            "question": question,
            "jurisdiction": policy.jurisdiction,
            "mode": mode,
            "cited_documents": cited_docs,
            "excluded": excluded,
            "overlap_pct": overlap,
            "trimmed_quotes": len(trimmed),
        },
    )
    for doc_id in cited_docs:
        log_event(session, "cite", doc_id, {"question": question})
    session.commit()

    return {
        "answer": guarded,
        "citations": citations,
        "compliance": {
            "jurisdiction": policy.jurisdiction,
            "generation_mode": mode,
            "sources": list(dict.fromkeys(c["title"] for c in citations)),
            "licences": sorted({c["licence"] for c in citations}),
            "overlap_pct": overlap,
            "overlap_limit": settings.overlap_limit,
            "within_overlap_limit": overlap <= settings.overlap_limit,
            "quote_limit": quote_limit,
            "trimmed_quotes": trimmed,
            "excluded_docs": excluded,
        },
    }
