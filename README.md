# Climate Almanac

**A full-stack, retrieval-augmented (RAG) assistant for climate and air-quality questions.**
Ask a plain question, get an answer built only from a curated library of environmental science,
see exactly which passages it came from, and add live weather and air quality for where you are.

<p align="center">
  <img src="docs/screenshots/01-landing-hero.png" alt="Climate Almanac landing page with an animated example question" width="900">
</p>

**Stack:** Next.js 16 · FastAPI · PostgreSQL + pgvector · Google Gemini · Open-Meteo, all on free tiers.

---

## Agenda

| # | Section | What you will find |
|---|---|---|
| 1 | [What this project is](#what-this-project-is) | The idea in one minute |
| 2 | [Architecture](#architecture) | **System diagram**, hosting, data model |
| 3 | [How it works](#how-it-works) | **Pipeline diagram** of one question, step by step |
| 4 | [Screenshots](#screenshots) | Landing, auth, chat, dashboard, admin, mobile |
| 5 | [The outcome](#the-outcome) | Measured results and what was not done |
| 6 | [Tech stack](#tech-stack) | Every layer and why it was chosen |
| 7 | [Run it yourself](#run-it-yourself-clone-install-run) | Clone, install, run, get your keys |
| 8 | [Using the app](#using-the-app) | A short tour with screenshots |
| 9 | [Configuration reference](#configuration-reference) | Every environment variable |
| 10 | [API overview](#api-overview) | Endpoints |
| 11 | [Project structure](#project-structure) | Where things live |
| 12 | [Testing and evaluation](#testing-and-evaluation) | Tests and retrieval metrics |
| 13 | [Design decisions](#design-decisions-and-why) | The trade-offs, for interviews |
| 14 | [Security and privacy](#security-and-privacy) | What is protected and what leaves your server |
| 15 | [Limitations](#limitations) | Honest limits |
| 16 | [Deployment](#deployment) | Vercel + Render + Neon |
| 17 | [Roadmap](#roadmap) | What comes next |

**Live demo:** https://climate-environmental-intelligence.vercel.app (free hosting: the first request after a quiet period can take about a minute).

---

## What this project is

General-purpose chatbots answer from memory and can sound confident while being wrong. This project
takes the opposite approach for a narrow topic:

1. **Search first.** Your question is matched, by meaning and by exact keywords, against a library of
   documents on climate change, greenhouse gases, air quality, particulate matter, extreme weather,
   environmental health and sustainability.
2. **Answer only from what was found.** The language model is instructed to use only those passages,
   to say so when they are not enough, and to cite file names. If nothing in the library is close
   enough to the question, the app refuses politely and **does not call the model at all**.
3. **Show the receipts.** Every answer lists the passages it used, with how closely each matched,
   and stores them with the answer so history keeps its citations.
4. **Add the present moment.** Optionally, live temperature, wind, UV and air quality for a chosen place
   (by default, the visitor's own location) are fetched from Open-Meteo and labelled separately from library facts.

Around that core sits a complete product: accounts with email/password and Google sign-in, private chat
history, a live conditions dashboard with health guidance, an admin page to grow the library, rate
limiting, and an animated landing page that explains every step of the pipeline.

It was built as a portfolio project to practise the full path from data to deployment:
retrieval quality measured instead of assumed, security done properly, and honest limits.

---

## Architecture

<p align="center">
  <img src="docs/diagrams/architecture.png" alt="Architecture diagram: browser, Next.js on Vercel, FastAPI on Render, Neon PostgreSQL with pgvector, Gemini, BigDataCloud and Open-Meteo" width="1000">
</p>

| Part | Hosted on | Job |
|---|---|---|
| **Next.js 16 frontend** | Vercel | Pages and UI. Rewrites `/api/*` to the backend so the browser only ever talks to one origin and cookies stay first-party. |
| **FastAPI backend** | Render | Authentication, rate limiting, retrieval, prompt building, streaming, live-data proxy, ingestion. |
| **PostgreSQL + pgvector** | Neon | Users, chats, saved places and the searchable library (vectors and full-text in one database). |
| **Google Gemini** | Google | Writes the answer from the retrieved passages. Optional: demo mode works without it. |
| **Open-Meteo** | Open-Meteo | Weather, air quality and city search. The dashboard calls it from the browser to avoid shared-IP rate limits. |
| **BigDataCloud** | BigDataCloud | Turns coordinates into a place name. |

### Data model

<p align="center">
  <img src="docs/diagrams/data-model.png" alt="Entity diagram of users, chat sessions, messages, saved locations, documents and chunks" width="1000">
</p>

Chat history stores each answer's citations in `messages.sources`, so old conversations stay linked to the passages they used.
The diagrams are SVG sources in [`docs/diagrams/`](docs/diagrams) with PNG exports.

---

## How it works

<p align="center">
  <img src="docs/diagrams/question-pipeline.png" alt="Diagram: the eight steps from a question to a streamed, cited answer, with a refusal branch at step 5" width="1000">
</p>


**The path of one question, in words**

1. **Ask.** `POST /api/chats/{id}/messages` with your session cookie. Limited to 12 per minute and 150 per day per user.
2. **Embed.** The question becomes 384 numbers capturing its meaning (runs on our server).
3. **Search twice.** Meaning search (pgvector cosine distance, HNSW index) and keyword search (Postgres full-text, GIN index), top 20 each.
4. **Merge.** Weighted reciprocal rank fusion: `score = weight / (60 + rank)`, keyword weight 0.5. Keep the best 5 passages (about 600 characters each, 100 overlap).
5. **Decide.** If the best passage's cosine similarity is below 0.30, refuse and stop: no model call.
6. **Add live data (optional).** If the question names a place ("... in Lincoln today?"), that place is geocoded; otherwise the selected or current location is used. Its current weather and air quality are attached, labelled live, together with a short air-quality guide.
7. **Generate.** Gemini Flash (via Google's Interactions API, `store=false`, low thinking level, up to 2,048 tokens) receives the rules as a system instruction: answer directly first (yes, no or it depends), explain why in plain language using only the supplied passages and live readings, say which place the readings are for, never invent facts, and cite file names. If the main model is busy, a fallback model is tried.
8. **Stream and save.** Words stream back as server-sent events; the answer and its sources are stored together.

---

The landing page explains the same steps with the real settings from the code:

<p align="center">
  <img src="docs/screenshots/03-landing-pipeline-steps.png" alt="Landing page section showing the pipeline steps with the real settings" width="900">
</p>

---

## Screenshots

> **Please read the note under the chat screenshots.** The answer text in two of the chat screenshots is an
> illustrative, hand-written sample, because no LLM API key was used for the screenshots.

### Landing page

An animated explainer: a replayable demo of a real question, then eight steps showing exactly how an answer
is made, how live data is fetched, the measured search quality, security, the tech stack, and honest limits.
Sections reveal as you scroll and headlines reveal word by word.

| | |
|---|---|
| ![Landing hero with the animated demo](docs/screenshots/01-landing-hero.png) | ![How an answer is made](docs/screenshots/02-landing-how-it-works.png) |
| **Hero** with a scripted example of the pipeline | **How an answer is made**, eight steps |
| ![Pipeline steps with real settings](docs/screenshots/03-landing-pipeline-steps.png) | ![Live data explainer](docs/screenshots/04-landing-live-data.png) |
| **Pipeline details**: real settings from the code | **Live data**: where the weather comes from |
| ![Measured search quality](docs/screenshots/05-landing-evidence.png) | ![Security and privacy](docs/screenshots/06-landing-security.png) |
| **Evidence**: measured, with the caveats stated | **Security and privacy** |

### Sign in and sign up

Email and password, with a strength guide on sign-up and a show/hide toggle. A "Continue with Google" button
appears when a Google client ID is configured.

| Sign in | Sign up |
|---|---|
| ![Sign in page](docs/screenshots/07-sign-in.png) | ![Sign up page](docs/screenshots/08-sign-up.png) |

### Chat

| Empty state | Answer with live readings |
|---|---|
| ![Chat empty state with suggestions that use live readings](docs/screenshots/13-chat-empty.png) | ![A cited answer that includes a live air-quality reading](docs/screenshots/14-chat-answer.png) |
| Greets you and suggests questions that use your location | An LLM-style answer with citations and live PM2.5 |

| Sources expanded | Demo-mode answer |
|---|---|
| ![Expanded sources with match percentages](docs/screenshots/15-chat-sources.png) | ![Real demo-mode output](docs/screenshots/16-chat-library-answer.png) |
| Each passage used, with file, category and match % | Genuine output of the built-in offline demo mode |

> **About the chat screenshots (important).**
> - **Retrieval is real:** the passages, file names and match percentages come from the actual search.
> - **Live readings are real:** the temperature and air-quality numbers were fetched from Open-Meteo at capture time.
> - **The answer text in "Answer with live readings" and "Sources expanded" is a hand-written sample**
>   in the style of an LLM response. It was swapped in only for the screenshot (keeping the real sources and numbers),
>   because no Gemini API key was used. Its statements are taken from the library's own text.
> - **"Demo-mode answer" is genuine, unedited output** of `LLM_PROVIDER=mock` (see below). It does not call a language model:
>   it quotes the most relevant complete sentences from the retrieved passages, cites them, and says so.
>
> With a real `GEMINI_API_KEY`, Gemini writes the answer and streams it word by word.

### Live conditions dashboard

Reads the browser's location by default (with permission), falls back to city search, and shows weather, UV,
six pollutants, 24-hour charts, a PM2.5 band against WHO guideline values, and plain-language guidance.
The hero's sky changes with the weather and time of day.

| Hero (your location) | Air quality |
|---|---|
| ![Dashboard hero with a sky that matches the weather](docs/screenshots/09-dashboard-hero.png) | ![PM2.5 and PM10 on guideline bands plus other pollutants](docs/screenshots/10-dashboard-air-quality.png) |
| **Guidance and shortcuts** | **24-hour trends** |
| ![What the readings mean, with ask-the-assistant shortcuts](docs/screenshots/11-dashboard-guidance.png) | ![Temperature and PM2.5 charts with the WHO guideline](docs/screenshots/12-dashboard-trends.png) |

### Admin library

Admins upload `.txt` or `.md` files; they are chunked, embedded and searchable immediately.

![Admin library page listing the documents](docs/screenshots/17-admin-library.png)

### On a phone

<p>
  <img src="docs/screenshots/18-mobile-landing.png" alt="Mobile landing page" width="260">
  <img src="docs/screenshots/19-mobile-dashboard.png" alt="Mobile dashboard" width="260">
  <img src="docs/screenshots/20-mobile-chat.png" alt="Mobile chat" width="260">
</p>

*Screenshots were captured by scripting Google Chrome (Playwright) against a production build running in demo mode,
with the location set to Chennai.*

---

## The outcome

What you get when you run this project, and what was actually measured.

| Area | Result |
|---|---|
| **Product** | A working, signed-in web app: chat with citations, history, saved places, live dashboard, admin upload, animated landing page, responsive down to phone width. |
| **Retrieval quality** | On 33 hand-written questions: the correct passage is ranked **#1 in 75.8%** of cases, in the **top 3 in 93.9%**, in the **top 5 in 97.0%** (mean reciprocal rank 0.851). Meaning-only search scored 69.7% / 90.9% / 97.0% (MRR 0.818). |
| **Safety behaviour** | Out-of-scope questions are refused without calling the model; the model is told to answer only from retrieved context. |
| **Automated tests** | **135 backend tests** (auth, rate limiting, retrieval, chat streaming, admin, Gemini errors and fallback, place detection, caching, geocoding, demo LLM) and **9 frontend unit tests** (weather and guidance logic), plus lint, type-check and a production build, all passing. |
| **Cost** | Designed for free tiers: Vercel, Render, Neon, Gemini free tier, Open-Meteo. No card needed. |
| **Footprint** | The library is 7 documents (62 passages, 384-number embeddings). Embeddings run locally on ONNX, no PyTorch. |

**How to read the search numbers.** The test set is small (one question is about 3 points) and the keyword weight
was chosen by comparing two values on the same set, so the gain from adding keyword search is *encouraging, not proven*.
Merging the two searches with equal weight did not beat meaning-only at rank 1, which is why the weighting exists.
Reproduce it with `python -m scripts.eval_retrieval --mode vector` and `--mode hybrid`.

**Deployed** on Vercel, Render and Neon (see [Deployment](#deployment)). **What was not done:** Docker images and CI. The screenshots were taken in demo mode; Gemini streaming is covered by tests with mocks and was exercised locally with a real key.

---

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4, Recharts, lucide-react | App Router, typed UI; `/api` proxy keeps cookies first-party |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2, Alembic, Pydantic | Typed, tested, auto-documented API with migrations |
| Database | PostgreSQL 15+ with **pgvector** | One database for relational data and vectors |
| Embeddings | fastembed (`all-MiniLM-L6-v2`, ONNX) | Same model as sentence-transformers without PyTorch |
| LLM | Google Gemini via `google-genai` | Free tier; swappable provider; offline demo mode |
| Live data | Open-Meteo (weather, air quality, geocoding) | Free, keyless |
| Auth | argon2id, JWT in httpOnly cookies, Google ID-token verification | See [Security](#security-and-privacy) |
| Tests | pytest, Vitest | Backend and frontend logic |

---

## Run it yourself (clone, install, run)

This guide was verified on **macOS (Apple silicon)** with Python 3.12 and Node 24. Linux should work the same way;
on Windows use WSL2 (not tested).

### 0. What you need

- **Git**, **Python 3.12**, **Node.js 20+** and npm
- **PostgreSQL 15 or newer with the [pgvector](https://github.com/pgvector/pgvector) extension**
- No API keys are required to try it: demo mode works offline (step 3).

<details>
<summary><b>Installing PostgreSQL with pgvector</b></summary>

- **macOS (Homebrew):** `brew install postgresql@18 pgvector && brew services start postgresql@18`
  (pgvector from Homebrew supports PostgreSQL 17 and 18; use a matching version).
- **Ubuntu/Debian:** `sudo apt install postgresql postgresql-contrib` then `sudo apt install postgresql-<version>-pgvector`
  (for example `postgresql-16-pgvector`).
- **Any platform:** see the pgvector README for other options.
- If something already uses port 5432, start Postgres on another port and put that port in `DATABASE_URL` below.

</details>

### 1. Clone

```bash
git clone https://github.com/Meghana0955/climate-environmental-intelligence.git
cd climate-environmental-intelligence
```

### 2. Create the database

Run as a Postgres superuser (often `postgres`, or your own user on macOS Homebrew). Add `-p <port>` if your port is not 5432.

```bash
psql -d postgres -c "CREATE ROLE climate WITH LOGIN PASSWORD 'climate_dev';"
psql -d postgres -c "CREATE DATABASE climate OWNER climate;"
psql -d climate  -c "CREATE EXTENSION vector;"
```

### 3. Start the backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate                 # Windows (WSL): same; plain Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env
```

Open `backend/.env` and set at least:

```ini
# Match your Postgres port if it is not 5432
DATABASE_URL=postgresql+psycopg://climate:climate_dev@localhost:5432/climate

# Easiest start, no API key needed: answers are quoted from the retrieved passages
LLM_PROVIDER=mock

# Or, for real AI-written answers, use Gemini (free key: https://aistudio.google.com/app/apikey)
# LLM_PROVIDER=gemini
# GEMINI_API_KEY=your_key_here

# Any long random string, e.g. the output of:  openssl rand -hex 32
JWT_SECRET=change-me
```

Create the tables, load the library, and start the API:

```bash
alembic upgrade head            # creates the tables and the vector extension
python -m scripts.ingest        # embeds the 7 documents (62 passages); downloads a ~90 MB model on first run
uvicorn app.main:app --port 8010
```

Check it: open http://localhost:8010/health (should return `{"status":"ok",...}`) and http://localhost:8010/docs for the interactive API.

### 4. Start the frontend

In a **second terminal**, from the repository root:

```bash
cd frontend
npm install
cp .env.example .env.local      # BACKEND_URL already points to http://127.0.0.1:8010
npm run dev                     # http://localhost:3000
```

### 5. Open the app

Go to **http://localhost:3000**, click **Create account**, and register with any email and an 8+ character password.
You land in the chat. Try a suggested question, open **Live conditions** and allow location access (or search a city).

### 6. Optional extras

| Want | Do this |
|---|---|
| **Real AI answers** | Set `GEMINI_API_KEY` in `backend/.env`, run `python -m scripts.check_llm`, then restart the backend. See [step 7](#7-get-your-keys-step-by-step). |
| **Admin page (upload documents)** | Register first, then in `backend/`: `python -m scripts.make_admin you@example.com`, and refresh. A **Library** link appears. |
| **Google sign-in** | Create an OAuth client ID and set it in both `.env` files. See [step 7](#7-get-your-keys-step-by-step). |
| **Run the tests** | See [Testing and evaluation](#testing-and-evaluation). |

### 7. Get your keys, step by step

<details open>
<summary><b>Gemini API key (real AI-written answers)</b></summary>

1. Open **https://aistudio.google.com/app/apikey** and sign in with a Google account.
2. Click **Create API key** (pick or create a Google Cloud project when asked). The free tier needs no card. Copy the key.
3. Put it in **`backend/.env`**, not in any source file (this repository is public, and `.env` is git-ignored):
   ```ini
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=paste_your_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
   `GEMINI_API_KEY` is the name Google's docs use. The older `LLM_API_KEY` and `GOOGLE_API_KEY` are still accepted.
   Use a concrete model name from the list the check prints (the `gemini-flash-latest` alias is not available to every key).
   Larger Flash models can answer "503, high demand" at busy times; Flash-Lite is usually available, and the app falls back to
   `GEMINI_FALLBACK_MODEL` automatically if the main model is busy.
4. Test it from `backend/` (the key is never printed):
   ```bash
   python -m scripts.check_llm
   ```
   It lists the Flash models your key can use and asks one small question. You want to see `OK. First text after ...s`.
   If your setup fails, it tries the alternatives and tells you what to put in `.env`.
5. **Restart the backend** (`Ctrl+C`, then `uvicorn app.main:app --port 8010`) and ask a question in the app.

If it fails, the message names the problem: invalid key, quota used up, model not found (set `GEMINI_MODEL` to a name from the list), settings rejected, blocked, or no text returned.

</details>

<details open>
<summary><b>Google sign-in (the "Continue with Google" button)</b></summary>

You do **not** fetch an ID token yourself. Google creates one automatically each time someone clicks the button and the backend verifies it.
What you need is a **Client ID**:

1. Go to **https://console.cloud.google.com** and create a project (project picker at the top, then **New project**).
2. Open **APIs & Services, then OAuth consent screen** (newer consoles call it **Google Auth Platform**). Choose **External**, enter an app name and your email, and save.
   Leave the app in **Testing** and add your own Gmail address under **Test users**. While in Testing, only listed users can sign in.
3. Open **Credentials, then Create credentials, then OAuth client ID**. Application type: **Web application**.
4. Under **Authorized JavaScript origins**, add the exact address you open the app at, for example `http://localhost:3000`
   (and `http://localhost:3100` if you run the frontend there). Leave **Redirect URIs** empty. Click **Create**.
5. Copy the **Client ID** (it ends in `.apps.googleusercontent.com`). You do not need the client secret.
6. Set it in two places:
   ```ini
   # backend/.env
   GOOGLE_CLIENT_ID=1234567890-xxxx.apps.googleusercontent.com
   ```
   ```ini
   # frontend/.env.local
   NEXT_PUBLIC_GOOGLE_CLIENT_ID=1234567890-xxxx.apps.googleusercontent.com
   ```
7. **Restart both** the backend and `npm run dev` (the frontend reads this value when it starts). The Google button now appears on the sign-in and sign-up pages.

Problems: `origin_mismatch` means the address in your browser is not in Authorized JavaScript origins (check the port). "Access blocked"
means your Gmail is not in Test users. New settings can take a few minutes to apply. For a deployed site, add its `https://` address as another origin.

</details>

### Troubleshooting

| Symptom | Likely fix |
|---|---|
| `connection refused` / cannot connect to the database | Postgres is not running, or `DATABASE_URL` has the wrong port. |
| `extension "vector" is not available` | pgvector is not installed for your Postgres version (step 0). |
| `permission denied to create extension` | Run `CREATE EXTENSION vector;` in the `climate` database as a superuser (step 2). |
| Every API call fails in the browser | The backend is not on port 8010, or `BACKEND_URL` in `frontend/.env.local` does not match. Restart `npm run dev` after changing it. |
| Chat says "AI-written answers are switched off" | No key and not in demo mode: set `LLM_PROVIDER=mock` or add `GEMINI_API_KEY`, then restart the backend. |
| Chat says the model "is busy right now" (503) | Google is short of capacity for that model. Retry shortly, or set `GEMINI_MODEL=gemini-3.5-flash-lite`. |
| Chat shows "model was not found" | Run `python -m scripts.check_llm` and set `GEMINI_MODEL` to a name it lists. |
| "Use my location" says it could not name the place | The backend has no internet access to the reverse-geocoding service. Weather still works. |
| `npm test` fails with "Cannot find native binding" | A known npm bug with optional packages: `rm -rf node_modules package-lock.json && npm install`. |
| Port 3000 or 8010 already in use | Pick another: `npm run dev -- --port 3100`, `uvicorn ... --port 8011` (and update `BACKEND_URL`). |

---

## Using the app

**1. Ask a question.** Click a suggestion or type your own. Answers cite their sources; expand **Sources** to read the passages and match percentages.

<p align="center"><img src="docs/screenshots/13-chat-empty.png" alt="Chat start screen with suggested questions" width="820"></p>

**2. Read the answer and its receipts.** Live readings sit beside the library facts and are labelled as live.

<p align="center"><img src="docs/screenshots/15-chat-sources.png" alt="Answer with the expanded sources" width="820"></p>

**3. Open Live conditions.** See weather, UV, pollutants, 24-hour charts and guidance. **Save place** to keep a city; saved places show live cards. The "Ask the assistant" shortcuts hand a question over to the chat.

<p align="center"><img src="docs/screenshots/09-dashboard-hero.png" alt="Dashboard for the current location" width="820"></p>

**4. Come back later.** Your conversations are listed in the sidebar with their sources.

**5. Admins grow the library.** Make yourself admin (see below) and upload `.txt` or `.md` files.

<p align="center"><img src="docs/screenshots/17-admin-library.png" alt="Admin library page" width="820"></p>

---

## Configuration reference

**Backend** (`backend/.env`, see `backend/.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://climate:climate_dev@localhost:5433/climate` in code; `.env.example` uses port 5432 | PostgreSQL connection (psycopg 3 driver) |
| `LLM_PROVIDER` | `gemini` | `gemini` or `mock` (offline demo mode) |
| `GEMINI_API_KEY` | empty | Gemini API key (`LLM_API_KEY` and `GOOGLE_API_KEY` also work) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Model name (run `python -m scripts.check_llm` to list what your key can use) |
| `GEMINI_FALLBACK_MODEL` | `gemini-3.5-flash-lite` | Tried once, before any text is sent, if the main model is busy (503) or not found; empty disables |
| `GEMINI_TIMEOUT_SECONDS` | `20` | Give up on a model that sends nothing for this long (then the fallback model is tried) |
| `GEMINI_API` | `interactions` | `interactions` (Google's recommended API, sent with `store=false`) or `generate_content` (older, still supported) |
| `GEMINI_THINKING_LEVEL` | `low` | `minimal`, `low`, `medium` or `high`; empty uses the model default |
| `GEMINI_MAX_OUTPUT_TOKENS` | `2048` | Output budget (includes hidden thinking tokens) |
| `JWT_SECRET` | insecure dev value | **Set this** outside local development |
| `COOKIE_SECURE` | `false` | Set `true` behind HTTPS |
| `GOOGLE_CLIENT_ID` | empty | Enables Google sign-in verification |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | JSON list of allowed browser origins |
| `MIN_SIMILARITY` | `0.3` | Below this, a question is refused without calling the model |
| `RATE_LIMIT_ENABLED` | `true` | In-memory rate limiting |
| `TRUSTED_PROXY_HOPS` | `0` | Number of proxies that append to `X-Forwarded-For` |
| `ACCESS_TOKEN_MINUTES` / `REFRESH_TOKEN_DAYS` | `30` / `14` | Session lifetimes |
| `KNOWLEDGE_BASE_DIR` | `<repo>/data` | Folder of `.txt` files for `scripts.ingest` |

**Frontend** (`frontend/.env.local`)

| Variable | Default | Purpose |
|---|---|---|
| `BACKEND_URL` | `http://127.0.0.1:8010` | Where `/api/*` is proxied. Read at build time. |
| `NEXT_PUBLIC_GOOGLE_CLIENT_ID` | empty | Shows the Google button when set |

---

## API overview

All routes are under `/api` except `/health`. Interactive docs: `/docs`.

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `/auth/login`, `/auth/google`, `/auth/refresh`, `/auth/logout`; `GET /auth/me` |
| Chat | `GET/POST /chats`; `PATCH/DELETE /chats/{id}`; `GET /chats/{id}/messages`; `POST /chats/{id}/messages` (server-sent events: `sources`, `token`, `done` or `error`) |
| Places | `GET/POST /locations`; `DELETE /locations/{id}` |
| Search | `GET /search?q=&top_k=&mode=vector` or `hybrid` |
| Live data | `GET /geocode`, `/geocode/reverse`, `/weather/current`, `/weather/hourly`, `/air-quality/current`, `/air-quality/hourly` |
| Admin | `GET/POST /admin/documents`; `DELETE /admin/documents/{id}` (admin role) |

---

## Project structure

```
backend/
  app/api/        routes: auth, chats (SSE), locations, search, weather, admin
  app/core/       settings, password hashing + JWT, rate limiter
  app/db/         engine and session dependency
  app/models/     SQLAlchemy models (users, chats, messages, places, documents, chunks)
  app/services/   embeddings, retriever (hybrid), ingestion, LLM (+ demo mode), Open-Meteo clients
  alembic/        migrations
  scripts/        ingest, make_admin, eval_retrieval
  eval/           labelled questions for the retrieval evaluation
  tests/          pytest suite
frontend/
  src/app/        landing, (auth) sign in/up, (app) chat, dashboard, admin
  src/components/ chat, dashboard, landing sections, motion helpers
  src/lib/        API client (token refresh, SSE), auth + workspace state, weather logic (+ tests)
  DESIGN.md       palette, type and measured contrast
data/             the knowledge base (7 .txt documents)
docs/screenshots/ images used in this README
docs/diagrams/    architecture, pipeline and data-model diagrams (SVG + PNG)
DEPLOYMENT.md     step-by-step Vercel + Render + Neon guide
```

---

## Testing and evaluation

```bash
# Backend (from backend/, venv active). DB tests use a separate database:
psql -d postgres -c "CREATE DATABASE climate_test OWNER climate;"
psql -d climate_test -c "CREATE EXTENSION vector;"
pytest                                   # 135 tests; set TEST_DATABASE_URL if your port or credentials differ

# Retrieval evaluation (needs the ingested database)
python -m scripts.eval_retrieval --mode vector
python -m scripts.eval_retrieval --mode hybrid --misses

# Frontend (from frontend/)
npm test                                 # 9 unit tests
npm run lint && npx tsc --noEmit && npm run build
```

Tests that need a database skip themselves if none is available. External services (Gemini, Open-Meteo) are mocked.

**Retrieval evaluation results** (33 labelled questions, `backend/eval/retrieval_eval.json`)

| Mode | hit-rate@1 | hit-rate@3 | hit-rate@5 | MRR |
|---|---|---|---|---|
| Vector only | 69.7% | 90.9% | 97.0% | 0.818 |
| Hybrid (keyword weight 0.5) | 75.8% | 93.9% | 97.0% | 0.851 |

---

## Design decisions (and why)

- **pgvector instead of a separate vector database.** One Postgres holds relational data and embeddings: one thing to deploy and back up.
- **fastembed instead of sentence-transformers.** Same model and dimensions without PyTorch: a small image and fast cold start on a free tier.
- **Hybrid search with weighted rank fusion.** Cosine similarity and text rank are on different scales, so only ranks are combined. Postgres ranking has no inverse-document-frequency term, so keyword hits are down-weighted.
- **Strict grounding plus a similarity threshold.** Trades breadth for trust, and saves model calls on off-topic questions.
- **Same-origin API via Next.js rewrites.** Auth cookies stay first-party; no CORS or `SameSite=None` complexity.
- **httpOnly cookie sessions, not localStorage tokens.** Scripts cannot read them.
- **Google ID-token verification in the backend.** One session system for both sign-in methods; an existing account with the same verified email is linked, not duplicated.
- **Server-sent events over WebSockets.** Answers flow one way; SSE is simpler and proxy-friendly.
- **Hand-rolled in-memory rate limiter.** Small and easy to test; exact for one instance (swap the store for Redis to scale).
- **Offline demo mode.** `LLM_PROVIDER=mock` lets anyone run the full flow with no key.

---

## Security and privacy

- **Passwords:** only an argon2id hash is stored. Logging in with an unknown email does equal work and returns the same message as a wrong password.
- **Sessions:** httpOnly cookies: a 30-minute access token and a 14-day refresh token scoped to the refresh endpoint. A refresh token cannot be used as an access token.
- **Google sign-in:** signature, audience and expiry are verified, and the email must be verified.
- **Rate limits:** login 8 per minute per account and 30 per minute per IP; chat 12 per minute and 150 per day per user.
- **Isolation:** every chat and saved place belongs to one account; other users' items return "not found".
- **What leaves your server:** your question and the retrieved passages go to Gemini (unless in demo mode). For the dashboard, your browser asks Open-Meteo for weather directly (so Open-Meteo sees your own IP address and a position rounded to about 1 km), with the server as a backup; the server also asks Open-Meteo for the chat's live readings and a free reverse-geocoding service (BigDataCloud) to name a place, in both cases using rounded coordinates. The browser's location is cached in that browser and stored on the server only if you save a place. No analytics or ad trackers.

---

## Limitations

- The library is small (7 documents, 62 passages), so coverage is narrow by design; uncovered topics are declined.
- The retrieval test set is small and written by the author. Treat the percentages as indicative.
- Air-quality bands follow WHO guideline values and are illustrative; check your local authority for official AQI. Health tips are general guidance, not medical advice.
- The rate limiter is per process, so it is exact only for a single instance.
- Uploads accept plain text and Markdown only (no PDF parsing).
- On free hosting, the first request after a quiet period can take about a minute.
- Open-Meteo's free tier limits requests per IP address. Shared cloud servers can hit that limit (HTTP 429), so the dashboard fetches weather from each visitor's browser, and the server caches results, rounds coordinates and serves a recent reading if a refresh fails. The chat's live readings still come from the server and can be briefly unavailable if Open-Meteo is refusing it.
- Tested on macOS; Linux and Windows (WSL) instructions are untested.

---

## Deployment

[`DEPLOYMENT.md`](DEPLOYMENT.md) is a step-by-step guide for Vercel (frontend), Render (backend) and Neon
(PostgreSQL with pgvector), with the exact environment variables, post-deploy checks and the known risks.

## Roadmap

1. Dockerfile and GitHub Actions CI.
2. A larger knowledge base and evaluation set; PDF uploads.
3. Frontend component and end-to-end tests.

## Data sources

Live weather, air quality and geocoding from [Open-Meteo](https://open-meteo.com/). Place names for coordinates from
[BigDataCloud](https://www.bigdatacloud.com/)'s free reverse-geocoding client endpoint.
