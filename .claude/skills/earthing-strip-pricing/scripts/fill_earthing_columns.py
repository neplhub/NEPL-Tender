"""fill_earthing_columns.py -- add the earthing block to a BOQ, in place.

    python fill_earthing_columns.py "<boq.xlsx>" "<master>"
    python fill_earthing_columns.py "<boq.xlsx>" "<master>" --anchors-only
    python fill_earthing_columns.py "<boq.xlsx>" "<master>" --sheet "10.1 NON-CR ELECTRICAL" \
        --report "<abs>/earthing/earthing-pricing-report.md"

  --sheet         one tab; default is every tab that has a DESCRIPTION header
  --basis KG      the whole job is quoted by weight
  --as-of         price at the rates in force on a past date
  --anchors-only  run the gate and stop, writing nothing
  --no-format     write the values without styling them
  --no-backup     skip the timestamped copy (not advised)

The block is written past the last used column, and on a re-run it is found by
its own header and overwritten IN PLACE. That is deliberate: appending instead
would put this run's block after the previous run's, duplicating it every time.
"""

import os
import shutil
import sys
from datetime import datetime

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calc_earthing as CALC  # noqa: E402
import earthlib as EL  # noqa: E402
import earthprice as EP  # noqa: E402

# The palette already on these sheets, taken from the triage and gland blocks
# rather than re-invented, so the earthing block looks like its neighbours.
HDR_BG, HDR_FG = "1F3864", "FFFFFF"
AMBER_BG, AMBER_FG = "FCE5CD", "7F4F00"

_WIDTHS = [16, 9, 10, 11, 13, 10, 14, 12, 80]   # one per EP.OUT_HEADERS


