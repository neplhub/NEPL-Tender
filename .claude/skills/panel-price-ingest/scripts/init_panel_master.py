"""Create an empty panels/panel-master.xlsx.

    python init_panel_master.py "<abs>/panels/panel-master.xlsx"

REFUSES to overwrite an existing master -- the real one holds ingested price
data and must only ever be changed through the ingest chain.

The SCHEMA below is deliberately re-declared standalone (not imported from
panellib) so this script can bootstrap a master with nothing else present. It
MUST stay identical to panellib.SCHEMA.
"""
import os
import sys

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

SCHEMA = {
    "catalog": [
        "catalog_id", "brand", "price_list", "family", "frame",
        "model", "model_norm", "description", "mrp", "uom",
        "pole_variant", "rating_a", "poles", "icu_ka", "trip_type",
        "trip_setting", "col_label",
        "curve", "voltage", "operation", "trip_unit",
        "effective_date", "source_pdf", "source_page", "ingested_at",
        "superseded", "superseded_by", "notes",
    ],
    "adders": [
        "adder_id", "family", "base_suffix", "target_suffix", "operation",
        "amount", "effective_date", "source_page", "notes",
    ],
    "model_aliases": [
        "alias_id", "sheet_text", "model_norm", "catalog_id", "match_method",
        "evidence_rows", "confidence", "notes",
    ],
    "makes": [
        "canonical_name", "aliases", "is_schneider", "has_price_list", "notes",
    ],
    "ingestion_log": [
        "log_id", "brand", "original_filename", "archived_path",
        "effective_date", "catalog_rows", "adder_rows", "ingested_at",
        "ex_gst", "notes",
    ],
}

# Seeded so the pricing engine knows, from row one, which makes are placeholders
# (REPUTED / STD are procurement placeholders, not brands) and which have a
# price list. Only Schneider does.
SEED_MAKES = [
    ("SCHNEIDER", "SCHNEIDER ELECTRIC|SE", True, True, "the only priced make"),
    ("TEKNIC", "", False, False, "LED indication, push buttons - no price list"),
    ("ELMEX", "", False, False, "terminals - no price list"),
    ("BRACO", "", False, False, "lugs & ferruling - no price list"),
    ("SALZER", "SALZER/REPUTED", False, False, "selector/TNC switches"),
    ("SECURE", "SECURE/ELMEASURE/REPUTED|ELMEASURE", False, False, "meters, MFM"),
    ("SUBODHAN", "SUBODHAN/ REPUTED|EPCOS/SUBODHAN/REPUTED|EPCOS", False, False,
     "capacitors, reactors"),
    ("GIC", "", False, False, "timers, VMR"),
    ("REPUTED", "STD|EXCEL / REPUTED|MAKE", False, False,
     "PLACEHOLDER, not a brand - no model may be emitted"),
]


def main(path):
    if os.path.exists(path):
        print(f"REFUSING: {path} already exists. "
              "Delete it by hand if you really mean to start over.")
        return 1

    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    head_fill = PatternFill("solid", fgColor="1F4E78")
    head_font = Font(bold=True, color="FFFFFF")

    for sheet, cols in SCHEMA.items():
        ws = wb.create_sheet(sheet)
        ws.append(cols)
        for i, col in enumerate(cols, start=1):
            c = ws.cell(1, i)
            c.fill = head_fill
            c.font = head_font
            c.alignment = Alignment(horizontal="center", vertical="center")
            ws.column_dimensions[c.column_letter].width = max(12, len(col) + 2)
        ws.freeze_panes = "A2"

    ws = wb["makes"]
    for row in SEED_MAKES:
        ws.append(list(row))

    wb.save(path)
    print(f"Created {path}")
    print(f"  sheets: {', '.join(SCHEMA)}")
    print(f"  seeded {len(SEED_MAKES)} makes (only SCHNEIDER has a price list)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
