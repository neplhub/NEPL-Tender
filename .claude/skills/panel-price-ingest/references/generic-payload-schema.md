# Generic (vision) ingest — the catalog.json / adders.json contract

This is the payload Claude writes when reading **any non-Schneider** price list by
eye (ABB, Legrand, Siemens, L&K, meters, capacitors, fuses …). Schneider keeps its
deterministic `extract_schneider.py` fast path; every other brand comes through
here. The payload is loaded by the **unchanged** `append_catalog.py` /
`append_adders.py`, so the shape below is exactly what those scripts read.

Read the PDF in the page batches `pdf_pages.py --plan` prints (≤ ~15 pages/read so
each Read call stays within the page limit). Accumulate rows across batches into
one `catalog.json`.

## `catalog.json`

```json
{
  "brand": "ABB",
  "effective_date": "2026-02-10",
  "source_pdf": "ABB_EP_Pricelist eff 10.02.2026 (LR) 1.pdf",
  "rows": [
    {
      "model": "XT1B160TMD160",
      "family": "Tmax XT",
      "description": "XT1B 160 TMD 160-1600 3P MCCB, Icu 18kA @415V",
      "mrp": 12345,
      "pole_variant": "3P",
      "rating_a": 160, "poles": 3, "icu_ka": 18,
      "trip_type": "TM",
      "source_page": 42,
      "notes": ""
    }
  ]
}
```

### Payload-level (all three required)
- **`brand`** — the manufacturer's canonical name in CAPS (`ABB`, `LEGRAND`,
  `SIEMENS`, `LAURITZ KNUDSEN`, `ELMEASURE`, `EPCOS`, `TEKNIC`, `FUSE`, `EXCEL`,
  `SUBODHAN`). Use the same string in `archive_pdf.py` and `upsert_makes.py`.
- **`effective_date`** — `YYYY-MM-DD`, taken from the list's own **W.E.F. / "with
  effect from" / "effective"** line (confirm with `pdf_pages.py --wef`, verify
  visually on the cover). **If the list prints no date anywhere, STOP and ASK the
  user — never invent or guess one.**
- **`source_pdf`** — the original filename.

### Per row
Required:
- **`model`** — the orderable catalogue/reference number **exactly as printed**
  (keep suffixes and separators; `norm_model` canonicalises for matching but the
  raw string is stored). A row with no model is refused by the appender.
- **`source_page`** — the 1-based PDF page the row came from. Every row must cite
  its page (this is the audit trail that makes vision reading trustworthy).

Strongly wanted:
- **`description`** — the printed product description (≤200 chars kept).
- **`mrp`** — the list price as a number, **ex-GST, no discount**. Use **`null`**
  (not `0`, not `"-"`, not `"On Request"`) when the list prints "On Request" / "-"
  / blank. `null` = *listed but this list does not price it*, which is a real,
  different answer from *no such part*. Any number must be `0 < mrp < 50,000,000`.

Spec fields (fill what the row/table states, else omit or `null` — the appender
stores them as-is; they help later lookup but nothing is invented):
- `family` — the product line / section heading (`Tmax XT`, `SDMCB`, `3VA`,
  `SENTINEL`). Stored in both `family` and `price_list`.
- `frame` — a breaker's frame, or for an accessory the frame(s) it fits.
- `pole_variant` — `1P` / `2P` / `3P` / `4P` / `TP` / `FP`. When a printed line
  tabulates 3P and 4P side by side with different prices, **split it into two rows**
  (grain = one orderable part), each with its own `pole_variant` and `mrp`.
- `rating_a`, `poles`, `icu_ka`, `trip_type` (`TM`/`MP`), `trip_setting`
  (`ADJ`/`FIXED`), `curve` (`B`/`C`/`D`), `voltage`, `uom` (default `Rs/no`).
- `col_label` — the raw column header the price sat under (e.g. a discount-group
  code); keep it for audit.
- `notes` — anything a reviewer should know: `"OCR from scanned page"`,
  `"discount group C"`, `"low confidence — dense table"`.

### Stamped by the script — do NOT put these in the payload
`catalog_id`, `model_norm`, `ingested_at`, `superseded`, `superseded_by`. The
appender derives `catalog_id` (brand-prefixed), normalises the model, timestamps,
and `recompute_supersede.py` sets the supersede flags.

## `adders.json` (only if the brand publishes compositional pricing)

Some lists price a base reference and give variants as arithmetic (Schneider's ENW
ACB trip units: "replace 6S by 6A, Add ₹13,930"). If a brand does the same, emit:

```json
[
  {"family": "…", "base_suffix": "…", "target_suffix": "…",
   "operation": "ADD", "amount": 13930, "effective_date": "YYYY-MM-DD",
   "source_page": 210, "notes": ""}
]
```
Most component lists have **no** adders — omit the file. `append_adders.py` is
idempotent.

## Conventions (same as the rest of the system)
- **MRP, ex-GST, list price only.** Discounts are per-project and never folded in.
  If a brand publishes *only* net-of-discount prices, flag it and ask — don't store
  a guessed list price.
- **Propose, don't assert.** A row you are unsure of gets a `notes` flag, not a
  silent guess. A confident wrong price is the only unacceptable outcome.
- **Empty `mrp` is deliberate** — see above.
- Validate before loading: `python validate_payload.py "<staging>/catalog.json"`.
