# Grounded.ai

Grounded.ai is a retrieval-augmented generation (RAG) assistant that answers questions from a document library while respecting copyright. It combines **hybrid retrieval** (BM25 with Latent Semantic Analysis, fused by Reciprocal Rank Fusion and diversified with Maximal Marginal Relevance) with copyright controls:

- Every answer cites its licensed sources inline as `[n]`.
- A verbatim guard limits how much text is copied.
- A jurisdiction policy (US fair use or Indian fair dealing) decides which sources may be used and how long a quote may be.

The web interface shows the model at work:

- A **3-D map of the semantic space**, rendered with Three.js.
- **Live retrieval** as you type.
- A **per-stage pipeline trace**.
- A **Model Lab** that benchmarks the three retrievers against the live API and charts the results as they stream in.

## Features

| Area | What it does |
|---|---|
| **Hybrid retrieval** | BM25 for exact terms, plus LSA embeddings for related wording. Reciprocal Rank Fusion (`Σ 1/(60 + rank)`) merges the two rankings, and MMR (λ = 0.7) removes near-duplicate passages. You can switch between `bm25`, `semantic` and `hybrid`. |
| **3-D semantic space** | Every passage is a star, placed by a PCA projection of its LSA vector and coloured by document. Each question is placed in the same space, with beams drawn to the passages it retrieved. |
| **Live testing** | Retrieval runs as you type. The **Model Lab** runs 24 labelled questions × 3 retrievers against the API, scoring Hit@k, Hit@1, MRR and nDCG@k, with a head-to-head comparison mode. |
| **Pipeline trace** | Each answer reports timings and details for the retrieval, generation, verbatim-guard and citation stages, plus the BM25 rank, semantic rank and fused score of every passage. |
| **Library with provenance** | Upload PDF, DOCX, TXT or MD files with their title, owner, licence, jurisdiction and source URL. Both indexes are re-fitted automatically after each upload. |
| **Verbatim guard** | Measures word n-gram overlap with the sources and trims any verbatim run longer than the quote limit. |
| **Jurisdiction policy** | **US**: fair use (17 U.S.C. § 107), quote limit 25 words. **IN**: fair dealing (Copyright Act 1957 s.52), quote limit 15 words, and sources licensed `Unknown`, `Proprietary` or `All rights reserved` are excluded. |
| **Takedown and audit** | `DELETE /api/documents/{id}` removes a document, its passages and its index entries. Every ingest, query, citation and takedown is logged, and the compliance report shows how often each document was cited. |
| **Sample corpus** | 12 public-domain or CC-licensed documents on copyright, fair use, fair dealing, takedown, AI authorship, text and data mining (TDM), and RAG. |

## How it works

```
                    ┌──────────── BM25 (k1 1.5, b 0.75) ─────────────┐
question ─► tokenize┤                                                ├─► RRF fusion ─► licence policy ─► MMR ─┐
                    └─ TF-IDF ─► truncated SVD (LSA) ─► cosine sim ──┘                                        │
                                                                                                              ▼
       audit log ◄─ citations [n] ◄─ verbatim guard (n-gram overlap, trim) ◄─ LLM (Groq/OpenAI-compatible) or extractive quotes
```

**Semantic index (LSA)** (`src/grounded/index/semantic.py`)
- Builds a TF-IDF matrix with sublinear term frequency and smoothed IDF, with each row L2-normalised.
- Factorises it with SVD and keeps the smallest rank that holds 90% of the singular-value energy (24 dimensions on the sample corpus).
- Folds queries into that space and ranks passages by cosine similarity.
- Projects the latent vectors to 3-D with PCA for the map.
- Needs only numpy: no torch, sentence-transformers or vector database, so it fits inside a Vercel function.

**Fusion and diversity**
- `index/hybrid.py` combines the two rankings with Reciprocal Rank Fusion (Cormack et al., 2009). RRF needs no score calibration, and it rewards passages that both rankers agree on.
- `retrieval/diversity.py` reorders the results with Maximal Marginal Relevance (Carbonell & Goldstein, 1998), so an answer draws on several distinct sources.

## Evaluation

`python scripts/evaluate.py` runs 24 labelled questions, 14 that reuse the source's wording ("keyword") and 10 that ask the same thing in other words ("paraphrase"). Results are scored at the document level:

| Retriever | Subset | Hit@5 | Hit@1 | MRR | nDCG@5 |
|---|---|---|---|---|---|
| BM25 | overall | 0.958 | 0.917 | 0.931 | 0.938 |
| | paraphrase | 0.900 | 0.800 | 0.833 | 0.850 |
| Semantic (LSA) | overall | **1.000** | **0.958** | **0.967** | **0.975** |
| | paraphrase | **1.000** | **0.900** | **0.920** | **0.939** |
| Hybrid (RRF + MMR) | overall | **1.000** | 0.917 | 0.948 | 0.948 |
| | paraphrase | **1.000** | 0.800 | 0.875 | 0.906 |

