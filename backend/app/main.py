import html
import os
from contextlib import asynccontextmanager
from pathlib import Path, PurePath

import markdown
from fastapi import APIRouter, Depends, FastAPI, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import get_current_user
from .database import Base, SessionLocal, engine, get_db
from .models import Document, Share, User
from .sanitize import sanitize_html
from .schemas import (
    DocumentContentUpdate,
    DocumentCreate,
    DocumentLists,
    DocumentOut,
    DocumentRename,
    ShareCreate,
    UserOut,
)

# Built React app. Override with FRONTEND_DIST if it lives elsewhere in production.
FRONTEND_DIST = Path(
    os.getenv("FRONTEND_DIST", Path(__file__).resolve().parents[2] / "frontend" / "dist")
)

MAX_UPLOAD_BYTES = 1024 * 1024  # 1 MB
ALLOWED_EXTENSIONS = {".txt", ".md"}

SEED_USERS = [
    ("Alice", "alice@demo.com"),
    ("Bob", "bob@demo.com"),
    ("Carol", "carol@demo.com"),
]


def seed_users(db: Session) -> None:
    """Create the demo users if they don't exist yet (safe to run on every start)."""
    for name, email in SEED_USERS:
        if db.scalar(select(User).where(User.email == email)) is None:
            db.add(User(name=name, email=email))
    db.commit()


DEMO_DOC_TITLE = "Welcome: try sharing"
DEMO_DOC_HTML = (
    "<h1>Welcome to Docs</h1>"
    "<p>This demo document is owned by <strong>Alice</strong> and shared with "
    "<strong>Bob</strong>. This demo server resets its data when it restarts, "
    "so your changes are temporary.</p>"
    "<h2>Try it</h2>"
    "<ol>"
    "<li>As Alice, edit this text and watch it autosave.</li>"
    "<li>Switch to Bob (top right): it is under <em>Shared with me</em> and he can edit it.</li>"
    "<li>Switch to Carol: she gets <u>no access</u>.</li>"
    "<li>As Alice, share it with carol@demo.com and try again.</li>"
    "</ol>"
)


def seed_demo_document(db: Session) -> None:
    """Give reviewers a ready-made shared document (Alice -> Bob). Safe to run on every start."""
    alice = db.scalar(select(User).where(User.email == "alice@demo.com"))
    bob = db.scalar(select(User).where(User.email == "bob@demo.com"))
    exists = db.scalar(
        select(Document).where(Document.owner_id == alice.id, Document.title == DEMO_DOC_TITLE)
    )
    if exists is None:
        doc = Document(title=DEMO_DOC_TITLE, content_html=DEMO_DOC_HTML, owner_id=alice.id)
        doc.shares.append(Share(user_id=bob.id))
        db.add(doc)
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_users(db)
        # On by default; tests turn it off so they start with no documents.
        if os.getenv("SEED_DEMO_DOC", "1") == "1":
            seed_demo_document(db)
    yield


app = FastAPI(title="Collaborative Docs API", lifespan=lifespan)
# Every API route lives under /api so it never clashes with frontend pages.
api = APIRouter(prefix="/api")


# ---------- helpers ----------

def to_out(doc: Document) -> DocumentOut:
    out = DocumentOut.model_validate(doc)
    out.shared_with = [s.user for s in doc.shares]
    return out


def is_shared_with(doc: Document, user: User) -> bool:
    return any(s.user_id == user.id for s in doc.shares)


