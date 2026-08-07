# Multi-brand price-list ingest — resume checklist

## STATUS 2026-07-17 (early hours): LEGRAND LOADED (LOG-0006, 7,037 rows, 2026-07-16
## user-set date, GST-INCLUSIVE flagged). SIEMENS LOADED (LOG-0007, 5,899 rows + 4
## 3WT/3WJ adder rules, 2025-12-01; 4 cross-section price conflicts noted in log,
## kept value verified vs p50). Master = 19,722 parts / 7 brands, all spot-checks 7/7.
## L&K wave hit a sustained API-overload window (529s): ALL chunks failed before
## writing part-files. L&K chunks to (re)launch when service recovers:
##   ESP (8): 1-20 (+cover date task), 21-40, 41-60, 61-80, 81-100, 101-120, 121-140, 141-156
##   SIG (2): 1-24 (+cover date task; a dying reader said "date found on cover" - recheck), 25-48
##   parts go to "LAURITZ KNUDSEN/parts_esp" and "parts_sig"; merge SEPARATELY into
##   two payloads (ESP eff 2026-06-01; SIG date from cover, else ask user);
##   anchors: _staging/LAURITZ KNUDSEN/lk-known.json (from my read of ESP p13).
## Then: ELMEASURE (4 chunks), FUSE (2, eff 2026-03-16 confirm cover), TECKNIC (3).

Paused 2026-07-16 at the user's request, mid-ABB. Everything below is exact state;
nothing touches the master until the steps under "Next" are run.

## Already LOADED into panels/panel-master.xlsx (verified: +0 on re-append, Schneider anchors 19/19)
| brand | effective_date | rows | note |
|---|---|---|---|
| SCHNEIDER | 2026-06-10 | 2129 | pre-existing |
| SUBODHAN | 2026-04-01 | 65 | capacitors Rs/kVAr; reactors/TSM/PF ctrl per unit |
| EPCOS | 2026-05-01 | 23 | dealer rate sheet (Everest->Nutanvij), flagged not-MRP |
| EXCEL | 2021-08-04 | 2 | STALE 2021 Cameo quotation, warning notes; renew |
All three archived under panels/price-lists/<Brand>/ and in ingestion_log (LOG-0002..4).
makes sheet: EPCOS/EXCEL promoted, aliases stripped from SUBODHAN/REPUTED placeholders.

## Infrastructure (all built, smoke-tested — in .claude/skills/panel-price-ingest/scripts/)
pdf_pages.py (plan/wef/rasterize; poppler absent on this machine so ALL vision reading
goes via --rasterize to PNG), validate_payload.py, spot_check.py, upsert_makes.py,
report_ingestion_log.py, merge_payload.py. Payload contract:
references/generic-payload-schema.md. Pricing engine fenced to SCHNEIDER in
panel-boq-pricing/scripts/fill_panel_sheet.py::load_catalog (PRICING_BRAND).

## ABB — DONE (2026-07-16): +4,567 rows loaded (3,554 priced, 1,013 Upon-Request null),
## 57 in-payload dups skipped, 7/7 spot-check vs independent read of p101, +0 on re-append,
## Schneider anchors 19/19, archived ABB_2026-02-10.pdf, LOG-0005, make registered.
## Resume point is now LEGRAND (page map below). Historical detail follows:
## ABB — was in flight (reading done except one part)
- Source: Documents/Darshna Shah/ALL PRISE LIST/ABB/ABB_EP_Pricelist eff 10.02.2026 (LR) 1.pdf
- effective_date 2026-02-10 (cover W.E.F., cross-checked)
- 169 price pages split across 9 reader chunks -> parts in _staging/ABB/parts/
- ALL 9 parts present (reading COMPLETE, ~4,600 rows): rows_p024, p050, p083, p113,
  p142, p169, p203, p242, p300. Nothing loaded yet — resume at the merge step below.
- Spot-check anchors (from MY independent read of p101): _staging/ABB/abb-known.json
- Extra check planned: independently re-verify 2-3 rows of the SB200M MCB tables
  (pages 193-198) — that reader derived codes from the tables' regular pattern.

### Next commands for ABB (from panel-price-ingest/scripts/)
```
python merge_payload.py "<abs>/panels/incoming/_staging/ABB/parts" "ABB" "2026-02-10" \
    "ABB_EP_Pricelist eff 10.02.2026 (LR) 1.pdf" "<abs>/panels/incoming/_staging/ABB/catalog.json"
python validate_payload.py "<abs>/panels/incoming/_staging/ABB/catalog.json"
python backup_master.py "<master>" "<abs>/panels/_backups"
python append_catalog.py "<master>" "<staging>/ABB/catalog.json"
python recompute_supersede.py "<master>"
python archive_pdf.py "<master>" "<abb pdf>" "<abs>/panels/price-lists" "ABB" "2026-02-10" <rows> 0 TRUE "EP price list; many ranges Upon Request (null mrp)"
python upsert_makes.py "<master>" --set "ABB" --has-price-list TRUE --is-schneider FALSE --notes "switchgear/LV full book" 
python spot_check.py "<master>" "ABB" "<staging>/ABB/abb-known.json"
python append_catalog.py "<master>" "<staging>/ABB/catalog.json"   # expect +0
```

