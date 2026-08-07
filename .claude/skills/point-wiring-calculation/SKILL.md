---
name: point-wiring-calculation
description: Build the point wiring calculation sheet from BOQ line descriptions - working out the wire, PVC conduit, fittings, sundries, switches and the purchase and sell rate for every point, with a confidence and a one-line basis. Use whenever the user says "create the point wiring calculation", "make the point wiring sheet", "price these point wiring items", "what is the rate per point", "calculate the light point rate", or drops a BOQ with point wiring / light point / fan point lines needing rates. Runs in TWO steps with the user's go-ahead between them: first propose the master pricing sheet - every item the job needs, with no rates - then, once approved, attach the rates and build the calculation. Reads the line's own description for everything else. Leaves labour and the discounts blank as project inputs. Separate from the cable, panel, termination and earthing systems.
---

# Point wiring calculation

Descriptions in, the whole calculation sheet out. The pricing half of the point
wiring category, pairing with `point-wiring-price-ingest` the way
`termination-boq-pricing` pairs with `termination-price-ingest`.

## THE ITEM LIST IS APPROVED BEFORE ANYTHING IS PRICED

The flow (user, 2026-08-03) is **four steps with a stop in the middle**:

```
requirement -> ITEM LIST -> *** the user's go-ahead *** -> rates -> calculation
```

1. **Read the requirement.** The BOQ's own descriptions.
2. **Build the master price list** — `propose_master_sheet.py --xlsx`. Not a
   memo: **an Excel workbook, one tab named `Master Price List`**, in the team's
   own column layout, holding every item the job needs with one part each and
   **the MRP column left empty**. What is being approved is the *parts*: which
   switch, whose conduit, which junction box. A price beside them invites the list
   to be read as a quote and signed off as one. The tab also **reproduces the
   requirement's own descriptions verbatim** below the list (user, 2026-08-03).
3. **Stop, and ASK.** The user reviews the list and says go. Anything the
   descriptions do not state is a **question**, never a default — see the pipe
   rule below. Ask **once**, in one round, and **only what the table below lists**.
   Check memory first: a question memory already answers is not a question. What
   the engine already flags for itself — a CONFIRM, a REVIEW, a capped confidence
   — is **output, not a question**; it goes on the sheet and is reported.
4. **Price it, then calculate.** `build_point_calc.py --approved`, which **refuses
   to run without an approved list**. That refusal is what makes the go-ahead a
   gate rather than a suggestion. **It writes the MRP into STEP 1's OWN workbook**
   and adds `WORKING` beside it — one file, start to finish.

## What step 1 must ask about

Five things the descriptions routinely leave out. Each is a question, and each has
a home in the job profile once answered — never a silent house default:

| missing | profile key | why it cannot be guessed |
|---|---|---|
| which pipe, where a line names none | `base.conduit_grade` | see the LMS trap below |
| a rate for MS / GI conduit | `vendor_rates` (may be `null`) | no price list exists; it is a vendor enquiry |
| the metal fittings' rate | `vendor_rates` | they follow the pipe's material, not Precision's PVC list |
| the sundries lumpsum | `base.lumpsum` (or `lumpsum_point`/`lumpsum_main`) | it is per job, not per length |
| the four purchase-discount / sell-margin pairs | `base.*_purchase_disc`, `base.*_sell_margin` | commercial terms, per job and per negotiation |