- All three retrievers score 1.0 on keyword questions.
- On paraphrased questions, latent semantics helps: MRR rises from 0.833 (BM25) to 0.920 (LSA), and every relevant document is found within the top 5.
- Hybrid is the default because it keeps BM25's precision on exact legal terms, such as section numbers, while gaining LSA's recall.
- One case ("funny imitation of a song" → parody) still fails under BM25. Word-statistics models cannot link words that never co-occur in the corpus, so this is where neural embeddings would be the next step.

The **Model Lab** tab runs the same benchmark against the deployed API, live.

## Architecture

```
public/                  Static UI, served by Vercel's CDN
  index.html             Ask · Model Lab · Library · Audit
  css/styles.css
  js/app.js              UI logic, live search, benchmark runner
  js/galaxy.js           Three.js 3-D semantic map (bloom, orbit controls)
  js/charts.js           SVG charts and gauges
api/index.py             Vercel serverless entry point (FastAPI)
app/main.py              Local entry point for uvicorn
src/grounded/
  api/                   Routes under /api: ingest, query, lab (map/search/eval), admin
  ingestion/             Loaders (PDF/DOCX/TXT/MD), chunker, provenance, pipeline
  index/                 tokenizer, BM25, LSA semantic index, hybrid RRF, takedown
  retrieval/             Retriever, MMR diversity, reranker, jurisdiction policy
  generation/            LLM client, prompts, extractive fallback, verbatim guard, citations
  evaluation/            Labelled benchmark and IR metrics
  compliance/            Audit log, compliance report
  models/                Database tables (documents, chunks, audit_log) and API schemas
sample_corpus/           12 seed documents and licences.csv
scripts/                 evaluate.py, ingest_folder.py
tests/                   pytest suite (62 tests)
```

**Storage**
- **Postgres** (Neon, from the Vercel Marketplace) when `DATABASE_URL` is set, through the pure-Python `pg8000` driver.
- **SQLite** otherwise: in `data/` locally, or in `/tmp` on Vercel.

Each serverless instance keeps both indexes in memory and rebuilds them whenever the chunks table changes.

## Run locally

Requires Python 3.10 or newer. Run these from the `grounded-ai` folder.

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements-dev.txt

uvicorn app.main:app --reload
```

Then open:
- http://localhost:8000 for the UI
- http://localhost:8000/api/docs for the interactive API docs

**Demo deep links**
- `/?q=Who owns a picture made by AI?` asks a question.
- `/?mode=bm25&j=IN` preselects the retriever and jurisdiction.
- `/?run=1#lab` opens the Model Lab and starts the benchmark.

**Configuration:** copy `.env.example` to `.env`; every setting is optional. Set `LLM_API_KEY` to a [Groq API key](https://console.groq.com/keys) for written answers. Without one, the app answers with short, attributed quotations.

## Tests, lint and evaluation

```bash
pytest                                   # 62 unit and API tests
ruff check . && ruff format --check .    # lint and formatting
python scripts/evaluate.py --verbose     # retrieval benchmark across the three retrievers
python scripts/ingest_folder.py path/to/folder --licence CC-BY-4.0   # bulk ingest
```

## Deploy on Vercel

1. Import the GitHub repo into Vercel and set **Root Directory** to `grounded-ai`. With the CLI, run `vercel --prod` from the `grounded-ai` folder instead.
2. *(Recommended)* Under **Storage**, add **Neon Postgres** and connect it to the project, so uploads persist across instances.
3. *(Optional)* Under **Settings → Environment Variables**, set `LLM_API_KEY`. `LLM_BASE_URL` and `LLM_MODEL` select a different OpenAI-compatible provider.
4. Redeploy.

**Upload limit:** 4 MB, because Vercel caps request bodies at 4.5 MB.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/ask` | `{"question", "jurisdiction": "US"\|"IN", "top_k", "mode": "hybrid"\|"semantic"\|"bm25"}` returns the answer, citations, compliance details and a pipeline trace |
| POST | `/api/search` | Retrieval only (live search; not audited) |
| GET | `/api/map` | Every passage's 3-D coordinates in the semantic space |
| GET | `/api/eval/cases` | The labelled benchmark questions |
| POST | `/api/eval/case` | Score one question under one retriever |
| GET | `/api/eval/run` | The full benchmark summary |
| POST | `/api/documents` | Upload a file (multipart: `file`, `title`, `owner`, `licence`, `jurisdiction`, `source_url`) |
| GET | `/api/documents` | List the library |
| DELETE | `/api/documents/{id}?reason=` | Take a document down |
| GET | `/api/audit`, `/api/audit/report` | Audit log and compliance report |
| GET | `/api/stats` | Counts, index size and configuration |

## Limitations

- **Not legal advice:** the verbatim guard and jurisdiction rules are teaching simplifications.
- **LSA can't bridge unseen synonyms:** it learns only from the library's own co-occurrence statistics, so a pretrained neural embedding model would add synonym knowledge the corpus does not contain.
- **No OCR:** scanned PDFs without a text layer cannot be read.

## License

MIT. See [LICENSE](LICENSE). The sample corpus documents carry the licences listed in `sample_corpus/licences.csv`.
