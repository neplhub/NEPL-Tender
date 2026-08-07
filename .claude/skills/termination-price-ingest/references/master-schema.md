# termination-master.xlsx schema

Five sheets. `catalog` is the price book; `brands` and `ingestion_log` are
bookkeeping; `cable_od` maps a cable to its outside diameter and `gland_map`
holds the team's own cable→gland assignment, which together are what
turns a BOQ line into a gland. There is deliberately **no discounts sheet** —
see the end of this file.

The column order here MUST match `termlib.SCHEMA` and
`init_termination_master.py` (which re-declares it standalone so it can
bootstrap a master with nothing else present).

## `catalog` — one row per orderable part

**The grain is one thing you can order.** Where a supplier prints one product
code at three prices (inch / metric / NPT entry thread), that is three rows.
Where one line carries an SS304 and an SS316 price, that is two rows.

| column | meaning |
|---|---|
| `part_id` | our id, `MCI-00001` / `BRC-00001` |
| `brand` | canonical brand, resolved via `brands` |
| `item_class` | see the taxonomy below |
| `product_family` | the supplier's own table title, e.g. `FLAMEPROOF IIA/IIB IP66` |
| `product_code` | **the supplier's catalogue number** — the only real identity |
| `product_code_norm` | `norm_code(product_code)`, what the key hashes on |
| `description` | human-readable, built from what was printed |
| `size_mm2` | conductor size (lugs, ferrules). Lower bound if a range |
| `size_max_mm2` | upper bound when the supplier prints a size range (`4-6`) |
| `hole_dia_mm` | bolt-hole / E-BOLT diameter (lugs) |
| `length_mm` | barrel length (ferrules and sleeves), where printed |
| `od_min_mm`, `od_max_mm` | the cable-OD band a gland fits |
| `thread_standard` | `ET` (inch/BSP) / `METRIC` / `NPT` / `PG` / `NA` |
| `thread_size` | as printed: `M40`, `1 1/2"`, `PG-16` |
| `gland_size_mm` | the supplier's own gland size designation, where printed |
| `material` | `BRASS`, `BRASS_NICKEL`, `NYLON`, `SS304`, `SS316`, `CU`, `AL`, `BIMETAL`, `PVC`, `LSF`, `STEEL`, `NA` |
| `armour_applicability` | `armoured` / `unarmoured` / `NA` |
| `protection_ip` | `IP55`, `IP65`, `IP66`, `IP68` |
| `gas_group` | `IIA-IIB` / `IIC` / `NA` — flameproof glands only |
| `fits_code` | a shroud or earth tag names its parent gland's code here |
| `rate` | printed list price. **May be blank** — see below |
| `rate_uom` | `per_piece` (everything so far) |
| `pack_per_box` | packing quantity, where printed |
| `effective_date` | the list's own W.E.F. date, `YYYY-MM-DD` |
| `source_pdf`, `source_page` | provenance |
| `ingested_at` | timestamp |
| `superseded`, `superseded_by` | append-only history |
| `notes` | why a code is synthetic, printed oddities, anything flagged |

### The identity key

```
brand | item_class | product_code_norm | thread_standard | material | effective_date
```

`thread_standard` and `material` are **in the key on purpose**. Drop either and
`MCF 07` at three thread standards collapses into one row (losing two thirds of
its prices), and the SS304/SS316 pair silently becomes one part.

`recompute_supersede.py` groups on the same key minus `effective_date`.

### A blank `rate` is deliberate

*Listed but this document does not price it* is a different answer from *no such
part*. Rows printed "On Request" or "-" are ingested as real parts with no
price. Nothing downstream may read a blank rate as zero.

### Synthetic codes

Some ranges are printed with **no catalogue number at all** — Metal Craft's
whole medium-duty page is identified only by size and thread. Those rows get an
identity from `termlib.synth_code()`, marked with a leading `~`, and a `notes`
entry saying why. A `~` code is ours, not the supplier's: **it must never be
quoted on a purchase order.**

## `item_class` taxonomy

| group | classes |
|---|---|
| cable entry | `GLAND`, `SHROUD`, `EARTH_TAG`, `STOPPING_PLUG`, `REDUCER_ADAPTER` |
| crimped terminations | `LUG_RING`, `LUG_RING_INSULATED`, `LUG_FORK`, `LUG_FORK_INSULATED`, `LUG_PIN`, `LUG_TUBE`, `LUG_REDUCER`, `LUG_SNAP_ON`, `LUG_SOLDER_RING`, `LUG_ALUMINIUM`, `LUG_BIMETAL` |
| sleeves / connectors | `END_SLEEVE`, `END_SLEEVE_TWIN`, `INLINE_CONNECTOR` |
| equipment and consumables | `TOOL`, `CONSUMABLE` |

