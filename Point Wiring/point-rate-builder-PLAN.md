# Action plan — `point-wiring-calculation`, the sixth skill

**Goal:** you give the BOQ line descriptions; the skill reads the price book and produces the
whole calculation sheet — wire, conduit, fittings, sundries, switches, labour, purchase and
sell, in the team's own layout.

**Feasibility: confirmed.** The rules are fully derived and reproduce the team's own numbers.
See `point-rate-rules-and-defects.md` for the rule set and the eight defects found.

This is the **pricing half** of the point-wiring category, pairing with the existing
`point-wiring-price-ingest` exactly as `termination-boq-pricing` pairs with
`termination-price-ingest`. It shares that shape — thin `SKILL.md`, fat `scripts/`, one
shared library copied verbatim, propose-don't-assert, four gates — but **no code** with any
other category.

---

## Architecture

```
.claude/skills/point-wiring-calculation/
  SKILL.md                     thin: triggers, the 8 steps, the gotchas
  scripts/
    pwlib.py                   VERBATIM COPY from point-wiring-price-ingest -- keep identical
    pointlib.py                the judgment: description -> a point spec
    pointcalc.py               the engine: point spec + rates + job profile -> one priced row
    pointfmt.py                the house layout (vendor blocks, WORKING grid, styling)
    detect_point_items.py      --dry-run front end, writes nothing
    build_point_calc.py        writes the workbook, runs the gates, emits a report
    job_profile.py             load/validate the commercial inputs
  references/
    calculation-rules.md       the rules, cell by cell
    point-types.md             the kit per point type
```

### `pointlib.py` — the judgment (description in, spec out)

One function per decision, each returning a value **plus a confidence and a basis**:

| function | decides | from |
|---|---|---|
| `classify_point_type` | primary / secondary / main-line / fan / bell / exhaust / AC / socket | the line's own wording |
| `parse_wire_spec` | cores, size, family (FR / FR-LSH) | `3C x 2.5sq.mm ... FRLS` |
| `parse_length` | metres | `(Average Point Length: 25-30 meters.)` → **30**, the upper bound |
| `parse_conduit` | size, material, grade | `25mm Class 'B' MS conduit` |
| `parse_switch_kit` | which modules, how many | `2 way switch to be consider`, `3 Nos. 6A switch` |
| `accessory_counts` | JB / saddle / bend / coupler | `1`, `len−1`, `floor(len/5)`, `ceil(len/3)` |

**House substitutions are declared, never silent.** The BOQ says MS conduit; the house quotes
PVC. The BOQ says 3C flexible cable; the house pulls 3 single-core wires. Each substitution
rides on the row at reduced confidence with a basis naming it — the same discipline as the
panel skill's `device_basis`.

### `pointcalc.py` — the engine

Pure arithmetic over `(point spec, resolved rates, job profile)`. Shared by the dry run and the
writer so they cannot disagree — the pattern `earthprice.py` and `glandprice.py` already use.
Implements §2 of the rules doc, with the corrected forms: `X = V + V×margin`,
`AO = SUM(AE:AN)`, `AA = Y+X+S+M` always.

### Rate resolution — from the price book, never typed

Every rate is looked up in `pricing/point-wiring-master.xlsx` by product code or spec, and each
priced cell records which brand, which list, which date, and **which of the three price bases**
it carries. Nothing is hand-entered; a rate that cannot be resolved leaves the cell **blank
with a REVIEW**, never zero.

### The job profile — passed per job, never stored

Discounts, margins, labour and the vendor choice move per job and per negotiation. They are a
`--profile <job>.json` input, exactly as the standing **no-discount-master** rule requires:

```json
{ "vendor": "PRECISION",
  "wire":   { "purchase_disc": 0.58, "sell_disc": 0.45 },
  "pipe":   { "purchase_disc": 0.00, "sell_margin": 0.35 },
  "access": { "purchase_disc": 0.00, "sell_margin": 0.35 },
  "switch": { "purchase_disc": 0.60, "sell_disc": 0.40 },
  "lumpsum": 15,
  "labour": { "L-3": 1500, "L-4": 1380, "L-5": 850, "L-6": 2850, "L-1&2": 45 } }
```

