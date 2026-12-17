"""Write the gland block onto a categorized BOQ sheet.

    python fill_gland_columns.py "<sheet.xlsx>" "<termination-master.xlsx>"
    python fill_gland_columns.py "<sheet>" "<master>" --anchors-only
    python fill_gland_columns.py "<sheet>" "<master>" \
        --validate "<team working sheet.xlsx>" --report "<report.md>"

Options: --sheet <tab>  --brand "<gland make>"  --no-format  --no-backup

The sheet is edited IN PLACE, so it is backed up first (--no-backup opts out).
Columns left of the block are never touched. On a re-run the block is found by
its "Gland Size (auto)" header and OVERWRITTEN THERE -- not appended, which
would leave a duplicate copy of it on every run.

Excel must be CLOSED. Every write fails on a file lock otherwise.

All rates are printed list prices, ex-works. No discount is applied here: trade
terms move per job and per negotiation, so they are supplied at quote time, not
stored.
"""
import os
import shutil
import sys
from datetime import datetime

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glandlib as GL  # noqa: E402
import glandprice as GP  # noqa: E402
import termlib as TL  # noqa: E402

# --- the TEAM's format, measured off `U1-PP-Gland-Lot-1 - Working.xlsx` ------
# User instruction, 2026-07-30: "follow the formatting exactly as per the
# working of this sheet." So these are lifted, not chosen. Do not "improve"
# them -- the point is that the output is indistinguishable from what the
# estimator writes by hand.
#
#   header rows : Calibri 11 bold, cyan fill 00B0F0, thin box, centred
#   data rows   : Calibri 11, no fill, no border, centred
#   heights     : header 37.5, data 30.0
TEAM_FONT = "Calibri"
TEAM_SIZE = 11
# ARGB, not RGB. openpyxl stores a 6-digit value as 0000B0F0 -- a DIFFERENT
# colour object from the sheet's FF00B0F0, which is how a block that looks
# right can still fail a byte comparison against the team's own cells.
TEAM_HDR_BG = "FF00B0F0"
TEAM_HDR_HEIGHT = 37.5
TEAM_ROW_HEIGHT = 30.0

# Our own two columns keep the amber low-confidence flag. It never touches the
# team's Gland/Lug/Shroud/Total span.
AMBER_BG = "FCE5CD"
AMBER_FG = "7F4F00"

# One per GP.BLOCK. The team runs 9.1 across the whole block; Reason is ours
# and needs room to be read.
_WIDTHS = [11, 9.1, 9.1, 9.1,          # Gland: Size Rate Disc Net
           9.1, 9.1, 9.1, 9.1, 9.1,    # Lug:   Qty Rate Total Disc Net
           9.1, 9.1, 9.1,              # Shroud: Rate Disc Net
           9.1,                        # Total Rate
           11, 80]                     # ours: Confidence, Reason

# --------------------------------------------------------------------------
# Golden anchors: the 11 lines where a strict re-derivation reproduces the
# team's own hand-priced sheet exactly, code AND printed metric rate. They are
# the regression net -- if one of these moves, the selection rules changed.
# (description fragment, expected code, expected rate)
# --------------------------------------------------------------------------
#
# NOTE the rates below are the METRIC ones, because that is what the client of
# this job specified. Run this sheet with `--thread METRIC` or the rates will
# legitimately differ (MCF 01S is 452 inch / 464 metric / 479 NPT) -- the gate
# says so rather than just failing.
ANCHOR_THREAD = "METRIC"

# The anchors are a property of ONE job, not of the engine: they were measured on
# U1-PP-Gland-Lot-1, which is a FLAMEPROOF enquiry priced at metric thread. Every
# expected code below is an `MCF ...`.
#
# Run them against a different job and they are not a regression net, they are
# noise: a weatherproof enquiry correctly returns `MCW 03` where these expect
# `MCF 03`, and a gate that reports 0/11 on a correct sheet teaches everyone to
# ignore it. So the gate declares its scope and SKIPS when the sheet under test
# is a different kind of job -- it never silently passes, and it never
# silently fails either.
#
# When a second job is anchored, give it its own set keyed the same way rather
# than loosening these.
ANCHOR_JOB = "U1-PP-Gland-Lot-1 (flameproof, metric)"
ANCHOR_KIND = "flameproof"

