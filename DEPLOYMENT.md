# Revexa Deployment Guide

Recommended free setup:

- **Frontend:** Vercel (static HTML/CSS/JS in `frontend/`)
- **Backend:** Render Web Service (FastAPI in `backend/`) — Railway works the same way
- **Database:** SQLite file (see persistence warning below)

Deploy **backend first**, then frontend, then come back and set the backend's
`FRONTEND_URL` + OAuth callbacks. The order matters because each side needs
the other's URL.

```
Browser ──> Vercel (frontend) ──fetch + cookies──> Render (FastAPI)
                                                      ├─ GitHub API
                                                      ├─ Gemini / Groq
                                                      └─ SQLite (users/sessions/tokens)
```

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
   | `FRONTEND_URL` | your Vercel URL, e.g. `https://revexa.vercel.app` (no trailing slash) — set a placeholder now, fix in step 3 |
   | `COOKIE_SECURE` | `true` (required: frontend and backend are different sites, session cookie must be `SameSite=None; Secure`) |
   | `TOKEN_ENCRYPTION_KEY` | the Fernet key from step 0 |
   | `AUTH_DB_PATH` | `./code_intelligence.db` (or `/var/data/revexa.db` if you add a persistent disk — paid) |
   | `GEMINI_API_KEY` | your Gemini key |
   | `GROQ_API_KEY` | your Groq key |
   | `AI_FALLBACK_ENABLED` | `true` |
   | `GEMINI_MODEL` | `gemini-3.8-flash` (optional) |
   | `GROQ_REVIEW_MODEL` | `openai/gpt-oss-120b` (optional) |
   | `GITHUB_OAUTH_CLIENT_ID` | from GitHub OAuth App (step 4) |
   | `GITHUB_OAUTH_CLIENT_SECRET` | from GitHub OAuth App |
   | `GITHUB_CALLBACK_URL` | `https://<your-backend>.onrender.com/api/auth/github/callback` |
   | `GITHUB_OAUTH_SCOPES` | `read:user user:email repo` |
   | `GOOGLE_CLIENT_ID` | from Google Cloud Console (step 4) |
   | `GOOGLE_CLIENT_SECRET` | from Google Cloud Console |
   | `GOOGLE_CALLBACK_URL` | `https://<your-backend>.onrender.com/api/auth/google/callback` |

4. Deploy, then open `https://<your-backend>.onrender.com/` — you should see
   `{"message":"PR Review Agent backend is running"}`.

**Railway alternative:** New Project → Deploy from GitHub repo → set Root
Directory `backend`, start command as above, add the same variables.
Railway injects `$PORT` automatically.

## 2. Deploy frontend on Vercel

1. First point the frontend at your backend: edit `frontend/api-config.js`
   and set `configuredProductionUrl` to your Render URL
   (`https://<your-backend>.onrender.com`), commit, push.
2. Vercel Dashboard → **Add New → Project** → import `new_revexa`.
3. Settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Other
   - **Build Command:** *(leave empty — static site)*
   - **Output Directory:** `.`
   (`frontend/vercel.json` is included with these defaults.)
4. Deploy and note your frontend URL, e.g. `https://revexa.vercel.app`.

Render static-site alternative: New → Static Site, root `frontend`,
publish directory `.`, no build command.

## 3. Connect the two (CORS + cookies)

1. In Render, set `FRONTEND_URL` to the exact Vercel origin
   (`https://revexa.vercel.app`, no trailing slash, no path).
   This is the **only** origin trusted for credentialed CORS in production —
   a mismatch = every API call blocked by the browser.
2. Confirm `COOKIE_SECURE=true`. Without it the session cookie won't be sent
   cross-site and login will appear to "not stick".
3. Redeploy/restart the backend after changing env vars.

## 4. OAuth callback updates

Callbacks point at the **backend**, not the frontend. They must match
exactly (scheme + host + path), in both the provider console and Render env.

**GitHub** (Settings → Developer settings → OAuth Apps → your app):
- Homepage URL: `https://revexa.vercel.app`
- Authorization callback URL:
  `https://<your-backend>.onrender.com/api/auth/github/callback`

**Google** (Cloud Console → APIs & Services → Credentials → OAuth client):
- Authorized JavaScript origins: `https://revexa.vercel.app`
- Authorized redirect URI:
  `https://<your-backend>.onrender.com/api/auth/google/callback`

Keep the localhost callbacks too if you still run locally — Google allows
multiple redirect URIs; GitHub allows one callback per OAuth App, so create a
second GitHub OAuth App for production if needed.

## 5. Verify checklist

- [ ] `GET https://<backend>.onrender.com/` returns the running message
- [ ] Frontend loads on Vercel with no console CORS errors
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
