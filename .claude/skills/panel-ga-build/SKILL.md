---
name: panel-ga-build
description: Generate the GA (General Arrangement) tab for a panel costing sheet — the fabrication calculation that derives panel H×W×D, section layout, enclosure weight and cost, busbar sizing/weight/cost, wiring labour and busbar labour, each with a confidence score and basis. Runs AUTOMATICALLY inside panel-costing-build (one client hand-off produces costing + GA together); use this skill standalone whenever the user says "add the GA tab", "generate the GA sheet", "make the GA for this costing", "panel size / busbar sizing for this sheet", or an existing costing workbook in panels/jobs/<JOB>/ needs its GA-<panel> tabs added or regenerated. Also owns the GA knowledge library (panels/_ga/) and the dated metal-rates table ("aluminium rate is now 480" → rates_update.py). The costing tab's GENERAL rows (enclosure kg, busbar kg, wiring ₹, BB labour ₹) live-link to the generated GA tab. Separate from the cable system and from panel price ingestion.
---

# Panel GA build

Every costing tab in the team's workbooks is paired with a **GA tab** — the
sheet where the estimator works out what the *box* costs: the front
elevation, the enclosure weight, the busbar sizes and the labour. The
costing tab's GENERAL section then quotes those numbers.

This skill generates that GA tab from the same feeder schedule the costing
build uses, and live-links the costing's GENERAL rows to it. **The reference
data decides the numbers; engineering checks watch over them** — a check
flags, it never silently changes a value, because (as the team says) there
is no thumb rule for a GA.

## Paths

| What | Where |
|---|---|
| **The job** | **`clients/<CLIENT>/<JOB>/Working/Panels/`** — see below |
| GA knowledge library | `panels/_ga/` (JSON, learned + team-maintained rates) |
| Scripts | `.claude/skills/panel-ga-build/scripts/` |
| Shared libs | `galib.py`, `gafmt.py` — **copied verbatim into `panel-costing-build/scripts/`; keep the copies identical** |
| Reference corpus | `Documents/Darshna Shah/` (92 GA tabs across 14 workbooks) |

## Where this job lives

Every new client job lives in one folder, and this skill only ever writes inside
it:

```
clients/<CLIENT>/<TENDER OR JOB>/
  Input/             what the client sent, verbatim. Nothing writes here.
  Working/Panels/    DS-COSTING_<JOB>.xlsx  <- the costing workbook. This skill
                                               adds the GA-<panel> tabs to it.
  Output/Panels/     what we send. Written by promote.py and by nothing else.
```

**There is nothing separate to send.** The GA tabs go into the same workbook the
costing build produced and `panel-boq-pricing` then prices, so that one workbook
is promoted once, at the end, by whoever finishes it.

Run against the workbook in `Working/Panels/` — never one in `Input/` or
`Output/`. `panels/_ga/` is a shared library and stays where it is; it is not
per-client.

Jobs made before 2026-08-07 are in `panels/jobs/<JOB>/COSTING/` (or `output/`) and
**stay exactly where they are** — do not migrate them; several are reference files
the accuracy checks point straight at.

## Two ways it runs

1. **Automatically** — `build_costing.py` (panel-costing-build) plans the GA
   per panel, writes `GA-<panel>` immediately after each costing tab, and
   live-links the GENERAL rows. `--no-ga` opts out; `--ga <dir>` points at a
   non-default library.
2. **Standalone** — add/regenerate GA tabs on an existing costing workbook:
   ```
   python build_ga.py "<costing.xlsx>" "<abs>/panels/_ga" \
       [--schedule "<feeder-schedule.json>"] [--no-fill] [--no-format]
   ```
   It finds the job's `feeder-schedule.json` beside the workbook. GENERAL
   cells are filled **only where empty or already ours** — a hand-filled
   number is never overwritten.

## The generated GA tab — the TEAM's layout, cell for cell

Since 2026-07-16 the generated tab reproduces the reference template
exactly (restyled at the user's direction; the first cut used a modern
tabular layout and was rejected): name box `B2:E2` (pale cyan, Cambria 14
bold, medium box) → feeder/labour table B–F with the build-spec notes
inside it → the **elevation drawing** (double-line borders — that is what
makes it read as an engineering drawing; per-module content cells '125A FP
MCCB' / 'FP MCB-5' / 'VACANT', FFFF99 busbar-chamber band, C-CHANNEL strip,
red bold width/height totals, H/W/D block) → WEIGHT block → 5-row busbar
run groups (red titles, `=$W$4`-style rate anchors, bold SUM subtotals,
medium frames, boxed grand total + kg, red BB-labour column) → a grey
PROPOSAL NOTES block at the bottom (ours: every REVIEW/75% flag + the rates
stamp — the team template has no Confidence columns; the costing tab's
Confidence/Basis columns are unchanged). Two border weights ONLY (medium +
double, never thin), Cambria everywhere, zoom 70, coloured tab, accounting
formats on money cells. `gafmt.py` renders one spec twice (openpyxl +
Sheets API — change one renderer, change both).

**Link contract = keys, not positions**: `galib.ga_cellmap(model)` computes
the 8 linked cells per sheet (they move with the panel's size — see
`references/ga-cell-contract.md`). Never hardcode a GA address.

The GA tab carries **no ITEM DESCRIPTION header**, which is exactly what
keeps `panel-boq-pricing --tabs auto` from ever touching it.

## What is learned vs what is checked vs what is asked

