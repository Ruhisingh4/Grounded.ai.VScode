"""Answer a question end to end: retrieve -> generate -> verbatim guard -> cite -> audit."""

import re
import time
from collections.abc import Sequence

from sqlmodel import Session

from grounded.compliance.audit_log import log_event
from grounded.config import settings
from grounded.generation.citations import build_citations
from grounded.generation.llm import LLMClient
from grounded.generation.prompts import build_system_prompt, build_user_prompt
from grounded.generation.verbatim_guard import VerbatimGuard
from grounded.index.tokenizer import tokenize
from grounded.retrieval.policy import JurisdictionPolicy
from grounded.retrieval.retriever import RetrievedChunk, Retriever

NOT_FOUND = "I could not find this in the library."

_SENTENCE = re.compile(r"\n+|(?<=[.!?;])\s+(?=[A-Z0-9\"'(])")


def _best_window(words: list[str], terms: set, size: int) -> str:
    """The ``size``-word excerpt of a sentence containing the most query terms."""
    if len(words) <= size:
        return " ".join(words)
    word_terms = [set(tokenize(w)) for w in words]
    best_start, best_key = 0, (-1, 0)
    for start in range(len(words) - size + 1):
        window = word_terms[start : start + size]
        hits = len(terms & set().union(*window))
        lead = next((i for i, t in enumerate(window) if t & terms), size)
        # most query terms first; on ties, start at the first match so the
        # words that follow it (usually the actual answer) are kept
        key = (hits, -lead)
        if key > best_key:
            best_start, best_key = start, key
    excerpt = " ".join(words[best_start : best_start + size])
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


def preview(text: str, limit: int) -> str:
    """One-line excerpt without markdown heading markers."""
    return " ".join(re.sub(r"(?m)^#+\s*", "", text).split())[:limit]


def describe_hit(rank: int, chunk: RetrievedChunk) -> dict:
    """A retrieved passage as shown in the UI's retrieval trace."""
    return {
        "rank": rank,
        "chunk_id": chunk.chunk_id,
        "document_id": chunk.document_id,
        "title": chunk.title,
        "licence": chunk.licence,
        "score": round(chunk.score, 5),
        "bm25_rank": chunk.bm25_rank,
        "bm25_score": chunk.bm25_score,
        "semantic_rank": chunk.semantic_rank,
        "semantic_score": chunk.semantic_score,
        "preview": preview(chunk.text, 220),
    }


def query_point(index, question: str) -> list[float] | None:
    """Where the question lands in the 3-D projection of the semantic space."""
    semantic = getattr(index, "semantic", None)
    return semantic.project_query(question) if semantic is not None else None


def answer_question(
    session: Session,
    index,
    question: str,
    jurisdiction: str | None = None,
    top_k: int | None = None,
    llm: LLMClient | None = None,
    retrieval_mode: str = "hybrid",
) -> dict:
    policy = JurisdictionPolicy(jurisdiction or settings.jurisdiction)
    llm = llm or LLMClient()
    quote_limit = settings.quote_limit or policy.quote_limit
    stages: list[dict] = []
    clock = time.perf_counter()

    def lap(name: str, detail: str) -> None:
        nonlocal clock
        now = time.perf_counter()
        stages.append({"name": name, "ms": round((now - clock) * 1000, 2), "detail": detail})
        clock = now

    chunks, excluded = Retriever(session, index).retrieve(
        question, policy, top_k or settings.top_k, retrieval_mode
    )
    lap(
        "Retrieve",
        f"{retrieval_mode} search + {policy.jurisdiction} licence policy: "
        f"{len(chunks)} passages kept, {len(excluded)} documents excluded",
    )

    mode = "none"
    if not chunks:
        text = NOT_FOUND
    else:
        text = llm.generate(build_system_prompt(quote_limit), build_user_prompt(question, chunks))
        mode = llm.mode if text else "extractive"
        if not text:
            text = extractive_answer(question, chunks, quote_limit)
    lap("Generate", mode)

    guard = VerbatimGuard(max_quote_length=quote_limit)
    sources_text = [c.text for c in chunks]
    guarded, trimmed = guard.apply(text, sources_text)
    overlap = guard.overlap_against(guarded, sources_text)
    lap("Verbatim guard", f"{overlap}% overlap, {len(trimmed)} quotes trimmed (limit {quote_limit} words)")

    citations = build_citations(guarded, chunks) if text != NOT_FOUND else []
    cited_docs: list[int] = []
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
            "retrieval": retrieval_mode,
            "cited_documents": cited_docs,
            "excluded": excluded,
            "overlap_pct": overlap,
            "trimmed_quotes": len(trimmed),
        },
    )
    for doc_id in cited_docs:
        log_event(session, "cite", doc_id, {"question": question})
    session.commit()
    lap("Cite + audit", f"{len(citations)} citations, {len(cited_docs)} documents logged")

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
        "trace": {
            "retrieval_mode": retrieval_mode,
            "stages": stages,
            "total_ms": round(sum(s["ms"] for s in stages), 2),
            "retrieved": [describe_hit(i, c) for i, c in enumerate(chunks, start=1)],
            "query_point": query_point(index, question),
        },
    }