def _arg(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def grid_of(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]


def measure_width(grid):
    """Across ALL rows, not just the header.

    A sheet whose header stops short of its data would otherwise get its own
    columns overwritten -- the mistake the panel skill documents.
    """
    w = 0
    for row in grid:
        for c, v in enumerate(row):
            if v not in (None, ""):
                w = max(w, c + 1)
    return w


def find_block_start(grid, hdr_row, width):
    """-> (start_col, old_span or None), matching every header ever written."""
    ours = {EL.norm_text(h) for h in EP.ALL_OUR_HEADERS}
    hit = [c for c, v in enumerate(grid[hdr_row]) if EL.norm_text(v) in ours]
    if hit:
        return min(hit), (min(hit), max(hit))
    return width, None


def price_sheet(grid, book, job_basis=None, as_of=None):
    """-> (hdr, [(row_index, verdict, description)]) or (None, [])."""
    hdr = EP.find_header(grid)
    if not hdr:
        return None, []
    out = []
    for r, desc, uom, qty, ctx in EP.walk(grid, hdr):
        v = EP.price_row(desc, uom, qty, ctx, book,
                         job_basis=job_basis, as_of=as_of)
        out.append((r, v, desc))
    return hdr, out


def write_block(ws, grid, hdr, results, do_format=True):
    width = max(measure_width(grid), hdr["width"])
    start, old_span = find_block_start(grid, hdr["row"], width)

    head_fill = PatternFill("solid", fgColor=HDR_BG)
    head_font = Font(bold=True, color=HDR_FG)
    amber_fill = PatternFill("solid", fgColor=AMBER_BG)
    amber_font = Font(color=AMBER_FG)
    plain_fill, plain_font = PatternFill(fill_type=None), Font()

    # Clear an earlier run's block entirely, including any columns it had that
    # this one does not. Values AND styling -- an orphaned amber fill on an
    # empty column reads as a flagged row that is not there.
    if old_span:
        lo, hi = old_span
        for r in range(hdr["row"] + 1, ws.max_row + 1):
            for c in range(lo + 1, hi + 2):
                cell = ws.cell(row=r, column=c)
                cell.value = None
                cell.fill, cell.font = plain_fill, plain_font

    for i, h in enumerate(EP.OUT_HEADERS):
        c = ws.cell(row=hdr["row"] + 1, column=start + i + 1, value=h)
        if do_format:
            c.fill, c.font = head_fill, head_font
            c.alignment = Alignment(horizontal="center", vertical="center",
                                    wrap_text=True)
            ws.column_dimensions[get_column_letter(start + i + 1)].width = \
                _WIDTHS[i]

    qty_letter = get_column_letter(hdr["qty"] + 1) if hdr["qty"] is not None \
        else None
    final_letter = get_column_letter(start + EP.FINAL_COL + 1)

    for r_idx, v, _desc in results:
        vals = EP.verdict_values(v)
        pct = EP.conf_pct(v)
        flag = do_format and (v["status"] == "REVIEW"
                              or (pct is not None and pct < 90))
        row_no = r_idx + 1
        for i, val in enumerate(vals):
            # Amount is a live formula over the sheet's own QTY cell, guarded
            # by ISNUMBER. It shows NOTHING until there is a real quantity --
            # this BOQ writes "U/R" in the quantity column on many lines, and
            # a bare rate*qty would render Rs 0 there. "Not quantified yet"
            # must never look like "free".
            if i == EP.AMOUNT_COL:
                if qty_letter and v["status"] == "PRICED":
                    val = (f'=IF(ISNUMBER({qty_letter}{row_no}),'
                           f'{final_letter}{row_no}*{qty_letter}{row_no},"")')
                else:
                    val = None
            elif i in EP.FORMULA_COLS:
                # The calculation IS the cell (user, 2026-07-30) -- the team's
                # own sheet writes `=125*8*8*85/1000` in its Final Rate column,
                # so the working is visible in the formula bar and the cell
                # still shows 680.00. A KG-basis row has no formula to show:
                # the per-kg rate is the rate, and it stays a plain number.
                val = v.get(EP.FORMULA_COLS[i]) or val
            c = ws.cell(row=row_no, column=start + i + 1, value=val)
            if do_format:
                c.alignment = Alignment(vertical="top",
                                        wrap_text=(i == len(vals) - 1))
                if i in EP.MONEY_COLS:
                    c.number_format = "#,##0.00"
                if flag:
                    c.fill, c.font = amber_fill, amber_font

    # The caveat, ONCE, under the block instead of on every row (user, 2026-07-30
    # -- a 100% row shows no reason). It still has to be somewhere on the sheet:
    # every Final Rate here is bare material, and "Rs 3,780/Mtr" must never be
    # picked up as the finished job. Inside our own columns, so the clear step
    # above removes it on a re-run like everything else we write.
    if results:
        # results carry 0-based grid indices; row_no is r + 1, so +3 leaves one
        # blank row between the last priced line and the note.
        note_row = max(r for r, _v, _d in results) + 3
        nc = ws.cell(row=note_row, column=start + 1,
                     value=EL.MATERIAL_ONLY_NOTE.capitalize() + ". Ex-GST.")
        if do_format:
            nc.font = Font(italic=True, size=9)
            nc.alignment = Alignment(vertical="top", wrap_text=False)
    return start, old_span


def write_report(path, master, target, per_sheet, anchor_rc):
    lines = [f"# Earthing strip pricing -- {os.path.basename(target)}", "",
             f"Priced against `{os.path.basename(master)}` on "
             f"{datetime.now().strftime('%Y-%m-%d %H:%M')}.", "",
             f"**{EL.MATERIAL_ONLY_NOTE.capitalize()}.** All rates ex-GST.", ""]

    for sheet, results in per_sheet.items():
        priced = [(r, v, d) for r, v, d in results if v["status"] == "PRICED"]
        review = [(r, v, d) for r, v, d in results if v["status"] == "REVIEW"]
        na = [(r, v, d) for r, v, d in results if v["status"] == "N/A"]
        lines += [f"## {sheet}", "",
                  f"{len(priced)} priced, {len(review)} REVIEW, "
                  f"{len(na)} not an earthing strip.", ""]
        if priced:
            lines += ["### Priced", "",
                      "| Row | Description | Material | Kg/Mtr | Final Rate | "
                      "Conf | Reason |", "|---|---|---|---|---|---|---|"]
            for r, v, d in priced:
                lines.append(
                    f"| {r + 1} | {str(d).strip()[:60].replace('|', '/')} | "
                    f"{v['material']} | {EL.norm_num(v['kg_per_m'])} | "
                    f"Rs {v['final_rate']:,.2f} {v['uom']} | "
                    f"{v['confidence']} | {v['basis'].replace('|', '/')} |")
            lines.append("")
        if review:
            lines += ["### REVIEW -- earthing material this cannot price", "",
                      "| Row | Description | Why |", "|---|---|---|"]
            for r, v, d in review:
                lines.append(f"| {r + 1} | "
                             f"{str(d).strip()[:70].replace('|', '/')} | "
                             f"{v['basis'].replace('|', '/')} |")
            lines.append("")
        if na:
            lines += ["### Not an earthing strip", "",
                      "| Row | Description | Why |", "|---|---|---|"]
            for r, v, d in na:
                lines.append(f"| {r + 1} | "
                             f"{str(d).strip()[:70].replace('|', '/')} | "
                             f"{v['basis'].replace('|', '/')} |")
            lines.append("")

    lines += ["## Gate 2 -- the team's own calculation sheet", "",
              f"{'PASS' if anchor_rc == 0 else 'FAIL'}: all four rows of "
              "`Earthing Strip Calculation Method.xlsx` re-derived from their "
              "descriptions alone.", ""]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"Report -> {path}")