**Learned from the corpus** (`learn_ga.py` → `panels/_ga/`): per-feeder
labour rates (**banded by device + rating/kVAr, and by vintage — the same
workbook charges ₹1,000/₹400/₹1,500 for three different MCCBs; never assume
a flat rate**), the ×1.3 wiring uplift, bar choices per (material, run kind,
conductor, amps), run-length rules (droppers ~850mm each, chamber = W+slack,
earthing = W+150), module heights, depths by panel class, the two-class
enclosure weight model, C-channel lumps, BB labour (2.5 ₹/A joints + 60 ₹/kg
runs).

**Engineering checks** (flag, never resize):
- **Short-circuit withstand**: bar area vs `kA×1000/K` (K: AL 76, CU 143,
  1 s adiabatic). A current-density-sized bar can still fail its fault duty.
- **Full-size neutral on UPS/IT panels** (harmonics) — the half-neutral rule
  is suspended and the row says why. Neutral sizing is per-job policy:
  AUTISM's main panel runs full neutrals, the rest of the house runs half.
- **Transport split**: width > ~2500mm → shipping sections, each adding
  riser bars + joint labour.
- **MCB-only boards get NO busbar** (house precedent: UPSDB/UTILITY) —
  interconnection is wiring.

**Asked / proposed + REVIEW** (human calls in the team's own files): final
dimensions and arrangement, vacant ways (proposed at the house ~15%
provision), the enclosure-weight judgment (proposed with the calibrated
low/high band), the C-channel lump, metal rates on the day.

**Overrides**: an optional per-panel `"ga"` block in `feeder-schedule.json`
(`height_mm/width_mm/depth_mm`, `sections`, `vacant_feeders`,
`shipping_sections`, `enclosure_kg`, `c_channel_rs`) is honoured at 100%.

## The dated rates table (team-maintained)

`panels/_ga/metal_rates.json` is append-only + supersede, like the price
masters. **`rates_update.py` is the only sanctioned writer:**
```
python rates_update.py "<abs>/panels/_ga" --material AL --rate 480
python rates_update.py "<abs>/panels/_ga" --list
```
Materials: `AL`, `CU` (busbar ₹/kg) and `FAB_POWDER` (fabrication +
powder-coating ₹/kg). Every GA stamps the rate dates it used; a rate older
than ~90 days raises a build-report warning. `learn_ga.py` seeded the file
from the reference jobs (excluding the ALL PANEL REFERENCE copy, whose
filename date is not a rate date) and never touches it again.

## Verification — four gates

```
python galib.py                                        # 1. self-test (47 checks)
python validate_ga.py  "<abs>/panels/_ga"              # 2. arithmetic replication
python holdout_ga.py   "<abs>/panels/_ga"              # 3. leave-one-workbook-out
# 4. golden job: rebuild DHIPL-VASAI, compare vs GA-C1/GA-C2, then
#    fill_panel_sheet.py must leave the GA tabs untouched (cell-by-cell)
python check_ga_style.py "<generated.xlsx>" "GA-<tab>" \
    "<reference.xlsx>" "GA-C1"                         # 5. STYLE gate
```

- **Gate 2** replays the team's own inputs through our template semantics and
  demands their outputs back ±1%: currently **2,987 checks, 0 failures**
  across all 92 reference GA tabs. It also surfaced **107 stale scratch
  cells in the team's own sheets** (neutral "required mm²" formulas still
  dividing a copied amps figure) — recorded as corpus warnings because the
  chosen bar and the price never read those cells.
- **Gate 3** learns from all-but-one workbook and scores the unseen one:
  phase/earth bar choices **95%**; labour rates 58% *by design* (rates drift
  over time — predicting 2026 rates for the Dec-2025 AUTISM job SHOULD
  miss); neutral bars reported separately (policy, not physics); H/W in-band
  reported (layout is judgment — that is what REVIEW is for).
- **Gate 4**: VASAI regenerates with wiring +5.6%, AL kg −9%, enclosure
  **323 kg vs the team's 325**, H/W/D within one section width; the GENERAL
  links resolve to labelled contract cells; pricing leaves GA untouched;
  BOQ-1/2/3 costing gates identical with GA on and off (`validate_costing
  --ga`).

## Gotchas (paid for, do not re-learn)

- **Never re-learn rules from `ga-observations.json` without the exclusions**:
  RAYZON (`JP_`) is a different estimator; orphan tabs (`GA-APFC (2)`) are
  scratch; AUTISM carries **three side-by-side rate scenarios** per tab and
  only the topmost-leftmost group per material is real (`alternate: true` on
  the rest).
- **The GA template's columns drift per workbook** — extraction is
  label-anchored and formula-chain-driven (`PDB-GA` skips a column mid-row;
  fixed offsets break). Never anchor on coordinates in the REFERENCE tabs;
  only OUR generated tab has fixed geometry.
- **The enclosure item's own wording contains the word BUSBAR** ("...WIRE AND
  BUSBAR COVER WITH PVC SLEEVES") and "CURRENT DENSITY" contains "CU" —
  classify GENERAL rows with `galib.classify_general_item`, never substring
  tests.
- **The size/bar text goes INSIDE the costing item text** (the team's own
  style). `housefmt` merges B:C on GENERAL rows — a DESCRIPTION written
  there is swallowed by the merge.
- **The labour-table SUM range is the authority** — RAYZON keeps a lump
  *outside* its own `=SUM(...)`; a row outside the team's sum is not wiring.
- The team bills O/G joint labour at the breaker's **frame** amps, not its
  rating (₹200×2.5 on a 125A breaker); we bill at rating and say so — a
  known, visible variance, not a bug.
