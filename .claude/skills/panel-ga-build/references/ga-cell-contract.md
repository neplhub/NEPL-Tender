# The GA link contract (computed, not fixed)

The generated GA tab reproduces the TEAM's layout — which has no fixed
summary block — so the contract is the **keys**, and the cell positions are
**computed per sheet** by `galib.ga_cellmap(model)`: a pure function over
the GAModel that both the renderer (`ga_matrix`) and the link writers
(`Builder._ga_fill` in build_costing, `build_ga.py`) call independently.
Pure over the same model ⇒ they can never disagree. A key resolves to
`("const", value)` when the quantity has no cell on that sheet (e.g.
`cu_kg` on an AL-only panel) and the plain value is written instead of a
formula.

| Key | Team-layout target |
|---|---|
| `wiring_total` | the labour uplift cell `F<n>` (`=F<sum>*1.3`) |
| `bb_labour` | the BB-labour column's `=SUM(...)` grand cell |
| `al_kg` / `cu_kg` | that material group's kg cell (`=<grand total>/<rate anchor>`) |
| `al_rate` / `cu_rate` | that material group's rate anchor (the `W4`-style cell every run's `=$W$4` points at) |
| `enclosure_kg` | the WEIGHT block's kg cell (column B) |
| `fab_rate` | the WEIGHT block's rate cell (column C) |

Positions vary with the panel (feeder count, section count, run count):
VASAI's wiring cell is `F16`, OFFICE's is `F15`; VASAI's kg cell `W53`,
OFFICE's `V43`. That is by design — never hardcode a GA address anywhere;
always resolve through `ga_cellmap`.

## What links to what (written by `_ga_fill` / `build_ga.py`)

| Costing GENERAL row | QTY (F) | Net Price (K) | Item text gains |
|---|---|---|---|
| ENCLOSURE ... | `enclosure_kg` | `fab_rate` | `, PANEL SIZE :- HxWxD` |
| AL/CU BUSBAR ... | `al_kg`/`cu_kg` | `al_rate`/`cu_rate` | `, SIZE : bars for R Y B / N / E` |
| WIRING | `1` | `wiring_total` | — |
| BB LABOUR | `1` | `bb_labour` | — |

Rows classified by `galib.classify_general_item` (start-anchored). These
rows sit in `panel-boq-pricing`'s EXCLUSIONS — no collision. Every summary
target is itself a live formula over the GA body, so an engineer's edit to
a width, weight, bar or length reflows the GA **and** the costing tab.

## History / migration

Until 2026-07-16 the contract was a fixed `Q2:R15` block (`GA_CELLS`).
It was removed when the GA tab was restyled to the team's own layout.
Old workbooks carrying `!R2`/`!R6`-style links migrate automatically:
re-run `build_ga.py` on the workbook — its `_is_ours` check treats any
`='GA-X'!…` formula as ours and rewrites it to the computed cells.

## The rendered layout (summary)

`ga_matrix(model)` returns `(matrix, spec)`; the spec carries per-cell
styles, region border ops (medium/double ONLY — never thin), merges,
row/col sizes, sheet settings (zoom 70, tab colour) and the cellmap.
`gafmt.py` renders the spec twice (openpyxl + Sheets API). The geometry:
name box `B2:E2` → feeder/labour table B–F with the build-spec notes inside
→ elevation drawing (per-module content cells, double borders, FFFF99
chamber band, C-CHANNEL strip, H/W/D block) → WEIGHT block (col A) →
5-row busbar run groups (red titles, rate anchor at the group top, bold
SUM subtotals, boxed grand total, kg, red BB-labour column) → a grey
PROPOSAL NOTES block at the bottom carrying every REVIEW/75% flag + the
rates stamp (the Confidence/Basis story — the team template has no such
columns; the costing tab's Confidence/Basis columns are unchanged).

`check_ga_style.py` is the style gate: it diffs the generated tab's visual
vocabulary (fonts, fills, border weights, red-bold anatomy, accounting
formats, zoom, tab colour) against the reference GA-C1 as predicates.
