# Revexa — UI revamp + bug/security scan (2026-12-18, local only)

Nothing was pushed or deployed. All changes are in the local working tree.

## Design direction
Dark premium "code review chamber": deep ink `#04060c`, electric cyan `#38e1ff`,
violet `#8b7cff`, amber severity accents, engineering-grid backdrop. Distinct
from the other projects; no white background, no card-grid page structure.

- **Landing (`index.html` + `landing.css`)**: hero review window is now a
  preserve-3d slab (pointer tilt via new `frontend/motion.js`, pointer-tracked
  sheen, animated scan sweep), with a tilted diff plane behind it, two orbiting
  finding rings, findings/agent-note/floating chips on separate Z layers.
  Features became ruled ledger rows with a gradient edge bar; workflow became a
  pipeline rail with numbered nodes; proof strip is a mono ticker rail; CTA has
  a perspective grid floor.
- **Auth (`auth.html` + `auth.css`)**: story diff card tilts in 3D with scan
  sweep and a raised amber finding; sign-in slab has a gradient edge, glass
  depth, focus glows, sliding mode switch, shine-sweep submit.
- **Workspace (`app.html` + `style.css`)**: enterprise console — gradient-edge
  sidebar rail with active indicator bar, sticky glass topbar, tilted welcome
  slab with orbit rings, metrics as a ruled strip (not stat cards), gradient-
  hairline panels, scan sweep over the code preview, pipeline analysis steps,
  severity-railed review issues, custom scrollbar.
- Motion safeguards: tilt/reveals disabled for `prefers-reduced-motion` and
  coarse pointers; reveals are armed by JS only, so content still shows with
  JS disabled. All existing element IDs, `data-page` hooks and classes the JS
  depends on were preserved (verified against git HEAD: none removed).

## Bugs found and fixed
1. **Production GitHub sign-in broken from landing** — `index.html` read
   `window.REVEXA_API_BASE_URL` but never loaded `api-config.js`, so it fell
   back to `127.0.0.1:8000`. Now loads it (auth/app already did).
2. **Production session cookie never sent cross-site** — Vercel frontend +
   Render backend is cross-site; `SameSite=Lax` cookies are not sent on
   `fetch()`, so login appeared to silently fail. Session cookie now defaults
   to `SameSite=None; Secure` when `COOKIE_SECURE=true` (Lax locally),
   overridable via `COOKIE_SAMESITE`; delete-cookie flags made consistent.
3. **Agent could read arbitrary files/repos (prompt-injection hole)** —
   `read_repository_file` tool accepted any path, including `.env` or
   `../` traversal toward other repositories with the user's token. It now
   only reads paths from the discovered-file allowlist for that repository.
4. **GitHub URL/path traversal** — owner/repo/path/branch were interpolated
   into API URLs unvalidated (`..`, `%2e%2e`, userinfo, ports, non-http
   schemes). Now strictly validated and percent-quoted per segment; file
   reads capped at 512 KB and decode tolerantly; code-search qualifier
   injection (`repo:` etc.) neutralised.
5. **PR review silently partial** — `get_pr_files` used GitHub's default
   30-file page. Now paginates (100/page, up to 1000 files).
6. **Discovery/search blow-ups** — ignored directories only applied at repo
   root (nested `node_modules/` flooded analysis); credential files
   (`credentials.json`, `id_rsa`, service-account JSON, `.aws/`, `.ssh/`)
   could be sent to the AI provider; search downloaded every discovered file.
   All fixed/bounded (≤200 files, ≤256 KB each).
7. **Dead duplicate files** — `frontend/app1.js` and `frontend/style1.css`
   were unreferenced stale copies (old hardcoded localhost API). Removed
   (restorable from git).
8. **Frontend robustness** — non-JSON error responses crashed
   `response.json()`; FastAPI 422 `detail` arrays rendered as
   `[object Object]`; compare-mode reviews recorded 0 findings in history;
   avatar `src` accepted non-HTTPS URLs; repo URL not validated client-side;
   question/answer `console.log`s removed; missing form labels added
   (`repoUrl`, `aiModel`, `repositoryQuestion`); emoji icon replaced.
9. **Backend hardening** — `model` field constrained to
   `gemini|groq|compare` (chat: `gemini|groq`); CORS methods/headers
   tightened and the localhost origin trusted only outside production;
   provider error internals no longer leaked to clients; PR URL no longer
   logged; login timing equalised for unknown emails; stored PBKDF2 round
   count capped (tampered-DB CPU DoS); owner/repo quoted in the
   repository-access check.
10. `.env` is git-ignored and no `.env`/key/db files are tracked (only
    `.env.example`, placeholders). No secret values were read or printed.

