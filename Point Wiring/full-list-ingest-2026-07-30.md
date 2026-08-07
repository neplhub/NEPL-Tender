# Full Havells and Precision price lists — ingest report, 30 Jul 2026

The two PDFs in `Point Wiring/price-lists/30-07-26/` are the **complete**
documents. The book had been started from excerpts of both: 2 pages of the
8-page Havells list, and 3 folios of the 26-page Precision book.

**The book went from 496 parts to 1,052.** Every one of the original 496 rows
is still present at exactly the same price — verified by diffing the pre-ingest
backup against the result: **0 rate changes, 0 rows lost.** The 556 new rows
are pure additions.

| brand | before | after | effective | price basis |
|---|---|---|---|---|
| HAVELLS | 32 | **167** | 08-01-2026 *(printed)* | `LIST_EX_GST` → **`LIST_INCL_GST`** |
| PRECISION | 139 | **560** | *30-07-2026 (assumed)* → **05-03-2026 (printed)** | `RATE_UNSTATED` (unchanged) |
| LEGRAND | 325 | 325 | 01-04-2026 (team workbook) | `MRP_INCL_GST` (untouched) |

---

## Three findings that change what the book means

### 1. Havells' prices INCLUDE GST — they were recorded as ex-GST

Page 8 of the full list is the *"Regular Terms & Conditions"* that every price
table refers to. It states:

> Prices are in Indian ₹.
> **The List prices are inclusive of GST.**
> This List Price supercedes all our previous Price Lists.

The 2-page extract stopped at the tables, whose only note is "as per Regular
Terms & Conditions" — so the basis had been inferred as ex-GST from the words
"List Price". That inference was wrong.

**Why it matters commercially.** A trade discount taken off a tax-inclusive
figure recovers materially less than the same percentage off an ex-tax one, and
every wire rate the point-wiring calculation derives from these coil prices
inherits the difference. At an 18% GST rate the tax-exclusive value of a
₹8,300 coil is ₹7,034, not ₹8,300 — a 15% gap on the base the discount applies
to.

`LIST_INCL_GST` was added as its own `price_basis` rather than folded into
`MRP_INCL_GST`, because it is a **list** price with a trade discount behind it,
which an MRP is not. Nothing currently loaded uses `LIST_EX_GST` any more.

**This is worth confirming with Havells or the distributor** before it feeds a
quote — it is their own printed sentence, but it is unusual for a trade list
and it is the single most expensive field in the category.

### 2. Precision's effective date is printed on the cover

The cover — folio 01, absent from the excerpt — reads **"PRICE LIST MAR 05,
2026"**. The excerpt printed no date anywhere and had been dated as-on-today
(30-07-2026) on instruction, with the filename (05.03.2026) and the PDF
metadata title ("04 MARCH 2026") recorded as rejected clues. The cover settles
it and agrees with the filename; the metadata was the odd one out.

The invented date could not simply be superseded. `recompute_supersede.py`
picks the live row by **newest** effective date, so 30-07-2026 would have won
over the real 05-03-2026 and marked the genuine document as history. The
excerpt was therefore **retracted** — see below.

### 3. G.I. and M.S. metal conduit ARE priced, by Precision

Folio 13 prices metal conduit per metre (Sr 350–359) and folio 14 its fittings
(Sr 360–383):

| size | G.I. `PGIC` | M.S. `PMSC` |
|---|---|---|
| 20 mm | ₹265.00 /m | ₹170.00 /m |
| 25 mm | ₹320.00 /m | ₹210.00 /m |
| 32 mm | ₹490.00 /m | ₹300.00 /m |
| 40 mm | ₹760.00 /m | ₹500.00 /m |
| 50 mm | ₹860.00 /m | ₹650.00 /m |

Metal conduit had been ruled **out of scope** — but that rule rested entirely
on the fact that *no price list existed for it*. That premise is gone, so the
rule went with it: `CONDUIT_MATERIALS` gained `GI` and `MS`, `find_conduit.py`
answers the query, and `spot_check.py` now asserts the 10 pipes are **present**
and each names its source document (it previously asserted the opposite).

**What is still missing is a list for BEC or AKG** — the two brands the team's
own calculation workbook names, at ₹106/m (MS) and ₹280/m (GI). Precision is a
different maker, so a query naming BEC or AKG still refuses rather than
answering with Precision's numbers.

**Note the gap against the team's working figures:** the workbook carries MS at
₹106/m where Precision prints ₹170/m at 20 mm, and GI at ₹280/m where Precision
prints ₹265/m. Whether the team wants to switch to Precision's metal conduit or
keep sourcing from BEC/AKG is a commercial decision, not one this book can make.
Until then, `point-wiring-calculation` still substitutes PVC and says so.

---

## What the retraction did, and why it was not a supersede

