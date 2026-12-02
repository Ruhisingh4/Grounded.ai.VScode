"""FastAPI application. Every API route lives under /api.

On Vercel, public/ is served by the CDN and /api/* is rewritten to api/index.py.
Locally, this app also serves public/ so one uvicorn process runs everything.
"""

import logging

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from grounded.api import routes_admin, routes_ingest, routes_lab, routes_query
from grounded.config import PUBLIC_DIR, settings

logging.basicConfig(level=settings.log_level.upper())

app = FastAPI(
    title="Grounded.ai",
    description="RAG assistant with citations, a verbatim guard and jurisdiction-aware compliance.",
    version="2.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

api = APIRouter(prefix="/api")


@api.get("/health", tags=["meta"])
def health():
    return {"status": "healthy"}


api.include_router(routes_ingest.router)
api.include_router(routes_query.router)
api.include_router(routes_admin.router)
api.include_router(routes_lab.router)
app.include_router(api)

if PUBLIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=PUBLIC_DIR, html=True), name="public")
