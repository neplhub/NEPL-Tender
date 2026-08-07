---
name: tender-cable-pricing
description: >-
  Price the cable line items in a tender BOQ (Bill of Quantity .xlsx) against the
  Excel price master across all brands that have a price list. Use whenever the
  user drops a BOQ into tenders/incoming or says "get the cable pricing for this
  tender", "price the cables in this BOQ", "fill cable rates", "rate the cables",
  "cable pricing for <tender>", or wants base + FRLS-loaded rates with confidence
  scores added to a Bill of Quantity. Detects cable sheets and sections
  dynamically (never hardcodes rows), inherits section-header specs, looks up
  rates deterministically, and flags non-cable items as N/A. Pairs with the
  cable-price-ingest skill that builds the price master.
---

# Tender cable pricing

Fills a BOQ's cable items with base + loaded rates + confidence for every brand
that has an ingested price list, and writes a report. Deterministic lookup
against `pricing/cable-price-master.xlsx` — no guessing of prices.

## Paths (this project)
- Price master: `pricing/cable-price-master.xlsx`
- Tender drop-box: `tenders/incoming/`  →  output: `tenders/priced/`
- Approved makes: `config/make-list.xlsx`
- Scripts: `.claude/skills/tender-cable-pricing/scripts/` (run from here so
  `import pricelib` / `import price_tender` work).

## Before you start
Read `references/section-detection.md`, `references/normalization.md`, and
`references/confidence-rules.md` so detection, the variant key, and the scoring
match the price master.

## Procedure
1. **Find the BOQ**: newest `.xlsx` in `tenders/incoming/` (ask if several).
2. **Dry-run first** (recommended) to show the user what was detected before
   writing anything:
   `python detect_cable_items.py "<boq.xlsx>" "<...>/pricing/cable-price-master.xlsx"`
   Review: priceable items vs N/A and their classification.
3. **Price it**:
   ```
   python price_tender.py "<boq.xlsx>" "<...>/pricing/cable-price-master.xlsx" \
       "<...>/tenders/priced" --make-list "<...>/config/make-list.xlsx"
   ```
   This writes `tenders/priced/<name>_PRICED.xlsx` (original untouched) and
   `<name>_pricing_report.md`.
4. **Report back** to the user: items priced, N/A count + reasons, items needing
   review (confidence < 100%), and approved makes (MAKE LIST) that still have no
   price list. Mention rates are ex-GST and loaded rates use published FRLS
   loadings.

## What it does
- Auto-detects **every** sheet with a BOQ layout (e.g. 10.1 and 10.2) — no
  hardcoded rows.
- 3 dynamic columns per brand-with-a-list: Base, Loaded, Confidence, plus a
  shared `Cable Pricing Note`.
- Confidence: 100% exact LT power, 90% control, 60% HT/MV, N/A otherwise (see
  `references/confidence-rules.md`).
- Excludes terminations, glands, FO, earthing/flexible wires, building (FRLS)
  wires, trays/conduits, and wiring works — each with a reason.

## Guardrails
- Never modifies the incoming BOQ — always writes a `_PRICED` copy.
- If a tender needs full **LSZH (zero-halogen)** rather than FR low-smoke,
  tell the user (loadings differ a lot) before relying on the loaded column.
- If a brand in the MAKE LIST has no price list yet, its columns are omitted and
  it's named in the report — ingest its list first with `cable-price-ingest`.
