"""detect_earthing_items.py -- what WOULD be priced, and what would not.

    python detect_earthing_items.py "<boq.xlsx>" "<master>" [--sheet "<tab>"]
                                    [--basis KG] [--as-of YYYY-MM-DD] [--all]

Writes nothing. By default it lists only the lines that are earthing material
(priced or REVIEW); --all adds every line it refused and why.
"""

import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earthlib as EL  # noqa: E402
import fill_earthing_columns as FILL  # noqa: E402


def _arg(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def main(target, master, sheet=None, job_basis=None, as_of=None, show_all=False):
    book = EL.load_book(master)
    wb = openpyxl.load_workbook(target, data_only=True)
    names = [sheet] if sheet else list(wb.sheetnames)

    totals = {"PRICED": 0, "REVIEW": 0, "N/A": 0}
    walked, no_header = 0, []
    for name in names:
        if name not in wb.sheetnames:
            print(f"no tab named {name!r}")
            continue
        grid = FILL.grid_of(wb[name])
        hdr, results = FILL.price_sheet(grid, book, job_basis, as_of)
        if hdr is None:
            no_header.append(name)
            continue

        # Count EVERY line examined, before deciding what to show. Counting
        # inside the display loop reported "0 not an earthing strip" for a tab
        # where 32 lines had been read and refused -- a silent zero that looks
        # like "nothing here" instead of "nothing of ours here".
        for _r, v, _d in results:
            totals[v["status"]] = totals.get(v["status"], 0) + 1
        walked += len(results)

        interesting = [x for x in results if x[1]["status"] != "N/A"]
        to_show = results if show_all else interesting
        if not to_show:
            print(f"\n=== {name}  (header row {hdr['row'] + 1})")
            print(f"    {len(results)} lines read, none is an earthing strip")
            continue

        print(f"\n=== {name}  (header row {hdr['row'] + 1})")
        print("-" * 100)
        for r, v, desc in to_show:
            rate = (f"Rs {v['final_rate']:,.2f} {v['uom']}"
                    if v["status"] == "PRICED" else "")
            print(f"  r{r + 1:<4} {v['status']:<7} {str(desc).strip()[:52]:<52} "
                  f"{rate:>20}")
            print(f"        {v['confidence']:<8} {v['basis'][:150]}")

    print("\n" + "=" * 100)
    print(f"{walked} lines read across {len(names) - len(no_header)} tab(s): "
          f"{totals['PRICED']} priced, {totals['REVIEW']} REVIEW, "
          f"{totals['N/A']} not an earthing strip")
    if no_header:
        print(f"no DESCRIPTION header, skipped: {', '.join(no_header)}")
    print(EL.MATERIAL_ONLY_NOTE.capitalize() + ". Ex-GST.")
    print("Nothing was written.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(argv[0], argv[1],
                          sheet=_arg(argv, "--sheet"),
                          job_basis=_arg(argv, "--basis"),
                          as_of=_arg(argv, "--as-of"),
                          show_all="--all" in argv))
