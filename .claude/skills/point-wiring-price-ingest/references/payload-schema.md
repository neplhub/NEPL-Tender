# catalog.json payload contract

What Claude writes after reading a PDF, and what `validate_payload.py` gates
before `append_catalog.py` touches the master.

```json
{
  "brand": "HAVELLS",
  "effective_date": "2026-01-08",
  "date_basis": "PRINTED_WEF",
  "price_basis": "LIST_EX_GST",
  "source_kind": "PRICE_LIST_PDF",
  "source_pdf": "Point Wiring/price-lists/HAVELLS/HAVELLS_2026-01-08.pdf",
  "notes": "List Price w.e.f. 08th Jan 2026, ex-GST, as per Regular T&C. Single-core house wire only.",
  "rows": [ ... ]
}
```

Top-level `brand`, `effective_date` (`YYYY-MM-DD`), `source_pdf`, `price_basis`
and `rows` are **required**. `date_basis` and `source_kind` default to `ASSUMED`
and `PRICE_LIST_PDF`, but you should always set them.

**`price_basis` has no default and must be decided per document.** Three loaded
lists, three answers: `LIST_EX_GST` (Havells), `MRP_INCL_GST` (Legrand),
`RATE_UNSTATED` (Precision, whose terms page is missing). Guessing here is how a
GST-inclusive MRP gets discounted like an ex-GST list price.

**If the list prints no effective date, ask the user** — never invent one — and
set `date_basis` to say how it was decided. Anything other than `PRINTED_WEF`
raises a warning, deliberately.

## A row

Only `item_class` and `product_code` are required on every row. Everything else
is filled where the page prints it and omitted where it does not — an absent
field is honest, a guessed one is not.

### Wire

```json
{
  "item_class": "WIRE_SINGLE_CORE",
  "product_family": "Standard FR PVC Cables",
  "product_code": "WSFFDN...L11X57",
  "description": "Fr single core PVC insulated copper conductor 1100 V cable, 1.5 sq.mm, per 180 m coil",
  "size_mm2": 1.5,
  "wire_family": "FR",
  "colours_available": "R|Y|B|G|K|E|W",
  "rate": 8300.0, "rate_uom": "per_coil", "coil_length_m": 180,
  "pack_qty": 8, "pack_printed": "8 N",
  "hsn_code": "8544",
  "source_page": 1,
  "notes": "The colour slot on the 180 m table is printed as three full stops, not the ellipsis used elsewhere in the same PDF -- same wire, two printings."
}
```

`product_code` keeps the colour placeholder **exactly as printed**. Do not
explode it into one row per colour: the seven colours are the same price.

`rate_per_m` is **not** a payload field — `append_catalog.py` derives it.

### Conduit and fittings

```json
{
  "item_class": "JUNCTION_BOX",
  "product_family": "CIRCULAR BOX - INTERSECTION 4 WAY",
  "product_code": "PRCB 254L",
  "conduit_od_mm": 25, "conduit_grade": "NA", "conduit_material": "PVC",
  "ways": 4, "box_style": "INTERSECTION", "box_depth": "STANDARD",
  "pack_region": "STANDARD",
  "rate": 40.75, "rate_uom": "per_piece",
  "pack_qty": 15, "pack_printed": "15/240",
  "hsn_code": "39174000",
  "source_page": 2,
  "notes": "Sr.No. 157 on folio 05. Colours: Black, Grey, Ivory, White. Also available in Red and Green."
}
```

A pipe is `per_metre`; a fitting is `per_piece`. Both appear in one document, so
`rate_uom` is per row.

### Modular

```json
{
  "item_class": "SWITCH",
  "product_family": "Switches - 20A - 230V AC",
  "product_code": "6792 14",
  "description": "20A - Switch - DP - 1 Way - with Indicator - 2 Module",
  "module_size": "2M", "module_min": 2, "module_max": 2,
  "finish": "CLASSIC_WHITE",
  "current_rating_a": 20, "ways": 1, "pole_config": "DP",
  "variant_tag": "WITH_INDICATOR",
  "rate": 838.0, "rate_uom": "per_piece",
  "pack_qty": 1, "pack_printed": "1/10/100",
  "source_page": 1,
  "notes": "Folio 235, left column. Classified from the description: a Legrand catalogue number does not identify the product."
}
```

The `description` must be the **reassembled** text, wrapped lines merged.
`6792 13` and `6792 14` print an identical first line and differ only on the
continuation — unmerged they are one indistinguishable product ₹54 apart.