ANCHORS = [
    # (description fragment, gland code, gland rate, shroud rate)
    #
    # RE-ANCHORED 2026-07-30 to the End Termination Kit Master Sheet, which is
    # now the diameter and gland authority (user's decision: its code stands as
    # printed, with no tolerance added). Each expectation below was read off
    # THAT workbook's own columns F-J, not copied from this engine's output --
    # an anchor taken from the thing it is meant to police proves nothing.
    #
    # Four of these moved, and they moved for one reason: the older anchors came
    # from the team's hand-priced U1-PP sheet, which sized on the client's
    # diameter PLUS its tolerance. The master assigns at the nominal diameter.
    # 4C x 6 is the clearest case -- sheet row 253 gives OD 17.3 -> MCF 01,
    # where the tolerance rule gave 19 -> MCF 02.
    #
    # The rates are the METRIC column: this job runs --thread METRIC.
    # Shroud rates come from each gland's own `fits_code` row in the price list.
    # The last two entries are the LUG quantity and rate (added 2026-07-30),
    # both read straight off the team's own sheet, columns M and N.
    ("3C X 1.5 SQ.MM CU",   "MCF 01S", 464, 14,   3, 3.8),    # row 284, OD 12.4
    ("3C X 2.5 SQ.MM",      "MCF 01S", 464, 14,   3, 8.25),   # row 328, OD 13.2
    ("3C X 4 SQ.MM",        "MCF 01S", 464, 14,   3, 11.2),   # row 148, OD 16
    ("4C X 2.5 SQ.MM",      "MCF 01S", 464, 14,   4, 8.25),   # row 330, OD 14
    ("4C X 4 SQ.MM",        "MCF 01S", 464, 14,   4, 11.2),   # row 252, OD 16
    ("4C X 6 SQ.MM",        "MCF 01",  529, 15,   4, 11.2),   # row 254, OD 17.3
    ("4C X 16 SQ.MM CU",    "MCF 03",  755, 22,   4, 24.15),  # row 258, OD 21
    ("6C X 1.5 SQ.MM CU",   "MCF 01S", 464, 14,   6, 3.8),    # row 290, OD 14.7
    ("12C X 1.5 SQ.MM CU",  "MCF 01",  529, 15,  12, 3.8),    # row 300, OD 18
    # The aluminium power lines the master now answers, which the older 27-row
    # diameter table could not reach at all.
    ("3.5C X 95 SQ.MM AL",  "MCF 08", 2210, 70,   4, 30.3),   # row 186, OD 37.2
    ("3.5C X 240SQ.MM",     "MCW 011", 3709, 119,  4, 111),   # row 194, OD 56
]

# The lug rules exercised by the anchors above, so a regression in any one of
# them is caught by name rather than as a bare number mismatch:
#   3C x 1.5   -> no 10 mm hole at 1.5 sq.mm; largest below it (6.4)
#   3C x 4     -> hole 10, two parts share it, dearer wins
#   4C x 6     -> a 4-6 sq.mm RANGE part; without range matching this is unpriced
#   12C x 1.5  -> quantity is the core count, not capped
#   3.5C x 95  -> rounds 3.5 cores UP to 4, and aluminium ignores the hole
#   long barrel comes from the Remarks on every aluminium line here


def read_grid(path, sheet=None):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    values = [list(r) for r in ws.iter_rows(values_only=True)]
    wf = openpyxl.load_workbook(path)[ws.title]
    formulas = [list(r) for r in wf.iter_rows(values_only=True)]
    return ws.title, GP.resolve_refs(values, formulas)


def find_block_start(grid, hdr_row, width):
    """Where the block goes, and how much of an old one to clear.

    -> (start_col, old_span or None)

    An earlier run's block is found by its group band (the current layout) or by
    any distinctive header this skill has ever written (the older ones), and the
    whole span it occupies is returned so the writer can clear it. The block has
    been ten, six, nine and now fifteen columns wide; matching only the current
    shape would leave a previous run's columns stranded on the sheet, still full
    of its numbers.

    The width must be measured across ALL rows, not just the header. A sheet
    whose header stops short of its data would otherwise get its own columns
    overwritten -- the mistake the panel skill documents.
    """
    start, span = GP.find_block(grid, hdr_row)
    if start is not None:
        return start, span
    return width, None


