/* Revexa repository-answer renderer — pure functions, no DOM access.
   Turns the AI's markdown answer (### SUMMARY / --- / lists / `code`)
   into structured, readable sections. Everything is escaped first;
   only a small markdown subset is re-introduced as markup. */
(function (root) {
  "use strict";

  const esc = (v) => String(v ?? "")
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#39;");

  const SECTIONS = [
    { key: "summary", title: "Summary", sub: "The short answer", icon: "◈",
      match: /^summary|overview|answer$/ },
    { key: "found", title: "What I found", sub: "How it works today", icon: "⌕",
      match: /what i found|findings|what.*found|how it works/ },
    { key: "evidence", title: "Evidence", sub: "Files and code behind this answer", icon: "▦",
      match: /evidence|proof|references/ },
    { key: "missing", title: "What's missing", sub: "Gaps Revexa noticed", icon: "○",
      match: /missing|not found|gaps/ },
    { key: "risks", title: "Risks & concerns", sub: "What could go wrong", icon: "△",
      match: /risk|concern/ },
    { key: "improve", title: "How to add or improve it", sub: "Step by step", icon: "✦",
      match: /how to add|improve|next steps|recommendation|what to do/ },
  ];
  const sectionFor = (rawTitle) => {
    const t = rawTitle.toLowerCase().replace(/[^a-z ]/g, " ").replace(/\s+/g, " ").trim();
    return SECTIONS.find((s) => s.match.test(t)) ||
      { key: "extra", title: rawTitle.replace(/[#*_]/g, "").trim(), sub: "", icon: "·" };
  };

  const normalize = (text) => String(text ?? "")
    .replace(/\\n/g, "\n").replace(/\\t/g, "  ").replace(/\\"/g, '"')
    .replace(/\r\n?/g, "\n");

  /* Split on markdown / bold / plain ALL-CAPS headings. "---" rules and
     stray heading markers never reach the output. */
  function parseSections(text) {
    const lines = normalize(text).split("\n");
    const sections = [];
    let current = null;
    const headingOf = (line) => {
      const s = line.trim();
      let m = s.match(/^#{1,6}\s+(.+?)\s*#*\s*$/);
      if (m) return m[1];
      m = s.match(/^\*\*(.+?)\*\*:?\s*$/);
      if (m && m[1].length < 60) return m[1];
      m = s.match(/^([A-Z][A-Z /&'’-]{2,48}):?\s*$/);
      if (m && SECTIONS.some((x) => x.match.test(m[1].toLowerCase()))) return m[1];
      return null;
    };
    for (const line of lines) {
      if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) continue;
      const h = headingOf(line);
      if (h) {
        current = { ...sectionFor(h), lines: [] };
        sections.push(current);
      } else {
        if (!current) { current = { ...SECTIONS[0], lines: [] }; sections.push(current); }
        current.lines.push(line);
      }
    }
    return sections
      .map((s) => ({ ...s, content: s.lines.join("\n").trim() }))
      .filter((s) => s.content);
  }

  /* Inline markdown on already-escaped text: `code` (file chips when it
     looks like a path), **bold**, *italic*. No raw HTML can survive. */
  function inline(text) {
    const codes = [];
    let v = esc(text).replace(/`([^`]+)`/g, (_, code) => {
      const isFile = /[\w./-]+\.[a-z]{1,5}(:\d+)?$/i.test(code.trim()) || code.includes("/");
      codes.push(`<code class="${isFile ? "ra-file" : "ra-code"}">${code}</code>`);
      return `\u0000${codes.length - 1}\u0000`;
    });
    v = v
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
      .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g,
        '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    return v.replace(/\u0000(\d+)\u0000/g, (_, i) => codes[Number(i)]);
  }

  /* Block markdown: fenced code, sub-headings, bullet / numbered lists
     (with wrapped continuation lines), quotes, paragraphs. */
  function renderMarkdown(text) {
    const lines = normalize(text).split("\n");
    const out = [];
    let i = 0;
    const isBullet = (l) => /^\s*[-•*]\s+/.test(l);
    const isNumbered = (l) => /^\s*\d+[.)]\s+/.test(l);
    while (i < lines.length) {
      const line = lines[i];
      if (!line.trim() || /^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) { i++; continue; }
      if (/^\s*```/.test(line)) {
        const buf = []; i++;
        while (i < lines.length && !/^\s*```/.test(lines[i])) buf.push(lines[i++]);
        i++;
        out.push(`<pre class="ra-pre"><code>${esc(buf.join("\n"))}</code></pre>`);
        continue;
      }
      const h = line.trim().match(/^#{1,6}\s+(.+?)\s*#*\s*$/);
      if (h) { out.push(`<h4 class="ra-subhead">${inline(h[1])}</h4>`); i++; continue; }
      if (isBullet(line) || isNumbered(line)) {
        const numbered = isNumbered(line);
        const items = [];
        while (i < lines.length && (numbered ? isNumbered(lines[i]) : isBullet(lines[i]))) {
          let item = lines[i].replace(/^\s*(?:[-•*]|\d+[.)])\s+/, "").trim();
          i++;
          while (i < lines.length && lines[i].trim() &&
                 !isBullet(lines[i]) && !isNumbered(lines[i]) &&
                 !/^#{1,6}\s/.test(lines[i].trim()) && /^\s{2,}\S/.test(lines[i])) {
            item += " " + lines[i].trim(); i++;
          }
          items.push(item);
        }
        const tag = numbered ? "ol" : "ul";
        out.push(`<${tag} class="ra-list${numbered ? " ra-steps" : ""}">` +
          items.map((it) => `<li>${inline(it)}</li>`).join("") + `</${tag}>`);
        continue;
      }
      if (/^\s*>\s?/.test(line)) {
        const buf = [];
        while (i < lines.length && /^\s*>\s?/.test(lines[i]))
          buf.push(lines[i++].replace(/^\s*>\s?/, ""));
        out.push(`<blockquote class="ra-quote">${inline(buf.join(" "))}</blockquote>`);
        continue;
      }
      const buf = [line.trim()]; i++;
      while (i < lines.length && lines[i].trim() && !isBullet(lines[i]) &&
             !isNumbered(lines[i]) && !/^#{1,6}\s/.test(lines[i].trim()) &&
             !/^\s*```/.test(lines[i])) buf.push(lines[i++].trim());
      out.push(`<p>${inline(buf.join(" "))}</p>`);
    }
    return out.join("");
  }

  const listCount = (content) =>
    content.split("\n").filter((l) => /^\s*(?:[-•*]|\d+[.)])\s+/.test(l)).length;

  function render(answer) {
    const clean = normalize(answer).trim();
    if (!clean || /^(analysis completed successfully\.?|repository insights\.?)$/i.test(clean)) {
      return `<section class="ra-state" role="status"><div class="ra-state-icon">!</div>
        <div><span class="ra-kicker">REPORT NOT READY</span>
        <h2>We couldn't finish checking this repository.</h2>
        <p>No useful results came back, so this is <strong>not</strong> a clean bill of health. Try again or check the AI provider connection.</p></div></section>`;
    }
    const sections = parseSections(clean);
    const summary = sections.find((s) => s.key === "summary");
    const rest = sections.filter((s) => s !== summary);
    const totalPoints = sections.reduce((n, s) => n + listCount(s.content), 0);

    const hero = `<section class="ra-hero">
      <div class="ra-topline"><span class="ra-kicker">YOUR REPOSITORY ANSWER</span>
      <span class="ra-pill">AI checked</span></div>
      <h2>Here's what Revexa found</h2>
      ${summary ? `<div class="ra-summary"><span class="ra-kicker">SUMMARY</span>${renderMarkdown(summary.content)}</div>` : ""}
      <div class="ra-stats">
        <div><strong>${sections.length}</strong><span>Sections</span></div>
        <div><strong>${totalPoints || "—"}</strong><span>Key points</span></div>
        <div><strong>${sections.some((s) => s.key === "evidence") ? "Yes" : "—"}</strong><span>Code evidence</span></div>
      </div></section>`;

    const cards = rest.map((s) => `
      <section class="ra-card ra-${s.key}">
        <header class="ra-card-head">
          <span class="ra-card-icon" aria-hidden="true">${s.icon}</span>
          <span class="ra-card-title"><strong>${esc(s.title)}</strong>
          ${s.sub ? `<small>${esc(s.sub)}</small>` : ""}</span>
          ${listCount(s.content) ? `<span class="ra-count">${listCount(s.content)}</span>` : ""}
        </header>
        <div class="ra-body">${renderMarkdown(s.content)}</div>
      </section>`).join("");

    return hero + cards +
      `<p class="ra-footnote">AI can make mistakes. Check important points in the actual code and run tests before changing or merging anything.</p>`;
  }

  const api = { render, parseSections, renderMarkdown };
  root.RevexaRepoAnswer = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
