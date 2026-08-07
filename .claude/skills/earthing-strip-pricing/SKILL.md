---
name: earthing-strip-pricing
description: >-
  Work out the final rate for an earthing strip from its description, against
  the earthing price book (pricing/earthing-master.xlsx). Use whenever the user
  says "calculate the earthing strip rate", "price the earthing strips", "what
  is the rate for 50x6 copper earthing strip", "get the earthing rates", "add
  the earthing columns", or drops a BOQ with earthing strip lines needing rates.
  Also owns the metal rates: "copper is now 1500", "change the GI rate" ->
  rates_update.py, which keeps the old rate as dated history. Runs the team's
  own formula (width x thickness x density factor x rate per kg / 1000) for a
  metre basis, and uses the per-kg rate directly with no formula for a weight
  basis. Refuses electrodes, plates, chambers, flexible earthing wire, cable
  trays, lightning protection and job work by name rather than guessing. Step 2
  after tender-categorize, which routes these rows as Earthing / Earthing Strip
  / Calculation. Separate from the cable, panel and termination systems.
---

# Earthing strip pricing

The **Calculation** half of the `Earthing` category. `tender-categorize` marks
these rows `Earthing / Earthing Strip / Action-3 (Calculation)` and its own
rulebook records the next step as *"Calculation flow (to be built)"*. This is
that flow.

A fourth pricing area, beside cables, panels and termination. Same shape as
those — thin SKILL.md, fat `scripts/`, one Excel book, dated append-only rates,
golden anchors, propose-don't-assert — and **no shared code**. Do not merge it.

## Paths (this project)

| | |
|---|---|
| price book | `pricing/earthing-master.xlsx` |
| the job | **`clients/<CLIENT>/<JOB>/Working/Earthing/`** — see below |
| backups of the price book | `earthing/_backups/` |
| the team's source sheet | `cables/Input Files/Earthing Strip Calculation Method.xlsx` |
| golden BOQ | `tenders/incoming/BOQ of electrical.xlsx` (tabs `10.1 NON-CR ELECTRICAL`, `10.2 CR ELECTRICAL`) |

## Where this job lives

Every new client job lives in one folder, and this skill only ever writes inside
it:

```
clients/<CLIENT>/<TENDER OR JOB>/
  Input/             what the client sent, verbatim. Nothing writes here.
  Working/<kind>/    where this skill runs, and re-runs. `_backups/` lands here.
  Output/<kind>/     what we send. Written by promote.py and by nothing else.
```

This skill's folder is **`Earthing`**.

No job folder yet? Set it up first (safe to run again):

```bash
# from .claude/skills/client-workspace/scripts/
python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>"
```

Three rules:

1. **Run every command below against the copy in `Working/Earthing/`** — never
   `Input/`, never `Output/`. This skill adds its columns in place; that is
   correct, and Working is the only place it may do it.
2. **A file in Working carries no version number.** Version numbers exist only in
   Output.
3. **To send it, promote it — never copy by hand:**
   ```bash
   python promote.py "<abs>/clients/<CLIENT>/<JOB>" earthing
   ```
   It picks the next R number, copies the sheet **and its report** under one name,
   and records it in `workspace.json`. A revised version is: run the calculation
   again on the same Working file, then promote again.

**Start from a copy** of `Working/Categorization/*_CATEGORIZED.xlsx` into
`Working/Earthing/`. `--report` goes into `Working/Earthing/` too — not into the
loose `earthing/` folder, where four reports are currently sitting on their own
with no sheets beside them.

`rates_update.py` and `check_traps.py` are unaffected by any of this: the price
book and the golden BOQ are shared and do not move.

Jobs made before 2026-08-07 stay exactly where they are — `cables/Categorized/`,
`tenders/priced/`, `panels/jobs/`, `Point Wiring/jobs/`. Do not migrate them;
several are reference files the accuracy checks point straight at.

## The sum

```
Final Rate (Rs/Mtr) = (Width X Thickness X Density Factor X Rate Rs/Kg) / 1000
```

The middle of it — `Width x Thickness x Density / 1000` — is **the weight of one
metre**. That is why the second basis needs no arithmetic at all.

| basis | what happens |
|---|---|
| **Mtr** | run the formula. `50 X 6mm Cu @ Rs 1400/kg` → 2.7 Kg/Mtr → **Rs 3,780/Mtr** |
| **Kg** | **no formula.** The per-kg rate *is* the rate; multiply it by the total kilos. |

