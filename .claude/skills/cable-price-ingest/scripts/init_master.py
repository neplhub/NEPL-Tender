"""Create an empty cable-price-master.xlsx with the 4 canonical sheets and headers.

Usage:
    python init_master.py "<path to cable-price-master.xlsx>"

Safe: refuses to overwrite an existing file (so it can't wipe real data).
"""
import sys
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

SCHEMA = {
    "rates": [
        "rate_id", "brand", "product_type", "voltage_grade", "conductor",
        "insulation", "armour", "armour_type", "cores", "size_mm2",
        "base_rate", "rate_uom", "base_sheath", "effective_date", "ingested_at",
        "source_pdf", "source_ref", "superseded", "superseded_by", "notes",
    ],
    "loading_rules": [
        "rule_id", "brand", "product_type", "conductor", "sheath_family",
        "loading_kind", "loading_value", "size_min_mm2", "size_max_mm2",
        "cores_scope", "effective_date", "source_ref", "superseded", "notes",
    ],
    "brands": [
        "canonical_name", "aliases", "has_price_list", "latest_effective",
        "column_prefix",
    ],
    "ingestion_log": [
        "log_id", "brand", "original_filename", "archived_path",
        "effective_date", "rows_added", "rules_added", "ingested_at",
        "ex_gst", "notes",
    ],
}

HDR_FILL = PatternFill("solid", fgColor="1F4E78")
HDR_FONT = Font(bold=True, color="FFFFFF")


def main(path):
    import os
    if os.path.exists(path):
        print(f"REFUSING: {path} already exists. Delete it manually to re-init.")
        return 1
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for sheet, cols in SCHEMA.items():
        ws = wb.create_sheet(sheet)
        for i, col in enumerate(cols, 1):
            c = ws.cell(row=1, column=i, value=col)
            c.fill = HDR_FILL
            c.font = HDR_FONT
            c.alignment = Alignment(horizontal="center")
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = max(12, len(col) + 2)
        ws.freeze_panes = "A2"
    wb.save(path)
    print(f"Created {path} with sheets: {', '.join(SCHEMA.keys())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "cable-price-master.xlsx"))
