"""Create an empty pricing/termination-master.xlsx.

    python init_termination_master.py "<abs>/pricing/termination-master.xlsx"

REFUSES to overwrite an existing master -- the real one holds ingested price
data and must only ever be changed through the ingest chain.

The SCHEMA below is deliberately re-declared standalone (not imported from
termlib) so this script can bootstrap a master with nothing else present. It
MUST stay identical to termlib.SCHEMA.
"""
import os
import sys

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

SCHEMA = {
    "catalog": [
        "part_id", "brand", "item_class", "product_family",
        "product_code", "product_code_norm", "description",
        "size_mm2", "size_max_mm2", "hole_dia_mm", "length_mm",
        "od_min_mm", "od_max_mm", "thread_standard", "thread_size",
        "gland_size_mm",
        "material", "armour_applicability", "protection_ip", "gas_group",
        "fits_code",
        "rate", "rate_uom", "pack_per_box",
        "effective_date", "source_pdf", "source_page", "ingested_at",
        "superseded", "superseded_by", "notes",
    ],
    "brands": [
        "canonical_name", "aliases", "has_price_list", "latest_effective",
        "item_classes", "notes",
    ],
    "ingestion_log": [
        "log_id", "brand", "original_filename", "archived_path",
        "effective_date", "catalog_rows", "ingested_at", "ex_gst", "notes",
    ],
    "cable_od": [
        "od_id", "cable_brand", "cores", "size_mm2", "conductor", "armour",
        "od_mm", "od_tol_mm", "source", "effective_date", "notes",
    ],
    "gland_map": [
        "map_id", "cable_brand", "cores", "size_mm2", "conductor", "armour",
        "gland_brand", "gland_kind", "gland_size_mm", "product_code",
        "resolved_code", "source", "source_row", "effective_date", "notes",
    ],
}

# Reserved and deliberately empty. Created now so that filling it later is an
# append, not a schema migration of a live price book.
#
# There is deliberately NO discounts sheet (user, 2026-07-27): trade terms are
# supplied per job at query time, never stored. See termlib.SCHEMA.
RESERVED = {"cable_od", "gland_map"}

# Seeded so it is visible from row one which makes have a list and which do
# not. The two loaded here overlap in range -- Braco sells glands as well as
# lugs -- which is exactly why `brand` sits on every catalog row.
SEED_BRANDS = [
    ("METAL CRAFT", "MCI|METAL CRAFT INDUSTRIES|MC", True, "",
     "GLAND|SHROUD",
     "glands + shrouds only in this list; they make lugs but do not price "
     "them here"),
    ("BRACO", "BRACO ELECTRICALS|BRACO ELECTRICALS (INDIA) PVT. LTD.", True,
     "", "GLAND|SHROUD|EARTH_TAG|LUG_*|END_SLEEVE|INLINE_CONNECTOR|TOOL",
     "lugs, terminals, ferrules, their own glands, and crimping tools"),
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
    reserved_fill = PatternFill("solid", fgColor="7F7F7F")
    head_font = Font(bold=True, color="FFFFFF")

    for sheet, cols in SCHEMA.items():
        ws = wb.create_sheet(sheet)
        ws.append(cols)
        fill = reserved_fill if sheet in RESERVED else head_fill
        for i, col in enumerate(cols, start=1):
            c = ws.cell(1, i)
            c.fill = fill
            c.font = head_font
            c.alignment = Alignment(horizontal="center", vertical="center")
            ws.column_dimensions[c.column_letter].width = max(12, len(col) + 2)
        ws.freeze_panes = "A2"

    ws = wb["brands"]
    for row in SEED_BRANDS:
        ws.append(list(row))

    wb.save(path)
    print(f"Created {path}")
    print(f"  sheets: {', '.join(SCHEMA)}")
    print(f"  reserved (empty until stage two): {', '.join(sorted(RESERVED))}")
    print(f"  seeded {len(SEED_BRANDS)} brands")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
