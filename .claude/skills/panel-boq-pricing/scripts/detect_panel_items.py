"""Dry-run front end: classify every row of a panel sheet, write nothing.

    python detect_panel_items.py "<sheet url or id>" "<panel-master.xlsx>" \
        [--tabs PCC,APFC,MCC,PDB] [--service-account PATH]

Prints the classification table (section / feeder / parent breaker / item type /
parsed spec / resolved model) so the walker can be eyeballed before any cell is
touched. Same engine as fill_panel_sheet.py -- this only forces --dry-run.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fill_panel_sheet as F  # noqa: E402
import panellib as PL  # noqa: E402
import sheetbackend  # noqa: E402


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    sheet, master = sys.argv[1], sys.argv[2]
    tabs = None
    for i, a in enumerate(sys.argv):
        if a == "--tabs":
            tabs = [t.strip() for t in sys.argv[i + 1].split(",")]
    sa = None
    for i, a in enumerate(sys.argv):
        if a == "--service-account":
            sa = sys.argv[i + 1]

    ctx = F.build_context(master)
    book = sheetbackend.open_book(sheet, sa)   # Google Sheet or local .xlsx
    if not tabs:
        tabs = [t for t in book.tab_names()
                if F.find_header(book.read_grid(t))[0] is not None]

    for tab in tabs:
        grid = book.read_grid(tab)
        hrow, cols = F.find_header(grid)
        if hrow is None:
            print(f"\n### {tab}: NO HEADER FOUND")
            continue
        print(f"\n### {tab}  (header row {hrow + 1}, cols={cols})")
        print(f"{'row':>5} | {'item':<24} | {'type':<22} | {'brand':<10} | "
              f"{'parent':<12} | {'model':<15} | {'MRP':>10} | conf")
        print("-" * 120)
        for r, kind, pay in F.walk(grid, hrow, cols):
            if kind == "feeder":
                print(f"{r + 1:>5} | -- FEEDER: {pay['feeder']}")
                continue
            model, mrp, conf, _rem = F.price_row(pay, ctx)
            brand, _ = ((None, None) if pay["exclusion"]
                        else F.route_make(pay, ctx))
            par = pay["parent"]
            ptxt = (f"{par['item_type'][:4]}/"
                    f"{par['spec'].get('rating_a') or '?'}A"
                    if par else "-")
            print(f"{r + 1:>5} | {pay['item'][:24]:<24} | "
                  f"{pay['item_type']:<22} | {(brand or '-'):<10} | "
                  f"{ptxt:<12} | {model[:15]:<15} | "
                  f"{('' if mrp is None else format(mrp, ',.0f')):>10} | {conf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