def measure_width(grid):
    w = 0
    for row in grid:
        for c, v in enumerate(row):
            if v not in (None, ""):
                w = max(w, c + 1)
    return w


# --------------------------------------------------------------------------
def anchors_apply(results):
    """Is this sheet the job the anchors were measured on? -> (bool, why-not).

    Decided on the KIND of gland the sheet asks for, not on how many anchor
    fragments happen to match a description. Fragments match across jobs -- a
    "4C X 6 SQ.MM" line exists on both sheets -- while the expected code does
    not, because a weatherproof job's answer is MCW where a flameproof job's is
    MCF.
    """
    kinds = {str(v.get("type", "")).lower() for _, v, _ in results
             if v.get("status") == "PRICED"}
    if not kinds:
        return False, "nothing on this sheet priced, so there is nothing to check"
    if not any(ANCHOR_KIND in k for k in kinds):
        seen = ", ".join(sorted({k.split("|")[0].strip() for k in kinds if k})) \
            or "unknown"
        return False, (f"these anchors are for {ANCHOR_JOB}; this sheet is a "
                       f"{seen} enquiry, so its correct answers are different "
                       f"glands at different prices")
    return True, None


def run_anchors(results):
    """-> (passed, failed[]). Writes nothing."""
    by_desc = [(TL.norm_text(ctx["desc"]), v) for _, v, ctx in results]
    passed, failed = 0, []
    for frag, want_code, want_rate, want_shroud, want_qty, want_lug in ANCHORS:
        f = TL.norm_text(frag)
        hit = next((v for d, v in by_desc if f in d), None)
        if hit is None:
            failed.append(f"{frag}: no such row on the sheet")
            continue
        got = (str(hit["code"]), hit["rate"])
        if got != (want_code, want_rate):
            why = ""
            if got[0] == want_code:
                # Same gland, different price: that is a thread difference, not
                # a selection bug. Say which, instead of a bare FAIL.
                why = (f" -- same gland, different entry thread "
                       f"(anchors assume {ANCHOR_THREAD}; this run priced "
                       f"{hit.get('thread') or '?'})")
            failed.append(f"{frag}: got {got[0]} @ {got[1]}, "
                          f"want {want_code} @ {want_rate}{why}")
            continue
        # The kit is a gland AND a shroud AND its lugs, so the anchor covers all
        # three. A right gland with a wrong shroud or the wrong number of lugs
        # is still a wrong quotation.
        if hit.get("shroud_rate") != want_shroud:
            failed.append(f"{frag}: gland {got[0]} correct, but shroud rate "
                          f"{hit.get('shroud_rate')!r}, want {want_shroud}")
            continue
        if hit.get("lug_rate") != want_lug or hit.get("lug_qty") != want_qty:
            failed.append(f"{frag}: gland and shroud correct, but lug "
                          f"{hit.get('lug_qty')!r} x {hit.get('lug_rate')!r}, "
                          f"want {want_qty} x {want_lug}")
            continue
        passed += 1
    return passed, failed


