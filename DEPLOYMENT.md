# Revexa Deployment Guide

Recommended free setup:

- **Frontend:** Vercel (static HTML/CSS/JS in `frontend/`)
- **Backend:** Render Web Service (FastAPI in `backend/`) — Railway works the same way
- **Database:** SQLite file (see persistence warning below)

Deploy **backend first**, then frontend, then come back and set the backend's
`FRONTEND_URL` + OAuth callbacks. The order matters because each side needs
the other's URL.

The browser must **never navigate to the Render hostname directly** (Chrome
Safe Browsing flags `new-revexa.onrender.com` with a "Dangerous site"
interstitial). Instead `frontend/vercel.json` rewrites `/api/:path*` to
`https://new-revexa.onrender.com/api/:path*` and the frontend uses an empty
(same-origin) API base URL in production, so every fetch, OAuth login
redirect, callback, and cookie stays on the Vercel domain:

```
Browser ──> Vercel https://new-revexa.vercel.app
              ├─ static frontend (frontend/)
              └─ /api/:path* rewrite ──> Render (FastAPI)
                                            ├─ GitHub API
                                            ├─ Gemini / Groq
                                            └─ SQLite (users/sessions/tokens)
```

Because the API is same-origin from the browser's perspective, the session
and OAuth state cookies are first-party cookies on the Vercel domain and
`SameSite=Lax` is correct (Lax cookies are sent on same-origin `fetch()` and
on the top-level GET redirect back from Google/GitHub).

---

## 0. Before you start

1. Push the latest code to GitHub (`Gurkirat19/new_revexa`). Never commit
   `backend/.env`, API keys, OAuth secrets, or the `.db` file.
2. Generate the token encryption key (used to encrypt stored GitHub tokens):

   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   Save it in a password manager. **If you change it later, previously
   encrypted GitHub tokens become unreadable** and users must reconnect GitHub.
3. Get AI keys: Gemini (Google AI Studio) and/or Groq console. At least one
   is required; both enables fallback/compare.

## 1. Deploy backend on Render

1. Render Dashboard → **New → Web Service** → connect the `new_revexa` repo.
   (A `render.yaml` is included in the repo root, so Render can also create
   the service from Blueprint: **New → Blueprint**.)
2. Settings:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance type:** Free
   - Keep **1 instance / 1 worker** (rate limiting is in-process).
3. Add environment variables (Render → service → Environment). No secrets in
   git — set every value here:

   | Variable | Value |
   |---|---|
   | `APP_ENV` | `production` |
   | `FRONTEND_URL` | `https://new-revexa.vercel.app` (exact Vercel origin, no trailing slash) |
   | `COOKIE_SECURE` | `true` (required in production; cookies are first-party on the Vercel domain via the `/api` proxy, `SameSite=Lax`) |
   | `COOKIE_SAMESITE` | `lax` (default; only use `none` for a direct cross-site backend without the proxy) |
   | `TOKEN_ENCRYPTION_KEY` | the Fernet key from step 0 |
   | `AUTH_DB_PATH` | `./code_intelligence.db` (or `/var/data/revexa.db` if you add a persistent disk — paid) |
   | `GEMINI_API_KEY` | your Gemini key |
   | `GROQ_API_KEY` | your Groq key |
   | `AI_FALLBACK_ENABLED` | `true` |
   | `GEMINI_MODEL` | `gemini-3.8-flash` (optional) |
   | `GROQ_REVIEW_MODEL` | `openai/gpt-oss-120b` (optional) |
   | `GITHUB_OAUTH_CLIENT_ID` | from GitHub OAuth App (step 4) |
   | `GITHUB_OAUTH_CLIENT_SECRET` | from GitHub OAuth App |
   | `GITHUB_CALLBACK_URL` | `https://new-revexa.vercel.app/api/auth/github/callback` (Vercel domain — proxied to Render) |
   | `GITHUB_OAUTH_SCOPES` | `read:user user:email repo` |
   | `GOOGLE_CLIENT_ID` | from Google Cloud Console (step 4) |
   | `GOOGLE_CLIENT_SECRET` | from Google Cloud Console |
   | `GOOGLE_CALLBACK_URL` | `https://new-revexa.vercel.app/api/auth/google/callback` (Vercel domain — proxied to Render) |

4. Deploy and confirm the Render deploy is live in the dashboard. Do not
   send users to the Render URL; after the frontend is deployed (step 2),
   verify through the proxy instead:
   `https://new-revexa.vercel.app/api/auth/me` should return JSON.

**Railway alternative:** New Project → Deploy from GitHub repo → set Root
Directory `backend`, start command as above, add the same variables.
Railway injects `$PORT` automatically.

## 2. Deploy frontend on Vercel

1. Do **not** point the frontend at the Render URL. Production
   `configuredProductionUrl` in `frontend/api-config.js` stays `""`
   (same-origin) and `frontend/vercel.json` contains the rewrite
   `/api/:path*` → `https://new-revexa.onrender.com/api/:path*`.
   If the Render service is ever renamed, update only that rewrite
   destination.
