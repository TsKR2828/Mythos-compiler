from __future__ import annotations

import json
import subprocess
from pathlib import Path


INTRODUCTIONS = {
    "index.html": "本館目前收錄十件手工編目條目。每條的年代都是「主張」:區間 + 證據等級(A 實物紀年/B 學界共識/C 學者估計/D 傳統說法)。",
    "slice.html": "把書籤夾進某一年,看那一年人類已留下哪些現存證據(attested),或哪些傳統當時仍在實踐(extant)。落選條目一律點名並附原因:missing_claim = 缺該類時間主張;interval_unsatisfied = 證據晚於書籤所在年份。",
    "motifs.html": "Thompson 母題索引:故事的元素週期表,46,949 個編號零件。館藏條目掛上母題後,即可跨文化追蹤同一元素的分布。",
}


def _render_rituals(site: Path) -> list[dict[str, object]]:
    script = r"""
global.window = globalThis;
global.document = {
  readyState: "loading",
  addEventListener: () => {},
  querySelector: () => null,
  querySelectorAll: () => []
};
require(process.argv[1]);
require(process.argv[2]);
const rituals = globalThis.MYTHOS_ENTRIES.filter(
  (entry) => entry.entry_type === "ritual"
);
process.stdout.write(JSON.stringify(rituals.map((entry) => ({
  entry_id: entry.entry_id,
  actions: entry.procedure.map((step) => step.action),
  html: globalThis.MythosUI.card(entry)
}))));
"""
    process = subprocess.run(
        [
            "node",
            "-e",
            script,
            str(site / "data" / "entries.js"),
            str(site / "assets" / "common.js"),
        ],
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
    )
    assert process.returncode == 0, process.stderr
    value = json.loads(process.stdout)
    assert isinstance(value, list)
    return value


def test_every_ritual_action_is_present_and_visible_in_rendered_html(
    site_export_dir: Path,
) -> None:
    rituals = _render_rituals(site_export_dir)
    assert len(rituals) == 4
    assert sum(len(ritual["actions"]) for ritual in rituals) == 14
    for ritual in rituals:
        html = ritual["html"]
        assert isinstance(html, str)
        assert '<details class="procedure" open>' in html
        for action in ritual["actions"]:
            assert isinstance(action, str)
            assert action in html


def test_required_introductions_are_verbatim(site_export_dir: Path) -> None:
    for page, introduction in INTRODUCTIONS.items():
        html = (site_export_dir / page).read_text(encoding="utf-8")
        assert f'<p class="intro">{introduction}</p>' in html


def test_slice_display_name_is_time_bookmark_everywhere(site_export_dir: Path) -> None:
    pages = ("index.html", "slice.html", "motifs.html", "about.html")
    for page in pages:
        html = (site_export_dir / page).read_text(encoding="utf-8")
        assert '>二、時光書籤</a>' in html
        assert "\u6642\u5149\u5200" not in html

    slice_html = (site_export_dir / "slice.html").read_text(encoding="utf-8")
    assert "<title>時光書籤 · Mythos Compiler 閱覽室</title>" in slice_html
    assert "<h1>時光書籤 <small>任意年份橫切</small></h1>" in slice_html
    assert '<h2>二、時光書籤</h2><span class="en">SLICE</span>' in slice_html
    assert 'id="slice-year"' in slice_html
