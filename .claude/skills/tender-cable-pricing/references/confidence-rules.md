# Confidence rubric

Confidence reflects how sure we are of the priced figure for an item from a
given brand. It is written as a percentage in each brand's Confidence column;
non-cable / no-match items show `N/A`.

| Confidence | When |
|---|---|
| **100%** | Exact LT power cable match — cores, size, conductor, armour all resolved and the rate read straight from the table. The base rate is certain. |
| **100%** | HT cable at the earthed grade when the tender does not ask for unearthed, and 1.5/2.5 sq mm Cu multi-core that exists only in the control table (user rule, 2026-12-17). |
| **90%** | Control cable. Two small interpretations apply: control lists are 1100V while BOQs often say "0.6kV" (same product class), and the LSHF/FRLS loading family is interpreted. |
| **60%** | HT/MV cable where the tender asks for the UNEARTHED grade ("UE grade", "unearthed", "(UE)"). The list's grade columns are dual-rated (e.g. `3.3kV(UE)/6.6kV(E)`); we price a stated "6.6kV" as the **earthed (E)** grade. Confirm the exact grade/screening with the vendor. |
| **N/A** | Item is not a power/control cable in these lists (building wire, FO, earthing wire, termination, tray, wiring), or no rate exists in any ingested list. A reason is written in the `Cable Pricing Note` column. |

## Loading (base → loaded)
The loaded rate adds the vendor's published special-construction loading for the
sheath family the BOQ asks for:
- **LT power, FRLS / FRLS-ZH** → 11.5% (≤6mm²) or 6% (≥10mm²).
- **Control, FR-LSH / LSHF** → 16.5% (2–4 core) or 13.5% (5+ core).
- **HT, FRLS/FR-LSH** → 15% (inner+outer).
The `Cable Pricing Note` records the exact loading applied, e.g.
`loaded +11.5% FR-LSH (FRLS-ZH)`.

## The FRLS-ZH ↔ LSZH question
"FRLS-ZH" / "LSHF" are treated as the **FR low-smoke** family (FRLS / FR-LSH),
which is what both vendors publish a power-cable loading for. If a tender truly
requires full **LSZH (zero-halogen)**, the control loading jumps to ~45% (2–10
core) / 36% (12C+) and power LSZH isn't separately published — flag this to the
user and re-price using the LSZH loading rules in the master. This interpretation
is exactly why FRLS-ZH/LSHF items are not given 100%.

## Confidence is about the base figure
Because both a base and a loaded rate are shown, confidence is anchored to the
**base rate** certainty (the verifiable table value). The loading interpretation
is surfaced in the note, not by lowering an otherwise-exact LT power match below
100%.
