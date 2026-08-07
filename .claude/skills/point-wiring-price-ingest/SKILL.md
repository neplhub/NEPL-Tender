---
name: point-wiring-price-ingest
description: >-
  Ingest a point-wiring price list (single-core house wire, PVC conduit and its
  fittings, or modular switches / cover plates / mounting boxes) into the point
  wiring price master (pricing/point-wiring-master.xlsx). Use whenever the user
  drops a list into "Point Wiring/incoming" or says "new point wiring price
  list", "new wire price list", "new conduit price list", "new switch price
  list", "ingest the Havells / Legrand / Precision list", "update the wire
  rates", "update the conduit rates", or wants a wire / conduit / modular
  accessory PDF normalized into the point wiring catalog. Reads any brand's PDF
  (a list with no text layer is rasterized and read visually), versions by
  effective date, keeps old lists as history, and archives the PDF. Also answers
  "what does 2.5 sq.mm wire cost per metre", "which 25 mm junction box", "what
  is the 3 module plate" from what is loaded. Separate from the cable, panel and
  termination pricing systems.
---

# Point wiring price-list ingestion

Turns a manufacturer's price list into normalized rows in
`pricing/point-wiring-master.xlsx`, with full version history.

This is the **fourth pricing category**, alongside cables, panels and
termination. It exists separately because a point is not looked up, it is
**assembled**: a wire rate per metre, a conduit rate per metre, four accessories
consumed at four different rates (one junction box per point, one saddle per
metre, one bend per 5 m, one coupler per 3 m), a sundries lumpsum and a labour
figure. Do not merge it into any of the others.

**Single-core house wire only.** Multicore, armoured and control cable belong to
the cable category (`pricing/cable-price-master.xlsx`). There is no `cores`
column here on purpose.

## Paths (this project)

