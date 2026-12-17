---
name: termination-boq-pricing
description: >-
  Work out the gland size and rate for every cable line on a client's
  termination BOQ, against the termination price master
  (pricing/termination-master.xlsx). Use whenever the user says "get the gland
  size and rate", "price the glands", "which gland for this sheet", "add the
  gland columns", "size the glands for this enquiry", or drops a gland /
  end-termination-kit enquiry that needs sizes and prices filled in, or says
  "price the lugs", "add the lug rates", "which lug for this cable". Looks each
  gland up in the team's own End Termination Kit master where it is covered,
  falls back to choosing by the cable's outside diameter where it is not, adds
  the matching shroud, and works out the lug and how many are needed. Marks
  anything it cannot resolve REVIEW rather than guessing. Step 2 after
  tender-categorize. Separate from the cable pricing system and from panel
  pricing.
---

# Termination BOQ pricing (glands + shrouds + lugs)

Takes a client's termination enquiry that has already been through
`tender-categorize`, and fills in **which gland, which shroud, which lug and how
many, and what they all cost** — with a confidence and a one-line basis on every
row. That is the whole kit on one line.

This is the pricing half of the **termination category**; `termination-price-ingest`
is the loading half. Same shape as cables (ingest + price) and panels
(ingest + price), and it shares **no code** with either. Do not merge them.

**Scope today is GLANDS + SHROUDS + LUGS.** Ferrules and quantity roll-up
(two kits per cable, one at each end) are later steps —
see *What this does not do*.

## Paths (this project)

- Master (read-only here): **`pricing/termination-master.xlsx`**
- Job sheets: **`clients/<CLIENT>/<JOB>/Working/Termination/`** — see below.
  Jobs from before 2026-08-07 are in `cables/Categorized/*_CATEGORIZED.xlsx`;
  do not relocate the user's files.
- Backups of the edited sheet: `<sheet folder>/_backups/`
- Scripts: `.claude/skills/termination-boq-pricing/scripts/`
- Run from `scripts/` (so `import glandlib` resolves), passing absolute paths.

**`termlib.py` is a verbatim copy of the one in `termination-price-ingest/scripts/`.
Keep the two identical** — if you change one, copy it across and re-run both
self-tests.

## Where this job lives

Every new client job lives in one folder, and this skill only ever writes inside
it:

```
clients/<CLIENT>/<TENDER OR JOB>/
  Input/             what the client sent, verbatim. Nothing writes here.
  Working/<kind>/    where this skill runs, and re-runs. `_backups/` lands here.
  Output/<kind>/     what we send. Written by promote.py and by nothing else.
```

This skill's folder is **`Termination`**.

No job folder yet? Set it up first (safe to run again):

```bash
# from .claude/skills/client-workspace/scripts/
python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>"
```

Three rules:

1. **Run every command below against the copy in `Working/Termination/`** — never
   `Input/`, never `Output/`. This skill edits its target in place; that is
   correct, and Working is the only place it may do it.
2. **A file in Working carries no version number.** Version numbers exist only in
   Output.
3. **To send it, promote it — never copy by hand:**
   ```bash
   python promote.py "<abs>/clients/<CLIENT>/<JOB>" termination
   ```
   It picks the next R number, copies the sheet **and its report** under one name,
   and records it in `workspace.json`. A revised version is: run the pricing again
   on the same Working file, then promote again.

**Start from a copy** of `Working/Categorization/*_CATEGORIZED.xlsx` into
`Working/Termination/`. Earthing takes its own copy too — which is why re-running
the categorization step can no longer wipe this block out. That trap is closed by
the folder layout now, not by the running order.

`--validate` still points at the team's own reference sheet,
`cables/Input Files/U1-PP-Gland-Lot-1 - Working.xlsx`. That is an accuracy check,
not a job, and it does not move.

Jobs made before 2026-08-07 stay exactly where they are — `cables/Categorized/`,
`tenders/priced/`, `panels/jobs/`, `Point Wiring/jobs/`. Do not migrate them;
several are reference files the accuracy checks point straight at.

## Before you start

