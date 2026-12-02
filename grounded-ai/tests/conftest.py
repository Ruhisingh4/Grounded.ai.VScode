"""Test configuration: an isolated SQLite database and extractive (offline) generation.

Environment variables are set before any `grounded` module is imported, because
settings are read at import time.
"""

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="grounded-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["LLM_API_KEY"] = ""
os.environ["SEED_SAMPLE_CORPUS"] = "true"
os.environ["JURISDICTION"] = "US"
os.environ.pop("POSTGRES_URL", None)
os.environ.pop("GROQ_API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def session(client):
    from grounded.models.db import new_session

    with new_session() as db_session:
        yield db_session
