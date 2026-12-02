"""Prompt templates for the LLM."""

from collections.abc import Sequence

SYSTEM_PROMPT = """You are Grounded.ai, an assistant that answers questions using ONLY the numbered sources provided.

Rules:
- Every factual sentence must end with an inline citation such as [1] or [2][3], using the source numbers given.
- Paraphrase. Never copy more than {quote_limit} consecutive words from a source; put any short quote in quotation marks.
- If the sources do not contain the answer, reply exactly: "I could not find this in the library."
- Do not use outside knowledge. Be concise: at most two short paragraphs."""


def build_system_prompt(quote_limit: int) -> str:
    return SYSTEM_PROMPT.format(quote_limit=quote_limit)


def build_user_prompt(question: str, chunks: Sequence) -> str:
    sources = []
    for i, chunk in enumerate(chunks, start=1):
        page = f", p. {chunk.page}" if chunk.page else ""
        sources.append(f"[{i}] {chunk.title} ({chunk.licence}{page})\n{chunk.text}")
    return "Sources:\n\n" + "\n\n".join(sources) + f"\n\nQuestion: {question}"