def get_doc_for_user(doc_id: int, user: User, db: Session, owner_only: bool = False) -> Document:
    """Load a document and enforce access. 404 if missing, 403 if not allowed."""
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    if doc.owner_id == user.id:
        return doc
    if owner_only:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the owner can do this")
    if not is_shared_with(doc, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You don't have access to this document")
    return doc


def text_to_html(text: str, extension: str) -> str:
    if extension == ".md":
        # Markdown passes raw HTML through, so the output must be sanitized.
        return sanitize_html(markdown.markdown(text))
    # Plain text: escape it and turn blank-line-separated blocks into paragraphs.
    paragraphs = [p for p in text.replace("\r\n", "\n").split("\n\n") if p.strip()]
    return "".join(
        "<p>" + html.escape(p).replace("\n", "<br>") + "</p>" for p in paragraphs
    )


# ---------- routes ----------

@api.get("/health", include_in_schema=False)
def health():
    """Used by Render's health check."""
    return {"status": "ok"}


@api.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    """Public on purpose: feeds the mock-login dropdown."""
    return db.scalars(select(User).order_by(User.id)).all()


@api.get("/me")
def read_me(user: User = Depends(get_current_user)):
    return {"id": user.id, "name": user.name, "email": user.email}


@api.get("/documents", response_model=DocumentLists)
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    owned = db.scalars(
        select(Document).where(Document.owner_id == user.id).order_by(Document.updated_at.desc())
    ).all()
    shared = db.scalars(
        select(Document)
        .join(Share, Share.document_id == Document.id)
        .where(Share.user_id == user.id)
        .order_by(Document.updated_at.desc())
    ).all()
    return DocumentLists(owned=owned, shared=shared)


@api.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def create_document(
    body: DocumentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    doc = Document(title=body.title, content_html=sanitize_html(body.content_html), owner_id=user.id)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return to_out(doc)


@api.post("/documents/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    filename = file.filename or ""
    extension = PurePath(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"Unsupported file type '{extension or 'none'}'. Only .txt and .md files are allowed.",
        )

    # Read at most 1 byte past the limit so we never load a huge file into memory.
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, "File is too large. The maximum size is 1 MB."
        )

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File must be UTF-8 encoded text.")

    title = PurePath(filename).stem.strip()[:200] or "Untitled"
    doc = Document(title=title, content_html=text_to_html(text, extension), owner_id=user.id)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return to_out(doc)


@api.get("/documents/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return to_out(get_doc_for_user(doc_id, user, db))


@api.patch("/documents/{doc_id}/title", response_model=DocumentOut)
def rename_document(
    doc_id: int,
    body: DocumentRename,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = get_doc_for_user(doc_id, user, db)
    doc.title = body.title
    db.commit()
    db.refresh(doc)
    return to_out(doc)


@api.put("/documents/{doc_id}/content", response_model=DocumentOut)
def update_content(
    doc_id: int,
    body: DocumentContentUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = get_doc_for_user(doc_id, user, db)
    doc.content_html = sanitize_html(body.content_html)
    db.commit()
    db.refresh(doc)
    return to_out(doc)


@api.post("/documents/{doc_id}/shares", response_model=DocumentOut)
def share_document(
    doc_id: int,
    body: ShareCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = get_doc_for_user(doc_id, user, db, owner_only=True)
    target = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No user with email {body.email}")
    if target.id == user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You already own this document")
    if not is_shared_with(doc, target):  # sharing twice is a no-op
        doc.shares.append(Share(user_id=target.id))
        db.commit()
        db.refresh(doc)
    return to_out(doc)


app.include_router(api)


# ---------- frontend (production build) ----------
# Registered last so /api/* and /docs always win. Any other GET returns a file
# from frontend/dist if one matches, else index.html so React Router can handle
# deep links such as /doc/3 on a page refresh.

@app.get("/{path:path}", include_in_schema=False)
def serve_frontend(path: str):
    if path.startswith("api/"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    index = FRONTEND_DIST / "index.html"
    if not index.is_file():
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Frontend not built. Run `npm run build` in ./frontend.",
        )
    dist = FRONTEND_DIST.resolve()
    candidate = (dist / path).resolve()
    if path and candidate.is_file() and candidate.is_relative_to(dist):
        return FileResponse(candidate)
    return FileResponse(index)
