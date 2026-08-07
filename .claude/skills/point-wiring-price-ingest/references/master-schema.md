# point-wiring-master.xlsx — column by column

Three sheets. `pwlib.SCHEMA` is the source of truth; `init_point_wiring_master.py`
re-declares it standalone so it can bootstrap with nothing else present, and the
two **must stay identical**.

Current contents: **496 parts** — HAVELLS 32, LEGRAND 325, PRECISION 139.

## `catalog` — one row per orderable part number

Three genuinely different product shapes share one spec-indexed sheet, the same
way `panel-master.xlsx` holds breakers and accessories together and
`termination-master.xlsx` holds glands and lugs together.

### Identity

| column | notes |
|---|---|
| `part_id` | `HAV-00001` / `LEG-00001` / `PRE-00001`, assigned on append |
| `brand` | canonical name, must exist in `brands` |
| `item_class` | one of `pwlib.ITEM_CLASSES` (31 of them) |
| `product_family` | the printed table title or section banner it came from |
| `product_code` | **exactly as printed**, including a Havells colour slot |
| `product_code_norm` | `pwlib.norm_code()` — folds both printings of the colour slot and the Legrand space |
| `description` | as printed, reassembled from wrapped lines where necessary |

**`CATALOG_KEY` is `brand + product_code_norm + effective_date`**;
`VARIANT_KEY` drops the date and is what supersession groups on.

**`item_class` is deliberately OUT of the key.** It is *our* taxonomy, not the
supplier's. If it were in the identity, refining `JUNCTION_BOX` into something
finer on a re-read would create a **second live row** for one printed code
instead of superseding the first — a silent price doubling. The guard is an
integrity check in `spot_check.py`: no `product_code_norm` may carry two
`item_class` values within a brand. This is a considered deviation from
`termlib.CATALOG_KEY`, which can afford `item_class` because Braco mints
synthetic codes from family names.

### Wire shape (Havells)

| column | notes |
|---|---|
| `size_mm2` | conductor size, snapped onto the standard series |
| `wire_family` | `FR` / `FR_LSH` / `HTR_FR_HOME_SHIELD` |
| `colours_available` | pipe-separated colour letters, e.g. `R|Y|B|G|K|E|W` |

**There is no `cores` column, on purpose.** Only single-core house wire lives
here; multicore and armoured cable are the cable category's job.

**One row per basic code, not per colour.** Havells prints a colour placeholder
inside the code (`WSFFDN…L12X57`) and all seven colours are the **same price**,
so exploding it would mint 130+ SKU strings Havells never printed and add no
information. `pwlib.resolve_colour_code(code, "R")` produces the orderable
literal `WSFFDNRL12X57` at quote time, so nothing is lost. (Contrast
termination, where one gland code carries three *different* prices and therefore
must be three rows — the rule there is justified by price divergence, which does
not exist here.)

### Conduit shape (Precision)

| column | notes |
|---|---|
| `conduit_od_mm` | the OD the part fits: 19 / 20 / 25 / 32 / 40 / 50 / 63 |
| `conduit_od2_mm` | reducers only — `PRR 5040` is 50 → 40 |
| `conduit_grade` | `LMS` / `MMS` / `HMS` / `NA` |
| `conduit_material` | `PVC` / `PVC_FRLS` / `PP` / `NA` |
| `wall_thickness_mm` | the `…SPL` rows only, printed as "19x1mm" |
| `ways` | junction boxes: 1–4 |
| `box_style` | `TERMINAL` / `ANGLE` / `THROUGH` / `TEE` / `INTERSECTION` |
| `box_depth` | `STANDARD` / `DEEP` (the "with lid & screw" range) |
| `pack_region` | `STANDARD` / `NORTH_INDIA` |

**Grade and material are orthogonal, and folding them would be a bug.** FRLS is
what the pipe is *made of*; LMS/MMS/HMS is how much mechanical stress it takes.
A single `FRLS_MMS` value would make "any 25 mm MMS" silently miss the FRLS pipe
and make grade incomparable across materials.

**`ways` alone never identifies a junction box.** `PRCB 252AL` (angle, 2 way) and
`PRCB 252SL` (through, 2 way) are different products with different codes — and
both cost ₹32.00, so a price check would not catch a mix-up either. Style and
depth are required alongside ways.

**The North India twin is its own row.** `PRCS 25L` and `PRCS 25LNI` are two
printed catalogue numbers at an identical rate but different bundle lengths, so
both are orderable and a purchase order needs the right one. They separate
automatically on the code; `pack_region` labels them, and `spot_check.py` asserts
every `…NI` code has a base twin at the same rate — on a list with no text layer
that assertion is the only arithmetic check available on the transcription.

**MS and GI are absent from `CONDUIT_MATERIALS` on purpose.** Metal conduit is
out of scope; no price list exists for BEC or AKG.

### Modular shape (Legrand Myrius)

| column | notes |
|---|---|
| `module_size` | `1M` … `18M`, plus `1-2M`, `12-16M`, `18-24M`, `2X4M`, `16M_BIG` |
| `module_min` / `module_max` | the range, because the list prints ranges and grids as well as counts |
| `finish` | one of 11 named finishes, or `NA` for a box (which sits behind the plate) |
| `current_rating_a` | 6 / 10 / 16 / 20 / 25 / 32 |
| `rating_w` | fan regulators and dimmers |
| `pole_config` | `SP` / `DP` / `TP` / `NA` |

