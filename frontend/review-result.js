/* Revexa analysis result renderer — pure functions, no DOM access.
   Used by app.js (workspace) and the standalone preview, so both render
   identical markup. Data shape = POST /api/review response:
   { pr, risk:{score,level,reasons}, verdict?, review, files[] } */
(function (root) {
  "use strict";

  const esc = (v) => String(v ?? "")
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#39;");

  const SEVERITIES = [
    { key: "critical", label: "Critical", meaning: "Likely breakage or a security hole. Fix before merging." },
    { key: "high", label: "High", meaning: "Serious bug or risk. Fix before merging." },
    { key: "medium", label: "Medium", meaning: "Real problem, not a blocker by itself. Fix or explicitly accept it." },
    { key: "low", label: "Low", meaning: "Minor issue or improvement. Safe to merge, fix when convenient." },
  ];

  const CATEGORY_MEANING = [
    [/secur|auth|permission|injection|xss|secret/i, "Security: this could let someone access or change data they should not."],
    [/logic|bug|correct|runtime|error|exception|null/i, "Correctness: the code may behave wrongly or crash in some case."],
    [/performance|slow|n\+1|memory/i, "Performance: this may make the app slower or use more resources."],
    [/test|coverage/i, "Testing: a change like this needs a test so it does not break later."],
    [/maintain|readab|style|naming|duplicat/i, "Maintainability: not a bug today, but harder for the next developer to change safely."],
  ];
  const meaningFor = (issue) => {
    const hit = CATEGORY_MEANING.find(([re]) => re.test(`${issue.category || ""} ${issue.message || ""}`));
    return hit ? hit[1] : "Revexa flagged this as worth a human look before merging.";
  };

  const severityKey = (value) => {
    const v = String(value || "low").toLowerCase();
    if (v.includes("critical")) return "critical";
    if (v.includes("high")) return "high";
    if (v.includes("medium") || v.includes("moderate")) return "medium";
    return "low";
  };

  /* Mirror of backend build_verdict() — used when the API response has no
     verdict yet (older backend / comparison results). */
  function verdictFor(risk, issues) {
    const counts = { critical: 0, high: 0, medium: 0, low: 0 };
    (issues || []).forEach((i) => { counts[severityKey(i.severity)] += 1; });
    const level = String(risk?.level || "LOW").toUpperCase();
    if (counts.critical || counts.high) return { key: "do_not_merge", label: "Do not merge yet", counts,
      why: `${counts.critical + counts.high} critical/high finding(s) must be fixed first.` };
    if (counts.medium || level === "HIGH") return { key: "request_changes", label: "Request changes", counts,
      why: counts.medium ? `${counts.medium} medium finding(s) to fix or accept explicitly.`
                         : "Change touches high-risk areas (auth, database, payments or CI)." };
    if (counts.low || level === "MEDIUM") return { key: "merge_with_comments", label: "Merge with comments", counts,
      why: "Only minor findings. Safe to merge; address comments when convenient." };
    return { key: "ready", label: "Ready to merge", counts,
      why: "No findings and low change risk. Still run your normal tests and CI." };
  }

  const verdictIcon = { do_not_merge: "✕", request_changes: "!", merge_with_comments: "✓", ready: "✓" };

  function verdictBanner(data, review) {
    const risk = data.risk || {};
    const verdict = data.verdict || verdictFor(risk, review.issues);
    const counts = verdict.counts || verdictFor(risk, review.issues).counts;
    const score = Number(risk.score || 0);
    const pct = Math.min(100, score * 10);
    const reasons = Array.isArray(risk.reasons) ? risk.reasons : [];
    const chips = SEVERITIES.filter((x) => counts[x.key])
      .map((x) => `<span class="rv-count-chip sev-${x.key}"><i></i>${counts[x.key]} ${x.label}</span>`).join("");
    return `
    <section class="rv-verdict is-${esc(verdict.key)} rv-reveal" aria-label="Merge verdict">
      <div class="rv-verdict-main">
        <span class="rv-verdict-icon" aria-hidden="true">${verdictIcon[verdict.key] || "✓"}</span>
        <div>
          <span class="eyebrow">VERDICT — SHOULD YOU MERGE?</span>
          <h3>${esc(verdict.label)}</h3>
          <p>${esc(verdict.why || "")}</p>
          ${chips ? `<div class="rv-count-chips">${chips}</div>` : `<div class="rv-count-chips"><span class="rv-count-chip sev-clean"><i></i>No findings</span></div>`}
        </div>
      </div>
      <div class="rv-risk" title="Rule-based score from changed files: large diffs, auth/database/payment/CI files add points">
        <div class="rv-risk-head"><span>CHANGE RISK</span><strong>${esc(risk.level || "LOW")}</strong></div>
        <div class="rv-risk-score"><strong data-count="${score}">0</strong><span>/ 10 pts</span></div>
        <div class="rv-risk-bar" role="img" aria-label="Risk score ${score} points, level ${esc(risk.level || "LOW")}"><i style="--pct:${pct}%"></i></div>
        <div class="rv-risk-scale"><span>Low</span><span>Medium</span><span>High</span></div>
        ${reasons.length ? `<ul>${reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`
                         : `<p class="rv-risk-none">No high-risk files or large diffs detected.</p>`}
      </div>
    </section>`;
  }

  function kpiStrip(data, review, counts) {
    const pr = data.pr || {};
    const cell = (label, value, sub, cls = "") =>
      `<div class="rv-kpi ${cls}"><span>${label}</span><strong data-count="${Number(value) || 0}">0</strong><small>${esc(sub)}</small></div>`;
    return `<section class="rv-kpis rv-reveal" aria-label="Review summary numbers">
      ${cell("FILES CHANGED", pr.changed_files ?? (data.files || []).length, "in this pull request")}
      <div class="rv-kpi"><span>LINES</span><strong class="rv-kpi-lines"><em class="rv-add">+<b data-count="${Number(pr.additions) || 0}">0</b></em><i>/</i><em class="rv-del">−<b data-count="${Number(pr.deletions) || 0}">0</b></em></strong><small>added / removed</small></div>
      ${cell("FINDINGS", (review.issues || []).length, "issues Revexa reported")}
      ${cell("BLOCKERS", counts.critical + counts.high, "critical + high severity", counts.critical + counts.high ? "is-alert" : "is-clean")}
    </section>`;
  }

  function findingCard(issue, prUrl) {
    const sev = severityKey(issue.severity);
    const where = `${issue.file || "File not specified"}${issue.line ? `:${issue.line}` : ""}`;
    const fileLink = prUrl && issue.file
      ? `<a href="${esc(prUrl)}/files" target="_blank" rel="noopener noreferrer">${esc(where)} ↗</a>` : esc(where);
    return `
    <article class="rv-finding sev-${sev} rv-reveal">
      <div class="rv-finding-head">
        <span class="issue-severity ${sev}">${esc(issue.severity || "Finding")}</span>
        <span class="rv-finding-cat">${esc(issue.category || "Code quality")}</span>
        <code class="rv-finding-where">${fileLink}</code>
      </div>
      <h4>${esc(issue.message || "Finding")}</h4>
      <p class="rv-finding-meaning"><strong>What this means:</strong> ${esc(meaningFor(issue))}</p>
      ${issue.suggestion ? `<details class="rv-finding-fix" ${sev === "critical" || sev === "high" ? "open" : ""}><summary>How to fix <span aria-hidden="true">›</span></summary><p>${esc(issue.suggestion)}</p></details>` : ""}
    </article>`;
  }

  function findingsSection(review, prUrl) {
    const issues = Array.isArray(review.issues) ? review.issues : [];
    if (!issues.length) return `
      <section class="rv-block rv-reveal"><h3 class="rv-block-title">Findings</h3>
        <div class="rv-clean"><strong>✓ No issues found in this diff.</strong>
        <p>That means the AI reviewer saw nothing actionable — not a guarantee. Run tests and CI before merging.</p></div>
      </section>`;
    const groups = SEVERITIES.map((sev) => {
      const items = issues.filter((i) => severityKey(i.severity) === sev.key);
      if (!items.length) return "";
      return `<div class="rv-sev-group">
        <div class="rv-sev-head"><span class="issue-severity ${sev.key}">${sev.label}</span>
          <strong>${items.length}</strong><p>${sev.meaning}</p></div>
        ${items.map((i) => findingCard(i, prUrl)).join("")}
      </div>`;
    }).join("");
    return `<section class="rv-block rv-reveal"><h3 class="rv-block-title">Findings <span class="rv-title-note">— fix from the top</span></h3>${groups}</section>`;
  }

  function filesSection(data) {
    const files = Array.isArray(data.files) ? data.files : [];
    if (!files.length) return "";
    const max = Math.max(1, ...files.map((f) => (f.additions || 0) + (f.deletions || 0)));
    const rows = files.map((f) => {
      const add = f.additions || 0, del = f.deletions || 0;
      return `<tr><td><code>${esc(f.filename)}</code></td>
        <td class="rv-file-status">${esc(f.status || "modified")}</td>
        <td class="rv-file-nums"><span class="rv-add">+${add}</span> <span class="rv-del">−${del}</span></td>
        <td class="rv-file-bar"><i class="rv-bar-add" style="width:${(add / max) * 100}%"></i><i class="rv-bar-del" style="width:${(del / max) * 100}%"></i></td></tr>`;
    }).join("");
    return `<section class="rv-block rv-reveal"><h3 class="rv-block-title">Files changed (${files.length})</h3>
      <div class="rv-table-wrap"><table class="rv-files"><thead><tr><th>File</th><th>Status</th><th>Lines</th><th>Size</th></tr></thead>
      <tbody>${rows}</tbody></table></div></section>`;
  }

  const PIPELINE = [
    ["Fetch", "Revexa reads the PR title, description and changed files from GitHub with your token."],
    ["Score risk", "Rules flag large diffs and sensitive areas — auth, database, payments, CI — before any AI runs."],
    ["AI review", "The diff is sent to the selected model (Gemini/Groq), which returns structured findings: severity, file, line, fix."],
    ["Verdict", "Findings + risk score combine into one merge recommendation at the top of this page."],
  ];
  function howItWorks() {
    return `<section class="rv-block rv-reveal"><h3 class="rv-block-title">How this review works</h3>
      <ol class="rv-pipeline">${PIPELINE.map(([t, d], i) =>
        `<li><span class="rv-step-num">${i + 1}</span><div><strong>${t}</strong><p>${d}</p></div></li>`).join("")}</ol>
      <p class="rv-footnote">AI can make mistakes — verify each finding in the code before acting on it.</p></section>`;
  }

  function singleReport(data, prUrl, review) {
    const pr = data.pr || {};
    const verdict = data.verdict || verdictFor(data.risk, review.issues);
    const recs = Array.isArray(review.recommendations) ? review.recommendations : [];
    return `
    ${verdictBanner(data, review)}
    ${kpiStrip(data, review, verdict.counts || verdictFor(data.risk, review.issues).counts)}
    <section class="rv-block rv-pr-summary rv-reveal">
      <span class="eyebrow">PULL REQUEST</span>
      <h3>${esc(pr.title || "Pull request review")}</h3>
      <div class="review-report-meta">
        <span>${esc(pr.author ? `@${pr.author}` : "GitHub pull request")}</span>
        <span>${esc(pr.state || "state unavailable")}</span>
        ${prUrl ? `<a href="${esc(prUrl)}" target="_blank" rel="noopener noreferrer">Open on GitHub ↗</a>` : ""}
      </div>
      ${review.summary ? `<p><strong>What this PR does:</strong> ${esc(review.summary)}</p>` : ""}
      ${review.overall_assessment ? `<p><strong>Overall assessment:</strong> ${esc(review.overall_assessment)}</p>` : ""}
      ${pr.description ? `<details class="rv-pr-desc"><summary>Original PR description</summary><p>${esc(pr.description)}</p></details>` : ""}
    </section>
    ${findingsSection(review, prUrl)}
    ${recs.length ? `<section class="rv-block rv-reveal"><h3 class="rv-block-title">Recommended next steps</h3>
      <ul class="rv-recs">${recs.map((r) => `<li>${esc(r)}</li>`).join("")}</ul></section>` : ""}
    ${filesSection(data)}
    ${howItWorks()}`;
  }

  function renderPrReviewHTML(data, prUrl) {
    const payload = data.review || {};
    if (payload.provider === "comparison") {
      const cols = Object.entries(payload.results || {}).map(([provider, result]) => {
        const v = verdictFor(data.risk, result.issues);
        return `<section class="review-provider-column">
          <h3>${provider === "gemini" ? "Gemini" : "Groq"}</h3>
          <p class="rv-compare-verdict is-${v.key}"><strong>${esc(v.label)}</strong> — ${esc(v.why)}</p>
          ${findingsSection(result, prUrl)}</section>`;
      }).join("");
      const errors = Object.entries(payload.errors || {})
        .map(([n, m]) => `<p class="field-help">${esc(n)} unavailable: ${esc(m)}</p>`).join("");
      return `${verdictBanner(data, { issues: Object.values(payload.results || {}).flatMap((r) => r.issues || []) })}
        <p class="rv-compare-note">Both models reviewed the same diff independently. Findings both agree on are the most trustworthy.</p>
        <div class="review-provider-comparison">${cols}</div>${errors}${filesSection(data)}${howItWorks()}`;
    }
    return singleReport(data, prUrl, payload.review || payload);
  }

  /* Micro-animations after insertion: staggered reveal, KPI/risk
     count-up, risk-bar fill. No-op without DOM; honours reduced motion. */
  function enhanceResult(rootEl) {
    if (!rootEl || typeof requestAnimationFrame === "undefined") return;
    const reduced = typeof matchMedia !== "undefined" &&
      matchMedia("(prefers-reduced-motion: reduce)").matches;
    rootEl.querySelectorAll(".rv-reveal").forEach((el, i) => {
      el.style.setProperty("--d", `${Math.min(i, 8) * 70}ms`);
      requestAnimationFrame(() => el.classList.add("is-in"));
    });
    rootEl.querySelectorAll("[data-count]").forEach((el) => {
      const target = Number(el.dataset.count) || 0;
      if (reduced || !target) { el.textContent = target; return; }
      const t0 = performance.now(), dur = 750;
      const tick = (t) => {
        const k = Math.min(1, (t - t0) / dur);
        el.textContent = Math.round(target * (1 - Math.pow(1 - k, 3)));
        if (k < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
    rootEl.querySelectorAll(".rv-risk-bar i").forEach((el) =>
      requestAnimationFrame(() => el.classList.add("is-filled")));
  }

  const api = { renderPrReviewHTML, verdictFor, severityKey, enhanceResult };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.RevexaResult = api;
})(typeof window !== "undefined" ? window : globalThis);
