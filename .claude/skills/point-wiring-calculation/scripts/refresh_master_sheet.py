"""refresh_master_sheet.py -- keep the MasterPricingSheet current against the price book.

    python refresh_master_sheet.py <MasterPricingSheet.xlsx> <point-wiring-master.xlsx> \
        [--out <refreshed.xlsx>] [--add-missing]

Reports, for every code the team pinned: whether it still exists in the book, and
whether its MRP has moved. Proposes the rows the sheet is missing, which is what
keeps the fan / bell / exhaust / AC points priceable.

It PROPOSES; it does not silently pick. Asking the book for "fan regulator" returns
14 candidates across finishes and module sizes -- pinning the one the team buys is
the sheet's job, which is exactly why the sheet is the rate authority.

Never writes into the team's own file. `--out` produces a standalone workbook.
"""
from __future__ import annotations

import sys

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

import mastersheet as MS
import pwlib as PW

# The rows the sheet needs before the four house standard point types can price.
# Each code was matched against the team's own workbook figures, so these are
# reconciled, not guessed:
#   679240 = 1,340  <- the sheet's column is "2M Fan regulator MRP"; the 1M part
#                      (679239) is Rs 1,168 and is a different product
#   679220 =   326  <- "6A - Bell Push - 1 Way - 1 Module"
#   679235 =   278  <- "6A - Socket - with Shutter - 3 Pin - ISI - 2 Module"
#   679214 =   838  <- the SOP says a 25A DP switch, but LEGRAND'S RANGE HAS NO 25A.
#                      The team's own block prices a 20A DP, which is this part.
PROPOSED = [
    ("FAN_REGULATOR", "Switch & accessories", "Switch-socket",
     "2M Fan regulator 100W", "679240", "Legrand",
     "2 Module, 100 W, ISI. The 1 Module part 679239 is Rs 1,168 -- a different "
     "product; the sheet's own column is headed '2M Fan regulator'."),
    ("BELL_PUSH", "Switch & accessories", "Switch-socket",
     "6A Bell push 1M", "679220", "Legrand",
     "6A Bell Push, 1 Way, 1 Module."),
    ("SOCKET_6A", "Switch & accessories", "Switch-socket",
     "6A socket 2M", "679235", "Legrand",
     "6A Socket with Shutter, 3 Pin, ISI, 2 Module."),
    ("SWITCH_DP", "Switch & accessories", "Switch-socket",
     "20A DP switch 2M", "679214", "Legrand",
     "SOP says a 25A DP switch but Legrand's Myrius range has no 25A -- 20A DP "
     "with indicator, 2 Module, is what the team's own block prices. CONFIRM."),
    # Needed by the module-count rule: a point's plate and box are sized by adding
    # up the modules of its devices, so every standard size must be resolvable.
    # All ten codes and rates are the team's own, off the Vadodara project sheet.
    ("SWITCH_16A", "Switch & accessories", "Switch-socket",
     "16A switch w/ Indicator 1M", "679211", "Legrand", "16A, 1 Way, with Indicator."),
    ("SOCKET_16A", "Switch & accessories", "Switch-socket",
     "6/16A socket 2M", "679230", "Legrand", "6/16A Socket with Shutter, ISI."),
    ("PLATE_4M", "Switch & accessories", "Switch-socket",
     "4m plate", "679504", "Legrand", "Cover Plate, 4 Module."),
    ("PLATE_6M", "Switch & accessories", "Switch-socket",
     "6m plate", "679506", "Legrand", "Cover Plate, 6 Module."),
    ("PLATE_8M", "Switch & accessories", "Switch-socket",
     "8m plate", "679508", "Legrand", "Cover Plate, 8 Module."),
    ("PLATE_12M", "Switch & accessories", "Switch-socket",
     "12m plate", "679512", "Legrand", "Cover Plate, 12 Module."),
    ("BOX_4M", "Switch & accessories", "Switch-socket",
     "4m metal box", "689009", "Legrand", "Metal Flush Box, 4 Module."),
    ("BOX_6M", "Switch & accessories", "Switch-socket",
     "6m metal box", "689010", "Legrand", "Metal Flush Box, 6 Module."),
    ("BOX_8M", "Switch & accessories", "Switch-socket",
     "8m metal box", "689042", "Legrand", "Metal Flush Box, 8 Module."),
    ("BOX_12M", "Switch & accessories", "Switch-socket",
     "12m metal box", "689011", "Legrand", "Metal Flush Box, 12/16 Module."),
    # The sheet's wire table stops at 4 sq.mm; Test 1's mains run to 6 (650 RM of
    # "2 Wire x 6.0 sqmm with 2.5 mm earth wire"). Unlike a fan regulator -- 14
    # candidates, which is why pinning is the sheet's job -- a WIRE is settled by
    # its family and size alone: the book holds exactly one 6 sq.mm part in each
    # family, so there is nothing to choose. Both are added because the gap is
    # symmetric and a plain-FR 6 mm run hits the same wall.
    ("WIRE_FR_LSH_6", "Wire", "FRLS wire", "6 Sqmm", "WSFFFN…L16X07", "Havells",
     "Havells prints this family as FR-LSH; Rs 31,675 per 180 m coil."),
    ("WIRE_FR_6", "Wire", "FR wire", "6 Sqmm", "WSFFDN...L16X07", "Havells",
     "Havells prints this family as FR; Rs 30,440 per 180 m coil."),
]