Which one applies is read from the row's own UOM cell. `--basis KG` overrides
the whole job when the enquiry is known to be by weight.

Two materials: **Copper** (density factor 9) and **GI** (8). **Hot Dip GI is
priced as GI** — same factor, same rate — but the output still prints *Hot Dip
GI* as the line wrote it, with the reason saying it was priced as GI.

## Before you start

1. Excel must be **closed**. Everything is edited in place; a locked file is
   reported and nothing is written.
2. Run `tender-categorize` **first** if the sheet needs it — it rebuilds its own
   tabs and would wipe this block.
3. `python earthlib.py` should read `91/91 passed` and `python earthprice.py`
   `53/53 passed`.

## Procedure

```bash
# from .claude/skills/earthing-strip-pricing/scripts/

# 1. a straight answer -- the common case
python calc_earthing.py "<master>" --desc "50 X 6mm Cu. Earthing Strip" --qty 2600
python calc_earthing.py "<master>" --desc "25 X 3mm HDGI Earthing Strip" --qty 450 --basis KG
python calc_earthing.py "<master>" --desc "..." --rate-per-kg 1500     # what-if, writes nothing
python calc_earthing.py "<master>" --desc "..." --as-of 2026-06-01     # reproduce an old quote

# 2. a rate changed
python rates_update.py "<master>" --list
python rates_update.py "<master>" --material COPPER --rate 1500 --source "team, 30-Jul-2026"
python report_rates.py "<master>"                    # rates, history, method, every change

# 3. a BOQ
python detect_earthing_items.py "<boq.xlsx>" "<master>"          # dry run, writes nothing
python fill_earthing_columns.py "<boq.xlsx>" "<master>" \
    --report "<abs>/earthing/earthing-pricing-report.md"

# gates
python earthlib.py                                               # 1
python calc_earthing.py "<master>" --anchors                     # 2
python check_traps.py "<abs>/tenders/incoming/BOQ of electrical.xlsx" "<master>"   # 3
```

## What it writes

Nine columns, past the last used one: **Earthing Material · Density Factor ·
Rate/Kg · Kg per Mtr · Final Rate · Rate UOM · Amount · Earthing Confidence ·
Earthing Reason**.

