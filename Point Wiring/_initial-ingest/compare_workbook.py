"""Compare the team's calculation workbook against the new price book.

    python compare_workbook.py "<master>" "<Calculation sheet ....xlsx>" [--out report.md]

Not a gate -- a report. It re-derives every price the workbook has typed into its
own little reference tables and says which ones have moved, so the value of
having a versioned book is visible rather than asserted.

The mapping below is read off the workbook's WORKING sheet by hand: which cell
holds which product. It is deliberately explicit, because the workbook's layout
shifts between revisions (rev01 moved the conduit block from column I to J and
deleted four rows), so anything derived by position would silently compare the
wrong pair.
"""
import os
import sys

import openpyxl

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "point-wiring-price-ingest", "scripts"))
import pwlib as PW  # noqa: E402

# (label, workbook cell, brand, product code in the new book, what to compare)
#   "mrp"    -> the printed price, straight across
#   "per_m"  -> the workbook holds a per-metre figure; compare rate_per_m
# Read off the workbook's own row labels in column P, NOT off row position --
# the wire block starts at row 3 and the first mapping of this file guessed row 5
# and compared 1.0 sq.mm against the 2.5 sq.mm figure. Same lesson the panel
# costing sheets carry: never key on a row number.
#
# The family on each line is the one the workbook's OWN figure comes from, and it
# is not consistent: 2.5 sq.mm is priced off the FR-LSH table while every other
# size comes off plain FR, all under a heading that reads "FRLSH HAVELLS WIRE".
WIRE = [
    ("1.0 sq.mm  (FR, =5690/180)", "Q3", "HAVELLS", "WSFFDN...L11X07",
     "per_m"),
    ("1.5 sq.mm  (FR, =8300/180)", "Q4", "HAVELLS", "WSFFDN...L11X57",
     "per_m"),
    ("2.5 sq.mm  (FR-LSH, hardcoded 76.0833)", "Q5", "HAVELLS",
     "WSFFFN…L12X57", "per_m"),
    ("4.0 sq.mm  (FR, =20300/180)", "Q6", "HAVELLS", "WSFFDN...L14X07",
     "per_m"),
    ("6.0 sq.mm  (FR, =30440/180)", "Q7", "HAVELLS", "WSFFDN...L16X07",
     "per_m"),
]
# What the workbook prices that this book deliberately does NOT hold.
OUT_OF_SCOPE = [
    ("25 mm conduit (MS)", "J11", "metal conduit, brand BEC/AKG"),
    ("25 mm conduit (GI)", "I13", "metal conduit, brand BEC/AKG"),
]
CONDUIT = [
    ("25 mm conduit LMS", "I10", "PRECISION", "PRCS 25L", "per_m"),
    ("25 mm conduit MMS", "I12", "PRECISION", "PRCS 25M", "per_m"),
]
# The workbook's AKG block prices EVERY accessory at a flat 40.
ACCESSORY = [
    ("25 mm saddle", "I3", "PRECISION", "PRBS 25", "mrp"),
    ("25 mm bend", "I4", "PRECISION", "PRBN 25", "mrp"),
    ("25 mm 4-way junction box", "I5", "PRECISION", "PRCB 254L", "mrp"),
    ("25 mm coupler", "I6", "PRECISION", "PCR 25", "mrp"),
    ("25 mm 1-way junction box", "I7", "PRECISION", "PRCB 251DL", "mrp"),
    ("25 mm 2-way junction box", "I8", "PRECISION", "PRCB 252SL", "mrp"),
    ("25 mm 3-way junction box", "I9", "PRECISION", "PRCB 253L", "mrp"),
]
LEGRAND = [
    ("6A switch 1 way 1M", "Z3", "LEGRAND", "6792 00", "mrp"),
    ("6A switch 2 way 1M", "Z4", "LEGRAND", "6792 01", "mrp"),
    ("6A socket 2M", "Z5", "LEGRAND", "6792 35", "mrp"),
    ("6/16A socket 2M", "Z6", "LEGRAND", "6792 30", "mrp"),
    ("16A switch with indicator", "Z7", "LEGRAND", "6792 11", "mrp"),
    ("6A bell push 1M", "Z8", "LEGRAND", "6792 20", "mrp"),
    ("fan regulator 100 W", "Z9", "LEGRAND", "6792 40", "mrp"),
    ("20A DP AC switch", "Z10", "LEGRAND", "6792 14", "mrp"),
    ("blanking plate 1M", "Z12", "LEGRAND", "6792 76", "mrp"),
    ("1M cover plate", "AF3", "LEGRAND", "6795 01", "mrp"),
    ("2M cover plate", "AF4", "LEGRAND", "6795 02", "mrp"),
    ("3M cover plate", "AF5", "LEGRAND", "6795 03", "mrp"),
    ("1/2M metal box", "AL3", "LEGRAND", "6890 07", "mrp"),
    ("3M metal box", "AL4", "LEGRAND", "6890 08", "mrp"),
]
GROUPS = [("Havells wire, per metre", WIRE),
          ("Precision conduit, per metre", CONDUIT),
          ("Precision conduit accessories, each", ACCESSORY),
          ("Legrand Myrius, each", LEGRAND)]


