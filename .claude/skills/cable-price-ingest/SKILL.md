---
name: cable-price-ingest
description: >-
  Ingest a cable manufacturer's price-list PDF into the structured Excel price
  master (pricing/cable-price-master.xlsx). Use whenever the user drops a price list
  into pricing/incoming or says "new price uploaded", "new price list", "ingest
  this price list", "update cable rates", "new RR Kabel / Polycab / KEI / KEC /
  HAVELLS rates", or wants a cable rate PDF normalized into the price database.
  Reads the PDF visually, normalizes rates and special-construction loading
  rules, versions them by effective date, and archives the PDF.
---

# Cable price-list ingestion

Turns a manufacturer's price-list PDF into normalized rows in the Excel price
master, with full version history. The price master then powers the
`tender-cable-pricing` skill. No vector DB — this is a deterministic catalog.

## Paths (this project)
- Master: `pricing/cable-price-master.xlsx`
- Drop-box for new PDFs: `pricing/incoming/`
- Archive (per brand): `pricing/price-lists/<Brand>/`
- Backups: `pricing/_backups/`
- Scripts: `.claude/skills/cable-price-ingest/scripts/`
- Run scripts from the scripts/ dir (so `import pricelib` works), passing the
  master path as an argument. Use the Bash tool with `python`.

## Before you start
1. Read `references/price-master-schema.md` and `references/normalization.md` so
   the columns and the variant key are exact.
2. Read `references/pdf-reading-guide.md` for how to read the rate tables.
3. If `pricing/cable-price-master.xlsx` does not exist, create it:
   `python scripts/init_master.py "<abs path>/pricing/cable-price-master.xlsx"`.

## Procedure
1. **Find the PDF**: newest file in `pricing/incoming/`. If several, list them and
   ask which (or do them one at a time).
2. **Read the PDF visually** (Read tool). Determine brand, effective date (ISO),
   and that rates are ex-GST. Resolve the brand against the `brands` sheet alias
   map; if it's a new brand, say so and add it.
3. **Extract** rate cells → rate rows, and the special-construction table →
   loading rules, per the guide and normalization spec. Skip dash/blank cells.
4. **Write two JSON payloads** (`rates` payload + `loading_rules` payload) to
   `pricing/incoming/_staging/`. Formats are documented at the top of
   `scripts/append_rates.py` and `scripts/append_loading.py`.
5. **Run, in order** (from the scripts/ dir):
   - `python backup_master.py "<master>" "<.../pricing/_backups>"`
   - `python append_rates.py "<master>" "<rates payload.json>"`
   - `python append_loading.py "<master>" "<loading payload.json>"`
   - `python recompute_supersede.py "<master>"`
   - `python archive_pdf.py "<master>" "<incoming pdf>" "<.../pricing/price-lists>" "<Brand>" "<effective_date>" <rows_added> <rules_added> TRUE "notes"`
6. **Report**: brand, effective date, rows + rules added, duplicates skipped,
   any cells you were unsure of, and the archived path. On success
   `pricing/incoming/` is empty again.

## Rules & guardrails
- Always `backup_master.py` before writing.
- Append-only: never edit/delete existing rate rows; new versions supersede old
  ones via effective date (handled by `recompute_supersede.py`).
- Idempotent: re-ingesting the same list adds 0 rows (dedupe on variant key +
  effective_date).
- If you must assume an effective date, record it in `notes` and tell the user.
- Don't invent rates for dash/blank cells — those products aren't made.