Both prior ingests described **a document that does not exist as recorded** — an
excerpt now replaced by its original, and in Precision's case under a date the
document does not carry. Keeping them would have kept a falsehood queryable.

A new `retract_ingest.py` removes those catalog rows and marks the
`ingestion_log` entry `RETRACTED` **with the reason** — the log row is kept, not
deleted, so "which list, which date" still shows that this happened. The two
withdrawn PDFs moved to `price-lists/<BRAND>/_retracted/` with a README, freeing
the canonical filename for the real document.

Two mechanics made this necessary rather than optional:

- `append_catalog.py` dedupes on `(brand, product_code_norm, effective_date)`.
  Re-ingesting Havells at the *same* date with a corrected basis would have
  skipped all 32 rows and silently kept the wrong basis.
- Supersede is date-ordered, so Precision's invented later date would have
  beaten the printed one.

`report_ingestion_log.py` had a matching defect and was fixed: it picked the
newest log entry by date, which showed the **retracted** Precision entry as
current and demoted the real book to "history".

---

## What else the full documents added

**Havells pages 4–6 — 135 rows, six cable shapes the book did not have:**
multicore round sheathed flexible 2–19 core (93), telecom switchboard by pairs
(14), flat submersible (8), co-axial TV and CCS co-axial (8), UTP Cat-6 LAN (6),
CCTV (3), speaker (3).

**Three of these close gaps in the team's own calculation workbook**, which
lists Cat-6, CCTV and speaker cable with the price left blank.

These are separate `item_class` values and a separate finder (`find_cable.py`),
never returned by `find_wire.py`. A point-wiring lookup for "2.5 sq.mm wire"
must return the single-core house wire at ₹73.11/m, never the 3-core sheathed
cable at ₹225.76/m — a 3× error that would look entirely plausible on a costing
sheet.

**Precision folios 03, 04, 06, 08, 09, 11, 13, 14, 16, 17, 19, 21, 22, 24 —
421 rows:** 110 further junction boxes (branch U/Y/H, back-outlet, with and
without lid, PP), circular lids, extension rings, end caps, bush adaptors,
elbows, tees, inspection fittings, adaptable boxes, surface and flush switch
boxes, **fan boxes** (directly relevant to a fan point), solvent cement,
insulation tape, bending springs, IP67 all-weather boxes, PG glands, metal
conduit and fittings, mini/maxi trunking and its fittings, panel trunking,
corrugated and steel flexible conduit, and cable ties.

---

## Two oddities recorded as printed, never "fixed"

- **Havells prints `WSMFDSKGD4X5`** for 19-core 4.00 sq.mm. The code's size
  field decodes to 4.5 where its 14- and 16-core siblings are `…4X0`, and the
  table has no 4.5 sq.mm row. A typo in their list. The code cross-check
  surfaced it rather than normalising it away; it is stored as printed with a
  note. **Worth querying with Havells before ordering that one.**
- **Precision's bending springs print three gauges at identical rates** —
  light, medium and heavy are all ₹265.00 at 20 mm and ₹351.50 at 25 mm.

---

## Verification

Four gates, all passing:

1. `pwlib.py` **132/132** self-test (was 120); `pointlib` 161/161,
   `pointcalc` 95/95 in the downstream calculation skill.
2. `init_point_wiring_master.py` refuses to overwrite.
3. **38/38 golden anchors** and **14/14 integrity checks** (two new ones pin the
   metal-conduit reversal).
4. Re-running both appenders adds **+0 rows**; `migrate_schema.py` reports the
   master up to date.

Two further checks guard the 560-row vision transcription, since Precision has
no text layer at all:

- **Every Sr.No. 1–560 must appear exactly once.** A whole table skipped or read
  twice is the failure worth guarding hardest on a list that cannot be parsed.
- **The first printed dimension of every row must appear in that row's own
  product code** — 421/421 passed. This is what catches a transposed digit.

The cable, panel, termination and earthing categories are untouched:
`termlib` 58/58, `earthlib` 91/91, `glandlib` 99/99, `luglib` 75/75.
`validate_point_calc.py` still reports **0 unexplained** differences.

---

## Open with the team

1. **Confirm the Havells GST basis.** Their terms page says list prices include
   GST. If that is right, any discount already being applied to these figures is
   being taken off a tax-inclusive base.
2. **Metal conduit sourcing.** Precision's rates are now available and differ
   from the workbook's BEC/AKG figures in both directions. Which maker should
   the calculation quote?
3. **`WSMFDSKGD4X5`** — likely a typo for `…D4X0`.
4. **Legrand is now the only brand still loaded from an excerpt** (folios
   234–241, Myrius only) and the only one whose effective date is inferred
   rather than printed. If a full Legrand list exists, the same treatment would
   settle its date and extend its coverage.