1. `python glandlib.py` — 64-check self-test. It must pass before anything else.
2. Read `references/gland-selection-rules.md`. It carries the rules, the two
   tie-breaks, and the ideas that were **tested and refuted** — so nobody
   re-adds them.
3. **Excel must be CLOSED.** The sheet is edited in place and every write fails
   on a file lock.
4. **Order matters.** `tender-categorize` rebuilds its tabs from scratch. Run
   categorization FIRST and glands SECOND, or a re-run of step 1 wipes this
   block.

## Procedure

```bash
# 1. dry run -- writes nothing, shows the REVIEW rows before they land
python detect_gland_items.py "<sheet.xlsx>" "<abs>/pricing/termination-master.xlsx"

# 2. gates only -- still writes nothing
python fill_gland_columns.py "<sheet.xlsx>" "<master>" --anchors-only \
    --validate "<the team's own working sheet.xlsx>"

# 3. write the block + a markdown report
python fill_gland_columns.py "<sheet.xlsx>" "<master>" \
    --validate "<working sheet.xlsx>" --report "<abs>/.../gland-pricing-report.md"
```

Flags: `--sheet <tab>` · `--brand "<gland make>"` (default METAL CRAFT) ·
`--gland-body METAL|PG` (the user's per-tender answer when the tender ties the gland body to the
enclosure type; see the gland-body rules in `references/gland-selection-rules.md`) ·
`--thread ET|METRIC|NPT` (default **ET**) · `--no-format` · `--no-backup`.

**`--thread` is for a thread the client stated somewhere the sheet does not
carry** — an email, a phone call, a spec document. If it is written anywhere on
the row, the row wins and the flag is unnecessary. **U1-PP-Gland-Lot-1 must be
run with `--thread METRIC`**: that client specified metric by email, and the
email is not in the job folder. Without it the sheet reprices ~2-3% lower on
inch, and the golden anchors say exactly that rather than failing silently.

Then tell the user: how many priced, which rows are REVIEW, which are under 90%,
and **anything in the "report, never resolve" list below**.

## What it writes

**The team's own layout, column for column** (user, 2026-07-30: *"follow the
formatting exactly as per the working of this sheet"*). The reference is
`cables/Input Files/U1-PP-Gland-Lot-1 - Working.xlsx`, and everything below is
**measured off it, not chosen** — two header rows, a merged group band over the
column names:

|  | Gland | | | | Lug | | | | | Shroud | | | Total | *Basis* | |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| | Size | Rate | Disc | Net Rate | Qty | Rate | Total Rate | Disc | Net Rate | Rate | Disc | Net Rate | Rate | *Confidence* | *Reason* |

Three things about this layout are **the team's decision, not ours**:

- **The Lug group is filled** (since 2026-07-30, when the user gave the selection
  rule — see *The rules* below). Qty and Rate are derived; Total Rate is
  `Rate × Qty` and Net Rate `Total − (Total × Disc)`, the team's own formulas.
- **Shroud has no Size column.** The team records only its rate. Which shroud it
  is goes in the Reason, where it costs no width — and it is fully determined by
  the gland anyway.
- **Three discount columns**, gland, lug and shroud. Their own sheet discounts
  them differently (0.45 vs 0.40); folding them into one would silently change a
  quotation. All three are created and **never filled** — they are the user's,
  per job.

`Confidence` and `Reason` are **ours** and have no counterpart on their sheet, so
they sit after Total Rate under their own band — leaving the Gland/Lug/Shroud/
Total span byte-for-byte theirs. They are not optional: *propose, don't assert* is
what keeps a confidently wrong gland from shipping.

**Formulas are written in the team's own idiom**, not ours: `=Q3-(Q3*R3)` for a
net, `=S3+X3+AA3` for the total. With the discount cell empty that shows the
**list** price, which is exactly what undiscounted means. (An earlier
`=IF(disc="","",…)` guard was defending against a different formula shape that
would have rendered zero.) A formula is written only where there is a rate, so an
unpriced gland or an absent shroud stays genuinely blank.

