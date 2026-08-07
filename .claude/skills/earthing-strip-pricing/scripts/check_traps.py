"""check_traps.py -- Gate 3. Every line in the team's real BOQ that LOOKS like
an earthing strip, checked against where it should actually land.

    python check_traps.py "<abs>/tenders/incoming/BOQ of electrical.xlsx" "<master>"

These sixteen rows are the whole reason this skill has a classifier at all.
Each one was found by reading the team's own workbook, and each one would be
priced wrongly by anything that simply looked for two numbers near the word
"earthing". The worst is row 41 of the CR sheet -- 270 metres of LADDER CABLE
TRAY described as "300 x 100mm Size for TUM Earthing".

Keyed on (sheet, row) against this specific workbook. If the BOQ is ever
re-saved with rows inserted, re-derive the numbers rather than nudging them.
"""

import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earthlib as EL  # noqa: E402
import fill_earthing_columns as FILL  # noqa: E402

NON_CR = "10.1 NON-CR ELECTRICAL"
CR = "10.2 CR ELECTRICAL"

# (sheet, excel row) -> (expected status, what it really is)
TRAPS = {
    (NON_CR, 333): ("N/A", "copper-bonded earth electrode, sold each"),
    (NON_CR, 334): ("N/A", "copper plate electrode, three dimensions"),
    (NON_CR, 335): ("REVIEW", "EBS: 50x6 copper but a fixed 600mm and a box"),
    (NON_CR, 337): ("PRICED", "50x6 mm Copper earth flat -- a real strip"),
    (NON_CR, 338): ("PRICED", "25x6 mm Copper earth flat -- a real strip"),
    (NON_CR, 344): ("N/A", "flexible earthing wire, priced from cable lists"),
    (NON_CR, 347): ("N/A", "exothermic welding -- job work"),
    (NON_CR, 349): ("N/A", "crocodile clamp with flexible cable"),
    (NON_CR, 352): ("N/A", "CU Flat 25x4 -- lightning protection"),
    (NON_CR, 356): ("N/A", "air-terminal base naming 'flat 25 x 3' in passing"),
    (NON_CR, 361): ("N/A", "CU Flat 25x4 buried -- lightning protection"),
    (NON_CR, 363): ("N/A", "CU Flat 25x4 down conductor -- lightning"),
    (CR, 41): ("N/A", "LADDER CABLE TRAY sized 300 x 100mm 'for TUM Earthing'"),
    (CR, 47): ("REVIEW", "EBS assembly again"),
    (CR, 48): ("PRICED", "25x3 mm Copper flat -- a real strip"),
    (CR, 50): ("N/A", "Earthing Junction Box"),
}


def main(boq, master):
    book = EL.load_book(master)
    wb = openpyxl.load_workbook(boq, data_only=True)

    print("Gate 3 -- the traps in the team's own BOQ")
    print("-" * 92)
    bad = 0
    for sheet in sorted({s for s, _r in TRAPS}):
        if sheet not in wb.sheetnames:
            print(f"  MISS no tab named {sheet!r}")
            bad += sum(1 for s, _r in TRAPS if s == sheet)
            continue
        grid = FILL.grid_of(wb[sheet])
        _hdr, results = FILL.price_sheet(grid, book)
        by_row = {r + 1: (v, d) for r, v, d in results}
        for (s, rn), (want, what) in sorted(TRAPS.items()):
            if s != sheet:
                continue
            if rn not in by_row:
                print(f"  FAIL {sheet[:6]} r{rn:<4} not walked at all "
                      f"-- {what}")
                bad += 1
                continue
            v, _d = by_row[rn]
            ok = v["status"] == want
            bad += 0 if ok else 1
            print(f"  {'OK  ' if ok else 'FAIL'} {sheet[:6]} r{rn:<4} "
                  f"{v['status']:<7} (want {want:<6}) {what}")
            if not ok:
                print(f"       got: {v['basis'][:80]}")
    print("-" * 92)
    print(f"{len(TRAPS) - bad}/{len(TRAPS)} trap rows land where they should")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
