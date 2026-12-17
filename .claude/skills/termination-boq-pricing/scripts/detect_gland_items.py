"""Dry run: which rows are glands, what diameter, which gland, what price.

    python detect_gland_items.py "<sheet.xlsx>" "<termination-master.xlsx>" \
        [--sheet "Sheet1"] [--brand "METAL CRAFT"]

WRITES NOTHING. Run this before fill_gland_columns.py to see what it would do,
and to see the REVIEW rows before they land on the sheet.
"""
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glandlib as GL  # noqa: E402
import glandprice as GP  # noqa: E402
import termlib as TL  # noqa: E402


def read_grid(path, sheet=None):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    values = [list(r) for r in ws.iter_rows(values_only=True)]
    wf = openpyxl.load_workbook(path)[ws.title]
    formulas = [list(r) for r in wf.iter_rows(values_only=True)]
    return ws.title, GP.resolve_refs(values, formulas)


def main(target, master, sheet=None, brand=GL.DEFAULT_BRAND, thread=None):
    for p in (target, master):
        if not os.path.exists(p):
            print(f"ERROR: not found: {p}")
            return 1

    title, grid = read_grid(target, sheet)
    book = GP.load_catalog(master)
    hdr, results = GP.price_sheet(grid, book, brand=brand, job_thread=thread)
    if hdr is None:
        print("ERROR: no header row with a Description column found.")
        return 1

    b = TL.norm_text(brand)
    print(f"{os.path.basename(target)}  tab {title!r}")
    print(f"header row {hdr['row'] + 1}, {hdr['width']} columns used, "
          f"{len(results)} data rows")
    print(f"gland brand: {brand}   "
          f"({sum(1 for g in book['glands'] if TL.norm_text(g.get('brand')) == b)}"
          f" gland rows, "
          f"{sum(1 for s in book['shrouds'] if TL.norm_text(s.get('brand')) == b)}"
          f" shroud rows in the book)")
    print(f"cable diameter table: {len(book['od_rows'])} cables; "
          f"gland mapping: {len(book['gmap'])} assignments\n")

    priced = [v for _, v, _ in results if v["status"] == "PRICED"]
    review = [(v, c) for _, v, c in results if v["status"] == "REVIEW"]
    na = [v for _, v, _ in results if v["status"] == "N/A"]

    print(f"{'Sr':>3}  {'Gland':<12} {'Rate':>8}  {'OD':>6}  {'Conf':>6}  Item")
    print("  " + "-" * 96)
    for _, v, ctx in results:
        sr = str(ctx.get("sr") or "")[:3]
        desc = ctx["desc"][:46]
        print(f"{sr:>3}  {str(v['code']):<12} {str(v['rate']):>8}  "
              f"{str(v['od']):>6}  {v['confidence']:>6}  {desc}")

    print(f"\n{len(priced)} priced, {len(review)} REVIEW, {len(na)} not a gland")

    if review:
        print("\nREVIEW -- these get no gland and no rate:")
        for v, ctx in review:
            print(f"  Sr {ctx.get('sr')}: {ctx['desc'][:60]}")
            print(f"     {v['basis']}")

    low = [(v, c) for _, v, c in results
           if (GP.conf_pct(v) or 100) < 90]
    if low:
        print("\nBelow 90% -- worth your eye:")
        for v, ctx in low:
            print(f"  Sr {ctx.get('sr')} [{v['confidence']}] {v['code']}: "
                  f"{v['basis'][:150]}")

    print("\nAll rates are PRINTED LIST PRICES, ex-works. Taxes and packing "
          "extra. No discount applied.")
    return 0


def _arg(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


if __name__ == "__main__":
    argv = sys.argv[1:]
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    _gb = _arg(argv, "--gland-body")
    if _gb:
        GP.GLAND_BODY = _gb.strip().upper()
    raise SystemExit(main(argv[0], argv[1], sheet=_arg(argv, "--sheet"),
                          brand=_arg(argv, "--brand", GL.DEFAULT_BRAND),
                          thread=_arg(argv, "--thread")))
