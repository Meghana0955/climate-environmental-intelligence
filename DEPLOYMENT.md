# Deployment guide (Vercel + Render + Neon, all free tiers)

Do the steps in order. Website layouts change, so button names may differ slightly
from what is written here; the idea of each step stays the same. **If any service asks
for a credit card, stop and check before continuing.**

```
Browser ─► Vercel (Next.js)  ──/api/* rewrite──►  Render (FastAPI)  ──►  Neon (Postgres + pgvector)
                                                        ├─► Google Gemini
                                                        └─► Open-Meteo
```

Keep a private note (password manager, not the repo) for every secret you create.
**Never paste secrets into chat, commits or screenshots.**

---

## 0. Before you start

- [ ] Accounts (all free): GitHub, Neon, Render, Vercel, Google (for Gemini key + sign-in).
- [ ] Tools on your Mac: `git`, Python 3.12, Node 20+ (already installed).
- [ ] Decide a region close to your users. For India, pick **Singapore** on both Neon
      and Render so the database and API are near each other.

## 1. Put the code on GitHub

1. Create an empty **private or public** repository at https://github.com/new (no README).
2. In the project folder:
   ```bash
   cd ~/climate-environmental-intelligence
   git remote add origin https://github.com/<your-username>/<repo>.git
   git push -u origin main
   ```
3. Check on GitHub that **no `.env` file** is present (only `.env.example` files).

## 2. Database: Neon

1. Sign up at https://neon.com and create a project (Postgres 16 or 17, AWS **Singapore** if you are in India).
2. Open **Dashboard → Connection details**. Turn **off** "Connection pooling" so you get the
   **direct** connection string (simpler with this app at small scale).
3. Copy the string. It looks like `postgresql://user:pass@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`.
4. **Change the beginning** so the app uses the psycopg 3 driver:
   `postgresql://...` → `postgresql+psycopg://...` (keep `?sslmode=require`). This is your `DATABASE_URL`.
5. (Optional) Create the tables and load the knowledge base **from your Mac**. You can skip this: the Render start command in step 5 loads the library by itself the first time, when the database is empty.
   ```bash
   cd ~/climate-environmental-intelligence/backend
   source .venv/bin/activate
   export DATABASE_URL='postgresql+psycopg://...your Neon string...'
   alembic upgrade head          # creates the vector extension and all tables
   python -m scripts.ingest      # embeds data/*.txt into Neon (62 chunks)
   unset DATABASE_URL
   ```
6. Check: in Neon **SQL Editor** run `select count(*) from chunks;` → should be 62.

## 3. Gemini API key (AI answers)

1. Go to https://aistudio.google.com/app/apikey → **Create API key** (free tier).
2. The repo default model is `gemini-3.5-flash-lite`. To use another, set `GEMINI_MODEL` to a name that
   `python -m scripts.check_llm` lists for your key. Bigger Flash models can return "503 high demand" at busy times;
   the app falls back to `GEMINI_FALLBACK_MODEL` automatically.
3. Test the key locally before deploying: put it in `backend/.env` as `GEMINI_API_KEY=...` (never in source code),
   run `python -m scripts.check_llm` from `backend/`, then restart the backend and ask a question.
   A real answer (not the "switched off" notice) means it works.

## 4. Google sign-in (optional but recommended for the demo)

