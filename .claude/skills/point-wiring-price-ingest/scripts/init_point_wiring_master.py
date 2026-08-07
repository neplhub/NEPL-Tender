"""Create an empty pricing/point-wiring-master.xlsx.

    python init_point_wiring_master.py "<abs>/pricing/point-wiring-master.xlsx"

REFUSES to overwrite an existing master -- the real one holds ingested price
data and must only ever be changed through the ingest chain.

The SCHEMA below is deliberately re-declared standalone (not imported from
pwlib) so this script can bootstrap a master with nothing else present. It MUST
stay identical to pwlib.SCHEMA.
"""
import os
import sys

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

SCHEMA = {
    "catalog": [
        "part_id", "brand", "item_class", "product_family",
        "product_code", "product_code_norm", "description",
        "size_mm2", "wire_family", "colours_available",
        "conduit_od_mm", "conduit_od2_mm",
        "conduit_grade", "conduit_material", "wall_thickness_mm",
        "ways", "box_style", "box_depth", "pack_region",
        "module_size", "module_min", "module_max", "finish",
        "current_rating_a", "rating_w", "pole_config",
        "variant_tag",
        "price_basis", "rate", "rate_uom",
        "coil_length_m", "rate_per_m",
        "pack_qty", "pack_printed", "hsn_code", "stock_status",
        "effective_date", "date_basis", "source_kind",
        "source_pdf", "source_page", "ingested_at",
        "superseded", "superseded_by", "notes",
    ],
    "brands": [
        "canonical_name", "aliases", "has_price_list", "latest_effective",
        "item_classes", "price_basis", "notes",
    ],
    "ingestion_log": [
        "log_id", "brand", "original_filename", "archived_path",
        "effective_date", "date_basis", "catalog_rows", "ingested_at",
        "price_basis", "source_kind", "notes",
    ],
}

# There is deliberately NO discounts sheet (user's standing instruction, set
# 2026-07-27 for the termination category): trade terms are supplied per job at
# query time, never stored. And no point_kits sheet -- the SOP's expansion rules
# belong to the point-rate builder, a separate skill, and `pwlib.ensure_sheet`
# makes adding a sheet later an append rather than a migration.
RESERVED = set()

# Seeded so it is visible from row one which makes have a list and which do not.
# All three sell into the SAME point, which is exactly why `brand` sits on every
# catalog row and why the three product shapes share one `catalog` sheet.
#
# BEC and AKG (MS / GI metal conduit) are deliberately NOT seeded: no price list
# exists for either, and the user's instruction (2026-07-30) is that metal
# conduit stays outside this system entirely. Their absence from `brands` is the
# record of that decision -- a query for MS or GI conduit must find nothing and
# say so, never return a figure.
SEED_BRANDS = [
    ("HAVELLS", "HAVELLS INDIA|HAVELLS INDIA LTD|HAVELLS STANDARD", True, "",
     "WIRE_SINGLE_CORE", "LIST_EX_GST",
     "single-core house wire only (FR, FR-LSH, HTR FR Home Shield). "
     "Multicore and armoured cable belong to the cable category. "
     "List price before GST; trade discount comes off it."),
    ("LEGRAND", "LEGRAND INDIA|LEGRAND MYRIUS|MYRIUS", True, "",
     "SWITCH|SOCKET|PUSH_BUTTON|FAN_REGULATOR|COVER_PLATE|BOX_*", "MRP_INCL_GST",
     "Myrius range only in the loaded excerpt -- no Arteor, Britzy, MCB, "
     "distribution board or RCCB. MRP is INCLUSIVE of all taxes including "
     "GST: never discount it as if it were an ex-GST list price."),
    ("PRECISION", "PRECISION ELECTRICAL|PRECISION PIPES", True, "",
     "CONDUIT|JUNCTION_BOX|COUPLER|REDUCER|BEND|SADDLE|LOOP_IN_BOX",
     "RATE_UNSTATED",
     "PVC conduit and fittings. The loaded excerpt is folios 02/05/07 of a "
     "~250-item book; the terms page is missing, so whether the rate is "
     "ex-GST is NOT STATED rather than assumed."),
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
    print(f"  seeded {len(SEED_BRANDS)} brands: "
          f"{', '.join(b[0] for b in SEED_BRANDS)}")
    print("  NOT seeded, on purpose: BEC / AKG metal conduit -- no price list "
          "exists and metal conduit is out of scope")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
