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
- **Live conditions.** Reads your device location by default (with permission) and falls
  back to city search. Shows weather, UV, six pollutants, 24-hour charts, a PM2.5 band
  against WHO guideline values, and plain-language health guidance. Save places and add
  their live readings to a question.
- **Animated, explanatory landing page.** Scroll-reveal sections walk through exactly how
  an answer is made, with the real settings used by the code.
- **Hybrid retrieval.** Vector search (meaning) is combined with Postgres full-text
  search (exact terms, names, numbers) using weighted reciprocal rank fusion.
- **Rate limiting.** Login is throttled per account and per IP; chat messages are
  capped per user to protect the shared LLM quota.
- **Admin library.** Admins upload `.txt`/`.md` files that are chunked, embedded and
  searchable immediately (`python -m scripts.make_admin you@example.com` grants the role).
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
cd backend && pytest        # 50 tests; DB tests use a separate `climate_test` database
cd frontend && npm test && npm run lint && npx tsc --noEmit && npm run build
```

## Retrieval evaluation

`python -m scripts.eval_retrieval --mode vector|hybrid` scores retrieval on 33 labelled
questions (`backend/eval/retrieval_eval.json`). Each question has a phrase that must
appear in a retrieved passage; the script checks every phrase exists in the corpus.

| Mode | hit-rate@1 | hit-rate@3 | hit-rate@5 | MRR |
|---|---|---|---|---|
| Vector only | 69.7% | 90.9% | 97.0% | 0.818 |
| Hybrid (keyword weight 0.5) | 75.8% | 93.9% | 97.0% | 0.851 |

Read this with care: the set is small (one question is ~3 points), and the keyword
weight was chosen by comparing 1.0 vs 0.5 on this same set, so the gain is indicative,
not proven. An unweighted hybrid scored the same as vector at rank 1 (69.7%), which is
why the weighting exists. The remaining misses at rank 5 are different questions in
each mode.

## Project structure

```
backend/
  app/api/        routes: auth, chats (SSE), locations, search, weather, admin
  app/core/       settings, password hashing + JWT, rate limiter
  app/db/         engine, session dependency
  app/models/     SQLAlchemy models (users, chats, messages, locations, documents, chunks)
  app/services/   embeddings, retriever (hybrid), ingestion, LLM, Open-Meteo, Google token check
  alembic/        migrations (pgvector tables, users, chat + locations, full-text column)
  scripts/        ingest, make_admin, eval_retrieval
  eval/           labelled questions for retrieval evaluation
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
- **Weighted rank fusion, not score mixing.** Cosine similarity and Postgres text
  rank are on different scales, so only ranks are combined. Postgres ranking has no
  inverse-document-frequency term, which is why keyword hits are down-weighted.
- **Hand-rolled in-memory rate limiter.** Small and easy to test; exact for one
  instance. With several instances the store would move to Redis (same interface).
- **Location privacy.** The browser's location is read only on request and cached in that
  browser (never stored on the server unless you save a place). To name the place, the
  backend sends just the coordinates to BigDataCloud's keyless reverse-geocoding endpoint;
  if it is unavailable the app shows "Your location" and weather still works.
- **SSE over WebSockets.** Answers flow one way; server-sent events are simpler and
  work through standard proxies.

## Limitations

- The library is small (7 documents, ~60 chunks), so coverage is narrow by design.
- The rate limiter is per process, so it is exact only for a single instance.
- Uploads accept plain text and Markdown only (no PDF parsing).
- Retrieval quality was measured on a small hand-written set (see above).
- Not deployed yet; Docker files and CI are still to be added.

## Roadmap

1. Dockerfile, GitHub Actions CI, and deployment (Vercel, Render, Neon).
2. Larger knowledge base and evaluation set; PDF uploads.

## Data sources

Live weather, air quality and geocoding from [Open-Meteo](https://open-meteo.com/).