def _team_sheet(path):
    """Read the team's hand-priced working sheet.

    -> {sr: {"code", "rate", "lug_qty", "lug_rate"}}

    Keyed on the serial number, never on row position: one inserted row and a
    positional compare silently checks the wrong two lines against each other.

    The header is NOT a set of unique labels. The team's sheet is grouped
    Gland / Lug / Shroud, so "Rate" appears three times, "Disc" and "Net Rate"
    twice more, and "Qty" appears both as the line quantity (column E) and as
    the LUG quantity (column M). Folding the header into a dict keeps the LAST
    of each, which silently compares our gland price against their shroud price
    and our lug count against their line count.

    So each column is taken RELATIVE TO ITS GROUP BAND -- the merged Gland / Lug
    / Shroud row above the headers -- and never by name alone.
    """
    _, grid = read_grid(path)
    hdr_r, sr_c, size_c, rate_c = None, None, None, None
    for r, row in enumerate(grid[:10]):
        cols = [(TL.norm_text(v), c) for c, v in enumerate(row)]
        sr = next((c for k, c in cols if k.startswith("SR")), None)
        if sr is None:
            continue
        hdr_r, sr_c = r, sr
        size_c = next((c for k, c in cols if k == "SIZE"), None)
        if size_c is not None:
            rate_c = next((c for k, c in cols if k == "RATE" and c > size_c),
                          None)
        break
    if hdr_r is None or size_c is None:
        return {}

    # The Lug pair, located from the "Lug" group band above the header row.
    lug_qty_c = lug_rate_c = None
    if hdr_r > 0:
        band = grid[hdr_r - 1]
        lug_start = next((c for c, v in enumerate(band)
                          if TL.norm_text(v) == "LUG"), None)
        if lug_start is not None:
            cols = [(TL.norm_text(v), c) for c, v in enumerate(grid[hdr_r])]
            lug_qty_c = next((c for k, c in cols
                              if k == "QTY" and c >= lug_start), None)
            lug_rate_c = next((c for k, c in cols
                               if k == "RATE" and c >= lug_start), None)

    def cell(row, c):
        return row[c] if c is not None and c < len(row) else None

    out = {}
    for row in grid[hdr_r + 1:]:
        if sr_c >= len(row) or row[sr_c] is None:
            continue
        code = cell(row, size_c)
        lq, lr = cell(row, lug_qty_c), cell(row, lug_rate_c)
        if (code is None or not str(code).strip()) and lr is None:
            continue
        out[TL.norm_num(row[sr_c])] = {
            "code": str(code).strip() if code is not None else "",
            "rate": cell(row, rate_c),
            "lug_qty": lq, "lug_rate": lr,
        }
    return out


def _band_of(code, glands):
    """The OD band the team's chosen gland actually covers, or None."""
    want = TL.norm_code(code)
    hits = [g for g in glands if TL.norm_code(g.get("product_code")) == want]
    if not hits:
        return None
    return (float(hits[0]["od_min_mm"]), float(hits[0]["od_max_mm"]))


def run_validate(results, team_path, glands):
    """Compare against the team's sheet. Every difference must be EXPLAINED."""
    team = _team_sheet(team_path)
    if not team:
        return None
    exact, explained, unexplained, missing = [], [], [], []
    lug_exact, lug_diff = [], []
    for _, v, ctx in results:
        sr = TL.norm_num(ctx.get("sr"))
        if sr not in team:
            continue
        t = team[sr]
        t_code, t_rate = t["code"], t["rate"]

        # --- the lug, compared on its own ---------------------------------
        # Independent of the gland: a row can have the right lug and the wrong
        # gland, or carry a lug and no gland at all.
        if t["lug_rate"] is not None:
            if (v.get("lug_rate") == t["lug_rate"]
                    and v.get("lug_qty") == t["lug_qty"]):
                lug_exact.append(sr)
            else:
                lug_diff.append((sr, t["lug_qty"], t["lug_rate"],
                                 v.get("lug_qty"), v.get("lug_rate"),
                                 (v.get("lug_basis") or "")[:110]))

        if v["status"] == "N/A":
            continue
        if not t_code:
            continue
        if (str(v["code"]) == t_code
                and (v["rate"] == t_rate or v["rate"] == "" and t_rate is None)):
            exact.append((sr, t_code, t_rate))
            continue
        # --- the four named buckets --------------------------------------
        band = _band_of(t_code, glands)
        if v["status"] == "REVIEW":
            explained.append((sr, t_code, v["code"] or "-",
                              "no cable diameter in either source"))
        elif str(v["alt_code"]) == t_code:
            explained.append((sr, t_code, v["code"],
                              "team sized on the plain diameter; ours adds the "
                              "tolerance. Their answer is in Alternate Size"))
        elif band and v["od"] not in ("", None) and not TL.band_contains(
                v["od"], band[0], band[1]):
            # The strongest statement we can make, and a true one: the gland
            # the team quoted does not cover this cable's diameter at all.
            note = (f"team's {t_code} covers {TL.norm_num(band[0])}-"
                    f"{TL.norm_num(band[1])} mm, which does not contain this "
                    f"cable's {TL.norm_num(v['od'])} mm")
            if "gland hole" in v["basis"]:
                note += "; client states a gland hole -- flagged, not applied"
            explained.append((sr, t_code, v["code"], note))
        else:
            unexplained.append((sr, t_code, t_rate, v["code"], v["rate"],
                                v["basis"][:120]))
    for sr in team:
        if not any(TL.norm_num(c.get("sr")) == sr for _, _, c in results):
            missing.append(sr)
    return {"exact": exact, "explained": explained,
            "unexplained": unexplained, "missing": missing,
            "lug_exact": lug_exact, "lug_diff": lug_diff}


