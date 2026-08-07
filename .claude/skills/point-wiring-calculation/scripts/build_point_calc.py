"""build_point_calc.py -- STEP 2: the approved item list, priced and calculated.

    python build_point_calc.py <boq.xlsx> --approved <master-sheet-proposal.json> \
        --out <calculation.xlsx> [--tab NAME] [--profile <job.json>] \
        [--report <report.md>]

Runs AFTER `propose_master_sheet.py` and the user's go-ahead. It attaches a rate to
each approved part and writes the two tabs: MASTER PRICE LIST, then the WORKING
calculation computed off it.

Two other rate sources, neither of them the default:
    --master <sheet.xlsx>   the team's own MasterPricingSheet, where a job has one
    --unapproved            derive from the price book with no review -- a preview,
                            never a deliverable

With none of the three it REFUSES rather than picking parts on its own. That
refusal is what makes the go-ahead a gate instead of a suggestion.

The WORKING tab is the team's own layout: vendor rate blocks across the top, the
A..AV grid below, live formulas in their idiom. Labour is left BLANK -- a project
input -- and the totals that depend on it are wired to the empty cell, so typing a
labour figure completes them.

Never writes into the team's own Inputs/ folder.
"""
from __future__ import annotations

import json
import os
import sys

import openpyxl

import detect_point_items as DET
import mastersheet as MS
import partpicker as PP
import pointcalc as PC
import pointfmt as FMT


def load_profile(path):
    if not path:
        return PC.Profile()
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    return PC.Profile(base=d.get("base"), per_line=d.get("per_line"),
                      labour=d.get("labour"),
                      vendor_rates=d.get("vendor_rates"),
                      vendor_make=d.get("vendor_make"))


class NotApproved(Exception):
    """The item list has not been approved yet -- see `propose_master_sheet.py`."""


def step1_workbook(approved):
    """The workbook STEP 1 wrote, if it is still there. Step 2 fills its MRP.

    Recorded by `propose_master_sheet.py` under `xlsx`. Absent (an older proposal,
    or one made with --out only) means step 2 falls back to writing its own master
    tab -- the previous behaviour, kept so an old proposal still builds.
    """
    if not approved:
        return None
    with open(approved, encoding="utf-8") as fh:
        path = json.load(fh).get("xlsx")
    return path if path and os.path.exists(path) else None


def vendor_roles(approved):
    """Roles on the approved list whose rate can only come from a vendor quote.

    Only these are read back off the sheet. A Pricelist row's MRP cell is OUR
    output -- reading it back would let a stale or edited cell override the price
    book, the same re-run feedback loop the panel MODEL column documents.
    """
    if not approved:
        return []
    with open(approved, encoding="utf-8") as fh:
        items = json.load(fh).get("items", [])
    return [i["role"] for i in items if i.get("action") == "Vendor Inquiry"]


def build(boq, master, out, book=None, tab=None, profile=None, report=None, od=25,
          approved=None, unapproved=False):
    """Two tabs: the master price list, then the calculation computed off it.

    THE ITEM LIST IS APPROVED FIRST (user, 2026-08-03). The default source of rates
    is `approved` -- the proposal the user signed off, priced from the book at the
    codes they approved. `master` is the older path, for a job where the team hands
    over their own MasterPricingSheet.

    Deriving straight from the book without an approval is still possible, but only
    on an explicit `unapproved=True`: an unreviewed pick that lands in a deliverable
    is exactly what the approval step exists to prevent, so it must be asked for by
    name rather than happening because an argument was forgotten.
    """
    title, lines = DET.read_lines(boq, tab)
    profile = profile or PC.Profile()

    if not (approved or master or unapproved):
        raise NotApproved(
            "no approved item list. Propose one first:\n"
            "  python propose_master_sheet.py \"<boq>\" --book \"<price book>\" "
            "--out \"<master-sheet-proposal.json>\"\n"
            "then build with --approved \"<master-sheet-proposal.json>\".\n"
            "(--master <sheet> uses the team's own MasterPricingSheet; "
            "--unapproved derives without review and is a preview, not a "
            "deliverable.)")

    # A VENDOR QUOTE ARRIVES AS A TYPED CELL. The step-1 sheet's blank MRPs are
    # the one place the workbook is an INPUT: the user fills them when the quotes
    # land. Read them back BEFORE the rate table is built, or the sheet shows
    # Rs 106 against a row that still prices REVIEW. Only vendor roles are taken --
    # a Pricelist row's MRP is our own output and the book stays its authority.
    step1 = step1_workbook(approved)
    if step1:
        typed = FMT.read_master_list_mrp(step1, vendor_roles(approved))
        for role, rate in typed.items():
            if profile.vendor_rates.get(role) is None:
                profile.vendor_rates[role] = rate

    table = DET.rate_table(master=master, approved=approved, book=book, boq=boq,
                           tab=tab, od=od, profile=profile)

    # A proposal made against an earlier BOQ silently leaves the new roles unpriced,
    # and an unpriced role is a BLANK cell -- which reads as free, not as missing.
    for role in PP.missing_roles(table, DET.job_roles(boq, tab)):
        table.problems.append(f"{role}: asked for by the BOQ but not in the "
                              f"approved item list -- re-propose")

    priced = DET.price_lines(lines, table, profile)

    # ONE FILE, ONE LIST (user, 2026-08-03). Where step 1 wrote a workbook, step 2
    # fills the MRP column on THAT sheet and adds WORKING beside it. Building a
    # second master tab in a new file left the approved list showing a blank MRP
    # for good -- so the file the user opens reads as unpriced no matter how many
    # times step 2 runs, and the two lists carry different column orders.
    if step1:
        wb = openpyxl.load_workbook(step1)
        master_ws = wb[FMT.MASTER_LIST_TAB]
        cellmap = FMT.fill_master_list_mrp(master_ws, sorted(table.by_role), table)
        out = step1
        if "WORKING" in wb.sheetnames:      # a re-run replaces it, never appends
            del wb["WORKING"]
    else:
        wb = openpyxl.Workbook()
        master_ws = wb.active
        master_ws.title = FMT.MASTER_TAB
        cellmap = FMT.write_master_tab(master_ws, table)

    ws = wb.create_sheet("WORKING")
    # NO RATE BLOCKS ACROSS THE TOP (user, 2026-08-03: "instead of blocks, we want
    # a master price list sheet"). rev02 deleted them and points every data cell
    # straight at the master tab -- `=M!E28`, `=(M!E16*1)+(M!E13*29)+...` -- so a
    # rate is written in exactly ONE place and there is no intermediate view of it
    # to drift. The grid still starts at row 16, as rev02's does with rows 1-15
    # left empty, so the layout the format gate measures is unchanged.
    FMT.write_grid_header(ws, table, first_free_row=0)

    r = FMT.FIRST_DATA_ROW
    written = []
    for _src, prow in priced:
        spec = prow.spec
        # A line with no BOQ number of its own carries the synthetic "row N" so it
        # can be reported and validated -- but that is OUR bookkeeping, and their
        # sheet leaves the subtitle's own line cell empty. Do not print it.
        ln = str(spec.line_no)
        ws[f"A{r}"] = "" if ln.startswith("row ") else ln
        ws[f"B{r}"] = spec.description
        if prow.status != "N/A":
            for col, val in FMT.row_formulas(r, prow, cellmap, spec).items():
                ws[f"{col}{r}"] = val
        FMT.style_data_row(ws, r, prow.status, spec.description,
                           last=prow is priced[-1][1])
        written.append((r, prow))
        r += 1

    FMT.finish(ws)
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    wb.save(out)

    if report:
        write_report(report, boq, master, table, written, profile)
    # The path actually written, which is NOT always `--out`: with a step-1
    # workbook the build fills that file instead. Returning it stops the caller
    # reporting a path nothing was saved to.
    return written, table, out


