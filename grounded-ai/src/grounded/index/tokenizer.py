"""Text normalisation shared by the BM25 and LSA indexes.

Lower-case, split on non-alphanumerics, drop stopwords, then apply a light
suffix-folding stemmer. Stopwords are checked again after stemming so that
inflected forms ("owns" -> "own") are removed too.
"""

import re

_TOKEN = re.compile(r"[a-z0-9]+")

STOPWORDS = frozenset(
    """a about above after again against all am an and any are as at be because been
    before being below between both but by can could did do does doing down during each
    few for from further had has have having he her here hers herself him himself his how
    i if in into is it its itself just me more most my myself no nor not now of off on
    once only or other our ours ourselves out over own same she should so some such than
    that the their theirs them themselves then there these they this those through to too
    under until up very was we were what when where which while who whom why will with
    would you your yours yourself yourselves
    also made make mak may might must shall one get got""".split()
)


def stem(token: str) -> str:
    """A deliberately tiny stemmer: folds common plural/verb suffixes."""
    for suffix in ("ies", "es", "s", "ing", "ed"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            if suffix == "ies":
                return token[:-3] + "y"
            if suffix == "s" and token.endswith("ss"):
                return token
            return token[: -len(suffix)]
    return token


def tokenize(text: str) -> list[str]:
    tokens = []
    for raw in _TOKEN.findall(text.lower()):
        if len(raw) < 2 or raw in STOPWORDS:
            continue
        token = stem(raw)
        if token not in STOPWORDS:
            tokens.append(token)
    return tokens