# --------------------------------------------------------------------------
def ensure_group_row(path, sheet, hdr_row, rows=1):
    """Make room for the group band above the column headers.

    The team's sheet has TWO header rows -- a merged group band (Gland / Lug /
    Shroud / Total Rate) over the column names -- and data from row 3. A
    categorized sheet has one header row and data from row 2, so a row has to be
    inserted to match.

    `rows=2` is for a sheet with NO header row of its own (an extract pasted out
    of a bigger tender, read by `_infer_header`). There is no label row for our
    column headers to share, so the band and the headers each need one, and the
    client's first line -- which on such a sheet is usually the scope note --
    stays a data row instead of being overwritten.

    Returns the number of rows inserted. Idempotent: on a re-run the band is
    already there, `hdr_row` is past 0 and nothing moves. openpyxl's insert_rows
    carries values AND styles down with it (verified against this workbook), so
    the client's own formatting survives.
    """
    if hdr_row > 0:
        return 0               # something already sits above the headers
    wb = openpyxl.load_workbook(path)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    ws.insert_rows(1, rows)
    # A freeze pane pinned to the old header row would now cut the band in half.
    if ws.freeze_panes:
        col = "".join(ch for ch in ws.freeze_panes if ch.isalpha())
        row = int("".join(ch for ch in ws.freeze_panes if ch.isdigit()) or 1)
        ws.freeze_panes = f"{col}{row + rows}"
    wb.save(path)
    return rows


