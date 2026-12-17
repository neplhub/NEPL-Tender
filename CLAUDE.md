# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Master rules (user, 2026-12-17) - these come before everything below

1. **When unsure, ask first, then act.** Whenever two rules conflict, a line fits more than one
   pattern, or there is more than one sensible way to go, stop and ask the user ONE simple question
   before writing anything. Never pick a direction silently: a wrong answer that looks finished is
   worse than a question.
2. **Every rule must be generic.** A fix for one tender must work for every tender. Before adding
   a rule to a master (e.g. the Keywords tab), test it against lines it could clash with and ask
   about any clash first.
3. **Do not ask about per-tender commercial figures.** Discount and margin change every tender and
   the team fills them in. Make routine decisions yourself and state them in one line.
4. **Final deliverable (layout fixed by the user, 2026-12-17):** the tender's own columns
   (A..Total Qty), then 4 final columns - Supply Rate, Supply Amount, Installation Rate,
   Installation Amount (installation left blank) - then ONE empty gap column, then the 7 working
   columns (LP, Disc, Net Rate, Amount, Margin, Net Rate, Amount). Supply Rate = the net rate after
   discount + margin ROUNDED TO THE RUPEE (=ROUND(net,0), the tender's own Sell Rate), Supply
   Amount = rate x qty; totals and the Summary read Supply Amount. LP is auto-filled from every
   category's tab. Exact prices get a very light green fill; rough or missing ones are red
   for the team to check; everything else is left as it is.
5. The user may write in Hindi; always reply in short, simple English.
6. **ONE WORKBOOK PER TENDER, ONE TAB PER CATEGORY - the standard for every tender (user,
   2026-12-17).** The team never opens per-step files. Each tender gets one workbook
   (`Working/<tender> - PRICING WORKBOOK.xlsx`, built by `tender-workbook/scripts/build_workbook.py`)
   with: Status (running done/pending counter), Final (tender columns + supply N-T, green/red),
   Summary, Categorization (designed), one tab per category holding only its lines in the raw
   layout with their headings, and Unsorted. Every line carries a Route tag (Price List / Vendor
   Quotation / Calculation); the team can ask to re-tag a line (`tab_overrides` in workspace.json,
   this tender only unless made a rule). Step files stay in `Working/<step>/` as background files.
7. **After ANY change to this project's code, rules or masters, ASK the user whether to push it to
   GitHub (user, 2026-12-17).** Never push without that yes; never skip the question. Repo:
   github.com/neplhub/NEPL-Tender (use the `neplhub` gh account).

## What this is

A **tender-estimation pricing system**, not a conventional app. It has **five independent pricing categories** that share a philosophy but no code:

1. **Cables** (`pricing/`, `tenders/`) — the original. Documented below.
2. **Panels / switchgear** (`panels/`) — a separate second category: **build** the costing sheet
   from the client's details ([Panel costing-sheet build](#panel-costing-sheet-build)); **build**
   each panel's **GA tab** — the fabrication calculation the costing's GENERAL rows live-link to —
   as a **separate step** ([Panel GA build](#panel-ga-build); decoupled from costing 2026-07-21,
   opt back into one run with `--expand --with-ga`); then **price** it ([Panel pricing](#panel-pricing)).
3. **Cable termination** (`termination/`) — a third category added 2026-07-27: glands, shrouds,
   earth tags, lugs, terminals, ferrules and crimping tools
   ([Termination pricing](#termination-pricing)). Both lists are ingested:
   **1,566 parts** across METAL CRAFT and BRACO. **Gland BOQ pricing** is built
   ([Gland BOQ pricing](#gland-boq-pricing)); lug/shroud selection and kit assembly are next.
4. **Earthing strip** (`pricing/earthing-master.xlsx`) — a fourth category added 2026-07-30, and
   the first that is a **calculation, not a lookup**: the rate comes out of the team's own formula
   (`W × T × density ÷ 1000 × Rs/kg`), not a price list ([Earthing strip pricing](#earthing-strip-pricing)).
5. **Point wiring** (`pricing/point-wiring-master.xlsx`, `Point Wiring/`) — a fifth category added
   2026-07-30: the single-core wire, PVC conduit + fittings, and modular switch / plate / box that
   make up a **wiring point** ([Point wiring pricing](#point-wiring-pricing)). Four lists are
   ingested: **1,104 parts** across HAVELLS, LEGRAND, PRECISION and ANCHOR. The price book is built, and so
   is the **calculation** — `point-wiring-calculation` turns a BOQ line's own description plus the
   team's MasterPricingSheet into the whole costing sheet
   ([Point wiring calculation](#point-wiring-calculation)).

Categories 1-3 and 5 share one design: a structured Excel catalog + deterministic Python lookup. There is **no vector DB by design** — pricing is an exact structured lookup (financial data; wrong-but-similar matches are unacceptable). The fourth keeps the same *shape* (one Excel book, dated append-only rates, golden anchors, propose-don't-assert) around arithmetic instead of a catalog — it is the engine behind the category master's `Action-3 (Calculation)`. Keep the categories separate; they do not share a master, a library, or a skill.

Each category names its own master: `pricing/cable-price-master.xlsx`,
`panels/panel-master.xlsx`, `pricing/termination-master.xlsx`,
`pricing/earthing-master.xlsx`, `pricing/point-wiring-master.xlsx`. (The cable one was
`price-master.xlsx` until 2026-07-27.)

**`pricing/` is the price-book folder, not the cable folder** (user's layout, 2026-07-27): the
cable, termination, earthing and point-wiring masters sit side by side in it so every price book is
in one place. Their *working* folders stay apart — cables use
`pricing/incoming|price-lists|_backups`, termination uses `termination/…`, point wiring uses
`Point Wiring/…` (the user's own folder, space and title case kept). Four masters in one folder,
four separate categories: never write one category's rows into another's master.

**Price books are per-company, not per-client.** `pricing/`, `panels/panel-master.xlsx`, every
`*/price-lists/` and every `*/incoming/` are shared across every client and never appear inside
`clients/`. The four `*-price-ingest` skills touch only these, and therefore carry **no**
`## Where this job lives` section — do not add one, it would suggest price lists are per-client.

---

# Client workspace

Every new client job lives in **one folder** (adopted 2026-08-07, user's layout). Before this,
one client's tender was spread across `tenders/priced/`, `panels/jobs/`, `Point Wiring/jobs/` and
`cables/Categorized/`, and there was no single place to answer *what did we send this client, and
when*.

```
clients/<CLIENT>/<TENDER OR JOB>/
  workspace.json          client, job, the short name used in file names, and the
                          ledger of every version sent
  Input/                  the client's own bytes, VERBATIM. Nothing writes here.
    Vendor Quotes/        quotes we asked a vendor for during the job
  Working/<Category>/     where every calculation runs, and re-runs. `_backups/`
                          lands here on its own, which is correct.
  Output/<Category>/      what we send. One file per version, R0, R1, R2...
```

`<Category>` is one of six, spelled exactly: `Categorization`, `Cables`, `Termination`,
`Earthing`, `Panels`, `Point Wiring`. The skill **`client-workspace`** owns the layout —
`new_job.py` scaffolds a job (safe to re-run), `promote.py` sends a finished sheet.

## The rules

- **Every calculation runs on the copy in `Working/<Category>/`.** Never `Input/`, never
  `Output/`. The gland, earthing and panel fill scripts edit a sheet in place and rewrite their own
  block each run — that is correct, and Working is where it belongs.
- **`Output/` is written by `promote.py` and by NOTHING else.** A file in Working carries no
  version number; version numbers exist only in Output. A revised version is: run the calculation
  again on the same Working file, then promote again → the next `R<n>`.
- **Each category takes its OWN copy of the categorized BOQ** into its own Working folder. Costs
  two file copies and closes the old "run categorization FIRST, glands SECOND" trap — a
  re-categorize can no longer wipe the gland block, because they are different files.
- **Naming in Output is `<ARTEFACT>_<SLUG>_R<n>.xlsx`**, and the report takes the workbook's
  **exact stem** so it can never be matched to the wrong version. Artefacts: `CATEGORIZED`,
  `CABLE-PRICING`, `GLAND-PRICING`, `EARTHING`, `DS-COSTING`, `POINT-WIRING`.
- **The short name is fixed ONCE** when the job is created and stored in `workspace.json`. Deriving
  it per run is how one panel job became `DHIPL-VASAI SITE IT PANEL` in R1 and `DHIPL-VASAI` in R2.
  And **no tags on a version number** — `R2`, never `R2-GA`; what is in a sheet is visible from its
  tabs.
- **`workspace.json` is NOT point wiring's `job.json`.** That one records pricing answers (which
  pipe, the lumpsum, vendor rates) and keeps its own name in `Working/Point Wiring/`, passed with
  `--profile`. This one records where things live and what was sent. Side by side, never merged.
- **The scripts stay layout-agnostic.** Every pricing script takes its paths as arguments and does
  not know where a job sits — which is why this whole layout cost **zero engine changes**.
  `workspacelib.py` lives in one skill and is imported only by `new_job.py`/`promote.py`; it is
  deliberately **not** a copied-verbatim library like `pricelib`/`panellib`/`termlib`/`pwlib`.
  Teaching the engines the layout would break the frozen fixtures below and the jobs that stay put.

## Frozen fixtures — never reorganize, never migrate into `clients/`, never delete

`cables/Input Files/` · `tenders/incoming/` · `tenders/categorized/` · `cables/Categorized/` ·
`panels/_kits/` · `panels/jobs/` · `Point Wiring/Inputs/` · `Point Wiring/jobs/` ·
`tenders/priced/` · `Documents/Darshna Shah/`

Accuracy gates in four skills point at files in there **by absolute path** — termination's
`--validate` reference, earthing's `check_traps.py` BOQ, point wiring's rev02 comparison, the panel
hold-out corpus. "Centralize the client work" means *new work goes to `clients/`*; it does **not**
mean move the old work in. Moving any of these fails four gates with what looks like a path bug
rather than a rule being broken. `Point Wiring/jobs/100TPM/job.json` also stores a root-relative
path into `tenders/categorized/Cables/`, and several reports there store absolute paths.

## Commands

```bash
# from .claude/skills/client-workspace/scripts/
python workspacelib.py                                        # self-test, 45 checks
python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>" \
    [--slug SHORT] [--categories cables,panels] [--input "<file|dir>" ...] [--dry-run]
python promote.py "<abs>/clients/<CLIENT>/<JOB>" <kind> [--file] [--report] [--note]
```

`new_job.py` creates all six Working and Output folders every time. At the start nobody yet knows
which categories a tender needs, an empty folder costs nothing, and a missing one gets a file filed
wrong — and it means the report folders exist before anything runs. That last part matters:
`fill_gland_columns.py`, `build_point_calc.py` and `propose_master_sheet.py` write their report
with a plain `open()` and do not create the parent, and `build_costing.py:1379` raises outright on
a report path with no directory component. **Always pass an absolute report path.**

`promote.py` refuses rather than guessing: a sheet open in Excel (`shutil.copy2` succeeds against
Excel's share-read lock and would freeze the last *saved* state into a quote), a source inside
`_backups/`, an unknown category, or two sheets in one Working folder with no `--file`.

---

# Cable pricing

It prices the cable line items in tender BOQs (Bills of Quantity, `.xlsx`) against manufacturer price lists. Claude reads price-list PDFs visually; Python handles the Excel mechanics.

Two Claude Code skills (in `.claude/skills/`) drive everything; the user invokes them with plain phrases:
- **`cable-price-ingest`** — trigger "new price uploaded". Loads a price-list PDF into the master.
- **`tender-cable-pricing`** — trigger "get the cable pricing for this tender". Prices a BOQ.

`CABLE-PRICING-README.md` (team overview) and `SOPs/Cable Pricing System - SOP.docx` (full SOP) are user-facing docs.

## Architecture

**`pricing/cable-price-master.xlsx`** is the single source of truth — 4 sheets:
- `rates` — one row per (brand, cable variant, version). The **variant key** is `brand | product_type | voltage_grade | conductor | insulation | armour | cores | size_mm2`. Append-only; old rows get `superseded=TRUE` when a newer `effective_date` exists for the same key.
- `loading_rules` — special-construction loadings (FRLS / FR-LSH / LSZH) that vary by `conductor`, `product_type`, `sheath_family`, size band, and `cores_scope`. Loaded rate = `base_rate * (1 + loading_value/100)`.
- `brands` — canonical names, aliases, `has_price_list`, `column_prefix`.
- `ingestion_log` — audit, one row per PDF.

**`scripts/pricelib.py`** is the shared library: the `SCHEMA` (mirrors `init_master.py`), the cable-description normalization (`parse_description`, `normalize_*`), and `variant_sig`/`norm_num` for keys. It is **copied verbatim into both skills' `scripts/` folders — keep the two copies identical.** `references/normalization.md` documents the parsing rules and is the human-readable counterpart.

**Ingestion flow** (`cable-price-ingest/scripts/`): Claude reads the PDF → writes JSON payloads → `backup_master.py` → `append_rates.py` → `append_loading.py` → `recompute_supersede.py` → `archive_pdf.py`. The first-time RR/Polycab ingest is reproducible from generators in `pricing/_initial-ingest/`.

**Pricing flow** (`tender-cable-pricing/scripts/price_tender.py`): detects every sheet with a `DESCRIPTION/UNIT/QUANTITY` header (never hardcodes rows) → walks rows maintaining an inherited section spec + category → normalizes each cable line (item text overrides inherited header spec) → `lookup()` per brand → writes 3 columns/brand (Base, Loaded, Confidence) + a shared `Cable Pricing Note` → writes a `_PRICED` copy and a markdown report. `detect_cable_items.py` is the `--dry-run` front end.

## Commands

Run scripts **from the skill's `scripts/` directory** (so `import pricelib` / `import price_tender` resolve), passing absolute paths. Python with `openpyxl` (and `python-docx` for the SOP) is required.

```bash
# Create an empty master (refuses to overwrite an existing one)
python init_master.py "<abs>/pricing/cable-price-master.xlsx"

# Self-test the normalization parser
python pricelib.py
python normalize_desc.py "3.5C x 300 Sqmm Cu. Ar. Cable"

# Ingest a price list (from cable-price-ingest/scripts/)
python backup_master.py  "<master>" "<abs>/pricing/_backups"
python append_rates.py   "<master>" "<rates payload>.json"
python append_loading.py "<master>" "<loading payload>.json"
python recompute_supersede.py "<master>"
python archive_pdf.py    "<master>" "<incoming.pdf>" "<abs>/pricing/price-lists" "<Brand>" "<YYYY-MM-DD>" <rows> <rules> TRUE "notes"

# Price a tender (from tender-cable-pricing/scripts/)
python detect_cable_items.py "<boq.xlsx>" "<master>"          # dry-run, writes nothing
python price_tender.py "<boq.xlsx>" "<master>" "<job>/Working/Cables" --make-list "<abs>/config/make-list.xlsx"

# Regenerate the team SOP (lives in SOPs/)
python build_sop.py "<abs>/SOPs/Cable Pricing System - SOP.docx"
```

There is no formal test suite; **verification is the golden run**: price `tenders/incoming/BOQ of electrical.xlsx` and confirm known values (e.g. `3C×6 Cu Ar` = RR 978 / Polycab 949) and that non-cable rows come back N/A. `pricing/_initial-ingest/` regenerates the RR/Polycab payloads for re-ingest.

## Conventions & gotchas

- **All rates are ex-GST**, freight extra. Never add GST silently.
- **Loading interpretation:** "FRLS-ZH" (LT power) and "LSHF" (control) are priced as the published **FR low-smoke** loading (FRLS/FR-LSH), not full LSZH. Full LSZH (zero-halogen) loadings are much higher and are stored separately — switch only when a tender explicitly requires it, and flag the user.
- **Confidence rubric** (anchored to base-rate certainty): 100% exact LT power, 90% control (grade/LSHF interpretation), 60% HT/MV (earthed-vs-unearthed grade), N/A for non-cable/no-match.
- **Control cables ≥4mm²** are priced from the power table; `lookup()` falls back `CONTROL → LT_POWER` for the rate. `0.6kV` and `1.1kV` are treated as one LT class via `grade_class()`.
- **The two rate tables partition the size range, so the fallback is SYMMETRIC** (added 2026-07-30). LT_POWER Cu starts at **4 mm²**; the control table is **exactly 1.5 and 2.5 mm²** (2-61 core). A BOQ section headed "LT POWER, CONTROL & SIGNAL CABLES" sets no category (the regex wants the contiguous phrase `control cable`), so its 1.5/2.5 mm² rows classify LT_POWER and used to come back "no matching rate" — on Cable Test 1 that silently dropped the sheet's two largest lines (45,986 m and 24,666 m). `lookup()` now also falls back `LT_POWER → CONTROL`. **The table a size is listed in settles the product class**: a rate taken from the control table is priced as a control cable — control loading (16.5% 2-4C / 13.5% 5C+, not the power 11.5%/6%), 90% confidence, and the note says `size listed only in the control table`. Never let it keep the power loading; on 3C×2.5 that is ₹523 vs ₹546 on 46 km.
- **"Flexible Cable" is a different product and must never inherit `armoured`/`XLPE` from a section header.** Class-5 fine-stranded flexible cable is never armoured and is not in the ingested XLPE ranges. Cable Test 1 sits under a header reading "XLPE insulated … armoured cables", so `1C x 185 Sq. mm CU FRLS Flexible Cable` inherited both and priced against 1C×185 XLPE **armoured** at ₹9,595 — a confident wrong answer. The old exclusion only matched `flexible wire` (and `\(green\)` with literal brackets), so `Flexible Cable` / `Green Color Cable` slipped through. `EXCLUSIONS` now carries `flexible\s+cable`.
- **Header labels: `UOM` counts as `UNIT`.** `find_header_row` wanted `DESCRIPTION`+`UNIT`+`QUANTITY`; Cable Test 1 is headed `Sr. No. | Description | Qty | UOM`, so **no sheet was detected at all** and the dry run printed an empty table — a silent zero that reads as *no cables here*. Any new label variant belongs in that function, never in a per-job workaround.
- **HT grade columns are dual-rated** (e.g. `3.3kV(UE)/6.6kV(E)`); ingestion stores the **earthed (E)** interpretation, hence HT confidence is 60%.
- **Numeric keys must use `norm_num`** so `4` and `4.0` compare equal — this was a real idempotency bug. Use `PL.variant_sig`, never raw `str()`, for variant keys.
- **`append_rates.py` is idempotent** (dedupes on variant key + effective_date); **`append_loading.py` is NOT** — re-running it duplicates loading rules. When confirming a duplicate ingest, run only `append_rates.py`, and skip `archive_pdf.py` (it would create `_v2` archives).
- **Never hand-edit `cable-price-master.xlsx`**; go through ingestion so versioning/backups stay correct. Always `backup_master.py` first.
- **Pricing never modifies the incoming BOQ** — it writes a `_PRICED` copy into the job's
  `Working/Cables/` (`tenders/priced/` for tenders from before 2026-08-07). `price_tender.py`'s
  third positional is that folder, and it writes the report beside the sheet under a fixed name —
  there is no `--report` flag. **Never point it at `Output/`.**
- Detection **never hardcodes row numbers** — future BOQs differ. It finds the header row by labels and infers cable items from the `cores × size` pattern + length unit.
- Excel must be closed during writes (file-lock errors otherwise).
- Approved cable makes (`config/make-list.xlsx`): KEI, Polycab, KEC, HAVELLS, RR Kabel. Output columns appear only for brands with an ingested list; the rest are reported as pending. Loaded so far: **RR Kabel, Polycab**.

---

# Panel pricing

A **second, independent category** (added 2026-07-13, multi-brand since 2026-07-16). Prices the switchgear inside LT panels — ACBs, MCCBs, MCBs, contactors, MPCBs and their accessories — from the ingested price lists in the panel master (Schneider + ABB today), routed per row by the MAKE column. It shares the cable system's *shape* (thin SKILL.md, fat scripts/, one Excel master, append-only + supersede, idempotent ingest, golden anchor checks) but **no code**. Do not merge them.

## What it does

Given a panel BOM with only `ITEM DESCRIPTION` and `DESCRIPTION` filled in, it derives **MODEL + MRP + Confidence + Remarks** for every item whose MAKE has an ingested price list.

Two skills:
- **`panel-price-ingest`** — trigger "new panel price list". Manufacturer PDF → `panels/panel-master.xlsx`.
  The master is **multi-brand** (Schneider + ABB, Legrand, Siemens, Lauritz Knudsen, and component makes).
  Schneider uses the deterministic `extract_schneider.py`; **every other brand is read visually by Claude**
  into the standard `catalog.json` (see `references/generic-payload-schema.md`) and flows through the same
  append/supersede/archive chain. New helpers: `pdf_pages.py` (batch plan / W.E.F. date / rasterize scanned
  PDFs), `validate_payload.py` (pre-append gate), `spot_check.py` (per-brand QA), `upsert_makes.py` (the only
  sanctioned `makes` writer, `--reconcile` un-buries EXCEL/ELMEASURE/EPCOS from placeholder aliases),
  `report_ingestion_log.py` ("which list, which date").
- **`panel-boq-pricing`** — trigger "get the model and MRP for this panel sheet". Reads/writes **Google Sheets directly**.
  **Multi-brand, routed per MAKE** (since 2026-07-16): every row's MAKE cell resolves through the master's
  `makes` sheet (aliases, compound "SCHNEIDER/ SECURE/REPUTED" cells, the REPUTE typo; REPUTED/STD stay
  placeholders — no model ever emitted) to ONE brand, and is priced against **that brand's catalog slice
  only** — the per-slice partition is what keeps Schneider's reference-prefix regexes (an ABB/Siemens
  `C…`-style ref would otherwise false-match) safe. Schneider goes through its hand-built profile
  (RULES + ACB composition, moved verbatim into `brand_profiles.py`); **every other ingested brand goes
  through the generic ladder**: printed order code (the `| OC 1SDA…` description tail) → stated type
  designation (`MS132-32`, `SB201 M-C6`, via `match_model`) → spec fields (capped ≤90%, remark says
  "spec only"). Empty MAKE falls back to the item-type taxonomy, exactly as before. A newly ingested
  brand prices generically at once; bespoke refinements + anchors are optional add-ons per brand.
  The sheet's own MODEL cell is **never** pricing evidence (re-run feedback loop); `--validate` still
  compares against it.

## Architecture

**`panels/panel-master.xlsx`** — 5 sheets: `catalog` (one row per orderable reference, spec-indexed, `brand` column on every row), `adders` (the ACB trip-unit arithmetic), `model_aliases`, `makes` (the MAKE→brand router: canonical names + aliases + placeholder flags), `ingestion_log`. Currently **6,786 parts**: SCHNEIDER 2,129 (1,722 priced, W.E.F. 10-Jun-2026), **ABB 4,567 (3,554 priced, W.E.F. 10-Feb-2026** — order codes stored as `| OC 1SDA…` description tails), SUBODHAN 65, EPCOS 23, EXCEL 2.

**`panellib.py`** — shared library, **copied verbatim into both skills' `scripts/` — keep the two copies identical.** Holds the SCHEMA, `norm_text`/`norm_num`/`norm_model`, the item taxonomy, `parse_spec`, `frame_band`, and the Schneider reference decoders. `python panellib.py` runs a 40-check self-test.

**Ingest:** `backup_master` → `extract_schneider` (+`--verify`) → `append_catalog` → `append_adders` → `recompute_supersede` → `archive_pdf`. Both appenders **are** idempotent (unlike the cable system's `append_loading.py`).

**Pricing:** `detect_panel_items.py` (dry-run) → `fill_panel_sheet.py`, which also **styles what it wrote** (it samples the host tab's own header/body format and clones it, then colour-codes by confidence — so the block never lands as bare text, on any sheet).

**The target may be a Google Sheet *or* a local `.xlsx`.** `sheetbackend.open_book()` picks the backend off the target itself (an existing path ending `.xlsx`/`.xlsm` → openpyxl; anything else → gspread). The engine (`find_header`/`walk`/`price_row`) is grid-in/grid-out and never knew the difference. Styling has **two renderers for one spec** — `format_panel_columns.py` (Sheets API) and `format_panel_xlsx.py` (openpyxl); change one, change both. Google Sheets I/O via **gspread + the service account** `tender-categorize-sa@ne-electrical.iam.gserviceaccount.com` (`sheetio.py`, copied verbatim from `tender-categorize`). The `google-workspace` MCP needs interactive OAuth and is unusable from a script.

`--tabs` defaults to **`auto`** — every tab with an `ITEM DESCRIPTION` header. The `-GA` and `TOTAL` tabs have none, so they exclude themselves; this reproduces the old hardcoded `PCC,APFC,MCC,PDB` exactly, without the list.

Reference sheet / accuracy harness: Google Sheet `1NFVntd2OkulhS5z6J6wk7-RlB-VAqY_LbRgKiK3sASY` — tabs PCC / APFC / MCC / PDB (item tabs), `-GA` + `TOTAL` (out of scope).

## Commands

```bash
# from .claude/skills/panel-price-ingest/scripts/
python panellib.py                                            # self-test
python init_panel_master.py "<abs>/panels/panel-master.xlsx"  # refuses to overwrite
python extract_schneider.py "<pdf>" "<abs>/panels/incoming/_staging" --verify "<models.json>"
python append_catalog.py "<master>" "<staging>/catalog.json"
python append_adders.py  "<master>" "<staging>/adders.json"
python recompute_supersede.py "<master>"

# from .claude/skills/panel-boq-pricing/scripts/
python detect_panel_items.py "<sheet_id>" "<master>"                    # dry-run
python fill_panel_sheet.py   "<sheet_id>" "<master>" --anchors-only     # Gate 2 only
python fill_panel_sheet.py   "<sheet_id>" "<master>" --validate --report "<abs>/panels/_validation/report.md"

# Regenerate the panel process SOP (lives in SOPs/)
python build_panel_sop.py "<abs>/SOPs/Panel Pricing - SOP.docx"
```

`SOPs/Panel Pricing - SOP.docx` documents the team's **manual** panel-pricing process (client input → costing sheet → make → model/MRP → discount), not this tooling. It is deliberately non-technical — never let scripts, sheet IDs or confidence scores leak into it.

**Verification is four gates**, all currently passing: (1) zero PDF-extraction bugs; (2) **35/35 golden anchors** (19 Schneider + 10 ABB + 6 MAKE-routing); (3) 81% model agreement with the human sheet with **zero unexplained disagreements**; (4) the write touches no pre-existing cell.

## Conventions & gotchas

- **Scope is per-MAKE.** A row is priced only against the brand its MAKE cell routes to (via the `makes` sheet); makes with no ingested list (TEKNIC LEDs, ELMEX terminals, BRACO lugs, wire...) are reported `N/A` with the make named. Never invent a model or price for them. `REPUTED`/`STD`/`REPUTE` are procurement placeholders, not brands — no model may ever be emitted for them. Brand slices never cross: Schneider RULES only see Schneider rows.
- **The generic ladder's confidence encodes its evidence**: printed order code or exact type string → 100%; unique prefix → 90%; spec fields alone → ≤90% ("spec only" remark); ambiguous → 50% CONFIRM; listed-unpriced → 40%; Rs/kVAr rows capped 50%. The sheet's own MODEL cell is never evidence (re-run feedback loop).
- **Accessories have no spec of their own.** `EXTENDED ROTARY HANDLE`, `SPREADER LINK`, `PHASE BARRIER` and the releases have an **empty DESCRIPTION cell**. Their model is a step function of the **parent breaker's frame** (NSX250 → `LV429338_IN`; NSX400/630 → `LV432598_IN`). The walker carries the parent down each feeder block.
- **The feeder header lies.** PCC:173 is headed "500A FP MCCB" but is fitted with a 630A `C63H46A630` (500A is not a standard frame). Trust the sibling breaker row; the header is a capped-confidence fallback.
- **Schneider references are compositional** — a string search for a BOM's model will wrongly report "not in the list". See `references/schneider-reference-grammar.md`. ENW rating code `12` = **1250A**, not 1200. Every ACB price is a base price **plus a published adder** (6S→6A = +₹13,930).
- **`_IN` is meaningful, not decoration.** `LV431564_IN` (₹1,270, upto-100A) ≠ `LV431564` (₹1,630, 160/250A). `norm_model` keeps it.
- **`A9N1P06C` is ambiguous**: `…GN` is the 10 kA range (₹535), `…IN` the 15 kA range (₹601). Resolved by the stated kA, never by the string.
- **`trip_setting` (ADJ vs FIXED)** is the only thing separating `LV525343` (₹53,380) from `LV525343FT` (₹45,240). LT panels want adjustable; that is the default, and the remark says so.
- **Empty `mrp` in the catalog is deliberate.** "On Request" / "-" rows are ingested as real parts with no price — *listed but unpriced* is a different answer from *no such part*.
- **Propose, don't assert.** Every row carries a confidence + remark. A confident wrong model is the only unacceptable outcome; a REVIEW is free.
- **Output columns go past the last used column** (measured across *all* rows — columns M-U hold the team's block subtotals and the header row stops at L, so measuring the header alone would overwrite them). **On a re-run the block is overwritten in place**, found by its `MODEL (auto)` header. Do not turn that back into an append: it would append after the previous run's own columns and duplicate the block on every run.
- **The sheet's own `MODEL`/`MRP` columns are filled only when they are empty.** A hand-filled sheet is never overwritten — that is what the derived block at the right is *for*. But a sheet from `panel-costing-build` has them deliberately blank awaiting this step, and leaving them blank while the answer sits 10 columns away is useless, not safe. Empty → fill; non-empty → leave. `--no-fill-native` opts out.
- **Do not compare two costing sheets by absolute row number.** The team's workbook and a regenerated one drift by a row or two (an extra subtitle, a blank), and an off-by-one silently compares a `CONTROL MCB (SP)` against a `CONTROL MCB (FP)` and reports a bug that isn't there. Key on `(feeder block, item, occurrence)` — that is what `walk()` already gives you.
- **Styling is part of writing, not a follow-up chore.** `fill_panel_sheet.py` always formats what it wrote (`--no-format` opts out). The styles are *sampled from the host sheet*, never hardcoded — but **sampled per row** (the first row under the header is usually a dark section band; cloning it onto every row puts white text on the whole block) and **contrast is enforced, not inherited** (a conditional rule that repaints the fill must also set the font colour, or the cloned white font lands on pale yellow and the numbers are unreadable).

## What the Schneider list does NOT cover (report this, never assume silence = zero)

- **ComPact NSX C-series MCCBs** — every price printed "On Request".
- **MasterPact MTZ** ACBs — absent entirely.
- **Easy TeSys `LC1E` contactors / `CAE` relays** — absent. The list carries only TeSys D/Deca, whose references are printed *incomplete* (coil-voltage code must be appended).
- **ENW `H`-breaking ACBs** — the list carries only the `N` and `C` series.
- The list's MRPs run **~15-25% above** the team's older hand-filled numbers, and the ACB figures differ by **3-6×** and remain unexplained. Reported, not silently "fixed".

## What the ABB EP book does NOT cover (same rule)

- **Emax ACBs (E1.2/E2.2…)** — absent entirely (the book stops at Tmax XT7). Every ABB ACB row is REVIEW naming this gap.
- **XT7 / UMC100.3 / PSTX / TruONE / AFDD** — listed with prices printed "Upon Request" (~1,013 rows) → 40% listed-but-unpriced, model returned, no MRP.
- **Drives (VFDs)** — absent.
- **ABB accessory frame tables** (rotary handles / spreaders by parent XT frame with a blank DESCRIPTION) are not built yet — those rows land REVIEW; a later ABB profile refinement can add the step function.

---

# Panel costing-sheet build

The **step before** panel pricing (added 2026-07-14). `panel-boq-pricing` needs a sheet that
already has `ITEM DESCRIPTION` and `DESCRIPTION` filled in — **writing those two columns was
the big manual job**, and this skill does it.

Skill: **`panel-costing-build`** — trigger "prepare the costing sheet" / "here is the client
sheet, generate the costing". Client details (a photo, a BOM, an SLD, a handwritten note) →
a costing sheet with `ITEM DESCRIPTION`, `DESCRIPTION`, `MAKE`, `UNIT`, `QTY` + a
**Confidence** and a **Basis** (a one-liner on *why* each row exists) on every row. It never
fills MODEL/MRP/discounts — `panel-boq-pricing` does.

## One job, one folder

New panel work goes in **`clients/<CLIENT>/<JOB>/`** — see [Client workspace](#client-workspace).
The client's photo / BOM / SLD go in `Input/`; `feeder-schedule.json` and the costing workbook are
built in `Working/Panels/`; the priced sheet is promoted to `Output/Panels/`.

Two things move relative to the old layout, both deliberate:

- **`feeder-schedule.json` lives in `Working/Panels/`, not beside the client's files.** We write it
  and a human checks it — a person typing into a file we generated does not make it client data.
- **The Working workbook is `DS-COSTING_<JOB>.xlsx`, with no `_R0`.** The revision is added by
  `promote.py` when it is sent, which is what stops one job being `DHIPL-VASAI SITE IT PANEL` in R1
  and `DHIPL-VASAI` in R2.

### The old layout (panels, before 2026-08-07) — kept as history

```
panels/jobs/<JOB NAME>/
  CLIENT DETAIL/   the client's photo / BOM / SLD, verbatim
                   + feeder-schedule.json  <- the skill writes it; THE HUMAN CHECKS IT
  COSTING/         DS-COSTING_<JOB>_R0.xlsx  <- costing, then MODEL + MRP filled in place
                   build-report.md
```

(Adopted 2026-07-16 to mirror the reference-corpus layout. The first two jobs used
`input/`/`output/`.) **The jobs already in `panels/jobs/` stay exactly where they are** — several
are hold-out fixtures for the panel accuracy gates. See the frozen-fixtures list above.

Do **not** put client enquiries in `panels/incoming/` — that is reserved for the
manufacturer price-list PDFs `panel-price-ingest` consumes. Two different things.
`panels/_kits/` and `panels/_ga/` are shared libraries and are not per-client either.

The deliverable is a **local `.xlsx`**, not a Google Sheet: it needs no folder sharing and no
hand-created Sheet (a service account has no Drive storage and cannot create one). Both skills
still accept a Sheet URL if a job ever wants one.

The two steps, run from each skill's `scripts/`:

```bash
# W = "<abs>/clients/<CLIENT>/<JOB>/Working/Panels"

# 1. build the costing sheet          (panel-costing-build)
python build_costing.py "<W>/feeder-schedule.json" "<abs>/panels/_kits" \
    --out-xlsx "<W>/DS-COSTING_<JOB>.xlsx" --report "<W>/build-report.md"

# 2. add the GA tabs to that same file      (panel-ga-build)
python build_ga.py "<W>/DS-COSTING_<JOB>.xlsx" "<abs>/panels/_ga"

# 3. fill MODEL + MRP into that same file   (panel-boq-pricing)
python fill_panel_sheet.py "<W>/DS-COSTING_<JOB>.xlsx" "<abs>/panels/panel-master.xlsx"

# 4. send it -- becomes Output/Panels/DS-COSTING_<SLUG>_R0.xlsx + its report
python promote.py "<abs>/clients/<CLIENT>/<JOB>" panels
```

The report path must be **absolute** (or at least carry a folder): `build_costing.py` raises on a
bare filename because it calls `os.makedirs(os.path.dirname(report))`.

## The core idea

The client sends ~17 lines; the team produces ~155. They are not transcribing, they are
applying a **kit library**: each feeder expands into a standard component list. In BOQ-3 the
client supplied a *complete* component BOM and the team **re-expanded it anyway**, in their own
vocabulary. Encode the library and you have the skill.

**`Panel Kit Master`** (Google Sheet, in the *Master Sheets* Drive folder) is the library —
`kits`, `kit_rules`, `archetypes`, `sizing`, `tail_blocks`, `makes`, `panel_params`. It is the
team's to edit; the skill only reads it. `learn_kits.py` re-derives it from the reference
costing workbooks in `Documents/Darshna Shah/`.

**`housefmt.py`** holds the house sheet format — measured off the team's own workbooks, not
invented — and renders it twice: openpyxl for `--out-xlsx`, Sheets API requests for the Google
Sheet. **Change one renderer, change both.** Styling is part of writing, not a follow-up chore
(`--no-format` opts out).

**A kit is keyed on `(panel archetype, device, role, rating band)` — four parts, not three.**
Drop the archetype and "MCCB outgoing" has ten conflicting definitions with *zero* rows common
to all of them. A kit is an **ordered master list with include-flags**, because a topological
sort found no ordering cycles within an archetype and every real block is a subsequence of one
master list — which is literally how the team works (BOQ-3's 800A block numbers its rows
1,2,3,8,9,10, skipping the deleted 4-7).

## Commands

```bash
# from .claude/skills/panel-costing-build/scripts/
python costinglib.py                                              # self-test
python holdout_test.py "<abs>/Documents/Darshna Shah"             # leave-one-out gate
python learn_kits.py "<abs>/Documents/Darshna Shah" "<abs>/panels/_kits"
python init_kit_master.py "<abs>/panels/_kits" "<drive folder>"   # fills Panel Kit Master
python parse_client_input.py "<drive folder|dir>" "<staging dir>"
python build_costing.py "<feeder-schedule.json>" "<kits dir|sheet>" [--preview] [--folder <drive>]
python validate_costing.py "<schedule>" "<kits>" "<reference.xlsx>" --map "PANEL=TAB,..."
```

**Verification is four gates**, all passing (retrained 2026-07-16 on the enlarged corpus):
(1) `costinglib.py` self-test; (2) **hold-out ≥70% COVERED** — learn from every workbook
*except* one, score the unseen one; sole-source archetypes (a different estimator's style)
are a reported gap, not a failure; (3) re-learn the library clean; (4) **all nine reference
jobs regenerate from their own client details** — BOQ-1/2/3 at 100% row agreement plus the
six LT PANELS jobs (Yash 96, Swintoo PDB 100, DHIPL plug-socket 100, CTX chiller 100,
Colourtex 99, Acutaas IMCC 96) with **zero unexplained disagreements**. The known quantity
"mismatches" are correct: BOQ-2's team costed 4 feeders where the client asked for 3, and
BOQ-3's APFC tab is the 710-vs-510 kVAr error. Per-job schedules:
`panels/_kits/*-feeder-schedule.json`.

**A kit is keyed on FIVE things** — `(archetype, device, role, rating band, variant)`. The
`variant` was learned by generating sheets and diffing: the capacitor **family** changes the row
list (525V stages use illuminated push buttons, 480V use LEDs + a selector switch); a **DG**
incomer carries an AMF relay and a DG-sensing MCB; a **P+S** feeder carries a socket where a
bare lighting feeder carries a terminal. Merge any of them and the wrong parts land on every
feeder. The DG marker lives **only in the block's subtitle (column C)**.

## Conventions & gotchas

- **Client details come FIRST (user rule, 2026-07-16).** Every component the client's
  document names must land on the sheet. List each one in the feeder's `client_items`
  (in `feeder-schedule.json`); the build keeps matching kit rows at the client's
  confidence and **appends** anything no kit row covers — including on no-kit REVIEW
  blocks. Never assume the kit "covers" a client-named part (an MFM does not cover a
  client-stated ammeter — that was a live miss on the Sachin Info job). Assumptions
  beyond the client's words always carry a reduced confidence + a basis naming them.
- **Lean output (user rule, 2026-07-16).** Kit rows the reference workbooks disagree on
  are no longer emitted as REVIEW noise: <50% of reference blocks → dropped; ≥50% →
  emitted at 60% ("confirm it"). Structural REVIEWs (no-kit headers, forced out-of-band
  kits, GENERAL quantities) stay. `--all-rows` restores the old behaviour;
  `validate_costing.py`/hold-out construct `Builder(km)` without `lean`, so the gates
  still compare against the full learned list.
- **Phase 1 = client-only is the default (user rule, 2026-07-16).** `build_costing.py`
  emits the client's input and nothing else: each feeder's breaker as a priceable row
  (house wording from the kit template / the client's `spec`), the client-named
  components, plus the **sanctioned house-rule accessories** — and NO kit accessories,
  MISC. ITEMS, GENERAL or GA. `--expand` opts into the full kit-expanded sheet. Every
  house rule applies to BOTH incomer and outgoing unless it says otherwise; all added at
  100% (never guessed), idempotent, orchestrated by `_inject_house_accessories`:
  (1) **MCCB → spreader link (qty 2) + extended rotary handle**; (2) **ammeter + voltmeter →
  ASS + VSS**; (3) **MFM or ammeter → metering bundle**: control MCB (qty 3) + neutral
  link + CT-for-meter (qty 3, standard primary via `CL.ct_primary`) + CT wire + CT
  terminal + control terminal; (4) **ON + OFF LED indication → auxiliary contact (qty 2
  if TRIP too, else 1) + control MCB + neutral link** (runs after the metering bundle so
  its qty-3 control MCB wins); (5) **control wire, 1 sqmm — only when a controlling element
  is present** (indication or meter; a plain breaker feeder gets none); (6) **LUGS &
  FERRULING → incomer only**; (7) **every outgoing feeder → power wire + power terminal**
  sized to rating (16A→4/6, 40A→6/10, 63A→16/35, 100A→35/50…; incomer terminates on the
  busbar so it is not auto-wired; >250A → REVIEW busbar link). Anything else inferred
  (poles, kA, LED colour) rides on the breaker row at reduced confidence via the feeder's
  `device_conf`/`device_basis`, with a basis naming the assumption. New "always include X"
  rules go in code as an injector + here, never as a per-job schedule hack.
- **Never guess the fault level (kA).** It is a property of the **panel**, not the feeder — the
  same 250A feeder appears at 25, 36 *and* 70 kA across the sheets. Ask. One sanctioned default
  (user, 2026-07-16): no client-stated kA **and** incomer ≥400A → **36 kA** on the incomer/bus,
  with "house rule: 400A+ incomer -> 36 kA" in the basis; a client-stated figure always wins. And `{ka}` applies
  **only to MCCBs and ACBs**: an MCB (including every CONTROL MCB) is a 10 kA device by
  construction, so templating the panel's fault level into one emits `63A, FP, 25 KA` where the
  team specs `63A, FP, 10 kA`. This was a live bug.
- **Never invent a kit.** The ATS exists in exactly one workbook in the whole corpus. No kit →
  emit the block header with `REVIEW`. The hold-out gate exists to keep this the failure mode;
  it scores "device seen nowhere else" separately, because a REVIEW there is the *right* answer.
- **Never override the client.** The reference sheets do (BOQ-2 swaps LEGRAND→SCHNEIDER/HENSEL
  and costs 4 feeders where the client asked for 3). Those are commercial calls — honour the
  client and put the alternative in the Basis.
- **The kVAr stage split is a human judgment call**, not arithmetic: 115 = 5+10+25+25+50 but
  100 = 5+10+10+25+50, and no greedy rule gives either. It is an **input**, and the build
  asserts `Σ(stage × qty) == bank total` — which catches BOQ-3's real error (its APFC tab
  prices the 100 kVAr block at qty 4 = 710 kVAr against a stated 510).
- **Capacitor-stage parts come from `kvar_stages`, never from the kit.** They scale with the
  stage size and differ by `capacitor_family` (`plain-440` has no reactor and a 1:1 can;
  `detuned-480` and `detuned-525` use different cans on different ratios — and BOQ-3 and SLD-2
  are *both* "APFC" panels using 525V and 480V). Folded into one kit, every stage came out with
  a 60 kVAr contactor and a 33.1 kVAr can, including the 5 kVAr ones.
- **The validator compares DESCRIPTION, not just ITEM DESCRIPTION.** Checking only item names
  and quantities hid that capacitor bug for a full cycle — it scored 100% while emitting the
  wrong capacitor on every stage. DESCRIPTION is a compulsory output column; a gate that
  doesn't read it isn't a gate.
- **A capacitor stage's rating comes from `kvar_stages`, not the 1.8× rule.** They disagree and
  the table wins: the rule puts a 50 kVAr stage on a 125A MCCB, but a `plain-440` bank builds it
  as two 25 kVAr sub-blocks on **63A MCBs**.
- **A CT is stocked in standard primaries** — a 630A feeder takes a **600/5A** CT; `630/5A` is
  not a part. `CL.ct_primary()` snaps it.
- **Client wording wins.** A feeder may carry a `spec` (the client's verbatim words); it
  overrides the house template at 100% confidence. BOQ-2's and BOQ-3's costing sheets rewrite the
  client's spec into house wording — a commercial call, not ours.
- **Reference sheets do not end where they look like they end.** BOQ-3's PCC tab carries a whole
  **stale second panel** below its totals row, and its APFC tab a loose `ILLUMINATED PUSH BUTTON`.
  The walker stops at the first totals row *after* GENERAL; without that, abandoned scratch gets
  learned as real.
- **Do not write regex escapes through a shell heredoc.** `\b` was silently turned into a literal
  backspace byte (0x08) twice, so the DG split matched nothing and failed *open*. `is_dg()` uses
  a plain word test now. Use the Edit tool for anything containing a backslash.
- **A kit slot is `(item, occurrence)`.** An ACB carries `POWER WIRE` twice (2.5 and 16 SQMM);
  BOQ-1's ATS carries `CONTROL MCB` twice. Keyed on the item alone, the second is swallowed.
- **The GENERAL block ends with a total in column J/K, not B** — miss that and every scratch row
  below the total gets hoovered into the kit. Its quantities (enclosure kg, busbar kg, wiring,
  BB labour) come off the **generated GA tab** and are live-linked to it (see
  [Panel GA build](#panel-ga-build)); with no GA master present they degrade to blank + REVIEW,
  never invented.
- **A service account cannot create a Drive file** (no storage quota). A new sheet must be made
  by a human once; the scripts then find it by name and fill it.
- **The corpus is 13 workbooks / 14 archetypes** (was 5/7 before 2026-07-16): the original set
  plus `Documents/Darshna Shah/LT PANELS/` — Yash, Colourtex, CTX Chiller (DC), Swintoo PDB
  (SP), DHIPL plug-socket (DC), Acutaas IMCC (design team, whose `REFF` tab holds 9 stacked
  panel BOMs = the motor-starter kit source). `ALL PANEL REFERENCE`'s PCC/APFC tabs are
  byte-identical copies of SLD-2. RAYZON is a *different estimator* (`JP_COSTING`) and scores
  60% against the rest — not blended in. **Estimators never blend**: non-DS workbooks carry
  their own archetypes (`IMCC-DT`, `PDB-DC`, `PDB-SP`, `plug-socket-DC`), and metered boards
  (`distribution-metered`, `lighting`) are separate from `distribution-plain`.
- **Motor starters / VFDs are per-kW kits** (variant `15KW-SD`, `9.3KW-RDOL`, VFD `15KW`),
  plug-sockets per-socket (`3PIN`/`1PH`) — `costinglib.feeder_variant` is the shared key-maker
  and learn/build must agree. Stated HP maps through `HP_TO_KW` standard pairs only; a
  non-standard HP (or unseen kW) is REVIEW, never interpolated.
- **A capacitor stage's rating is its own switch row's rating**, read off the block (Colourtex
  puts a 125A MCCB on a 25 kVAr stage; the 1.8× rule says 63A and is only the fallback). The
  stage extractor takes the FIRST MCB/MCCB row — the block may carry a 6A control MCB further
  down, and last-wins once recorded that as the switch.
- **`MISC. ITEMS` is a block; `GENERAL` is a section.** They both come out of `tail_blocks` and
  look alike in the data, but MISC's rows hang off its own QTY cell (`=F126*F$124`) while
  GENERAL's are counted once each (`=F136`). Band them the same and the arithmetic silently
  changes. `validate_costing.py` matches these two **by name across both kinds** — key it on the
  kind alone and MISC drops out of the comparison without failing anything.
- **`B:C` is merged only inside `GENERAL`** (plus the section/TOTAL bands). Merging every row
  with an empty `DESCRIPTION` instead swallows `NEUTRAL LINK` and `LUGS & FERRULING` in every
  block.
- **`MODEL`/`MRP`/`Disc`/`Net Price` are left empty, not pre-filled with formulas.** The team's
  sheet carries `=I-(I*J)` on every row, but with no MRP yet that renders `₹0` — and *not priced
  yet* must not look like *free*. `panel-boq-pricing` fills them.
- Several plausible rules were **tested and refuted** (phase barrier ≥400A; ≥50 kVAr ⇒ MCCB;
  LED colour by role). They are recorded in `costinglib.REFUTED` and
  `references/expansion-rules.md` so nobody re-adds them.

---

# Panel GA build

The **fabrication half** of a panel costing (added 2026-07-16). Every reference costing tab is
paired with a `GA-*` tab — the sheet where the estimator derives the panel's H×W×D, the enclosure
weight and cost, the busbar sizes/weights/costs, the wiring labour and the busbar labour. The
costing's GENERAL rows quote those numbers. This skill generates that GA tab automatically.

Skill: **`panel-ga-build`** — a **standalone step**, decoupled from `panel-costing-build`
(2026-07-21): costing no longer auto-generates GA. Trigger "add the GA tab to this costing
sheet" → `build_ga.py` (fills GENERAL cells only where empty or already ours — a hand-filled
number is never overwritten). To still get costing + GA in one hand-off, run
`build_costing.py … --expand --with-ga` (opt-in); by default costing writes the priceable
tabs only and leaves GENERAL rows blank + REVIEW for this skill to fill.

## Architecture

**`panels/_ga/`** is the GA master — one JSON per topic, learned from the 92 GA tabs in the
reference corpus by `learn_ga.py` (label-anchored + formula-chain extraction; the knowledge
lives in the team's formulas: `=E8*4*60`, `=(2100+1500)*3`, `=310+15`). `calibrate_weight.py`
fits the enclosure-weight model; **`rates_update.py` is the only sanctioned writer for
`metal_rates.json`** (dated, append-only + supersede — "aluminium is now 480" appends a row).

**`galib.py` + `gafmt.py`** — shared libs, **copied verbatim into both skills' `scripts/`; keep
the copies identical.** `galib` holds the physics constants, the safe expression parser (no
eval), the busbar grammar, `plan_ga()` (schedule → GAModel, pure data) and `ga_matrix()`
(GAModel → grid + style spec). **The generated GA tab reproduces the TEAM's own layout,
cell for cell** (restyled 2026-07-16 at the user's direction): feeder/labour box, the
double-bordered elevation drawing with per-module cells, WEIGHT block, 5-row busbar groups
with red titles and `=$W$4`-style rate anchors, boxed grand totals — Cambria, medium+double
borders only (never thin), zoom 70, the four house fills. Our Confidence/Basis story lives in
a grey PROPOSAL NOTES block at the bottom (the team template has no such columns).
**Link contract = keys, not positions**: `ga_cellmap(model)` computes the 8 linked cells per
sheet (pure over the model, so renderer and link-writers can never disagree; positions move
with panel size — never hardcode a GA address). Every target is a live formula over the GA
body, so an engineer's edit reflows the sheet AND the linked costing tab.
`references/ga-cell-contract.md` documents it. `check_ga_style.py` is the style gate
(predicates vs the reference GA-C1: fonts/fills/border weights/red-bold anatomy/zoom).

**Design stance:** *the reference data decides the numbers; engineering checks watch over
them.* Checks flag, never resize: short-circuit withstand (bar area vs kA×1000/K, K=76 AL /
143 CU), full-size neutral on UPS/IT loads, transport split >~2500mm (adds riser bars + joint
labour), MCB-only boards get no busbar at all (house precedent: UPSDB/UTILITY).

## Commands

```bash
# from .claude/skills/panel-ga-build/scripts/
python galib.py                                                    # self-test
python learn_ga.py "<abs>/Documents/Darshna Shah" "<abs>/panels/_ga"   # re-learn
python calibrate_weight.py "<abs>/panels/_ga"                      # weight model
python rates_update.py "<abs>/panels/_ga" --material AL --rate 480 # dated rates (only writer)
python validate_ga.py "<abs>/panels/_ga"                           # gate 2
python holdout_ga.py  "<abs>/panels/_ga"                           # gate 3
python build_ga.py "<costing.xlsx>" "<abs>/panels/_ga"             # standalone: add GA tabs
python check_ga_style.py "<generated.xlsx>" "GA-<tab>" \
    "<reference.xlsx>" "GA-C1"                                     # style gate vs reference

# GA is decoupled from costing (2026-07-21): build_costing.py does NOT emit GA
# by default. Opt into one combined run with:  build_costing.py … --expand --with-ga
# Otherwise run build_ga.py (above) as its own step.
```

**Verification is four gates, all passing:** (1) `python galib.py` — 44 checks. (2)
`validate_ga.py` replays the team's own inputs through our template semantics: **2,987 checks,
0 failures** over all 92 tabs (plus 107 documented stale scratch cells in the team's own
sheets). (3) `holdout_ga.py` leave-one-workbook-out: phase/earth bar choices **95%**; labour
rates 58% *by design* (vintage drift — 2026 rates should not predict a Dec-2025 job); neutrals
scored separately (per-job policy, not physics). (4) golden VASAI rebuild vs the team's real
GA-C1/C2: wiring +5.6%, AL kg −9%, enclosure 323 vs 325 kg, dims within one section width;
pricing leaves GA tabs byte-identical; BOQ-1/2/3 gates unchanged with GA on and off
(`validate_costing.py --ga`).

## Conventions & gotchas

- **Labour rates are banded AND vintage-dated, never flat** — one workbook charges ₹1,000/₹400/
  ₹1,500 for three MCCB sizes; AUTISM (Dec-2025) sits below the 2026 rates. `_labour_rate` uses
  newest-vintage mode; no precedent → REVIEW, never a guess.
- **The reference GA tabs drift by columns per workbook** (totals at X24/W38/AF118…; PDB-GA
  skips a column mid-row). Extraction anchors on labels + formula chains, never coordinates.
  Only OUR generated tab has fixed geometry.
- **Learning exclusions are load-bearing:** RAYZON (`JP_`) is a different estimator; orphan
  tabs (`GA-APFC (2)`) are scratch; AUTISM's tabs carry **three side-by-side rate scenarios**
  and only the topmost-leftmost group per material is real (`alternate: true`). The `ALL PANEL
  REFERENCE` workbook never seeds rates — its filename date is a copy date.
- **107 of the team's neutral "required mm²" cells are stale copy-paste** (a 5000A title over a
  ÷4000 formula). Non-load-bearing — the chosen bar and price never read them; gate 2 checks
  each cell's own arithmetic and reports the title mismatches as corpus warnings.
- **`classify_general_item`, never substring tests**: the enclosure wording itself contains
  "BUSBAR" ("…WIRE AND BUSBAR COVER…"), and "CURRENT DENSITY" contains "CU".
- **The size/bar text goes INSIDE the costing item text** (team style) — `housefmt` merges B:C
  on GENERAL rows and would swallow a DESCRIPTION. `canon_general` folds it on both sides, so
  validation agreement does not move.
- **The labour-table SUM range is the authority** — RAYZON keeps an ₹8,000 lump *outside* its
  own `=SUM(G6:G12)`; a row outside the team's sum is not wiring. RAYZON also uplifts ×1.4
  where DS uses ×1.3 (AUTISM ×1.2).
- **Two-class weight model** (compartmentalized PCC/MCC/IMCC/APFC vs distribution boards),
  fitted on first weight blocks only — a tab's second WEIGHT block is a second enclosure whose
  dims the tab doesn't carry. One blended fit misses DBs by ~30%; split, both classes sit
  ~±15%, shown as the low/high band like the team's own sheets.
- **Judgment stays judgment**: vacant ways (~15% proposed), C-channel lump, final enclosure kg,
  dimensions/arrangement — proposed + REVIEW with a basis; the job JSON's optional per-panel
  `"ga"` block overrides at 100%. The team bills O/G joint labour at *frame* amps where we bill
  at rating — a known, visible variance.
- GA tabs carry **no `ITEM DESCRIPTION` header**, which is exactly what keeps
  `panel-boq-pricing --tabs auto` excluding them — that invariant is what makes the chain safe.

---

# Termination pricing

A **third, independent category** (added 2026-07-27). Prices what terminates a cable — **glands,
shrouds, earth tags, lugs, terminals, ferrules and crimping tools** — from manufacturer lists in
`pricing/termination-master.xlsx`. It shares the other categories' *shape* (thin SKILL.md, fat
scripts/, one Excel master, append-only + supersede, idempotent ingest, a payload gate, golden
anchors) but **no code**. Do not merge it with cable or panel pricing.

## Why it is not part of cable pricing

- **You find a cable by what it is; you find a gland by what fits.** A cable is an exact-match
  lookup on `brand|product_type|voltage_grade|conductor|insulation|armour|cores|size_mm2`. A gland
  is chosen by which **OD band** the cable falls into (34.5 mm → 33-37 → `MCF 07`). The cable
  engine only ever accepts an exact match, on purpose.
- **One product code carries three prices** — entry thread inch / metric / NPT. `MCF 07` is
  ₹1,708 / ₹1,759 / ₹1,831. The cable `rates` sheet has one `base_rate` and nowhere to put three.
- **Different commercial mechanics** — no FRLS-style loadings; trade discounts and packing-per-box
  instead, priced per piece not per metre.
- The eventual deliverable is a **kit** (1 gland + cores × lugs + 1 shroud), not a rate.

The structural analogy is `panels/panel-master.xlsx`: one row per orderable part number,
spec-indexed, `brand` on every row, multi-brand.

## What is done and what is not

**Ingest is done for both lists.** `termination-price-ingest` — trigger "new termination price
list" / "new gland price list" / "new lug price list". **1,566 parts, all priced:**

| brand | W.E.F. | parts | covers |
|---|---|---|---|
| METAL CRAFT | 01-07-2026 | 412 | glands (301) + shrouds (111) |
| BRACO | 21-12-2025 | 1,154 | 294 glands, 54 shrouds, 10 earth tags, **769 lugs / terminals / ferrules / connectors**, 23 tools, 1 consumable |

`find_gland.py` and `find_lug.py` make the book usable today.

**Both brands sell glands, so they compete on the same OD band** — a 34.5 mm armoured cable
returns Braco `BPW 07`/`BPF 07` beside Metal Craft `MCW 07`/`MCF 07`/`MCF IIC 07`. That
comparison is the whole reason the two lists share one master.

**Cable diameters are loaded, and so is the team's own gland assignment** (2026-07-30). The
authority is `cables/Input Files/End Termination Kit Master Sheet.xlsx` — 367 rows — split into
**two sheets on purpose**:

- **`cable_od`** ← its columns A–F. **365 cables with a diameter**: 4–400 sq.mm in 1/2/3/3.5/4
  core, Al and Cu, **armoured and unarmoured**, plus 1.5/2.5 sq.mm control cable from 2 to 61
  cores. This is cable physics and answers for any gland maker.
- **`gland_map`** ← its columns G–J. **903 rows**: for this cable, which gland, per kind
  (**SC / DC / WP / FLP**). This is a commercial decision against ONE maker's range.

Fold them together and Metal Craft's codes become a property of the cable, which they are not —
no second maker could be added without rewriting the diameters. Split, the diameter stays the
pivot: an unmapped maker is still selected by band-searching the same OD.

The older 27-row Polycab table is kept as history; **newest `effective_date` wins** per cable
(`_newest()` in glandlib, and in `find_gland.py`). That matters — the new master puts
3.5C×95 Al armoured at **37.2 mm** where the old sheet said 34.5, and that is a different gland
(`MCF 08`, not `MCF 07`).

`append_cable_od.py` (now also accepts a JSON payload) and `append_gland_map.py` are the only
sanctioned writers; `termination/_initial-ingest/gen_cable_od.py` regenerates both payloads.

**There is NO discounts sheet, by instruction** (user, 2026-07-27): *"I don't want you to create
any master... on a case-to-case basis you can just pass the discount. We will tell you."* Trade
terms move per job and per negotiation, so a stored discount would go stale silently and quote a
wrong net with full confidence. Every `rate` is the **printed list price**; a discount is passed
at query time (`--discount 45`) and never persisted.

**Gland BOQ pricing is done** (2026-07-27). `termination-boq-pricing` — trigger "get the gland
size and rate" / "price the glands" / "add the gland columns". Takes a categorized client
enquiry and fills **which gland, and what it costs**, with a confidence and a one-line basis on
every row. See [Gland BOQ pricing](#gland-boq-pricing) below.

**Shroud selection is done** (2026-07-30). Once the gland is chosen the shroud follows
deterministically — `GL.select_shroud()`: the coded ranges print a shroud against each gland code
(`fits_code`), and the medium-duty ranges, which print no part numbers at all, are matched on
`gland_size_mm`. Verified across the whole End Termination Kit master: **all 46 gland codes it
assigns have a shroud, and all 15 medium-duty sizes do.** Gland and shroud are two columns each
in the output block, because they are two lines on the team's own sheet.

**Lug selection is done too** (2026-07-30). It was deferred because size + hole does not identify
a lug — `R-003`/`R-049`/`R-004` all sit at 1.5 sq.mm / 4.2 mm at different prices — and the user
then supplied the missing half: **copper is bought on hole 10**, aluminium ignores the hole
because its prices are flat. `luglib.py` holds it. Metal and type come from the line's own
*"with Al/Cu … Lugs"* phrase, long barrel from the Remarks, quantity is the core count rounded up.
Verified against the team's own sheet: **26 of 27 lug lines reproduced exactly**, the 27th being
an inconsistency in their sheet (see the gates below). So one cable line now shows its whole kit:
gland + shroud + lugs.

**Still deferred:** ferrules / end sleeves (no selection rule given) and the quantity roll-up —
**each cable takes TWO kits, one per end**, which nothing here multiplies. The team's rulebook is
recorded in `termination-boq-pricing/references/gland-selection-rules.md`.

## Architecture

**`pricing/termination-master.xlsx`** — 5 sheets: `catalog` (one row per orderable part),
`brands`, `ingestion_log`, `cable_od` (cable → outside diameter, the half no price list
carries) and `gland_map` (cable → which gland, per kind, per maker — the team's own answer).
**No discounts sheet** — see below.

**`termlib.py`** — the shared library: `SCHEMA`, `norm_text`/`norm_num`/`norm_code`, the item-class
taxonomy, `parse_od_range`, `parse_size_token`, `classify_thread`, `band_contains`, `synth_code`,
`snap_cores`/`od_sig` (the `cable_od` identity). `python termlib.py` runs a 52-check self-test.
It is **copied verbatim into both skills' `scripts/` — keep the two copies identical**, the same
rule the cable and panel categories follow.

**Ingest:** `pdf_pages` (plan / W.E.F. / rasterize) → read visually → payload →
`validate_payload` → `backup_master` → `append_catalog` → `recompute_supersede` → `archive_pdf`
→ `spot_check`. `append_catalog.py` **is** idempotent. `recompute_supersede.py` also refreshes
the `brands` sheet from what is really loaded.

`termination/_initial-ingest/` regenerates both payloads, so either ingest can be reviewed and
re-run without re-reading the PDFs:
- **`gen_metalcraft.py`** — the scan transcribed in code (it has no text layer at all).
- **`braco_extract.py` + `gen_braco.py`** — Braco has a good text layer but a hostile layout, so
  the grid is recovered by **coordinates** and each row is classified by its **catalogue-number
  prefix** (40 of them, mapped after reading all 17 data pages visually). Position cannot be
  trusted for classification: page 8's two side-by-side tables are vertically offset, so one
  visual line carries an `RI-` insulated ring terminal AND an `RD-` double-grip one.

## Commands

```bash
# from .claude/skills/termination-price-ingest/scripts/
python termlib.py                                                     # self-test
python init_termination_master.py "<abs>/pricing/termination-master.xlsx"  # refuses to overwrite
python pdf_pages.py "<pdf>" --plan | --wef | --rasterize "2-6" "<scratch>" --dpi 170
python validate_payload.py "<staging>/<brand>_catalog.json"           # gate
python backup_master.py  "<master>" "<abs>/termination/_backups"
python append_catalog.py "<master>" "<staging>/<brand>_catalog.json"
python recompute_supersede.py "<master>"

# the diameter + gland-assignment master (End Termination Kit Master Sheet)
python "<abs>/termination/_initial-ingest/gen_cable_od.py" \
    "<abs>/cables/Input Files/End Termination Kit Master Sheet.xlsx" \
    "<abs>/termination/incoming/_staging"
python append_cable_od.py   "<master>" "<staging>/cable_od.json"
python append_gland_map.py  "<master>" "<staging>/gland_map.json" [--dry-run]
python archive_pdf.py "<master>" "<pdf>" "<abs>/termination/price-lists" "<Brand>" "<YYYY-MM-DD>" <rows> TRUE "notes"
python spot_check.py "<master>" [--brand "<Brand>"] [--anchors]
python report_ingestion_log.py "<master>"                             # which list, which date

# read-only query helper -- which gland fits, and what does it cost
python find_gland.py "<master>" --od 34.5 --armoured --flameproof IIA-IIB
python find_gland.py "<master>" --code "MCF 07"
python find_lug.py   "<master>" --size 95 --class LUG_ALUMINIUM
python find_lug.py   "<master>" --size 70 --hole 10.2
python find_lug.py   "<master>" --classes          # what lug classes exist

# regenerate either payload from its transcription / extractor
python "<abs>/termination/_initial-ingest/gen_metalcraft.py" "<abs>/termination/incoming/_staging"
python "<abs>/termination/_initial-ingest/gen_braco.py" "<braco.pdf>" "<abs>/termination/incoming/_staging"
python "<abs>/termination/_initial-ingest/braco_extract.py" "<braco.pdf>" --page 8   # debug a page
```

**Verification is four gates, all passing:** (1) `termlib.py` 45/45; (2)
`init_termination_master.py` refuses to overwrite; (3) **15/15 golden anchors** (9 Metal Craft +
6 Braco) plus integrity — every shroud's `fits_code` resolves, every gland is identified, no
duplicate live identities; (4) re-running `append_catalog.py` adds **+0 rows**. The cable
system's own golden run still reproduces RR 978 / Polycab 949 after the master rename.

## Conventions & gotchas

- **One code, one thread standard, one row.** ET / METRIC / NPT are three orderable parts at three
  prices. `thread_standard` and `material` are IN the identity key — drop either and `MCF 07`
  collapses to one row losing two thirds of its prices, and Braco's SS304/SS316 pair becomes one
  part. Same reason `recompute_supersede.py` groups on `VARIANT_KEY`, not on the code alone.
- **The team buys on the METRIC column** (their working sheet prices `MCF 07` at ₹1,759 and
  `MCW 011S` at ₹3,675). That is their commercial choice, not a rule — all three are stored.
- **Armour, gas group and IP rating are different products, not attributes.** `MCW 07` (armoured,
  OD 33-37, ₹1,546) vs `MCW 07 UN` (unarmoured, OD **33-36**, ₹1,364); `MCF 07` (IIA/IIB, ₹1,708)
  vs `MCF IIC 07` (IIC, ₹1,794). Note the OD bands differ between armoured and unarmoured.
- **The column header can lie about the thread.** Metal Craft p6's unarmoured table is headed
  "Entry Thread ET" but its cells mix inch sizes with `M28`/`M40`/`M42`/`M70`. `classify_thread`
  reads it **per row**, never from the header.
- **Some parts are printed with no part number at all** — Metal Craft's whole medium-duty page
  (159 of the 412 rows). Those carry a `~`-prefixed identity from `synth_code()` and a note.
  **A `~` code is ours and must never reach a purchase order.**
- **Shrouds are their own rows**, not a column on the gland — the team counts and discounts a
  shroud as a separate line. `fits_code` links it; where the parent gland has no code either, the
  shroud carries `gland_size_mm` instead.
- **A blank `rate` is deliberate** — "listed but this document does not price it" is a different
  answer from "no such part". Nothing may read it as zero.
- **Record the list as printed; flag, never fix.** Ingested as-is and noted: `M 50` packing
  printed **104** where the column otherwise descends to 4; `MCF 011S` NPT ₹3,696 printed *below*
  its metric ₹3,965; `MCF IIC 05` metric above NPT; `MCF IIC 010` ET above metric.
- **Size + hole does not identify a lug** — at 1.5 sq.mm / 4.2 mm hole Braco carries `R-003`,
  `R-049`, `R-004`… at different prices. `find_lug.py` still returns every candidate grouped by
  family and refuses to pick; it is a browse tool. **Pricing is a different matter since
  2026-07-30**: `termination-boq-pricing/scripts/luglib.py` selects on the team's own rule
  (copper on hole 10, aluminium anywhere since its prices are flat) and reproduces their sheet.
  Do not "fix" `find_lug.py` to pick one — the two answer different questions.
- **We cannot see what separates `R-0xx` from `R-1xx`.** At one size and one hole the book prints
  two parts at different prices (₹20.20 vs ₹24.15 at 16 sq.mm), the team always takes the dearer,
  and it is always the `R-1xx` one — but the ingest maps every `R-` code to one family, so nothing
  records *why*. Taking the dearer matches their sheet; ask the team what the two sub-ranges are
  and this becomes a real rule instead of a price proxy. **Open question.**
- **Braco extraction is by coordinates, classification by prefix — never by position.** Four
  layout traps, each of which silently corrupted the payload once:
  (1) *side-by-side tables are vertically offset* (p8), so a visual line holds two different
  products; (2) *two stacked tables can share one x-range* (p12 long-barrel over heavy-duty), so
  header ownership must be resolved by y first, then x; (3) *two side-by-side tables can share
  one header band-set* (p15 standard vs long-barrel aluminium), so the row's own cell x is the
  only separator — using the header's xmin labelled all 44 long-barrel terminals as the cheaper
  standard part; (4) *merging stacked header lines sorts tokens by x*, so `CAT NO.` over
  `PG THREAD` becomes `PG CAT THREAD NO.` — header roles must match on the distinguishing word
  alone (`CAT`, `PVC`), not on adjacency. That last one silently dropped all 54 shrouds.
- **Braco's SIBG glands are tabulated by entry thread size, not cable OD.** Both the payload gate
  and `spot_check.py` accept a thread size in place of an OD band — keep the two rules in step or
  the gates disagree with each other.
- **The in-line connectors are sized `1.5-J-15`** — conductor size, joint marker, barrel length.
  The `J` stops a plain numeric parser dead and left all 63 connectors with no size.
- **Inch marks are curly quotes in the PDF** (`BPW 3/8”`, U+201D). Stored as printed;
  `norm_code` folds them so lookups on a straight quote still hit.
- **Bands overlap at their endpoints and are per-series.** 12 mm sits in both `08-12` and
  `12-16.5`. `find_gland.py` reports every candidate and refuses to pick one.
- **All rates are ex-works; taxes and packing extra.** Never add tax silently — same rule as cables.
- **No discount is stored, ever.** Every figure in the book is the printed list price; the
  finders take `--discount <pct>` per query and say plainly that it was not persisted. Do not
  re-add a discounts master — it was removed on the user's instruction because trade terms move
  per job and a stale one quotes a wrong net at full confidence.
- **A cable diameter is looked up, never guessed.** `find_gland.py --cable` resolves the OD from
  `cable_od` and **stops with an explanation** when the cable is not in the reference. The wrong
  band is the wrong gland.
- **The reference sheet's tolerance separator is a U+FFFD replacement character** — the `±` was
  already lost when that workbook was saved. `norm_text` maps U+FFFD to a double quote (added for
  the gland tables' inch marks), so tolerance parsing must run on the RAW cell value.
- The triage step already classifies these rows as Category **"Cables & termination"** with
  Action-1 = Price List. Same vocabulary — that is the join between the two steps.

## What the lists do NOT cover (report this, never assume silence = zero)

- **Metal Craft prices glands and shrouds only.** They manufacture lugs and terminals (their back
  cover shows them) but this document does not price them. **Braco is the lug source** — 769 lug
  / terminal / ferrule / connector parts.
- **Cable outside diameters.** Neither list carries them; they come from the *cable* maker's
  catalogue. Without that table nothing can pick a gland automatically from a BOQ line — which is
  why `find_gland.py` takes an OD as input rather than deriving one.

---

# Gland BOQ pricing

The **pricing half** of the termination category (added 2026-07-27), alongside
`termination-price-ingest`. Skill: **`termination-boq-pricing`** — trigger "get the gland size
and rate" / "price the glands" / "add the gland columns". Step 2 after `tender-categorize`.

Takes a categorized client enquiry and writes **the team's own layout, column for column** (user,
2026-07-30: *"follow the formatting exactly as per the working of this sheet"* —
`cables/Input Files/U1-PP-Gland-Lot-1 - Working.xlsx`). Two header rows, a merged group band over
the column names:

| Gland (4) | Lug (5) | Shroud (3) | Total | *ours* |
|---|---|---|---|---|
| Size · Rate · Disc · Net Rate | Qty · Rate · Total Rate · Disc · Net Rate | Rate · Disc · Net Rate | Rate | *Confidence · Reason* |

All three groups are filled. **Shroud has no Size column** (the team records only its rate; which
shroud goes in the Reason) and neither does **Lug** (which lug goes in the Reason; Total Rate is
`Rate × Qty`, their formula). **Three discount columns** — gland, lug, shroud — because their
sheet discounts them differently; all three are created and never filled. Confidence and Reason
are ours and sit after Total Rate under their own band, leaving the team's span byte-for-byte
theirs.

## Architecture

- **`glandlib.py`** — all the gland judgment: `parse_cable_spec` → `classify_gland` →
  `resolve_od` → **`lookup_gland_map`** (the team's own answer) → `select_gland` (the fallback
  band search) → `select_shroud`. `python glandlib.py` runs a **99-check self-test**.
- **`luglib.py`** — all the lug judgment, added 2026-07-30: `classify_lug` (metal + type from the
  line's own *"with Al/Cu … Lugs"* phrase, long barrel from the Remarks) → `parse_standalone_lug`
  (a lug line with no cable) → `lug_quantity` (cores, rounded up) → `select_lug` (aluminium
  ignores the hole; copper takes **hole 10**). `python luglib.py` runs a **44-check self-test**.
- **`glandprice.py`** — the engine. `find_header` (by label, never by row number) → `price_row`,
  one verdict per line. Shared by the dry run and the writer; touches no file.
- **`fill_gland_columns.py`** — backs the sheet up, writes the block, styles it, runs the gates,
  emits a markdown report. **`detect_gland_items.py`** is the `--dry-run` front end.
- `termlib.py` is the **verbatim copy** from the ingest skill. Keep them identical.

## Commands

```bash
# from .claude/skills/termination-boq-pricing/scripts/
python glandlib.py                                                  # self-test
python detect_gland_items.py "<sheet.xlsx>" "<master>"              # writes nothing
python fill_gland_columns.py "<sheet.xlsx>" "<master>" --anchors-only \
    --validate "<the team's own working sheet.xlsx>"                # gates only
python fill_gland_columns.py "<sheet.xlsx>" "<master>" \
    --validate "<working.xlsx>" --report "<abs>/.../gland-pricing-report.md"
```

**Verification is four gates, all passing** (re-anchored 2026-07-30 to the End Termination Kit
master, extended the same day to cover lugs): (1) `glandlib.py` **99/99** and `luglib.py`
**44/44**; (2) **11/11 golden anchors** — gland code, gland rate, shroud rate **and** lug quantity
+ rate, each expectation read off the source document (that workbook's columns F–J for glands, the
team's working sheet columns M–N for lugs), never copied from this engine's output (an anchor taken
from the thing it polices proves nothing). Metric rates — run this job with `--thread METRIC`;
(3) `--validate` against `U1-PP-Gland-Lot-1 - Working.xlsx`: glands **7 exact, 11 explained,
0 unexplained**, lugs **26 exact, 1 differs**; (4) re-run the appenders → **+0 rows**, the write
block is overwritten in place (P–AD) never appended, no second group row is inserted, and the
**78-cell formatting comparison against the team's sheet stays at 0 mismatches**.

**The one lug difference is their sheet's own inconsistency, not ours.** Sr 26 (70 mm aluminium)
has "Long barrel" in its Remarks but was priced ₹22.70, the *standard* rate; their 240 mm and
120 mm lines with the same remark did take the long-barrel rate. The stated rule gives ₹27.10.
Reported, never special-cased. **Open with the user.**

**Adopting the master moved 12 of 18 gland lines on U1-PP** — net **−₹57,092** at list price on
that job. Two of them are the old "oversized aluminium" question: `MCW 011S` → `MCW 09`/`MCW 010`,
about ₹1,200/pc cheaper. The rest is the tolerance change. Full line-by-line comparison:
`cables/Categorized/U1-PP-change-report.md`.

## Conventions & gotchas

- **A scope note carries down; what is inherited is a DECISION, never the text**
  (added 2026-07-30 for `Cable End Termination Kit Test 1`). Not every enquiry repeats the gland on
  every line — this one states "Double Compression weather proof Cable Gland with PVC shrouding"
  **once** and then lists 25 bare cables, and without inheritance all 25 come back N/A although the
  master carries every one. `section_scope()` tracks it, as the cable engine inherits a section spec.
  The gland **kind** is one classified decision and carries down safely; the lug **metal cannot** —
  a scope note names *both* metals ("Al lugs for Al cables and copper lugs for copper cables") and
  `_METAL_RULES` puts CU first, so concatenating the note onto each row prices every **aluminium**
  cable with **copper** lugs. Verified on the 300 sq.mm line. `parse_metal_rule` detects the
  conditional form and resolves it per row from that row's **own** conductor. A scope line is
  discriminated **structurally** — it describes no cable — never by a length cap, and a line that
  merely mentions a metal or a ring ("Copper wire earthing ring shall be provided…") contributes
  **nothing**, or copper lugs land on the rest of the sheet.
- **Where a scope asks for lugs but names no metal, the row's own conductor settles it at 100%**
  (`LL.HOUSE_METAL_RULE`). Scored 90% at first as a house-rule inference and corrected by the user
  (2026-07-30: *"across the entry, AL and CU are already mentioned… then why have you put 90%
  against those?"*). A lug's metal must match the conductor it is crimped onto, so once the line
  says AL or CU the metal is **determined, not assumed** — the team's rulebook (*"the material of
  Lugs vary according to the material of cable"*) only records where it was written down. **Do not
  score a stated fact as a guess**; a confidence below 100 has to name a decision the estimator
  could actually disagree with.
- **A word in a scope paragraph belongs to the noun it sits next to — check every one.** A scope
  note covers cable, gland, lugs, earthing and workmanship at once, and three keywords lifted out
  of one silently mis-priced whole sheets (all 2026-07-30, none failed loudly):
  **`Al`/`copper`** → the mapping, so a concat put copper lugs on every aluminium cable;
  **`insulated`** → *"XLPE **insulated** FRLS"*, the CABLE, read as an insulated ring lug whose
  range stops at 4 sq.mm, so every Test 2 line ≥10 sq.mm came back unpriced;
  **`flexible`** → *"earth bar or **flexible** copper mesh"*, the EARTHING BRAID, which routed all
  12 of Test 3's **armoured** lines into the unarmoured range — cheaper glands that cannot clamp
  armour. Fixes: `_INSULATED_RE` needs a lug word within two tokens with `_CABLE_INSULATION_RE`
  stripping the cable's clause first; `_FLEX_CABLE_RE` needs CABLE/CORE/CONDUCTOR, via
  `GL.is_unarmoured()`. Each carries an **import-time assertion listing the true AND false
  positives** (`_selftest_armour_forms`, `_selftest_area_forms`) so simplifying a pattern fails at
  once.
- **Two plain parsing gaps, each of which made a whole sheet read as nothing of ours:**
  `\bGLAND\b` **missed the plural** — Test 3's scope says "cable glandS", so it was not recognised
  as a scope and all 16 lines came back "not a gland line" (now `\bGLANDS?\b`); and the area unit
  **`mm²`/`mm2`** was not accepted beside `SQ.MM`, so every Test 3 line parsed as "not a cable"
  (`_AREA` now takes all three spellings, longest first — `norm_text` folds the U+00B2 to a plain 2).
- **A COPPER cable takes a copper lug even when the scope says "bimetallic"** — at 100%, nothing on
  the row. The lug metal follows the conductor and that rule is confirmed, so a blanket "Bimetalic"
  (client's spelling, one `l`) does not override it; aluminium lines still take the bimetallic
  range. `flag_it=False` in `luglib.FALLBACK_TYPE`.
- **A flag must mark a decision the user could make differently.** Those copper rows were first
  flagged 90% with a note about aluminium-to-copper transitions — true, and entirely beside the
  point (user: *"everything is CU, so you have to label that as copper only. Why is there this
  confusion?"*). If the inputs settle the answer, do not dress the reasoning up as a substitution.
  Contrast the copper-ring-above-150 case, where the 90% **is** right because a different product
  at an unpredictable price really is being supplied.
- **The golden anchors belong to ONE job, and the gate skips rather than crying wolf.** They were
  measured on U1-PP, a **flameproof** enquiry, so every expected code is an `MCF …`; a weatherproof
  sheet correctly answers `MCW 03` and scored 0/11. `anchors_apply()` decides on the **kind of gland
  the sheet asks for**, not on fragment matches (a `4C X 6 SQ.MM` line exists on both sheets, the
  expected code does not). A gate that fails on correct output teaches everyone to ignore it.
- **A BOQ extract may carry NO header row at all** (2026-08-07). This tender's per-category
  extracts in `tenders/categorized/Cables/` — End-Termination-Working and its three siblings —
  open straight into `4.2 | LT Cable termination…` and list cables under a bare `Nos`. Every line
  is readable and the tab was refused in one line for want of the word DESCRIPTION.
  `glandprice._infer_header()` recovers it **structurally**, mirroring `earthprice._infer_header`,
  and must clear a bar (prose AND a unit-or-quantity column) or the tab is still refused. Our own
  columns are excluded **first** (on a re-run `Reason` is the longest prose on the sheet), and
  **`walk_from` is separate from `row`** — an inferred sheet's first line IS the scope note, so
  starting at `row + 1` loses the gland kind and every cable comes back N/A. Such a sheet gets
  **two** inserted rows (band + headers) and the header is then **shifted, never re-inferred**.
- **A gland BODY is a product, not an attribute** (2026-08-07). Section 4.4 of
  End-Termination-Working asks for a *"PVC PG Type cable gland"*; the engine priced it from the
  brass DC unarmoured range at **Rs 164,492 where the nylon PG range is Rs 10,036** — Rs 154k on
  five lines, at 100% confidence. `_flag_gland_body()` **flags and names the PG part + rate,
  never switches** (brand slices never cross, and "PVC Double Compression" is self-contradictory:
  a moulded PG gland is single-compression), capping the row at 60% CONFIRM. The match must have
  `PVC` qualifying GLAND within four words and **not** a shroud — section 4.2 says "with PVC
  shrouding" and "PVC hood" over brass glands, so a bare `PVC` would flag the whole tender. Guarded
  by an import-time assertion listing true AND false positives; fires on zero other corpus rows.
- **Look it up before deriving it** (user, 2026-07-30). `gland_map` holds the team's own finished
  answer per cable per kind; where it has an entry **that IS the answer, taken as printed, 100%**.
  The band search is the fallback for cables the master does not carry, and its reason text says
  so. `lookup_gland_map` runs *before* `select_gland` in `price_row`.
- **The mapped answer gets NO tolerance added** (user, 2026-07-30). The team assigned each gland
  against the **nominal** diameter themselves, and the End Termination Kit master has no tolerance
  column at all. Re-deriving on nominal + tolerance up-sizes about half the rows and overwrites the
  judgment the sheet exists to record. The +tolerance rule below still governs the fallback path.
- **Size on the diameter PLUS its tolerance — FALLBACK ONLY** (user, 2026-07-27; scoped down
  2026-07-30). For a cable *not* in the master, `Dia-15 +/- 2` is sized for 17 mm and the
  plain-diameter gland goes in the **Alternate** column so the cost of the tolerance is visible
  rather than silently spent.
- **Newest reference wins.** `cable_od` is append-only, so one cable can hold diameters from two
  documents. `_newest()` keeps only the latest `effective_date` — otherwise the answer depends on
  load order. 3.5C×95 Al armoured is 34.5 mm in the old sheet and **37.2 mm** in the new one, which
  is `MCF 07` vs `MCF 08`. Both `glandlib` and `find_gland.py` apply it; keep them in step.
- **A `~` code is ours and must never reach a purchase order** — and *every Metal Craft shroud*
  carries one, as does the whole medium-duty gland range. The output prints what the list itself
  prints: `PVC shroud for MCF 08`, or `38mm PVC shroud`. `TL.is_synthetic` is the guard.
- **The shroud follows the gland, not the cable.** Whatever chose the gland — the mapping or the
  band search — `select_shroud` starts from that part: `fits_code` for the coded ranges,
  `gland_size_mm` for medium duty. A missing shroud is stated on the row; it never silently
  reduces the kit to a bare gland.
- **The lug's metal and type come from the LINE'S OWN description, never from the cable**
  (user, 2026-07-30). The descriptions say it outright — *"with **Al** Ring type Lugs"*,
  *"with **Cu** Ring / Pin type Lugs"*. Load-bearing: on five of the team's lines the *cable*
  never says copper, so reading the conductor instead leaves them unpriced. "Ring / Pin" → ring,
  the team's choice every time, declared as an assumption. **Long barrel comes from the Remarks.**
- **Copper lugs are bought on hole 10** (user: *"for copper we usually take 10"*), aluminium
  ignores the hole entirely (19 of 20 sizes carry one rate). Three rungs, all exercised by the
  real book: hole 10 where it exists (9 of 13 sizes) · the largest hole **below** it at 1 and
  1.5 sq.mm · the smallest **above** it at 120 and 150, whose tables start at 12.7. Reproduces
  the team's own six copper lines exactly, including 16 sq.mm at ₹24.15 where a naive
  "dearest at that size" rule gives ₹24.20.
- **The copper tie-break is a fact only at the sizes the team's sheet covers.** Two or three parts
  share hole 10 at 9 of the 13 sizes and the team took the dearer every time — but only 5 sizes
  are evidenced. Elsewhere it is an extrapolation worth real money (₹33.45 vs ₹52.65 at 25 sq.mm),
  so the row says CONFIRM at 75%. `luglib.VERIFIED_TIEBREAK_SIZES` is the list; extend it only
  from a real priced sheet.
- **Lug quantity is the core count rounded UP** — 3.5C → 4 — and is **not** doubled for the two
  ends of the cable. The team's own sheet quotes the per-cable figure; doubling here would
  silently double every lug line on the job.
- **A lug is priced independently of the gland.** A row can have the right lug and a REVIEW gland
  (5C × 6 sq.mm does), or a lug and no gland at all (`COPPER RING LUGS, 16MM`, Qty 1). Neither leg
  may fail the other. Correspondingly, `_NOT_OURS` no longer skips `LUG`/`TERMINAL` — with that
  guard in place none of the 9 rows the triage step labels "Lug" would price at all.
- **Copper rings stop at 150 sq.mm — above that the answer is a TUBE terminal** (user,
  2026-07-30: *"when you don't find it in the ring terminal, you have to consider it in the tube
  terminal, because if you see in the price list in the tube terminal we have this price"*).
  Braco's `COPPER CRIMPING RING` ends at 150; `COPPER TUBE TERMINAL (HEAVY DUTY)` runs to 1000, so
  a 240 sq.mm copper cable is priced as a tube terminal, not left as a gap. This **reverses** the
  earlier "never substituted" rule. **And a tube terminal is LIGHT DUTY by default** (user, same
  day: *"by default it should always be light duty"*) — the book prints three tube ranges at one
  size and they are far apart: at 240 sq.mm light duty is **Rs 450** (`CT - 29`), heavy duty
  Rs 604, heavy-duty long barrel Rs 730. **Heavy duty only when a line names it**, or every
  substituted line is ~34% over. `luglib.FALLBACK_TYPE` holds the chain and `family_chain()`
  builds it (`TUBE` → light, `TUBE_HEAVY` → heavy); the note is marked `SUBST:` so it is **raised
  onto the row, names which tube range plus the part number and rate, and caps the confidence at
  90%** — the substitution is correct but must never be invisible. **That 90% is confirmed
  correct** (user, 2026-07-30, on both the 240 and 300 sq.mm copper rows: *"this 90% that you have
  captured also looks perfect"*) — do not raise it to 100% and do not silence the flag. Aluminium
  has no chain (one range covers every priced size). **Braco still prints no long-barrel copper
  ring**, and bimetallic lugs are used only when a line asks for one by name.
- **The copper tie-break is confirmed at 25 sq.mm** (user, 2026-07-30, reviewing the
  `3C x 25 sq.mm CU` row: *"this 75% row item that you have considered is perfect"*). Three parts
  share hole 10 there at Rs 33.45 / 38.35 / 52.65 and Rs 52.65 is right, so 25 joined
  `VERIFIED_TIEBREAK_SIZES` — now **1.5, 2.5, 4, 6, 10, 16, 25**. 50 and above are still
  extrapolations and stay at 75% CONFIRM.
- **The Reason cell is blank at 100% and one short line below it** (user, 2026-07-30: *"for the
  100% match I don't want to see such long stories... for less than 100%, just show the reason in
  a maximum of one to two lines"*). It answers exactly one question — *why is this not 100%* — and
  says nothing when there is nothing to answer. `brief_reason()` renders it from the verdict's
  `_whys` only; the full pointer list stays on `basis` and goes to the markdown report, where
  length is free. A `why` is a decision the estimator could disagree with (unverified tie-break,
  substituted product); everything else is a detail and does not reach the sheet.
- **Each Net column is a guarded formula written only where there is a rate.** Two rate columns
  now (gland and shroud) drive two Net columns off one shared `Disc %`; `NET_PAIRS` holds the
  pairing. An unpriced gland or an absent shroud leaves its Net genuinely blank rather than ₹0.
- **A client-stated `Gland Hole - NN MM` is a flag, not an instruction** (user, 2026-07-27).
  Price on the diameter, name the disagreement, drop to 60%. For a 38 mm cable with a 63 mm hole
  the M63 candidates are `MCW 010A`/`011S`/`011` — three answers, none of whose bands contains
  38 mm. It cannot select.
- **Diameter precedence: the OD reference master (`cable_od`) FIRST** (user, 2026-07-27: *"I
  always want you to use the details as per our outer diameter reference master sheet"*), then
  the client's note only where the master does not carry that cable, then **REVIEW with no rate**.
  Where both have a value and disagree, the master wins and the client's figure is printed at 75%.
  This is the **opposite** of the client-first rule in panel costing — there the client names
  components we must quote; here they are quoting a measurement the team already holds
  authoritatively. Never interpolate a diameter.
- **Clearing beats overwriting when the block changes shape.** The writer matches
  `ALL_OUR_HEADERS` — current *and* legacy — and clears that whole span. The block went from ten
  columns to six on 2026-07-27; matching only the current headers would have stranded three old
  columns on the sheet still holding the previous run's numbers.
- **Formulas are written in the team's own idiom**, not ours: `=Q3-(Q3*R3)` for a net,
  `=S3+X3+AA3` for the total. With the discount cell empty that shows the **list** price, which is
  exactly what undiscounted means. One is written only where there is a rate, so an unpriced gland
  or an absent shroud stays genuinely blank rather than showing 0.00.
- **The output block reproduces the team's formatting exactly, and that is verified** — 78 cells
  across all 13 of their columns, 0 mismatches. Headers Calibri 11 bold on `FF00B0F0` with a thin
  box; data Calibri 11, no fill, no border, centred; header row 37.5, data rows 30.0. Do not
  "improve" these. Three traps that made a right-looking block fail the comparison: **fills are
  ARGB** (`"00B0F0"` stores as `0000B0F0` ≠ `FF00B0F0`); **a number format is not cleared by
  writing a new value** (the clear step must reset it); and **the format belongs to the column
  header, not the group band** (their `Gland`/`Shroud` band cells are General).
- **A row is inserted for the group band.** A categorized sheet has one header row, the team's has
  two. `ensure_group_row` is idempotent and moves the freeze pane with it; openpyxl's
  `insert_rows` carries values *and* styles down (verified against this workbook).
- **The current block is found by its group band, older ones by `LEGACY_HEADERS`.** The current
  column headers — `Size`, `Rate`, `Disc` — are the team's wording and far too generic to match
  against a client sheet safely. Same reason `find_header` marks our columns by **position** from
  the block start, not by header text.
- **`FLP` and `WP` outrank `DC` and `SC`.** Every line reads "DC FLP GLAND" / "DC WP GLAND",
  where DC means double-compression — and the flameproof and weatherproof series already are.
  Letting `DC` win routes the whole job to the medium-duty range, a different product at a third
  of the price. Live trap.
- **Brand slices never cross.** Both makers sell glands and their `product_family` names have
  nothing in common (`FLAMEPROOF IIA/IIB IP66` vs `DC NICKEL-PLATED BRASS, ARMOURED, FLAMEPROOF`).
  `BRAND_FAMILIES` maps kind → family **per brand** and selection filters on brand AND family; a
  band-only match would let one maker's price answer for another — and Braco is usually cheaper,
  so it would look like a win. A brand with no range for a kind (Braco has no IIC) says so.
- **Entry thread: ET is the default** (user, 2026-07-27). One code carries up to three prices —
  inch / metric / NPT — and they are three orderable parts, not a discount ladder. Which is right
  is the **tapped hole in the equipment**, a site fact no cable description carries, so it is
  **read, never inferred**: *what the row says > what the job says (`--thread`) > ET*.
  `resolve_thread()` scans the row's whole text for `METRIC`/`M40`/`NPT`/`BSP`; every row prints
  the thread it was priced at and why. **U1-PP-Gland-Lot-1 runs with `--thread METRIC`** — that
  client specified metric by email and the email is not in the job folder. A job fact, not a rule.
- **Thread is a rank, never a filter.** Only 5 of the 11 gland ranges print a metric price;
  medium-duty/flange/PG print none, and in the unarmoured range each part carries a single price
  that is sometimes inch and sometimes metric, row by row. Filtering would report "no gland found"
  for parts that are in the book and priced. Rank, then say so when the asked-for one is absent.
- **Never read the thread out of our own columns.** `row_inputs()` excludes every column this
  skill wrote. The Reason cell contains "METRIC"; without the exclusion a re-run reads that back
  as the client stating metric and confirms its own previous answer forever. Same re-run feedback
  loop the panel skill documents for its MODEL column.
- **Bands abut, so a diameter can sit in two** (`12-16.5`, then `16.5-18.5`). The **lower** band
  wins — `37-41` means "fits up to 41". Confirmed against the team on OD 16.5 → `MCF 01S` and
  OD 20 → `MCF 02`. And **the plain code beats its `A` variant** (`MCF 01` ₹529 over `MCF 01A`
  ₹561) — the `A` row is the same band with a larger entry thread.
- **Unarmoured/flexible cables need an unarmoured gland** — the armour clamp has nothing to grip.
  Neither book has an unarmoured *flameproof* range; that combination is REVIEW, never a swap.
- **Gas group is an assumption and says so.** `FLP` alone does not state one; IIC is a different
  certification at ~5% more. Default IIA/IIB (what the team picked on every line), declared in
  the basis.
- **The team's working sheet has three `Rate` columns** (Gland/Lug/Shroud). Folding its header
  into a dict keeps the last, silently comparing our gland price against their shroud price. Take
  the first `Rate` right of the gland `Size`. **And compare by serial number, never by row
  position** — the same lesson as the panel costing sheets.
- **Run categorization FIRST, glands SECOND.** `tender-categorize` rebuilds its tabs from
  scratch, so re-running step 1 wipes this block.
- **The block is overwritten in place on a re-run**, found by its `Gland Size (auto)` header.
  Do not turn that into an append — it would duplicate the block every run.
- **Excel must be closed.** The sheet is edited in place; the writer reports the lock and changes
  nothing rather than half-writing.

## Open questions for the team

- **The `Gland Hole - 63MM` lines.** U1-PP Sr 3 and 4 carry that note and the team quoted M63
  glands (`MCW 011S`). The End Termination Kit master picks on cable OD and gives `MCW 09` /
  `MCW 010` — about ₹1,200/pc cheaper. The sheet has no way to express an equipment-side thread
  constraint, so these are priced from the master and flagged **60% CONFIRM**, not reconciled.
  This is what remains of the old "three oversized aluminium lines" question; Sr 5 the master now
  agrees with (`MCW 011`, 56 mm).
- **The shroud rate.** `U1-PP-Gland-Lot-1 - Working.xlsx` takes the `MCF 07` shroud at **₹47**
  where the list prints **₹58** (₹47 is the `MCF 06` / 30-33 mm rate). Ingested as printed; the
  user has parked this one.
- **Gaps in the master, reported and never filled in:** 400 sq.mm 4C copper (2 rows, OD blank and
  all four gland cells dashed); **5-core power cable is absent entirely** — power sizes stop at
  4 core (+3.5), and 5+ cores exist only at 1.5/2.5 sq.mm, so U1-PP's `5C × 6 SQ.MM CU` line is
  REVIEW; 4 sq.mm and 6 sq.mm 1C Al unarmoured have a diameter but no gland in any column.

---

# Earthing strip pricing

A **fourth, independent category** (added 2026-07-30), and the first that is a **calculation, not
a lookup**. It is the engine behind the tender category master's `Earthing / Earthing Strip /
Action-3 (Calculation)` — that master already carried the sub-category and recorded the next step
as *"Calculation flow (to be built)"*. Shares the other categories' *shape* (thin SKILL.md, fat
scripts/, one Excel book, dated append-only rates, golden anchors) but **no code**.

Skill: **`earthing-strip-pricing`** — triggers "calculate the earthing strip rate" / "price the
earthing strips" / "add the earthing columns", and it also owns the metal rates ("copper is now
1500" → `rates_update.py`). One skill, not a pair: there is no PDF to ingest, the rate arrives as
a sentence. Precedent is `panel-ga-build`, which owns its library and its dated rates together.

## The sum

The whole method is the team's own, from `cables/Input Files/Earthing Strip Calculation
Method.xlsx` (4 rows, one formula, plus the note *"Rate of Material (Rs/Kg) is variable"*):

```
Final Rate (Rs/Mtr) = (Width X Thickness X Density Factor X Rate Rs/Kg) / 1000
```

The middle of it — `W × T × density ÷ 1000` — is the **weight of one metre**, which is what makes
the second basis work: **on a Kg basis no formula is run at all**, the per-kg rate is the answer
against the total kilos (user, 2026-07-30). The row's own UOM decides; `--basis KG` overrides the
job. Two materials only: **Copper** (density factor 9) and **GI** (8); **Hot Dip GI is priced as
GI** but still *prints* as Hot Dip GI with the reason saying so.

## Architecture

**`pricing/earthing-master.xlsx`** — 4 sheets: `materials` (code, density factor, aliases,
standard sizes), `rates` (dated, append-only, one live row per material), `methods` (the formula
carried as data — the "master understanding sheet"), `change_log` (every rate change, old to new).
`references/master-schema.md` documents it column by column.

**`earthlib.py`** — the judgment: `classify_earthing_item` → `parse_earthing_desc` →
`resolve_material` → `kg_per_metre`/`rate_per_metre`. `python earthlib.py` runs an 89-check
self-test. **`earthprice.py`** is the shared engine (`find_header`/`walk`/`price_row`, and the
output-column contract) used by the dry run, the calculator and the writer alike, so they cannot
disagree. `calc_earthing.py` is the one-off answer; `fill_earthing_columns.py` writes the block.

## Commands

```bash
# from .claude/skills/earthing-strip-pricing/scripts/
python earthlib.py                                                  # self-test, 89 checks
python init_earthing_master.py "<abs>/pricing/earthing-master.xlsx" # refuses to overwrite
python calc_earthing.py "<master>" --desc "50 X 6mm Cu. Earthing Strip" --qty 2600
python calc_earthing.py "<master>" --desc "..." --qty 450 --basis KG
python calc_earthing.py "<master>" --desc "..." --as-of 2026-06-01   # reproduce an old quote
python calc_earthing.py "<master>" --anchors                        # gate 2
python rates_update.py "<master>" --material COPPER --rate 1500 --source "team"  # only writer
python report_rates.py "<master>"                        # rates, history, method, changes
python detect_earthing_items.py "<boq.xlsx>" "<master>"             # dry run
python fill_earthing_columns.py "<boq.xlsx>" "<master>" --report "<abs>/earthing/report.md"
python check_traps.py "<abs>/tenders/incoming/BOQ of electrical.xlsx" "<master>"  # gate 3
```

**Verification is four gates, all passing:** (1) `earthlib.py` **91/91** + `earthprice.py`
**53/53**; (2) **4/4 golden
anchors** — every row of the team's calculation sheet re-derived from its description alone
(3,780 · 51 · 3,024 · 680; weights 2.7 · 0.6 · 2.16 · 8.0), pinned to `--as-of 2026-07-27` so a
later rate change cannot fail the gate for the wrong reason; (3) **16/16 trap rows** of the real
`BOQ of electrical.xlsx` land where they should; (4) re-run idempotence — block stays at the same
column, exactly one copy, every cell to its left byte-identical.

## Conventions & gotchas

- **`Final Rate` IS the calculation, written as a live formula** (user, 2026-07-30: *"I always want
  you to show the calculation as well… just show the calculation in the final rate."*). The cell
  holds `=125*8*8*85/1000`, not the number 680 — which is the team's own idiom, byte for byte, in
  `Earthing Strip Calculation Method.xlsx`'s Final Rate column. So there is **no separate working
  column**: the cell displays `680.00` and the formula bar carries the four figures. `Kg per Mtr` is
  a formula the same way (`=125*8*8/1000`). **Literal numbers, not cell references** — their sheet
  does it that way, and the point is to see the figures, not to chase them. `FORMULA_COLS` maps the
  verdict key to the column; a **KG-basis row has no formula** (the per-kg rate *is* the rate) and
  stays a plain number. This is also why the working no longer needs to be in the Reason cell — it
  is in the rate cell, where it cannot be mistaken for a caveat.
- **Divide by 1000 LAST**, as the team's formula does. `kg_per_metre * rate` gives
  `3780.0000000000005` — same maths, a visibly different number on the sheet. The written formula
  puts `/1000` last for the same reason.
- **The material is never guessed.** `50 X 6mm Earthing Strip` with no Copper/GI word is REVIEW.
  The two are ~16× apart in rate; there is no safe default.
- **A line must call itself a strip, a flat or a bus.** Dimensions near the word "earthing" are
  not enough — `300 x 100mm Size for TUM Earthing` is **270 metres of ladder cable tray**, and at
  copper rates that one line would have been quoted at roughly Rs 65 lakh. Live trap.
- **A section heading is short** (`MAX_HEADING_LEN = 120`). The Earthing section of this BOQ opens
  with a three-paragraph scope note naming excavation, welding *and* "cable tray earthing";
  carried down as context it refused every real strip in the section and hid all three EBS rows.
  Guarded in `walk()` **and** in `classify_earthing_item()` — either alone fails silently.
- **A section settles only two things**: is this block a tray, or lightning protection. Everything
  else must come from the line itself.
- **Dimensions with no earthing wording are N/A, not REVIEW.** A tray size or an exit light that
  happens to carry `900 x 50mm` is another item; flagging those produced nine false REVIEWs that
  buried the three real ones.
- **`W × T` is commutative**, so which number is width cannot change the rate. Normalised to
  larger × smaller for display only, and the reason says so.
- **Everything is the MATERIAL rate**, ex-GST. The BOQ lines read *"Supply and laying"* and cover
  welding, supports, painting, chambers and testing — none of it in this figure, so Rs 3,780/m must
  never be picked up as the finished job. It is a **standing condition, not a per-row why**: stated
  **once** in an italic note under the block (inside our own columns, so the clear step still
  removes it on a re-run), never repeated on every row.
- **The Reason cell is blank at 100% and one short line below it** (user, 2026-07-30: *"for all
  where you are mentioning 100%, don't give me the reason."*) — the same rule the gland skill
  follows, and now a **house rule for every category**. `earthprice.brief_reason()` renders it from
  the verdict's `_whys` only; the full pointer list stays on `basis` and goes to the markdown
  report, where length is free. The arithmetic is not a `why` — it is already in the Density Factor
  / Rate/Kg / Kg per Mtr columns beside the cell.
- **A non-stock size at 90% is correct output, not a defect** (user confirmed 75 × 8 and 32 × 6 GI,
  2026-07-30). `W × T × density` needs nothing else, so the arithmetic is as sound as at a stock
  size; the 90% raises a *procurement* question — is that size buyable — which is not the engine's
  to answer. Never add sizes to `standard_sizes_mm` to make a row read 100%.
- **`Amount` is a guarded formula** `=IF(ISNUMBER(qty),rate*qty,"")` over the sheet's own quantity
  cell — this BOQ writes `U/R` in many quantity cells, and *not quantified yet* must not look like
  *free*. Same trap the panel costing sheet and the gland `Net Rate` document.
- **Headers are prefixed `Earthing …`** on purpose: a client sheet may already have a `Material`
  column, and the gland block claims a bare `Reason` — on a mixed tender the two blocks would
  clear each other.
- **Values for reading, formulas for writing.** The writer loads the workbook twice; saving a
  `data_only=True` workbook wipes every formula already in the client's file.
- **Density factors 9 and 8 are the team's rounded figures** (true 8.96 / 7.85). Used as they use
  them — never quietly "corrected", or every number disagrees with their own sheet.
- **`rates_update.py` is the only thing that may write a rate.** Refuses outside 5-20000 Rs/kg,
  and more than 5× from the rate in force without `--force` (a typo 85 → 8500 quotes 100×).
  The old rate is kept, marked superseded, so `--as-of` reproduces an old offer at 75%.
- **Take the FIRST occurrence of a repeated header, never the last.** These working sheets repeat
  column names — `U1-PP-Gland-Lot-1_CATEGORIZED.xlsx` has two `Qty` and three `Rate` columns. A
  dict comprehension keeps the last, which pointed `qty` at an empty gland column, made every row
  look like a heading with no quantity, and walked **zero rows** in silence. Same trap the gland
  skill documents for its `Rate` columns.
- **A BOQ section pasted out of a bigger tender may have NO header row at all** (`Rayzon earth
  strip.xlsx`, 2026-07-30): it opens straight into `12.3 | EARTHING STRIPs/WIREs:` then lists 14
  items with a bare `Mtr.` and a number, blank rows between each. All 14 are readable and the tab
  was skipped in one line for want of the word DESCRIPTION. `_infer_header()` recovers the layout
  **structurally** — which column holds prose, which holds unit tokens, which holds numbers — and
  must clear a bar (prose AND a unit-or-quantity column, a unit column being a *majority* of its own
  cells) or the tab is still skipped: a guessed layout prices the wrong cells silently, which is
  worse than reporting nothing. Two things make it safe: `_ours_columns()` runs **first**, because
  on a re-run `Earthing Reason` is the longest prose on the sheet and `Rate UOM` reads `Rs/Mtr` —
  the two best decoys for the client's own description and unit columns; and `row` (where our
  headers go, sheet row 1) is kept separate from `walk_from` (row 0, so the section title is still
  read as context).
- **A covering is not in this rate.** Tinning was the first case; **PVC sleeving** is the same kind
  of thing (`25 x 6 mm GI strip with PVC sleeves`) — extra material *and* an extra operation on a
  rate that buys bare metal by weight. `_NEEDS_EYE` covers TINNED/TC/PVC/SLEEV*/INSULATED at 60%
  CONFIRM, and the reason **names the word it matched**: printing "tinning" on a line that said PVC
  is exactly the wrong-but-safe refusal reason this skill forbids elsewhere.
- **Count every line read before deciding what to display.** Counting inside the display loop
  reported "0 not an earthing strip" where 31 lines had been read and refused — a silent zero that
  reads as *nothing here* instead of *nothing of ours here*.
- **A refusal reason must be true, not merely safe.** `SQ.MM` has its own `CABLE_SPEC` rule rather
  than riding on `FLEX_WIRE`: calling a gland line "flexible earthing wire" is its own kind of
  wrong, even though both are correctly refused.
- **Never read the answer out of our own columns** — `find_header` records them and excludes them,
  or a re-run confirms its own previous answer forever.
- **No discount and no wastage are stored.** The rate/kg *is* the negotiated metal rate; the
  team's sheet carries no cutting allowance, so none is applied.
- **Excel must be closed.** The sheet is edited in place; the writer reports the lock and changes
  nothing rather than half-writing.

## What this does NOT cover (report it, never assume silence = zero)

- **Aluminium.** Two materials only. Panel aluminium earthing busbars are `panel-ga-build`'s job.
  Adding a third material is one `materials` row plus a rate — ask for the rate, never invent it.
- **Round conductor / SWG earthing wire.** `W × T` is the wrong area for a round bar, so it is
  **REVIEW** — earthing conductor the team must quote, that this book cannot compute. It is no
  longer hypothetical: `Earting-Strip-Calculation.xlsx` (2026-08-07) carries `8 SWG GI wire` and
  `8 SWG Cu wire`. **`GI wire` is NOT flexible wire** — it is solid galvanised round wire and no
  cable list here carries it, so the old `FLEX_WIRE` reason ("priced from the cable price list")
  was the wrong-but-safe kind of refusal this skill forbids, *and* it buried both lines in N/A
  beside the green FRLS wire that genuinely does belong to the cable list. `ROUND_CONDUCTOR` owns
  them now, above `FLEX_WIRE`. **`SWG` alone is not the trigger** — every other `SWG` in this
  corpus is sheet-metal gauge (`16 SWG CRCA sheet`), so a conductor word is required alongside it;
  both the true and the false positives are pinned by self-tests.
- **Electrodes, plates, chambers, pits, exothermic welding, EJBs, clamps, flexible earthing wire.**
  Named and refused; they are Vendor Quotation, Job Work, or the cable price list.
- **The EBS assemblies** — 205 pieces of 50×6 copper at a fixed 600 mm in a CRCA box. The copper
  is calculable, the box is not. Flagged REVIEW, open with the team.
- **Two gaps in the tender category master**, reported and deliberately untouched (that sheet is
  the team's): the keyword `copper flat` does not match `50x6 mm Copper earth flat` (the word
  *earth* sits between), `CU Flat` is not a keyword at all, and `exothermic` is listed twice at
  the same priority pointing at both `Earthing Strip` and `Job Work`.

---

# Point wiring pricing

A **fifth, independent category** (added 2026-07-30). Prices what makes up a **wiring point** —
the single-core house wire pulled through it, the PVC conduit and the fittings along the run, and
the Legrand modular switch / cover plate / mounting box at the operating end — from
`pricing/point-wiring-master.xlsx`. It shares the other categories' *shape* (thin SKILL.md, fat
scripts/, one Excel master, append-only + supersede, idempotent ingest, a payload gate, golden
anchors) but **no code**. Do not merge it with any of them.

## Why it is not part of cable pricing

- **You look a cable up; you ASSEMBLE a point.** A cable is an exact-match lookup on a full
  description. A point is a wire ₹/m + a conduit ₹/m + four accessories consumed at four different
  rates (one 4-way junction box per point, one saddle per metre, one bend per 5 m, one coupler per
  3 m) + a sundries lumpsum + labour. The deliverable is a rate per point, not a rate looked up.
- **Single-core house wire only.** Multicore and armoured cable belong to the cable master. There
  is deliberately **no `cores` column**.
- **Three lists print three different KINDS of price** (see below). The cable `rates` sheet has one
  `base_rate` and nowhere to record that.
- Four price units in one category: per 90 m coil, per 180 m coil, per 1000 m coil, per metre, per
  piece.

## What is loaded

`point-wiring-price-ingest` — trigger "new point wiring price list" / "new wire price list" /
"new conduit price list". **1,104 parts, all priced** (was 496 until 2026-07-30, when the
**full** Havells and Precision documents replaced the excerpts the book was started from;
ANCHOR added 2026-08-03):

| brand | effective | basis | parts | covers |
|---|---|---|---|---|
| HAVELLS | 08-01-2026 (printed) | **`LIST_INCL_GST`** | 167 | single-core FR (19), FR-LSH (6), HTR Home Shield (7) + multicore 2-19 core (93), telecom by pairs (14), flat submersible (8), co-axial (8), Cat-6 LAN (6), CCTV (3), speaker (3) |
| LEGRAND | 01-04-2026 (team workbook) | `MRP_INCL_GST` | 325 | Myrius: 132 cover plates, 48 switches, 17 boxes, sockets, fan regulators, USB, data/AV, hospitality |
| PRECISION | **05-03-2026 (printed)** | `RATE_UNSTATED` | 560 | PVC conduit + **G.I./M.S. metal conduit**, 154 junction boxes, trunking (mini/maxi + panel), flexible conduit, IP67 all-weather boxes, PG glands, lids, saddles, bends, cement, tape, springs, cable ties |
| ANCHOR | 03-08-2026 (**user-stated**) | `MRP_INCL_GST` | 52 | Roma Classic White: 25 modular devices, 18 Tresa/Lira cover plates, 9 concealed GI sheet metal boxes |

**ANCHOR is a SECOND modular brand beside Legrand, and it is the value range** — a 4-module box is
Rs 121 against Legrand's Rs 226, a 3M plate Rs 173-191 against Rs 344. That is why
`partpicker.MODULAR_BRAND` had to be pinned (see the conventions below): every modular tie-break in
that module ends "cheapest taken", so Roma would silently have become the quoted brand on every
plate and box the moment it landed.

It arrived as **two documents on one day**, kept as two ingests because they have two publishers:
a one-page **UMA Sales Corporation** distributor sheet (`VENDOR_QUOTE`, 43 rows) and a **photograph
of a page of Anchor's own catalogue** (`PRICE_LIST_PDF`, 9 rows). `_initial-ingest/gen_anchor.py`
holds both transcriptions.

**Two corrections came with the full documents, and both changed money or meaning:**
1. **Havells prices INCLUDE GST.** Page 8 — the Regular Terms & Conditions the tables merely
   refer to — states *"The List prices are inclusive of GST."* The 2-page extract lacked that
   page, so the book had inferred `LIST_EX_GST` from the words "List Price". `LIST_INCL_GST` is
   a new `PRICE_BASIS` member; folding it into `MRP_INCL_GST` would lose that it is a **list**
   price with a trade discount behind it.
2. **Precision's date is printed after all.** The cover reads *"PRICE LIST MAR 05, 2026"*, so the
   as-on-today 30-07-2026 the excerpt carried was never a real effective date.

`find_wire.py` (single-core), **`find_cable.py`** (the other seven cable shapes),
`find_conduit.py` and `find_module.py` make the book usable today.

**The point-rate builder is BUILT** (2026-07-30) — see
[Point wiring calculation](#point-wiring-calculation). It turns the team's own
`SOP for point wiring.xlsx` (8 steps, 5 worked examples, 4 extra point types) into a ₹/point rate:
one 4-way junction per point, one saddle per metre, one bend per 5 m, one coupler per 3 m; a fan
point is a 6A switch + 100 W regulator + 3M plate + 3M box; a bell point a 6A bell push + 1M plate
+ 1M box; an AC point a DP switch + 2M plate + 2M box; a secondary point normally carries no
switch at all (though every reference row fills one, because the line says to).

## Architecture

**`pricing/point-wiring-master.xlsx`** — 3 sheets: `catalog` (one row per orderable part,
spec-indexed, **50 columns**, `brand` on every row), `brands` (the register), `ingestion_log`.
**No discounts sheet and no `point_kits` sheet** — see the conventions below.

**`pwlib.py`** — the shared library: `SCHEMA`, `norm_text`/`norm_num`/`norm_code`, the **56-class**
item taxonomy and its **five-way** shape partition, `parse_wire_code`, `parse_conduit_code`,
`parse_module_size`, `parse_electrical_spec`, `classify_finish`, `rate_per_metre`,
`resolve_colour_code`. `python pwlib.py` runs a **132-check self-test**. It is **copied verbatim
into any second skill in this category — keep the copies identical**, the same rule the other four
follow.

**The shapes are `WIRE` / `CABLE` / `CONDUIT` / `RECT` / `MODULAR`,** and the self-test asserts
they partition `ITEM_CLASSES` **exactly**. `MODULAR_SHAPED` used to be defined as the *remainder*;
when the full books added 30 classes that silently swallowed all of them and validated cable ties
as if they were Legrand modules. All five sets are explicit now, so a class added without a shape
decision fails the self-test loudly instead.

**New columns go at the END of `SCHEMA["catalog"]`, never inserted.** `append_rows()` writes cells
positionally in SCHEMA order against a header row built from an older SCHEMA, so the existing
header must stay an exact prefix. `migrate_schema.py` adds the missing header cells to a live
master and **refuses** if it finds an insertion rather than an append; `pwlib`'s self-test pins the
rule directly.

**Ingest:** `pdf_pages` (plan / wef / rasterize) → read → payload → `validate_payload` →
`backup_master` → `append_catalog` → `recompute_supersede` → `archive_pdf` → `spot_check`.
`append_catalog.py` **is** idempotent. `upsert_brands.py` is the only sanctioned `brands` writer
(termination lacks one, which is a real gap — brands are seeded at init only).

`Point Wiring/_initial-ingest/` regenerates all three payloads, so any ingest can be reviewed and
re-run without re-reading the PDFs. **One strategy per brand, because the three PDFs fail
differently:**
- **`havells_extract.py` + `havells_cables.py` + `gen_havells.py`** — clean text layer, fully
  deterministic. `havells_extract` reads the single-core tables (pages 2-3) and `havells_cables`
  the six other cable shapes (pages 4-6); both cross-check every row against its own code, since
  the code encodes size, family, coil and core count.
- **`legrand_extract.py` + `gen_legrand.py`** — dense text layer but **scrambled reading order**;
  the page is rebuilt from word coordinates (split x before clustering y), and the wrapped
  description lines are merged.
- **`gen_precision.py` + `precision_folios.py` + `precision_build.py`** — the PDF has **no text
  layer at all**, so the files *are* the transcription, read visually at 190 dpi.
  `gen_precision` owns folios 02/05/07 and is the single entry point;
  **`precision_folios.py` is WHAT THE PAGE SAYS** (the other 14 folios, tuple tables in printed
  Sr order) and **`precision_build.py` is what we take it to MEAN** (classification). Split on
  purpose: a mistake in the first is a misreading, fixed by looking at the PNG again; a mistake
  in the second is a judgment, fixed by argument.
- **`compare_workbook.py`** — reports which of the team's typed-in figures have moved.

## Commands

```bash
# from .claude/skills/point-wiring-price-ingest/scripts/
python pwlib.py                                                       # self-test, 132 checks
python init_point_wiring_master.py "<abs>/pricing/point-wiring-master.xlsx"   # refuses to overwrite
python pdf_pages.py "<pdf>" --plan | --wef | --rasterize "1-3" "<scratch>" --dpi 190
python validate_payload.py "<staging>/<brand>_catalog.json"           # gate
python backup_master.py  "<master>" "<abs>/Point Wiring/_backups"
python migrate_schema.py "<master>" [--dry-run]      # add columns SCHEMA gained
python append_catalog.py "<master>" "<staging>/<brand>_catalog.json"
python recompute_supersede.py "<master>"
# withdraw an ingest that describes a document that does not exist as recorded
# (an excerpt now replaced by its original, or an inferred date since
# contradicted). NOT for a price change -- that is recompute_supersede.
python retract_ingest.py "<master>" --brand PRECISION --effective 2026-07-30 \
    --reason "..." [--dry-run]
python archive_pdf.py "<master>" "<pdf>" "<abs>/Point Wiring/price-lists" "<Brand>" \
    "<YYYY-MM-DD>" <rows> <PRICE_BASIS> <DATE_BASIS> <SOURCE_KIND> "notes"
python spot_check.py "<master>" [--brand "<Brand>"] [--anchors]
python report_ingestion_log.py "<master>"
python upsert_brands.py "<master>" --brand "X" [--has-list FALSE] [--dry-run] [--reconcile]

# read-only queries
python find_wire.py    "<master>" --size 2.5 [--family FR_LSH] [--colour R] [--discount 58]
python find_cable.py   "<master>" --cores 3 --size 2.5     # multicore / telecom / coax / LAN
python find_cable.py   "<master>" --pairs 10 | --class CABLE_LAN | --classes
python find_conduit.py "<master>" --od 25 [--grade MMS] [--material GI] [--deep]
python find_conduit.py "<master>" --od 25 --class JUNCTION_BOX --ways 4
python find_module.py  "<master>" --class COVER_PLATE --module 3M
python find_module.py  "<master>" --class BOX_METAL_FLUSH --fits 3     # module RANGE contains 3

# regenerate any payload from its extractor / transcription
python "<abs>/Point Wiring/_initial-ingest/gen_havells.py"   "<havells.pdf>" "<staging>"
python "<abs>/Point Wiring/_initial-ingest/gen_legrand.py"   "<legrand.pdf>" "<staging>"
python "<abs>/Point Wiring/_initial-ingest/gen_precision.py" "<staging>"
python "<abs>/Point Wiring/_initial-ingest/gen_anchor.py"    "<staging>"   # both Anchor payloads
python "<abs>/Point Wiring/_initial-ingest/havells_cables.py" "<pdf>" --table multicore  # debug
python "<abs>/Point Wiring/_initial-ingest/legrand_extract.py" "<pdf>" --page 6 --raw    # debug
python "<abs>/Point Wiring/_initial-ingest/compare_workbook.py" "<master>" "<Calculation sheet.xlsx>"
```

**Verification is four gates, all passing** (re-run 2026-08-03 with ANCHOR loaded): (1)
`pwlib.py` **136/136**; (2) `init_point_wiring_master.py` refuses to overwrite; (3) **48/48 golden
anchors** (8 Havells + 15 Legrand + 15 Precision + 10 Anchor) plus **14/14 integrity checks** — two of which
pin the metal-conduit reversal: metal must now be *present* and every metal row must
name its source document; (4) re-running `append_catalog.py` on all **five** payloads adds **+0
rows** and `migrate_schema.py` reports the master up to date. Two further checks guard the
560-row vision transcription: **every Sr.No. 1-560 must appear exactly once** (a whole table
skipped or read twice is the failure worth guarding hardest on a list with no text layer), and
**the first printed dimension of every row must appear in that row's own product code**, which is
what catches a transposed digit. The downstream `point-wiring-calculation` skill still passes:
`pointlib` **193/193**, `pointcalc` **104/104**, `partpicker` **32/32**, and
`validate_point_calc.py` vs rev01 **44 exact, 40 explained, 0 unexplained**. The
cable, panel and termination self-tests and anchors are untouched.

**The integrity checks that are about the BOOK now always see the whole book** (fixed
2026-08-03). Two of the fourteen — "a 1M/2M/3M plate and backbox each resolve" and "metal conduit
is priced from a real list" — were counting rows inside a `--brand` slice, so `spot_check.py
--brand ANCHOR` reported a FAIL for 0 of Precision's 10 metal pipes, and `--brand PRECISION` would
have failed the plate check because Precision sells no plates. A gate that fails on a correct book
teaches everyone to ignore it — the same lesson the gland skill's job-scoped anchors record.

## Conventions & gotchas

- **A price list that prints its own discount still stores only the MRP** (Anchor, 2026-08-03).
  The UMA Sales sheet prints MRP, a trade **DISCOUNT** (55% on most rows, 53% on five), GST 18%,
  and a net `Price WithGST` = MRP x (1-disc) x 1.18. Only the MRP is in the book; the discount is
  recorded in the envelope and in every row's `notes` and passed per job with `--discount`. This is
  the standing no-discount rule from termination, and it holds even here where the discount is
  printed on the document and dated with it — that figure is **one distributor's offer**, it moves
  per job and per negotiation, and stored it would quote a wrong net at full confidence. Note the
  document's own arithmetic adds 18% **on top of** the discounted MRP (ordinary dealer billing);
  the basis is still `MRP_INCL_GST`, the same as Legrand's.
- **A distributor's sheet is a `VENDOR_QUOTE`, not a `PRICE_LIST_PDF`.** The MRPs on the UMA Sales
  sheet are Anchor's, but the discount column is UMA's. Logging it as the manufacturer's own price
  list would put that in the audit trail as a published Anchor figure. The photographed catalogue
  page beside it *is* `PRICE_LIST_PDF` — same brand, same day, **two ingests**, because they are two
  documents by two publishers.
- **Anchor writes a module RANGE with the word "or"** — `1 or 2 Module`, `8 or 9 Module Horizontal`
  — where Legrand writes `1/2 Module`. `parse_module_size` knew only the slash, so the range branch
  never fired and the plain branch took the **last** number: a box that also fits a 1M plate would
  have been recorded as 2-module-only and stopped answering a 1M query. The `or` form is folded to
  the slash form before matching (`_OR_RANGE_RE`), `8-9M` joined `MODULE_SIZES`, and both forms are
  pinned by self-tests. **`pwlib.py` is copied verbatim into `point-wiring-calculation/scripts/` —
  change one, copy the other.**
- **`partpicker.MODULAR_BRAND` must be pinned, because `FINISH` stopped identifying the brand.**
  Anchor's Roma Classic White carries `finish = CLASSIC_WHITE` exactly as Legrand's Myrius does, and
  every modular tie-break in `partpicker.py` ends "cheapest taken" — so the moment Anchor landed,
  Roma won every plate and box role and the gate fell to **22/32**. Which brand to quote is a
  **commercial decision, not a tie-break**; every rule and anchor in that module is evidenced
  against a Legrand part the team actually bought, so LEGRAND stays the default and a second brand
  is opted into, never fallen into. (This only affects the fallback picker — a job with a
  MasterPricingSheet never reaches it.)
- **Three lists, THREE kinds of price, and TWO of the three include tax — this is the expensive
  one.** Havells prints a **list price that INCLUDES GST** (`LIST_INCL_GST`); Legrand prints an
  **MRP that includes GST** (`MRP_INCL_GST`); Precision prints a bare rate whose basis the
  document **does not state** (`RATE_UNSTATED`). `price_basis` travels with every row. An
  `ex_gst` boolean cannot express this, which is why `ingestion_log` does not carry one — and
  `LIST_EX_GST` remains in the vocabulary but **nothing currently loaded uses it**.
- **An inferred basis is not a basis.** Havells was recorded `LIST_EX_GST` for a day because the
  2-page extract's tables say only "as per Regular Terms & Conditions" and "List Price" was read
  as implying ex-tax. The terms page those words point at says the opposite. **Read the page the
  tables refer to, or record that you could not.** `LIST_INCL_GST` is its own member rather than
  being folded into `MRP_INCL_GST`: it is a *list* price with a trade discount behind it, which an
  MRP is not.
- **`date_basis` exists because a list may print NO effective date.** `PRINTED_WEF` is a fact;
  `TEAM_WORKBOOK`, `FILENAME`, `PDF_METADATA` and `USER_STATED` are not, and must stay visibly
  different. Havells and Precision are both `PRINTED_WEF` now; **Legrand is the only remaining
  inferred date**, from the team's rev01 workbook heading ("LEGRAND MYRIUS WHITE APRIL 2026",
  whose figures match the PDF exactly).
- **A wrong date is worse than no date, because supersede is date-ordered.** Precision's excerpt
  printed nothing and was dated as-on-today (30-07-2026); the real cover says 05-03-2026.
  Appending the full book alongside it would have let the **invented** later date supersede the
  **printed** one and marked the real document as history. That is why the excerpt was
  **retracted** (`retract_ingest.py`), not superseded.
- **A metadata correction still needs the rows rewritten.** `append_catalog.py` dedupes on
  `(brand, product_code_norm, effective_date)`, so re-ingesting Havells at the same date with a
  corrected basis skips all 32 rows and silently keeps the wrong one. Retract, then append. Both
  2026-07-30 corrections needed this; neither would have landed from a re-run alone.
- **Retraction is NOT supersede, and not a delete.** A newer list supersedes — both rows stay and
  `--as-of` still reproduces the old quote. Retraction is for rows describing a document *that
  does not exist as recorded*: an excerpt now replaced by its full original, or an inferred date
  contradicted by a printed one. The `ingestion_log` row survives marked `RETRACTED` with the
  reason, and the withdrawn PDFs move to `price-lists/<BRAND>/_retracted/` rather than being
  deleted, so the canonical filename stays free for the real document.
- **`rate_per_m` is derived, and it is what the downstream consumes.** The team's workbook types it
  by hand as `=8300/180`. `pwlib.rate_per_metre()` computes it once, **unrounded** so it compares
  equal to the workbook's own arithmetic; the finders round for display only.
- **`item_class` is deliberately OUT of the identity key** (`brand + product_code_norm +
  effective_date`). It is *our* taxonomy: in the key, a reclassification on a re-read would mint a
  **second live row** for one printed code instead of superseding the first — a silent price
  doubling. `spot_check.py` guards it instead. This is a considered deviation from
  `termlib.CATALOG_KEY`.
- **`WSFFDN` is NOT "the FR family".** It covers plain FR *and* HTR FR Home Shield; the **coil
  letter** separates them (`A` = 90 m Home Shield, `L` = 180 m FR, `G` = 1000 m higher size).
  `WSFFFN` is FR-LSH. Reading the prefix alone labels the whole 90 m table as FR.
- **Havells prints the colour slot TWO ways in one PDF** — U+2026 on 26 codes, three ASCII full
  stops on the 6 rows of the FR 180 m table. `norm_code` folds both to `#`. Unfolded, one wire
  becomes two parts. **One row per basic code, not per colour**: all seven colours are the same
  price, and `resolve_colour_code()` mints the orderable literal at quote time. (Contrast
  termination, where one gland code carries three *different* prices and must be three rows.)
- **The Havells FR 4.0 sq.mm row is split across two y-lines** — its price prints alone. Merge the
  price-only line into the row above **and re-sort by x**, or the row reads its packing count of 2
  as the price and ₹20,300 as the packing. Live bug, twice.
- **A Legrand catalogue number does NOT identify the product.** 6793 holds cover plates AND touch
  switches AND remote units; 6797 holds plates AND USB chargers AND telephone sockets; 6798 holds
  plates AND USB chargers. Classify from the printed **description** first, the section **banner**
  second, the prefix **never**. This is the opposite of Braco's lug list — copying that pattern
  here mislabels ~30 rows. (The one thing the prefix does say is a *mechanism's* finish.)
- **Merge Legrand's wrapped description lines or lose the identity.** `6792 13` and `6792 14` print
  an identical first line ("20A - Switch - DP - 1 Way -") and are ₹784 and ₹838; only the
  continuation separates them, and the module count has no column of its own either.
- **Tell a Legrand banner from a continuation by GEOMETRY, not words.** Banner x≈96.2, wrapped
  description x≥139 — 40 pt apart. A word-based test misfired on every banner ending "230V AC" and
  swallowed all six switch-rating headings.
- **Legrand's photo captions carry catalogue numbers that look like price rows** (126 of them, at
  x≈51 and x≈317). Filtering them out **finds 7 MORE real rows** (327 vs 320), because a caption
  sharing a y-bucket steals the data row's first-token position. Two errors at once.
- **Precision's item numbers do not run down the page** — on folio 02, Sr 1-25 are the LEFT column
  and Sr 26-37 the RIGHT. Read by Sr.No. or a third of the page lands in the wrong grade.
- **Conduit grade and material are orthogonal.** FRLS is what the pipe is made of; LMS/MMS/HMS is
  the mechanical stress grade. One folded `FRLS_MMS` value makes "any 25 mm MMS" miss the FRLS pipe.
- **`ways` alone never identifies a junction box.** `PRCB 252AL` (angle, 2-way) and `PRCB 252SL`
  (through, 2-way) are different products — and **both cost ₹32.00**, so a price check would not
  catch a mix-up either. Style and depth are required alongside ways.
- **Every Precision `…NI` code is the North India bundle at an IDENTICAL rate** but its own printed
  number, so it is its own row. `gen_precision.py` and `spot_check.py` both assert the twin rates
  match — on a list with no text layer that is the only arithmetic check available.
- **Module size needs min AND max.** `1/2 Module` and `12/16 Module` are **ranges**; `2*4 Module`
  is a **grid** (2×4 = 8 modules); `16 Module (Big)` is not `16 Module`. And the token wraps, so
  parse it on the reassembled description.
- **No discounts are stored, ever** (standing instruction from termination). Every figure is the
  printed price; `--discount <pct>` is passed per query and labelled as not persisted.
- **No `point_kits` sheet.** The SOP's expansion rules belong to the point-rate builder, a separate
  skill. `ensure_sheet()` makes adding a sheet later an append, not a migration, so there is
  nothing to reserve.
- **Record as printed; flag, never fix.** Two genuine oddities are in the book and must not be
  "corrected": Legrand's `6890 07` and `6890 08` are both ₹170 at different module sizes, and
  Precision's ANGLE and THROUGH 2-way boxes are both ₹32.00.
- **Never use `pdfplumber.find_tables()` on any of the three.** On Havells it drops the first
  column (every row loses its size); on Legrand it fragments on the decorative rules; on Precision
  every cell is empty.
- `Point Wiring/Inputs/` is the **user's own folder — read, never write**. The machine folders
  (`incoming/`, `price-lists/`, `_backups/`, `_initial-ingest/`) sit beside it. Do not rename it to
  `point-wiring/`: two folders differing only by a space and a hyphen is a trap on Windows.

## What the lists do NOT cover (report this, never assume silence = zero)

- **BEC and AKG metal conduit.** Metal conduit itself is **now in scope** (reversed 2026-07-30):
  Precision folio 13 prices G.I. and M.S. conduit per metre and folio 14 their fittings, so
  `CONDUIT_MATERIALS` gained `GI` and `MS`, `spot_check.py` now asserts those 10 pipes are
  **present** and sourced, and `find_conduit.py` answers the query. What is still missing is a
  price list for **BEC or AKG** — the two brands the team's own workbook names, at ₹106 and
  ₹280/m — so a query for those refuses by name rather than answering with Precision's rates,
  which are a different maker's. The old exclusion rested on "no list exists"; that premise is
  gone, so the rule went with it.
- **Legrand is folios 234-241, Myrius only** — no Arteor, no Britzy, and **no MCBs, distribution
  boards, RCCBs or isolators**. A job needing those needs a different PDF. Legrand is the one
  brand still loaded from an excerpt, and the only one still dated from the team's workbook
  rather than the document.
- **Precision is COMPLETE: all 26 pages, Sr 1-560.** The basis is still `RATE_UNSTATED`, and that
  is now a **checked fact rather than a gap** — every page was read and the document carries no
  terms page at all; the back cover has only contact details.
- **Precision's DEEP junction box range stops at 32 mm.** No 40 or 50 mm deep box exists; a query
  says so rather than coming back empty.
- **Havells is COMPLETE: all 8 pages.** Still no HRFR and no armoured cable, but multicore,
  telecom, submersible, co-axial, CCTV, speaker and Cat-6 **are** priced — which closes three
  gaps the team's own calculation workbook carries with the price left blank (Cat-6, CCTV,
  speaker).
- **Havells mentions a 200 m coil but does not price it** — only 90 m, 180 m, 305 m and 1000 m.
- **Anchor is the Roma Classic White range only** — no other Roma finish, no Penta/Ziva, and **no
  conduit and no wire**. Three further gaps, all reported rather than filled:
  - **Neither Anchor document prints an effective date.** Both are `USER_STATED` 03-08-2026, the day
    they arrived. Safe only because Anchor was a new brand with nothing to supersede — a
    receipt date on a brand that already had rows could supersede a real printed one.
  - **The UMA Sales sheet states a module count for only 8 of its 25 devices.** It marks the
    2-module variants explicitly and leaves the rest unmarked, so absence is *not* proof of 1M.
    Those 17 rows carry **no** module size rather than an assumed one — which matters, because the
    point calculation sizes the cover plate by adding module counts. Anchor's own full catalogue
    would close this.
  - **`MCB SP 6A-32A` and `MCB DP 6A-32A` are printed on the sheet and deliberately NOT ingested** —
    no catalogue number is printed against either, and an MCB is distribution-board gear, not a
    point-wiring item. Same gap already recorded against Legrand.
  - **The box photo is cropped**: column headers cut off the top, one column (packing) cut off the
    right edge. `pack_qty` is blank on all 9 boxes rather than guessed, and every row's `notes` says
    so. The figures were confirmed as MRP with the user before ingesting.

---

# Point wiring calculation

The **pricing half** of the point-wiring category (added 2026-07-30), pairing with
`point-wiring-price-ingest` exactly as `termination-boq-pricing` pairs with
`termination-price-ingest`. Skill: **`point-wiring-calculation`** — triggers "create the point
wiring calculation", "price these point wiring items", "what is the rate per point".

Descriptions in, the whole calculation sheet out: wire, PVC conduit, fittings, sundries,
switches, purchase and sell, with a confidence and a one-line basis per row.

## The item list is approved before anything is priced (user, 2026-08-03)

The flow is **four steps with a stop in the middle**:

```
requirement -> ITEM LIST -> *** the user's go-ahead *** -> rates -> calculation
```

`propose_master_sheet.py` reads the BOQ, works out every item the job needs, picks ONE part for
each out of the price book, and writes **an Excel workbook — one tab named `Master Price List`, in
the team's own column layout, with the MRP column empty** and the requirement's own descriptions
reproduced verbatim below it. What is being approved is the *parts*. `build_point_calc.py
--approved` then attaches the rates and builds, and **refuses to run without an approved list**;
that refusal is what makes the go-ahead a gate rather than a suggestion. Three rate sources, one
default: `--approved`, `--master` (the team's own MasterPricingSheet, where a job comes with one),
`--unapproved` (a preview, never a deliverable).

**Step 1 also ASKS.** Five things the descriptions routinely leave out, each a question with a
home in the job profile once answered and **never a silent house default**: which pipe where a
line names none (`base.conduit_grade`), the MS/GI conduit rate (`vendor_rates`, may be `null` —
it is a vendor enquiry), the metal fittings' rate (`vendor_rates`; they follow the pipe's
material, not Precision's PVC list), the sundries lumpsum (`base.lumpsum`), and — added
2026-08-03 — **the four purchase-discount / sell-margin pairs**. `Profile.DEFAULTS` carries
58/35 wire, 0/35 pipe, 0/35 accessories, 60/35 switches, **measured off the team's past sheets,
which is not the same as stated for this job** (user: *"from where you have captured this?
Ideally, that is the thing that you will have to ask me."*). They move the sell rate directly,
so a defaulted figure is a quoted figure. `Point Wiring/jobs/TEST2/job.json` is the worked
example.

## The two inputs (user, 2026-07-30: *"the description and the master pricing sheet are the base"*)

**The description** decides point type, wire size and family, length, conduit and switch kit.
**The rate authority** pins the one part code the team actually buys. The design is deliberately
**two layers**:

```
price book (1,052 parts) --by code--> master pricing sheet (~30 items) --by description--> calculation
```

The price book alone **cannot** be the base: it returns **14 candidates** for "fan regulator"
and **16** for "bell push". It is what the *proposal* is picked from, and it keeps a
MasterPricingSheet current (`refresh_master_sheet.py`); it is never queried line by line at
calculation time.

## Architecture

**`pointlib.py`** — the judgment: `classify_point_type` → `parse_wire_spec` → `parse_length` →
`parse_conduit` → `parse_switch_kit` → `fitting_counts`. Each returns a value **plus a basis**.
**`propose_master_sheet.py`** writes the item list for approval (step 1); **`mastersheet.py`**
reads a MasterPricingSheet into a role→rate table; **`partpicker.py`** picks the one part per role
out of the price book and, via `build_table_from_approval`, prices an approved list at the codes
signed off. **`pointcalc.py`** is the shared engine used by the dry run and the writer alike.
**`detect_point_items.walk_specs()` is THE walk** — proposal, dry run and build all read the BOQ
through it, so the roles proposed are exactly the roles priced.
**`pointfmt.py`** holds the house layout; **`build_point_calc.py`** writes the workbook.
`pwlib.py` is the **verbatim copy** from the ingest skill — keep them identical.

**The output is TWO TABS** (user, 2026-07-30): `MASTER PRICE LIST` (every item, its make, its
MRP — the one place a rate is written) and `WORKING` (the calculation). **`WORKING` reproduces
the raw sheet's format**, measured cell by cell — including the five vendor rate blocks across
the top at G / O / W / AC / AI, which the data rows read in-sheet in the team's own idiom
(`=$Q$3`, `=$I$7`). Each block MRP is itself `='MASTER PRICE LIST'!$F$n`, so the layout is theirs
and one edit on tab 1 still reflows everything. `check_point_style.py` is the gate.

**Verification is six gates, all passing:** (1) `pwlib` **136/136**, `pointlib` **193/193**,
`pointcalc` **104/104**, `partpicker` **32/32** — the last needs `MODULAR_BRAND` pinned to LEGRAND
now that Anchor's Roma shares the `CLASSIC_WHITE` finish, or "cheapest taken" hands every plate and
box to Roma; (2) golden anchors — the team's five rows
reproduced from their own rate inputs; (3) `validate_point_calc.py` against **both** revisions —
**rev02 50 exact / 34 explained / 0 unexplained**, rev01 44 / 40 / 0. It now reads the rates off
the reference workbook's own master tab where it has one, so the gate can never measure new code
against a superseded revision's figures; (4) **`check_point_style.py` 347/347 format properties** against
**`Calculation sheet for point wiring_rev02.xlsx` [W]** -- the reference since 2026-08-03,
which differs from the older PPMH sheet in 18 measured properties -- with 7 declared
deviations;
(5) re-run idempotence — **2,056 cells, 0 differ**; (6) **the approval gate moves no number** —
the same job built `--unapproved` and `--approved` differs in 19 of 1,612 cells, all of them
provenance text on tab 1; the build refuses with no rate source; an approved code that differs
from today's pick is used and reported as drift; a role dropped from the approval turns its rows
REVIEW rather than blank.

## Conventions & gotchas

- **A LINE THAT NAMES NOTHING IS A QUESTION, NOT A DEFAULT** (user, 2026-08-03: *"if the line
  doesn't say which pipe, ideally you should first ask the user which pipe to consider"*). Test 2's
  main line reads *"cable wiring … on cable tray"* and names no pipe; the old rule quietly used the
  house PVC grade at 75%, putting a **12th item, `25mm conduit (LMS)`, on the master price list** —
  and rev02's own calculation references LMS **nowhere**, putting that same line on **MS at ₹106**.
  The guess did not add a spare row, it would have priced the run against the wrong pipe at a third
  of the rate. A confidence score does not save this: 75% still produces a number, and a number gets
  quoted. `parse_conduit` returns `PL.ASK`, `Spec.pipe_role` is `None` so nothing reaches the item
  list, and the row is REVIEW carrying the question. **An answer is an INPUT, not a reading** —
  applied in `walk_specs`, never inside `build_spec`, so the spec still records that the line itself
  named none.
- **`housevocab.py` stores the master-list layout so it is never re-read.** The team's own
  Category / Sub-category / Description per role, measured once off rev02's master tab — including
  its double spaces (`"1m  plate"`) — plus their block order and header row. A role it does not
  carry still gets a row, in our words and **flagged as ours**: leaving a needed item off the list
  is worse than naming it plainly. `python housevocab.py` runs a 14-check self-test.
- **ONE FILE, ONE LIST — step 2 writes the MRP into STEP 1's OWN workbook** (user,
  2026-08-03: *"this will create a lot of confusion. You have to write MRP in the same sheet
  that you have generated from step one"*). Step 2 used to build a second master tab in a
  second file with a different column order, so the sheet the user approved kept showing a
  blank MRP however often it ran — which reads as *unpriced*, not as *approved*.
  `propose_master_sheet.py` records its `--xlsx` in the proposal JSON, `step1_workbook()`
  finds it, `pointfmt.fill_master_list_mrp()` fills column E in place, and `WORKING` is added
  to that same book (replaced on a re-run, never appended). **The row for a role is found by
  its DESCRIPTION, never by position** — the sheet is a deliverable the user may have
  re-ordered, and a positional write puts a wire rate on a conduit row in silence; an
  unfindable role raises. A missing rate leaves the cell **blank, never 0**.
- **NO FREEZE PANES on any generated tab** (user, 2026-08-03: *"don't worry about freezing…
  just give me the output without doing any freezing"*). It had been reproduced because it
  was measured off their sheet — a stated preference beats a measurement. Cleared at write
  time **and** in `fill_master_list_mrp()`, because the sheet step 2 re-opens holds the
  user's typed vendor rates and must not be regenerated just to restyle it. Dropped from
  `check_point_style` and recorded as a declared deviation.
- **The WORKING grid starts at ROW 1** (user, 2026-08-03: *"why have you kept so much blank
  spacing at the top? Remove that."*). It began at 16 to leave the team's rows 1-15 for the
  five vendor rate blocks — but those were removed when tab 1 became the one place a rate is
  written, so 15 rows were reserving space for something gone. `first_free_row` still shifts
  the grid for a caller that puts a block above it and **shifts by zero when there is none**;
  applying the old formula unconditionally put two blank rows straight back. `check_point_style`
  now compares the freeze pane **relative to the first data row** — their `A21` and our `A6`
  are the same freeze, and an absolute compare fails a correct sheet.
- **EACH LEG STANDS ON ITS OWN** (fixed 2026-08-03). The switch block tested
  `not row.problems`, so a missing **conduit or fitting** rate blanked AE..AS on a row whose
  box, plate and switch were all priced at 100%. Only a problem in the switch kit stops it
  now; AT/AU still guard on their own keys. This is the rule the gland skill already
  settled — *a lug is priced independently of the gland, neither leg may fail the other*.
- **A VENDOR QUOTE ARRIVES AS A TYPED CELL, and must be read back** (2026-08-03). The step-1
  sheet's blank MRPs are the one place the workbook is an INPUT. `read_master_list_mrp()`
  takes them before the rate table is built, and **only for roles the approval marks
  `Vendor Inquiry`** — a Pricelist row's MRP is our own output, and reading it back would let
  an edited cell override the price book (the re-run feedback loop the panel MODEL column
  documents). And `fill_master_list_mrp()` **never blanks a typed figure**: a re-run that
  clears the vendor cells destroys the quote silently and the row reverts to REVIEW looking
  as though it was never filled.
- **An ANSWERED question must RE-SCORE the row** (2026-08-03). `parse_conduit` scores an
  unnamed pipe 0, which floors the row — correctly, while the question is open. Applying the
  answer without re-scoring left Test 2's main line at **0% REVIEW with the pipe settled**,
  so the answer read as ignored. `Spec.answer_pipe()` replaces that leg's score with **100**
  — a stated job input is a fact, per the standing *do not score a stated fact as a guess*
  rule — and re-runs `_score()`.
- **Ask ONCE, and only what the skill mandates** (user, 2026-08-03: *"you already have most
  of the things... If you have any question, then just ask me once"*). The mandated asks are
  the four in the table above and nothing else. Check memory before asking — the metal
  fittings were asked about although the standing "accessory matches its conduit's material"
  rule already settled them. And **an engine flag is output, not a question**: the
  switchboard line's 70% CONFIRM was put to the user as a decision when its job is to sit on
  the sheet and be reported.
- **Run the skill from the job's own input, the skill and memory — NOT from another sheet**
  (user, 2026-08-03: *"I don't want you to refer to any other sheet... If there is any
  mistake, then I will tell you to refer to it"*). On Test 2 the team's own rev02 calculation
  of the same lines sat in the input folder and was used to pre-fill every step-1 question
  with a recommended figure. That is the answer sheet being copied, not the skill running; it
  hides whether the engine derives the right result and makes any later validation circular.
  A reference workbook is opened only when the user says to.
- **Nothing is priced before the item list is approved** (user, 2026-08-03), and the build
  **enforces it by refusing**, not by documentation. **Do not add a fallback that picks parts
  when the approval is absent** — the whole value of the step is that an unreviewed pick cannot
  reach a quote. The proposal carries **no rates**: what is approved is the *parts*, and a price
  beside them invites the list to be read as a quote and signed off as one.
- **An approval is binding; disagreement is DRIFT, not a correction.** The approved code is
  priced even where `partpicker` would now choose differently, and the difference is reported so
  the user can re-propose. Silently applying today's pick lets a part change after sign-off with
  nobody seeing it. Verified: an approved `PRBN 25` prices at ₹15, not the picker's `PRBL 25` at
  ₹23.25, and says so.
- **A role the approval does not cover is REVIEW, never a blank.** An approval built against an
  earlier BOQ leaves the new roles unpriced, and an unpriced role is an empty cell — which reads
  as *free*, not as *missing*. Same trap as the blank labour cell and the gland `Net Rate`.
- **A vendor item is decided, not open.** It has no catalog record and never will — no price list
  exists for it — but its rate is supplied per job. Testing "no record" alone marks every vendor
  line as needing a decision and buries the items that genuinely do (`Pick.needs_decision`).

- **The format is the raw sheet's, and it is CHECKED, not claimed** (user, 2026-07-30: *"when you
  do the entire posting, you have to maintain the format of the raw sheet"*). Nothing in
  `pointfmt.py` is invented — every width, row height, font, fill, border weight and number
  format was read off their workbook, and `check_point_style.py` re-reads it and asserts ours
  match. Four things a plausible-looking guess got wrong: **data starts on the row directly under
  the header** (19, not 20 — their row 19 is the "Point wiring" subtitle styled as a data row);
  **the medium borders are asymmetric** (medium on only ONE side of most dividers, none at all on
  the lumpsum column Y, and AE..AS bounded by AD's own box) so they are stored as measured sets,
  never derived from the section list; **their banners use `centerContinuous`, not merges** (the
  four empty `C14:S14`-style merges in their sheet are stale leftovers); and **row height is 27.6
  except 41.4 where the description wraps**. Every deliberate difference is declared in
  `check_point_style.DEVIATIONS` and printed by the gate.
- **A label must never misdescribe its arithmetic.** Under MARGIN ALWAYS, R/W/AR and the rate
  blocks' third column hold margins, so ours read `Sell margin`/`SELL` where their sheet still
  says `Sell disc.`/`DISC.`. Keeping their word over a margin is how a margin gets quoted as a
  discount. Same reason row 17's band labels are rebuilt from what the job prices: their PPMH band
  reads "25 MM LMS CONDUIT" over data reading the **MMS** rate.
- **EVERY priced role must land in an `AE..AN` column.** `AO` is written `=SUM(AE:AN)`, so a role
  with no column is added to the *computed* total and silently dropped by the *sheet's* — the
  report says one number and the workbook shows another. RJ-45/11 had no column and a ₹907 outlet
  vanished into a box-plus-plate total. `pointcalc.check_columns()` guards it, and **`AN` is the
  flex slot** — rev01 heads it `6A Bell push MRP`, PPMH `RJ-45/11`, so `an_label()` heads it after
  its contents.
- **A computed cell must equal the formula written beside it.** `I` was computed `D × conductor
  count` but written `=D+F+H`; the two agree only on the usual three conductors. Whenever the
  engine and the sheet can disagree, the engine adopts the sheet's shape.
- **The earth conductor is priced at its OWN size** — `2.5X2C + 1.5X1C` is 2.5 phase, 2.5 neutral,
  **1.5 earth**, which is why their grid has a separate earth column. `Spec.earth_role` carries
  it; left None it follows the phase size. **And it must be COLLECTED as well as priced**
  (fixed 2026-08-03): `collect_roles` gathered `wire_role` only, so Test 1's
  `2 Wire x 2.5 sqmm with 1.5 mm earth wire` put no 1.5 item on the master price list — and
  `price_row` silently fell back to the **phase** rate, ₹76.08 against ₹48.06 on 3,750 RM, with
  the row reading 90% and the report claiming the earth was priced at its own size. A missing
  earth rate is now REVIEW with the reason recorded, never the phase rate.
- **The same sub-mains run is written two ways, and both must read alike.** PPMH writes
  `2.5X2C + 1.5X1C`; Vadodara writes *"2 nos. of 1.5 sq mm wires and 1 no. of 1.0 sq mm"* —
  **count first, size second**, the reverse of the compact form. Reading only the compact form
  left four real lines N/A while their twins on the other sheet priced fine. And **a route that
  names a switch board is still a run**: `(DB TO SWITCH BOARD)` is where the sub-mains goes, not
  what it is — two *counted* conductor groups is cable-schedule language, so the run wins over the
  board wording (over the board types only; a real point line states one group).
- **A scope paragraph carries the same conductor phrasing as a run.** Vadodara's is **959
  characters** and enumerates conduits, bends, tees, junction boxes, switches, sockets, cover
  plates, metal boxes, holders and ceiling roses; read as an item it priced a sub-mains run that
  is not in the BOQ. `looks_like_scope()` separates them **structurally** — three or more device
  families named — with length only as a backstop. This reconciles the two precedents already on
  file: the earthing skill caps heading length, the gland skill warns a cap alone is fragile.
- **A gate that compared nothing must not report PASS.** `validate_point_calc.py` carries rev01's
  line numbers; aimed at a sheet keyed `H.1.1` every line came back "not found", nothing was
  compared, and `unexplained == 0` printed **PASS**. Zero comparisons is a wrong reference, not
  agreement — it now fails and names the workbook it wants.
- **Two commercial models coexist in every row and must never be merged.** The sheet's own
  headers say which: **`disc.` subtracts off MRP** (wire, switches); **`margin` adds onto the
  purchase rate** (conduit, fittings). Merging them makes the team's L-4 and L-5 sell fittings
  **below cost** — bought at ₹1,000, sold at ₹650. Settled since by the user: **margin always**.
- **`AO = SUM(AE:AN)`, never a hand-typed subset.** The newer workbook types `=AE+AI+AG`, right
  only for a plain light point — on a fan point it drops the 3M plate and the regulator,
  **₹1,612, 83% of that point's switch cost**, with no error shown.
- **The length is the UPPER bound of a stated range** (25-30 → 30, 12-16 → 16, 10-12 → 12).
  **30 is not a house constant** — it is that BOQ's own number; with nothing stated the SOP
  default is 6 m primary / 3 m secondary.
- **Carry the FIRST primary point forward, not the last.** A switchboard line with no length is
  2 × the primary and the house standard items inherit it; using the most recent primary makes
  L-6 2 × 16 = 32 instead of 60, and puts the fan point on 16 m instead of 30.
- **`T` adds four fittings, each with its own rule**: 1 four-way JB per point; saddle =
  `floor(len)−1` (fence-post: 30 m → 29, 7.5 m → 6); bend = `floor(len/5)`; **coupler =
  `floor(len/3)`**. The main line takes **1 saddle only** — priced per metre.
  **Coupler was `ceil` until 2026-08-03** — inferred from one non-integer case (rev01's 16→6) and
  refuted by the three REV_02 sheets across ten lengths: floor fits 8 (16→5, 7.5→2, 4→1, 10→3,
  plus the four integer cases both rules agree on), ceil fits 4. rev02 *changed* 16 from 6 to 5
  deliberately. **Saddle was `round` for the same reason** — every reference length was an integer
  until Test 1's 7.5 m run, where `round(7.5)−1` gives 7 and their sheet says 6.
- **Metal conduit is PRICED, not substituted** (reversed 2026-08-03). The old rule quoted PVC for
  an MS/GI line because no PVC list covers metal; rev02's master price list carries
  `25mm conduit (MS)` at ₹106 and `(GI)` at ₹280 as **Vendor Inquiry** rows and prices them
  directly. Quoting a ₹32.75 PVC pipe against a ₹106 MS one understates that leg 3×. PVC survives
  as the **fallback** when the job's master has no metal rate — capped 75% and named on the row.
- **The accessory must match the conduit's MATERIAL** (added 2026-08-03). rev02's master lists
  `25 mm Saddle` **twice** — ₹40 as a Vendor Inquiry and ₹10 as a Precision Pricelist row — and
  its MS-conduit lines take the ₹40. That is not a duplicate to de-duplicate; it is the metal
  saddle beside the PVC one. `require(role, prefer_action=...)` picks the vendor set for a metal
  run. Letting `_wins()` always prefer Pricelist prices a PVC fitting onto a metal pipe.
- **Labour is left BLANK and the totals are wired to it** (user, 2026-07-30) —
  `AD = IF(AC="","",AC+AA)`. Guarded, so an un-costed row reads blank, not ₹0. Same trap the
  gland `Net Rate` and the panel costing sheet document.
- **The lumpsum is a JOB INPUT with a point/mains split — the run-length band is REFUTED**
  (2026-08-03). It was read off one workbook; the three REV_02 sheets contradict it and agree on a
  different shape: **PPMH 15/15, Test 1 and Vadodara 10 for points and 5 for mains**, at 7.5, 4,
  18, 10, 6, 3 and 12 m alike. A band on length gets Test 1's 18 m and 10 m wrong (it says 15) and
  PPMH's 1 m main line wrong (it says 10). Length does not predict it; the job does.
  `lumpsum_point` / `lumpsum_main` are profile keys; with neither stated the row says CONFIRM at
  90% rather than asserting a band.
- **The description is the base for the wire family.** `FRLS` in the text → the FR-LSH rows.
  **rev02 settles the old open question**: it moved L-6 from the plain FR rate (₹112.78) to
  FR-LSH (₹117.25), which is what that line's description asks for, and its master price list now
  lists both families separately with the right codes. FRLS is what they quote.
- **The master price list tab may be called `M`, and the calculation tab `W`** (rev02). A
  substring test for "MASTER" matches neither, so tab selection fell through to sheet 0 — reading
  the CALCULATION as a rate table. Nothing raised: every role came back missing and all nine rows
  priced REVIEW, which reads as *the master is incomplete* rather than *you are reading the wrong
  sheet*. `_pick_master_tab` matches the short names and **refuses** rather than guessing when the
  first tab is a calculation tab.
- **The plate and box are sized by the MODULE COUNT, never hardcoded** (learned from the Vadodara
  project sheet, 7 rows for 7): switch 1, socket 2, fan regulator 2, snapped UP to a size Legrand
  makes (1/2/3/4/6/8/12). A 7-module board takes an 8M plate. **The column a part sits in is not
  evidence** — the team puts the 3M box in the column headed `1M metal box MRP`.
- **"Two Way" means TWO switches** — the board ×2 and the run ×2 (Vadodara 22-c is 12 m against a
  6 m primary). **A secondary point is not switched** unless its own line names one. **A bell push
  IS the switch.** **Ratings round UP to what exists** — Legrand has no 5A or 15A, so 5A→6A and
  15A→16A.
- **A board can have no run at all** — Vadodara 22-e/22-f/27 leave wire, conduit and fittings
  empty. Price the switch block alone; a missing length there is right, not a failure.
- **A multi-gang pattern must name a socket or a switch** — the mains/sub-mains lines are worded
  identically ("2 nos. of 1.5 sq mm wires and 1 no. of 1.0 sq mm") and are cable runs.
- **1-way is the default switch; 2-way only when the line clearly says so** (user, 2026-07-30) —
  and read the WHOLE cell: L-3/L-4/L-5 carry `- 2 way switch to be consider` after the point
  length, cut off in the displayed cell. It counts; the description governs, notes included.
- **A bare "Point wiring" is a section heading, not an item** — no wire size, no length. Same
  trap the earthing skill documents for scope paragraphs.
- **Take the header row that pairs `DESCRIPTION` with a line-number label.** The vendor rate
  blocks atop a WORKING tab each carry their own ` DESCRIPTION` header, so the first hit is a
  price block and **every line comes back N/A**. Live bug.
- **`Make` is inherited down a block AND reset on a category change** — without the reset
  LEGRAND leaks into the vendor-inquiry block below it.
- **Never dedup the MasterPricingSheet on the role.** One row fills two roles (`1/2m metalbox`
  is BOX_1M and BOX_2M), and the ₹40 vendor placeholders sit **above** the real Precision
  prices — role-dedup silently reverted saddle, bend, coupler and JB to ₹40. Dedup on the
  source row; let `load()` apply `_wins()`. The writer must never re-implement winner selection.
- **`PW.norm_num` is a KEY normalizer and returns a string.** Use `mastersheet.money` for rates
  or every MRP silently becomes text.
- **A missing rate is REVIEW and blank, never zero.**
- **`Point Wiring/Inputs/` is the user's own folder — read, never write.** Output goes to
  `Point Wiring/jobs/<JOB>/`.

## Typed quantities kept as typed (reported, never silently changed)

Per the user's rule *"follow whatever is done in the sheet"*: **formula shapes come from the
sheet's structure; quantities come from the sheet as typed.**

- **rev02 types 3 couplers on L-5's 12 m run** where `floor(12/3)` is 4. 12 divides exactly, so no
  rounding explains it, and Vadodara's own 12 m line (22-c) carries 4. Kept as the rule says and
  reported — the same treatment L-6's bends got before rev02 corrected them. **Open with the team.**
- ~~L-6 carries 20 bends~~ — **rev02 fixed this** (20 → 12 = `floor(60/5)`), as it fixed L-4's
  coupler count (6 → 5). Both were on this list; both are now the rule.
- **Fan / bell / exhaust carry a fixed kit** (1 JB / 9 saddles / 5 bends / 3 couplers) with 30 m
  of wire, matching no length under the rule. House standard items marked *"not in boq"*.
- **`AA25` carries a hardcoded `+100`** on the fan point only. No basis stated.

## Open with the team

- **`PRCB 251L` is not a real code** — the only 25 mm 1-way box is `PRCB 251DL` (₹46.50). The
  sheet's own Remark already flags it.
- **The SOP's 25A DP switch does not exist in Legrand's Myrius range.** Their own block prices a
  **20A DP** (`679214`, ₹838). Proposed as that, marked CONFIRM.
- **FR vs FR-LSH** — inherited from the price book, and it decides the wire rate.

## Closed 2026-08-03: the FR vs FR-LSH question

**Answered by rev02.** The old workbook's "FRLSH HAVELLS WIRE" table mixed the two families — only
its 2.5 sq.mm figure was really FR-LSH, while 1.0/1.5/4.0/6.0 came off the plain FR table. rev02's
master price list carries **both families as separate blocks** with the right codes and rates
(FR-LSH 32.86 / 48.06 / 76.08 / 117.25; FR 31.61 / 46.11 / 73.11 / 112.78), and it moved L-6 onto
the FR-LSH rate. **The description decides**, as the engine already assumed.
`Point Wiring/workbook-vs-pricebook.md` keeps the older comparison, which still holds for the 21
other figures that have moved (every Legrand item bar two, both Precision conduit grades, and the
seven conduit accessories the old workbook prices at a flat ₹40 — the real PVC range is ₹8.00 to
₹57.75, and the ₹40 figures turn out to be the **metal** accessories, not stale PVC ones).