## Remaining risks / not fixed (need owner decision or live credentials)
- GitHub OAuth still requests broad `repo` scope; migrate to a GitHub App
  with fine-grained read permissions (already noted in `SECURITY_AUDIT.md`).
- No synchronizer CSRF token; Origin checks + SameSite are the current guard.
- In-process rate limiting is single-worker only, and behind a proxy all
  clients may share one bucket; use Redis/gateway limits in production.
- Repository code is sent to the selected AI provider — document retention/
  consent. Live OAuth/AI/private-repo flows were **not** tested (no
  credentials used).
- Dependencies are unpinned ranges in `requirements.txt`; add a lockfile +
  `pip-audit` in CI. `pip-audit` was not run here.
- Workspace page itself is reachable signed-out (APIs reject unauthenticated
  calls and history is browser-local). Add a redirect-to-sign-in guard if
  that is the intended product behaviour.
- **Screenshots not captured**: no usable headless browser in this
  environment (bundled Chromium refuses standalone launch; downloading one
  needed an approval that timed out). Layout was verified statically
  (IDs/hooks preserved, CSS balanced, no new fixed min-widths, mobile
  breakpoints added) but **not visually**. Preview locally (below) and check
  desktop + a narrow mobile width before pushing.

## Verification (actual results)
- Backend tests: **36 passed** (16 pre-existing + 20 new regression tests in
  `backend/tests/test_hardening_2026_12_18.py`), run in a local venv at
  `backend/.venv` (git-ignored; nothing installed system-wide).
- Smoke test (temp DB): health 200, register 200 + HttpOnly session cookie,
  `/api/auth/me` true, bad model 422, unlinked review 403, cross-origin
  mutation 403, logout 200, session cleared.
- `node --check` passes for `app.js`, `auth.js`, `api-config.js`, `motion.js`.
- HTML parses; no IDs or `data-*` hooks removed vs HEAD.

## Run locally
```bash
# frontend (static)
cd frontend && python3 -m http.server 5500
# open http://127.0.0.1:5500/index.html  (also auth.html, app.html)

# backend
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # fill in your own values
PYTHONPATH=. .venv/bin/uvicorn app.main:app --reload --port 8000

# tests
cd backend && PYTHONPATH=. .venv/bin/python -m pytest -q tests
```

## Redesign pass 2 (evening, user feedback: "still looks AI-generated")
- Rewrote style.css / landing.css / auth.css from scratch as one product
  system: neutral near-black (#0b0c0e), hairline borders, flat panels,
  system sans + mono labels, single green accent, severity colors only
  where meaningful. Zero gradients, glass, glow, orbs, floating chips,
  tilt, particles or ambient canvas (scripts removed, not just hidden).
- Landing: left-aligned type, flat product window (sidebar + metrics
  strip + finding rows), features as ruled table rows, numbered steps.
- Workspace: dense sidebar console, stats as one bordered strip,
  finding rows with severity rails.
- PR reviewing state animated: 4 pipeline stages (Fetching PR ->
  Analyzing files -> AI review -> Compiling findings), scanning diff
  line highlight, checking chips (security/logic/error handling/tests),
  live elapsed timer. Stage timing indicative; final stage holds until
  response arrives. Interval cleaned up on success/error. Reduced-motion
  respected; stages wrap 2x2 on mobile.
- Verified: node --check all frontend JS; backend 36 passed; only
  decorative canvas IDs removed (workspaceMotion, landingParticles).
- Preview: ~/workspace/revexa-preview/landing.html (landing + live
  reviewing animation). Not pushed/deployed.

## Auth/security audit 18 Dec (evening)
- Google login already existed (button+OAuth+ID-token verify); hardened: PKCE S256, nonce verification, state check, token-exchange network errors now redirect with friendly auth_error instead of 500/leak, verified-email required, no silent account linking by email.
- GitHub OAuth: PKCE S256 added, state cookie path fixed, code single-use errors handled, token Fernet-encrypted, account-conflict guard, disconnect keeps federated account.
- Session rotation on every login (old session deleted), HttpOnly cookie, SameSite=None+Secure cross-site prod / Lax local, 7-day expiry, hashed session tokens.
- Login brute-force: per-email lockout 5 fails/15min + existing per-IP rate limit (10/min auth, 20/min AI), dummy-hash timing equalisation.
- CSRF: Origin guard on cookie-authenticated mutations + credentialed CORS allowlist only; body cap 1MB; security headers/HSTS prod.
- Dependencies: upper bounds pinned in requirements.txt; pip-audit not installed offline, not run.
- Tests: 38 passed (36+2 new PKCE/lockout).
Remaining owner decisions: GitHub scope `repo` is broad (needed private repos; consider GitHub App fine-grained), no email verification/password reset/2FA, single-worker in-process rate limits (Redis for multi-worker), SQLite single-writer.
