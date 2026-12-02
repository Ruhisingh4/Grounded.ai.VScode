"""Retrieval benchmark: labelled questions scored with standard IR metrics.

Each case names the document(s) that answer it. Results are judged at the
document level (a ranked list of distinct documents), with binary relevance:

* Hit@k   - a relevant document appears in the top k
* Hit@1   - a relevant document is ranked first
* MRR     - mean of 1 / rank of the first relevant document
* nDCG@k  - discounted cumulative gain of all relevant documents, normalised

``keyword`` cases reuse the source's own wording; ``paraphrase`` cases ask the
same thing in different words, which is where semantic retrieval should help.
"""

import math
import time
from dataclasses import asdict, dataclass

from sqlmodel import Session

from grounded.index.hybrid import MODES
from grounded.retrieval.policy import JurisdictionPolicy
from grounded.retrieval.retriever import Retriever

FAIR_USE_107 = "17 U.S.C. § 107 (Fair use)"
FAIR_USE_CASES = "How US courts apply the four fair use factors"
INDIA = "Fair dealing under the Indian Copyright Act, 1957"
TAKEDOWN = "Notice-and-takedown in the United States and India"
CC = "A primer on Creative Commons licences"
CONSTITUTION = "US Constitution, Article I, Section 8, Clause 8"
AI_AUTHORSHIP = "Copyright and AI-generated works"
TDM = "Text and data mining and AI training"
MORAL = "Moral rights in India and the United States"
TERM = "How long copyright lasts"
RAG = "Retrieval-augmented generation and copyright"
SAFE_HARBOUR = "Intermediary safe harbours: DMCA § 512 and India's IT Act § 79"


@dataclass(frozen=True)
class Case:
    question: str
    jurisdiction: str
    expected: tuple[str, ...]  # any of these documents is a correct answer
    kind: str  # "keyword" or "paraphrase"

    def __init__(self, question: str, jurisdiction: str, expected, kind: str):
        object.__setattr__(self, "question", question)
        object.__setattr__(self, "jurisdiction", jurisdiction)
        object.__setattr__(self, "expected", (expected,) if isinstance(expected, str) else tuple(expected))
        object.__setattr__(self, "kind", kind)


CASES: list[Case] = [
    # keyword: the question shares the source's vocabulary
    Case("What are the four factors for fair use?", "US", (FAIR_USE_107, FAIR_USE_CASES), "keyword"),
    Case("Is a commercial parody ever fair use?", "US", FAIR_USE_CASES, "keyword"),
    Case("Was scanning books for a search index fair use?", "US", (FAIR_USE_CASES, RAG), "keyword"),
    Case("What purposes does fair dealing cover in India?", "IN", INDIA, "keyword"),
    Case("Can course packs for students be photocopied in India?", "IN", INDIA, "keyword"),
    Case("What must a DMCA takedown notice include?", "US", (TAKEDOWN, SAFE_HARBOUR), "keyword"),
    Case("What does the NoDerivatives licence element mean?", "US", CC, "keyword"),
    Case(
        "What is the constitutional basis for copyright in the United States?", "US", CONSTITUTION, "keyword"
    ),
    Case("Can a work generated entirely by AI be registered for copyright?", "US", AI_AUTHORSHIP, "keyword"),
    Case("Does the EU allow text and data mining for AI training?", "US", TDM, "keyword"),
    Case("What is the right of integrity under section 57?", "IN", MORAL, "keyword"),
    Case("How long does copyright last after the author's death in India?", "IN", TERM, "keyword"),
    Case("Is storing chunk text in a vector index a copy?", "US", RAG, "keyword"),
    Case(
        "What conditions must a platform meet for the section 512 safe harbour?",
        "US",
        SAFE_HARBOUR,
        "keyword",
    ),
    # paraphrase: same intent, different words
    Case("Can I make a funny imitation of a famous song and sell it?", "US", FAIR_USE_CASES, "paraphrase"),
    Case(
        "Which clause of the founding document lets Congress protect inventors?",
        "US",
        CONSTITUTION,
        "paraphrase",
    ),
    Case("Can a teacher in India copy textbook chapters for a class?", "IN", INDIA, "paraphrase"),
    Case("What does a website have to do when a rights holder complains?", "US", TAKEDOWN, "paraphrase"),
    Case(
        "Who owns a picture that a machine produced without a human artist?",
        "US",
        AI_AUTHORSHIP,
        "paraphrase",
    ),
    Case("Can I publish a remix of a photo shared under a no-changes licence?", "US", CC, "paraphrase"),
    Case("When does a book enter the public domain?", "US", TERM, "paraphrase"),
    Case("Can a writer object if their novel is mutilated even after selling it?", "IN", MORAL, "paraphrase"),
    Case("Is a chatbot that quotes newspaper articles infringing?", "US", RAG, "paraphrase"),
    Case("Is a hosting company liable for pirated files its users upload?", "US", SAFE_HARBOUR, "paraphrase"),
]


@dataclass
class CaseResult:
    index: int
    question: str
    jurisdiction: str
    kind: str
    expected: list[str]
    mode: str
    k: int
    ranking: list[str]
    rank: int | None
    hit: bool
    reciprocal_rank: float
    ndcg: float
    ms: float


def evaluate_case(session: Session, index, case_index: int, mode: str = "hybrid", k: int = 5) -> CaseResult:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {', '.join(MODES)}")
    case = CASES[case_index]
    start = time.perf_counter()
    chunks, _ = Retriever(session, index).retrieve(
        case.question, JurisdictionPolicy(case.jurisdiction), top_k=k * 3, mode=mode
    )
    ms = (time.perf_counter() - start) * 1000
    ranking = list(dict.fromkeys(c.title for c in chunks))[:k]
    positions = [i for i, title in enumerate(ranking, start=1) if title in case.expected]
    rank = positions[0] if positions else None
    dcg = sum(1 / math.log2(p + 1) for p in positions)
    ideal = sum(1 / math.log2(p + 1) for p in range(1, min(len(case.expected), k) + 1))
    return CaseResult(
        index=case_index,
        question=case.question,
        jurisdiction=case.jurisdiction,
        kind=case.kind,
        expected=list(case.expected),
        mode=mode,
        k=k,
        ranking=ranking,
        rank=rank,
        hit=rank is not None,
        reciprocal_rank=round(1 / rank, 4) if rank else 0.0,
        ndcg=round(dcg / ideal, 4) if ideal else 0.0,
        ms=round(ms, 2),
    )


def summarise(results: list[CaseResult]) -> dict:
    n = len(results) or 1
    return {
        "cases": len(results),
        "recall_at_k": round(sum(r.hit for r in results) / n, 4),
        "hit_at_1": round(sum(r.rank == 1 for r in results) / n, 4),
        "mrr": round(sum(r.reciprocal_rank for r in results) / n, 4),
        "ndcg_at_k": round(sum(r.ndcg for r in results) / n, 4),
        "mean_ms": round(sum(r.ms for r in results) / n, 2),
    }


def run_benchmark(session: Session, index, modes=MODES, k: int = 5) -> dict:
    """Every case under every mode, with overall and per-kind summaries."""
    report = {}
    for mode in modes:
        results = [evaluate_case(session, index, i, mode, k) for i in range(len(CASES))]
        report[mode] = {
            "overall": summarise(results),
            "keyword": summarise([r for r in results if r.kind == "keyword"]),
            "paraphrase": summarise([r for r in results if r.kind == "paraphrase"]),
            "results": [asdict(r) for r in results],
        }
    return report
