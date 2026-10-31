import pytest
from src.grounded.generation.verbatim_guard import VerbatimGuard

@pytest.fixture
def verbatim_guard():
    return VerbatimGuard()

def test_trim_quotes_within_limit(verbatim_guard):
    answer = "This is a sample answer that includes a quote from the document."
    chunks = [
        "This is a sample answer that includes a quote from the document.",
        "Another chunk of text that is not quoted."
    ]
    trimmed_answer, trimmed_quotes = verbatim_guard.apply(answer, chunks, max_quote_length=25)
    assert len(trimmed_quotes) == 1
    assert "This is a sample answer" in trimmed_answer

def test_trim_quotes_exceeding_limit(verbatim_guard):
    answer = "This is a long answer that includes a very long quote from the document that exceeds the limit."
    chunks = [
        "This is a long answer that includes a very long quote from the document that exceeds the limit."
    ]
    trimmed_answer, trimmed_quotes = verbatim_guard.apply(answer, chunks, max_quote_length=25)
    assert len(trimmed_quotes) == 1
    assert "This is a long answer" in trimmed_answer
    assert "very long quote from the document that exceeds the limit" not in trimmed_answer

def test_no_trim_needed(verbatim_guard):
    answer = "This answer does not quote any document."
    chunks = [
        "This is a completely different chunk of text."
    ]
    trimmed_answer, trimmed_quotes = verbatim_guard.apply(answer, chunks, max_quote_length=25)
    assert trimmed_answer == answer
    assert len(trimmed_quotes) == 0

def test_overlap_percentage_calculation(verbatim_guard):
    answer = "This is a sample answer that includes a quote from the document."
    chunks = [
        "This is a sample answer that includes a quote from the document."
    ]
    overlap_pct = verbatim_guard.calculate_overlap_percentage(answer, chunks[0])
    assert overlap_pct > 0
    assert overlap_pct <= 100

def test_jurisdiction_mode_us(verbatim_guard):
    verbatim_guard.set_jurisdiction('US')
    # Add tests specific to US jurisdiction rules

def test_jurisdiction_mode_in(verbatim_guard):
    verbatim_guard.set_jurisdiction('IN')
    # Add tests specific to Indian jurisdiction rules