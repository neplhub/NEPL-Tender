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
- The job: `clients/<CLIENT>/<JOB>/` — see below. (Tenders from before
  2026-08-07: `tenders/incoming/` → `tenders/priced/`.)
- Approved makes: `config/make-list.xlsx`
- Scripts: `.claude/skills/tender-cable-pricing/scripts/` (run from here so
  `import pricelib` / `import price_tender` work).

## Where this job lives

Every new client job lives in one folder, and this skill only ever writes inside
it:

```
clients/<CLIENT>/<TENDER OR JOB>/
  Input/             what the client sent, verbatim. Nothing writes here.
  Working/<kind>/    where this skill runs, and re-runs. `_backups/` lands here.
  Output/<kind>/     what we send. Written by promote.py and by nothing else.
```

This skill's folder is **`Cables`**.

No job folder yet? Set it up first (safe to run again):

```bash
# from .claude/skills/client-workspace/scripts/
python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>"
```

Three rules:

1. **Run every command below against the copy in `Working/Cables/`** — never
   `Input/`, never `Output/`.
2. **A file in Working carries no version number.** Version numbers exist only in
   Output.
3. **To send it, promote it — never copy by hand:**
   ```bash
   python promote.py "<abs>/clients/<CLIENT>/<JOB>" cables
   ```
   It picks the next R number, copies the sheet **and its report** under one name,
   and records it in `workspace.json`. A revised version is: run the pricing again
   on the same Working file, then promote again.

`price_tender.py`'s third argument is the output folder, and it must be
`Working/Cables/` — **never `Output/`**. It writes both the priced sheet and its
report there, and it has no flag to move or suppress the report: the file name is
always `<BOQ name>_pricing_report.md`.

Jobs made before 2026-08-07 stay exactly where they are — `tenders/priced/`,
`cables/Categorized/`, `panels/jobs/`, `Point Wiring/jobs/`. Do not migrate them;
several are reference files the accuracy checks point straight at.

## Before you start
Read `references/section-detection.md`, `references/normalization.md`, and
`references/confidence-rules.md` so detection, the variant key, and the scoring
match the price master.

## Procedure
1. **Find the BOQ**: the client's own file in `clients/<CLIENT>/<JOB>/Input/`
   (ask if several).
2. **Dry-run first** (recommended) to show the user what was detected before
   writing anything:
   `python detect_cable_items.py "<boq.xlsx>" "<...>/pricing/cable-price-master.xlsx"`
   Review: priceable items vs N/A and their classification.
3. **Price it**:
   ```
   python price_tender.py "<boq.xlsx>" "<...>/pricing/cable-price-master.xlsx" \
       "<job>/Working/Cables" --make-list "<...>/config/make-list.xlsx"
   ```
   This writes `Working/Cables/<name>_PRICED.xlsx` (the client's file untouched)
   and `<name>_pricing_report.md` beside it. Promote when it is ready to go out.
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

## Confidence rules added 2026-12-17 (user, all tenders)

- **HT cable at the earthed grade is exact.** An 11kV line is priced at the earthed grade
  (6.6UE/11E) at 100%. Only when the tender asks for the UNEARTHED grade ("UE grade",
  "unearthed", "(UE)") does it stay at 60% with a note to check.
- **2.5 / 1.5 sq mm Cu multi-core priced from the control table is exact.** Such sizes exist only
  in the control-cable table, so the line is priced as control cable at 100%.