**Module size needs min and max, not one integer.** `6890 07` is printed
"1/2 Module" (a range — one box serves 1 or 2), `6890 11` is "12/16 Module",
`6795 09` is "2*4 Module" (a **grid** — 2 rows of 4 = 8 modules). A `/` and a
`*` mean different things; treating them alike puts a 12-module box where a 2×4
plate belongs.

**A Legrand catalogue number does not identify the product.** Verified across all
8 folios: the 6793 series holds cover plates AND touch switches AND remote units;
6797 holds cover plates AND USB chargers AND telephone sockets; 6798 holds cover
plates AND USB chargers. Every row is classified from its printed **description**
first and its section **banner** second. (This is the opposite of Braco's lug
list, where the prefix *is* the authority — do not copy that pattern here.)

### Shared

| column | notes |
|---|---|
| `variant_tag` | pipe-separated long tail: `WITH_INDICATOR`, `ISI`, `BLDC`, `360_DEG`, `BIG`, `ANTI_BACTERIAL`, `INTERMEDIATE`, `SPECIAL_SIZE`, `LONG`, `DEEP_LID`, `MULTI_ROW`, `CODE_PRINTED_UNSPACED` |

`ANTI_BACTERIAL` is a tag, not a finish: Legrand prints it on mechanisms as well
as plates, and those plates say "Anti-Bacterial-Classic White" on the page, so
the finish is read rather than inferred.

### Commercial

| column | notes |
|---|---|
| `price_basis` | `LIST_EX_GST` / `MRP_INCL_GST` / `RATE_UNSTATED` |
| `rate` | **exactly as printed**. Blank is legal and means "listed, not priced here" |
| `rate_uom` | `per_metre` / `per_piece` / `per_coil` |
| `coil_length_m` | 90 / 180 / 1000 on `per_coil` wire |
| `rate_per_m` | **derived**: `rate / coil_length_m`, or `= rate` for per-metre conduit |
| `pack_qty` / `pack_printed` | the order multiple, and the printed string verbatim (`1/20/200`) |
| `hsn_code` | 8544 wire, 39172310 pipe, 39174000 fittings |
| `stock_status` | `STOCKED` / `MADE_TO_ORDER` / `NA` |

**`price_basis` is not decoration.** Three documents, three kinds of price:
Havells prints "List Price … as per Regular Terms & Conditions" (ex-GST, trade
discount comes off it); Legrand prints "MRP … Inclusive of all taxes including
GST"; Precision prints a bare "RATE" whose basis is not stated because the terms
page is one of the missing folios. Adding or discounting them together without
converting is the most expensive mistake available in this category. An
`ex_gst` boolean cannot express this, which is why it does not exist here even
though `termination-master` has one.

**`rate_per_m` is the number the downstream actually consumes.** The team's
calculation workbook types it by hand as `=8300/180`; the book computes it once,
in `pwlib.rate_per_metre()`, so `append_catalog`, `validate_payload` and
`spot_check` cannot disagree. Left **unrounded** so it compares equal to the
workbook's own arithmetic; the finders round for display only.

### Version and audit

| column | notes |
|---|---|
| `effective_date` | `YYYY-MM-DD` |
| `date_basis` | `PRINTED_WEF` / `PDF_METADATA` / `FILENAME` / `TEAM_WORKBOOK` / `USER_STATED` / `ASSUMED` |
| `source_kind` | `PRICE_LIST_PDF` / `TEAM_WORKBOOK` / `VENDOR_QUOTE` |
| `source_pdf` / `source_page` | where it was read from |
| `ingested_at` | timestamp |
| `superseded` / `superseded_by` | set by `recompute_supersede.py` |
| `notes` | free text; carries every flagged oddity |

**`date_basis` exists because two of the three loaded lists print no effective
date at all.** Legrand is dated 2026-04-01 from the team's own rev01 workbook
heading; Precision is dated 2026-07-30 on the user's instruction, with the
rejected filename and metadata clues recorded in `notes`. An inferred date must
never be indistinguishable from a printed one.

## `brands` — the register

`canonical_name`, `aliases`, `has_price_list`, `latest_effective`,
`item_classes`, `price_basis`, `notes`.

Everything but the name, aliases and notes is refreshed **from the catalog** by
`recompute_supersede.py` — never hand-maintained. `upsert_brands.py` is the only
sanctioned writer for the rest, and the only way to register a brand that has no
catalog rows yet.

**BEC and AKG are deliberately absent.** Their absence from this sheet *is* the
record that metal conduit is out of scope.

## `ingestion_log` — one row per ingest

`log_id`, `brand`, `original_filename`, `archived_path`, `effective_date`,
`date_basis`, `catalog_rows`, `ingested_at`, `price_basis`, `source_kind`,
`notes`. Read it with `report_ingestion_log.py`.

## What is deliberately NOT here

- **No discounts sheet.** Standing user instruction (set 2026-07-27 for the
  termination category, carried here): trade terms move per job and per
  negotiation, so a stored discount goes stale silently and quotes a wrong net
  at full confidence. Every `rate` is the printed price; a discount is passed at
  query time and never persisted.
- **No `point_kits` sheet.** The SOP's expansion rules (one 4-way junction per
  point, one saddle per metre, one bend per 5 m, one coupler per 3 m, and the
  switch kit per point type) belong to the point-rate builder, which is a
  separate skill and out of scope. `pwlib.ensure_sheet()` makes adding a sheet
  later an append rather than a migration, so there is nothing to reserve.