def write_block(path, sheet, results, start_col, hdr_row, old_span=None,
                do_format=True):
    """Write the block in the team's own layout: group band, headers, data."""
    wb = openpyxl.load_workbook(path)
    ws = wb[sheet] if sheet else wb.worksheets[0]

    band_row = hdr_row          # 1-based: the row above the headers
    head_row = hdr_row + 1      # 1-based header row
    if band_row < 1:
        raise ValueError("no room for the group band; call ensure_group_row first")

    # --- the team's own styles, measured off their sheet, not invented -----
    hdr_font = Font(name=TEAM_FONT, size=TEAM_SIZE, bold=True)
    hdr_fill = PatternFill("solid", fgColor=TEAM_HDR_BG)
    thin = Side(style="thin")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    body_font = Font(name=TEAM_FONT, size=TEAM_SIZE)
    centre = Alignment(horizontal="center", vertical="center")
    amber_fill = PatternFill("solid", fgColor=AMBER_BG)
    amber_font = Font(name=TEAM_FONT, size=TEAM_SIZE, color=AMBER_FG)
    plain_fill = PatternFill(fill_type=None)
    plain_font = Font()

    # Clear an earlier run's block entirely, including any columns it had that
    # this one does not. Values AND styling -- an orphaned amber fill on an
    # empty column reads as a flagged row that is not there. The band row is
    # cleared too, and its merges released, or a narrower old band would stay
    # merged across the new columns.
    if old_span:
        lo, hi = old_span
        for m in [str(m) for m in ws.merged_cells.ranges]:
            rng = ws[m]
            cols = {c.column for row in rng for c in row}
            if min(cols) >= lo + 1 and max(cols) <= max(hi + 1, lo + GP.BLOCK_WIDTH):
                ws.unmerge_cells(m)
        for r in range(band_row, ws.max_row + 1):
            for c in range(lo + 1, hi + 2):
                cell = ws.cell(row=r, column=c)
                cell.value = None
                cell.fill, cell.font = plain_fill, plain_font
                cell.border = Border()
                # The number format has to be reset too. A currency format left
                # behind on a cell that is now a text heading survives the
                # rewrite invisibly -- it is not cleared by writing a new value.
                cell.number_format = "General"

    # --- the group band ---------------------------------------------------
    # Consecutive columns sharing a group label are merged under it. A group of
    # "" is merged VERTICALLY across both header rows instead -- the team writes
    # Total Rate that way, and reproducing it is the point of this exercise.
    i = 0
    while i < len(GP.BLOCK):
        group = GP.BLOCK[i][0]
        j = i
        while j + 1 < len(GP.BLOCK) and GP.BLOCK[j + 1][0] == group and group:
            j += 1
        c0, c1 = start_col + i + 1, start_col + j + 1
        if group:
            ws.cell(row=band_row, column=c0, value=group)
            if c1 > c0:
                ws.merge_cells(start_row=band_row, start_column=c0,
                               end_row=band_row, end_column=c1)
        else:
            ws.cell(row=band_row, column=c0, value=GP.BLOCK[i][1])
            ws.merge_cells(start_row=band_row, start_column=c0,
                           end_row=head_row, end_column=c0)
        i = j + 1

    # --- the column headers -----------------------------------------------
    for i, (group, header, kind) in enumerate(GP.BLOCK):
        col = start_col + i + 1
        if group != "":
            ws.cell(row=head_row, column=col, value=header)
        if do_format:
            ws.column_dimensions[get_column_letter(col)].width = _WIDTHS[i]

    if do_format:
        for i, (group, header, kind) in enumerate(GP.BLOCK):
            col = start_col + i + 1
            for r in (band_row, head_row):
                c = ws.cell(row=r, column=col)
                c.font, c.fill, c.border, c.alignment = \
                    hdr_font, hdr_fill, box, centre
            # The number format belongs to the COLUMN, so it goes on the column
            # header, not on the group band -- the team's `Gland` and `Shroud`
            # band cells are General. The one exception is a vertically merged
            # band cell (Total Rate), which IS the column header, so it takes
            # the format like any other.
            fmt = (GP.MONEY_FMT if kind in GP.MONEY_KINDS
                   else GP.PCT_FMT if kind in GP.PCT_KINDS else None)
            ws.cell(row=band_row, column=col).number_format = \
                fmt if (fmt and group == "") else "General"
            if fmt:
                ws.cell(row=head_row, column=col).number_format = fmt
        ws.row_dimensions[head_row].height = TEAM_HDR_HEIGHT

    # --- the data ----------------------------------------------------------
    for r_idx, v, _ctx in results:
        row_no = r_idx + 1
        vals = GP.verdict_values(v, row_no, start_col + 1)
        pct = GP.conf_pct(v)
        flag = do_format and (v["status"] == "REVIEW"
                              or (pct is not None and pct < 90))
        for i, val in enumerate(vals):
            kind = GP.KINDS[i]
            c = ws.cell(row=row_no, column=start_col + i + 1, value=val)
            if not do_format:
                continue
            c.font = body_font
            if kind == "reason":
                # top, not centre: a bullet list must start at the top of the
                # cell so the "Why NN%" heading is the first thing read.
                c.alignment = Alignment(horizontal="left", vertical="top",
                                        wrap_text=True)
            else:
                c.alignment = centre
            if kind in GP.MONEY_KINDS:
                c.number_format = GP.MONEY_FMT
            elif kind in GP.PCT_KINDS:
                c.number_format = GP.PCT_FMT
            # The amber flag rides on OUR two columns only. The team's own
            # Gland/Lug/Shroud/Total span stays exactly as they format it --
            # which is the whole point of this layout -- while a row that needs
            # a second look still says so where we are allowed to say it.
            if flag and kind in ("conf", "reason"):
                c.fill, c.font = amber_fill, amber_font
        if do_format:
            # The team's 30.0 is right for their one-line cells. Our Reason is
            # now a list of pointers (user, 2026-07-30: "write in simple English
            # pointers"), and at a fixed 30.0 Excel clips it to two lines --
            # which defeats the point of writing it. A multi-line reason gets an
            # auto-fit row instead; their own cells are vertically centred and
            # still render correctly in a taller row.
            multi = "\n" in str(v.get("basis") or "")
            ws.row_dimensions[row_no].height = None if multi else TEAM_ROW_HEIGHT

    try:
        wb.save(path)
    except PermissionError:
        print(f"\nERROR: cannot write {os.path.basename(path)} -- it is open "
              "in Excel. Close it and re-run. Nothing was changed.")
        return False
    return True


