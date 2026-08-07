# BOQ section / cable detection (how `price_tender.py` reads a BOQ)

The goal: find cable line items on any sheet of any BOQ **without hardcoding row
numbers**, and attach the correct spec to each.

## 1. Find the working sheets
For every sheet, scan the first ~20 rows for a header row that contains
`DESCRIPTION` + `UNIT` + `QUANTITY` (case-insensitive). Sheets without such a
row are skipped (summaries, notes). Cables may appear on several sheets (e.g.
`10.1 NON-CR` and `10.2 CR`) — all are processed.

## 2. Walk rows, tracking spec + category
- A row with **text but no unit and no quantity** is a header.
  - If it contains spec words (`kV`, conductor, XLPE/PVC, armour, FRLS/LSZH/LSHF,
    insulated, sheath) it is a **spec header** → it REPLACES the current spec
    (the spec is re-parsed fresh; fields not mentioned become blank and will be
    taken from the item line if present there).
  - If it's a short category label (`Power Cables`, `Control Cables`, `Lighting
    Cables`, …) it sets the current **category** (used for product_type and
    exclusions) but does not change the spec.
- A row with a unit/quantity whose description parses to **cores × size** is a
  **cable item**. Its spec = the item line's own words (which win) merged over
  the inherited section spec. This matters because some BOQs put the full spec on
  the item line itself (e.g. the MV row `6.6kV, 3C x 240 … Al … armoured Cable`).

## 3. product_type
- grade > 1.1kV (`3.3/6.6/11/22/33kV`) → `HT`
- current category mentions "control" → `CONTROL`
- otherwise → `LT_POWER`

`CONTROL` rate lookups fall back to `LT_POWER` when the size isn't in the control
table (control cables ≥4mm² are listed under power) — the loading still uses the
control loading.

## 4. What is NOT priced (→ N/A with a reason)
Checked in this order: composite/building wire (`+` or `nR` runs) → fibre/FO →
earthing/flexible "Green" wires → termination/gland/lug/joint → tray/conduit/
support/sealing → wiring works → "FRLS Wire" building wire → non-length unit
(e.g. `Nos.`). Anything that passes all these but finds no rate in any list is
N/A "no matching rate in any ingested price list".

## 5. Output columns (dynamic)
After the last used column on each sheet: **3 columns per brand that has a price
list** — `<Brand> Base Rate (Rs./m)`, `<Brand> Loaded Rate (Rs./m)`, `<Brand>
Confidence` — plus one shared `Cable Pricing Note` column. Brands without a price
list are omitted (and named in the report). A priced copy is written to
`tenders/priced/<name>_PRICED.xlsx`; the original is never modified.
