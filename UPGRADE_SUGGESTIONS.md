# Revexa — Analysis Result Page & Upgrade Suggestions

## 1. What the result page does now

One glance answers three questions, in order:

1. **Should I merge?** — verdict banner (Do not merge yet / Request changes /
   Merge with comments / Ready to merge) + why, next to the rule-based
   change-risk score and its reasons.
2. **What must I fix?** — findings grouped Critical → High → Medium → Low.
   Each finding shows severity, category, `file:line` (links to the PR files
   tab), what it means in plain words, and how to fix it.
3. **What changed, and how was this produced?** — PR summary, files-changed
   table (+/− bars), recommended next steps, and a 4-step "How this review
   works" pipeline (Fetch → Score risk → AI review → Verdict).

States covered: loading (existing reviewing animation with stages + timer),
empty (before first review), clean (no findings — still says run tests),
error (what failed + checklist to fix), comparison (Gemini vs Groq, each with
its own verdict).

## 2. How to add / extend it in the project

Already wired in; this is the map for changing it safely.

### Routes & data flow

```
Browser (app.html #reviewsPage)
  └─ POST /api/review { pr_url, model }        backend/app/main.py: review_pr()
       ├─ parse_pr_url + require_repository_access   (auth, repo permission)
       ├─ get_pr / get_pr_files                      (GitHub API, paginated)
       ├─ parse_pr_files                             (drop lockfiles, node_modules…)
       ├─ calculate_risk(files)                      backend/app/agent/risk.py
       ├─ review_code(files, risk, model)            backend/app/ai/reviewer.py
       └─ build_verdict(risk, issues)                backend/app/agent/risk.py
  ← { pr, risk:{score,level,reasons}, verdict:{key,label,why,counts},
      review:{summary,overall_assessment,issues[],recommendations[]},
      files:[{filename,status,additions,deletions,patch}] }
  └─ renderPrReview(data, prUrl)                     frontend/app.js (thin)
       └─ RevexaResult.renderPrReviewHTML(data,url)  frontend/review-result.js
```

### Components (all in `frontend/review-result.js`, pure functions)

| Function | Renders |
|---|---|
| `verdictBanner(data, review)` | Merge verdict + risk score bar + risk reasons |
| `kpiStrip(data, review, counts)` | Files / lines / findings / blockers |
| `findingsSection(review, prUrl)` | Severity groups + finding cards (meaning + fix) |
| `filesSection(data)` | Files-changed table with +/− size bars |
| `howItWorks()` | 4-step pipeline explanation |
| `verdictFor(risk, issues)` | Client mirror of backend `build_verdict()` (fallback for old responses / comparison) |

Rules that keep it understandable:

- **Verdict logic lives in one place per side** (`build_verdict` /
  `verdictFor`) and must stay in sync — both are unit-tested.
- Renderer is pure (data in, HTML string out, everything escaped), so the
  preview page (`workspace/revexa-preview/result.html`) and the app render
  identical markup from the same code. No build step.
- Styles are the `.rv-*` block at the end of `frontend/style.css`, using the
  existing flat design tokens. Severity color is the only color that carries
  meaning; no gradients/glass/decoration.
- To add a field (e.g. confidence): extend the API response, add one
  component function, add its CSS, add a sample to the preview, add a test.

## 3. Suggested upgrades, prioritized

Effort: S = hours, M = 1–3 days, L = 1–2 weeks. Impact = user value.

### P0 — makes the result trustworthy

| Upgrade | Why | Effort | Impact |
|---|---|---|---|
| Inline PR comments on GitHub (post findings as review comments on the exact line) | Result lives where developers already work; no copy-paste | M | High |
| Finding confidence + "verify" state (confirm/dismiss per finding, stored) | AI findings need human triage; dismissals become eval data | M | High |
| Evaluation set: 30–50 past PRs with known issues, precision/recall per provider | Know if Gemini or Groq is actually better; catch regressions | M | High |
| Cache review by PR head SHA | Re-opening the same PR should not re-pay AI cost or change the verdict | S | Medium |

### P1 — makes it a product

| Upgrade | Why | Effort | Impact |
|---|---|---|---|
| GitHub App instead of OAuth `repo` scope | Fine-grained per-repo permissions; installable by teams; webhooks included | L | High |
| Webhook auto-review on PR opened/updated | Zero-click reviews; result page becomes a history/audit view | M | High |
| Persist reviews server-side (per user/repo) + shareable result link | Today history is localStorage only; teams need links | M | Medium |
| Diff-aware line anchoring (validate `file:line` against the patch, drop hallucinated lines) | A finding pointing at a wrong line destroys trust | S | High |
| Cost/latency display per review (tokens, seconds, provider) | Transparency; helps choose provider | S | Low |

### P2 — depth

| Upgrade | Why | Effort | Impact |
|---|---|---|---|
| Static checks before AI (ruff/eslint/bandit on changed files, merged into findings) | Deterministic findings AI often misses; cheaper | M | Medium |
| Repo-context retrieval (embed codebase, give reviewer callers/callees of changed code) | Catches breakage outside the diff — the biggest review blind spot | L | High |
| Suggested patch / one-click fix commit for low-risk findings | Closes the loop from finding to fix | L | Medium |
| Team rules file (`.revexa.yml`: severity thresholds, ignored paths, custom checks) | Every team merges differently | M | Medium |
| Postgres + Redis (replace SQLite / in-process rate limits) | Needed before multi-worker deployment | M | Medium |

### Explicitly not now

- More AI providers — evaluate the current two first (P0 eval set).
- Fancy result-page animation — the page's job is a decision in 5 seconds;
  the reviewing/loading state is where motion belongs.
- Auto-merge on "Ready" verdict — keep a human as the merger.

## 4. Verification

- Backend: `pytest` — 44 passed (38 existing + 6 verdict/risk tests in
  `backend/tests/test_risk_verdict.py`).
- Frontend renderer: Node check — verdict mapping, escaping, file:line,
  meaning/fix/pipeline present in output.
- Preview: `workspace/revexa-preview/result.html` — blockers, clean, error
  and empty states with sample data. No real-browser screenshot (same
  limitation as before); layout uses the approved flat system and collapses
  to one column under 900px.
