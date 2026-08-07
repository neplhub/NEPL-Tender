---
name: panel-costing-build
description: Build a panel costing sheet from the client's details — deriving ITEM DESCRIPTION, DESCRIPTION, MAKE, UNIT and QTY for every row, with a confidence score and a one-line basis. Use whenever the user shares a client's panel enquiry (a feeder schedule, a BOM, an SLD, a photo or a handwritten note) and says "prepare the costing sheet", "make the costing sheet", "build the costing sheet from these client details", "here is the client sheet, generate the costing", or drops a client enquiry into panels/jobs/<JOB>/CLIENT DETAIL/ needing a costing sheet. Expands each feeder into its standard kit of components from the Panel Kit Master. Writes an .xlsx into panels/jobs/<JOB>/COSTING/ (or a Google Sheet on request). Does NOT fill MODEL or MRP — panel-boq-pricing does that next.
---

# Panel costing-sheet build

The client sends a feeder schedule. The team turns it into a 155-row costing
sheet. Almost none of those rows are *in* the client's document — they are
**expanded** from a kit library that lives in the estimators' heads.

This skill encodes that library. Given the client's details it derives
`ITEM DESCRIPTION`, `DESCRIPTION`, `MAKE`, `UNIT` and `QTY` for every row, and
puts a **Confidence** and a **Basis** on each one so the sheet can be reviewed
rather than trusted.

It does **not** fill `MODEL`, `MRP`, discounts or totals. Those columns are left
as empty headers so `panel-boq-pricing` chains straight on.

## Paths (this project)

| What | Where |
|---|---|
| **The job** | **`clients/<CLIENT>/<JOB>/`** — `Input/`, `Working/Panels/`, `Output/Panels/`, see below |
| Kit master | Google Sheet **`Panel Kit Master`** in the *Master Sheets* Drive folder |
| Learned payloads | `panels/_kits/` |
| Scripts | `.claude/skills/panel-costing-build/scripts/` |
| Reports | `panels/_validation/` |
| Credentials | `config/service-account.json` |

## Where this job lives

Every new client job lives in one folder, and this skill only ever writes inside
it:

```
clients/<CLIENT>/<TENDER OR JOB>/
  Input/            the client's photo / BOM / SLD, verbatim. Nothing writes here.
    Vendor Quotes/  quotes we asked a vendor for during the job
  Working/Panels/   feeder-schedule.json   <- you write it; THE HUMAN CHECKS IT
                    DS-COSTING_<JOB>.xlsx  <- this skill writes it, then
                                              panel-ga-build adds the GA tabs and
                                              panel-boq-pricing fills MODEL/MRP,
                                              all in the same workbook
                    build-report.md
                    `_backups/` lands here on its own
  Output/Panels/    DS-COSTING_<JOB>_R0.xlsx + its report -- what we send.
                    Written by promote.py and by nothing else.
```

No job folder yet? Set it up first (safe to run again):

```bash
# from .claude/skills/client-workspace/scripts/
python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>" \
    --input "<the client's enquiry files>"
```

Three rules:

1. **Everything is built in `Working/Panels/`** — never in `Input/`, never in
   `Output/`.
2. **`--out-xlsx` has NO `_R0` in it.** A file in Working carries no version
   number; the R number is added when it is sent. This is what stopped the same
   job being called `DHIPL-VASAI SITE IT PANEL` in one version and `DHIPL-VASAI`
   in the next.
3. **Promote only after `panel-boq-pricing` has filled MODEL and MRP** — the
   costing sheet is not a deliverable until it is priced:
   ```bash
   python promote.py "<abs>/clients/<CLIENT>/<JOB>" panels
   ```

`feeder-schedule.json` goes in `Working/Panels/`, not `Input/`. **We** write it
and a human checks it; a person typing in a file we generated does not make it
client data. `Input/` means bytes the client sent.

`panels/_kits/` and `panels/_ga/` are shared libraries and stay where they are —
they are not per-client. Nor is the client's enquiry ever put in
`panels/incoming/`, which is the manufacturer price-list drop for
`panel-price-ingest`. Different thing entirely.

Jobs made before 2026-08-07 are in `panels/jobs/<JOB NAME>/` with `CLIENT DETAIL/`
and `COSTING/` sub-folders (adopted 2026-07-16, mirroring the reference corpus in
`Documents/Darshna Shah/`; the first two used `input/`/`output/`). **They stay
exactly where they are** — do not migrate them; several are reference files the
accuracy checks point straight at.

