# panels/panel-master.xlsx — schema

Single source of truth for panel component prices. Append-only; supersession by
effective date. Five sheets.

## `catalog` — one row per buyable Schneider reference

`catalog_id · brand · price_list · family · frame · model · model_norm ·
description · mrp · uom · pole_variant · rating_a · poles · icu_ka · trip_type ·
trip_setting · col_label · curve · voltage · operation · trip_unit ·
effective_date · source_pdf · source_page · ingested_at · superseded ·
superseded_by · notes`

Grain is **one row = one orderable part**. The PDF tabulates 3-pole and 4-pole
side by side on a single printed line; those explode into two rows.

Fields worth knowing:

- **`model_norm`** — upper, no separators. The `_IN` suffix is **kept**
  (`LV431564_IN` → `LV431564IN`). It is not decoration: `LV431564_IN` is the
  "Upto 100A" spreader at ₹1,270 and `LV431564` is the "160/250A" spreader at
  ₹1,630. Folding them together merges two products.
- **`frame`** — for a breaker, its own frame. For an **accessory**, the pipe-joined
  list of frames it fits (`NSX400|NSX630`), taken from its table's column header.
  This is what lets an accessory be found from its parent breaker.
- **`trip_setting`** — `ADJ` / `FIXED`. The *only* thing separating `LV525343`
  (₹53,380) from `LV525343FT` (₹45,240).
- **`mrp` may be empty on purpose.** An `On Request` or `-` price cell is ingested
  as a real row with no price. "This part exists but this list does not price it"
  is a different answer from "no such part", and the pricing engine depends on the
  difference.
- **`col_label`** — the raw column header the row came from. Kept for audit.

Idempotency key: `brand + model_norm + pole_variant + effective_date`.

## `adders` — compositional price rules

`adder_id · family · base_suffix · target_suffix · operation · amount ·
effective_date · source_page · notes`

The ENW ACB tables print only the base `…6S`/`…2S` trip variants and publish the
rest as arithmetic ("replace 6S by 6A … Add ₹13,930"). Real BOMs ask for the
metering trip units, so **without these rows no ACB is priceable.**

## `model_aliases`

Bridge between text a human typed and the reference actually printed. Carries the
evidence so a bad alias is visible.

## `makes`

`canonical_name · aliases · is_schneider · has_price_list · notes`

Encodes that `REPUTED` and `STD` are **procurement placeholders, not brands** —
which is what stops the system inventing a model for them. Only SCHNEIDER has
`has_price_list = TRUE`.

## `ingestion_log`

One row per ingested PDF. All prices are **MRP, ex-GST**.
