# AI Workflow Note

## Tools used
- Claude Code (in the terminal): wrote most of the backend, frontend, tests and deployment config from my prompts.
- Claude (chat): helped me scope the assignment, pick the stack and plan the timebox, and draft these docs.

## Where AI materially sped up my work
- Scoping: I used Claude to turn the brief into a small, shippable slice (mock users, .txt/.md upload only, owner-based sharing) and a time plan, which kept me from overbuilding.
- Implementation: Claude Code generated the FastAPI routes, models, access-control helper and pytest suite in minutes, then the React + TipTap editor UI.
- Deployment: when my first two hosting options needed a credit card or a paid plan, AI helped me switch quickly to Vercel + Neon Postgres.

## AI output I changed or rejected
- HTML sanitization: the first backend stored editor HTML as-is. Claude Code flagged the XSS risk; I decided to sanitize on the server with an allowlist (nh3) and added a test for it.
- Route collisions: I moved every endpoint under /api so frontend routes like /doc/3 can't clash with API paths when one service serves both.
- Editor state bug: opening a document showed "Unsaved changes" immediately. The cause was TipTap's setEditable firing an update event; I had it fixed and re-tested.
- Timestamps: SQLite dropped timezone info, so times would have shown wrong in the browser; I made the API return UTC ("Z") explicitly.
- Library defaults: TipTap v3 already bundles Underline in StarterKit; I removed the duplicate and disabled features the server would strip anyway (code, strike, links).
- Hosting: I rejected Docker-based hosts (paid or card-required) and moved to a serverless function with a pooled Postgres connection string.

## How I verified correctness, UX and reliability
- Automated tests (pytest): access control (non-shared user gets 403, shared user can read, only the owner can share), separate owned/shared lists, upload type and size limits, HTML sanitization, and frontend serving.
- Manual end-to-end checks: created, renamed, formatted and reopened documents; shared Alice's doc with Bob; confirmed Carol gets a clear 403 message; uploaded a valid .md and rejected a .pdf and a file over 1 MB.
- Checked the browser console for errors and re-tested everything on the live Vercel deployment.
- I read and reviewed the generated code before committing; nothing was merged that I couldn't explain.
