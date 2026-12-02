"""Evaluate retrieval and compliance on the sample corpus.

Runs a fixed set of questions against a fresh in-memory copy of the sample
corpus and reports, per question: whether the expected source was retrieved
and cited, the verbatim overlap, trimmed quotes and policy exclusions.

Usage (from the grounded-ai folder):
    python scripts/evaluate.py            # uses LLM_API_KEY if set, else extractive mode
    python scripts/evaluate.py --verbose  # also print each answer
"""

import argparse
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

# Evaluate against a throwaway database, never the real one.
_tmp = Path(tempfile.mkdtemp(prefix="grounded-eval-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'eval.db').as_posix()}"

from grounded.generation.answer import answer_question  # noqa: E402
from grounded.index.bm25 import BM25Index  # noqa: E402
from grounded.ingestion.pipeline import seed_sample_corpus  # noqa: E402
from grounded.models.db import init_db, new_session  # noqa: E402

# (question, jurisdiction, title of the document that should be cited)
CASES = [
    ("What are the four factors for fair use?", "US", "17 U.S.C. § 107 (Fair use)"),
    ("Is a commercial parody ever fair use?", "US", "How US courts apply the four fair use factors"),
    (
        "Was scanning books for a search index fair use?",
        "US",
        "How US courts apply the four fair use factors",
    ),
    (
        "What purposes does fair dealing cover in India?",
        "IN",
        "Fair dealing under the Indian Copyright Act, 1957",
    ),
    (
        "Can course packs for students be photocopied in India?",
        "IN",
        "Fair dealing under the Indian Copyright Act, 1957",
    ),
    (
        "For how many days must an intermediary disable access after a copyright complaint?",
        "IN",
        "Notice-and-takedown in the United States and India",
    ),
    ("What must a DMCA takedown notice include?", "US", "Notice-and-takedown in the United States and India"),
    ("What does the NoDerivatives licence element mean?", "US", "A primer on Creative Commons licences"),
    (
        "What is the constitutional basis for copyright in the United States?",
        "US",
        "US Constitution, Article I, Section 8, Clause 8",
    ),
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    init_db()
    index = BM25Index()
    hits = 0
    overlaps = []
    with new_session() as session:
        seed_sample_corpus(session)
        for question, jurisdiction, expected in CASES:
            result = answer_question(session, index, question, jurisdiction)
            cited = [c["title"] for c in result["citations"]]
            ok = expected in cited
            hits += ok
            c = result["compliance"]
            overlaps.append(c["overlap_pct"])
            print(
                f"[{'PASS' if ok else 'MISS'}] ({jurisdiction}) {question}\n"
                f"       mode={c['generation_mode']} overlap={c['overlap_pct']}% "
                f"trimmed={len(c['trimmed_quotes'])} excluded={len(c['excluded_docs'])} cited={len(cited)}"
            )
            if args.verbose:
                print("       " + result["answer"].replace("\n", "\n       ") + "\n")

    print(f"\nExpected source cited: {hits}/{len(CASES)} ({100 * hits / len(CASES):.0f}%)")
    print(f"Mean verbatim overlap: {sum(overlaps) / len(overlaps):.1f}%")
    return 0 if hits == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