`termlib` splits these into `GLAND_SHAPED` (spec is an OD band) and `LUG_SHAPED`
(spec is size + hole), which is what `validate_payload.py` checks against —
a gland with no OD band is an error; a ring terminal with no OD band is normal.

**Shrouds are their own rows, not a column on the gland.** Metal Craft prints
the shroud rate in a column beside its gland, but the team's working sheet
counts and discounts a shroud as a separate line, so that is the grain.

## `brands`

`canonical_name`, `aliases` (pipe-separated), `has_price_list`,
`latest_effective`, `item_classes` (what that brand actually covers),
`notes`. The last three are refreshed by `recompute_supersede.py` from what is
really in the catalog — they are never hand-maintained.

## `ingestion_log`

One row per PDF: `log_id`, `brand`, `original_filename`, `archived_path`,
`effective_date`, `catalog_rows`, `ingested_at`, `ex_gst`, `notes`.
`report_ingestion_log.py` reads it.

## `cable_od`

`od_id`, `cable_brand`, `cores`, `size_mm2`, `conductor`, `armour`, `od_mm`,
`od_tol_mm`, `source`, `effective_date`, `notes`.

The missing half of choosing a gland: a gland is selected by the cable's
**outside diameter**, which no termination price list carries. Loaded from the
team's own reference workbook by `append_cable_od.py` — **the only sanctioned
writer**. Identity is the cable, not a part number:
`(cable_brand, cores, size_mm2, conductor, armour, effective_date)`.

A cable with no recorded diameter is **reported, not invented**. `find_gland.py
--cable` stops with an explanation rather than guessing: the wrong band is the
wrong gland.

Append-only, so one cable can carry a diameter from more than one reference
document. **Newest `effective_date` wins** at query time — the End Termination
Kit master (2026-07-30) puts 3.5C×95 Al armoured at 37.2 mm where the older
sheet said 34.5, and that is a different gland. Without the rule the answer
would depend on load order.

Current contents: **365 cables** from `End Termination Kit Master Sheet.xlsx`
(4–400 sq.mm in 1/2/3/3.5/4 core, Al and Cu, armoured *and* unarmoured, plus
1.5/2.5 sq.mm control cable from 2 to 61 cores), over the original 27 Polycab
rows kept as history.

## `gland_map`

`map_id`, `cable_brand`, `cores`, `size_mm2`, `conductor`, `armour`,
`gland_brand`, `gland_kind`, `gland_size_mm`, `product_code`, `resolved_code`,
`source`, `source_row`, `effective_date`, `notes`.

The team's **own finished answer**: for this cable, this gland, per kind — from
columns G–J of the End Termination Kit master. **903 rows**, Metal Craft.
`append_gland_map.py` is the only sanctioned writer.

`gland_kind` is one of `SC` / `DC` / `WP` / `FLP` — the sheet's own column
headings. It is IN the identity key because one cable has four different right
answers; `gland_brand` is in it because one maker's decision must never stand in
for another's:
`(cable_brand, cores, size_mm2, conductor, armour, gland_brand, gland_kind, effective_date)`.

**Why this is not columns on `cable_od`.** A diameter is cable physics and
answers for any gland maker; an assignment is a commercial decision against one
maker's range. Folded together, Metal Craft's codes become a property of the
cable, and no second maker could be added without rewriting the diameters. Split,
an unmapped maker is still selected by band-searching the same diameter.

The two medium-duty columns give a **size in mm**, not a code — that is how those
ranges are designated, and Metal Craft prints no part numbers on those pages at
all. `resolved_code` records which catalog row each entry resolved to, proven at
append time; for medium duty that is one of our synthetic `~` identities, which
**must never reach a purchase order**.

A row whose gland does not contain the sheet's own diameter is loaded **as the
team wrote it**, with the discrepancy in `notes` and printed as a warning.
Pricing drops such a row to 60% CONFIRM. Never corrected — this sheet exists to
record their judgment, not to be overruled by arithmetic.

## There is deliberately NO discounts sheet

On the user's instruction (2026-07-27): trade terms are supplied **per job**,
not stored. They move with each negotiation, and a stale stored discount would
quote a wrong net price at full confidence. Every `rate` in `catalog` is the
**printed list price**; `find_gland.py` and `find_lug.py` take
`--discount <pct>` at query time and state that it was not persisted.

Do not re-add this sheet.
