import os

# Must be set before the app is imported so tests never touch app.db or a real
# Neon database. Set TEST_DATABASE_URL to run the suite against a throwaway
# Postgres instead (every test DROPS ALL TABLES, so never point it at real data).
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
os.environ["SEED_DEMO_DOC"] = "0"  # tests start with no documents

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import User


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)  # fresh DB for every test
    with TestClient(app) as c:  # runs the lifespan: create tables + seed users
        yield c


@pytest.fixture
def users(client):
    """Map of name -> headers dict, e.g. users["alice"] == {"X-User-Id": "1"}."""
    with SessionLocal() as db:
        rows = db.scalars(select(User)).all()
    return {u.email.split("@")[0]: {"X-User-Id": str(u.id)} for u in rows}
