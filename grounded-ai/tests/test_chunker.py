import pytest

from grounded.ingestion.chunker import chunk_pages, chunk_text


def test_empty_text_gives_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("   \n\n  ") == []


def test_short_text_is_a_single_chunk():
    assert chunk_text("Short text.") == ["Short text."]


def test_whitespace_is_normalised():
    assert chunk_text("a   b\t c\n\n\nd") == ["a b c\nd"]


def test_long_text_is_split_within_max_length_with_overlap():
    words = [f"word{i}" for i in range(400)]
    chunks = chunk_text(" ".join(words), max_length=200, overlap=50)

    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)
    # cuts happen on word boundaries
    assert all(w.startswith("word") for c in chunks for w in c.split())
    # consecutive chunks overlap
    for first, second in zip(chunks, chunks[1:], strict=False):
        assert second.split()[0] in first.split()
    # nothing is lost
    assert set(words) == {w for c in chunks for w in c.split()}


def test_no_overlap_partitions_the_text():
    text = " ".join(f"w{i}" for i in range(300))
    chunks = chunk_text(text, max_length=100, overlap=0)
    assert " ".join(chunks).split() == text.split()


@pytest.mark.parametrize("max_length, overlap", [(0, 0), (100, 100), (100, -1)])
def test_invalid_parameters_are_rejected(max_length, overlap):
    with pytest.raises(ValueError):
        chunk_text("some text", max_length=max_length, overlap=overlap)


def test_chunk_pages_keeps_page_numbers():
    chunks = chunk_pages([(1, "page one text"), (2, "page two text")])
    assert chunks == [(1, "page one text"), (2, "page two text")]