**The discounts and margins are an ASK** (user, 2026-08-03: *"from where you have
captured this? Ideally, that is the thing that you will have to ask me."*).
`Profile.DEFAULTS` carries 58/35 wire, 0/35 pipe, 0/35 accessories, 60/35 switches —
**measured off the team's past sheets, which is not the same as stated for this
job**. They move the sell rate directly, so a defaulted figure is a quoted figure.
Ask for all four pairs in the step-1 round; where the user says to leave them, they
stand as defaults and the report says so.

`Point Wiring/jobs/TEST2/job.json` is the worked example, with every answer and
why it was asked.

The approved `code` is **binding**. Each role is priced at the part the user signed
off, looked up fresh in the book for its current rate. If re-picking today would
choose a different part, that is reported as **drift** and never silently applied —
a picker that quietly re-decides after sign-off makes the sign-off worthless, and
the change lands in a quote with nobody having seen it.

## The two inputs

**The description** decides point type, wire size and family, length, conduit and
the switch kit. **The rate authority** pins the one part code the team actually
buys — the approved item list, or the team's own `MasterPricingSheet` where a job
comes with one. Nothing else is a rate source.

The price book (`pricing/point-wiring-master.xlsx`) is what the *proposal* is picked
from, and it keeps a MasterPricingSheet current; it is **not** queried line by line
at calculation time. Asking it for "fan regulator" returns 14 candidates across
finishes and module sizes. Cutting that to one is `partpicker.py`'s job, and
confirming the cut is the user's.

## Where this job lives

Every new client job lives in one folder, and this skill only ever writes inside
it:

```
clients/<CLIENT>/<TENDER OR JOB>/
  Input/                  the client's BOQ, verbatim. Nothing writes here.
  Working/Point Wiring/   job.json                        <- the pricing answers
                          <JOB> - MASTER PRICE LIST.xlsx  <- step 1 writes it,
                                                             the user approves it,
                                                             step 2 fills the MRP
                                                             into it. Stays here.
                          master-sheet-proposal.json      <- what was approved
                          point-wiring-calculation.xlsx
                          proposal.md / report.md
  Output/Point Wiring/    what we send. Written by promote.py and nothing else.
```

The folder is `Point Wiring` — space, capitals — matching the repo's own
`Point Wiring/`. The skill is hyphenated; the folder is not.

No job folder yet? Set it up first (safe to run again):

```bash
# from .claude/skills/client-workspace/scripts/
python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>"
```

Three rules:

1. **Both steps run inside `Working/Point Wiring/`** — never `Input/`, never
   `Output/`.
2. **The step-1 master price list stays in Working for its whole life.** The user
   approves it there and step 2 writes the MRP into that same file. **Do not
   promote it at approval time** — that would make a script write into `Output/`,
   which breaks the one rule everything else rests on. What was approved is
   already frozen in `master-sheet-proposal.json`.
3. **Promote `point-wiring-calculation.xlsx` after step 2:**
   ```bash
   python promote.py "<abs>/clients/<CLIENT>/<JOB>" point-wiring
   ```
   A revised version is: build again on the same Working files, then promote
   again — it becomes the next R number.

`job.json` is the **pricing answers** file (which pipe, the lumpsum, the vendor
rates, and why each was decided) and is still passed with `--profile`. It is a
**different file** from the job's `workspace.json`, which records where things
live and what was sent. They sit side by side on purpose; do not merge them.

`Point Wiring/Inputs/` remains the user's own folder — read, never write. The
price book `pricing/point-wiring-master.xlsx` is shared and stays where it is.

Jobs made before 2026-08-07 stay exactly where they are — `Point Wiring/jobs/`,
`cables/Categorized/`, `panels/jobs/`, `tenders/priced/`. Do not migrate them;
several are reference files the accuracy checks point straight at, and one was
still being worked on.

## Commands

```bash
# from .claude/skills/point-wiring-calculation/scripts/
python pointlib.py                                  # self-test, 193 checks
python pointcalc.py                                 # golden anchors, 104 checks
python partpicker.py "<point-wiring-master.xlsx>"   # golden parts, 32 checks
python housevocab.py                                # master-list layout, 14 checks

# STEP 1 -- the MASTER PRICE LIST workbook, for the user's go-ahead. No rates.
# --xlsx is the deliverable, not an extra: it is what the user opens and approves,
# AND the file step 2 writes the MRP back into. Its path is recorded in the JSON.
python propose_master_sheet.py "<boq.xlsx>" --book "<point-wiring-master.xlsx>" \
    --xlsx "<Point Wiring/jobs/<JOB>/<JOB> - MASTER PRICE LIST.xlsx>" \
    --out "<Point Wiring/jobs/<JOB>/master-sheet-proposal.json>" \
    [--tab WORKING] [--conduit-od 25] [--profile "<job.json>"] \
    [--report "<proposal.md>"]

# *** the user reviews the list and gives the go-ahead ***

# STEP 2 -- rates attached to the approved parts, then the calculation.
# Fills the MRP column ON THE STEP-1 WORKBOOK and adds WORKING to it; --out is
# used only when the proposal names no workbook (an older proposal).
python build_point_calc.py "<boq.xlsx>" --approved "<master-sheet-proposal.json>" \
    --tab WORKING \
    --out "<Point Wiring/jobs/<JOB>/point-wiring-calculation.xlsx>" \
    [--profile "<job.json>"] [--report "<report.md>"]

# dry run -- writes nothing. Takes any of the three rate sources.
python detect_point_items.py "<boq.xlsx>" --approved "<proposal.json>" [--verbose]
python detect_point_items.py "<boq.xlsx>" --book "<point-wiring-master.xlsx>"

# the two non-default rate sources
python build_point_calc.py "<boq.xlsx>" --master "<MasterPricingSheet.xlsx>" ...
python build_point_calc.py "<boq.xlsx>" --book "<book>" --unapproved ...  # preview only

# what does a MasterPricingSheet resolve to?
python mastersheet.py "<MasterPricingSheet.xlsx>" --book "<point-wiring-master.xlsx>"

# keep it current, and add what it is missing
python refresh_master_sheet.py "<MasterPricingSheet.xlsx>" "<point-wiring-master.xlsx>" \
    [--out "<refreshed.xlsx>"]

# gate 3 -- compare the engine against the team's own sheet. Reads the rates off
# the reference's own master tab, so it can never score new code against a
# superseded revision's figures. rev02 is the reference; rev01 still passes.
python validate_point_calc.py "<Calculation sheet for point wiring_rev02.xlsx>"

# the FORMAT gate -- does our WORKING tab match the raw sheet's format?
python check_point_style.py "<generated.xlsx>" "<their raw sheet.xlsx>"
```

## The eight steps

1-2 wire · 3 conduit · 4 fittings · 5 sundries · 6 total without switches ·
7 switches · 8 total with switches. Cell by cell in
`references/calculation-rules.md`; the kit per point type in
`references/point-types.md`.

## Verification — six gates, all passing

1. `pwlib.py` **136/136**, `pointlib.py` **193/193**, `pointcalc.py` **104/104**,
   `housevocab.py` **14/14**
2. golden anchors — the team's five rows reproduced from their own rate inputs
3. `partpicker.py` **32/32** golden parts; `validate_point_calc.py` — **50 exact,
   34 explained, 0 unexplained**
4. **the format gate — `check_point_style.py` 347/347 properties** against
   **rev02**, with 7 declared deviations (it was measured against the older PPMH
   sheet until 2026-08-03; rev02 differs in 18 properties)
5. re-run idempotence — **2,056 cells, 0 differ**
6. **the approval gate does not move a single number** (added 2026-08-03): the same
   job built `--unapproved` and `--approved` differs in **19 of 1,612 cells, all of
   them provenance text** on tab 1 (the `approved <code> --` prefix on Basis, and
   the source line). Nothing in the WORKING tab, and no rate, changes. Plus: the
   build refuses with no rate source; an approved code that differs from today's
   pick is **used** and reported as drift (`PRBN 25` at ₹15, not `PRBL 25` at
   ₹23.25); and a role dropped from the approval turns its rows REVIEW with a named
   problem rather than leaving a blank cell.

Other categories unaffected: `termlib` 58/58, `glandlib` 99/99, `luglib` 75/75,
`earthlib` 91/91, `panellib` all pass, termination anchors 15/15.

## The output format is the raw sheet's, and that is CHECKED

User, 2026-07-30: *"when you do the entire posting, you have to maintain the format
of the raw sheet."* So `pointfmt.py` holds nothing invented — every width, row
height, font, fill, border weight and number format was read off
`Calculation sheet for point wiring_PPMH.xlsx` with openpyxl, and
`check_point_style.py` re-reads that sheet and asserts ours still match. Change
their sheet and the gate changes with it.

- **The five vendor rate blocks go at the TOP of WORKING, at G / O / W / AC / AI**,
  and the data rows read them in-sheet (`=$Q$3`, `=$I$7`) — the team's own idiom.
  Each block MRP is itself `='MASTER PRICE LIST'!$F$n`, so tab 1 stays the one
  place a rate is written and the block is a live view of it. Two levels of link,
  keys not positions.
- **NO FREEZE PANES, on any tab** (user, 2026-08-03: *"don't worry about freezing…
  just give me the output without doing any freezing"*). It was reproduced because
  it was measured off their sheet — a stated preference beats a measurement. Cleared
  at write time **and** in `fill_master_list_mrp()`, since the sheet step 2 re-opens
  is the one holding the user's typed vendor rates and must not be regenerated just
  to restyle it. Dropped from `check_point_style` and declared as a deviation.
- **The grid starts at ROW 1** (user, 2026-08-03: *"why have you kept so much blank
  spacing at the top? Remove that."*). It began at 16 because their sheet keeps rows
  1-15 for the five vendor rate blocks — but those were removed when tab 1 became the
  one place a rate is written, so 15 rows were reserving space for something that no
  longer exists. `first_free_row` still shifts the grid for a caller that does put a
  block above it, and **shifts by zero when there is none** — applying the old formula
  unconditionally put two of the blank rows straight back. The format gate compares
  the freeze pane **relative to the first data row**, not as an address: their `A21`
  and our `A6` are the same freeze, and an absolute compare fails a correct sheet.
- **Data begins on the row DIRECTLY under the header** (19, not 20). Their row 19
  is the "Point wiring" subtitle, styled as a data row. Starting at 20 left a
  blank row their sheet does not have — the format gate caught it.
- **The medium borders are measured, not derived.** "Medium on both edges of every
  section" is the obvious rule, looks right, and disagrees with their sheet in 15
  places: they set medium on only ONE side of most dividers, the lumpsum column Y
  has none at all, and the switch group AE..AS is bounded by AD's own box rather
  than its own edges. `_MED_LEFT` / `_MED_RIGHT` are literal measured sets.
- **Their banners use `centerContinuous`, not merged cells.** Reproducing that
  keeps the grid merge-free, which is what lets a row be re-read column by column.
  Their four empty `C14:S14`-style merges are stale leftovers and are not copied.
- **Row height is 27.6, or 41.4 where the description contains a newline.** It is
  a measurable rule, not a constant.
- **Row 17's band labels are rebuilt from what the job prices.** Their PPMH band
  reads "25 MM LMS CONDUIT" over data that reads the **MMS** rate — a stale label
  is exactly how that goes unnoticed. Ours says what was actually priced.
- **A label must not misdescribe its arithmetic.** Under MARGIN ALWAYS, R/W/AR and
  the blocks' third column are margins, so they read "Sell margin"/"SELL" where
  the team's sheet still says "Sell disc."/"DISC.". All seven such deviations are
  declared in `check_point_style.DEVIATIONS` and printed by the gate — a deviation
  nobody sees is a deviation nobody agreed to.
- **`AN` is the grid's flex slot.** rev01 heads it `6A Bell push MRP`, PPMH heads
  it `RJ-45/11`. `an_label()` heads it after whatever the job put there.
- **A gate that compared nothing must not report PASS.** `validate_point_calc.py`
  carries rev01's line numbers; pointed at a sheet keyed `H.1.1` every line was
  "not found", nothing was compared, and `unexplained == 0` printed **PASS**. Zero
  comparisons is a wrong reference, not agreement.

## Conventions & gotchas

- **A LINE THAT NAMES NOTHING IS A QUESTION, NOT A DEFAULT** (user, 2026-08-03:
  *"if the line doesn't say which pipe, ideally you should first ask the user which
  pipe to consider"*). The standing case is the pipe. Test 2's main line reads
  *"cable wiring … on cable tray"* and names none; the old rule quietly used the
  house PVC grade at 75%, which put a **12th item, `25mm conduit (LMS)`, on the
  master price list** — and rev02's own calculation references LMS **nowhere**,
  putting that same line on **MS at ₹106**. So the guess did not add a spare row,
  it would have priced the run against the wrong pipe at a third of the rate. A
  confidence score does not save this: 75% still produces a number, and a number
  gets quoted. `parse_conduit` returns `PL.ASK`, `Spec.pipe_role` is then `None`
  so nothing reaches the item list, and the row is REVIEW carrying the question.
- **An answer is an input, not a reading.** `conduit_grade` is applied in
  `walk_specs`, never inside `build_spec`, so the spec still records that the line
  itself named no pipe. Fold the answer into the parse and the sheet can no longer
  tell what the client wrote from what we were told.
- **The step-1 deliverable is a WORKBOOK, and its layout is stored, not re-read.**
  `housevocab.py` holds the team's own Category / Sub-category / Description per
  role — measured once off rev02's master tab, including its double spaces
  (`"1m  plate"`) — plus their block order and header row. A role it does not
  carry still gets a row, described in our words and **flagged as ours**: leaving a
  needed item off the list is far worse than naming it plainly.
- **ONE FILE, ONE LIST — step 2 writes the MRP into STEP 1's OWN sheet** (user,
  2026-08-03: *"this will create a lot of confusion. You have to write MRP in the
  same sheet that you have generated from step one"*). Step 2 used to build a second
  master tab, in a second workbook, in a different column order — so the file the
  user approved kept showing a blank MRP no matter how many times step 2 ran, which
  reads as *unpriced*. `propose_master_sheet.py` records its `--xlsx` path in the
  proposal JSON; `build_point_calc.step1_workbook()` finds it and
  `pointfmt.fill_master_list_mrp()` fills column E in place, then `WORKING` is added
  to that same workbook (replaced, never appended, on a re-run). **The row for a
  role is found by its DESCRIPTION, not by position** — the sheet is a deliverable
  the user may have re-ordered, and a positional write puts a wire rate on a conduit
  row in silence. A role whose row is not found raises; a rate that lands nowhere is
  the one failure this step exists to prevent. A missing rate leaves the cell
  **blank, never 0**.
- **EACH LEG STANDS ON ITS OWN.** The switch block tested `not row.problems`, so a
  missing **conduit** or **fitting** rate blanked AE..AS on a row whose box, plate
  and switch were all priced at 100% — the conduit leg failing the switch leg, which
  has nothing to do with it. Only a problem in the switch kit stops the switch block
  now; AT/AU still guard on their own keys, so a genuinely incomplete row stays
  incomplete there. Same rule the gland skill settled: a lug is priced independently
  of the gland, neither leg may fail the other.
- **A VENDOR QUOTE ARRIVES AS A TYPED CELL, and must be read back.** The step-1
  sheet's blank MRPs are the one place the workbook is an INPUT — the user fills
  them when the quotes land. `FMT.read_master_list_mrp()` reads them before the rate
  table is built, and only for roles the approval marks `Vendor Inquiry`: a
  Pricelist row's MRP is our own output, and reading that back would let an edited
  cell override the price book (the re-run feedback loop the panel MODEL column
  documents). Correspondingly `fill_master_list_mrp()` **never blanks a typed
  figure** — a re-run that clears the vendor cells destroys the quote silently, and
  the row simply reverts to REVIEW as though it was never filled.
- **An ANSWERED question must re-score the row.** `parse_conduit` scores an unnamed
  pipe 0, which floors the row — right while the question is open. Applying the
  answer without re-scoring left the main line at **0% REVIEW with the pipe
  settled**, so the answer looked ignored. `Spec.answer_pipe()` replaces that leg's
  score with **100** (a stated job input is a fact — "do not score a stated fact as
  a guess") and re-runs `_score()`.
- **Nothing is priced before the item list is approved** (user, 2026-08-03), and the
  build enforces it by refusing rather than by documentation. Three rate sources,
  one default: `--approved` (the signed-off list), `--master` (the team's own
  sheet), `--unapproved` (a preview, never a deliverable). With none of the three it
  stops. **Do not add a fallback that picks parts when the approval is absent** —
  the whole value of the step is that an unreviewed pick cannot reach a quote.
- **An approval is binding, and disagreement is DRIFT, not a correction.** The
  approved code is what gets priced even when `partpicker` would now choose
  differently; the difference is reported so the user can re-propose. Silently
  applying today's pick would let a part change after sign-off with nobody seeing it.
- **A role the approval does not cover is REVIEW, never a blank.** An approval built
  against an earlier BOQ leaves the new roles unpriced, and an unpriced role is an
  empty cell — which reads as *free*, not as *missing*. `PP.missing_roles()` names
  each one. Same trap as the blank labour cell and the gland `Net Rate`.
- **A vendor item is decided, not open.** It has no `rec` and never will — no price
  list exists for it — but its rate is supplied per job. Testing `rec is None` alone
  marks every vendor line as needing a decision and buries the items that genuinely
  do; `Pick.needs_decision` is the test.
- **`walk_specs()` is THE walk, and there is exactly one.** The proposal, the dry run
  and the build all read the BOQ through it. Two copies drifted once and collected a
  role for a wire family the pricing pass never asked for — proposed, approved, and
  then silently unused.
- **EVERY priced role must land in an AE..AN column.** `AO` is written
  `=SUM(AE:AN)`, so a role with no column is added to the *computed* total and
  silently dropped by the *sheet's* — the report says one number and the workbook
  shows another. RJ-45/11 had no column: a ₹907 outlet vanished into a
  box-plus-plate total. `pointcalc.check_columns()` is the guard.
- **`I` must equal the formula written beside it.** It was computed
  `D x conductor count` and written `=D+F+H`; the two agree only on the usual
  three conductors. Computed is now `D+F+H` too, and a line stating a different
  count says so on the row.
- **The earth conductor is priced at its OWN size.** `2.5X2C + 1.5X1C` is 2.5
  phase, 2.5 neutral, **1.5 earth** — which is why their grid has a separate earth
  column. `Spec.earth_role` carries it; left None it follows the phase size.
- **`collect_roles` must collect the EARTH role too, and a missing earth rate must
  not fall back to the phase** (both fixed 2026-08-03, on Test 1). It gathered
  `wire_role` only, so `2 Wire x 2.5 sqmm with 1.5 mm earth wire` proposed no 1.5
  item — and `price_row` then read `table.get(earth_role)`, got nothing, and quietly
  used the **phase** rate: a 1.5 earth priced at ₹76.08 instead of ₹48.06, on 3,750
  RM, with the row still reading 90% and the report still saying "earth priced at
  its own 1.5 sq.mm". This is the drift the one-walk rule exists to stop, running in
  the other direction — a role that gets **priced** and never **proposed**. `_rate`
  now records the reason and the wire block stays blank, so it is REVIEW rather than
  a wrong number nobody can see.
- **The same sub-mains run is written two ways.** PPMH writes `2.5X2C + 1.5X1C`,
  Vadodara writes *"2 nos. of 1.5 sq mm wires and 1 no. of 1.0 sq mm"* — count
  first, size second, the reverse of the compact form. Reading only the compact
  form left four real lines N/A while their twins priced fine.
- **A route that names a switch board is still a RUN.** `(DB TO SWITCH BOARD)` is
  where the sub-mains goes, not what it is. Two *counted* conductor groups is
  cable-schedule language — no board line is written that way — so the run wins
  over the board wording. Only over the board types: a real point line states one
  group.
- **A scope paragraph contains the same conductor phrasing.** Vadodara's is **959
  characters** and enumerates conduits, bends, tees, junction boxes, switches,
  sockets, cover plates, metal boxes, holders and ceiling roses; read as an item it
  priced a sub-mains run that is not in the BOQ. `looks_like_scope()` tells them
  apart **structurally** — a scope note names three or more device families —
  with length only as a backstop. Both precedents are in CLAUDE.md: the earthing
  skill caps heading length, the gland skill warns a cap alone is fragile.
- **MARGIN ALWAYS** (user, 2026-07-30). Every sell rate is `purchase + purchase x
  margin`; `purchase` is `MRP - MRP x purchase_disc`. There is no sell-side discount
  anywhere. Their own sheets used both models across projects and disagreed with each
  other, so the team settled it.
- **Some items have NO price list -- those are a VENDOR INQUIRY.** Finolex wire is the
  standing example. The rate arrives in the job profile's `vendor_rates`, is marked
  `Vendor Inquiry` on the master price list, and is never treated as a list price. No
  list and no supplied rate -> REVIEW saying *raise a vendor inquiry*.
- **A board may have no run at all**, and a **material line** may have no board:
  `25mm pipe` is conduit by the metre (1 saddle + 1 one-way JB), `RJ-45` is an outlet
  in a 1M plate and box, `computer board` is the house 2-switch + 3-socket recipe.
- **The team writes lines in shorthand** -- `16A sw soc`, `swicth`, `separate`.
  `expand()` writes them out BEFORE classification.
- **`separate` means two boards**, each sized on its own -- not one combined plate.
- **A bare conductor spec is a sub-mains run.** `2.5X2C + 1.5X1C` has no point
  wording at all, and **the earth can be a smaller size than phase and neutral**.
- **Never write a regex through a shell heredoc.** A word-boundary escape became a
  literal backspace byte (0x08) here and the RJ-45 lookup silently matched nothing --
  the exact trap CLAUDE.md documents for the panel skill. Use the Edit tool, or write
  the test without escapes at all (`DATA_ROLES` is a plain token match for that reason).
- **`AO = SUM(AE:AN)`, never a hand-typed subset.** The team's newer workbook types
  `=AE+AI+AG`, which is right only for a plain light point — on a fan point it drops
  the 3M plate and the regulator, **₹1,612, 83% of that point's switch cost**.
- **The length is the UPPER bound of a stated range** (25-30 → 30). It is not a house
  constant: with nothing stated the SOP default is 6 m primary / 3 m secondary.
- **Carry the FIRST primary point forward, not the last.** A switchboard line with no
  length of its own is 2 × the primary, and the house standard items inherit it.
  Using the most recent primary makes L-6 2 × 16 = 32 instead of 60.
- **Labour is left blank and the totals are wired to it** —
  `AD = IF(AC="","",AC+AA)`. Guarded, so an un-costed row reads blank, not ₹0.
  **But a STATED labour figure must reach the sheet** (fixed 2026-08-03): the
  profile's `labour` map and `price_row` both handled it and the writer dropped it,
  so a job that gave its per-point labour still got an empty AC and a blank grand
  total. Blank until typed *or stated*; the cell keeps its yellow input fill and AD
  stays the guarded formula either way.
- **The lumpsum is banded**: under 10 m → ₹10, 10 m and over → ₹15.
- **Metal conduit is substituted, never priced.** No price list exists for MS or GI;
  PVC is quoted with the substitution named on the row and confidence dropped to 75%.
- **The description is the base for the wire family.** `FRLS` in the text → the FR-LSH
  rows. The team's L-6 uses the plain FR rate (₹112.78) where FRLS is ₹117.25.
- **The plate and box are sized by the MODULE COUNT, never hardcoded.** Switch 1,
  socket 2, fan regulator 2; snap UP to a size Legrand makes (1/2/3/4/6/8/12). A
  7-module board takes an 8M plate. Verified 7 rows for 7 against the Vadodara sheet.
- **The column a part sits in is not evidence.** The team puts the 3M box in the
  column headed `1M metal box MRP`. Read the PART referenced, never the column name.
- **1-way is the default switch; 2-way only when the line clearly says so** (user,
  2026-07-30). Read the WHOLE cell — L-3/L-4/L-5 carry the note
  `- 2 way switch to be consider` after the point length, and it is cut off in the
  displayed cell. It counts: the description governs, notes included.
- **"Two Way" means TWO switches** — the board ×2 and the run ×2 (Vadodara 22-c is
  12 m against a 6 m primary). A two-way point is switched from both ends.
- **A secondary point is not switched** — unless its own line names a switch.
  Vadodara 22-b is empty; the earlier L-5 says "2 way switch to be consider" and gets
  one. The description governs, per line, never per type.
- **A bell push IS the switch** — no 6A switch beside it.
- **Ratings round UP to the part that exists.** Legrand makes no 5A and no 15A:
  "5A switch" → the 6A part, "15A switch" / "5/15A socket" → the 16A parts.
- **A board can have no run at all.** Vadodara 22-e, 22-f and 27 leave wire, conduit
  and fittings empty — they are boards, not runs. Price the switch block alone; a
  missing length there is the right answer, not a failure.
- **A multi-gang pattern must name a socket or a switch.** The mains/sub-mains lines
  are worded identically ("2 nos. of 1.5 sq mm wires and 1 no. of 1.0 sq mm") and are
  cable runs. Without that guard all four land on the switch path.
- **`_GANG_RE` must not stop at a comma** — the rating carries one ("2 nos. of **5A,
  6 pin** sockets"), so a comma terminator reads the device as "5A" and finds nothing.
- **A bare "Point wiring" is a section heading, not an item.** With no wire size and
  no length it is the subtitle above the block. Same trap the earthing skill documents.
- **Take the header row that pairs `DESCRIPTION` with a line-number label.** The
  vendor rate blocks at the top of a WORKING tab each carry their own ` DESCRIPTION`
  header, so the first hit is a price block and every line comes back N/A.
- **`Make` is written once per block and inherited down — and RESET on a category
  change.** Without the reset, LEGRAND leaks into the vendor-inquiry block below it.
- **Never dedup the MasterPricingSheet on the role.** One row can fill two roles
  (`1/2m metalbox` is BOX_1M and BOX_2M), and the ₹40 vendor placeholders sit *above*
  the real Precision prices — role-dedup silently reverted saddle, bend, coupler and
  JB to ₹40. Dedup on the source row and let `load()` apply `_wins()`.
- **A missing rate is REVIEW and blank, never zero.**
- **`Point Wiring/Inputs/` is the user's own folder — read, never write.** Output goes
  to `Point Wiring/jobs/<JOB>/`.
- **`pwlib.py` is a verbatim copy** from `point-wiring-price-ingest/scripts/`. Keep
  the two identical.
- **`PW.norm_num` is a KEY normalizer and returns a string.** Use `mastersheet.money`
  for rates, or every MRP silently becomes text.

## Typed quantities kept as typed (reported, never silently changed)

- **L-6 carries 20 bends** where `floor(60/5)` gives 12 — the coupler count pasted
  twice. Worth ₹320.
- **Fan / bell / exhaust carry a fixed kit** (1 JB / 9 saddles / 5 bends / 3 couplers)
  with 30 m of wire, matching no length under the rule. They are house standard items
  marked *"not in boq"*, so their list is a recipe.
- **`AA25` carries a hardcoded `+100`** on the fan point only. No basis stated.

## Open with the team

- **`PRCB 251L` is not a real code** — the only 25 mm 1-way box is `PRCB 251DL`
  (₹46.50). The sheet's own Remark already flags it.
- **The SOP's 25A DP switch does not exist in Legrand's Myrius range.** The team's own
  block prices a **20A DP** (`679214`, ₹838). Proposed as that, marked CONFIRM.
- **FR vs FR-LSH** — inherited from the price book, decides the wire rate.
