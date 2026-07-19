(function () {
  "use strict";
  const meta = window.MYTHOS_META || {};
  const stats = meta.stats || {};
  const inventory = document.getElementById("inventory-metadata");
  const rows = [
    ["Source documents", stats.source_documents],
    ["Text units", stats.text_units],
    ["Exported entries", meta.exported_entries],
    ["Motif source rows", stats.motif_source_rows],
    ["Motif implied nodes", stats.motif_implied_nodes],
    ["Motif nodes", meta.motif_nodes],
    ["Quarantine rows", stats.quarantine_rows]
  ];
  inventory.innerHTML = rows.map(([label, value]) => `<dt>${MythosUI.escapeHtml(label)}</dt><dd>${Number(value || 0).toLocaleString()}</dd>`).join("");
  document.getElementById("build-metadata").innerHTML = [
    ["Site version", meta.site_version],
    ["Commit", meta.commit],
    ["Generated", meta.generated_at],
    ["License gate", "PASS"]
  ].map(([label, value]) => `<dt>${MythosUI.escapeHtml(label)}</dt><dd class="mono">${MythosUI.escapeHtml(value)}</dd>`).join("");
})();