**Styling, lifted from their sheet:** headers Calibri 11 bold on `FF00B0F0` with
a thin box, centred; data Calibri 11, no fill, no border, centred; header row
37.5 high, data rows 30.0. Verified by comparing **78 cells across all 13 of
their columns — 0 mismatches**. Do not "improve" these; the point is that the
output is indistinguishable from what the estimator writes by hand.

The amber low-confidence flag rides on **our two columns only**, so their span
stays exactly as they format it while a row that needs a second look still says so.

**A row is inserted** above the client's header row for the group band, since a
categorized sheet has only one header row. `ensure_group_row` is idempotent —
a re-run finds the band already there and moves nothing. openpyxl's
`insert_rows` carries values *and* styles down with it (verified), and the freeze
pane is moved with it.

Placed past the last used column (measured across **all** rows, not just the
header), or over an earlier run's block. **The whole span of an earlier block is
cleared first** — values, fills, fonts, borders *and* number formats. The current
block is found by its **group band**, older ones by `LEGACY_HEADERS`; the current
column headers are far too generic ("Size", "Rate", "Disc") to match against a
client sheet safely. The block has been ten → six → nine → fifteen columns wide;
when it changes again, add the retired headers to `LEGACY_HEADERS`.

Columns to the left are never touched. Rows under 90% and REVIEW rows are
shaded amber, in the palette already on the sheet.

## The rules

