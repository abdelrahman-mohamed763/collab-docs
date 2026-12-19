"""Database setup.

DATABASE_URL picks the database:
- Postgres (production, e.g. Neon): postgresql://... or postgres://...
  Driven by psycopg 3; the scheme is rewritten to postgresql+psycopg:// for SQLAlchemy.
- SQLite (local dev and tests): sqlite:///./app.db (the default) or sqlite:///:memory:
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

LOCAL_DEFAULT_URL = "sqlite:///./app.db"


def resolve_database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip().strip('"')
    if url:
        return url
    if os.getenv("VERCEL"):
        # Vercel's filesystem is read-only and temporary: never fall back to SQLite there.
        raise RuntimeError(
            "DATABASE_URL is not set. Add your Neon connection string in "
            "Vercel > Project > Settings > Environment Variables, then redeploy."
        )
    return LOCAL_DEFAULT_URL


def normalize_url(url: str) -> str:
    """Point plain Postgres URLs (as Neon gives them) at the psycopg 3 driver."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def make_engine(url: str) -> Engine:
    url = normalize_url(url)
    if url.startswith("sqlite"):
        kwargs = {"connect_args": {"check_same_thread": False}}
        if ":memory:" in url:
            # Keep one shared connection so every session sees the same in-memory DB.
            kwargs["poolclass"] = StaticPool
        return create_engine(url, **kwargs)

    # Serverless-friendly Postgres settings:
    # - small pool per function instance; Neon's pooler does the real pooling
    # - pre_ping/recycle: Neon suspends idle computes, so drop dead connections
    # - prepare_threshold=None: no server-side prepared statements, which
    #   PgBouncer (Neon's "-pooler" host) doesn't reliably support
    return create_engine(
        url,
        pool_size=2,
        max_overflow=3,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args={"prepare_threshold": None},
    )


engine = make_engine(resolve_database_url())
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