The default deliverable is a **local `.xlsx`** (`--out-xlsx`): no folder to share, no Sheet to
hand-create. Use `--folder`/`--sheet` only when a job actually wants a live Google Sheet — and
remember a service account has no Drive storage, so a human must create the empty Sheet once.

Google I/O goes through **gspread + the service account**
`tender-categorize-sa@ne-electrical.iam.gserviceaccount.com`. The folder must be
shared with it as **Editor**.

**A service account cannot create a Drive file** — it has no storage quota of its
own. So a new sheet has to be made by a human once (New > Google Sheets, name it),
after which the scripts find it by name and fill it. `driveio.py` says exactly
this when it happens.

## Phase 1 = client-only (user rule, 2026-07-16)

`build_costing.py` now defaults to **strict client-only** output: the sheet is
the client's input and nothing else. Each feeder emits its **breaker as a
priceable row** (house wording from the kit template, the client's `spec`
overriding) + the components the client named (`client_items`) + the sanctioned
house-rule accessories below. **No kit accessories, no MISC. ITEMS, no GENERAL
section, no GA tabs.** The full kit-expanded "complete" sheet is a later phase —
opt into it with `--expand`.

### Sanctioned house-rule accessories (added at 100%, never guessed)

These are the *only* things allowed onto a client-only sheet beyond what the
client wrote — firm house practice, not assumptions. **Every rule applies to
BOTH incomer and outgoing feeders unless it says otherwise.** All are
idempotent (never duplicate an item the client already named), orchestrated by
`_inject_house_accessories` in this order:

- **MCCB present → add Spreader Link (qty 2) + Extended Rotary Handle.** Every
  MCCB, in or out. The spreader link's **pole label matches the breaker's
  switched poles** (user rule, 2026-07-21) — an FP MCCB gets an FP spreader, a
  **TPN MCCB gets a TP spreader** (it is a 3-pole breaker with a neutral link),
  even though the 4-core feeder's power terminals still count the neutral. Read
  from the client's `spec`/`title` (`TPN`/`3P+N`) or a `breaker_poles` field via
  `_breaker_pole_label`. (`_inject_mccb_accessories`)
- **Ammeter + Voltmeter present → add ASS + VSS** (ammeter / voltmeter selector
  switches). (`_inject_meter_selectors`)
- **MFM *or* Ammeter present → add the metering bundle:** Control MCB (**qty 3**)
  + Neutral Link (qty 1) + CT for Meter (**qty 3**, standard primary via
  `CL.ct_primary` — 630A→600/5A) + CT Wire + CT Terminal + Control Terminal.
  In or out. (`_inject_meter_accessories`)
- **ON + OFF LED indication present → add Auxiliary Contact + Control MCB +
  Neutral Link.** Auxiliary-contact qty = **2** when TRIP is also present
  (ON+OFF+TRIP), else **1**. Runs *after* the metering bundle, so a feeder with
  both keeps the metering's Control MCB qty 3. (`_inject_indication_accessories`)
- **Control Wire, 1 SQMM — only when a controlling element is present** (an
  ON/OFF/TRIP indication or a meter). A plain breaker feeder with no indication
  and no metering gets NO control wire. In or out. (`_inject_control_wire`)
- **LUGS & FERRULING → incomer only, always** (the one incomer-scoped rule).
  (`_inject_incomer_lugs`)
- **Every OUTGOING feeder → add Power Wire + Power Terminal** sized to its rating
  (`_emit_power_rows`: 16A→4/6, 40A→6/10, 63A→16/35, 100A→35/50…). The incomer is
  *not* auto-wired — it terminates on the busbar (a GA concern). Above 250A the
  connection is a busbar link → REVIEW, never a guessed size.

When the user states a new "always include X" rule, add it here **and** as an
injector in code — never as a per-job hack in one schedule.

**MISC. ITEMS and the GENERAL section are house additions, not client input, so
client-only mode omits them entirely** — do not treat their absence as a bug.

Anything else inferred (poles, kA, LED colour) rides on the breaker row at a
**reduced confidence** (`device_conf`/`device_basis` on the feeder) with a basis
naming the assumption — e.g. a 630A incomer with no client poles/kA is 90%,
basis "FP + 36 kA (house rule, 400A+ incomer) assumed".

