# The point-wiring calculation, cell by cell

Read off the team's own `WORKING` tab. **Where the SOP and the sheet disagree, the sheet wins.**

> **Formula shapes come from the sheet's structure. Quantities come from the sheet as typed.
> For a new line with no typed quantity, apply the derived rule.**

## The commercial model — never merge the two

The sheet uses two words in its own headers, systematically:

| header | columns | arithmetic | applies to |
|---|---|---|---|
| `Purchase disc.` / `Sell disc.` | J, L · AP, AR | `MRP − MRP×d` | wire, Legrand switchgear — **MRP-published** |
| `Sell margin` | R · W | `purchase + purchase×m` | conduit, fittings — **vendor-quoted** |

Merging them is what makes the team's L-4 and L-5 sell fittings below cost.

## Columns

| col | header | formula |
|---|---|---|
| A | BOQ LINE NO. | from the input |
| B | Description | from the input |
| C | Phase wire MRP/mtr | rate table |
| D | Total rate of phase wire | `C × length` |
| E | Neutral wire MRP/mtr | rate table (same wire) |
| F | Total rate of neutral wire | `E × length` |
| G | Earthing wire MRP/mtr | rate table (same wire) |
| H | Total rate of earthing wire | `G × length` |
| I | Total wire rate (PH+N+E) | `D+F+H` |
| J | Purchase disc. | profile |
| K | Purchase rate | `I − I×J` |
| L | Sell disc. | profile |
| M | Total wire sell rate | `I − I×L` |
| N | 25mm pipe MRP | rate table |
| O | Total rate for pipe | `N × length` |
| P | Purchase disc. | profile |
| Q | Purchase rate | `O − O×P` |
| R | Sell margin | profile |
| S | Pipe sell rate | `Q + Q×R` |
| T | Pipe accessories MRP | `Σ(fitting rate × qty)` |
| U | Purchase disc. | profile |
| V | Purchase rate | `T − T×U` |
| W | Sell margin | profile |
| X | Pipe accessories sell rate | **`V + V×W`** |
| Y | Khilli/patti/tape (LUMPSUM) | **banded by run length** — see below |
| Z | Total purchase | `V+Q+K` |
| AA | Total sell without switches | **`Y+X+S+M`** |
| AB | Labour purchase | profile (optional) |
| AC | Labour sell | profile — **no derivable rule, always an input** |
| AD | Total supply + labour (w/o switches) | `AC+AA` |
| AE..AN | switch MRPs | rate table × qty, one column per part |
| AO | Total MRP | **`SUM(AE:AN)`** |
| AP | Purchase disc. | profile |
| AQ | Purchase rate | `AO − AO×AP` |
| AR | Sell Disc. | profile |
| AS | Switches sell rate | `AO − AO×AR` |
| AT | Total purchase with switches | `AQ+V+Q+K` |
| AU | Total sell with switches | `X+S+M+Y+AS` |
| AV | Total supply + labour (with switches) | `AC+AU` |

### The switch block, column by column

`AE` 1M metal box · `AF` 3M metal box · `AG` 1M plate · `AH` 3M plate · `AI` 6A switch ·
`AJ` 16A switch · `AK` 6A socket · `AL` 16A socket · `AM` 2M fan regulator · `AN` 6A bell push.

**`AO` must be `SUM(AE:AN)`.** The team's newer workbook types `=AE+AI+AG`, which is correct
only for a plain light point — on a fan point it drops the 3M plate and the regulator (₹1,612,
83% of that point's switch cost), and on a bell point the bell push.

## The two project inputs

### Lumpsum (Y) — banded by run length

The SOP says *"lumpsum 10-15 rupees for khilli/patti/tape etc"*. Which end of that
range is decided by the length of the run (user, 2026-07-30):

| run | lumpsum |
|---|---|
| under 10 m | **₹10** |
| 10 m and over | **₹15** |

The team's own sheet types ₹15 on every row including the 1 m main line; under this
rule the main line takes ₹10. A per-line override in the job profile still wins.

### Labour (AC) — left blank on purpose

Labour has **no derivable rule** and changes project to project, so the cell is left
**empty** for the team to type, exactly like the discounts and margins (user,
2026-07-30). The totals that depend on it stay wired to it:

```
AD = IF(AC="","",AC+AA)          AV = IF(AC="","",AC+AU)
```

Guarded, so an un-costed row reads as **blank, not ₹0** — *not costed yet* must never
look like *free*. Typing a labour figure completes both totals with nothing else to
recalculate.

## Quantities

### Length — the multiplication factor

Read from the description; **take the upper bound of a stated range**:

| line | description says | factor |
|---|---|---|
| L-3 | `(Average Point Length: 25-30 meters.)` | **30** |
| L-4 | `(Average Point Length: 12-16 meters.)` | **16** |
| L-5 | `(Average Point Length: 10-12 meters.)` | **12** |
| L-6 | *nothing* | **60** = 2 × primary |
| L-1&2 | main line, per metre | **1** |

**30 is not a house constant** — it is this BOQ's own number. With no length stated anywhere the
SOP's house default is **6 m** primary / **3 m** secondary, not 30.

### Fittings

`T` adds four items, each with its own rule (SOP step 4.2) and its own physical reason:

| fitting | rule | why |
|---|---|---|
| 4-way junction box | **1 per point** | one junction where the point branches |
| saddle | **`length − 1`** | the clip holding conduit to the wall, one per metre — fence-post counting, so 30 m → 29 |
| bend | **`floor(length / 5)`** | one direction change roughly every 5 m |
| coupler | **`ceil(length / 3)`** | PVC conduit is supplied in **3-metre lengths**, so every joint takes a coupler |
| main line | **1 saddle only** | priced per metre, so no JB, bend or coupler (SOP: *"only 1 no. saddle to be considered"*) |

Rounding evidence: bend 16→3 and 12→2 are both floors; coupler 16→6 is the only non-integer
case and rounds up.

## Typed quantities kept as typed (reported, never silently changed)

- **L-6 carries 20 bends** where the rule gives 12 — `=(J4*20)+(J7*20)`, the coupler count
  pasted twice.
- **Fan / bell / exhaust carry a fixed kit** — 30 m of wire and pipe with `1 JB / 9 saddles /
  5 bends / 3 couplers`, which matches no length under the rule. They are standard house items
  marked *"not in boq"*, so their list is a recipe, not a derivation.
- **`AA25` carries a hardcoded `+100`** on the fan point only. No basis stated.

## Substitutions — declared on the row, never silent

| the description says | what is quoted | why |
|---|---|---|
| `25mm Class 'B' MS conduit` / `FRLS GI conduit` | **PVC**, with a note | no price list exists for metal conduit |
| `3C x 2.5sq.mm flexible Copper FRLS cable` | 3 × single-core FRLS wire | the house pulls singles, not multicore |
| `2 way switch to be consider` | 6A 2-way switch | as stated |

## Wire family

The description is the base. `FRLS` in the text → the **FR-LSH** rows of the rate table. The
team's L-6 uses the plain **FR** rate (₹112.78) where FRLS is ₹117.25 — reported as a labelled
delta.
