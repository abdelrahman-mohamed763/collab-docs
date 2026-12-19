"""Vercel serverless entry point: exposes the FastAPI app as one Python function.

vercel.json rewrites every /api/* request here. FastAPI still sees the original
path (e.g. /api/documents), so all routes stay defined under /api in backend/app.
"""

import sys
from pathlib import Path

# The FastAPI package lives in backend/app; make "import app" work from here.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.main import app  # noqa: E402  (Vercel looks for this `app` variable)
from app.seed import init_db  # noqa: E402

# Runs once per cold start, before the first request. Vercel does run FastAPI's
# lifespan hook too, but on AWS Lambda it can start serving before that hook
# finishes, so the tables must exist first. Idempotent and locked: the second
# run from the lifespan hook is a quick no-op.
init_db()

__all__ = ["app"]