## Client details come FIRST (user rule, 2026-07-16)

**Everything the client's document names MUST land on the sheet.** The kit is
the second opinion, never the first. Two mechanisms enforce it:

- When writing `feeder-schedule.json`, enumerate **every component the client
  names** into a per-feeder `client_items` list — even ones the kit already
  carries. Each entry: `{"item", "desc"?, "make"?, "qty"?, "unit"?, "conf"?,
  "basis"?}`. Map the client's wording to the kit vocabulary (`"MFM"`, `"LED
  INDICATION - R PHASE"`) so the matcher can pair them.
- `build_costing.py` then guarantees each one appears: a kit row that matches
  a client item is kept (immune to the lean drop below) at the client's
  confidence (default 100%, "client stated"); an item no kit row covers is
  **appended to the block verbatim** — including on no-kit (REVIEW) blocks,
  where the client's own components are still emitted as rows.
- **No silent assumptions.** Anything you infer beyond the client's words
  (poles, kA, a selector switch the meter needs) is either backed by a stated
  house rule or carries a reduced confidence (`90%`/`60%`) and a basis saying
  exactly what was assumed. The Sachin Info job is the cautionary tale: the
  client wrote "A meter, volt meter" and the first build dropped both because
  the kit only had an MFM.

## Lean output (user rule, 2026-07-16): no minority REVIEW rows

The kits are ordered master lists with include-flags, and rows the reference
workbooks *disagree* about used to be emitted flagged REVIEW. The user does
not want them. The build's default is now **lean**:

- disagree-row seen in **<50%** of reference blocks → **not emitted at all**
- seen in **≥50%** (but not all) → emitted at **60%** ("confirm it")
- structural REVIEWs stay: no-kit block headers, forced out-of-band kits,
  GENERAL tail quantities — those flag *missing human input*, not noise
- `--all-rows` restores the old behaviour; `validate_costing.py` and the
  hold-out gate use the full list internally, so the gates are unaffected

## Before you start

Read `references/expansion-rules.md`. It lists the rules that hold, and — more
importantly — **the rules that look right and are false**. Several were tested
against the reference workbooks and refuted; they are recorded in
`costinglib.REFUTED` so nobody re-adds them.

## The corpus (retrained 2026-07-16)

**13 workbooks, 14 archetypes, 110 kits, ~2,200 kit rows.** The original 7
sources plus the `Documents/Darshna Shah/LT PANELS/` corpus: Yash Chemicals
(PCC + metered MLDB/MPDB + IMCC), Colourtex (PCC + 3 MCC + SCREW-MCC + lighting
+ 150 kVAr APFC), CTX Chiller PDB (DC), Swintoo Mavani PDB (SP), DHIPL
plug-socket (DC), and the Acutaas IMCC job (design team) whose hidden `REFF`
tab carries **9 complete stacked panel BOMs** — the motor-starter kit source
(DOL / star-delta / VFD, 0.37-75 kW).

- **Estimators stay separate** (the RAYZON rule): non-DS workbooks got their own
  archetypes — `IMCC-DT` (design team, ABB), `PDB-DC`, `PDB-SP`,
  `plug-socket-DC`. DS workbooks joined the DS archetypes.
- **Metered boards are not plain boards.** Yash's MLDB/MPDB (`distribution-metered`)
  and Colourtex's LIGHTING (`lighting`) carry MFM + CT + R/Y/B LEDs; folded into
  `distribution-plain` they put ~20 spurious REVIEW rows on every plain incomer.
- **Motor starters and VFDs are per-kW kits**, like capacitor stages are
  per-kVAr: variant `9.3KW-RDOL`, `15KW-SD`, `15KW` (VFD) — selected exactly,
  via `costinglib.feeder_variant` (learn and build MUST produce the same
  string). An unseen kW gets REVIEW, never an interpolated contactor.
  `HP_TO_KW` maps stated HP through the standard pairs only (`50HP→37`,
  `12.5HP→9.3`); a non-standard HP stays unresolved.
- **Plug-socket feeders key on the socket** (`3PIN`/`5PIN`/`1PH`/`3PH`), not an
  amp band.
- A **buscoupler** is the `BUSCOUPLER` variant of the ACB kit — same breaker,
  no metering, half the indications.
- **A capacitor stage's rating is its OWN switch row's rating**, read off the
  block, not the 1.8× rule — Colourtex fits a 125A MCCB on a 25 kVAr stage
  where the rule says 63A. The rule is only the fallback.

