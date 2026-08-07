# cable-price-master.xlsx schema

One workbook, 4 sheets. Append-only data + `superseded` flags. Lookups read all
rows and filter in code — never rely on row order. Created by
`scripts/init_master.py`; column order is mirrored in `scripts/pricelib.SCHEMA`.

## Sheet `rates` — one row per (brand, variant, version)
| column | meaning | example |
|---|---|---|
| rate_id | stable unique id (auto) | `RRK-0001` |
| brand | canonical brand name | `RR Kabel` |
| product_type | `HT` \| `LT_POWER` \| `CONTROL` \| `BUILDING_WIRE` | `LT_POWER` |
| voltage_grade | canonical grade | `1.1kV` |
| conductor | `Cu` \| `Al` | `Cu` |
| insulation | `XLPE` \| `PVC` | `XLPE` |
| armour | `armoured` \| `unarmoured` | `armoured` |
| armour_type | `round_wire` \| `strip` \| `NA` | `round_wire` |
| cores | numeric (3, 3.5, 1, 4…) | `3` |
| size_mm2 | numeric sqmm | `6` |
| base_rate | Rs/meter, **EX-GST**, base sheath | `978` |
| rate_uom | always `Rs/m` (guards unit mistakes) | `Rs/m` |
| base_sheath | sheath the base rate refers to | `PVC_ST2` |
| effective_date | ISO date the list is effective | `2026-05-02` |
| ingested_at | when row was added | `2026-06-16T10:30` |
| source_pdf | archived PDF path | `pricing/price-lists/RR Kabel/RR Kabel_2026-05-02.pdf` |
| source_ref | page/table for traceability | `p1 Cu Armoured 3C` |
| superseded | `TRUE` when a newer effective_date exists for same key | `FALSE` |
| superseded_by | rate_id that supersedes it | |
| notes | free text | |

## Sheet `loading_rules` — special-construction loadings (FR/LSZH/FRLS)
Loadings vary by **sheath family AND size band**, so they are stored as rules.
| column | meaning | example |
|---|---|---|
| rule_id | auto id | `RRK-LD-0001` |
| brand | | `RR Kabel` |
| product_type | scope, or `ALL` | `LT_POWER` |
| conductor | `Cu` \| `Al` \| `ALL` (Cu and Al loadings differ!) | `Cu` |
| sheath_family | `FRLS` \| `FR-LSH` \| `LSZH` \| `FRLS-ZH` \| `FR` | `FRLS` |
| loading_kind | `percent` (only kind for now) | `percent` |
| loading_value | the % to add | `11.5` |
| size_min_mm2 | inclusive lower bound (blank = any) | `0` |
| size_max_mm2 | inclusive upper bound | `6` |
| cores_scope | core filter, or `ALL` | `ALL` |
| effective_date | | `2026-05-02` |
| source_ref | | `p1 special construction J)` |
| superseded | | `FALSE` |
| notes | e.g. "applies on base PVC rate" | |

Loaded rate = `base_rate * (1 + loading_value/100)`.

## Sheet `brands` — registry / alias map
`canonical_name, aliases (semicolon list), has_price_list, latest_effective, column_prefix`
- `column_prefix` is the label used for that brand's columns in priced BOQs.
- `aliases` lets ingestion resolve spelling variants ("Polycab " / "RR" / "RRKabel").

## Sheet `ingestion_log` — audit, one row per PDF
`log_id, brand, original_filename, archived_path, effective_date, rows_added, rules_added, ingested_at, ex_gst, notes`

## Versioning / lookups
- Ingestion is append-only; `recompute_supersede.py` marks older same-key rows
  `superseded=TRUE` after each ingest.
- Default lookup = "applicable today": greatest `effective_date <= today` among
  non-superseded matches. Old tenders stay reproducible by effective_date.