0. **A scope note carries down to the rows below it** (added 2026-07-30 for
   `Cable End Termination Kit Test 1`). Not every enquiry repeats the gland on
   every line. U1-PP wrote "DC WP GLAND" on all 18 rows; this one states it
   **once**, as a scope note, and then lists 25 bare cables:

   > *"LT Cable termination With Double Compression weather proof Cable Gland
   > with PVC shrouding"* … *"Double / single barrel Al. Lugs for Al. cables and
   > copper lugs for copper cables."*
   > | 1 | 3.5C x 300 sq.mm AL, XLPE FRLS |

   Without inheritance all 25 come back N/A although the master carries every
   one. `section_scope()` tracks it, exactly as the cable engine inherits a
   section spec and the panel walker carries a parent breaker's frame down a
   feeder block.

   **What is inherited is a DECISION, never the text.** This is the whole design
   and it is load-bearing:
   - the gland **kind** is one classified decision, so it carries down safely;
   - the lug **metal cannot**. A scope note names *both* metals, and
     `_METAL_RULES` puts CU first, so concatenating the note onto each row
     prices every **aluminium** cable with **copper** lugs — verified on the
     300 sq.mm line. `parse_metal_rule()` detects the conditional form instead
     (`BY_CONDUCTOR`) and resolves it per row from that row's **own**
     conductor. Where the row names neither metal it is left unpriced, because
     the only other place to read one is the note that names both.

   Where a scope asks for lugs but names **no** metal, the row's own conductor
   settles it **at 100%** (`LL.HOUSE_METAL_RULE`). A lug's metal must match the
   conductor it is crimped onto, so once the line says AL or CU the metal is
   determined, not assumed — the team's rulebook (*"the material of Lugs vary
   according to the material of cable"*) only records where it was written down.
   Do not score a stated fact as a guess.

   **A word in a scope paragraph belongs to the noun it sits next to.** The note
   covers cable, gland, lugs, earthing and workmanship at once, and three
   keywords lifted out of one silently mis-priced whole sheets — none failed
   loudly:

   | word | really described | what it broke |
   |---|---|---|
   | `Al`/`copper` | the mapping | copper lugs on every aluminium cable |
   | `insulated` | the cable (*"XLPE insulated"*) | an insulated ring lug; range stops at 4 sq.mm, so every line ≥10 sq.mm unpriced |
   | `flexible` | the earth braid (*"flexible copper mesh"*) | all 12 **armoured** lines into the unarmoured range |

   `_INSULATED_RE` needs a lug word within two tokens (with
   `_CABLE_INSULATION_RE` stripping the cable's clause first); `_FLEX_CABLE_RE`
   needs CABLE/CORE/CONDUCTOR, via `GL.is_unarmoured()`. Each has an
   **import-time assertion listing the true AND false positives**, so
   simplifying a pattern fails at once.

   **Two plain parsing gaps, each fatal to a whole sheet:** `\bGLAND\b` missed
   the **plural** ("cable glandS"), so Test 3's note was not a scope and all 16
   lines read "not a gland line"; and the area unit **`mm²`/`mm2`** was not
   accepted beside `SQ.MM`, so every Test 3 line read "not a cable".

   A scope line is discriminated **structurally** — it describes no cable — not
   by a length cap. The earthing skill caps a heading at 120 characters because
   it carries heading *text* down as context; here the paragraph is parsed once
   into two fields and never re-read per row, so its length is irrelevant.
   A line that merely *mentions* a metal or a ring ("Copper wire earthing ring
   shall be provided for individual gland termination") contributes **nothing**:
   inheriting a bare metal mention would put copper lugs on the rest of the
   sheet.

1. **Look it up before deriving it** (user, 2026-07-30). The **End Termination
   Kit Master Sheet** is the authority, loaded into `gland_map`: for this cable,
   which gland, per kind (SC / DC / WP / FLP). Where it has an entry **that is
   the answer, taken as printed, 100%** — no band search, and **no tolerance
   added**. The team assigned each gland against the *nominal* diameter
   themselves; re-deriving on nominal + tolerance would up-size about half the
   rows and overwrite the judgment the sheet exists to record.
2. **Glands not in the master are selected on the cable's outside diameter** —
   the original rule, now the fallback. The team's own calculation sheet says so,
   and so does the offer's remark column. Here, and only here, **size on the
   diameter PLUS its tolerance** (user, 2026-07-27): `Dia-15 +/- 2` is sized for
   17 mm, and the plain-diameter gland is shown as the alternate so the cost of
   the tolerance is visible rather than silently spent. The Reason says the
   answer was derived rather than looked up.
3. **Diameter precedence: the OD reference master (`cable_od`) FIRST**, then the
   client's note as a fallback, then **REVIEW with no rate**. Never interpolate
   a diameter. Where both have a value and they disagree, the master is used and
   the client's figure is reported at 75%. `cable_od` is append-only, so
   **newest `effective_date` wins** per cable — 3.5C×95 Al armoured is 34.5 mm in
   the old reference and 37.2 mm in the new one, which is a different gland.
3b. **The shroud follows the gland, not the cable.** Whichever path chose the
   gland, `select_shroud` starts from that part: `fits_code` for the coded
   ranges, `gland_size_mm` for the medium-duty ones (which print no part numbers
   at all). A missing shroud is stated on the row and never silently reduces the
   kit to a bare gland.
3c. **The lug is worked out INDEPENDENTLY of the gland** (`luglib.py`, all rules
   given by the user 2026-07-30 and verified line by line against their sheet):
   - **Metal and type come from the LINE'S OWN DESCRIPTION**, not from the cable —
     *"with **Al** Ring type Lugs"*, *"with **Cu** Ring / Pin type Lugs"*. This is
     load-bearing: on five of the team's lines the CABLE never says copper, so
     reading the conductor instead leaves them unpriced. Where a line offers
     "Ring / Pin", ring wins — the team's choice every time — and it says so.
   - **Long barrel comes from the Remarks.** Default is the standard range.
   - **Size may be a RANGE.** One part spans 4–6 sq.mm, which is the only reason
     a 6 sq.mm cable prices at all.
   - **Aluminium ignores the hole** — 19 of the 20 sizes carry a single rate
     whatever the hole (4 sq.mm differs by 5 paise), so any part at that size is
     the right price.
   - **Copper is bought on hole 10** (user: *"for copper we usually take 10"*).
     Three rungs, each exercised by the real book: hole 10 where it exists
     (9 of 13 sizes); the largest hole **below** it at 1 and 1.5 sq.mm; the
     smallest **above** it at 120 and 150 sq.mm, whose tables start at 12.7.
   - **Above 150 sq.mm a copper ring becomes a TUBE terminal, LIGHT DUTY**
     (user, 2026-07-30: *"when you don't find it in the ring terminal, you have
     to consider it in the tube terminal"*, then *"by default it should always
     be light duty"*). Braco's ring range ends at 150; the tube ranges run to
     1000. At 240 sq.mm the three tube ranges are **light duty Rs 450**
     (`CT - 29`), heavy duty Rs 604, heavy-duty long barrel Rs 730 — so heavy
     duty is used **only when a line names it**, or every substituted line is
     ~34% over. `FALLBACK_TYPE` holds the chain (`TUBE` → light,
     `TUBE_HEAVY` → heavy); the note is marked `SUBST:` so it is **shown on the
     row, names which tube range plus the part number and rate, and caps the
     confidence at 90%** — the substitution is right but never silent. Aluminium
     has no chain; one range covers every size the book prices.
     **The 90% is confirmed correct** (user, 2026-07-30, on both the 240 and the
     300 sq.mm copper rows: *"this 90% that you have captured also looks
     perfect"*). Do not raise it to 100% and do not silence the flag — the
     estimator is being handed a product nobody asked for at a price the ring
     trend would not predict.
   - **Quantity is the core count rounded UP** — 3.5C → 4. Per cable, **not**
     doubled for the two ends; the team's own sheet does not double it.
   - A **lug-only line** ("COPPER RING LUGS, 16MM") takes its metal and size from
     the line itself at Qty 1, and prices even though there is no gland.
4. **A stated gland hole is a flag, not an instruction** (user, 2026-07-27).
   Price on diameter, note the disagreement, drop to 60%.
5. **Entry thread: ET is the default** (user, 2026-07-27). One gland code carries
   up to three prices — inch (ET), metric and NPT — and they are three different
   orderable parts, not a discount ladder. Which is correct is a property of the
   **tapped hole in the equipment**, a site fact no cable description can tell
   you. So it is **read, never inferred**:
   **what the row says > what the job says (`--thread`) > ET.**
   `resolve_thread()` scans the row's *whole* text — make, remarks, cable
   details — for `METRIC`/`M40`/`NPT`/`BSP`. Every row prints the thread it was
   priced at and why.
6. **List price only.** No discount is applied anywhere. Trade terms move per
   job, so they are supplied at quote time and never stored.

## Confidence

| | |
|---|---|
| 100% | the End Termination Kit master's own assignment · or diameter from the OD master with one clear answer |
| 90% | the master does not carry this cable; used the client's note |
| 75% | the tolerance changed the answer — alternate named in Reason · or master and client disagree |
| 60% | client's gland hole disagrees · the team's own choice sits outside that part's band · diameter on the join between two ranges · more than one gland fits |
| 40% | the gland is listed but this price list does not price it |
| REVIEW | no diameter in either source · kind of gland not determinable |
| N/A | not a gland line — the reason is always named |

## Verification — four gates

1. `python glandlib.py` — **99/99**. `python luglib.py` — **44/44**.
2. `--anchors-only` — **11/11 golden anchors**, each covering gland code, gland
   rate, shroud rate **and** lug quantity + rate. Every expectation is read off
   the source document — the End Termination Kit Master Sheet's columns F–J for
   glands, the team's working sheet columns M–N for lugs — never copied from this
   engine's output. An anchor taken from the thing it polices proves nothing.
   Metric rates, so run this job with `--thread METRIC`.
3. `--validate` against the team's working sheet — glands **7 exact, 11
   explained, 0 unexplained**; lugs **26 exact, 1 differs**. An unexplained gland
   difference fails the gate. The sanctioned buckets are: the master supersedes
   the diameter the team sized on · team sized on the plain diameter · the team's
   gland's own band does not contain this cable · no diameter in either source ·
   client's gland hole disagrees.
   The one lug difference is **their sheet's own inconsistency**, not ours: Sr 26
   (70 mm aluminium) has "Long barrel" in its Remarks but was priced ₹22.70, the
   *standard* rate. Their 240 mm and 120 mm lines with the same remark did take
   the long-barrel rate. Following the stated rule gives ₹27.10. Reported, never
   special-cased.
4. Re-run — columns left of the block byte-identical, block stays at the same
   columns, no duplicate, no second group row inserted; the **78-cell formatting
   comparison against the team's sheet stays at 0 mismatches**; and re-running
   the appenders adds **+0 rows**.

## Conventions & gotchas

- **A BOQ extract may have NO header row at all** (added 2026-08-07 for
  `tenders/categorized/Cables/End-Termination-Working.xlsx`). This tender's
  per-category extracts — and its three siblings in that folder — open straight
  into `4.2 | LT Cable termination With Double Compression weather proof Cable
  Gland` and then list the cables under a bare `Nos` and a number. Every line is
  readable and the whole tab was refused on one line for want of the word
  DESCRIPTION. `glandprice._infer_header()` recovers the layout **structurally**
  — which column holds prose, which holds unit tokens, which holds numbers —
  mirroring `earthprice._infer_header`, which was built for the same shape. It
  must clear a bar (prose AND a unit-or-quantity column) or the tab is still
  refused: a guessed layout prices the wrong cells in silence, which is worse
  than reporting nothing. Two things make it safe:
  - **The block's own columns are excluded first.** On a re-run our `Reason` is
    the longest prose on the sheet and would win the description slot — the
    re-run feedback loop with the columns swapped.
  - **`walk_from` is separate from `row`.** An inferred sheet has no label row
    to skip, and on this tender its **first line IS the scope note** — start at
    `row + 1` and the gland kind is never picked up, so all 25 cables come back
    N/A with the master carrying every one.

  Such a sheet gets **two** inserted rows, not one (band + our headers), so the
  client's first line stays a data row. After the insertion the header is
  **shifted, never re-inferred** — re-inference would read the blank rows just
  added. Band at 0, headers at 1, data from 2, which is exactly what
  `_infer_header` re-derives from the band on the next run, so the two agree and
  a re-run moves nothing.
- **A gland BODY is a product, not an attribute** (added 2026-08-07). Both books
  carry moulded **nylon PG-thread** glands (Braco `PPG-9`…`PPG-63`, Rs 12–293,
  banded 4–50 mm) beside the brass ones. On End-Termination-Working section 4.4
  asks for a *"PVC PG Type cable gland"* and the engine had priced it from the
  brass DC unarmoured range at **Rs 164,492 against Rs 10,036** — a confident
  wrong answer worth Rs 154k on five lines. `_flag_gland_body()` **flags, never
  switches**: brand slices never cross, and the client's own wording is
  contradictory (a moulded PG gland is not double-compression). It caps the row
  to 60% CONFIRM and **names the PG part that fits that diameter with its rate**,
  so the alternative can be priced without going back to the book.

  The discriminator is the documented one — **a word in a scope paragraph
  belongs to the noun it sits next to**. `PVC` must qualify GLAND within four
  words and must **not** be qualifying a shroud: section 4.2 of this very sheet
  says *"with PVC shrouding"* and *"PVC hood"* over brass glands, so a bare
  `PVC` match would flag the whole tender. `asks_nonmetallic_gland()` carries an
  **import-time assertion listing the true AND false positives**, the same guard
  `_INSULATED_RE` and `_FLEX_CABLE_RE` carry. Verified: it fires on section 4.4
  and on **zero rows across every other sheet in the corpus**.
- **The golden anchors belong to ONE job, and the gate says so.** They were
  measured on U1-PP, a **flameproof** enquiry at metric thread, so every expected
  code is an `MCF …`. Run them against a weatherproof enquiry and the correct
  answer is `MCW 03` where they expect `MCF 03` — 0/11 on a sheet that is right.
  `anchors_apply()` decides on the **kind of gland the sheet asks for**, not on
  how many description fragments happen to match (a `4C X 6 SQ.MM` line exists on
  both sheets; the expected code does not), and **SKIPS with the reason named**
  rather than crying wolf. A gate that fails on correct output teaches everyone
  to ignore it. When a second job is anchored, give it its own set keyed the same
  way rather than loosening these.
- **`FLP` and `WP` outrank `DC` and `SC`.** Every line reads "DC FLP GLAND" or
  "DC WP GLAND", where DC just means double-compression — and the flameproof
  and weatherproof series already are. Letting the `DC` token win routes the
  whole job to the medium-duty range, a different product at a third of the
  price. This was a live trap.
- **Brand slices never cross.** The master holds two gland makers whose family
  names have nothing in common (Metal Craft's `FLAMEPROOF IIA/IIB IP66` vs
  Braco's `DC NICKEL-PLATED BRASS, ARMOURED, FLAMEPROOF`). `BRAND_FAMILIES` maps
  kind → family **per brand**, and selection filters on brand AND family. A
  band-only match would let one maker's price answer for another.
- **A missing range is an answer.** Braco's book has no IIC flameproof range —
  that row says so; it never falls back to the ordinary flameproof gland.
- **Thread is a rank, never a filter.** Six of the eleven gland ranges print no
  metric price at all (the medium-duty ranges are inch-only, one is NPT-only,
  flange has no thread), and in the unarmoured range each part carries a single
  price that is sometimes inch and sometimes metric, row by row. Filtering would
  report "no gland found" for parts that are in the book and priced. Rank by the
  asked-for thread, take the best available, and **say so when the asked-for one
  is not printed**.
- **Never read the thread out of our own columns.** `row_inputs()` excludes every
  column this skill wrote. The Reason cell says "METRIC M50"; without the
  exclusion a re-run reads that back as the client stating metric and confirms
  its own previous answer forever. Verified: on the written sheet, the raw row
  contains "METRIC" and the filtered row does not. Same trap the panel skill
  documents for its MODEL column.
- **`+/-` may be a damaged character.** The diameter reference workbook stores
  its `±` as a literal U+FFFD, and `termlib.norm_text` maps U+FFFD to a double
  quote (added for the inch marks in the gland tables). Parse tolerances from
  the **raw** cell, before any normalization.
- **Bands abut, so a diameter can sit in two.** `12-16.5` then `16.5-18.5`. The
  **lower** band wins — a band printed `37-41` means "fits up to 41". Confirmed
  against the team on OD 16.5 → `MCF 01S` and OD 20 → `MCF 02`.
- **The plain code beats its `A` variant.** `MCF 01` ₹529 over `MCF 01A` ₹561 —
  the `A` row is the same band with a different entry thread and belongs in the
  remark, not the answer.
- **Unarmoured and flexible cables need an unarmoured gland.** The armour clamp
  has nothing to grip otherwise. There is no unarmoured *flameproof* range in
  either book; that combination is REVIEW, never a substitution.
- **The conductor is often unstated** ("3C X 2.5 SQ.MM CABLE GLAND..."). One
  matching diameter is usable and the row says so; two that disagree is REVIEW.
- **The team's working sheet repeats its headers.** Three `Rate` columns
  (Gland / Lug / Shroud), two `Disc`, two `Net Rate`, and **`Qty` appears twice** —
  once as the line quantity and once as the lug count. Folding that header into a
  dict keeps the last of each, which compares our gland price against their
  shroud price and our lug count against their line count. Every column is taken
  **relative to its group band**, never by name alone.
- **A lug is priced independently of the gland.** A row can have the right lug and
  a REVIEW gland (5C × 6 sq.mm does), or carry a lug and no gland at all. Neither
  leg may be allowed to fail the other.
- **The tie-break is only a fact at the sizes that have been confirmed.** Two or
  three copper parts share hole 10 at 9 of the 13 sizes; taking the dearer matches
  the team's sheet at 1.5 / 2.5 / 4-6 / 10 / 16 sq.mm, and **25 was confirmed by
  the user on 2026-07-30** (₹52.65 of ₹33.45 / ₹38.35 / ₹52.65). Everywhere else it
  is an extrapolation worth real money, so those rows say CONFIRM and drop to 75%.
  `VERIFIED_TIEBREAK_SIZES` is the list — **1.5, 2.5, 4, 6, 10, 16, 25** — and a
  size joins it only when a real priced sheet or the user has confirmed it.
- **Compare by serial number, never by row position.** One inserted row and a
  positional compare silently checks the wrong two lines.
- **A blank rate is deliberate** — "listed but this document does not price it"
  is a different answer from "no such part". Nothing may read it as zero.
- **All rates are ex-works**; taxes and packing extra. Never add tax silently.
- **A `~` code is ours and must never reach a purchase order.** Every Metal Craft
  shroud carries one, as does the whole medium-duty gland range — those pages
  print no part numbers at all. The output prints what the list itself prints:
  `PVC shroud for MCF 08`, or `38mm PVC shroud`. `TL.is_synthetic` is the guard.
- **`norm_text` upper-cases.** Comparing it against a lower-case constant fails
  silently and takes a whole branch with it — this bit twice in one sitting (the
  `armoured` family key, then the medium-duty shroud family). Fold both sides.
- **Fill colours are ARGB, not RGB.** `"00B0F0"` is stored as `0000B0F0`, a
  different colour object from the sheet's `FF00B0F0` — which is how a block that
  *looks* right still fails a comparison against the team's own cells.
- **A number format is not cleared by writing a new value.** A currency format
  left on a cell that is now a text heading survives a rewrite invisibly. The
  clear step resets `number_format` along with value, fill, font and border.
- **The number format belongs to the column header, not the group band.** Their
  `Gland` and `Shroud` band cells are General; only the vertically-merged
  `Total Rate` band cell carries a format, because it *is* the column header.
- **Anchors must come from the source document, not from the engine.** When the
  End Termination Kit master superseded the old diameters, four anchors moved;
  each new expectation was read off that workbook's own columns, and the sheet
  row is written in a comment beside it.

## What this does not do (report it, never assume silence = zero)

- **Ferrules / end sleeves.** In the Braco book, but nobody has given a selection
  rule for them. Rows say so. (Lugs and terminals used to sit here for the same
  reason; the user supplied the rule on 2026-07-30 and they are priced now.)
- **No long-barrel copper ring exists at all** — the long-barrel copper range is
  tube terminals only, and only from 25 sq.mm up. Stated on the row.
  (**Copper rings stopping at 150 sq.mm used to sit here.** It is handled now:
  above 150 the answer is a TUBE terminal — see *The rules*.)
- **Bimetallic lugs** are only ever used when the line asks for one by name. An
  aluminium cable landing on a copper busbar may well need one, but that is a
  site fact no description carries. **A COPPER cable takes a copper lug even when
  the scope says bimetallic** — at 100%, with nothing on the row. The lug metal
  follows the conductor, and that rule is confirmed, so a blanket "Bimetalic"
  (client's spelling, one `l`) does not override it and there is nothing left to
  decide. Aluminium lines still take the bimetallic range. Resolved in
  `classify_lug` with `flag_it=False`.
- **A flag must mark a decision the user could make differently.** The copper
  rows above were first flagged at 90% with a note about aluminium-to-copper
  transitions — true, and entirely beside the point (user: *"everything is CU, so
  you have to label that as copper only. Why is there this confusion?"*). If the
  inputs settle the answer, do not dress the reasoning up as a substitution.
  Contrast the copper-ring-above-150 case, where the 90% **is** right because a
  different product at an unpredictable price is genuinely being supplied.
- **A line that does not say aluminium or copper** gets no lug. The metal is
  never inferred from the cable when the lug phrase is silent.
- **The kit.** One kit = 1 gland + 1 shroud + one lug per core, and **each cable
  takes two kits**, one at each end (the team's calculation sheet). Gland and
  shroud are priced per piece here; nothing multiplies quantities.
- **Cables not in the End Termination Kit master.** It covers 365, but: 400 sq.mm
  4C copper has no diameter at all; **5-core power cable is absent entirely**
  (power sizes stop at 4 core +3.5, and 5+ cores exist only at 1.5/2.5 sq.mm), so
  a line like `5C × 6 SQ.MM CU` is REVIEW; and 4/6 sq.mm 1C Al unarmoured have a
  diameter but no gland in any column. Report these; never interpolate.
- **The IIC flameproof range.** The master's flameproof column is IIA/IIB
  throughout, so a IIC line has no mapped answer and falls through to the band
  search — deliberately, since IIC is a different certification.
- **Braco.** The mapping covers Metal Craft only. Braco glands are still selected
  by band-searching the same diameter, which is exactly why `cable_od` and
  `gland_map` are two sheets.
- **The `MCF 07` shroud.** The team's working sheet takes it at ₹47 where the list
  prints ₹58. Ingested as printed; parked by the user.