**`Final Rate` IS the calculation** — the cell holds `=125*8*8*85/1000`, not the
number 680. That is the team's own idiom: their `Earthing Strip Calculation
Method.xlsx` writes exactly that in its Final Rate column. User, 2026-07-30:
*"I always want you to show the calculation as well… just show the calculation in
the final rate."* So there is **no separate working column** — the cell displays
`680.00` and the formula bar shows the four figures behind it. `Kg per Mtr` is a
formula the same way (`=125*8*8/1000`). Literal numbers, not cell references:
their sheet does it that way, and the point is to see the figures.

A **KG-basis** row has no formula to show — the per-kg rate *is* the rate, so it
stays a plain number and the reason says why.

`Amount` is a live formula, `=IF(ISNUMBER(qty),rate*qty,"")`, over the sheet's
own quantity cell. It shows nothing until there is a real number — this BOQ
writes `U/R` in the quantity column on many lines, and *not quantified yet* must
never look like *free*.

## The rules

- **The material is never guessed.** "50 X 6mm Earthing Strip" with no Copper or
  GI in it is REVIEW. The two are ~16x apart in rate.
- **A line must call itself a strip, a flat or a bus.** Dimensions near the word
  "earthing" are not enough — see the traps below.
- **Everything here is the material rate**, ex-GST. Laying, welding, supports,
  painting, chambers and testing are not in it, and the block says so **once**,
  in a note under it (not on every row -- see the Reason rule below). The
  team's BOQ lines read *"Supply and laying"*.
- **No discount is stored, ever** — the same standing instruction as termination.
  The rate/kg *is* the negotiated metal rate; there is nothing to discount.

## Confidence

| | |
|---|---|
| 100% | size and material read cleanly, a size the team stocks, live rate |
| 90% | a size not on the standard list — arithmetic exact, worth a glance |
| 75% | no UOM on the row (metre assumed), or priced at a superseded rate (`--as-of`) |
| 60% | `CONFIRM:` — a covering this rate does not buy: tinned copper, PVC sleeving |
| REVIEW | earthing material this cannot price: an assembly, a panel busbar, no material named |
| N/A | not an earthing strip. The reason always names what it actually is. |

## Verification — four gates

1. `python earthlib.py` — **91/91**; `python earthprice.py` — **53/53**.
2. **Golden anchors** — all four rows of the team's calculation sheet re-derived
   from their descriptions alone: `3,780 · 51 · 3,024 · 680`, weights
   `2.7 · 0.6 · 2.16 · 8.0`. Pinned to `--as-of 2026-07-27` so a later rate
   change cannot turn the gate red for the wrong reason.
3. `check_traps.py` — **16/16** rows of the real BOQ land where they should.
4. **Re-run idempotence** — block stays at the same column, exactly one copy,
   every cell to its left byte-identical.

## The traps (all real, all from the team's own BOQ)

Anything that looked for two numbers near "earthing" would price these wrongly.

- **`300 x 100mm Size for TUM Earthing`** — CR sheet, 270 metres. A **ladder
  cable tray**. Refused on its own wording (no strip noun) *and* on its section.
- **`Base for air copper rod … for fixing with flat 25 x 3 mm`** — an
  air-terminal base; the `25 x 3` belongs to something else mentioned in passing.
- **`CU Flat 25x4 mm …`** ×3 — lightning protection, a different category.
- **`Earth Busbar System (EBS), 50X 6 mm Coper, Length : 600mm with CRCA Box`** —
  205 pieces. Real copper, but a fixed length in an enclosure → REVIEW.
  (Printed `Coper`, and written `50X 6`. Both handled.)
- **`1C x 70Sq.mm Cu flexible wire (Green)`** — priced from the cable lists.
- **`earthed grade`** in the cable book means an HT cable grade. Unrelated.

## Conventions & gotchas

- **The Reason cell is blank at 100% and one short line below it** (user,
  2026-07-30: *"for all where you are mentioning 100%, don't give me the
  reason."*). It answers exactly one question -- *why is this not 100%* -- and
  says nothing when there is nothing to answer; the arithmetic is already in the
  Density Factor / Rate/Kg / Kg per Mtr columns beside it. `brief_reason()`
  renders it from the verdict's `_whys` only; the full pointer list stays on
  `basis` and goes to the markdown report, where length is free. The
  material-only caveat is a **standing condition, not a per-row why** -- written
  once under the block, inside our own columns so the clear step still removes it
  on a re-run. Same rule the gland skill follows.
- **A non-stock size at 90% is correct output, not a defect** (user confirmed
  75 x 8 and 32 x 6 GI, 2026-07-30). The formula needs only W, T and density, so
  the arithmetic is as sound as at a stock size; the flag raises a *procurement*
  question. Do not add sizes to `standard_sizes_mm` to reach 100% -- only the
  team may extend that list, and only because they stock the size.
- **Divide by 1000 LAST**, as the team's own formula does. Computing
  `kg_per_metre * rate` instead gives `3780.0000000000005` — same maths, a
  visibly different number on the sheet.
- **A section heading is short.** The Earthing section of this BOQ opens with a
  three-paragraph scope note that names excavation, welding *and* "cable tray
  earthing". Carried down as context it refused every real strip in the section
  and hid the EBS rows entirely. `MAX_HEADING_LEN` (120 chars) is what stops it;
  a scope paragraph mentions everything and therefore settles nothing.
- **A section settles only two things**: whether the block is a tray, or
  lightning protection. Everything else must come from the line itself.
- **Dimensions with no earthing wording are N/A, not REVIEW.** A tray size or a
  light fitting that happens to carry `900 x 50mm` is simply another item —
  flagging it was noise that buried the real findings.
- **`W x T` is commutative**, so which number is width cannot change the rate.
  Normalised to larger x smaller for display only, and the reason says so.
- **A BOQ section pasted out of a bigger tender may have NO header row.** The
  Rayzon extract opens straight into `12.3 | EARTHING STRIPs/WIREs:` and then
  lists 14 items with a bare `Mtr.` and a number, blank rows between each. All 14
  are perfectly readable and the whole tab was skipped on one line for want of
  the word DESCRIPTION. `_infer_header()` recovers the layout **structurally** —
  which column holds prose, which holds unit tokens, which holds numbers — and it
  must clear a bar (prose AND a unit-or-quantity column, a unit column being a
  *majority* of its own cells) or the tab is still skipped. Guessing a layout
  prices the wrong cells in silence, which is worse than reporting nothing.
- **Find OUR columns before inferring anything.** On a re-run, `Earthing Reason`
  is the longest prose on the sheet and `Rate UOM` reads `Rs/Mtr` — the two best
  decoys for the client's description and unit columns. That is the re-run
  feedback loop with the columns swapped, and it would price the sheet off its own
  previous output. `_ours_columns()` runs first and excludes them.
- **`row` and `walk_from` are different jobs.** With no header row, our block's
  headers go on sheet row 1 (its columns past the client's last are empty) while
  the walk still starts at row 0, so that row's own text is read as section
  context. Collapsing the two either loses the section title or writes at row 0.
- **A covering is not in this rate.** Tinning was the first; **PVC sleeving** is
  the same kind of thing (`25 x 6 mm GI strip with PVC sleeves`) — extra material
  *and* an extra operation on a rate that buys bare metal by weight. 60% CONFIRM,
  and the reason **names what it actually found**: "tinning" on a line that said
  PVC is the wrong-but-safe kind of reason this skill forbids.
- **Take the FIRST occurrence of a repeated header, never the last.** These
  working sheets repeat column names — `U1-PP-Gland-Lot-1_CATEGORIZED.xlsx`
  carries two `Qty` and three `Rate` columns. A plain dict comprehension keeps
  the last, which pointed `qty` at an empty gland column, made every row look
  like a heading with no quantity, and walked **zero rows** without complaining.
  The gland skill documents the same trap for its `Rate` columns.
- **Count every line read, before deciding what to display.** Counting inside
  the display loop reported "0 not an earthing strip" for a tab where 31 lines
  had been read and refused — a silent zero that reads as *nothing here* rather
  than *nothing of ours here*.
- **A refusal reason must be true, not merely safe.** `SQ.MM` gets its own
  `CABLE_SPEC` rule instead of riding on `FLEX_WIRE`, because calling a gland
  line "flexible earthing wire" is its own kind of wrong even though both are
  correctly refused.
- **Never read the answer out of our own columns.** `find_header` records the
  columns this skill wrote and excludes them from everything the rules read —
  otherwise a re-run confirms its own previous answer forever. Same trap the
  gland and panel skills document.
- **The block is overwritten in place** on a re-run, found by
  `Earthing Material`. Do not turn that into an append.
- **Headers are prefixed `Earthing …`** on purpose. A client sheet may already
  have a `Material` column, and the gland block claims a bare `Reason` — on a
  tender carrying both, unprefixed headers would let the two blocks clear each
  other.
- **Values for reading, formulas for writing.** The writer loads the workbook
  twice; saving a `data_only=True` workbook would wipe every formula already in
  the client's file.
- **Density factors 9 and 8 are the team's rounded figures** (true 8.96 / 7.85).
  Recorded and used as they use them — never quietly "corrected".
- **`rates_update.py` is the only thing that may write a rate.** It refuses a
  figure outside 5–20000 Rs/kg, and one more than 5x from the rate in force
  unless `--force` — a typo like `85` → `8500` is the likeliest real mistake.
- **No wastage or cutting allowance** is applied. The team's sheet has none.

## What this does NOT do (report it, never assume silence = zero)

- **Aluminium.** Two materials only. Panel aluminium earthing busbars are
  `panel-ga-build`'s job. Adding a third material is one row in `materials` plus
  a rate — ask for the rate, never invent it.
- **Round conductor / SWG earthing wire.** `W x T` is the wrong area for a round
  bar. REVIEW, never a swap — it is earthing conductor the team must quote, so
  filed under N/A it would be lost among the green FRLS wire that genuinely is
  the cable list's. Real since 2026-08-07: `Earting-Strip-Calculation.xlsx`
  carries `8 SWG GI wire` and `8 SWG Cu wire`. **`GI wire` is not flexible
  wire** — it is solid galvanised round wire, so the old `FLEX_WIRE` reason
  ("priced from the cable price list") was untrue on both counts. `SWG` alone
  is NOT the trigger: every other `SWG` here is sheet-metal gauge (`16 SWG CRCA
  sheet`), so `ROUND_CONDUCTOR` requires a conductor word beside it, and the
  self-test pins the false positive as well as the true ones.
- **Electrodes, plates, chambers, pits, exothermic welding, EJBs, clamps.**
  Named and refused; they are Vendor Quotation or Job Work on the tender master.
- **The EBS assemblies.** 205 pieces of 50x6 copper at a fixed 600mm in a CRCA
  box. The copper is calculable, the box is not — flagged for the team.
- **Two gaps in the tender category master**, reported and not touched (that
  sheet is the team's): the keyword `copper flat` does not match
  `50x6 mm Copper earth flat` (the word *earth* sits between), `CU Flat` is not
  listed at all, and `exothermic` appears twice at the same priority pointing at
  two different sub-categories.
