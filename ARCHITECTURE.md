# Architecture

## Stack

| Layer | Choice | Notes |
|-------|--------|-------|
| Frontend | React 19 + Vite + React Router | Single-page app, built to static files |
| Editor | TipTap 3 (StarterKit + Underline) | StarterKit features the server would strip anyway are turned off (code, code blocks, strike, horizontal rule, links) |
| Backend | FastAPI + SQLAlchemy 2 | All routes under `/api` |
| Database | Postgres on Neon (production), SQLite (local and tests) | Chosen by `DATABASE_URL`; Postgres through psycopg 3 |
| Hosting | Vercel | Frontend as static files; the API as one Python serverless function (`api/index.py`) |

On Vercel, static files are served first. `/api/*` is rewritten to the function, and every other
path to `index.html`, so links like `/doc/3` work on refresh. When run as a normal server
(uvicorn or Docker), FastAPI serves the built frontend itself.

## Data model

```
User      id, name, email (unique)
Document  id, title, content_html, owner_id -> User, created_at, updated_at
Share     document_id -> Document, user_id -> User   (composite primary key)
```

- A document has exactly one owner. `Share` rows grant access to other users. The composite
  key stops a document being shared with the same user twice.
- Content is stored as sanitized HTML (`content_html`), the format TipTap reads and writes.
- Times are stored in UTC and returned with a `Z` suffix.
- Tables are created with SQLAlchemy `create_all`. There are no migrations (see "Cut on purpose").

## Authentication (mock)

The current user comes from an `X-User-Id` request header. The frontend stores the user picked in
the dropdown in `localStorage` and sends it on every request. A missing or unknown id returns 401; a non-numeric id is rejected
by FastAPI's validation with 422.
This is not security: anyone can send any id. It stands in for a real login.

## Access-control rule

Every document endpoint loads the document through one helper (`get_doc_for_user` in
`backend/app/main.py`):

| Case | Result |
|------|--------|
| Document doesn't exist | 404 |
| Caller is the owner | allowed |
| Owner-only action (sharing) by a non-owner | 403 |
| Caller has a `Share` row for the document | allowed |
| Anyone else | 403 |

- **Read, rename and edit content:** owner or shared users. Shared users are editors; there is
  no read-only role.
- **Share:** owner only. Sharing with an unknown email returns 404, sharing with yourself 400, and
  sharing twice is a no-op.
- **Lists:** "My documents" is `owner_id = me`. "Shared with me" is a join on `Share.user_id = me`.

## HTML sanitization

All HTML is cleaned on the server before it's saved: on create, content update, and `.md` upload.
`nh3` (a Rust HTML sanitizer) keeps only the tags the editor can produce:

```
p, br, strong, em, u, h1, h2, h3, ul, ol, li, blockquote
```

All attributes are removed, including `on*` event handlers, `style` and `href`. `<script>` and
`<style>` are dropped along with their contents. Other tags are unwrapped and their text is kept.
`.txt` uploads are HTML-escaped and split into paragraphs, so they never contain markup.
Sanitizing on the server, not in the editor, means a direct API call can't store a script either.

## Uploads

`POST /api/documents/upload` accepts one file:
- The extension must be `.txt` or `.md` (else 415).
- The server reads at most 1 MB + 1 byte, so a large file is rejected (413) without being loaded
  into memory.
- The text must be UTF-8 (else 400).
- The file name without its extension becomes the document title.

## Startup and seeding

`init_db()` (`backend/app/seed.py`) creates the tables, the three users and the demo document. It
is idempotent:
- Users are created only if their email doesn't exist.
- The demo document is created only when the database has **no** documents, so renaming it
  never produces a second copy.
- On Postgres, everything runs in one transaction holding an advisory lock. Several serverless
  instances starting at once can't race on `CREATE TABLE` or insert duplicate users.

It runs when `api/index.py` is imported (each cold start on Vercel) and from FastAPI's startup
hook locally.

## Serverless database settings

- Use Neon's pooled connection string. The engine keeps a small pool per function instance.
- `pool_pre_ping` and `pool_recycle` drop connections that died while Neon's compute was suspended.
- psycopg's automatic prepared statements are disabled, because Neon's pooler (PgBouncer) doesn't
  reliably support them.

## Saving and autosave

The editor tracks whether the title and the content have unsaved changes. Every 5 seconds, on
Save, on Ctrl+S, when the title loses focus, and when leaving the page, it sends only what changed:
`PATCH /title` and/or `PUT /content`.
- Edits made while a save is in flight are kept for the next save.
- A failed save keeps the changes and shows the server's error.
- The browser warns before closing a tab with unsaved changes.
- **Last write wins:** there is no conflict detection (see below).

## What I prioritized

1. **Correct server-side access control**, tested: 401 / 403 / 404, owner-only sharing, and
   separate owned/shared lists.
2. **Safe content:** server-side sanitization with a strict allowlist that matches the editor.
3. **Strict, clear upload validation:** type, size and encoding, each with a readable error
   shown in the UI.
4. **A complete, usable flow:** list, create, edit, autosave, rename, share and upload, with clear
   save state and error messages.
5. **Easy to review:** a live deployment with seeded users and a shared demo document, and
   one-command local setup and tests.

## Cut on purpose

- **Real authentication.** Users, sessions and passwords (or OAuth) would add a lot of surface
  area without showing anything new about the editor or sharing. The `X-User-Id` header is
  isolated in one dependency (`backend/app/auth.py`), so real auth can replace it without
  touching the routes.
- **Real-time collaboration.** Live co-editing (CRDT/Yjs with WebSockets) is a project of its own
  and doesn't fit serverless functions. Edits are saved over plain HTTP, and the last save wins.
- **`.docx` import.** Parsing Word files reliably, and mapping their formatting to the editor's
  small tag set, is a lot of work for an edge feature. `.txt` and `.md` cover plain-text import.

Also not built: deleting documents, removing a share, read-only sharing, pagination, database
migrations, and frontend tests.

## Next, with 2-4 more hours

1. **Conflict detection.** Send the `updated_at` the editor loaded with each save. Have the
   server return 409 if the document changed since, and let the user reload or overwrite. This
   removes silent lost updates between collaborators.
2. **Sharing management.** Remove a share, delete a document (owner only), and a read-only
   "viewer" role, with tests for each rule.
3. **Frontend tests.** Vitest + Testing Library for the autosave and error states, and one
   Playwright test for the full share flow across Alice, Bob and Carol.
4. **Migrations.** Alembic instead of `create_all`, so schema changes can be deployed safely.
5. **Smaller bundle.** Lazy-load the editor page; the single JS file is about 670 KB
   (about 210 KB gzipped).
