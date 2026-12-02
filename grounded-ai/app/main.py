"""Local entry point:  uvicorn app.main:app --reload   (run from the grounded-ai folder)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from grounded.api.main import app  # noqa: E402

__all__ = ["app"]
