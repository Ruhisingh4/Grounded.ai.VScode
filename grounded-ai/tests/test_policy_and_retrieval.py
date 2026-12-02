import pytest

from grounded.generation.answer import NOT_FOUND, extractive_answer
from grounded.index.bm25 import BM25Index
from grounded.models.db import engine_args
from grounded.retrieval.policy import JurisdictionPolicy, filter_chunks_by_policy
from grounded.retrieval.retriever import RetrievedChunk


@pytest.mark.parametrize("licence", ["CC-BY-4.0", "Public Domain", "Unknown", "Proprietary"])
def test_us_allows_every_licence(licence):
    assert JurisdictionPolicy("US").is_licence_allowed(licence)


@pytest.mark.parametrize(
    "licence, allowed",
    [("CC-BY-4.0", True), ("Public Domain", True), ("unknown", False), ("Proprietary", False), ("", False)],
)
def test_india_excludes_unknown_and_proprietary(licence, allowed):
    assert JurisdictionPolicy("IN").is_licence_allowed(licence) is allowed


def test_filter_chunks_by_policy():
    chunks = [{"licence": "CC0-1.0"}, {"licence": "Unknown"}]
    assert filter_chunks_by_policy(chunks, JurisdictionPolicy("IN")) == [{"licence": "CC0-1.0"}]


def test_bm25_ranks_the_relevant_passage_first():
    index = BM25Index()
    index.build(
        [
            (1, "Creative Commons licences grant permissions in advance."),
            (2, "Notice and takedown procedures for hosting providers."),
            (3, "The fair use factors include market harm and the amount taken."),
        ]
    )
    results = index.search("what are the fair use factors?", top_k=3)
    assert results[0][0] == 3
    assert index.search("zebra giraffe", top_k=3) == []


def _chunk(text, rank_score=1.0):
    return RetrievedChunk(1, 1, text, None, rank_score, "T", "O", "CC0-1.0", "")


def test_extractive_answer_quotes_within_limit_and_cites():
    sentence = (
        " ".join(["filler"] * 30)
        + " intermediary must disable access for 21 days "
        + " ".join(["more"] * 30)
        + "."
    )
    answer = extractive_answer(
        "how long must the intermediary disable access", [_chunk(sentence)], quote_limit=15
    )
    quote = answer.splitlines()[1]
    assert "21 days" in quote and quote.endswith("[1]")
    words = quote.split('"')[1].replace("…", "").split()
    assert len(words) <= 15


def test_extractive_answer_without_match():
    assert extractive_answer("zebra", [_chunk("Nothing relevant in this sentence at all.")]) == NOT_FOUND


def test_postgres_urls_use_pg8000_with_ssl():
    url, kwargs = engine_args("postgres://u:p@ep-x.neon.tech/db?sslmode=require&channel_binding=require")
    assert url == "postgresql+pg8000://u:p@ep-x.neon.tech/db"
    assert "ssl_context" in kwargs["connect_args"]
