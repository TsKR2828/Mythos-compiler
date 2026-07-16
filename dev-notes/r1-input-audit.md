# R1 input audit

- Audit date: 2026-07-16
- Registered SHA256 matches: `deff145d441ae395066798a0466dab18f18a888ffa64b974dfea6db2c00504cb`
- Data rows: 46,302
- Malformed codes: 62 (60 empty, `M202.1[.1]`, `N591[b]`)
- Exact duplicate non-empty codes after first occurrence: 6 (`A162.2`, `E755.2.8`, `K561.1.1`, `K1821.2`, `S222`, `Z64`)
- Unique valid source rows: 46,234
- All 23 allowed chapters are non-empty; chapter-column cross-check mismatches: 0
- The file has no BOM despite the spec note. Python `utf-8-sig` still decodes it correctly.
- Four `MOTIF` values do not begin with the exact `code + "."` prefix; the importer preserves the full value as label when exact-prefix removal is impossible and never changes `motif_code` away from the `code` column.

Formal blockers are recorded in `BLOCKED.md`. This file is technical memory only and does not alter `DEVLOG.md`.