_MD = """# Point wiring calculation

- BOQ            : `{boq}`
- rate authority : `{master}`
- written        : `{out}`

Every rate is read by role from the rate source named above -- none is typed. Where
that source is an approved item list, each part is the one signed off, and any part
the picker would choose differently today is reported as drift, never swapped in
silently.

Labour is left blank on purpose: it is a project input, and `AD`/`AV` are wired to
the empty cell so typing a figure completes them.

## Lines

| line | type | length | status | conf | sell w/o sw | sell w/ sw |
|---|---|---|---|---|---|---|
{rows}

## Basis, line by line

{basis}
"""


def write_report(path, boq, master, table, written, profile):
    rows, basis = [], []
    for r, prow in written:
        s = prow.spec
        if prow.status == "N/A":
            rows.append(f"| {s.line_no} | - | | N/A | | | |")
            continue
        aa = "" if prow["AA"] is None else f"{prow['AA']:,.2f}"
        au = "" if prow["AU"] is None else f"{prow['AU']:,.2f}"
        # a board-only line legitimately has no run length
        length = "board only" if s.length_m is None else f"{s.length_m:g} m"
        rows.append(f"| {s.line_no} | {s.point_type} | {length} | "
                    f"{prow.status} | {prow.confidence}% | {aa} | {au} |")
        lines = [f"### {s.line_no} - {s.point_type} (row {r})", ""]
        lines += [f"- {n}" for n in prow.notes]
        if prow.problems:
            lines += [f"- **REVIEW:** {p}" for p in prow.problems]
        basis.append("\n".join(lines))

    body = _MD.format(boq=boq, master=table.source, out=path,
                      rows="\n".join(rows), basis="\n\n".join(basis))
    if table.problems:
        body += ("\n## Rate-table problems\n\n"
                 + "\n".join(f"- {p}" for p in table.problems) + "\n")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)


def main(argv):
    if len(argv) < 2 or "--out" not in argv:
        print(__doc__)
        return 2

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    boq = argv[1]
    out = opt("--out")
    book = MS.load_book(opt("--book")) if "--book" in argv else None
    try:
        written, table, out = build(boq, opt("--master"), out, book=book,
                               tab=opt("--tab"),
                               profile=load_profile(opt("--profile")),
                               report=opt("--report"),
                               od=int(opt("--conduit-od", 25)),
                               approved=opt("--approved"),
                               unapproved="--unapproved" in argv)
    except NotApproved as e:
        print(f"refusing to build: {e}")
        return 2

    counts = {}
    for _r, p in written:
        counts[p.status] = counts.get(p.status, 0) + 1
    print(f"wrote {out}")
    print(f"  {len(written)} row(s): "
          + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    if table.problems:
        for p in table.problems:
            print(f"  ! {p}")
    if opt("--report"):
        print(f"  report: {opt('--report')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