def write_report(path, target, results, anchors, validation, brand):
    n_priced = sum(1 for _, v, _ in results if v["status"] == "PRICED")
    n_review = sum(1 for _, v, _ in results if v["status"] == "REVIEW")
    n_na = sum(1 for _, v, _ in results if v["status"] == "N/A")
    L = []
    a = L.append
    a(f"# Gland pricing — {os.path.basename(target)}\n")
    a(f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}  ")
    a(f"Gland make: **{brand}**\n")
    a(f"- **{n_priced}** lines priced")
    a(f"- **{n_review}** REVIEW (no gland, no rate)")
    a(f"- **{n_na}** not a gland line\n")
    a("All figures are printed list prices, ex-works. Taxes and packing extra. "
      "**No discount applied.**\n")

    a("## Priced\n")
    a("| Sr | Item | Gland | Rate | Conf | Reason |")
    a("|---|---|---|---|---|---|")
    for _, v, ctx in results:
        if v["status"] != "PRICED":
            continue
        a(f"| {ctx.get('sr')} | {ctx['desc'][:44]} | **{v['code']}** | "
          f"{v['rate']} | {v['confidence']} | {v['basis']} |")

    if n_review:
        a("\n## REVIEW — no gland proposed\n")
        for _, v, ctx in results:
            if v["status"] == "REVIEW":
                a(f"- **Sr {ctx.get('sr')}** {ctx['desc'][:60]}  \n  {v['basis']}")

    a("\n## Not a gland line\n")
    for _, v, ctx in results:
        if v["status"] == "N/A":
            a(f"- Sr {ctx.get('sr')} {ctx['desc'][:50]} — {v['basis']}")

    a("\n## Gate 2 — golden anchors\n")
    if anchors[0] is None:
        # Skipped, with the reason named. The anchors belong to one job; a
        # 0/11 on a correct sheet of a different kind would be noise.
        a(f"**SKIPPED** — {anchors[2]}")
    else:
        a(f"**{anchors[0]}/{len(ANCHORS)} passed**")
        for f in anchors[1]:
            a(f"- FAIL: {f}")

    if validation:
        v = validation
        a("\n## Gate 3 — against the team's own working sheet\n")
        a(f"- **{len(v['exact'])} exact** (same gland, same rate)")
        a(f"- **{len(v['explained'])} explained**")
        a(f"- **{len(v['unexplained'])} unexplained** "
          + ("← must be zero" if v["unexplained"] else "✓"))
        if v["explained"]:
            a("\n| Sr | Team | Ours | Why |")
            a("|---|---|---|---|")
            for sr, t, o, why in v["explained"]:
                a(f"| {sr} | {t} | {o} | {why} |")
        if v["unexplained"]:
            a("\n| Sr | Team | Ours | Basis |")
            a("|---|---|---|---|")
            for sr, tc, tr, oc, orr, b in v["unexplained"]:
                a(f"| {sr} | {tc} @ {tr} | {oc} @ {orr} | {b} |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


# --------------------------------------------------------------------------
def main(target, master, sheet=None, brand=GL.DEFAULT_BRAND, thread=None,
         anchors_only=False, validate=None, report=None, do_format=True,
         backup=True):
    for p in (target, master):
        if not os.path.exists(p):
            print(f"ERROR: not found: {p}")
            return 1

    title, grid = read_grid(target, sheet)
    book = GP.load_catalog(master)
    glands = book["glands"]
    hdr, results = GP.price_sheet(grid, book, brand=brand, job_thread=thread)
    if hdr is None:
        print("ERROR: no header row with a Description column found.")
        return 1

    applies, why_not = anchors_apply(results)
    if applies:
        passed, failed = run_anchors(results)
        print(f"Gate 2 -- golden anchors: {passed}/{len(ANCHORS)} passed")
        for f in failed:
            print("   FAIL:", f)
    else:
        passed, failed = None, []
        print(f"Gate 2 -- golden anchors: SKIPPED -- {why_not}")

    validation = None
    if validate:
        validation = run_validate(results, validate, glands)
        if validation is None:
            print("WARNING: could not read the team's sheet; skipped gate 3.")
        else:
            v = validation
            print(f"Gate 3 -- glands vs the team's sheet: {len(v['exact'])} "
                  f"exact, {len(v['explained'])} explained, "
                  f"{len(v['unexplained'])} UNEXPLAINED")
            for row in v["unexplained"]:
                print(f"   Sr {row[0]}: team {row[3]}={row[1]}, "
                      f"ours {row[3]} -- {row[5]}")
            print(f"Gate 3 -- lugs  vs the team's sheet: "
                  f"{len(v['lug_exact'])} exact, {len(v['lug_diff'])} differ")
            for sr, tq, tr, oq, orr, why in v["lug_diff"]:
                print(f"   Sr {sr}: team {tq} x {tr}, ours {oq} x {orr}"
                      f" -- {why}")

    if anchors_only:
        print("\n--anchors-only: nothing written.")
        return 0 if not failed else 1

    width = measure_width(grid)
    start, old_span = find_block_start(grid, hdr["row"], width)
    print(f"\nBlock at column {get_column_letter(start + 1)}"
          f"..{get_column_letter(start + GP.BLOCK_WIDTH)}"
          + (f" (clearing the previous run, "
             f"{get_column_letter(old_span[0] + 1)}"
             f"..{get_column_letter(old_span[1] + 1)})" if old_span
             else f" (past the last used column, {get_column_letter(width)})"))

    if backup:
        bdir = os.path.join(os.path.dirname(target), "_backups")
        os.makedirs(bdir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        base = os.path.splitext(os.path.basename(target))[0]
        dest = os.path.join(bdir, f"{base}_{stamp}.xlsx")
        shutil.copy2(target, dest)
        print(f"Backed up -> {dest}")

    # The team's layout has a group band ABOVE the column headers. Make room for
    # it before writing, then re-read: every row index shifted by one.
    try:
        # A sheet with no header row of its own needs TWO rows: one for the
        # band and one for our column headers, since there is no label row for
        # them to share.
        want = 2 if hdr.get("inferred") else 1
        n = ensure_group_row(target, sheet or title, hdr["row"], rows=want)
        if n:
            print(f"Inserted {n} row(s) for the group band (Gland / Lug / "
                  "Shroud / Total Rate), matching the team's own working sheet")
            title, grid = read_grid(target, sheet)
            # The rows moved but the COLUMNS did not, so the header we already
            # have is shifted rather than re-derived. Re-inferring here would
            # read the blank rows that were just inserted.
            # Our headers take the LAST inserted row and the band the one above
            # it, so the client's first line stays a data row. That is the same
            # layout `_infer_header` re-derives from the band on a re-run --
            # band at 0, headers at 1, data from 2 -- so the two agree.
            moved = dict(hdr, row=hdr["row"] + n - 1,
                         walk_from=hdr.get("walk_from", hdr["row"] + 1) + n) \
                if hdr.get("inferred") else None
            hdr, results = GP.price_sheet(grid, book, brand=brand,
                                          job_thread=thread, hdr=moved)
            start, old_span = find_block_start(grid, hdr["row"],
                                               measure_width(grid))
    except PermissionError:
        print(f"\nERROR: cannot write {os.path.basename(target)} -- it is open "
              "in Excel. Close it and re-run. Nothing was changed.")
        return 1

    if not write_block(target, sheet or title, results, start, hdr["row"],
                       old_span, do_format):
        return 1

    n_priced = sum(1 for _, v, _ in results if v["status"] == "PRICED")
    n_review = sum(1 for _, v, _ in results if v["status"] == "REVIEW")
    n_na = sum(1 for _, v, _ in results if v["status"] == "N/A")
    print(f"Wrote {len(results)} rows: {n_priced} priced, {n_review} REVIEW, "
          f"{n_na} not a gland")

    if report:
        write_report(report, target, results, (passed, failed, why_not),
                     validation, brand)
        print(f"Report -> {report}")

    print("\nList prices, ex-works. Taxes and packing extra. No discount applied.")
    bad = bool(failed) or bool(validation and validation["unexplained"])
    return 1 if bad else 0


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
    raise SystemExit(main(
        argv[0], argv[1],
        sheet=_arg(argv, "--sheet"),
        brand=_arg(argv, "--brand", GL.DEFAULT_BRAND),
        thread=_arg(argv, "--thread"),
        anchors_only="--anchors-only" in argv,
        validate=_arg(argv, "--validate"),
        report=_arg(argv, "--report"),
        do_format="--no-format" not in argv,
        backup="--no-backup" not in argv,
    ))