def main(master, workbook, out=None):
    for p in (master, workbook):
        if not os.path.exists(p):
            print(f"ERROR: not found: {p}")
            return 1

    live = {(PW.norm_text(r.get("brand")), PW.norm_code(r.get("product_code"))): r
            for r in PW.read_sheet(master, "catalog")
            if not r.get("superseded")}
    wb = openpyxl.load_workbook(workbook, data_only=True)
    ws = wb["WORKING"]

    lines = [f"# Calculation workbook vs the point-wiring price book", "",
             f"- workbook : `{os.path.basename(workbook)}` (sheet WORKING)",
             f"- price book: `{os.path.basename(master)}`", ""]
    moved = same = missing = 0

    for title, group in GROUPS:
        lines += [f"## {title}", "",
                  "| item | workbook cell | workbook | price book | change |",
                  "|---|---|---|---|---|"]
        for label, cell, brand, code, kind in group:
            got = ws[cell].value
            r = live.get((PW.norm_text(brand), PW.norm_code(code)))
            if r is None:
                lines.append(f"| {label} | {cell} | "
                             f"{'-' if got is None else got} | "
                             f"**not in the book** | ? |")
                missing += 1
                continue
            book = r.get("rate_per_m") if kind == "per_m" else r.get("rate")
            if got in (None, ""):
                lines.append(f"| {label} | {cell} | *(blank/deleted)* | "
                             f"{float(book):,.2f} | — |")
                continue
            g, b = float(got), float(book)
            if abs(g - b) < 0.01:
                lines.append(f"| {label} | {cell} | {g:,.2f} | {b:,.2f} | "
                             "unchanged |")
                same += 1
            else:
                pct = (b - g) / g * 100.0 if g else 0.0
                lines.append(f"| {label} | {cell} | {g:,.2f} | **{b:,.2f}** | "
                             f"{pct:+.1f}% |")
                moved += 1
        lines.append("")

    lines += ["## What the workbook prices and this book deliberately does not",
              "",
              "| item | workbook cell | workbook | why not in the book |",
              "|---|---|---|---|"]
    for label, cell, why in OUT_OF_SCOPE:
        got = ws[cell].value
        lines.append(f"| {label} | {cell} | "
                     f"{'-' if got is None else f'{float(got):,.2f}'} | "
                     f"{why} -- no price list exists, so nothing here may "
                     "answer for it |")
    lines.append("")

    lines += ["## Summary", "",
              f"- **{moved}** figures have moved since the workbook was typed",
              f"- {same} are unchanged",
              f"- {missing} could not be matched to a part in the book", "",
              "Every 'price book' figure above is the printed list price, "
              "undiscounted. Note that the three suppliers print three "
              "different KINDS of price -- Havells a list price before GST, "
              "Legrand an MRP already including GST, Precision a rate whose "
              "basis the document does not state -- so they must not be "
              "compared or added without converting.", ""]

    text = "\n".join(lines)
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {out}")
    print(text)
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__)
        raise SystemExit(2)
    o = args[args.index("--out") + 1] if "--out" in args else None
    raise SystemExit(main(args[0], args[1], o))
