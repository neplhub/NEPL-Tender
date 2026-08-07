"""init_earthing_master.py -- create the earthing price book, once.

    python init_earthing_master.py "<abs>/pricing/earthing-master.xlsx"

Refuses to overwrite an existing book. Delete it by hand if you really mean to
start over -- the rate history lives in it and cannot be rebuilt from anywhere
else.

The SCHEMA and the seed rows below are deliberately re-declared standalone
(not imported from earthlib) so this script can bootstrap a book with nothing
else present. They MUST stay identical to earthlib.SCHEMA / earthlib.SEED_*.
"""

import os
import sys
from datetime import datetime

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

SCHEMA = {
    "materials": [
        "material_id", "material_code", "material_name", "density_factor",
        "aliases", "standard_sizes_mm", "added_date", "source", "notes",
    ],
    "rates": [
        "rate_id", "material_code", "rate_per_kg", "rate_uom",
        "effective_date", "source", "ex_gst",
        "superseded", "superseded_by", "notes",
    ],
    "methods": [
        "method_code", "applies_to", "uom_in", "uom_out",
        "formula_text", "expression", "worked_example", "notes",
    ],
    "change_log": [
        "log_id", "action", "material_code", "old_rate", "new_rate",
        "effective_date", "source", "changed_at", "notes",
    ],
}

# Two materials, as instructed (user, 2026-07-30). Hot Dip GI is an ALIAS of
# GI, not a third material -- it is priced as GI, and the output still prints
# it as the line stated it. Adding a third material later is one row here plus
# one rate row; nothing in the engine is keyed to there being exactly two.
SEED_MATERIALS = [
    ("COPPER", "Copper", 9,
     "CU|CU.|COPPER|COPER|CU FLAT|COPPER FLAT|ELECTROLYTIC COPPER|"
     "TINNED COPPER|TC",
     "25x3|25x4|25x6|40x6|50x6|125x8",
     "Earthing Strip Calculation Method.xlsx",
     "density factor 9 is the team's rounded figure (true copper 8.96); used "
     "as the team uses it. 'COPER' is a typo seen in the team's own BOQ."),
    ("GI", "GI", 8,
     "GI|G.I.|G I|GALVANISED IRON|GALVANIZED IRON|GALVANISED|GALVANIZED|"
     "HDGI|H.D.G.I.|HOT DIP GI|HOT DIPPED GI|HOT DIP GALVANISED|"
     "HOT DIP GALVANIZED|HOT DIP",
     "25x3|25x6|40x6|50x6|65x8|75x10|125x8",
     "Earthing Strip Calculation Method.xlsx",
     "Hot Dip GI is priced as GI (user, 2026-07-30): same density factor, same "
     "rate per kg. The output still prints the material as the line stated it. "
     "Density factor 8 is the team's rounded figure (true steel 7.85)."),
]

SEED_RATES = [
    ("COPPER", 1400, "2026-07-27",
     "Earthing Strip Calculation Method.xlsx",
     "date inferred from the file's last-saved date; the sheet prints none"),
    ("GI", 85, "2026-07-27",
     "Earthing Strip Calculation Method.xlsx",
     "date inferred from the file's last-saved date; the sheet prints none. "
     "Hot Dip GI is priced at this rate too."),
]

SEED_METHODS = [
    ("STRIP_PER_MTR", "flat earthing strip", "Mtr", "Rs/Mtr",
     "= (Width X Thickness X Density Factor X Rate of Material (Rs/KG))/1000",
     "w*t*d*r/1000",
     "50 X 6mm Cu @ Rs 1400/kg  ->  50*6*9*1400/1000 = Rs 3780 /Mtr",
     "the team's own formula, verbatim from column G of the calculation sheet. "
     "Divide by 1000 LAST, as they do."),
    ("STRIP_KG_PER_MTR", "flat earthing strip", "Mtr", "Kg/Mtr",
     "= (Width X Thickness X Density Factor)/1000",
     "w*t*d/1000",
     "50 X 6mm Cu  ->  50*6*9/1000 = 2.7 Kg/Mtr",
     "the middle of the formula above; the weight of one metre. Multiply by "
     "the length for the total weight of a line."),
    ("PER_KG_DIRECT", "any earthing material", "Kg", "Rs/Kg",
     "= Rate of Material (Rs/Kg)",
     "r",
     "25 X 3mm HDGI, 450 Kg @ Rs 85/kg  ->  Rs 38,250",
     "NO formula is run on a kilo basis (user, 2026-07-30). The per-kg rate is "
     "already the answer; multiply it by the total kilos."),
]

# Everything in this book is the material rate, ex-GST. The team's BOQ lines
# read "Supply and laying" and include welding, supports, painting, chambers
# and testing -- none of which is in these figures.
BOOK_NOTE = ("All rates are the MATERIAL rate, ex-GST. Laying, welding, "
             "supports, painting, chambers and testing are NOT included.")


def main(path):
    if os.path.exists(path):
        print(f"REFUSING: {path} already exists. "
              "Delete it by hand if you really mean to start over -- the rate "
              "history lives in it.")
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
            ws.column_dimensions[c.column_letter].width = max(14, len(col) + 2)
        ws.freeze_panes = "A2"

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    today = datetime.now().strftime("%Y-%m-%d")

    ws = wb["materials"]
    for i, (code, name, dens, aliases, sizes, src, notes) in \
            enumerate(SEED_MATERIALS, start=1):
        ws.append([f"M{i:03d}", code, name, dens, aliases, sizes,
                   today, src, notes])
    ws.column_dimensions["E"].width = 46
    ws.column_dimensions["I"].width = 70

    ws = wb["rates"]
    for i, (code, rate, eff, src, notes) in enumerate(SEED_RATES, start=1):
        ws.append([f"R{i:03d}", code, rate, "Rs/Kg", eff, src, "TRUE",
                   "FALSE", "", notes])
    ws.column_dimensions["J"].width = 70

    ws = wb["methods"]
    for row in SEED_METHODS:
        ws.append(list(row))
    ws.column_dimensions["E"].width = 64
    ws.column_dimensions["G"].width = 46
    ws.column_dimensions["H"].width = 70

    ws = wb["change_log"]
    ws.append(["L001", "CREATED", "", "", "", "", "init_earthing_master.py",
               stamp, BOOK_NOTE])
    ws.column_dimensions["I"].width = 90

    wb.save(path)
    print(f"Created {path}")
    print(f"  sheets: {', '.join(SCHEMA)}")
    print(f"  seeded {len(SEED_MATERIALS)} materials, "
          f"{len(SEED_RATES)} rates, {len(SEED_METHODS)} methods")
    print(f"  {BOOK_NOTE}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
