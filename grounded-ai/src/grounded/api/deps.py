"""Shared FastAPI dependencies: one-time startup (tables + sample corpus) and DB sessions.

Initialisation is lazy rather than in a lifespan hook so it works the same under
uvicorn, the test client and Vercel's serverless runtime.
"""

import logging
import threading
from collections.abc import Iterator

from sqlmodel import Session

from grounded.config import settings
from grounded.index.hybrid import HybridIndex
from grounded.ingestion.pipeline import seed_sample_corpus
from grounded.models.db import init_db, new_session

log = logging.getLogger(__name__)

_index = HybridIndex()
_ready = False
_lock = threading.Lock()


def ensure_ready() -> None:
    global _ready
    if _ready:
        return
    with _lock:
        if _ready:
            return
        init_db()
        if settings.seed_sample_corpus:
            with new_session() as session:
                added = seed_sample_corpus(session)
                if added:
                    log.info("Seeded %d sample documents", added)
        _ready = True


def get_session() -> Iterator[Session]:
    ensure_ready()
    with new_session() as session:
        yield session


def get_index() -> HybridIndex:
    return _index
