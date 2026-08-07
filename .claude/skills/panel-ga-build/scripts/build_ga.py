"""build_ga.py -- add GA tabs to an EXISTING costing workbook.

    python build_ga.py "<costing.xlsx>" "<abs>/panels/_ga" \
        [--schedule "<feeder-schedule.json>"] [--no-fill] [--no-format]

The normal path is panel-costing-build generating costing + GA together;
this standalone covers the jobs built before GA existed, and re-generation
after a schedule edit. It needs the job's feeder-schedule.json (found
automatically in the job folder's input/ or CLIENT DETAIL/ if --schedule is
not given).

For each panel in the schedule whose costing tab exists in the workbook:
  * plan_ga -> a GA tab inserted immediately AFTER the costing tab
    (an existing GA tab of the same name is replaced in place);
  * the costing tab's GENERAL rows (enclosure kg, busbar kg, wiring,
    BB labour) get live links to the GA tab -- ONLY where the cells are
    empty or already carry our own GA link. A hand-filled number is never
    overwritten (--no-fill skips the costing tab entirely).

Never touches any other cell. Writes in place; keep Excel closed.
"""

import argparse
import json
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gafmt  # noqa: E402
import galib as GA  # noqa: E402


def find_schedule(xlsx_path):
    """The job layout puts the schedule beside the costing output."""
    job = os.path.dirname(os.path.dirname(os.path.abspath(xlsx_path)))
    for sub in ("input", "CLIENT DETAIL", "."):
        p = os.path.join(job, sub, "feeder-schedule.json")
        if os.path.exists(p):
            return p
    return None


def general_rows(ws):
    """(row, kind) for every GENERAL row that carries a GA-derived quantity."""
    out, in_gen = [], False
    for r in range(1, ws.max_row + 1):
        b = ws.cell(r, 2).value
        t = GA.norm_text(b)
        if t.startswith("GENERAL"):
            in_gen = True
            continue
        if in_gen and t:
            kind = GA.classify_general_item(b)
            if kind:
                out.append((r, kind))
    return out


def _is_ours(v, gname):
    return isinstance(v, str) and v.startswith("=") and gname in v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("ga_dir")
    ap.add_argument("--schedule")
    ap.add_argument("--no-fill", action="store_true",
                    help="add GA tabs only; leave the costing tabs untouched")
    ap.add_argument("--no-format", action="store_true")
    args = ap.parse_args()

    sched_path = args.schedule or find_schedule(args.xlsx)
    if not sched_path:
        print("no feeder-schedule.json found -- pass --schedule")
        sys.exit(2)
    with open(sched_path, encoding="utf-8") as fh:
        sched = json.load(fh)
    gm = GA.load_ga(args.ga_dir)

    wb = openpyxl.load_workbook(args.xlsx)
    issues = []
    for panel in sched["panels"]:
        tab = panel["name"][:31]
        if tab not in wb.sheetnames:
            print(f"  {tab}: no such tab -- skipped")
            continue
        model = GA.plan_ga(panel, gm)
        issues.extend(model["issues"])
        matrix, spec = GA.ga_matrix(model)
        gname = GA.ga_tab_name(tab)

        if gname in wb.sheetnames:
            del wb[gname]
        gws = wb.create_sheet(gname, index=wb.sheetnames.index(tab) + 1)
        for line in matrix:
            gws.append(line)
        if not args.no_format:
            gafmt.apply(gws, spec)
        print(f"  {tab}: GA tab written "
              f"({model['layout']['h_mm']:.0f}x{model['layout']['w_mm']:.0f}"
              f"x{model['layout']['d_mm']:.0f}, "
              f"AL {model['totals']['al_kg']} kg, "
              f"wiring Rs.{model['totals']['wiring']:g})")

        if args.no_fill:
            continue
        ws = wb[tab]
        filled = skipped = 0
        cmap = GA.ga_cellmap(model)  # positions computed per sheet
        for r, kind in general_rows(ws):
            qty_c, net_c = ws.cell(r, 6), ws.cell(r, 11)
            links = {
                "enclosure": ("enclosure_kg", "fab_rate"),
                "busbar_AL": ("al_kg", "al_rate"),
                "busbar_CU": ("cu_kg", "cu_rate"),
                "busbar": (("al_kg", "al_rate") if model["material"] == "AL"
                           else ("cu_kg", "cu_rate")),
                "wiring": (None, "wiring_total"),
                "bb_labour": (None, "bb_labour"),
            }[kind]
            qty_key, net_key = links
            for c, key, fixed in ((qty_c, qty_key, 1), (net_c, net_key, None)):
                if key is None:
                    if fixed and c.value in (None, ""):
                        c.value = fixed  # WIRING/BB LABOUR qty = 1 LOT
                    continue
                if c.value in (None, "") or _is_ours(c.value, gname):
                    tgt = cmap[key]
                    c.value = tgt[1] if isinstance(tgt, tuple) \
                        else GA.ga_ref(tab, tgt)
                    filled += 1
                else:
                    skipped += 1  # a hand-filled number is never overwritten
        print(f"      GENERAL links: {filled} filled, {skipped} left alone")

    wb.save(args.xlsx)
    print(f"  saved {args.xlsx}")
    if issues:
        print(f"  {len(issues)} open question(s):")
        for i in issues:
            print(f"    - {i}")


if __name__ == "__main__":
    main()