## Field vocabularies

Validated against `pwlib`; an unknown value is an ERROR, not a warning.

- `item_class` → `pwlib.ITEM_CLASSES` (31)
- `price_basis` → `LIST_EX_GST` | `MRP_INCL_GST` | `RATE_UNSTATED`
- `date_basis` → `PRINTED_WEF` | `PDF_METADATA` | `FILENAME` | `TEAM_WORKBOOK` | `USER_STATED` | `ASSUMED`
- `rate_uom` → `per_metre` | `per_piece` | `per_coil`
- `wire_family` → `FR` | `FR_LSH` | `HTR_FR_HOME_SHIELD`
- `conduit_grade` → `LMS` | `MMS` | `HMS` | `NA`
- `conduit_material` → `PVC` | `PVC_FRLS` | `PP` | `NA` (**no MS, no GI**)
- `box_style` → `TERMINAL` | `ANGLE` | `THROUGH` | `TEE` | `INTERSECTION` | `NA`
- `box_depth` → `STANDARD` | `DEEP` | `NA`
- `pack_region` → `STANDARD` | `NORTH_INDIA` | `NA`
- `module_size` → `pwlib.MODULE_SIZES`
- `finish` → `pwlib.FINISHES` (11 + `NA`)
- `pole_config` → `SP` | `DP` | `TP` | `NA`
- `stock_status` → `STOCKED` | `MADE_TO_ORDER` | `NA`

## What the gate refuses

- a missing `brand` / `effective_date` / `source_pdf` / `price_basis` / `rows`
- an `effective_date` that is not `YYYY-MM-DD`
- an unknown value in any vocabulary above
- a row with no `product_code` — use `pwlib.synth_code()` instead
- **two rows with the same normalized code** — the check that catches a table
  transcribed twice, which on a vision-only list is the likeliest single mistake
- a `rate` that is not a number, or outside ₹1 – ₹20,000,000
  (the ceiling is raised from termination's ₹500,000 because Havells' 400 sq.mm
  1000 m coil is **₹13,159,990** and would otherwise be refused)
- a `per_coil` row with no positive `coil_length_m` — the coil price is
  meaningless without its divisor
- a wire row with no `size_mm2` or no `wire_family`
- **a wire code that decodes to a different size, family or coil than the row
  states.** The code is self-describing, so this is a free cross-check; with 32
  rows and a decoder there is no excuse for a silent transcription error
- a conduit-shaped row with no `conduit_od_mm`, or an OD outside 15–70 mm
- a pipe with no grade (unless tagged `SPECIAL_SIZE`) or no material
- a junction box without `ways` 1–4 **and** a `box_style`
- a reducer with no `conduit_od2_mm`
- a cover plate or box with no `module_size`, or a module range that runs
  backwards or falls outside 1–24
- **rows carrying two different `price_basis` values** — a basis is a property of
  the document, so that means two lists got merged

## What it only warns about

- `date_basis` other than `PRINTED_WEF`
- a mechanism with no module size (`6792 24 Lamp for Switches` prints none)
- wire priced other than `per_coil`, a pipe other than `per_metre`, a module
  other than `per_piece`
- an `…NI` code whose `pack_region` is not `NORTH_INDIA`
- `coil_length_m` set on a row that is not `per_coil`
- a synthetic `~` code with no `notes` explaining why

## Blank rates

`"rate": null` is **legal and meaningful**: the part is listed but this document
does not price it. Keep the row. Omitting it would make the book say "no such
part", which is a different and wrong answer.

## Large first ingests

For a first pass over a long list, write a **generator** under
`Point Wiring/_initial-ingest/` rather than hand-authoring hundreds of JSON
objects. Two shapes already exist to copy:

- **`gen_havells.py`** — the list has a clean text layer, so the generator calls
  `havells_extract.py` and nothing is transcribed by hand. It re-decodes every
  code and refuses the payload on a mismatch.
- **`gen_precision.py`** — the list has **no text layer at all**, so the file
  *is* the transcription: module-level tuple tables, one per printed table, with
  a comment block naming that table's exact printed columns. It asserts every
  North India rate equals its base twin's before emitting.
- **`gen_legrand.py`** — a text layer with scrambled reading order, so
  `legrand_extract.py` rebuilds the page from coordinates and the generator
  assigns meaning. It asserts a hard row count (327) and refuses any row it
  cannot classify from the description or the banner.
