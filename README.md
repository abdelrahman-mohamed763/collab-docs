# Docs: a small collaborative document editor

FastAPI + SQLite backend, React + Vite + TipTap frontend, deployed as one Docker service.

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

> The hosted demo runs on Render's free plan: all data is reset whenever the
> service restarts or redeploys (including after ~15 minutes idle), and the first
> request after a sleep can take up to a minute.

## Run locally

Backend (http://localhost:8000):

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python -m pip install -r requirements-dev.txt
.\venv\Scripts\python -m uvicorn app.main:app --reload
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

Whole app in Docker, exactly as deployed (http://localhost:8000):

```powershell
docker build -t collab-docs .
docker run --rm -p 8000:8000 collab-docs
```

## Layout

- `backend/`: FastAPI app (`app/`) and pytest tests (`tests/`). All API routes are under `/api`.
- `frontend/`: React app. `npm run build` writes `frontend/dist`, which FastAPI serves at `/`.
- `Dockerfile`: stage 1 builds the frontend with Node, stage 2 runs uvicorn on `$PORT`.
- `render.yaml`: Render Blueprint for one free Docker web service.
