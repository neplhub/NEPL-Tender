# catalog.json payload contract

What Claude writes after reading a PDF, and what `validate_payload.py` gates
before `append_catalog.py` touches the master.

```json
{
  "brand": "METAL CRAFT",
  "effective_date": "2026-07-01",
  "source_pdf": "termination/price-lists/METAL CRAFT/METAL CRAFT_2026-07-01.pdf",
  "ex_gst": true,
  "notes": "Rates ex-works; taxes and packing charged extra (list T&C 1-3).",
  "rows": [ ... ]
}
```

Top-level `brand`, `effective_date` (`YYYY-MM-DD`), `source_pdf` and `rows` are
**required**. The date is the list's own printed W.E.F. date — if the list does
not print one, **ask the user**; never invent it, and if you must assume, say so
in `notes`.

## A row

Only `item_class` and `product_code` are required on every row. Everything else
is filled where the page prints it and omitted where it does not — an absent
field is honest, a guessed one is not.

```json
{
  "item_class": "GLAND",
  "product_family": "FLAMEPROOF IIA/IIB IP66",
  "product_code": "MCF 07",
  "description": "... cable gland, cable OD 33-37 mm, entry thread M40",
  "od_min_mm": 33, "od_max_mm": 37,
  "thread_standard": "METRIC", "thread_size": "M40",
  "material": "BRASS",
  "armour_applicability": "armoured",
  "protection_ip": "IP66",
  "gas_group": "IIA-IIB",
  "rate": 1759.0, "rate_uom": "per_piece", "pack_per_box": 8,
  "source_page": 4,
  "notes": ""
}
```

A shroud names its parent instead of carrying a band of its own:

```json
{
  "item_class": "SHROUD",
  "product_family": "FLAMEPROOF IIA/IIB IP66 - PVC shroud",
  "product_code": "~SHROUD-MCF07",
  "description": "PVC shroud for MCF 07",
  "fits_code": "MCF 07",
  "material": "PVC",
  "rate": 58.0, "rate_uom": "per_piece",
  "source_page": 4,
  "notes": "PVC shroud rate is printed as a column beside its gland, with no catalogue number of its own"
}
```

## Field vocabularies

Validated against `termlib`; an unknown value is an ERROR, not a warning.

- `item_class` → `termlib.ITEM_CLASSES`
- `thread_standard` → `ET` | `METRIC` | `NPT` | `PG` | `NA` (default `NA`)
- `material` → `termlib.MATERIALS` (default `NA`)
- `armour_applicability` → `armoured` | `unarmoured` | `NA` (default `NA`)
- `gas_group` → `IIA-IIB` | `IIC` | `NA` (default `NA`)

## What the gate refuses

- a missing `brand` / `effective_date` / `source_pdf` / `rows`
- an `effective_date` that is not `YYYY-MM-DD`
- a row with no `product_code` — use `termlib.synth_code()` instead
- an unknown `item_class`, `thread_standard`, `material`, `armour_applicability`
  or `gas_group`
- **two rows with the same identity** (same brand + class + code + thread +
  material) — this is the check that catches a table transcribed twice
- a `rate` that is not a number, or outside ₹0.10 – ₹500,000
- a `GLAND` with no OD band
- an OD band that runs backwards or falls outside 1–200 mm
- a size range that runs backwards

## What it only warns about

- a shroud or earth tag with no `fits_code`, no OD band **and** no
  `gland_size_mm` — nothing ties it to a gland
- a lug-shaped row with no `size_mm2`
- `fits_code` set on something that is not a shroud or earth tag
- a synthetic `~` code with no `notes` explaining why

## Blank rates

`"rate": null` is **legal and meaningful**: the part is listed but this document
does not price it ("On Request", "-"). Keep the row. Omitting it would make the
book say "no such part", which is a different and wrong answer.

## Large first ingests

For a first pass over a long list, write a **generator** under
`termination/_initial-ingest/` rather than hand-authoring hundreds of JSON
objects — see `gen_metalcraft.py`. The transcription then stays readable,
reviewable and re-runnable, and the per-table structure (which columns are
threads, which is the shroud) is documented in code beside the numbers.