**The master lives in `pricing/`** beside the cable and termination books (the
user's layout: every price book in one folder). Its working folders stay under
the user's own `Point Wiring/` folder. Two locations, on purpose — do not "tidy"
the master into `Point Wiring/`, and do not create a lowercase `point-wiring/`
sibling.

- Master: **`pricing/point-wiring-master.xlsx`**
  (its neighbours `cable-price-master.xlsx` and `termination-master.xlsx` are
  *different* categories — never write point-wiring rows into either)
- Drop-box for new PDFs: `Point Wiring/incoming/`
- Payload staging: `Point Wiring/incoming/_staging/`
- Archive (per brand): `Point Wiring/price-lists/<Brand>/`
- Backups: `Point Wiring/_backups/`
- First-ingest generators: `Point Wiring/_initial-ingest/`
- The user's own source files: `Point Wiring/Inputs/` — **read, never write**
- Scripts: `.claude/skills/point-wiring-price-ingest/scripts/`
- Run scripts from the `scripts/` dir (so `import pwlib` works), passing
  absolute paths. Use the Bash tool with `python`.

## Before you start

1. Read `references/master-schema.md` (columns) and
   `references/payload-schema.md` (the `catalog.json` contract).
2. Read `references/pdf-reading-guide.md` — the per-brand table anatomy and the
   traps. **Read it before reading any PDF**; it names the mistakes that have
   already been made once, each with the page it was found on.
3. If the master does not exist:
   `python init_point_wiring_master.py "<abs>/pricing/point-wiring-master.xlsx"`
4. **Excel must be closed.** Every write fails on a file lock otherwise.

## Procedure

1. **Find the PDF**: newest file in `Point Wiring/incoming/`. If several, list
   them and ask which (or do them one at a time).
2. **Plan the read**: `python pdf_pages.py "<pdf>" --plan` gives the page count,
   a batch plan, and tells you whether the list is scanned. `--wef` scans for a
   printed effective date.
   **Two of the three lists loaded so far print NO date at all.** If the list
   does not print one, **ask the user** and record how the date was decided in
   `date_basis` — never let an inferred date look like a printed one.
3. **Read the PDF.** A list with no text layer must be rasterized
   (`--rasterize "1-3" "<scratch>" --dpi 190`) and read visually. A list with a
   text layer can be read deterministically, but check the reading order first:
   Legrand's is scrambled and needs a coordinate parser.
4. **Resolve the brand** against the `brands` sheet. A new brand goes in with
   `python upsert_brands.py` — the only sanctioned writer for that sheet.
5. **Write the payload** to
   `Point Wiring/incoming/_staging/<brand>_catalog.json` per
   `references/payload-schema.md`. For a first ingest, write a generator under
   `Point Wiring/_initial-ingest/` instead of raw JSON — the transcription then
   stays reviewable and re-runnable (see `gen_precision.py` for a hand
   transcription, `gen_havells.py` for a deterministic one).
6. **Gate it**: `python validate_payload.py "<catalog.json>"`. Fix every ERROR
   before going further. Warnings are for a human to eyeball.
7. **Run, in order** (from `scripts/`):
   - `python backup_master.py "<master>" "<abs>/Point Wiring/_backups"`
   - `python migrate_schema.py "<master>"` — only if SCHEMA gained a column
   - `python append_catalog.py "<master>" "<catalog.json>"`
   - `python recompute_supersede.py "<master>"`
   - `python archive_pdf.py "<master>" "<pdf>" "<abs>/Point Wiring/price-lists" "<Brand>" "<YYYY-MM-DD>" <rows> <PRICE_BASIS> <DATE_BASIS> <SOURCE_KIND> "notes"`
8. **Check**: `python spot_check.py "<master>" --anchors`. Anchors must pass;
   integrity checks must be OK.
9. **Report**: brand, effective date **and how it was decided**, the price
   basis, rows by item class, anything you were unsure of, **what the list does
   NOT cover**, and the archived path.

## Querying what is loaded (read-only)

```bash
python find_wire.py    "<master>" --size 2.5 --family FR_LSH --colour R
python find_wire.py    "<master>" --families
python find_cable.py   "<master>" --cores 3 --size 2.5     # NOT single-core
python find_cable.py   "<master>" --pairs 10 | --class CABLE_LAN | --classes
python find_conduit.py "<master>" --od 25 --grade MMS
python find_conduit.py "<master>" --od 25 --class JUNCTION_BOX --ways 4
python find_module.py  "<master>" --class SWITCH --rating 6 --ways 1
python find_module.py  "<master>" --class BOX_METAL_FLUSH --fits 3
python find_module.py  "<master>" --code "6792 00"
python report_ingestion_log.py "<master>"
```

`find_wire.py` prints **both** the printed coil price and the derived rate per
metre — the coil price is what the list prints, the per-metre rate is what a
point costs against.

`find_module.py --fits N` finds a carrier whose module **range** contains N,
which is how the SOP's "1M backbox" resolves to the printed "1/2 Module" box.

**Discounts are never stored.** Pass `--discount <pct>` per query; without it
every figure is the printed price, and the net is labelled as not persisted.

## Rules & guardrails

- Always `backup_master.py` before writing.
- **Append-only**: never edit or delete existing rows. A newer list supersedes
  the old one by effective date, handled by `recompute_supersede.py`.
- **Idempotent**: re-ingesting the same list adds 0 rows. Verify this — it is
  the check that the book can never quietly double up.
- **Three lists, three kinds of price, and TWO of the three include tax.**
  Havells prints a **list price that INCLUDES GST** (`LIST_INCL_GST`); Legrand
  an **MRP that includes GST**; Precision a rate whose basis the document
  **does not state**. `price_basis` travels with every row. Never add or
  compare the three without converting.
- **An inferred basis is not a basis.** Havells was recorded `LIST_EX_GST` for
  a day because the 2-page extract's tables say only "as per Regular Terms &
  Conditions" and "List Price" was read as implying ex-tax. Page 8 of the full
  list — the terms page those words point at — says the opposite. **Read the
  page the tables refer to, or record that you could not.**
- **Never add tax silently**, and never assume a basis the page does not print.
- **The effective date is recorded with how it was decided** (`date_basis`).
  `PRINTED_WEF` is a fact; `TEAM_WORKBOOK`, `FILENAME`, `PDF_METADATA` and
  `USER_STATED` are not, and must stay visibly different.
- **A wrong date is worse than no date, because supersede is date-ordered.**
  Precision's excerpt printed no date and was dated as-on-today; the full
  book's cover says 05 Mar 2026. Appending the real book alongside would have
  let the INVENTED later date supersede the printed one. Use
  `retract_ingest.py`, not supersede, when rows describe a document that does
  not exist as recorded — an excerpt replaced by its original, or an inferred
  date since contradicted. Note too that `append_catalog.py` dedupes on
  `(brand, code, effective_date)`, so a metadata correction at the SAME date
  can never land from a re-ingest alone.
- **A schema addition needs `migrate_schema.py`.** `ensure_sheet()` is additive
  for whole sheets but leaves an existing sheet's headers alone, and
  `append_rows()` writes positionally. New columns go at the END of
  `SCHEMA["catalog"]`; the migration adds the header cells and refuses an
  insertion.
- **Record the list as printed.** Where a figure looks wrong, ingest it as
  printed and flag it in `notes`. Two genuine oddities are already in the book
  and must not be "fixed": Legrand's `6890 07` and `6890 08` are the same
  ₹170 at different module sizes, and Precision's ANGLE and THROUGH 2-way boxes
  are both ₹32.00.
- **A blank rate is legal and meaningful** — "listed but this document does not
  price it" is a different answer from "no such part". Keep the row.
- **Never invent a part number.** Where a supplier prints none, mint one with
  `pwlib.synth_code()` (leading `~`) and say so in `notes`. A `~` code must
  never be quoted at a supplier.
- **`item_class` is OUR taxonomy, and it is deliberately NOT part of a row's
  identity.** Reclassifying a part on a re-read must supersede the old row, not
  create a second live one. `spot_check.py` guards it.
- Report what a list does **not** cover. Silence is not zero.

## What the loaded lists do NOT cover

- **BEC and AKG** — the ₹106 and ₹280 per metre in the team's calculation
  workbook. **No price list exists for either brand.** Metal conduit itself is
  no longer out of scope: Precision folio 13 prices G.I. and M.S. conduit and
  folio 14 their fittings, so `find_conduit.py --material GI` returns real
  printed rates. But those are a DIFFERENT maker's, so a query naming BEC or
  AKG still refuses rather than answering with Precision's numbers.
- **Legrand is folios 234–241 only, Myrius range** — no Arteor, no Britzy, and
  **no MCBs, distribution boards, RCCBs or isolators**. A job needing those
  needs a different PDF. It is also the only brand still loaded from an
  excerpt, and the only one whose date is inferred rather than printed.
- **Precision is COMPLETE** — all 26 pages, Sr 1–560, loaded 2026-07-30. The
  basis is still `RATE_UNSTATED`, but that is now a CHECKED FACT rather than a
  gap: every page was read and the document carries no terms page at all, only
  a contact-details back cover.
- **Precision's DEEP junction box range stops at 32 mm.** There is no 40 or
  50 mm deep box; a query says so rather than coming back empty.
- **Havells is COMPLETE** — all 8 pages, loaded 2026-07-30. Beyond single-core
  FR / FR-LSH / HTR Home Shield it prices multicore (2–19 core), telecom by
  pairs, flat submersible, co-axial, CCS co-axial, CCTV, speaker and UTP
  Cat-6 — which closes three gaps the team's own workbook leaves blank. Still
  absent: HRFR and armoured cable. Use `find_cable.py` for these; `find_wire.py`
  deliberately cannot return them, because a lookup for "2.5 sq.mm wire" must
  never answer with a 3-core sheathed cable at 3x the rate.
- **Havells mentions a 200 m coil but does not price it** — 90 m, 180 m, 305 m
  and 1000 m are priced.

## Open question for the team

**The workbook's "FRLSH HAVELLS WIRE" table is not all FR-LSH.** Its 2.5 sq.mm
figure (76.0833 = 13695/180) is the **FR-LSH** price, but 1.0, 1.5, 4.0 and
6.0 sq.mm (31.61, 46.11, 112.78, 169.11) are all taken from the plain **FR**
table. Both families are in the book, priced as printed. Which one the team
intends to quote is a commercial decision, not ours — ask before the point-rate
builder picks a default. `Point Wiring/workbook-vs-pricebook.md` shows the
comparison.
