# Collab Docs

A small collaborative document editor. Users create rich-text documents, edit them with a
toolbar and autosave, share them with other users by email, and create documents by uploading
`.txt` or `.md` files. Access control is enforced on the server: only a document's owner and the
users it is shared with can open it.

**Live demo:** https://collab-docs-silk.vercel.app/

**Video walkthrough:** https://www.loom.com/share/3adf4c7ef3934bca8e81817d2d738caa

> Everyone using the live demo shares the same data. The first request after a quiet period can
> take a few seconds while the serverless function and the database wake up.

## Test accounts

There are no passwords. Pick a user from the dropdown in the top-right corner (mock login).

| User  | Email          |
|-------|----------------|
| Alice | alice@demo.com |
| Bob   | bob@demo.com   |
| Carol | carol@demo.com |

### How to test sharing

A demo document, **"Welcome: try sharing"**, is seeded owned by Alice and shared with Bob.

1. Sign in as **Alice** and open "Welcome: try sharing". The share box on the right lists Bob.
2. Switch to **Bob**. The document is under **Shared with me**. He can open and edit it, but
   has no share box (only the owner can share).
3. Switch to **Carol**. Her lists are empty, and opening the document's URL shows
   "You don't have access to this document".
4. Switch back to **Alice**, share the document with `carol@demo.com`, then switch to Carol
   again: she now has access.

## Features

- Two lists: **My documents** and **Shared with me**.
- Editor (TipTap) with Bold, Italic, Underline, H1, H2, bullet list and numbered list.
- Editable title. **Save** button, plus autosave every 5 seconds with a
  "Saved / Saving… / Unsaved changes" indicator. Ctrl+S also saves.
- Share by email (owner only), with the list of people a document is shared with.
- Upload to create a document:
  - **Supported types:** `.txt` and `.md` only, **max 1 MB**, UTF-8 text.
  - `.txt` becomes paragraphs (any HTML in it is shown as text).
  - `.md` is converted to HTML, then sanitized.
  - Other types are rejected with HTTP 415, files over 1 MB with HTTP 413, and non-UTF-8 files
    with HTTP 400. The message is shown in the UI.
- API error messages are shown in the UI as they come from the server.

## Run locally

Requirements: Python 3.12+ (tested with 3.13) and Node.js 22+ (tested with 24).

### Backend (http://localhost:8000)

```bash
cd backend
python -m venv venv
venv/bin/python -m pip install -r requirements-dev.txt        # Windows: venv\Scripts\python
venv/bin/python -m uvicorn app.main:app --reload
```

Without `DATABASE_URL`, the backend uses a local SQLite file, `backend/app.db`. Tables, the three
users and the demo document are created automatically on startup.

### Frontend (http://localhost:5173)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server proxies `/api` to the backend on port 8000. Open http://localhost:5173.

### Tests

```bash
cd backend
venv/bin/python -m pytest
```

25 backend tests cover access control (401/403/404), sharing, the two document lists, uploads,
HTML sanitization, seeding, database URL handling, and serving the built frontend. By default they
use an in-memory SQLite database. To run them against Postgres, set `TEST_DATABASE_URL` to a
**throwaway** database: every test drops all tables.

There are no automated frontend tests. The UI was tested by hand in a browser.

### Optional: the whole app in one container

```bash
docker build -t collab-docs .
docker run --rm -p 8000:8000 collab-docs
```

This builds the frontend and serves it from FastAPI at http://localhost:8000, using SQLite inside
the container.

## Environment variables

| Name | Required | Purpose |
|------|----------|---------|
| `DATABASE_URL` | In production | Postgres connection string, e.g. `postgresql://USER:PASSWORD@HOST/DB?sslmode=require`. On Neon, use the **pooled** host (contains `-pooler`). If unset, local runs use SQLite. On Vercel a missing value is a startup error. |
| `SEED_DEMO_DOC` | No | `1` (default) creates the demo document when the database has no documents. The tests set it to `0`. |
| `TEST_DATABASE_URL` | No | Tests only: run the suite against this database instead of in-memory SQLite. |
| `FRONTEND_DIST` | No | Where FastAPI looks for the built frontend (default `frontend/dist`). Not used on Vercel. |

No secrets are committed. Put real connection strings in your host's settings, or in a local
`.env` file, which is git-ignored. The app doesn't read `.env` files itself.

## Deployment (Vercel + Neon)

- `vercel.json` builds `frontend/` into static files, sends `/api/*` to the Python function in
  `api/index.py`, and serves `index.html` for every other path.
- `requirements.txt` at the repo root lists the Python dependencies for that function.
- In the Vercel project, choose the **Other** preset and set `DATABASE_URL` under
  Settings → Environment Variables. The tables and seed data are created on the first request.

## Project layout

```
api/index.py         Vercel entry point (imports the FastAPI app, initializes the database)
backend/app/         FastAPI app: routes, models, schemas, mock auth, sanitizer, seeding
backend/tests/       pytest suite
frontend/src/        React app: pages (list, editor), toolbar, share box, API client
vercel.json          Vercel build and routing
Dockerfile           Optional single-container build (render.yaml: the same, on Render)
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for design decisions and trade-offs.
