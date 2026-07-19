(function () {
  "use strict";

  const CULTURES = {
    south_asia_indic: "印度吠陀",
    himalaya_tibetan: "喜馬拉雅·藏地",
    greece_aegean: "希臘愛琴",
    west_asia_levantine: "黎凡特",
    west_asia_mesopotamian: "美索不達米亞",
    east_asia_sinitic: "漢地",
    rome_italic: "羅馬",
    germanic_norse: "北歐"
  };
  const TYPES = { narrative: "敘事", ritual: "儀軌", calendar_custom: "歲時" };
  const KINDS = {
    earliest_attestation: "最早見證",
    composition: "成文",
    oral_origin_estimate: "口傳起源估計",
    narrative_setting: "敘事背景",
    tradition_active: "傳統存續"
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function formatYear(value) {
    if (value === null || value === undefined) return "未知";
    return Number(value) <= 0 ? `前${1 - Number(value)}` : `${Number(value)}`;
  }

  function claims(entry) {
    const values = entry.temporal && Array.isArray(entry.temporal.claims)
      ? entry.temporal.claims
      : [];
    return values.map((claim) => {
      const interval = claim.interval || {};
      const grade = escapeHtml(claim.evidence_grade || "D");
      const note = claim.note ? ` · ${escapeHtml(claim.note)}` : "";
      return `<div class="claim"><span class="grade g${grade}">${grade}</span><span><b>${escapeHtml(KINDS[claim.claim_kind] || claim.claim_kind)}</b> ${formatYear(interval.start)}–${formatYear(interval.end)}${note}</span></div>`;
    }).join("");
  }

  function renderProcedure(entry) {
    if (!Array.isArray(entry.procedure) || !entry.procedure.length) return "";
    const steps = [];
    for (const step of entry.procedure) {
      steps.push(`<li><span class="procedure-action">${escapeHtml(step.action)}</span><span class="evidence-ref">${escapeHtml(step.evidence_ref)}</span></li>`);
    }
    return `<details class="procedure" open><summary>儀軌程序 ${entry.procedure.length} 步</summary><ol>${steps.join("")}</ol></details>`;
  }

  function card(entry) {
    const motifs = Array.isArray(entry.motifs) && entry.motifs.length
      ? `<div class="motifs">motif: ${entry.motifs.map(escapeHtml).join(" · ")}</div>`
      : "";
    const procedure = renderProcedure(entry);
    const vocabValues = [
      ...(Array.isArray(entry.purpose) ? entry.purpose : []),
      ...(Array.isArray(entry.medium) ? entry.medium : [])
    ];
    const vocab = vocabValues.length
      ? `<div class="vocab">${vocabValues.map((item) => `<span>${escapeHtml(item)}</span>`).join("")}</div>`
      : "";
    const dateRule = entry.date_rule && entry.date_rule.rule_text
      ? `<div class="claim"><span><b>曆法規則</b> ${escapeHtml(entry.date_rule.rule_text)}</span></div>`
      : "";
    return `<article class="card" data-entry-type="${escapeHtml(entry.entry_type)}" data-culture="${escapeHtml(entry.culture_area)}">
      <div class="top"><span class="tag ${escapeHtml(entry.entry_type)}">${escapeHtml(TYPES[entry.entry_type] || entry.entry_type)}</span><span class="cult">${escapeHtml(CULTURES[entry.culture_area] || entry.culture_area)}</span></div>
      <h3>${escapeHtml(entry.title)}</h3>
      <p>${escapeHtml(entry.summary)}</p>
      ${motifs}${vocab}<div class="claims">${claims(entry)}${dateRule}</div>${procedure}
    </article>`;
  }

  function renderChrome() {
    const meta = window.MYTHOS_META || {};
    const stats = meta.stats || {};
    const entries = window.MYTHOS_ENTRIES || [];
    const cultures = Number(meta.culture_areas || new Set(entries.map((entry) => entry.culture_area)).size);
    const statElement = document.querySelector("[data-site-stats]");
    if (statElement) {
      statElement.innerHTML = [
        [Number(meta.motif_nodes || stats.motif_nodes || 0).toLocaleString(), "母題節點"],
        [Number(meta.exported_entries || entries.length || 0).toLocaleString(), "館藏條目"],
        [Number(cultures || 0).toLocaleString(), "文化區"],
        ["A–D", "證據等級"]
      ].map(([number, label]) => `<div class="stat"><b>${number}</b><span>${label}</span></div>`).join("");
    }
    const commit = document.querySelector("[data-commit]");
    if (commit) commit.textContent = String(meta.commit || "unknown").slice(0, 12);
    const generated = document.querySelector("[data-generated]");
    if (generated) generated.textContent = String(meta.generated_at || "unknown");
    const page = document.body.dataset.page;
    document.querySelectorAll(".site-nav a[data-page]").forEach((link) => {
      if (link.dataset.page === page) link.setAttribute("aria-current", "page");
    });
  }

  window.MythosUI = {
    CULTURES,
    TYPES,
    KINDS,
    card,
    claims,
    escapeHtml,
    formatYear,
    renderProcedure,
    renderChrome
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", renderChrome);
  } else {
    renderChrome();
  }
})();
