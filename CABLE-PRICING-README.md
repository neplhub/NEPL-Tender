# Cable Pricing System

A repeatable, deterministic workflow for pricing tender cables against
manufacturer price lists. No vector DB — a structured Excel catalog plus exact
lookup. Two skills do the work; you drive them with plain phrases.

## The two things you'll say

### 1. "new price uploaded"  →  ingest a price list
1. Drop the new/updated manufacturer price-list **PDF** into
   `pricing/incoming/`.
2. Tell me: **"new price uploaded"** (or "ingest this RR Kabel / KEI / Polycab
   price list", "update cable rates").
3. I read the PDF, normalize its rates + FRLS/LSZH loadings into
   `pricing/cable-price-master.xlsx` (stamped with brand + effective date), then rename
   and archive the PDF into `pricing/price-lists/<Brand>/`.

Price lists can change anytime — just drop the new one and say the phrase. Older
rates are kept and automatically superseded by the newer effective date, so past
tenders stay reproducible.

### 2. "get the cable pricing for this tender"  →  price a BOQ
1. Drop the tender **BOQ .xlsx** into `tenders/incoming/`.
2. Tell me: **"get the cable pricing for this tender"** (or "price the cables in
   this BOQ", "rate the cables").
3. I detect every cable item across all sheets, look up each against the master
   for every brand that has a price list, and write a priced copy to
   `tenders/priced/<name>_PRICED.xlsx` plus a `_pricing_report.md`.

For each brand I add 3 columns — **Base Rate**, **Loaded Rate** (with the FRLS/
FR-LSH loading applied), **Confidence** — plus a **Cable Pricing Note**.

## Confidence at a glance
- **100%** exact LT power cable (rate read straight from the table)
- **90%** control cable (grade/LSHF interpretation)
- **60%** HT/MV cable (earthed vs unearthed grade interpretation)
- **N/A** non-cable (building wire, FO, earthing wire, termination, tray) or no
  match — reason given in the note + report

## Good to know
- All rates are **ex-GST**; freight extra (as the price lists state).
- "FRLS-ZH" / "LSHF" are priced as the FR low-smoke loading. If a tender needs
  full **LSZH (zero-halogen)**, tell me — that loading is much higher.
- Approved makes (from `config/make-list.xlsx`): KEI, Polycab, KEC, HAVELLS, RR
  Kabel. Columns appear only for brands whose price list has been ingested; the
  rest are listed as "pending" in the report. **Ingested so far: RR Kabel,
  Polycab.**

## Folder map
```
pricing/incoming/        drop new price-list PDFs here
pricing/price-lists/     archived PDFs, per brand
pricing/cable-price-master.xlsx   the database (4 sheets: rates, loading_rules, brands, ingestion_log)
pricing/_backups/        auto backups before each master write
pricing/_initial-ingest/ how RR + Polycab were first loaded (reference)
tenders/incoming/        drop tender BOQs here
tenders/priced/          priced BOQ copies + reports
config/make-list.xlsx    approved-manufacturer list
.claude/skills/          the two skills (cable-price-ingest, tender-cable-pricing)
```

> **Note (2026-07-27):** the master used to be `pricing/price-master.xlsx`. It was renamed to
> `cable-price-master.xlsx` when a second, separate price book was added for **cable
> termination** — glands, shrouds and lugs — which lives in `termination/` and is loaded by the
> `termination-price-ingest` skill. Different data, different book: a cable is looked up by an
> exact description, a gland by which outside-diameter range it fits. Nothing about cable
> pricing changed.

## What's in the master today
820 rate rows + 14 loading rules across **RR Kabel** (eff. 2026-05-02) and
**Polycab** (eff. 2026-04-04): Cu/Al power (armoured + unarmoured), Cu control
(armoured + unarmoured), and HT 3-core Al (6.6/11/22/33 kV). Not yet ingested:
HT single-core, and Polycab's instrumentation / fire-survival / solar / RS-485
ranges — drop those pages in and say "new price uploaded" when you need them.
