"""Benchmark the three retrieval modes on the sample corpus.

Runs every labelled question in grounded.evaluation.benchmark against a fresh
copy of the sample corpus under BM25, semantic (LSA) and hybrid (RRF + MMR)
retrieval, and prints Hit@k, Hit@1, MRR, nDCG@k and latency per mode, split
into keyword and paraphrased questions.

Usage (from the grounded-ai folder):
    python scripts/evaluate.py            # summary table
    python scripts/evaluate.py --verbose  # also list every miss
    python scripts/evaluate.py --k 3      # cut-off for Hit@k / nDCG@k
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

from grounded.evaluation.benchmark import CASES, run_benchmark  # noqa: E402
from grounded.index.hybrid import HybridIndex  # noqa: E402
from grounded.ingestion.pipeline import seed_sample_corpus  # noqa: E402
from grounded.models.db import init_db, new_session  # noqa: E402

METRICS = [("recall_at_k", "Hit@k"), ("hit_at_1", "Hit@1"), ("mrr", "MRR"), ("ndcg_at_k", "nDCG@k")]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()

    init_db()
    index = HybridIndex()
    with new_session() as session:
        seed_sample_corpus(session)
        index.sync(session)
        report = run_benchmark(session, index, k=args.k)

    print(
        f"{len(CASES)} questions | {len(index)} chunks | "
        f"{index.semantic.dims}-dim latent space | vocabulary {len(index.semantic.vocab)}\n"
    )
    header = f"{'mode':<10}{'subset':<12}" + "".join(f"{label:>9}" for _, label in METRICS) + f"{'ms':>8}"
    print(header)
    print("-" * len(header))
    for mode, r in report.items():
        for subset in ("overall", "keyword", "paraphrase"):
            s = r[subset]
            row = f"{mode if subset == 'overall' else '':<10}{subset:<12}"
            row += "".join(f"{s[key]:>9.3f}" for key, _ in METRICS) + f"{s['mean_ms']:>8.1f}"
            print(row)
        print()

    if args.verbose:
        for mode, r in report.items():
            for res in r["results"]:
                if res["rank"] != 1:
                    print(f"[{mode}] rank={res['rank']} {res['question']}\n    got: {res['ranking'][:3]}")

    return 0 if report["hybrid"]["overall"]["recall_at_k"] >= 0.9 else 1


if __name__ == "__main__":
    sys.exit(main())
