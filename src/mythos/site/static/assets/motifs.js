(function () {
  "use strict";
  const manifest = window.MYTHOS_MOTIF_MANIFEST || { chapters: [], total: 0 };
  const nav = document.getElementById("chapter-nav");
  const search = document.getElementById("motif-search");
  const list = document.getElementById("motif-list");
  const status = document.getElementById("motif-status");
  let selected = manifest.chapters.length ? manifest.chapters[0].chapter : null;
  let request = 0;

  nav.innerHTML = manifest.chapters.map((item) =>
    `<button class="chapter-button" type="button" data-chapter="${MythosUI.escapeHtml(item.chapter)}" aria-pressed="${item.chapter === selected}"><strong>${MythosUI.escapeHtml(item.chapter)}</strong>${Number(item.count).toLocaleString()}</button>`
  ).join("");

  function render() {
    const motifs = selected && window.MYTHOS_MOTIFS ? window.MYTHOS_MOTIFS[selected] : null;
    if (!motifs) return;
    const needle = search.value.trim().toLocaleLowerCase();
    const filtered = motifs.filter((motif) => !needle
      || String(motif.label).toLocaleLowerCase().includes(needle)
      || String(motif.code).toLocaleLowerCase().includes(needle));
    status.textContent = `${selected} 章：顯示 ${filtered.length.toLocaleString()} / ${motifs.length.toLocaleString()} 節點`;
    list.innerHTML = filtered.length
      ? filtered.map((motif) => `<div class="motif-row"><span class="motif-code">${MythosUI.escapeHtml(motif.code)}</span><span class="motif-label">${MythosUI.escapeHtml(motif.label)}</span><span class="motif-meta">${motif.implied ? "implied" : `depth ${motif.depth}`}</span></div>`).join("")
      : '<div class="empty">本章沒有符合此標籤子字串的節點。</div>';
  }

  function loadChapter(chapter) {
    selected = chapter;
    request += 1;
    const thisRequest = request;
    nav.querySelectorAll("[data-chapter]").forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.chapter === chapter)));
    if (window.MYTHOS_MOTIFS && window.MYTHOS_MOTIFS[chapter]) {
      render();
      return;
    }
    list.innerHTML = `<div class="loading">正在載入 ${MythosUI.escapeHtml(chapter)} 章…</div>`;
    const script = document.createElement("script");
    script.src = `data/motifs_${chapter}.js`;
    script.onload = () => { if (request === thisRequest) render(); };
    script.onerror = () => {
      if (request === thisRequest) list.innerHTML = '<div class="empty">章節資料載入失敗；請確認 data/ 檔案與頁面位於同一匯出目錄。</div>';
    };
    document.head.appendChild(script);
  }

  nav.addEventListener("click", (event) => {
    const button = event.target.closest("[data-chapter]");
    if (button) loadChapter(button.dataset.chapter);
  });
  search.addEventListener("input", render);
  if (selected) loadChapter(selected);
})();