# Codes the team typed that do not exist in any loaded price list, with the one
# part that does. Only ever a correction where the book leaves NO ambiguity.
CODE_FIXES = {
    "PRCB 251L": ("PRCB 251DL",
                  "PRCB 251L is not a part in any loaded list; PRCB 251DL is the "
                  "only 25 mm 1-way box in the book (deep terminal, Rs 46.50)"),
}

_COLUMNS = ["Category", "Sub-category", "Description", "Code", "MRP", "Action",
            "Make", "Remark"]
_HDR_FILL = PatternFill("solid", fgColor="FF00B0F0")


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    src, bookpath = argv[1], argv[2]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    add_missing = "--add-missing" in argv or out is not None

    book = MS.load_book(bookpath)
    table = MS.load(src, book=book)

    print(f"MasterPricingSheet : {table.source}")
    print(f"price book         : {bookpath} ({len(book)} live parts)\n")

    moved, gone, fine = [], [], 0
    for rate in table.rows:
        if not rate.code:
            continue
        rec = book.get(PW.norm_code(rate.code))
        if rec is None:
            gone.append(rate)
            continue
        cur = MS.money(rec.get("rate_per_m") if rec.get("rate_per_m") not in (None, "")
                       else rec.get("rate"))
        if cur is None or rate.mrp is None:
            continue
        if abs(cur - rate.mrp) > 0.005:
            moved.append((rate, cur))
        else:
            fine += 1

    print(f"{fine} figure(s) unchanged")
    if moved:
        print(f"\n{len(moved)} figure(s) have MOVED:")
        for rate, cur in moved:
            pct = (cur - rate.mrp) / rate.mrp * 100 if rate.mrp else 0
            print(f"  {rate.description[:30]:30} {rate.code:14} "
                  f"{rate.mrp:10.4f} -> {cur:10.4f}  {pct:+6.1f}%")
    if gone:
        print(f"\n{len(gone)} code(s) NOT IN THE BOOK -- check the code:")
        for rate in gone:
            print(f"  {rate.description[:30]:30} {rate.code}")

    missing = [p for p in PROPOSED if p[0] not in table.by_role]
    if missing:
        print(f"\n{len(missing)} role(s) missing -- the fan / bell / exhaust / AC "
              f"points cannot price without these:")
        for role, _cat, _sub, desc, code, make, note in missing:
            rec = book.get(PW.norm_code(code))
            mrp = MS.money(rec.get("rate")) if rec else None
            print(f"  {role:16} {code:8} {('-' if mrp is None else f'{mrp:9.2f}')}  "
                  f"{desc}")
            print(f"                   {note}")

    if not out:
        print("\n(report only -- nothing written; pass --out to build a refreshed copy)")
        return 0

    # --- write a standalone refreshed sheet. Never touches the team's own file.
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "MasterPricingSheet"
    ws.cell(1, 1, "POINT WIRING MATERIAL").font = Font(bold=True, size=12)
    for i, h in enumerate(_COLUMNS, start=1):
        c = ws.cell(2, i, h)
        c.font = Font(bold=True)
        c.fill = _HDR_FILL
        c.alignment = Alignment(horizontal="center", vertical="center")

    r = 3
    # Dedup on the SOURCE ROW, never on the role. One sheet row can fill two roles
    # ("1/2m metalbox" is both BOX_1M and BOX_2M) so it appears twice in
    # `table.rows`. Deduping on the role instead picks whichever came FIRST in the
    # sheet -- and the Rs 40 vendor-inquiry placeholders sit ABOVE the real
    # Precision prices, so saddle/bend/coupler/JB all silently reverted to Rs 40.
    # The writer must not re-implement winner selection: emit every row and let
    # `load()` apply `_wins()` on the way back in.
    seen = set()
    for rate in table.rows:
        if rate.row in seen:
            continue
        seen.add(rate.row)
        code, fixnote = rate.code, None
        if code and code in CODE_FIXES:
            code, fixnote = CODE_FIXES[code]
        rec = book.get(PW.norm_code(code)) if code else None
        cur = None
        if rec:
            cur = MS.money(rec.get("rate_per_m")
                           if rec.get("rate_per_m") not in (None, "") else rec.get("rate"))
        note = rate.remark or ""
        if fixnote:
            note = "CODE CORRECTED: " + fixnote
        elif rec is None and code:
            note = f"code {code} is not in the price book -- check the code"
        elif cur is not None and rate.mrp is not None and abs(cur - rate.mrp) > 0.005:
            note = f"refreshed from {rate.mrp:g} against the price book"
        # Category and Sub-category must survive the round trip: the wire FAMILY
        # (FR vs FR-LSH) is read off the Sub-category, so blanking it here silently
        # unroutes every wire row.
        for i, v in enumerate([rate.category, rate.subcategory,
                               rate.description, code,
                               cur if cur is not None else rate.mrp, rate.action.title(),
                               rate.make, note], start=1):
            ws.cell(r, i, v)
        r += 1

    if add_missing:
        for role, cat, sub, desc, code, make, note in missing:
            rec = book.get(PW.norm_code(code))
            # PER METRE for anything sold by the coil -- the same rule the refresh
            # path above uses, and the sheet's own wire rows follow (2.5 sq.mm FR
            # is 76.0833, not the 13,695 coil). Taking `rate` blindly wrote 31,675
            # into a column the engine reads as Rs/m: a 180x error that would have
            # quoted 650 m of 6 sq.mm at about 61 million rupees. Harmless while
            # every proposed row was a per-piece Legrand part; wrong the moment a
            # wire is proposed.
            mrp = None
            if rec:
                per_m = rec.get("rate_per_m")
                mrp = MS.money(per_m if per_m not in (None, "") else rec.get("rate"))
            for i, v in enumerate([cat, sub, desc, code, mrp, "Pricelist", make,
                                   "PROPOSED, not yet confirmed by the team. " + note],
                                  start=1):
                ws.cell(r, i, v)
            r += 1

    for i, w in enumerate([22, 18, 34, 14, 12, 14, 12, 70], start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    ws.freeze_panes = "A3"
    wb.save(out)
    print(f"\nwrote {out} ({r - 3} rows"
          + (f", including {len(missing)} PROPOSED" if add_missing and missing else "")
          + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
