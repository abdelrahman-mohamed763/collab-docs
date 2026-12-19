# Submission

**Live URL:** https://collab-docs-silk.vercel.app/

**Video walkthrough:** https://www.loom.com/share/3adf4c7ef3934bca8e81817d2d738caa

## Test accounts

No passwords. Pick a user from the dropdown in the top-right corner.

| User  | Email          | Seeded data |
|-------|----------------|-------------|
| Alice | alice@demo.com | Owns "Welcome: try sharing" |
| Bob   | bob@demo.com   | Has "Welcome: try sharing" under Shared with me |
| Carol | carol@demo.com | No access to anything until someone shares with her |

The live demo's data is shared by all reviewers, so documents may already have been changed.

## What's included

| Path | Contents |
|------|----------|
| `README.md` | What it is, test accounts, how to test sharing, local setup, tests, environment variables |
| `ARCHITECTURE.md` | Stack, data model, access-control rule, sanitization, priorities, what was cut, next steps |
| `AI_WORKFLOW.md` | How AI tools were used |
| `SUBMISSION.md` | This file |
| `VIDEO_URL.txt` | Link to the video walkthrough |
| `backend/app/` | FastAPI app: routes (`main.py`), models, schemas, mock auth (`auth.py`), sanitizer (`sanitize.py`), database setup (`database.py`), seeding (`seed.py`) |
| `backend/tests/` | 25 pytest tests |
| `backend/requirements-dev.txt` | Test dependencies (pytest, httpx), plus the runtime ones |
| `frontend/` | React + Vite + TipTap app: document list, editor, toolbar, share box, API client |
| `api/index.py` | Vercel serverless entry point |
| `vercel.json` | Vercel build, function and routing configuration |
| `requirements.txt`, `.python-version` | Python dependencies and version for the deployment |
| `Dockerfile`, `.dockerignore`, `render.yaml` | Optional single-container deployment (an earlier Render setup, kept as an alternative) |

## What works

- Mock login with three seeded users, saved in the browser.
- Document lists: **My documents** and **Shared with me**.
- Create a document, rename it, and edit it with Bold, Italic, Underline, H1, H2, bullet and
  numbered lists.
- Save button, autosave every 5 seconds, a save-status indicator, and Ctrl+S.
- Share by email (owner only), with a list of who has access.
- Access control on the server: 401 without a valid user, 403 without access, 404 for missing
  documents.
- Upload `.txt` / `.md` (max 1 MB) to create a document. Other types, large files and non-UTF-8
  files get clear errors.
- Server-side HTML sanitization: scripts and event-handler attributes are removed.
- Error messages from the API are shown in the UI.
- Deployed on Vercel with Neon Postgres. Tables and seed data are created automatically.
- 25 backend tests pass on SQLite, and also on Postgres.

## What's incomplete

- **Authentication is mocked.** Anyone can act as any user by choosing them in the dropdown or
  sending an `X-User-Id` header.
- **No real-time collaboration.** If two people edit the same document at the same time, the
  last save wins and the other person's changes are overwritten without warning. Open editors
  don't refresh with other people's changes.
- **No delete or unshare.** Documents can't be deleted, shares can't be removed, and shared users
  always have edit rights (there is no read-only role).
- **No `.docx` upload.** Only `.txt` and `.md`.
- **Markdown formatting outside the editor's features is dropped on upload.** Links, code blocks,
  images and H4-H6 keep their text but lose their formatting (images are removed).
- **No frontend tests.** The UI was tested by hand.
- **No database migrations.** Tables are created with `create_all`, so a schema change would need
  a manual migration.
- **No pagination** on the document lists.
