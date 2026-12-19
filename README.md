# Docs: a small collaborative document editor

FastAPI backend (Postgres in production, SQLite locally), React + Vite + TipTap frontend.
Deployed on Vercel: the frontend as static files, the API as one Python serverless function
(`api/index.py`), and the data in Neon Postgres.

## Try it

Pick a user in the top-right dropdown (mock login, no passwords):

| User  | Email           |
|-------|-----------------|
| Alice | alice@demo.com  |
| Bob   | bob@demo.com    |
| Carol | carol@demo.com  |

A demo document, **"Welcome: try sharing"**, is owned by Alice and shared with Bob,
so you can test access control right away: Bob can open and edit it, Carol gets
"You don't have access to this document".

> Everyone using the hosted demo shares the same data. The first request after a
> quiet period can take a few seconds while the serverless function and Neon wake up.

## Run locally

Backend (http://localhost:8000):

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python -m pip install -r requirements-dev.txt
.\venv\Scripts\python -m uvicorn app.main:app --reload
```

Locally the backend uses SQLite (`backend/app.db`) unless `DATABASE_URL` is set.
To try it against Postgres, set `DATABASE_URL` to a `postgresql://...` URL first.

Run the tests against a throwaway Postgres (they drop all tables, never use real data):

```powershell
$env:TEST_DATABASE_URL = "postgresql://postgres:test@localhost:55432/docs_test"
.\venv\Scripts\python -m pytest
```

Frontend dev server (http://localhost:5173, proxies `/api` to the backend):

```powershell
cd frontend
npm install
npm run dev
```

Tests:

```powershell
cd backend
.\venv\Scripts\python -m pytest
```

Whole app as one Docker container, an alternative to Vercel (http://localhost:8000):

```powershell
docker build -t collab-docs .
docker run --rm -p 8000:8000 collab-docs
```

## Deploy (Vercel + Neon)

- `vercel.json`: builds `frontend/` into `frontend/dist` (served as static files), sends `/api/*`
  to the `api/index.py` function, and every other path to `index.html`.
- `requirements.txt` (repo root): the Python dependencies Vercel installs for the function.
- Set `DATABASE_URL` in Vercel to your Neon **pooled** connection string (host contains `-pooler`).
  Tables, the 3 users and the demo document are created automatically on the first request.

## Layout

- `backend/`: FastAPI app (`app/`) and pytest tests (`tests/`). All API routes are under `/api`.
- `frontend/`: React app. `npm run build` writes `frontend/dist`, which FastAPI serves at `/`.
- `api/index.py`: Vercel entry point; imports the FastAPI app and initializes the database.
- `Dockerfile` / `render.yaml`: optional alternative, the whole app as one Docker service.
