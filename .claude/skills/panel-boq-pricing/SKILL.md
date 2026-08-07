---
name: panel-boq-pricing
description: Fill MODEL and MRP (plus a confidence score and remarks) on a panel BOM / costing sheet by looking each item up in the multi-brand panel price master. Use whenever the user shares a panel sheet (PCC / APFC / MCC / PDB / IMCC tabs) with ITEM DESCRIPTION and DESCRIPTION filled in and says "get the model and MRP", "fill the panel prices", "price this panel BOM", "get the MRP for these panel items", "fill in the models", or drops a panel costing sheet needing rates. Step 2 after panel-costing-build — point it at panels/jobs/<JOB>/COSTING/*.xlsx (older jobs: output/). Reads and writes either a local .xlsx or a Google Sheet. Routes every row by its MAKE column to that brand's slice of the master (Schneider hand-built profile; ABB and every other ingested brand via the generic ladder); makes with no ingested list and REPUTED/STD placeholders are reported N/A. Separate from the cable pricing system.
---

# Panel BOM pricing

Given a panel sheet with only `ITEM DESCRIPTION` and `DESCRIPTION`, derive
`MODEL` and `MRP` for every Schneider item, with a **confidence score** and a
**remark** on every row so the team can review rather than trust blindly.

## Paths (this project)

| What | Where |
|---|---|
| **The job** | **`clients/<CLIENT>/<JOB>/Working/Panels/DS-COSTING_<JOB>.xlsx`** — see below (jobs before 2026-08-07: `panels/jobs/<JOB>/COSTING/`, or `output/`) |
| Master | `panels/panel-master.xlsx` (built by `panel-price-ingest`) |
| Scripts | `.claude/skills/panel-boq-pricing/scripts/` |
| Reports | `panels/_validation/` |
| Credentials | `config/service-account.json` |

This is **step 2**. `panel-costing-build` wrote that workbook with `MODEL` and `MRP` left
blank; this skill fills them **in place** (see *Where the answers land*). Point it at the file
`panel-costing-build` produced and there is nothing else to wire up.

## Where this job lives

Every new client job lives in one folder, and this skill only ever writes inside
it:

```
clients/<CLIENT>/<TENDER OR JOB>/
  Input/             what the client sent, verbatim. Nothing writes here.
  Working/Panels/    DS-COSTING_<JOB>.xlsx  <- the SAME workbook the costing
                                               build produced. Filled in place.
                     `_backups/` lands here on its own
  Output/Panels/     what we send. Written by promote.py and by nothing else.
```

Three rules:

1. **Fill the workbook in `Working/Panels/`** — never one in `Input/`, never one
   in `Output/`. Filling in place is correct; Working is the only place to do it.
2. **A file in Working carries no version number.** The R number is added when it
   is sent, so the Working file is `DS-COSTING_<JOB>.xlsx` with no `_R0`.
3. **Promote once MODEL and MRP are filled** — that is the point at which the
   costing sheet becomes a deliverable:
   ```bash
   # from .claude/skills/client-workspace/scripts/
   python promote.py "<abs>/clients/<CLIENT>/<JOB>" panels
   ```
   A revised version is: fill it again on the same Working file, then promote
   again — it becomes the next R number.

`panels/panel-master.xlsx` is shared across every client and stays where it is.

Jobs made before 2026-08-07 stay exactly where they are — `panels/jobs/`,
`cables/Categorized/`, `Point Wiring/jobs/`, `tenders/priced/`. Do not migrate
them; several are reference files the accuracy checks point straight at.

Google Sheets I/O goes through **gspread + the service account**
`tender-categorize-sa@ne-electrical.iam.gserviceaccount.com` (the same one the
`tender-categorize` skill uses). The sheet must be shared with that address as
**Editor**. The `google-workspace` MCP server needs an interactive OAuth login and
is *not* usable from a script.

## Before you start

Read `references/confidence-rules.md` and `references/boq-structure.md`.

## A Google Sheet or a local .xlsx — either

The target can be a Sheet URL/id **or** a path to an `.xlsx`, and nothing else
changes. `sheetbackend.open_book()` decides from the target itself (a path that
exists and ends `.xlsx`/`.xlsm` is a workbook; anything else is a Sheet), so
there is no flag to forget. The pricing engine never knew where its grid came
from — it takes a list-of-lists and returns one — so only the I/O is swapped:

| | Google Sheet | local .xlsx |
|---|---|---|
| read/write | gspread + service account | openpyxl |
| styling | `format_panel_columns.py` (Sheets API) | `format_panel_xlsx.py` (openpyxl) |

The two formatters are **one spec with two renderers** — change one, change both.

`--tabs` defaults to **`auto`**: every tab carrying an `ITEM DESCRIPTION` header
is a BOM tab. The `-GA` drawings and `TOTAL` summaries have no such header, so
they exclude themselves — no name list to keep in step with a customer's tab
naming.

## Procedure

1. **Dry run first** — classifies every row, writes nothing:
   ```
   python detect_panel_items.py "<sheet url|id|.xlsx>" "<abs>/panels/panel-master.xlsx" \
       [--tabs PCC,APFC,MCC,PDB]
   ```
   Check the feeder blocks and the parent breaker attributed to each accessory.
2. **Fill**:
   ```
   python fill_panel_sheet.py "<sheet url|id|.xlsx>" "<abs>/panels/panel-master.xlsx" \
       [--tabs auto] [--validate] [--no-fill-native] \
       [--report "<abs>/panels/_validation/report.md"]
   ```
   `--validate` adds two extra columns comparing against models/MRPs a human
   already filled in — use it on a reference sheet, not on a blank one.

## Where the answers land

Two places, and which one is **decided by the sheet, not by a flag**:

- **The derived block** (`MODEL (auto)`, `MRP (auto)`, `Confidence`, `Remarks`)
  always goes past the last used column. This is the audit trail; it is never
  suppressed.
- **The sheet's own `MODEL` and `MRP` columns** are filled *only when they are
  empty*. A sheet the team filled by hand must never be overwritten — that is
  the whole reason the derived block lives out at the right. But a sheet that
  `panel-costing-build` produced has MODEL and MRP deliberately blank, waiting
  for exactly this step, and leaving them blank while the answer sits 10 columns
  away is not "safe", it is useless. Empty → fill. Non-empty → don't.
  `--no-fill-native` opts out entirely.
3. Every run prints the **anchor checks** (35 golden input→output assertions:
   19 Schneider + 10 ABB + 6 MAKE-routing).
   If any fail, stop and fix; do not ship the numbers.
4. Report coverage, and list the REVIEW rows with their reasons.

## What it does

- Finds the header row **by label**, never by row number (`SR. NO.` vs `SR.NO.`
  differs between tabs; the discount table in rows 1-13 must not be mistaken for
  it).
- Walks each feeder block carrying **section → feeder → parent breaker**.
- Places its columns **past the last used column of the tab** on the first run —
  measured across *all* rows, not the header row, because columns M-U hold the
  team's block subtotals and the header row stops at L.
- **On a re-run it overwrites its own block in place** (it looks for the
  `MODEL (auto)` header). Do not "fix" this into an append: appending after the
  last used column would append after the *previous run's* columns too, bolting a
  fresh copy of the block onto the sheet every time.
- **Formats what it wrote, every time** — `fill_panel_sheet.py` calls
  `format_panel_columns.apply()` at the end of the write. Six unstyled columns of
  raw text are not a usable deliverable, and leaving styling to a separate script
  means it gets forgotten on the next sheet. `--no-format` opts out.

## Formatting

`format_panel_columns.py` **samples the host tab's own style** (font, size, fill,
borders, alignment) from its `ITEM DESCRIPTION` column and clones it onto the
derived block. Nothing is hardcoded to one customer's sheet — point it at a
different BOM and the block picks up *that* BOM's look.

Two rules make that safe, and both were learned from a sheet it got wrong:

- **Sample per row, not once.** A BOM's rows are not uniform — section bands,
  feeder headers and item rows are styled differently. Sampling one "body" style
  from the first row under the header picks up whatever that row happens to be,
  and on a real sheet that is usually a **dark section band with white bold
  text**. Cloned onto every row, it puts a white font on all 231 rows.
- **Enforce contrast; never inherit it.** A confidence rule that repaints the
  *background* owns the readability of that cell, so it sets the **font colour
  too**. Otherwise the cloned white font lands on pale yellow and the model and
  MRP are invisible — the exact bug this section exists to prevent. `_enforce_contrast()`
  is applied to every cloned format as a backstop.

On top of the sampled style it adds what raw text cannot carry:
- MRP right-aligned with thousands separators, matching the sheet's own MRP column
- Remarks wrapped, with room to read
- a banner row naming the price list the numbers came from
- **confidence colour-coding** (live conditional-format rules keyed on the
  Confidence column, so a re-run repaints itself and never leaves a stale fill):

  | | |
  |---|---|
  | green | 100% — exact spec match |
  | yellow | 90 / 75% — resolved, worth a glance |
  | orange | 60 / 50 / 40% — confirm before ordering |
  | red | REVIEW — the price list cannot answer this |
  | grey, italic | N/A — make with no ingested list, placeholder, or fabrication |

  The point is that most of a panel BOM is grey. Colour-coding is what stops the
  handful of rows a human must actually adjudicate from drowning in it.

## Two things that are not obvious

- **Accessories have no spec of their own.** `EXTENDED ROTARY HANDLE`,
  `SPREADER LINK`, `PHASE BARRIER` and the releases all have an **empty
  DESCRIPTION cell**. Their model is a step function of the *parent breaker's
  frame*: NSX250 → `LV429338_IN` @ 3,300; NSX400/630 → `LV432598_IN` @ 5,870.
  Without the parent, they are unresolvable — and the engine says so rather than
  guessing.
- **The feeder header lies.** PCC row 173 is headed *"500A FP MCCB"* but is fitted
  with a **630A** `C63H46A630`, because 500A is not a standard frame. So the
  authority is the sibling breaker row's actual spec; the header is a fallback,
  and when it *is* used the confidence is capped and the remark says so.

## Guardrails

- **The MAKE column routes; the master answers.** Every row's MAKE cell is
  resolved through the master's `makes` sheet (aliases, compound
  "SCHNEIDER/ SECURE/REPUTED" cells, the REPUTE typo) to ONE brand, and priced
  against that brand's catalog slice only — Schneider through its hand-built
  RULES/ACB profile, every other ingested brand (ABB today) through the
  generic ladder in `brand_profiles.py`: printed **order code** (the
  `| OC 1SDA…` bridge) → stated **type designation** (`MS132-32`,
  `SB201 M-C6`) → **spec fields** (capped ≤90%, remark says "spec only").
  A row with no MAKE falls back to the item-type taxonomy. Adding a brand =
  ingest its list + (optionally) a profile refinement + anchors; the engine
  does not change.
- **Makes without an ingested list stay N/A** (TEKNIC LEDs, ELMEX terminals,
  BRACO lugs, wire...), with the make named. `REPUTED`/`STD`/`REPUTE` are
  procurement placeholders — no model may ever be emitted for them. Never
  invent a model or a price.
- **Known ABB book gaps** (state them, don't hunt bugs): Emax ACBs absent
  (every ABB ACB row is REVIEW naming the gap); XT7 / UMC100.3 / PSTX /
  TruONE / AFDD are listed "Upon Request" → 40% listed-but-unpriced; drives
  absent. Rs/kVAr rows (SUBODHAN/EPCOS capacitors) are capped at 50% with a
  quantity-basis note.
- **The sheet's own MODEL cell is never pricing evidence** — on a re-run it
  holds OUR previous fill, and feeding it back would inflate a 50% proposal
  into a 100% "stated in the BOM". `--validate` still compares against it.
- **Never overwrite a value a human put there.** `MODEL`/`MRP` are filled only
  when the column is empty; everything else in A-L, the `-GA` tabs and `TOTAL`
  are never touched at all.
- **Propose, don't assert.** Every row carries a confidence and a remark. A low
  score with a clear reason is a good outcome; a confident wrong model is the only
  unacceptable one.
- **The price list is the source of truth for MRP**, and it disagrees with the
  team's older hand-filled numbers by roughly +15-25% across the board. That is a
  finding to report, not a bug to hide.
- Do not silently resolve a contradictory description (e.g. "TM BASED, WITH LSIG"
  — those are mutually exclusive). Resolve it, cap the confidence, and say why.
