"""Create the tables and the demo data. Idempotent: safe on every (cold) start."""

import os

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from .database import Base, engine
from .models import Document, Share, User

SEED_USERS = [
    ("Alice", "alice@demo.com"),
    ("Bob", "bob@demo.com"),
    ("Carol", "carol@demo.com"),
]

DEMO_DOC_TITLE = "Welcome: try sharing"
DEMO_DOC_HTML = (
    "<h1>Welcome to Docs</h1>"
    "<p>This demo document is owned by <strong>Alice</strong> and shared with "
    "<strong>Bob</strong>. Everyone using the demo shares the same data, so feel free to edit it.</p>"
    "<h2>Try it</h2>"
    "<ol>"
    "<li>As Alice, edit this text and watch it autosave.</li>"
    "<li>Switch to Bob (top right): it is under <em>Shared with me</em> and he can edit it.</li>"
    "<li>Switch to Carol: she gets <u>no access</u>.</li>"
    "<li>As Alice, share it with carol@demo.com and try again.</li>"
    "</ol>"
)

# Arbitrary constant: the key of the Postgres advisory lock that serializes init.
INIT_LOCK_KEY = 4_217_001


def seed_users(db: Session) -> None:
    """Create the demo users that don't exist yet."""
    for name, email in SEED_USERS:
        if db.scalar(select(User).where(User.email == email)) is None:
            db.add(User(name=name, email=email))
    db.flush()


def seed_demo_document(db: Session) -> None:
    """Create the Alice -> Bob demo document, but only in an empty database.

    Checking "no documents at all" (rather than the title) means renaming or
    editing the demo document never causes a second copy on the next start.
    """
    if db.scalar(select(func.count()).select_from(Document)):
        return
    alice = db.scalar(select(User).where(User.email == "alice@demo.com"))
    bob = db.scalar(select(User).where(User.email == "bob@demo.com"))
    doc = Document(title=DEMO_DOC_TITLE, content_html=DEMO_DOC_HTML, owner_id=alice.id)
    doc.shares.append(Share(user_id=bob.id))
    db.add(doc)
    db.flush()


def init_db() -> None:
    """Create tables and seed data in one transaction.

    On Postgres an advisory lock makes concurrent cold starts (several serverless
    instances booting at once) run this one at a time, so they can't race on
    CREATE TABLE or insert duplicate seed rows.
    """
    with engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": INIT_LOCK_KEY})
        Base.metadata.create_all(conn)
        with Session(bind=conn) as db:
            seed_users(db)
            # On by default; tests turn it off so they start with no documents.
            if os.getenv("SEED_DEMO_DOC", "1") == "1":
                seed_demo_document(db)
    # engine.begin() commits here and releases the advisory lock.
