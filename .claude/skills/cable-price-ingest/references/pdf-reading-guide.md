# Reading a cable price-list PDF into structured rows

Claude reads the PDF **visually** with the Read tool (these PDFs are wide tables
with merged headers — a Python PDF parser mangles them). Your job is to turn each
rate table into `rates` rows and each special-construction table into
`loading_rules` rows, following `normalization.md`.

## Step 1 — identify the list-level facts
- **Brand** (resolve against the `brands` alias map).
- **Effective date** — look for "w.e.f.", "Dtd", "Price List No". Convert to ISO
  (`2nd May 2026` → `2026-05-02`). If none, ASK the user; if they don't know, use
  the file's date and set `notes="effective_date assumed from file date"`.
- **GST** — these lists are **exclusive of GST**; set `ex_gst=TRUE` in the log.

## Step 2 — walk each rate table
Each power/control table is a grid of **cores (columns) × size (rows)** for a
given conductor + armour. For every populated cell emit one `rates` row:
- set `conductor`, `armour`, `armour_type` from the table's title/section,
- set `product_type` (`HT` if the section is HT/voltage>1.1kV; `CONTROL` for the
  control-cable tables; else `LT_POWER`),
- set `voltage_grade` (LT power/control = `1.1kV` unless stated; HT per the column
  header e.g. `6.6kV`),
- set `insulation` (`XLPE` for these; `PVC` only if explicitly a PVC table),
- set `base_sheath` (`PVC_ST2` for standard ST2 outer sheath),
- set `cores`, `size_mm2`, `base_rate`, and a `source_ref` (page + section + cell).
- A dash / blank cell = not manufactured → **skip it** (don't write a row).

Watch the column alignment carefully on sparse rows (large sizes often omit the
2-core column). Cross-check a couple of values against the other brand to catch a
mis-aligned column before writing.

## Step 3 — extract the special-construction / loading table
Translate each "Add for FR-LSH / LSZH / FRLS" line into one or more
`loading_rules` rows with `sheath_family`, `loading_value` (%), and the size band
(`size_min_mm2`/`size_max_mm2`) it applies to. Note the base sheath it loads on.

## Step 4 — write payloads and run the scripts
Write two JSON payloads (formats in `append_rates.py` / `append_loading.py`),
then run, in order:
1. `backup_master.py`  2. `append_rates.py`  3. `append_loading.py`
4. `recompute_supersede.py`  5. `archive_pdf.py`.

Finish with a short summary: brand, effective date, rows + rules added, dupes
skipped, any cells you were unsure about.
