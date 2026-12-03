# Climate Almanac

A full-stack retrieval-augmented generation (RAG) app for environmental science.
Ask questions about climate, air quality and sustainability; answers are built
from a curated library, cite the passages they came from, and can include live
weather and air quality for any city.

**Stack:** Next.js 16 · FastAPI · PostgreSQL + pgvector · Google Gemini · Open-Meteo

## Features

- **Grounded Q&A with citations.** Questions are matched to passages by meaning
  (vector search), answers stream in token by token, and every answer lists its
  sources with a similarity percentage.
- **Out-of-scope guard.** If nothing in the library is close enough to the
  question, the app says so instead of calling the model and guessing.
- **Accounts.** Email/password sign-up (argon2 hashing, httpOnly cookies, token
  refresh) and Google sign-in. Chats and saved places are private to each user.
- **Chat history.** Conversations persist with the sources each answer used.
- **Live conditions.** Search any city for current weather and air quality, 24-hour
  charts, and a PM2.5 band against WHO guideline values. Save places and add their
  live readings to a question.
- **Works without an LLM key.** Retrieval and sources still work; the app explains
  how to enable AI-written answers.

## Architecture

```
Browser ──► Next.js (App Router, TypeScript, Tailwind)
              │   /api/* rewritten to the backend (same-origin, first-party cookies)
              ▼
            FastAPI ──► PostgreSQL + pgvector   users, chats, messages, saved places,
              │                                  documents, chunks (vector(384), HNSW)
              ├──► fastembed (all-MiniLM-L6-v2, ONNX, runs locally)
              ├──► Google Gemini (streamed generation, free tier)
              └──► Open-Meteo (geocoding, weather, air quality — no key)
```

Request path for a question: embed the question → cosine search in pgvector →
(optional) fetch live readings → build a grounded prompt → stream the Gemini
response over server-sent events → store the answer with its sources.

## Run it locally (macOS)

Prerequisites: Python 3.12, Node 20+, PostgreSQL 15+ with the
[pgvector](https://github.com/pgvector/pgvector) extension (`brew install pgvector`
and a Postgres version it supports).

```bash
# 1. Database (adjust the port/user to your install)
createdb climate && psql climate -c "CREATE EXTENSION vector"

# 2. Backend
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # set DATABASE_URL, JWT_SECRET, optionally LLM_API_KEY
alembic upgrade head            # create tables
python -m scripts.ingest        # embed the knowledge base into Postgres
uvicorn app.main:app --port 8010

# 3. Frontend (new terminal)
cd frontend
npm install
cp .env.example .env.local      # BACKEND_URL defaults to http://127.0.0.1:8010
npm run dev                     # http://localhost:3000
```

Optional keys (both free):
- `LLM_API_KEY` — Gemini key from https://aistudio.google.com/app/apikey
- `GOOGLE_CLIENT_ID` and `NEXT_PUBLIC_GOOGLE_CLIENT_ID` — OAuth Web client ID from
  Google Cloud Console, for the Google sign-in button.

## Tests

```bash
cd backend && pytest        # 27 tests; DB tests use a separate `climate_test` database
cd frontend && npm run lint && npx tsc --noEmit && npm run build
```

## Project structure

```
backend/
  app/api/        routes: auth, chats (SSE), locations, search, weather
  app/core/       settings (pydantic-settings), password hashing + JWT
  app/db/         engine, session dependency
  app/models/     SQLAlchemy models (users, chats, messages, locations, documents, chunks)
  app/services/   embeddings, retriever, LLM, Open-Meteo clients, Google token check
  alembic/        migrations (0001 pgvector tables, 0002 users, 0003 chat + locations)
  scripts/        ingest.py — loads data/*.txt into Postgres
  tests/
frontend/
  src/app/        landing, (auth) login/register, (app) chat + dashboard
  src/components/ ChatView, Sidebar, DashboardView, TrendChart, SourceList …
  src/lib/        api client (refresh + SSE), auth and workspace context
  DESIGN.md       palette, type scale and measured contrast
data/             knowledge base (.txt)
```

## Design decisions (and why)

- **pgvector instead of a separate vector database.** One Postgres holds relational
  data and embeddings, so there is one thing to deploy, back up and query. At this
  corpus size an HNSW index is more than enough.
- **fastembed instead of sentence-transformers.** Same MiniLM model and 384
  dimensions, but on ONNX without PyTorch: a much smaller image and faster cold start
  on a free tier.
- **Same-origin API via Next.js rewrites.** Auth cookies stay first-party, so there
  is no CORS or `SameSite=None` complexity.
- **httpOnly cookie sessions, not tokens in localStorage.** Scripts cannot read them
  (XSS-resistant). A short-lived access token plus a refresh token scoped to the
  refresh path limits what a leaked cookie can do.
- **Google ID-token verification in the backend.** The frontend sends Google's
  credential; the backend validates signature, audience and expiry, then issues the
  same session as password login, so there is a single session system. An existing
  password account with the same verified email is linked rather than duplicated.
- **Login does equal work for unknown emails** and returns one generic error, so it
  does not reveal which addresses are registered.
- **Strict grounding plus a similarity threshold.** The prompt restricts answers to
  retrieved context, and low-similarity questions skip the model entirely. This trades
  breadth for trust.
- **SSE over WebSockets.** Answers flow one way; server-sent events are simpler and
  work through standard proxies.

## Limitations

- The library is small (7 documents, ~60 chunks), so coverage is narrow by design.
- Retrieval is vector-only so far; keyword matching is not combined with it yet.
- No rate limiting yet, so a public deployment could exhaust a free Gemini quota.
- Not deployed yet; Docker files and CI are still to be added.

## Roadmap

1. Hybrid retrieval (vector + full-text) with a small evaluation set and hit-rate metric.
2. Rate limiting, admin document upload.
3. Dockerfile, GitHub Actions CI, and deployment (Vercel, Render, Neon).

## Data sources

Live weather, air quality and geocoding from [Open-Meteo](https://open-meteo.com/).