def main(target, master, sheet=None, job_basis=None, as_of=None,
         anchors_only=False, report=None, do_format=True, backup=True):
    book = EL.load_book(master)

    print("Gate 2 -- golden anchors")
    anchor_rc = CALC.run_anchors(book)
    print()
    if anchors_only:
        return anchor_rc
    if anchor_rc:
        print("Gate 2 failed -- nothing written.")
        return 1

    # Values for reading, formulas for writing. Loading data_only and then
    # saving would wipe every formula already in the client's workbook.
    wb_vals = openpyxl.load_workbook(target, data_only=True)
    wb = openpyxl.load_workbook(target)

    names = [sheet] if sheet else list(wb.sheetnames)
    per_sheet, touched = {}, 0

    for name in names:
        if name not in wb.sheetnames:
            print(f"  no tab named {name!r}")
            continue
        grid = grid_of(wb_vals[name])
        hdr, results = price_sheet(grid, book, job_basis, as_of)
        if hdr is None:
            continue
        interesting = [x for x in results if x[1]["status"] != "N/A"]
        if not interesting:
            print(f"  {name}: no earthing lines")
            continue
        start, old = write_block(wb[name], grid, hdr, results, do_format)
        where = (f"clearing the previous run, "
                 f"{get_column_letter(old[0] + 1)}..{get_column_letter(old[1] + 1)}"
                 if old else "past the last used column")
        priced = sum(1 for _r, v, _d in results if v["status"] == "PRICED")
        review = sum(1 for _r, v, _d in results if v["status"] == "REVIEW")
        na = len(results) - priced - review
        print(f"  {name}: block at {get_column_letter(start + 1)} ({where}) -- "
              f"{priced} priced, {review} REVIEW, {na} not an earthing strip")
        per_sheet[name] = results
        touched += 1

    if not touched:
        print("Nothing to write.")
        return 0

    if backup:
        bdir = os.path.join(os.path.dirname(target), "_backups")
        os.makedirs(bdir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        base = os.path.splitext(os.path.basename(target))[0]
        dest = os.path.join(bdir, f"{base}_{stamp}.xlsx")
        shutil.copy2(target, dest)
        print(f"Backed up -> {dest}")

    try:
        wb.save(target)
    except PermissionError:
        print(f"\nERROR: cannot write {os.path.basename(target)} -- it is open "
              "in Excel. Close it and re-run. Nothing was changed.")
        return 1
    print(f"Wrote {os.path.basename(target)}")

    if report:
        write_report(report, master, target, per_sheet, anchor_rc)

    print(f"\n{EL.MATERIAL_ONLY_NOTE.capitalize()}. Ex-GST, freight extra.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        argv[0], argv[1],
        sheet=_arg(argv, "--sheet"),
        job_basis=_arg(argv, "--basis"),
        as_of=_arg(argv, "--as-of"),
        anchors_only="--anchors-only" in argv,
        report=_arg(argv, "--report"),
        do_format="--no-format" not in argv,
        backup="--no-backup" not in argv,
    ))