## Procedure

1. **Stage the client's files.** Images and drawings cannot be parsed by a
   script; you read them.
   ```
   python parse_client_input.py "<drive folder | local dir>" "<staging dir>"
   ```
2. **Read the images/drawings yourself**, then write `feeder-schedule.json`
   (template in the staging dir). **This is the human review point** — it is
   small, it is checkable against the client's document in a minute, and
   everything downstream of it is deterministic. **List every client-named
   component in `client_items` on its feeder** (see "Client details come
   FIRST" above) — a part the client wrote down must never fall off the sheet.
3. **Ask for the panel parameters you cannot know.** Fault level above all — see
   below. Do not put a number in that cell on the client's behalf.
4. **Build.**
   ```
   python build_costing.py "<feeder-schedule.json>" "<kits dir | kit master sheet>" \
       [--preview] [--sheet <url|id>] [--folder <drive folder>] \
       [--out-xlsx PATH] [--no-format] [--report PATH]
   ```
   `--preview` writes nothing. `--folder` puts the costing sheet next to the
   client's files. `--out-xlsx` writes a local `.xlsx` instead — use it when the
   Drive folder is not shared with the service account.
5. **Report** the REVIEW rows and the open questions. Both are printed; `--report`
   writes them to markdown.

## What it does

- **Groups identical feeders.** Ten 63A lift/DB feeders plus four spares become
  ONE `63A FP MCB` block with QTY 14 — which is what the team does, and it
  reproduces their counts exactly.
- **Expands each feeder into its kit**, selected on
  `(panel archetype, device, role, rating band)`.
- **Derives what is derivable**: the APFC incomer breaker, the capacitor-stage
  switching device, wire and terminal sizes.
- **Appends the tail blocks** — `MISC. ITEMS` and `GENERAL` — which the client
  never mentions and which are a large slice of every sheet.
- **GA is a separate step (decoupled 2026-07-21).** This skill does **not**
  auto-generate the GA tab any more. To get costing + GA in one run, opt in
  with `--expand --with-ga`; otherwise GA is produced on its own by the
  `panel-ga-build` skill / `build_ga.py`, which owns the GA logic and library.
- Writes `TOTAL QTY.` as the **formula** `=F<row>*F$<header>`, as the source
  sheets do. A `GENERAL` row hangs off nothing, so it gets a plain `=F<row>`.
- **Styles what it wrote**, to the house format — both the `.xlsx` and the
  Google Sheet. See below.

## Formatting is part of writing, not a chore afterwards

An unstyled grid of 230 rows is not a costing sheet the team can read, and the
bands are not decoration — they are how a reviewer tells a *feeder block* from
the *components hanging off it*. `housefmt.py` holds the whole spec, measured
off the team's own workbooks, and renders it twice (openpyxl for the `.xlsx`,
Sheets API requests for the Google Sheet). **Change one renderer, change both.**

| Row | Band | Type |
|---|---|---|
| panel title | dark maroon `660033` | Calibri 14 bold, white, merged `A:L` |
| column header | pale cyan `CCFFFF` | Calibri 11 bold, wrapped |
| `A` / `B` / `C` section | dark teal `215967` | Calibri Light 11 bold, white |
| feeder block header | mid grey `808080` | Calibri Light 11 bold, white |
| component row | none | Calibri 10, thin box, wrapped |
| `TOTAL` | none | Calibri 12 bold |

Two things the layout will not survive being "tidied":

- **`MISC. ITEMS` is a block, `GENERAL` is a section.** They look alike in the
  data — both come out of `tail_blocks` — but MISC's rows hang off its own QTY
  cell (`=F126*F$124`) while GENERAL's are counted once each. Band them the same
  and the arithmetic silently changes.
- **`B:C` is merged only inside `GENERAL`** (and on the section/TOTAL bands).
  Merging every row that happens to have an empty `DESCRIPTION` swallows the
  `NEUTRAL LINK` and `LUGS & FERRULING` rows in every block.

`Confidence` and `Basis` are **ours, not the team's** — they sit in M/N, outside
the priced `A:L` box, styled as a margin note. The confidence cell is
colour-coded on the same palette `panel-boq-pricing` uses, so a reviewer reads
one colour language across both skills. Every fill names its own font colour;
contrast is set, never inherited. `--no-format` opts out.

