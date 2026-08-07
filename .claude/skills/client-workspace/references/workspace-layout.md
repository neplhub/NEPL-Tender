# The client workspace, in full

Adopted 2026-08-07. One folder per client job, three folders inside it, the same
every time.

## Why the three folders

- **`Input/`** — what we were given. It is evidence: if a quote is ever queried,
  this is what the client actually sent. Nothing writes here, so nothing can
  quietly change what we were asked for.
- **`Working/`** — where the calculations run, and re-run. Files here get
  overwritten constantly, and that is fine. Their automatic `_backups/` folders
  live here too.
- **`Output/`** — what we sent. Frozen, one file per version, never edited.

The line between Working and Output is **who authored the bytes, not who edits
them**. A file we generated for a human to check (a feeder schedule, an item list
awaiting approval) is still ours, so it lives in Working — even though a person
opens it and types in it.

## A worked example

Client ADANI, one tender, touching all five kinds of pricing.

```
clients/ADANI/Adani Hyderabad R3/
  workspace.json

  Input/
    BOQ for Electrical & ELV work_25.07.2026_R3.xlsx
    C01-PP-111_SLD.pdf
    WhatsApp Image 2026-08-05 at 2.07.40 PM.jpeg
    enquiry-notes.md
    Vendor Quotes/
      MS conduit rate - Shreeji Traders 06-08-2026.pdf

  Working/
    Categorization/
      BOQ..._R3_CATEGORIZED.xlsx
      _backups/
    Cables/
      BOQ..._R3_PRICED.xlsx                 <- price_tender.py writes both
      BOQ..._R3_pricing_report.md              of these here
    Termination/
      BOQ..._R3_CATEGORIZED.xlsx            <- its OWN copy, edited in place
      gland-pricing-report.md
      _backups/
    Earthing/
      BOQ..._R3_CATEGORIZED.xlsx            <- its OWN copy, edited in place
      earthing-pricing-report.md
      _backups/
    Panels/
      feeder-schedule.json                  <- we write it, a human checks it
      DS-COSTING_ADANI-HYD.xlsx             <- no version number in Working
      build-report.md
      _backups/
    Point Wiring/
      job.json                              <- the pricing answers (--profile)
      ADANI-HYD - MASTER PRICE LIST.xlsx    <- step 1 writes it, the user
                                               approves it, step 2 fills the
                                               MRP into it. Stays here.
      master-sheet-proposal.json            <- what was approved, frozen
      proposal.md
      point-wiring-calculation.xlsx
      report.md

  Output/
    DO-NOT-EDIT.md
    Categorization/  CATEGORIZED_ADANI-HYD_R0.xlsx      + .md
    Cables/          CABLE-PRICING_ADANI-HYD_R0.xlsx    + .md
    Termination/     GLAND-PRICING_ADANI-HYD_R0.xlsx    + .md
                     GLAND-PRICING_ADANI-HYD_R1.xlsx    + .md
    Earthing/        EARTHING_ADANI-HYD_R0.xlsx         + .md
    Panels/          DS-COSTING_ADANI-HYD_R0.xlsx       + .md
    Point Wiring/    POINT-WIRING_ADANI-HYD_R0.xlsx     + .md
```

## Each kind of work gets its own copy of the BOQ

Termination and earthing both add columns to the *same* categorized sheet, and
each rewrites its own block on every run. Giving each its own copy in its own
Working folder costs two file copies and buys three things:

1. Re-running the categorization step can no longer wipe out the gland columns.
   `termination-boq-pricing` warns about that today ("run categorization FIRST,
   glands SECOND"); the layout closes it instead of the running order.
2. Each kind of work gets its own independent version line in Output.
3. Each gets its own `_backups/`, so a restore cannot pull back another
   category's state.

## Naming in Output

```
<KIND>_<SHORT JOB NAME>_R<n>.xlsx      and the report:  ..._R<n>.md
```

| kind of work | token |
|---|---|
| Categorization | `CATEGORIZED` |
| Cables | `CABLE-PRICING` |
| Termination | `GLAND-PRICING` |
| Earthing | `EARTHING` |
| Panels | `DS-COSTING` (the team's own word, kept) |
| Point Wiring | `POINT-WIRING` |

- **R0 is the first one sent.** Numbers only go up, are never reused, never
  deleted.
- **The report takes the sheet's exact name.** A report cannot end up attached to
  the wrong version. The panel folders show why this matters: one job has
  `build-report.md`, `build-report-R1.md` and `build-report-R2-GA.md` sitting
  beside three sheets, and working out which goes with which is guesswork.
- **`_PRICED`, `_CATEGORIZED`, `_EARTHING` are Working-side names only.** They say
  what a script did to a file. Output says what was delivered. Do not stack them.
- **The short job name is decided once** by `new_job.py` and stored in
  `workspace.json`. Never derive it fresh per run.

## What Point Wiring does differently, and why

Its step 1 writes a master price list for the user to approve; step 2 writes the
prices back into **that same workbook**. So it stays in `Working/Point Wiring/`
for its whole life. **Do not promote it at approval time** — that would put a
script's write target inside `Output/`, which breaks the one rule everything else
rests on. What was approved is already frozen in `master-sheet-proposal.json`, and
the skill treats those part codes as binding.

Only `point-wiring-calculation.xlsx` gets promoted, after step 2.

Its `job.json` is the **pricing answers** file — which pipe, the lumpsum, the
vendor rates, and why each was decided. It is passed with `--profile` and keeps
its own name. The job's `workspace.json` is a different file doing a different
job; they sit side by side on purpose.

## What is deliberately not in here

- **Price books and price lists.** `pricing/*.xlsx`, `panels/panel-master.xlsx`,
  every `*/price-lists/` and `*/incoming/` folder are shared by every client. The
  four `*-price-ingest` skills touch only those and therefore carry no
  "where this job lives" section — do not add one.
- **Old jobs.** Everything already in `panels/jobs/`, `Point Wiring/jobs/`,
  `cables/Categorized/`, `tenders/priced/` and `tenders/categorized/` stays put.
  See the frozen-folders list in `CLAUDE.md`; accuracy checks in four skills point
  at files in there by name.

## Things that bite

- **A sheet open in Excel copies without error but sends the last saved state.**
  `promote.py` refuses when it finds Excel's `~$` file beside the sheet. Two of
  those existed in this repo on the day this was written.
- **Windows stops at 260 characters** unless long paths are switched on, and the
  longest names are the timestamped backups inside `Working/<kind>/_backups/`.
  `new_job.py` caps the client name at 24 and the job name at 40, and warns when
  the job folder path passes 120.
- **`Working/Panels` and `Working/panels` are the same folder on Windows** but a
  Drive sync would fork them. There is one spelling of each, in
  `workspacelib.CATEGORIES`, and `promote.py` refuses a name that is not in it.
- **`Point Wiring` keeps its space and capitals**, matching the repo's own
  `Point Wiring/` folder. The skill is called `point-wiring-calculation`; the
  folder is not. CLAUDE.md already warns that two folders differing only by a
  space and a hyphen is a trap.
- **Three of the pricing scripts write their report with a plain file open** and
  do not create the folder first, and `build_costing.py` fails outright on a
  report name with no folder in front of it. This is why `new_job.py` creates all
  six Working and Output folders up front, and why report paths should always be
  absolute.
