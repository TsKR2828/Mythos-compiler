(function () {
  "use strict";
  const entries = window.MYTHOS_ENTRIES || [];
  const core = window.MYTHOS_SLICE_CORE;
  const yearInput = document.getElementById("slice-year");
  const command = document.getElementById("slice-command");
  const timeline = document.getElementById("timeline");
  const verdict = document.getElementById("slice-verdict");
  const coverage = document.getElementById("slice-coverage");
  let mode = "attested";

  function claimIntervals(entry) {
    const values = entry.temporal && Array.isArray(entry.temporal.claims)
      ? entry.temporal.claims
      : [];
    return values.filter((claim) =>
      claim.claim_kind === "earliest_attestation" || claim.claim_kind === "tradition_active"
    );
  }

  function renderCoverage(result) {
    const reasons = [
      ["missing_claim", "缺少所需時間主張"],
      ["interval_unsatisfied", "區間不符合"]
    ];
    coverage.innerHTML = reasons.map(([reason, label]) => {
      const items = result.excluded.filter((item) => item.reason === reason);
      return `<div class="coverage-group"><h3>${label} · ${items.length}</h3>${items.length
        ? `<ul>${items.map((item) => `<li>${MythosUI.escapeHtml(item.entry_id)} · ${MythosUI.escapeHtml(MythosUI.CULTURES[item.culture_area] || item.culture_area)}</li>`).join("")}</ul>`
        : '<p class="muted">無</p>'}</div>`;
    }).join("");
  }

  function render() {
    const year = Number(yearInput.value);
    if (!Number.isInteger(year)) {
      verdict.innerHTML = '<div class="note">請輸入整數天文年號。</div>';
      return;
    }
    const result = core.evaluate(entries, year, mode);
    command.innerHTML = `<span class="prompt">$</span> mythos slice --year ${year} --mode ${mode}`;
    const endpoints = entries.flatMap((entry) => claimIntervals(entry).flatMap((claim) => {
      const interval = claim.interval || {};
      return [interval.start, interval.end].filter(Number.isInteger);
    }));
    const minimum = Math.min(year, ...endpoints);
    const maximum = Math.max(year, ...endpoints);
    const padding = Math.max(100, Math.ceil((maximum - minimum) * .05));
    const low = minimum - padding;
    const high = maximum + padding;
    const percent = (value) => ((Math.max(low, Math.min(high, value)) - low) / (high - low) * 100);
    const included = new Set(result.included);
    timeline.innerHTML = entries.map((entry) => {
      const isIncluded = included.has(entry.entry_id);
      const bars = claimIntervals(entry).map((claim) => {
        const interval = claim.interval || {};
        if (!Number.isInteger(interval.start) || !Number.isInteger(interval.end)) return "";
        const kind = claim.claim_kind === "tradition_active" ? "act" : "att";
        const required = (mode === "attested" && kind === "att") || (mode === "extant" && kind === "act");
        const hit = required && core.matches(entry, year, mode) ? "hit" : "";
        return `<span class="bar ${kind} ${hit}" style="left:${percent(interval.start).toFixed(3)}%;width:${Math.max(.4, percent(interval.end) - percent(interval.start)).toFixed(3)}%" title="${MythosUI.escapeHtml(MythosUI.KINDS[claim.claim_kind])} ${MythosUI.formatYear(interval.start)}–${MythosUI.formatYear(interval.end)}"></span>`;
      }).join("");
      const exclusion = result.excluded.find((item) => item.entry_id === entry.entry_id);
      const reason = exclusion ? `<span class="reason">✕ ${exclusion.reason}</span>` : "";
      return `<div class="timeline-row ${isIncluded ? "on" : ""}"><div class="timeline-name">${MythosUI.escapeHtml(entry.title)}</div><div class="track">${bars}<span class="cutline" style="left:${percent(year).toFixed(3)}%"></span>${reason}</div></div>`;
    }).join("");
    const includedEntries = entries.filter((entry) => included.has(entry.entry_id));
    verdict.innerHTML = includedEntries.length
      ? `<div class="note"><b>${MythosUI.formatYear(year)}，${mode}</b>：命中 ${includedEntries.length} 條——${includedEntries.map((entry) => MythosUI.escapeHtml(entry.title)).join("、")}。</div>`
      : `<div class="note"><b>${MythosUI.formatYear(year)}，${mode}</b>：沒有條目命中；所有落選資料仍列於 coverage。</div>`;
    renderCoverage(result);
  }

  document.querySelectorAll("[data-slice-mode]").forEach((button) => {
    button.addEventListener("click", () => {
      mode = button.dataset.sliceMode;
      document.querySelectorAll("[data-slice-mode]").forEach((item) => item.setAttribute("aria-pressed", String(item === button)));
      render();
    });
  });
  yearInput.addEventListener("input", render);
  render();
})();
