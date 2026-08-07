# Cable normalization spec (shared by both skills)

This is the single source of truth for turning messy cable text into a
structured key. The runnable implementation is `scripts/pricelib.py`
(`parse_description` + the `normalize_*` helpers). This document explains the
rules so they can be applied consistently during PDF ingestion and BOQ pricing.

## The variant key
A cable is uniquely identified by:

```
brand | product_type | voltage_grade | conductor | insulation | armour | cores | size_mm2
```

A price lookup is an exact match on this key (after picking the applicable,
non-superseded effective_date). Get the key right and the rest is deterministic.

## Field rules

| Field | How to derive | Examples |
|---|---|---|
| **cores** | number before `C` | `3C`→3, `3.5C`→3.5, `1C`→1, `4C`→4 |
| **size_mm2** | number before `sqmm / sq.mm / sq mm / mm2` | `6 Sqmm`→6, `2.5 Sq.mm`→2.5 |
| **conductor** | `Cu`/`Copper`→`Cu`; `Al`/`Aluminium`→`Al` | inherit from header if absent on the line |
| **armour** | `Ar`/`Arm`/`Armoured`→`armoured`; `Unarmoured`→`unarmoured` | inherit from header if absent |
| **armour_type** | from header: `round wire`→`round_wire`, `strip`→`strip` | else `NA` |
| **voltage_grade** | from header: `1.1kV/1100V/650-1100`→`1.1kV`; `6.6kV`,`11kV`,`33kV` | HT grades > 1.1kV |
| **insulation** | from header: `XLPE` vs `PVC` | |
| **product_type** | `HT` if grade>1.1kV; `CONTROL` if a control section (many small cores, 1.5/2.5mm² in a "Control Cables" block); `BUILDING_WIRE` for FRLS house/twin wires; else `LT_POWER` | |
| **sheath_family** | from header FR/halogen wording via the synonym map below | drives the loading rule, not the base key |

## Spec inheritance (critical)
In a BOQ, the **section-header row carries the spec** (grade, conductor,
insulation, armour, sheath family) and the **item rows carry only `cores x
size`**. Always merge: line item provides cores/size (and often conductor/
armour); the nearest preceding header provides everything else. Record per-field
**provenance** (explicit on line / inherited from header / assumed default) —
this feeds the confidence score.

## Sheath family synonyms (FR / halogen-free)
These terms are notoriously inconsistent. Map them to a canonical family:

| Seen in text | Canonical family |
|---|---|
| FRLS-ZH, FRLSZH | `FRLS-ZH` |
| LSZH, LS0H, ZHFR, "zero halogen", "halogen free" | `LSZH` |
| FR-LSH, FRLSH, LSHF, LS-HF | `FR-LSH` |
| FRLS, FR-LS | `FRLS` |
| FR (only) | `FR` |

When the BOQ's family doesn't exactly equal a vendor's published loading family
(e.g. BOQ says `FRLS-ZH` but the list only prices `LSZH` or `FR-LSH`), price it
using the closest family and **drop the confidence to 80–95%** with an
explanation — do NOT mark it N/A.

## Composite / non-cable detection (→ N/A)
- `+` or a run marker like `2R x 1C x 2.5 + 1R x 1C x 1.5` → composite building
  wire; not a single standard power cable → N/A unless a composite product
  exists in a list.
- Keywords that mean "not a priceable power/control cable in these lists":
  `FO`/`fibre`, `flexible wire ... earthing`/`Green`, `point wiring`, `conduit`,
  `cable tray`, and termination/jointing kits (unit = `Nos.`).