## PAUSE 2 (2026-07-16 evening, token budget): LEGRAND + SIEMENS reading waves were
## STOPPED MID-READ — no part-files were written, so BOTH books need their reader
## waves relaunched from scratch using the chunk maps below. Everything else stands.
## Prepared and saved before the pause:
##  - _staging/LEGRAND/legrand-known.json  — 7 spot-check anchors from MY read of p57
##    (DPX3 250 S2 MCCBs: 420635 @ 51350 ... 420649 @ 100080)
##  - _staging/SIEMENS/siemens-known.json  — 7 anchors from MY read of p145
##    (SENTRON 3VM: 3VM1196-3EE32-0AA0 @ 15240 ... 3VM1450-5GE42-0AA0 @ 133845)
##  - LEGRAND PRICES ARE GST-INCLUSIVE ("MRP - inclusive of all taxes incl GST" printed
##    on the pages) — archive with ex_gst=FALSE + a note; never convert, record as printed.
##    Blue-square marker = "Price available on request" -> mrp null. Cat.Nos printed
##    "4206 35" -> stored "420635".
##  - LEGRAND effective date: cover says only "PRICELIST 2026" — front-matter check was
##    cut short; if the readers find no printed effective date, ASK THE USER at load time.
##  - SIEMENS effective date CONFIRMED on page footers: "Price List Eff. 01.12.2025".
##  - Reader chunk maps (relaunch one agent per line, same prompt template as ABB):
##    LEG A1: 10,16,23-29,32,34-37,42-46 (+front-matter date check on 2-9)
##    LEG A2: 47-65 | A3: 66-67,70-75,83,86-92,94-96 | A4: 97-105,107-109,111-114,116-118
##    A5: 119-121,123-125,127,130,132-134,136-138,142,146,151,154-155 | A6: 156-171,175,179-180
##    A7: 181-189,193,202-210 | A8: 211-219,224-229,234-237 | A9: 238-241,244-255,258-260
##    A10: 261-263,266-273,278-281,284-286,296 | A11: 299,301,303,305,309-311,321-325,331-337
##    A12: 338-345,347,349,354-356,360
##    SIE A1: 5-7,9-11,14-20,22-28 | A2: 29-38,45,47-51,53-55,57 | A3: 58-61,64-66,68,71-76,78-80,82-84
##    A4: 86-88,92,94,96-100,103-104,110-111,114,120,123-124,127-128 | A5: 133-136,138-140,143-148,151-155,157,159
##    A6: 160,162-164,167,169-172,175-180,182,187,191-192,194 | A7: 195-198,201,208,210,212-216,220-225,232,234
##    A8: 235-236,238,240-246,254-256,259-263,265-266 | A9: 268-270,273-274,276-281,283-284,299,301,304,313-316
##    A10: 318-320,322-324,326-331,333-334,338-339
##  - Also computed: ELMEASURE 39 price pages (7-9,11,13-18 | 19-28 | 29-36,40-41 | 42,61-64,66-69),
##    FUSE 20 (4,6-14 | 15-23,25; w.e.f. 2026-03-16 per filename — confirm on cover),
##    TECKNIC 40 (4-16,18 | 19,22-34 | 35-36,39,41-45,47-50).

## Remaining brands (page maps already computed)
- LEGRAND main-price-list-2026.pdf: 360pp, 223 price pages:
  10,16,23-29,32,34-37,42-67,70-75,83,86-92,94-105,107-109,111-114,116-121,123-125,127,130,132-134,136-138,142,146,151,154-171,175,179-189,193,202-219,224-229,234-241,244-255,258-263,266-273,278-281,284-286,296,299,301,303,305,309-311,321-325,331-345,347,349,354-356,360
  (effective date: check cover, filename says 2026)
- SIEMENS: use ONLY "ALL - SIEMENS PRICE LIST - 2025-26.pdf" (340pp, 196 price pages).
  The LVCP file is byte-identical to its pages 1-116 — do NOT ingest separately.
  All sections say W.E.F. 1-Dec-2025 -> effective_date 2025-12-01. Price pages:
  5-7,9-11,14-20,22-38,45,47-51,53-55,57-61,64-66,68,71-76,78-80,82-84,86-88,92,94,96-100,103-104,110-111,114,120,123-124,127-128,133-136,138-140,143-148,151-155,157,159-160,162-164,167,169-172,175-180,182,187,191-192,194-198,201,208,210,212-216,220-225,232,234-236,238,240-246,254-256,259-263,265-266,268-270,273-274,276-281,283-284,299,301,304,313-316,318-320,322-324,326-331,333-334,338-339
- L&K (LAURITZ KNUDSEN): image-based, text heuristics useless — read EVERY page
  visually. ESP book 156pp + Industrial Signaling 48pp. Footer date 01.06.2026 ->
  effective_date 2026-06-01 (confirm on cover). Printed page no. = PDF page - 7 (ESP);
  always use PDF page for source_page. Two ingests, same brand, different families.
- ELMEASURE (70pp), FUSE "Pricelist w.e.f. 16th March'2026.pdf" (28pp -> 2026-03-16),
  TECKNIC (51pp): text-based; map price pages with the L.P./MRP regex first.

## Method (proven)
9-agent parallel waves; each agent rasterizes its pages (170dpi, 250 on retry), reads
PNGs, writes rows_pNNN.json part-files; merge_payload -> validate -> load chain.
Row contract per references/generic-payload-schema.md (null mrp for Upon Request,
Indian digit grouping, split 3P/4P, source_page mandatory, coil-voltage placeholders
stripped with note).
