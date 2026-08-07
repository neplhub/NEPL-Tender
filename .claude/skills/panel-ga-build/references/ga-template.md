# The team's GA template, reverse-engineered

> **The generated GA tab now mirrors this template cell-for-cell**
> (`galib.ga_matrix` + `gafmt.py`, restyled 2026-07-16; `check_ga_style.py`
> gates it against GA-C1). One documented approximation: the reference
> marks bus chambers wherever the estimator drew them (T1 has a vertical
> BB2 column); the generator renders the yellow BUSBAR CHAMBER band as the
> TOP band across bus-carrying sections (T2's own pattern) — exact chamber
> placement is not derivable from a feeder schedule, and the engineer can
> move it.

Evidence base: 92 GA tabs across 14 workbooks under `Documents/Darshna Shah/`
(12 DS-estimator workbooks + RAYZON/JP + the 2021 SEPPL one, which is a Hensel
buy-out list and predates the template). Extraction: `learn_ga.py`, raw facts
in `panels/_ga/ga-observations.json`.

## The six sections

1. **Feeder & labour table** (cols B–F/G): one row per feeder type —
   role | rating | device | qty | labour formula. Labour is `=qty × rate`
   with **banded, vintage-drifting rates** (320A I/C MCCB ₹1000, 125A O/G
   MCCB ₹400, bigger MCCB ₹1500 — in ONE workbook), MCB `=qty × poles × 60`
   (either factor order), capacitor stages banded by kVAr, plus an optional
   unlabelled lump (₹4,000–8,000; SHESH labels it 'MISL'). `TOTAL FEEDER`,
   `VACANT FEEDER` (human), then **wiring = ΣLabour × 1.3** (AUTISM ×1.2,
   RAYZON ×1.4).
2. **Front-elevation grid**: a row of section widths (`=SUM(...)` = panel W,
   grouped into shipping sections), merged cells naming feeder placement,
   a stack-height column (`=SUM(...)` = panel H; BB chamber 350–400mm),
   depth noted per shipping group ('D - 1000'), and an H | W | D block.
3. **Notes**: `Fab : 16 SWG CRCA Sheet / Paint : RAL 7035 / Cable Entry /
   Mounting / Busbar : AL (CD-0.8)`.
4. **WEIGHT block**: kg (a judgment expression like `=1700+150`) ×
   (fab+powder rate, `=125+35`) + C-channel lump (₹2k–17k), with a low/high
   pair anchored on past panels.
5. **Busbar blocks** — per run (main I/C PH & N, BB chamber, risers BB1/BB2,
   per-O/G droppers, EARTHING, CU 1ST JOINT on big ACB panels), a 5-row
   pattern: title → required mm² `=A/cd` (neutral `(A/cd)/2`) + run length
   base → chosen row (`n×w×t` label, kg/m `=(w·t/1000)×density`, per-mm,
   total length ×bars×phases, weight, rate anchor `=$X$1`, cost) → zero →
   subtotal. Grand totals: cost chain sum and **kg = cost ÷ rate**.
6. **BB labour**: `=amps×2.5×count` per joint group, `=(weights)×60` per
   chamber/earthing run (AUTISM variants 2 ₹/A and 50 ₹/kg exist).

## Constants (as the team's own formulas encode them)

| Constant | Value | Formula evidence |
|---|---|---|
| AL density | 2.7 | `=1.25*2.7` |
| CU density | 8.93 | `=0.8*8.93` |
| Current density AL | 0.8 A/mm² | `=4000/0.8` |
| Current density CU-tinned | 1.0 (also 1.2, 1.4 observed) | `=400/1` |
| Current density CU 1st joint | 1.6 | `=5000/1.6` |
| Neutral | ½ phase (policy; AUTISM main panel runs FULL) | `=(A/cd)/2` |
| Wiring uplift | ×1.3 (DS), ×1.2 (AUTISM), ×1.4 (JP) | `=F17*1.3` |
| BB labour | 2.5 ₹/A joints, 60 ₹/kg runs | `=1250*2.5*2`, `=(V26+V31)*60` |
| MCB wiring | 60 ₹/pole | `=E8*4*60` and `=E7*60*4` |

## Corpus health warnings (the team's own slop, verified by hand)

- **107 stale neutral/copy "required mm²" cells** — the formula divides an
  amps figure copied from another run (SACHIN's 'DG 5000A' neutral divides
  4000). Non-load-bearing: the chosen bar and the price never read them.
- **AUTISM carries 3 side-by-side busbar rate scenarios** per GA tab; only
  the topmost-leftmost group per material is priced (extraction marks the
  rest `alternate: true`).
- **`GA-APFC (2)` (SHESH) is orphan scratch** — no links, no adjacent tab.
- Column positions drift per workbook; `PDB-GA` skips a column mid-row.
  Anchor on labels and formula chains, never coordinates.
- The costing→GA links are always exactly **two live formulas** (wiring, BB
  labour) in the costing's M column; enclosure kg / busbar kg / size text
  are hand-transferred. AUTISM's UTILITY tab mis-points at ADMIN's GA cell.
- Tab pairing = **name affinity + adjacency** (GA follows its costing tab);
  ACUTAAS shares 2 GA tabs across 7 costing variants; COLOURTEX's MCC-2
  reuses GA-MCC-1.

## Refuted / rejected approaches

- **Flat per-device labour rates** — refuted; rates band by rating/kVAr AND
  vintage. `_labour_rate` uses newest-vintage mode.
- **One enclosure weight model** — refuted; compartmentalized (PCC/MCC/IMCC/
  APFC) vs distribution boards fit separately (one blended fit misses DBs by
  ~30%; split, both sit ~±15%). Second WEIGHT blocks in a tab (GA-SCREW MCC)
  never calibrate — their dims aren't on the tab.
- **Neutral bars as learnable physics** — refuted; per-job policy (half vs
  full), exposed as a flag, scored informationally in holdout.
- **Far "nearest-precedent" bar matches** — tightened to 0.75–1.35×; beyond
  that, standard sizing + REVIEW beats a guess.
