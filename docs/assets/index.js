(function () {
  "use strict";
  const entries = window.MYTHOS_ENTRIES || [];
  const grid = document.getElementById("entry-grid");
  const typeControl = document.getElementById("entry-type");
  const cultureControl = document.getElementById("culture-area");
  const count = document.getElementById("entry-count");

  const cultures = [...new Set(entries.map((entry) => entry.culture_area))].sort();
  cultureControl.insertAdjacentHTML(
    "beforeend",
    cultures.map((culture) => `<option value="${MythosUI.escapeHtml(culture)}">${MythosUI.escapeHtml(MythosUI.CULTURES[culture] || culture)}</option>`).join("")
  );

  function render() {
    const selectedType = typeControl.value;
    const selectedCulture = cultureControl.value;
    const filtered = entries.filter((entry) =>
      (!selectedType || entry.entry_type === selectedType)
      && (!selectedCulture || entry.culture_area === selectedCulture)
    );
    grid.innerHTML = filtered.length
      ? filtered.map(MythosUI.card).join("")
      : '<div class="empty">這組篩選目前沒有館藏條目。</div>';
    count.textContent = `顯示 ${filtered.length} / ${entries.length} 條`;
  }

  typeControl.addEventListener("change", render);
  cultureControl.addEventListener("change", render);
  render();
})();