2. Vercel Dashboard → **Add New → Project** → import `new_revexa`.
3. Settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Other
   - **Build Command:** *(leave empty — static site)*
   - **Output Directory:** `.`
   (`frontend/vercel.json` is included with these defaults.)
4. Deploy. Production frontend URL: `https://new-revexa.vercel.app`.

Render static-site alternative: New → Static Site, root `frontend`,
publish directory `.`, no build command.

## 3. Connect the two (CORS + cookies)

1. In Render, set:
   - `FRONTEND_URL=https://new-revexa.vercel.app` (exact origin, no trailing
     slash, no path). This is the only origin trusted by the CSRF origin
     guard and credentialed CORS in production — a mismatch blocks every
     authenticated mutation with `403 Untrusted request origin`. (Same-origin
     requests through the proxy don't need CORS, but the origin guard still
     checks the `Origin` header, which Vercel forwards unchanged.)
   - `CORS_ORIGINS=https://new-revexa.vercel.app` if that variable exists in
     your Render service (keep it identical to `FRONTEND_URL`).
   - `GITHUB_CALLBACK_URL=https://new-revexa.vercel.app/api/auth/github/callback`
   - `GOOGLE_CALLBACK_URL=https://new-revexa.vercel.app/api/auth/google/callback`
2. Confirm `COOKIE_SECURE=true` and `COOKIE_SAMESITE=lax`. Cookies are set
   through the proxy, so the browser stores them for `new-revexa.vercel.app`
   (host-only, `Path=/`, HttpOnly) and sends them on `/api/*` requests and
   on the OAuth callbacks. `SameSite=None` is no longer needed and should
   not be used.
3. Redeploy/restart the backend after changing env vars, and redeploy the
   frontend so the `vercel.json` rewrite and same-origin `api-config.js`
   go live. Order matters for OAuth: update the provider consoles (step 4)
   and the Render callback variables together, otherwise login fails with a
   redirect URI mismatch.

## 4. OAuth callback updates

Callbacks point at the **Vercel domain**, which proxies `/api/*` to the
backend — users are never sent to the Render hostname. They must match
exactly (scheme + host + path) in the provider console and in Render env.

**GitHub** (Settings → Developer settings → OAuth Apps → your app):
- Homepage URL: `https://new-revexa.vercel.app`
- Authorization callback URL:
  `https://new-revexa.vercel.app/api/auth/github/callback`

**Google** (Cloud Console → APIs & Services → Credentials → OAuth client):
- Authorized JavaScript origins: `https://new-revexa.vercel.app`
- Authorized redirect URI:
  `https://new-revexa.vercel.app/api/auth/google/callback`

Keep the localhost callbacks too if you still run locally — Google allows
multiple redirect URIs; GitHub allows one callback per OAuth App, so create a
second GitHub OAuth App for production if needed.

## 5. Verify checklist

- [ ] `GET https://new-revexa.vercel.app/api/auth/me` returns JSON through the proxy (no navigation to onrender.com, no "Dangerous site" warning)
- [ ] Frontend loads on Vercel with no console CORS errors; network tab shows only `new-revexa.vercel.app` requests
- [ ] Register with email/password → stays signed in after refresh
- [ ] Continue with Google → lands back signed in (same-email account links)
- [ ] Connect GitHub → repositories list loads
- [ ] Public-repo analysis returns a structured answer (not raw markdown)
- [ ] PR review returns verdict + findings
- [ ] Sessions / Activity / Analytics update after an analysis
- [ ] Sign out → protected pages require login again
- [ ] Wrong-origin check: API rejects requests from other websites

## 6. Free-tier limits & warnings

- **Render free:** service sleeps after ~15 min idle; first request then
  takes ~30–60s to wake. Limited monthly hours/bandwidth. Fine for demo/
  portfolio, not for real users.
- **⚠️ SQLite persistence:** on Render free (and Railway without a volume)
  the filesystem is **ephemeral** — every redeploy/restart wipes
  `code_intelligence.db`: user accounts, sessions, and encrypted GitHub
  tokens are lost. Options: Render persistent disk (paid, set
  `AUTH_DB_PATH=/var/data/revexa.db`), Railway volume, or migrate to
  Postgres (Neon/Supabase free tier) before real users.
- **Vercel free (Hobby):** static hosting is fine; non-commercial use.
- **AI keys:** Gemini/Groq free quotas are rate-limited; heavy use returns
  provider errors. Keys live only in Render env vars, never in frontend code.
- **Single worker:** in-process rate limiting and SQLite mean 1 instance.
  Scale-out needs Redis + Postgres first (see `UPGRADE_SUGGESTIONS.md`).
- Workspace history (Sessions/Activity) is browser localStorage — per
  browser/device, cleared if the user clears site data.

## Local run (for reference)

```bash
# Backend
cd backend
pip install -r requirements.txt
cp .env.example .env   # fill in your keys; FRONTEND_URL=http://127.0.0.1:5500
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
python -m http.server 5500
# open http://127.0.0.1:5500
```