1. https://console.cloud.google.com → create a project.
2. **APIs & Services → OAuth consent screen**: user type **External**, fill app name and your email.
   Leave it in **Testing** and add your own Gmail under **Test users** (only listed users can sign in
   until you publish; publishing with just email/profile scopes does not need Google's review).
3. **APIs & Services → Credentials → Create credentials → OAuth client ID → Web application.**
   - **Authorized JavaScript origins:** `http://localhost:3100` now, and add your Vercel URL
     (`https://<project>.vercel.app`) after step 6.
   - **Authorized redirect URIs:** leave empty (the button uses the ID-token flow).
4. Copy the **Client ID** (ends in `.apps.googleusercontent.com`). It is not secret.
   You will use it in two places: Render (`GOOGLE_CLIENT_ID`) and Vercel (`NEXT_PUBLIC_GOOGLE_CLIENT_ID`).

## 5. Backend: Render

1. https://render.com → **New → Web Service** → connect your GitHub repo.
2. Settings:
   | Field | Value |
   |---|---|
   | Root Directory | `backend` |
   | Runtime | Python 3 |
   | Region | same area as Neon (Singapore) |
   | Instance type | **Free** |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `alembic upgrade head && python -m scripts.ingest --if-empty && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
   | Health Check Path | `/health` |
3. **Environment variables** (Environment tab):
   | Key | Value |
   |---|---|
   | `PYTHON_VERSION` | `3.12.10` |
   | `ENVIRONMENT` | `production` |
   | `DATABASE_URL` | the `postgresql+psycopg://...` string from step 2 |
   | `JWT_SECRET` | output of `openssl rand -hex 32` (run in Terminal) |
   | `COOKIE_SECURE` | `true` |
   | `CORS_ORIGINS` | `["https://<project>.vercel.app"]` (fill in after step 6) |
   | `GEMINI_API_KEY` | your Gemini key |
   | `GEMINI_MODEL` | `gemini-3.5-flash-lite`, or the model name you verified in step 3 |
   | `GOOGLE_CLIENT_ID` | the client ID from step 4 |
   | `TRUSTED_PROXY_HOPS` | `2` (see "Known risks" below) |
4. Deploy. When it is live, open `https://<service>.onrender.com/health` → `{"status":"ok",...}`.
   Also open `/docs` to see the API.

## 6. Frontend: Vercel

1. https://vercel.com → **Add New → Project** → import the same GitHub repo.
2. Settings:
   - **Root Directory:** `frontend`
   - **Framework preset:** Next.js (auto-detected)
3. **Environment variables** (set them *before* the first deploy: both are read at build time):
   | Key | Value |
   |---|---|
   | `BACKEND_URL` | `https://<service>.onrender.com` (no trailing slash) |
   | `NEXT_PUBLIC_GOOGLE_CLIENT_ID` | the client ID from step 4 |
4. Deploy. Note your URL (`https://<project>.vercel.app`).
5. Go back and finish the two loops:
   - Render → set `CORS_ORIGINS` to `["https://<project>.vercel.app"]` and let it redeploy.
   - Google Cloud → add `https://<project>.vercel.app` to **Authorized JavaScript origins**.
6. If you change `BACKEND_URL` later, **redeploy** Vercel (it is baked in at build time).

## 7. Make yourself admin

Register on the live site first, then from your Mac:
```bash
cd ~/climate-environmental-intelligence/backend && source .venv/bin/activate
DATABASE_URL='postgresql+psycopg://...Neon...' python -m scripts.make_admin you@example.com
```
Reload the site; a **Library** link appears.

## 8. Test the live site (in this order)

- [ ] Landing page loads, fonts look right.
- [ ] Register with email/password → lands in the app.
- [ ] Ask "How dangerous is PM2.5?" → text **streams in** and sources appear. If it appears all at
      once at the end, or hangs/times out, see "Known risks → streaming".
- [ ] Reload the page → chat history is still there. Sign out and in again.
- [ ] Live conditions: search a city, charts load; save it.
- [ ] Google sign-in works with a Test user account.
- [ ] Ask something unrelated ("best pizza recipe") → polite refusal, no AI call.
- [ ] Spam the login with a wrong password 9 times → 429 message.

## 9. Keep the free backend awake (optional)

Render's free service sleeps after ~15 minutes idle; the next visit waits ~30-60 s. For a demo
or interview, create a free monitor at https://uptimerobot.com (or https://cron-job.org) that
requests `https://<service>.onrender.com/health` every 10 minutes. Mention the cold start honestly
in your README.

---

## Known risks (things I could not test here)

1. **Streaming through Vercel's rewrite.** Chat answers rely on server-sent events passing through
   the `/api/*` rewrite. It works locally, but I have not verified it on Vercel. Test it first.
   *Fallback if it buffers or times out:* call the Render URL directly from the browser, which needs
   CORS credentials and cookies with `SameSite=None; Secure`. Tell me and I will make that change.
2. **Memory on Render free (512 MB).** The API loads an ONNX embedding model plus pandas. It should
   fit but may be tight; if the service restarts with "out of memory", the options are lazy-loading
   pandas, a smaller instance upgrade, or another host.
3. **First question after a restart is slow.** The embedding model (~90 MB) is downloaded the first
   time it is used because Render's disk is not kept between restarts. Recommended code change:
   load the model at startup (and cache it in the build). Not done yet.
4. **`TRUSTED_PROXY_HOPS`.** Behind Vercel then Render, the app must read the real visitor IP from
   `X-Forwarded-For`. `2` is my best estimate (visitor IP, then Vercel's). With `0`, every visitor shares
   one IP, so the per-IP limits (10 sign-ups per hour, 30 logins per minute) would apply to *everyone
   combined*. After deploying, check that two different people/networks can both register.
5. **Gemini model name and free quota** can change; verify the model name and expect rate limits.
6. **Neon free compute pauses when idle**; the first query after a pause adds about a second.
7. **No CI, no Docker, no tests on the frontend yet.** None of these are needed to deploy.

## If something breaks

| Symptom | Likely cause |
|---|---|
| Vercel build fails on `rewrites` | `BACKEND_URL` missing or has a typo/trailing slash |
| Every `/api` call returns 500/502 | Render service asleep or crashed: open its **Logs** tab |
| "password authentication failed" / SSL error | `DATABASE_URL` missing `+psycopg` or `?sslmode=require` |
| `extension "vector" is not available` | Not on Neon, or migration run against the wrong database |
| Login works but you are logged out on reload | `COOKIE_SECURE` not `true`, or you are using the `onrender.com` URL directly instead of the Vercel URL |
| Google button missing | `NEXT_PUBLIC_GOOGLE_CLIENT_ID` not set at build time: set it, then redeploy Vercel |
| Google says "origin not allowed" | Vercel URL missing from Authorized JavaScript origins |
| Every answer says "I couldn't find anything relevant" | The library is not loaded in the hosted database. Open `https://<service>.onrender.com/api/library/status`: `"passages": 0` means it is empty. Make sure the Start Command includes `python -m scripts.ingest --if-empty`, then redeploy (or run `python -m scripts.ingest` from your Mac against the Neon string). |
| Answers say AI is "switched off" | `GEMINI_API_KEY` not set on Render |
| Answers fail with a model error | `GEMINI_MODEL` is not a model your key can use |