**Labour has no derivable rule** — it is an input. With none supplied the row is REVIEW with
the supply total shown and the labour cell blank; it is never invented.

---

## Phases

### Phase 1 — lock the rules *(needs your answers, see below)*
Settle the six open questions. Write `references/calculation-rules.md` and `point-types.md`.

### Phase 2 — `pointlib.py` + self-test
The parsers, with a self-test in the house style (`python pointlib.py`, target ~100 checks).
Every one of the team's five BOQ descriptions must parse to the right spec.

### Phase 3 — `pointcalc.py` + golden anchors
The arithmetic. **Gate: re-derive the team's own rows from their own rate inputs and match to
the paisa**, except where a defect is being corrected — and each correction printed as an
explicit, labelled delta, never a silent change.

### Phase 4 — `build_point_calc.py` + the house layout
Write the workbook: the vendor rate blocks at the top, the WORKING grid below, live formulas
in the team's own idiom (`=I20-(I20*J20)`), their fonts/fills/merges. Styling is part of
writing, not a follow-up chore.

### Phase 5 — the four gates
1. `pointlib.py` self-test passes
2. golden anchors — the team's five rows reproduce
3. `--validate` against their workbook: every difference explained, none unexplained
4. re-run idempotence — same input, byte-identical output; block overwritten in place

### Phase 6 — wire it up
`SKILL.md`, triggers ("create the point wiring calculation", "price these point wiring
items", "what is the rate per point"), a `CLAUDE.md` section, and the memory entries.

---

## Decisions — settled from the sheet (user, 2026-07-30)

The user's instruction is **"follow whatever is done in the sheet"** — work the rule out from
the sheet rather than asking. The governing principle that falls out of it:

> **Formula shapes come from the sheet's structure. Quantities come from the sheet as typed.
> For a new line with no typed quantity, apply the derived rule.**

| # | question | resolved from the sheet |
|---|---|---|
| 1 | fittings: add margin or subtract? | **Add.** Header W18 reads `Sell margin`, the same word as R18 in the structurally identical pipe block, which is unanimously `Q + Q×R`. The `disc.` columns are the ones that subtract. |
| 2 | fan point `AO` | **`SUM(AE:AN)`** — what `rev01` itself wrote, and what the header `Total MRP` over a ten-column block means. Filling `AH` and `AM` and then not summing them is self-contradictory. |
| 3 | fan / bell / exhaust length | **No change.** 30 m of wire and pipe with a fixed house fitting kit (1/9/5/3). Standard house items, not BOQ-driven — the length rule does not apply to them. |
| 4 | MS / GI conduit | **Quote PVC and say so on the row** (user's answer). No price list exists for metal. |
| 5 | vendor | **Precision.** Not a real choice — AKG's block is flat ₹40 placeholders and no AKG price list exists. |
| 6 | the ₹100 on the fan point | Carried forward as typed, labelled `unexplained constant, from the sheet`. |

Two quantities are typed but contradict the sheet's own rule — **L-6's 20 bends** (the rule
gives 12) and the fan/bell/exhaust kit. Both are kept as typed under the principle above, and
both are printed in the run report showing typed value beside rule value, so nothing is
silently changed and nothing is silently kept.

Still genuinely open, both inherited rather than new: **labour** has no derivable rule and
stays an input; and the **FR vs FR-LSH** question already logged against the price book decides
the wire rate.

---

## Deliberate non-goals

- **No stored discounts.** Standing rule across the categories; trade terms go stale silently.
- **No metal conduit pricing.** Out of scope by your instruction — MS/GI have no price list and
  nothing here may answer for them.
- **The calculation does not touch the price book.** It reads; ingestion writes.
- **The team's `Inputs/` folder stays read-only.** Output goes to a job folder beside it.