`MODEL`, `MRP`, `Disc`, `Net Price` and `Total in INR` are left as **empty,
formatted columns** — no placeholder formulas. An empty MRP with a `=I-(I*J)`
underneath it renders as `₹0`, and *not priced yet* must not look like *free*.
`panel-boq-pricing` fills them next.

## The kit key has four parts, not three

Keyed on `(device, role, rating)` alone, "MCCB outgoing" has **ten conflicting
definitions and zero rows common to all of them** — a 125A MCCB outgoing is 3
rows in BOQ-1 and 9 rows in SLD-3. Add **panel archetype** and the same group
collapses to one identical sequence across independent workbooks.

A kit is therefore an **ordered master list with include-flags**, not a fixed row
list. A topological sort over every observed block found zero ordering cycles
*within* an archetype, so one canonical order exists and every real block is a
subsequence of it. This is already how the team works: BOQ-3's 800A block numbers
its rows `1,2,3,8,9,10` — skipping 4-7 — which is what deleting rows from a
master template looks like.

## Two numbers you must never guess

- **The fault level (kA).** It is a property of the **panel**, not the feeder.
  The same 250A feeder appears at 25, 36 **and** 70 kA across the reference
  sheets, because SLD-2's PCC is fed by a 3000 KVA transformer. There is no rule
  to recover it from a feeder list. Ask. A wrong kA is a wrong breaker.
  (`{ka}` only ever applies to an **MCCB or ACB** — an MCB, including every
  CONTROL MCB, is a 10 kA device by construction. Templating the panel's fault
  level into an MCB emits `63A, FP, 25 KA` where the team specs `63A, FP, 10 kA`.)

  **One house default (user, 2026-07-16, IMCC PANEL job):** when the client
  states **no** fault level and the **incomer is 400A or above**, use **36 kA**
  for the incomer/panel bus — put "house rule: 400A+ incomer -> 36 kA" in the
  basis so the reviewer sees it was defaulted, not stated. This is a *default in
  the absence of client data only*: a client-stated figure (e.g. a breaker ref
  that carries its kA, like `Ekip M-I-70KA` = XT2H) always wins, and a sub-400A
  incomer still has no default — ask.
- **The capacitor stage split.** 115 kVAr becomes 5+10+25+25+50 and 100 kVAr
  becomes 5+10+10+25+50 — a greedy rule produces neither. The estimator is
  choosing a stage count to match the APFC relay. It is an **input**, and the
  build asserts `Σ(stage × qty) == bank total` and refuses to run otherwise.
  That single assertion catches the real error in BOQ-3's APFC tab, which prices
  the 100 kVAr block at qty 4 (710 kVAr) against a stated 510.

Also set **`capacitor_family`** on any panel with an APFC bank. The families are
**not interchangeable** — `plain-440` has no reactor and a 1:1 can; `detuned-480`
and `detuned-525` use different cans on different over-rating ratios. BOQ-3 and
SLD-2 are *both* "APFC" panels and use 525V and 480V respectively. A stage's
parts (contactor, reactor, can, wire) all scale with the **stage size**, and come
from the `kvar_stages` tab — not from the kit, which supplies only the row list
and the house wording.

## Guardrails

- **The client's words outrank everything.** Every component named in the
  client details goes on the sheet (`client_items`), at 100% unless an
  assumption was needed — and an assumption always carries a reduced
  confidence + a basis naming it. Never assume the kit "covers" a
  client-named part (the MFM does not cover a client-stated ammeter).
- **No kit, no invention.** The ATS exists in exactly one workbook in the whole
  corpus. A device with no kit gets its block header emitted with `REVIEW` and a
  basis saying so. Borrowing a similar kit is the one unacceptable outcome.
- **Never override the client.** The reference sheets do — BOQ-2 swaps LEGRAND
  for SCHNEIDER+HENSEL and costs 4 feeders where the client asked for 3; BOQ-3
  swaps ESBEE for TEKNIC. Those are commercial decisions. Honour what the client
  specified and put the house alternative in the Basis.
- **Every row carries a Basis**, even at 100%. "client stated: 14 x 63A FP MCB",
  "auto: standard accessory of the 320A FP MCCB", "derived: 115 kVAr draws 160A;
  1.1x -> next frame = 200A". A reviewer can act on that; they can do nothing
  with a bare number.
