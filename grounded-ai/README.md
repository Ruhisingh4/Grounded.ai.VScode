# Grounded.ai

Grounded.ai is a retrieval-augmented generation (RAG) assistant that answers questions from a document library while respecting copyright. It was built for an IP-law seminar. Every answer carries inline `[n]` citations to licensed sources, a verbatim guard limits how much text is copied, and a jurisdiction policy (US fair use or Indian fair dealing) decides which sources may be used and how long a quote may be.

## Features

- **Library with provenance.** Upload PDF, DOCX, TXT or MD files with their title, owner, licence, jurisdiction and source URL. The metadata stays attached to every passage.
- **Cited answers.** Each answer cites its sources inline as `[1]`, `[2]` and lists the title, owner and licence of each one.
- **Verbatim guard.** Word n-gram overlap with the sources is measured on every answer. Any verbatim run longer than the quote limit is trimmed and reported.
- **Jurisdiction policy.**

  | Mode | Basis | Quote limit | Sources excluded |
  |---|---|---|---|
  | `US` | Fair use, 17 U.S.C. § 107 | 25 words | none |
  | `IN` | Fair dealing, Copyright Act 1957 s.52 | 15 words | `Unknown`, `Proprietary`, `All rights reserved` |

- **Takedown.** `DELETE /api/documents/{id}` removes a document, its passages and its index entries, and records the takedown.
- **Audit log and compliance report.** Every ingest, query, citation and takedown is logged. The report shows each document's licence and how often it has been cited.
- **Sample corpus.** On first start the app loads six public-domain or CC-licensed documents, so there is something to ask about straight away.

## Architecture

```
public/index.html        Static UI (Chat, Library, Audit tabs), calls /api
api/index.py             Vercel serverless entry point (FastAPI)
app/main.py              Local entry point for uvicorn
src/grounded/
  api/                   FastAPI routes, all under /api
  ingestion/             loaders (PDF/DOCX/TXT/MD), chunker, provenance, pipeline
  index/                 BM25 index (pure Python), tokenizer, takedown
  retrieval/             retriever, reranker, jurisdiction policy
  generation/            LLM client, prompts, extractive fallback, verbatim guard, citations
  compliance/            audit log, compliance report
  models/                database tables (documents, chunks, audit_log) and API schemas
sample_corpus/           seed documents and licences.csv
scripts/                 ingest_folder.py, evaluate.py
tests/                   pytest suite
```

The design choices that keep the app inside Vercel's serverless limits:

- **Retrieval uses BM25 in pure Python**, not ChromaDB or sentence-transformers, which are too large for a serverless function. Each instance holds an in-memory index and rebuilds it whenever the chunks table changes.
- **Generation uses any OpenAI-compatible API**, with Groq as the default. If `LLM_API_KEY` is not set, the app still works: it answers with short, attributed quotations picked from the best-matching passages.
- **Storage uses Postgres** (Neon, from the Vercel Marketplace) when `DATABASE_URL` is set, through the pure-Python `pg8000` driver. Otherwise it uses SQLite, stored in `data/` locally or in `/tmp` on Vercel.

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

To configure the app, copy `.env.example` to `.env`. Every setting is optional. Set `LLM_API_KEY` to a [Groq API key](https://console.groq.com/keys) to get paraphrased LLM answers.

## Tests and evaluation

```bash
pytest                         # unit and API tests
ruff check . && ruff format --check .   # lint and formatting
python scripts/evaluate.py     # retrieval and compliance metrics on the sample corpus
python scripts/ingest_folder.py path/to/folder --licence CC-BY-4.0   # bulk ingest
```

## Deploy on Vercel

1. Import the GitHub repo into Vercel and set **Root Directory** to `grounded-ai`. With the CLI, run `npx vercel --prod` from the `grounded-ai` folder instead.
2. *(Recommended)* Under **Storage**, add **Neon Postgres** from the Marketplace and connect it to the project. This sets `DATABASE_URL`. Without it, each serverless instance keeps its own temporary SQLite copy, so uploads do not persist.
3. *(Optional)* Under **Settings → Environment Variables**, set `LLM_API_KEY`. You can also set `LLM_BASE_URL` and `LLM_MODEL` to use a different OpenAI-compatible provider.
4. Redeploy. Vercel serves `public/` as static files, and `vercel.json` rewrites `/api/*` to the FastAPI function in `api/index.py`.

Uploads on Vercel are limited to 4 MB, because Vercel caps request bodies at 4.5 MB.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/documents` | Upload a file (multipart: `file`, `title`, `owner`, `licence`, `jurisdiction`, `source_url`) |
| GET | `/api/documents` | List the library |
| GET | `/api/documents/{id}` | Show one document |
| DELETE | `/api/documents/{id}?reason=` | Take a document down |
| POST | `/api/ask` | `{"question": "...", "jurisdiction": "US" or "IN", "top_k": 5}` returns the answer, citations and compliance details |
| GET | `/api/audit` | Audit log (`?action=takedown`, `?limit=`) |
| GET | `/api/audit/report` | Compliance report |
| GET | `/api/stats` | Counts and current configuration |

## Limitations

- The verbatim guard and jurisdiction rules are teaching simplifications. They are not legal advice.
- BM25 matches words, not meaning, so paraphrased questions can miss relevant passages that use different vocabulary.
- Scanned PDFs without a text layer cannot be read, because the app does not do OCR.

## License

MIT. See [LICENSE](LICENSE). The sample corpus documents carry the licences listed in `sample_corpus/licences.csv`.
