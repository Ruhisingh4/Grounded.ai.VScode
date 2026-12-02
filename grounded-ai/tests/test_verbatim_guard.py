import pytest

from grounded.generation.verbatim_guard import VerbatimGuard

SOURCE = (
    "Section 52 of the Copyright Act lists specific acts that do not infringe copyright, "
    "an approach usually described as fair dealing, which is narrower than United States "
    "fair use and covers research, criticism, review and the reporting of current events."
)


@pytest.fixture
def guard():
    return VerbatimGuard(max_quote_length=10)


def test_answer_without_copying_is_unchanged(guard):
    answer = "Indian law enumerates permitted purposes instead of using an open test [1]."
    trimmed, quotes = guard.apply(answer, [SOURCE])
    assert trimmed == answer
    assert quotes == []


def test_short_quote_within_limit_is_kept(guard):
    answer = 'It is "usually described as fair dealing" [1].'
    trimmed, quotes = guard.apply(answer, [SOURCE])
    assert trimmed == answer
    assert quotes == []


def test_long_quote_is_trimmed_to_the_limit(guard):
    answer = "In short: " + SOURCE + " [1]"
    trimmed, quotes = guard.apply(answer, [SOURCE])

    assert len(quotes) == 1
    assert quotes[0].startswith("Section 52")
    assert "Section 52 of the Copyright Act lists specific acts that" in trimmed
    assert "reporting of current events" not in trimmed
    assert "…" in trimmed
    assert trimmed.startswith("In short:")
    assert trimmed.endswith("[1]")  # the citation marker survives


def test_matching_ignores_case_and_punctuation(guard):
    answer = SOURCE.upper().replace(",", "")
    _, quotes = guard.apply(answer, [SOURCE])
    assert len(quotes) == 1


def test_overlap_percentage(guard):
    assert guard.calculate_overlap_percentage(SOURCE, SOURCE) == 100.0
    assert guard.calculate_overlap_percentage("Completely unrelated words here today.", SOURCE) == 0.0
    mixed = "My own words come first and then " + " ".join(SOURCE.split()[:10])
    assert 0 < guard.calculate_overlap_percentage(mixed, SOURCE) < 100


def test_overlap_against_several_sources(guard):
    other = "Notice and takedown lets rights holders ask hosts to remove infringing material quickly."
    answer = " ".join(SOURCE.split()[:6]) + " and " + " ".join(other.split()[:6])
    assert guard.overlap_against(answer, [SOURCE, other]) > 80


@pytest.mark.parametrize("jurisdiction, limit", [("US", 25), ("IN", 15), ("in", 15)])
def test_jurisdiction_sets_quote_limit(guard, jurisdiction, limit):
    guard.set_jurisdiction(jurisdiction)
    assert guard.max_quote_length == limit


def test_unknown_jurisdiction_is_rejected(guard):
    with pytest.raises(ValueError):
        guard.set_jurisdiction("UK")