- **GENERAL quantities come off the GA tab — only when GA is opted in**
  (`--expand --with-ga`; decoupled 2026-07-21). With the opt-in, the build
  plans a GA per panel (`galib.plan_ga`), writes `GA-<panel>` immediately
  after each costing tab, and live-links the GENERAL rows: enclosure kg →
  `!R6`, busbar kg → `!R4/R5`, wiring ₹ → `!R2`, BB labour ₹ → `!R3`, with
  the panel-size and bar-size text inline in the item text (the team's own
  style — and `housefmt`'s B:C merge would swallow a DESCRIPTION). Confidence
  75% (proposed dims) or 90% (dims stated in the job's `ga` block); DESIGN and
  the sundries stay REVIEW. **Without `--with-ga` (the default), GENERAL rows
  stay blank + REVIEW** — the same as a missing `panels/_ga/` — and GA is left
  to the standalone `panel-ga-build` skill / `build_ga.py`. The GA logic
  belongs to **panel-ga-build** — `galib.py`/`gafmt.py` here are verbatim
  copies; keep them identical.
- **The kit master is the team's, not the code's.** It keeps their vocabulary
  verbatim, misspellings included (`MOTOR MECHNISM`, `AUXILARY CONTACT`,
  `SPREDER LINK`, `THERMOSTATE`). Do not "correct" it in Python where they cannot
  see it.

## Verification

Four gates, all currently passing:

```
python costinglib.py                                   # 1. self-test
python holdout_test.py "<abs>/Documents/Darshna Shah"  # 2. leave-one-out
python learn_kits.py "<root>" "<abs>/panels/_kits"     # 3. re-learn the library
python validate_costing.py "<schedule>" "<kits>" "<reference.xlsx>" \
    --map "COMMON AREA PANEL - 1=COMMON-1,COMMON AREA PANEL - 2=COMMON-2" \
    [--ga "<abs>/panels/_ga"]
```

`--ga` generates the way the real build now does (GENERAL rows live-linked,
size text inline) and proves agreement does not move — `canon_general` folds
the GA text on both sides. The GA system has its own four gates; see
`panel-ga-build`.

- **Gate 2 (hold-out)** is the honest one. Validating against a sheet that is in
  the library proves only that we can copy. The hold-out learns from every
  workbook *except* one and scores the one it has never seen: **70-100% COVERED**.
  It separates "device seen nowhere else" (a coverage gap — ATS, PLUG_SOCKET,
  RCCB) *and* "archetype seen nowhere else" (a sole-source estimator style —
  IMCC-DT, PDB-DC) from real regression, because a REVIEW on an unknown device
  — or refusing to cross-score one estimator against another — is the *right*
  answer and must not be counted as a failure.
- **Gate 4** regenerates every reference job from its own client detail
  (photos, PDFs, BOMs read fresh — never from the costing). As of 2026-07-16,
  all nine:

  | Job | Rows | Qty blocks |
  |---|---|---|
  | BOQ-1 (photo) | 100% | 22/22 |
  | BOQ-2 (BOM) | 100% | 5/6 (the team's known 4-vs-3 override) |
  | BOQ-3 (BOM) | 100% | 19/20 (the known 710-vs-510 kVAr error) |
  | Yash (feeder xlsx) | 96% | 25/25 |
  | Swintoo PDB (photo) | 100% | 6/6 |
  | DHIPL plug-socket (photos) | 100% | 4/4 |
  | CTX Chiller PDB (PDF BOM) | 100% | 4/4 |
  | Colourtex (PDF BOM set, 7 tabs) | 99% | 53/53 |
  | Acutaas IMCC (BOM, both variants) | 96% | 18/18 |

  The sub-100% row numbers are all *proposed* blocks the team's sheet happens
  to omit (a MISC. ITEMS offered with REVIEW) or the reference's own scratch
  rows (FINAL IMCC's hand-added push buttons without SR numbers) — zero
  unexplained disagreements. The per-job schedules live in
  `panels/_kits/lt-*-feeder-schedule.json`.

**The validator must compare DESCRIPTION, not just ITEM DESCRIPTION.** Checking
only the item names and the quantities hid a real bug for a whole cycle: every
capacitor stage was emitted with the *same* parts — a 60 kVAr contactor and a
33.1 kVAr can on a 5 kVAr stage — and still scored 100%. DESCRIPTION is a
compulsory output column; a gate that does not look at it is not a gate.
