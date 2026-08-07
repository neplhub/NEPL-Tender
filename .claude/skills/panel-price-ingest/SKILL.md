---
name: panel-price-ingest
description: Ingest a switchgear/component manufacturer's price-list PDF into the panel price master (panels/panel-master.xlsx). Use whenever the user drops a panel/switchgear price list into panels/incoming or the "ALL PRISE LIST" folder, or says "new panel price list", "ingest the Schneider/ABB/Siemens/Legrand/L&K price list", "update the panel rates", "new switchgear prices", "load these price lists", or wants a breaker/MCCB/ACB/MCB (or meter/capacitor/fuse/accessory) price PDF normalized into the panel catalog. Reads any brand's PDF, versions by effective date, keeps old lists as history, and archives the PDF. Separate from the cable pricing system.
---

# Panel price-list ingest

Turns a manufacturer's price-list PDF into a structured, spec-indexed catalog so
`panel-boq-pricing` can go from a BOM description to a model + MRP. Deterministic
lookup, no vector DB — this is financial data. The master is **multi-brand**:
every catalog row carries its `brand` and `effective_date`, brands version
independently, and old lists are superseded (kept as history), never deleted.

## Two paths — pick by brand

1. **Schneider → deterministic fast path.** `extract_schneider.py` parses the
   Schneider list by its reference grammar. Keep using it for Schneider re-issues.
2. **Every other brand → generic vision path.** There is no per-brand parser.
   **Claude reads the PDF by eye** and writes the standard `catalog.json`, which
   flows through the *same* append/supersede/archive scripts. This is how ABB,
   Legrand, Siemens, L&K, and the component lists (meters, capacitors, fuses,
   accessories) are loaded — and how any future list is loaded, with no new code.

Both paths share everything after extraction. Only the *reading* differs.

## Paths (this project)

| What | Where |
|---|---|
| Master | `panels/panel-master.xlsx` |
| New client price lists | `Documents/Darshna Shah/ALL PRISE LIST/<Brand>/` |
| Drop box | `panels/incoming/` (payload staging in `incoming/_staging/<Brand>/`) |
| Archive | `panels/price-lists/<Brand>/<Brand>_<date>.pdf` |
| Backups | `panels/_backups/` |
| Scripts | `.claude/skills/panel-price-ingest/scripts/` |

Run scripts **from the `scripts/` directory** (so `import panellib` resolves),
passing absolute paths.

## Before you start

Read `references/panel-master-schema.md`. For the **generic path**, also read
`references/generic-payload-schema.md` — it is the exact row contract to emit.
For **Schneider**, also read `references/schneider-reference-grammar.md` (its
references are compositional; a plain string search for a BOM's models fails).

If `panels/panel-master.xlsx` does not exist:
`python init_panel_master.py "<abs>/panels/panel-master.xlsx"` (refuses to
overwrite an existing one).

## Procedure — generic (vision) path

1. **Back up first:** `python backup_master.py "<master>" "<abs>/panels/_backups"`
2. **Plan the read + get the date:**
   ```
   python pdf_pages.py "<pdf>" --plan        # page count + batch ranges
   python pdf_pages.py "<pdf>" --wef         # effective date (confirm visually)
   ```
   Take the effective date from the PDF's own W.E.F. line. **If the list prints no
   date, ASK the user — never invent one.** For a **scanned** PDF (the `--plan`
   warning flags it), render pages first:
   `python pdf_pages.py "<pdf>" --rasterize "<range>" "<scratch>"` and read the PNGs.
3. **Read the PDF in the planned batches** and write
   `<abs>/panels/incoming/_staging/<Brand>/catalog.json` in the
   `generic-payload-schema.md` shape (one row per orderable part; split 3P/4P;
   `mrp:null` for "On Request"; every row cites its `source_page`). Emit
   `adders.json` only if the brand publishes compositional pricing.
4. **Validate before writing** (append is all-or-nothing):
   ```
   python validate_payload.py "<staging>/<Brand>/catalog.json"
   python validate_payload.py "<staging>/<Brand>/adders.json" --adders   # if present
   ```
5. **Load**, in this order:
   ```
   python append_catalog.py      "<master>" "<staging>/<Brand>/catalog.json"
   python append_adders.py       "<master>" "<staging>/<Brand>/adders.json"   # if present
   python recompute_supersede.py "<master>"
   python archive_pdf.py "<master>" "<pdf>" "<abs>/panels/price-lists" \
       "<Brand>" "<YYYY-MM-DD>" <catalog_rows> <adder_rows> TRUE "notes"
   ```
6. **Register the make** (flips it to priced; `--reconcile` when the brand was
   buried as a placeholder alias — EXCEL, ELMEASURE, EPCOS):
   ```
   python upsert_makes.py "<master>" --set "<BRAND>" --has-price-list TRUE \
       --is-schneider FALSE --aliases "..." --notes "..." [--reconcile]
   ```
7. **QA gate — spot-check known parts** (or re-read a few random pages by eye):
   ```
   python spot_check.py "<master>" "<Brand>" "<abs>/.../<brand>-known.json>"
   python append_catalog.py "<master>" "<staging>/<Brand>/catalog.json"   # expect +0
   ```
8. **Report**: rows added, priced vs listed-but-unpriced, families present, and
   **what this list does NOT price**. `python report_ingestion_log.py "<master>"`
   shows every list loaded, by brand and date.

## Procedure — Schneider (deterministic) path

Steps 1 + 5–8 as above, but replace steps 2–4 with:
```
python extract_schneider.py "<pdf>" "<abs>/panels/incoming/_staging" [--effective-date YYYY-MM-DD]
python extract_schneider.py "<pdf>" "<staging>" --verify "<models.json>"   # Gate 1: zero extraction bugs
```

## Rules & guardrails

- **Always back up before writing.** Append-only; old rows are superseded, never edited.
- **Both appenders are idempotent** (dedupe on a signature). Re-running an ingest
  adds nothing. Do not "fix" that.
- **Never invent a price.** `On Request` / `-` → `mrp` empty (a real row, no price):
  "this part exists but this list does not price it" ≠ "no such part".
- **Never hand-edit `panel-master.xlsx`** (including the `makes` sheet — use
  `upsert_makes.py`). Go through the chain so versioning and backups stay correct.
- All prices are **MRP, ex-GST**. Discounts are per-project and never applied here.
- **The pricing engine (`panel-boq-pricing`) is multi-brand** (since 2026-07-16):
  it partitions the catalog per brand and routes every BOM row by its MAKE cell
  through the `makes` sheet. A newly ingested brand is priced generically at
  once (order-code → type-string → spec ladder) — so keep `makes` aliases and
  `has_price_list` correct via `upsert_makes.py`, and put the printed order
  code in the description as `| OC <code>` when the brand's `model` is a
  human-readable type string (the ABB pattern): that tail is the pricer's
  bridge from a BOM's printed ref to the row. Brand-specific refinements
  (bespoke RULES, accessory frame tables, anchors) are optional add-ons in
  the pricer's `brand_profiles.py`.
- Excel must be closed while the master is written.

## What the current Schneider list does NOT price

Say this out loud whenever you report a Schneider ingest:

- **ComPact NSX C-series MCCBs** — printed "On Request" on every row.
- **MasterPact MTZ** ACBs — absent entirely.
- **Easy TeSys (LC1E…) contactors and CAE control relays** — absent; only TeSys
  D/Deca is carried, with references printed incomplete (coil-voltage code missing).
- **ENW `H`-breaking ACBs** — only the `N` and `C` series are carried.
