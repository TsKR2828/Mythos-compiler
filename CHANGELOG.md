# Changelog

## [0.1.0] - 2026-07-16

### R1

- 新增 `pyproject.toml`、`README.md`、`.gitignore` 與 `config/*.yaml`。
- 新增 `schemas/` 八份 Draft 2020-12 JSON Schema，完成後依 X-01 凍結。
- 新增 `src/mythos/storage/`：SQLite schema version gate、FTS5、schema registry 與交易式資料存取。
- 新增 `src/mythos/corpus/`：Gutenberg、Sacred Texts、CBETA TEI、Motif-Index、ATU 骨架匯入，可逆 splitter、ingest log 與 entry lint。
- 新增 `src/mythos/cli.py`：`init`、`ingest`、`import-motifs`、`import-atu-skeleton`、`entry add|show|lint`、`validate`、`stats`；後輪指令只保留明確的 `NotImplementedError` 邊界。
- 新增 `scripts/check_layering.py`、`scripts/check_dependencies.py` 與 `tests/` 63 項測試；`mypy --strict` 通過，R1 非 CLI 殼層 coverage 93.29%。
- 新增 `reports/round_1_conformance.md` 與 `reports/round_1_mutations.md`。
- 記錄已登記 Motif-Index 輸入與規格的可重現矛盾；未修改 `DEVLOG.md`。

### Generated artifacts (not versioned)

- `data/mythos.db`、`data/ingest_log/ingest_*.json`、`data/quarantine/motif_index_*.jsonl` 由 CLI 決定性產生並由 `.gitignore` 排除。
