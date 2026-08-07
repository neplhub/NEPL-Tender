"""pointfmt.py -- the house layout for the generated WORKING tab.

THE FORMAT IS MEASURED OFF THE TEAM'S OWN SHEET, NOT INVENTED (user, 2026-07-30:
"when you do the entire posting, you have to maintain the format of the raw
sheet"). Every constant below was read out of
`Calculation sheet for point wiring_PPMH.xlsx` / WORKING with openpyxl:

  rows 1-12   five vendor rate blocks at G / O / W / AC / AI
  row  16     the two banners, Calibri 9 bold on FFFFFFCC
  row  17     six coloured section bands
  row  18     the 48 column headers, Calibri 10 bold, wrapped, 48.0 high
  rows 20+    the data, Calibri 10, 27.6 high (41.4 where the description wraps)

`check_point_style.py` is the gate: it re-reads those properties off the team's
sheet and asserts ours match, so this file cannot drift from the reference.

TWO LEVELS OF LINK, KEYS NOT POSITIONS. Tab 1 (MASTER PRICE LIST) holds every
rate once. Each vendor block's MRP cell is a live cross-sheet formula onto Tab 1,
and every data cell points at the block -- the team's own in-sheet idiom
(`=Q4`, `=I11`). So the layout is theirs, and one edit on Tab 1 still reflows the
whole sheet. Nothing hardcodes an address.
"""
from __future__ import annotations

import openpyxl
from openpyxl.styles import Alignment, Border, Color, Font, PatternFill, Side
from openpyxl.utils import column_index_from_string as CI
from openpyxl.utils import get_column_letter as L

import housevocab as HV
import pointcalc as PC
import pointlib as PL

# --- the WORKING grid: the team's own header text, cell for cell --------------
# Kept byte-identical to their row 18 -- INCLUDING the embedded newlines and the
# double spaces -- except where a label would misdescribe the arithmetic. Under
# MARGIN ALWAYS (user, 2026-07-30) R/W/AR are margins, so they read "Sell margin"
# where the team's sheet still says "Sell disc."; see SELL_LABEL_DEVIATIONS.
HEADERS = [
    ("A", "BOQ LINE  NO."), ("B", "Description"),
    ("C", "Phase wire MRP/ Per Mtr "), ("D", "Total rate of phase wire"),
    ("E", "Neutral wire MRP/ per mtr"), ("F", "Total rate of neutral wire"),
    ("G", "Earthing wire MRP/ per mtr"), ("H", "Total rate of earthing wire"),
    ("I", "Total wire rate \n(PH+N+E)"), ("J", "Purchase disc."),
    ("K", "Purchase rate"), ("L", "Sell margin"), ("M", "Total wire sell rate"),
    ("N", "25mm pipe MRP"), ("O", "Total MRP for pipe"), ("P", "Purchase disc."),
    ("Q", "Purchase rate"), ("R", "Sell margin"), ("S", "Pipe sell rate"),
    ("T", "Pipe accessories MRP"), ("U", "Purchase disc."), ("V", "Purchase rate"),
    ("W", "Sell margin"), ("X", "Pipe accessories sell rate"),
    ("Y", "Khilli/patti/tape etc. (LUMPSUM)"), ("Z", "Total purchase"),
    ("AA", "Total sell without swicthes"), ("AB", "Labour purchase"),
    ("AC", "Labour sell"),
    ("AD", "Total supply  + labour\n(WITHOUT SWITCHES)"),
    ("AE", "1M metal box MRP"), ("AF", "3M metal box MRP"), ("AG", "1 M plate MRP"),
    ("AH", "3 M plate MRP"), ("AI", "6A Switch MRP"), ("AJ", "16A Switch \nMRP"),
    ("AK", "6A Socket MRP"), ("AL", "16A Socket MRP"),
    ("AM", "2M Fan regulator MRP"), ("AN", "RJ-45/11"),
    ("AO", "Total MRP"), ("AP", "Purchase disc."), ("AQ", "Purchase rate"),
    ("AR", "Sell margin"), ("AS", "Switches sell rate"),
    ("AT", "Total purchase with swicthes"), ("AU", "Total sell with switches"),
    ("AV", "Total supply  + labour\n(WITH SWITCHES)"),
]
# The three the team labels "Sell disc."/"Sell Disc." Ours say margin because
# ours IS a margin -- a number under the wrong label is worse than a new label.
SELL_LABEL_DEVIATIONS = {"R": "Sell disc.", "W": "Sell disc", "AR": "Sell Disc."}

# Data begins on the row DIRECTLY under the header -- their row 19 is the "Point
# wiring" subtitle, styled as a data row, and ours is the same line read out of
# the BOQ. Starting one row lower left a blank row their sheet does not have.
#
# THE GRID STARTS AT ROW 1 (user, 2026-08-03: "why have you kept so much blank
# spacing at the top? Remove that."). It used to start at 16 because the team's
# sheet keeps rows 1-15 for the five vendor rate blocks -- but those blocks were
# removed when tab 1 became the one place a rate is written, so all 15 rows were
# reserving space for something that no longer exists. `first_free_row` still
# shifts the grid down for any caller that does put a block above it.
BASE_ROWS = (1, 2, 3, 4)
TITLE_ROW, BAND_ROW, HEADER_ROW, FIRST_DATA_ROW = BASE_ROWS
BLOCK_FIRST_ROW = 3

# The logical grouping -- what the row 17 bands say. Useful to read; NOT what the
# borders are derived from.
SECTIONS = [("A", "A"), ("B", "M"), ("N", "S"), ("T", "X"), ("Y", "Y"),
            ("Z", "Z"), ("AA", "AA"), ("AB", "AB"), ("AC", "AC"), ("AD", "AD"),
            ("AE", "AS"), ("AT", "AT"), ("AU", "AU"), ("AV", "AV")]

# The medium verticals, MEASURED cell by cell off their sheet rather than derived
# from SECTIONS. Deriving them ("medium on both edges of every section") looked
# right and disagreed with their sheet in 15 places: they set medium on only ONE
# side of most dividers (X carries the X|Y rule, Z carries Y|Z), the lumpsum
# column Y has none at all, and the whole switch group AE..AS is bounded by AD's
# own medium box instead of by its own edges. A border rule that "makes sense" is
# not the rule -- the sheet is.
# RE-MEASURED OFF REV_02 2026-08-03 (user: "I always want you to follow this
# format"). rev02 moved four of these from the PPMH set: Y gains a box on BOTH
# sides, AD loses its medium left, and X and AA lose their medium right. Still
# literal measured sets, never derived from the section list -- the sides are
# asymmetric and no rule generates them.
_MED_LEFT = {"A", "B", "N", "T", "Y", "Z", "AB"}
_MED_RIGHT = {"M", "S", "Y", "AC", "AD", "AV"}

# Row 17's bands, with the team's own fills. The LABELS are rebuilt from what the
# job actually prices -- their PPMH sheet is headed "25 MM LMS CONDUIT" over data
# that reads the MMS rate, and a stale label is how that goes unnoticed.
BANDS = [("B", "M", "{wire} WIRE", "FF00B0F0"),
         ("N", "S", "{od} MM {grade} CONDUIT", "FF33CC33"),
         ("T", "X", "{od}MM CONDUIT ACCESSORIES", "FFFF3399"),
         ("Y", "Y", "OTHER ACCESSORIES", "FFFF3399"),
         ("AB", "AC", "LABOUR", "FF66FFFF"),
         ("AE", "AS", "LEGRAND SW & ITS ACCESSORES", "FF33CCCC")]
BANNERS = [("A", "AH", "TOTAL POINT WIRING W/O SW "),
           ("AI", "AV", "TOTAL POINT WIRING W/ SW ")]

PCT_COLS = {"J", "L", "P", "R", "U", "W", "AP", "AR"}
INPUT_COLS = {"AB", "AC"}          # labour -- left blank, a project input
GENERAL_COLS = {"Y", "AC"}         # theirs: AB is 0.0, AC and the lumpsum General
RED_COLS = {"AD", "AV"}            # the two grand totals, red in their sheet

# Measured widths. The columns the team leaves at Excel's default are left unset
# here too -- setting them all to one number is what made our sheet look foreign.
# Widths, row heights, zoom and freeze RE-MEASURED OFF REV_02 2026-08-03. rev02
# widens the description column to 31.86 and X to 16.71, sets O/AJ/AK that PPMH
# left default, and drops PPMH's P/Q. Taken as measured, not merged with the old
# set: a merge would keep widths rev02 deliberately reset.
WIDTHS = {"A": 9.29, "B": 31.86, "C": 10.14, "H": 16.43, "I": 10.14, "J": 8.86,
          "K": 10.14, "L": 6.0, "M": 10.0, "O": 10.29, "R": 7.43, "S": 10.0,
          "U": 10.0, "W": 7.71, "X": 16.71, "Y": 11.14, "Z": 10.0, "AA": 10.0,
          "AC": 10.0, "AJ": 9.86, "AK": 10.0}
ROW_H = {TITLE_ROW: 19.5, BAND_ROW: 26.25, HEADER_ROW: 63.75}
# rev02's own data rows run 51 to 140 -- Excel auto-fitting a wrapped description,
# not a constant anyone typed. So the height is left to the same rule PPMH gave
# (one line, or two where the text carries a newline) and the format gate does not
# compare data-row heights, because there is nothing stable to compare.
DATA_H, DATA_H_WRAP = 27.6, 41.4
# rev02 freezes at A21 -- everything down to and including its first priced row.
# Computed from FIRST_DATA_ROW in finish() rather than written as "A21", so it
# stays correct if the grid is ever shifted down. PPMH froze columns instead (I1).
FREEZE_OFFSET = 2
ZOOM = 85                          # rev02; PPMH was 70

_BANNER_FILL = PatternFill("solid", fgColor="FFFFFFCC")
_SELL_FILL = PatternFill("solid", fgColor=Color(theme=9, tint=0.8))
_INPUT_FILL = PatternFill("solid", fgColor="FFFFFF00")
_REVIEW_FILL = PatternFill("solid", fgColor="FFFFF2CC")
_NA_FILL = PatternFill("solid", fgColor="FFF2F2F2")
_SELL_COLS = {"M", "S", "X", "AA", "AS"}    # theme-9 tinted in their sheet

_THIN, _MED = Side(style="thin"), Side(style="medium")
_RED = "FFFF0000"


def _bd(col, top="thin", bottom="thin"):
    return Border(left=_MED if col in _MED_LEFT else _THIN,
                  right=_MED if col in _MED_RIGHT else _THIN,
                  top=_MED if top == "medium" else _THIN,
                  bottom=_MED if bottom == "medium" else _THIN)


def _span(ws, row, first, last, text, font, fill=None, top="thin", bottom="thin"):
    """A banner written with centerContinuous, the way their sheet does it.

    Their row 16/17 banners are NOT merged cells -- the text sits in the first
    column and the run is centred across the rest. Reproducing that keeps the
    grid free of merges, which is what lets a row be re-read column by column.
    """
    for i in range(CI(first), CI(last) + 1):
        c = ws.cell(row, i)
        c.value = text if i == CI(first) else None
        c.font = font
        c.alignment = Alignment(horizontal="centerContinuous", vertical="center",
                                wrap_text=True)
        if fill:
            c.fill = fill
        col = L(i)
        c.border = Border(left=_MED if col == first else None,
                          right=_MED if col == last else None,
                          top=_MED if top == "medium" else None,
                          bottom=_MED if bottom == "medium" else None)


# --- the vendor rate blocks across the top ----------------------------------
# (key, first column, headers, title fill). The MRP column is always the third
# from the right -- 5-wide blocks put it at +2, 6-wide at +3.
BLOCKS = [
    ("conduit", "G", ["SR NO.", "PRECISION", "MRP", "PR.", "SELL"],
     PatternFill("solid", fgColor=Color(theme=5))),
    ("wire", "O", ["SR NO.", " DESCRIPTION", "MRP PER MTR.", "P.R.", "SELL"],
     PatternFill("solid", fgColor="FFFFC000")),
    ("switch", "W", ["SR NO.", " DESCRIPTION", "CODE", "MRP", "P.R.", "SELL"],
     PatternFill("solid", fgColor="FFFFCCFF")),
    ("plate", "AC", ["SR NO.", " DESCRIPTION", "CODE", "MRP", "P.R.", "SELL"],
     PatternFill("solid", fgColor="FFFFCCFF")),
    ("box", "AI", ["SR NO.", " DESCRIPTION", "CODE", "MRP", "P.R.", "SELL"],
     PatternFill("solid", fgColor="FFFFCCFF")),
]
# The block title names the RANGE, not just the maker -- the team head theirs
# "LEGRAND MYRIUS WHITE 2026", and "LEGRAND" alone would not say which range was
# priced. No year is appended: the price book holds the effective date, and a year
# guessed here would be a date we did not read off a document.
MAKE_TITLES = {"LEGRAND": "LEGRAND MYRIUS WHITE"}

# Their third scratch column is headed "DISC." on the Legrand blocks. Ours says
# SELL and holds purchase+margin: under MARGIN ALWAYS there is no discount to put
# there, and a margin under a "DISC." header is a mislabel waiting to be quoted.
BLOCK_HEADER_DEVIATIONS = {"switch": "DISC.", "plate": "DISC.", "box": "DISC."}

_BLOCK_PROFILE = {"conduit": ("pipe_purchase_disc", "pipe_sell_margin"),
                  "wire": ("wire_purchase_disc", "wire_sell_margin"),
                  "switch": ("switch_purchase_disc", "switch_sell_margin"),
                  "plate": ("switch_purchase_disc", "switch_sell_margin"),
                  "box": ("switch_purchase_disc", "switch_sell_margin")}


def block_of(role):
    """Which rate block a role belongs in. Explicit, never guessed by substring."""
    if role.startswith("PLATE_"):
        return "plate"
    if role.startswith("BOX_"):
        return "box"
    if role.startswith(("PIPE_", "JB_")) or role in ("SADDLE", "BEND", "COUPLER"):
        return "conduit"
    if role.startswith("WIRE_") or role.startswith("CABLE_"):
        return "wire"
    return "switch"


def an_label(roles):
    """AN is the grid's flex slot -- head it after whatever the job put there.

    The team's own sheets prove it moves: rev01 heads AN "6A Bell push MRP",
    PPMH heads it "RJ-45/11". Both are right for their job.
    """
    rs = set(roles)
    if rs & {"DATA_RJ45", "DATA_RJ11"}:
        return "RJ-45/11"
    if "BELL_PUSH" in rs:
        return "6A Bell push MRP"
    return "RJ-45/11"


def _band_labels(table):
    """Row 17's labels, from what the job actually prices."""
    wire = "FRLSH" if any(r.startswith("WIRE_FR_LSH") for r in table.by_role) else "FR"
    od, grade = "25", "MMS"
    for role, rate in table.by_role.items():
        if role.startswith("PIPE_"):
            grade = role.split("_")[-1]
            digits = "".join(ch for ch in (rate.description or "") if ch.isdigit())
            od = digits[:2] if len(digits) >= 2 else od
            break
    return {"wire": wire, "od": od, "grade": grade}


def write_rate_blocks(ws, table, master_cellmap, profile=None):
    """The five blocks across the top. Returns {role: "$I$3"} -- in-sheet, so the
    data rows read like the team's own (`=Q4`), not like cross-sheet plumbing.

    Each MRP cell is itself `='MASTER PRICE LIST'!$F$n`, so Tab 1 stays the single
    place a rate is written and this block is a live view of it.
    """
    cellmap, used_rows = {}, [BLOCK_FIRST_ROW]
    for key, col0, headers, title_fill in BLOCKS:
        roles = sorted(r for r in table.by_role if block_of(r) == key)
        if not roles:
            continue
        c0, mrp_i = CI(col0), len(headers) - 3
        makes = {(table.by_role[r].make or "?") for r in roles}
        vendor = any(table.by_role[r].basis == "VENDOR_QUOTE" for r in roles)
        title = "/".join(MAKE_TITLES.get(m.upper(), m.upper())
                         for m in sorted(makes))
        title += " (VENDOR INQUIRY)" if vendor else ""

        _span(ws, 1, col0, L(c0 + len(headers) - 1), title,
              Font(name="Calibri", size=10, bold=True), title_fill,
              top="medium", bottom="medium")
        for i, h in enumerate(headers):
            c = ws.cell(2, c0 + i, h)
            c.font = Font(name="Calibri", size=10, bold=True)
            c.alignment = Alignment(horizontal="center", vertical="center",
                                    wrap_text=True)
            c.border = Border(left=_THIN, right=_THIN, top=_MED, bottom=_THIN)

        r, sr = BLOCK_FIRST_ROW, 1
        by_part = {}
        disc, marg = _rates(profile, key)
        for role in roles:
            rate = table.by_role[role]
            # One part can fill two roles -- "1/2m metalbox" is BOX_1M and BOX_2M.
            # List it ONCE, or the block reads like a duplicate-entry bug.
            part = (rate.code, rate.mrp, rate.description)
            if part in by_part:
                cellmap[role] = by_part[part]
                continue
            mrp_col = L(c0 + mrp_i)
            addr = f"${mrp_col}${r}"
            by_part[part] = cellmap[role] = addr

            ws.cell(r, c0, sr)
            ws.cell(r, c0 + 1, rate.description)
            if len(headers) == 6:
                ws.cell(r, c0 + 2, rate.code or "")
            src = master_cellmap.get(role)
            ws.cell(r, c0 + mrp_i, f"={src}" if src else rate.mrp)
            pr = L(c0 + mrp_i + 1)
            ws.cell(r, c0 + mrp_i + 1, f"={addr}-({addr}*{disc:g})")
            ws.cell(r, c0 + mrp_i + 2, f"=${pr}${r}+(${pr}${r}*{marg:g})")
            for i in range(len(headers)):
                c = ws.cell(r, c0 + i)
                c.font = Font(name="Calibri", size=10)
                c.alignment = Alignment(
                    horizontal="left" if i == 1 else "center", vertical="center")
                c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
                if i >= mrp_i:
                    c.number_format = "0.00"
            r, sr = r + 1, sr + 1
        used_rows.append(r - 1)
    return cellmap, max(used_rows)


def _rates(profile, key):
    disc_key, marg_key = _BLOCK_PROFILE[key]
    if profile is None:
        return PC.Profile.DEFAULTS[disc_key], PC.Profile.DEFAULTS[marg_key]
    return profile.get(None, disc_key), profile.get(None, marg_key)


# --- tab 1: the master price list -------------------------------------------
MASTER_TAB = "MASTER PRICE LIST"
_MASTER_COLS = ["Sr", "Item", "Description", "Make", "Code", "MRP", "Unit",
                "Price basis", "Confidence", "Basis"]
_M_HDR_FILL = PatternFill("solid", fgColor="FF00B0F0")


def write_master_tab(ws, table):
    """Tab 1: every item, its make and its MRP -- the one place a rate is written.

    Returns {role: "'MASTER PRICE LIST'!$F$5"}. The WORKING blocks point here.
    """
    ws.cell(1, 1, "POINT WIRING -- MASTER PRICE LIST").font = Font(bold=True, size=13)
    ws.cell(2, 1, f"derived from {table.source}; every rate read from the price "
                  f"book by code -- none typed").font = Font(italic=True, size=9)
    for i, h in enumerate(_MASTER_COLS, start=1):
        c = ws.cell(4, i, h)
        c.font = Font(name="Calibri", size=10, bold=True)
        c.fill = _M_HDR_FILL
        c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
        c.alignment = Alignment(horizontal="center", vertical="center",
                                wrap_text=True)

    cellmap, r, sr = {}, 5, 1
    for role in sorted(table.by_role):
        rate = table.by_role[role]
        unit = "per metre" if role.startswith(("WIRE_", "PIPE_", "CABLE_")) else "each"
        vals = [sr, role.replace("_", " ").title(), rate.description, rate.make,
                rate.code, rate.mrp, unit, rate.basis,
                f"{getattr(rate, 'confidence', 100)}%", rate.remark]
        for i, v in enumerate(vals, start=1):
            c = ws.cell(r, i, v)
            c.font = Font(name="Calibri", size=10)
            c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
            c.alignment = Alignment(vertical="center",
                                    wrap_text=i in (3, 10),
                                    horizontal="center" if i in (1, 5, 6, 7, 9) else None)
            if i == 6:
                c.number_format = "0.00"
            if getattr(rate, "confidence", 100) < 100 or rate.problem:
                c.fill = _REVIEW_FILL
        cellmap[role] = f"'{MASTER_TAB}'!$F${r}"
        r, sr = r + 1, sr + 1

    for i, w in enumerate([5, 22, 46, 12, 13, 11, 10, 18, 11, 60], start=1):
        ws.column_dimensions[L(i)].width = w
    return cellmap


MASTER_LIST_TAB = "Master Price List"
_M_TITLE_ROW, _M_HDR_ROW, _M_FIRST_ROW = 2, 3, 4
# Our two columns sit AFTER their eight, so their span stays byte-for-byte theirs
# -- the same rule the gland block follows on the team's working sheet.
_M_OURS = ["Confidence", "Why this part"]


def write_master_list_tab(ws, picks, lines=None):
    """STEP 1's deliverable: the master price list, in the team's own layout.

    rev02's `M` tab, column for column: title in A2, headers in row 3, data from
    row 4, `Make` in H written once per block and inherited down. **MRP is left
    EMPTY** -- the items are what step 1 settles, and the rate is filled once the
    list is approved. An empty MRP is also exactly how their own workflow reads:
    "after the items are done, everything is done other than the MRP".

    `lines` is [(line_no, description, sheet_row)] from the requirement, and is
    reproduced VERBATIM below the list (user, 2026-08-03: "you also have to again
    copy-paste the description as well"). It goes below rather than above so the
    team's own block keeps starting at A2/row 3 -- the same rule every other
    output here follows: their span stays theirs, ours is appended.

    `picks` is [(role, Pick)]; the roles are ordered by `housevocab.sort_key`.
    """
    ws.cell(_M_TITLE_ROW, 1, HV.TITLE).font = Font(name="Calibri", size=11,
                                                   bold=True)
    for i, h in enumerate(HV.COLUMNS, start=1):
        if h is None:
            continue
        c = ws.cell(_M_HDR_ROW, i, h)
        c.font = Font(name="Calibri", size=11, bold=True)
        c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
        c.alignment = Alignment(horizontal="center", vertical="center",
                                wrap_text=True)
    for j, h in enumerate(_M_OURS):
        c = ws.cell(_M_HDR_ROW, len(HV.COLUMNS) + 1 + j, h)
        c.font = Font(name="Calibri", size=11, bold=True)
        c.fill = _M_HDR_FILL
        c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
        c.alignment = Alignment(horizontal="center", vertical="center",
                                wrap_text=True)

    r, last_make = _M_FIRST_ROW, None
    for role, p in picks:
        cat, sub, desc, house = HV.describe(role)
        make = p.make or HV.DEFAULT_MAKE.get(role) or ""
        # Make is written ONCE per block and inherited, the way their sheet does
        # it. Writing it on every row round-trips differently from theirs.
        show_make = make if make != last_make else None
        if make:
            last_make = make
        why = p.reason
        if not house:
            why = f"{why}; described in our words -- not on the team's own list"
        vals = [cat, sub, desc, p.code, None, p.action_label, None, show_make,
                f"{p.confidence}%", why]
        for i, v in enumerate(vals, start=1):
            c = ws.cell(r, i, v)
            c.font = Font(name="Calibri", size=11)
            c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
            c.alignment = Alignment(vertical="center",
                                    wrap_text=i in (3, 10),
                                    horizontal="center" if i in (4, 5, 9) else None)
            if i == 5:
                c.number_format = "0.00"
                c.fill = _INPUT_FILL          # "this is what gets filled next"
            if p.needs_decision:
                c.fill = _REVIEW_FILL
        r += 1

    if lines:
        r = _write_requirement(ws, r + 1, lines)

    for i, w in enumerate([20, 16, 34, 17, 11, 15, 3, 18, 11, 62], start=1):
        ws.column_dimensions[L(i)].width = w
    return r - 1


_M_MRP_COL = HV.COLUMNS.index("MRP") + 1     # E -- never a hardcoded letter
_M_DESC_COL = HV.COLUMNS.index("Description") + 1


def read_master_list_mrp(path, roles):
    """{role: rate} for every rate TYPED ONTO the step-1 sheet by hand.

    A vendor quote does not arrive as a price list -- it arrives as the user
    filling the blank MRP cell in. That figure is a JOB INPUT and the build must
    read it back, or the sheet shows Rs 106 against a row that still prices REVIEW.
    Read with `data_only=True` so a typed value is taken, never a formula string.
    """
    wb = openpyxl.load_workbook(path, data_only=True)
    if MASTER_LIST_TAB not in wb.sheetnames:
        return {}
    ws = wb[MASTER_LIST_TAB]
    want = {}
    for role in roles:
        want.setdefault(HV.describe(role)[2], []).append(role)
    out = {}
    for r in range(_M_FIRST_ROW, ws.max_row + 1):
        desc = ws.cell(r, _M_DESC_COL).value
        for role in want.get(str(desc).strip() if desc else "", []):
            v = ws.cell(r, _M_MRP_COL).value
            if role not in out and isinstance(v, (int, float)):
                out[role] = float(v)
            break
    return out


def fill_master_list_mrp(ws, roles, table):
    """STEP 2 writes the rate INTO STEP 1's OWN sheet. Returns the cellmap.

    ONE FILE, ONE LIST (user, 2026-08-03: *"this will create a lot of confusion.
    You have to write MRP in the same sheet that you have generated from step
    one"*). Step 2 used to build a second, differently-laid-out master tab in a
    new workbook, so the list the user approved and the list that got priced were
    two files with two column orders -- and the approved one kept showing a blank
    MRP forever, which is exactly how it read: unpriced.

    The row for a role is found by its DESCRIPTION, not by position: the sheet is
    a deliverable the user may have re-ordered or annotated, and a positional
    write would put a wire rate on a conduit row without noticing. A role whose
    row cannot be found is raised, never skipped -- a rate that silently lands
    nowhere is the one failure this whole step exists to prevent.
    """
    want = {}
    for role in roles:
        want.setdefault(HV.describe(role)[2], []).append(role)

    cellmap, seen = {}, set()
    for r in range(_M_FIRST_ROW, ws.max_row + 1):
        desc = ws.cell(r, HV.COLUMNS.index("Description") + 1).value
        for role in want.get(str(desc).strip() if desc else "", []):
            if role in seen:
                continue
            seen.add(role)
            rec = table.by_role.get(role)
            mrp = getattr(rec, "mrp", None) if rec is not None else None
            c = ws.cell(r, _M_MRP_COL)
            # A missing rate stays BLANK, never 0 -- "not quoted yet" must not
            # read as "free". Same rule as the labour cell and the gland Net Rate.
            #
            # But NEVER blank a figure the user typed in. The vendor cells are the
            # one place the sheet is an INPUT, and a re-run that clears them
            # destroys the quote they just entered -- silently, since the row goes
            # back to REVIEW and looks like it was never filled.
            if mrp in (None, "") and isinstance(c.value, (int, float)):
                cellmap[role] = f"'{ws.title}'!${L(_M_MRP_COL)}${r}"
                break
            c.value = mrp if mrp not in (None, "") else None
            c.number_format = "0.00"
            if mrp not in (None, ""):
                c.fill = PatternFill(fill_type=None)
            cellmap[role] = f"'{ws.title}'!${L(_M_MRP_COL)}${r}"
            break

    missing = [r for r in roles if r not in cellmap]
    if missing:
        raise KeyError("no row on the step-1 sheet for: " + ", ".join(missing))
    # No freeze panes (user, 2026-08-03). Cleared here as well as at write time,
    # so a sheet written by an EARLIER step 1 -- which is the one holding the
    # user's typed vendor rates and must not be regenerated -- loses it too.
    ws.freeze_panes = None
    return cellmap


def _write_requirement(ws, r, lines):
    """The requirement's own lines, verbatim, under the item list."""
    c = ws.cell(r, 1, "THE REQUIREMENT (copied from the enquiry, unchanged)")
    c.font = Font(name="Calibri", size=11, bold=True)
    r += 1
    for i, h in enumerate(["Line", "Description"], start=1):
        c = ws.cell(r, i, h)
        c.font = Font(name="Calibri", size=11, bold=True)
        c.fill = _M_HDR_FILL
        c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
        c.alignment = Alignment(horizontal="center", vertical="center")
    r += 1
    ws.merge_cells(start_row=r - 1, start_column=2, end_row=r - 1, end_column=10)
    # read_lines yields 4-tuples (the 4th says whether the row is quantified);
    # older callers still pass 3. Take the first three either way.
    for ln, desc, _row, *_rest in lines:
        # A synthetic "row N" is OUR bookkeeping for a line the sheet gave no
        # number -- print it blank rather than inventing a line number they would
        # then look for in their own enquiry.
        ws.cell(r, 1, "" if str(ln).startswith("row ") else str(ln)).font = \
            Font(name="Calibri", size=11)
        c = ws.cell(r, 2, desc)
        c.font = Font(name="Calibri", size=11)
        c.alignment = Alignment(vertical="top", wrap_text=True)
        # B..J so a 380-character point-wiring description has room to wrap; the
        # item list above only uses A..J too, so nothing is pushed sideways.
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=10)
        for i in (1, 2):
            ws.cell(r, i).border = Border(left=_THIN, right=_THIN, top=_THIN,
                                          bottom=_THIN)
        ws.row_dimensions[r].height = max(30.0, 15.0 * (1 + len(desc) // 110))
        r += 1
    return r


PROPOSAL_TAB = "PROPOSED ITEMS"
# Tab 1's columns MINUS the two that are a rate. What is being approved is the
# ITEM -- which part, from which make -- so showing a price here invites the list
# to be read as a quote and signed off as one.
_PROPOSAL_COLS = ["Sr", "Item", "Description", "Make", "Code", "Unit",
                  "Confidence", "Why this part", "Alternates", "OK? (y/n)"]


def write_proposal_tab(ws, picks):
    """The item list for the user's go-ahead. NO RATES, on purpose.

    `picks` is [(role, Pick)] in display order. The last column is left empty for
    the user to mark up -- the approval is a decision, and a decision wants a place
    to be written down.
    """
    ws.cell(1, 1, "POINT WIRING -- PROPOSED ITEM LIST (for approval)").font = \
        Font(bold=True, size=13)
    ws.cell(2, 1, "These are the parts the job needs. Rates are attached AFTER "
                  "you approve this list -- nothing here is priced.").font = \
        Font(italic=True, size=9)

    for i, h in enumerate(_PROPOSAL_COLS, start=1):
        c = ws.cell(4, i, h)
        c.font = Font(name="Calibri", size=10, bold=True)
        c.fill = _M_HDR_FILL
        c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
        c.alignment = Alignment(horizontal="center", vertical="center",
                                wrap_text=True)

    r, sr = 5, 1
    for role, p in picks:
        unit = "per metre" if role.startswith(("WIRE_", "PIPE_", "CABLE_")) else "each"
        vals = [sr, role.replace("_", " ").title(), p.description, p.make, p.code,
                unit, f"{p.confidence}%", p.reason,
                ", ".join(p.alternates) if p.alternates else "", None]
        for i, v in enumerate(vals, start=1):
            c = ws.cell(r, i, v)
            c.font = Font(name="Calibri", size=10)
            c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
            c.alignment = Alignment(vertical="center", wrap_text=i in (3, 8, 9),
                                    horizontal="center" if i in (1, 5, 6, 7, 10)
                                    else None)
            if p.needs_decision:
                c.fill = _REVIEW_FILL
        r, sr = r + 1, sr + 1

    for i, w in enumerate([5, 22, 46, 12, 13, 10, 11, 54, 22, 10], start=1):
        ws.column_dimensions[L(i)].width = w
    return r - 1


# --- the calculation grid ----------------------------------------------------
def write_grid_header(ws, table, first_free_row=None):
    """The banners, the coloured bands, the 48 headers -- from BASE_ROWS down."""
    # Recomputed from BASE_ROWS every call, so building two jobs in one process
    # does not shift the second one twice.
    global TITLE_ROW, BAND_ROW, HEADER_ROW, FIRST_DATA_ROW
    # No block above the grid -> NO SHIFT. Applying the formula unconditionally
    # pushed the grid two rows down now that BASE_ROWS starts at 1, putting back
    # part of the blank margin this change exists to remove.
    shift = max(0, first_free_row + 3 - BASE_ROWS[0]) if first_free_row else 0
    TITLE_ROW, BAND_ROW, HEADER_ROW, FIRST_DATA_ROW = (r + shift for r in BASE_ROWS)

    f9b = Font(name="Calibri", size=9, bold=True)
    for first, last, text in BANNERS:
        _span(ws, TITLE_ROW, first, last, text, f9b, _BANNER_FILL,
              top="medium", bottom="medium")

    subs = _band_labels(table)
    for first, last, text, fill in BANDS:
        _span(ws, BAND_ROW, first, last, text.format(**subs), f9b,
              PatternFill("solid", fgColor=fill), bottom="medium")

    labels = dict(HEADERS)
    labels["AN"] = an_label(table.by_role)
    for col, _ in HEADERS:
        c = ws[f"{col}{HEADER_ROW}"]
        c.value = labels[col]
        c.font = Font(name="Calibri", size=10, bold=True,
                      color=_RED if col in RED_COLS else None)
        c.border = _bd(col, top="medium")
        c.alignment = Alignment(horizontal="center", vertical="center",
                                wrap_text=col != "B")   # theirs: B18 unwrapped
        if col in _SELL_COLS:
            c.fill = _SELL_FILL
    for r, h in ROW_H.items():
        ws.row_dimensions[r].height = h


def style_data_row(ws, r, status, description="", last=False):
    for col, _ in HEADERS:
        c = ws[f"{col}{r}"]
        c.font = Font(name="Calibri", size=10, bold=col == "AV",
                      color=_RED if col in RED_COLS else None)
        c.border = _bd(col, bottom="medium" if last else "thin")
        c.alignment = Alignment(horizontal="left" if col == "B" else "center",
                                vertical="center", wrap_text=col == "B")
        if col in PCT_COLS:
            c.number_format = "0%"
        elif col == "N":
            # rev02 prints the conduit MRP as a whole number; PPMH used 0.00.
            c.number_format = "0"
        elif col in GENERAL_COLS:
            c.number_format = "General"
        elif col not in ("A", "B"):
            c.number_format = "0.0"
        if col in INPUT_COLS:
            c.fill = _INPUT_FILL       # the team paint AC yellow: "you fill this"
        elif col in _SELL_COLS:
            c.fill = _SELL_FILL
        if status == "REVIEW":
            c.fill = _REVIEW_FILL
        elif status == "N/A":
            c.fill = _NA_FILL
    ws.row_dimensions[r].height = DATA_H_WRAP if "\n" in (description or "") else DATA_H


def _fmt_qty(v):
    return f"{v:g}"


def row_formulas(r, row, cellmap, spec):
    """Every WORKING cell for one data row, as {column: value-or-formula}.

    `cellmap` is {role: absolute address of that role's MRP}. Since 2026-08-03 the
    build passes the MASTER PRICE LIST map, so the formulas read
    `='MASTER PRICE LIST'!$F$28` -- rev02's own idiom (`=M!E28`), one hop from the
    single place a rate is written. It used to be the in-sheet rate-block map.
    Either shape works here because this function only ever concatenates addresses.
    """
    out = {}
    n = spec.length_m
    wire = cellmap.get(spec.wire_role)
    pipe = cellmap.get(spec.pipe_role)

    if wire and n:
        # WIRE BY THE METRE IS ONE CONDUCTOR. The three columns are a POINT's
        # phase, neutral and earth pulled down one run; a wire line's quantity is
        # already the total metres of single-core wire, so filling all three
        # trebles it. `price_row` computes it the same way -- the written formula
        # and the computed value must express the same arithmetic.
        pairs = ((("C", "D"),) if spec.point_type == PL.MATERIAL_WIRE
                 else (("C", "D"), ("E", "F"), ("G", "H")))
        for src, tot in pairs:
            out[src] = f"={cellmap.get(spec.earth_role, wire) if src == 'G' else wire}"
            out[tot] = f"={src}{r}*{_fmt_qty(n)}"
        out["I"] = f"=D{r}+F{r}+H{r}"
        out["J"] = row["J"]
        out["K"] = f"=I{r}-(I{r}*J{r})"
        out["L"] = row["L"]
        out["M"] = f"=K{r}+(K{r}*L{r})"      # MARGIN ALWAYS, on the purchase rate

    if pipe and n:
        out["N"] = f"={pipe}"
        out["O"] = f"=N{r}*{_fmt_qty(n)}"
        out["P"] = row["P"]
        out["Q"] = f"=O{r}-(O{r}*P{r})"
        out["R"] = row["R"]
        out["S"] = f"=Q{r}+(Q{r}*R{r})"          # margin ADDS

    jb, sad, bnd, cpl, jb1 = spec.fittings
    terms = []
    for role, qty in (("JB_4WAY", jb), ("SADDLE", sad), ("BEND", bnd),
                      ("COUPLER", cpl), ("JB_1WAY", jb1)):
        if qty and cellmap.get(role):
            terms.append(f"({cellmap[role]}*{qty})")
    if terms:
        out["T"] = "=" + "+".join(terms)
        out["U"] = row["U"]
        out["V"] = f"=T{r}-(T{r}*U{r})"
        out["W"] = row["W"]
        out["X"] = f"=V{r}+(V{r}*W{r})"          # margin ADDS, never subtracts

    out["Y"] = row["Y"]
    # Labour is a project input: blank until it is TYPED -- or STATED. The profile
    # carries a per-line figure and `price_row` computes AC/AD from it, but the
    # writer used to drop it, so a job that stated its labour still handed back an
    # empty column and a blank grand total. A supplied figure that never reaches
    # the sheet is the same failure as a missing one. The cell keeps its yellow
    # "you fill this" fill either way, and AD stays the guarded formula so a hand
    # edit still flows through.
    if row["AC"] is not None:
        out["AC"] = row["AC"]
    # Sum the legs THIS ROW ACTUALLY HAS. Demanding all three meant a
    # conduit-only line -- Adani's 1,050 m of PVC conduit, which buys pipe and
    # fittings but no wire -- had every component priced and NO TOTAL, which
    # reads as free rather than as costed. A leg that does not apply is not a
    # leg that is missing.
    zt = [c for c in ("V", "Q", "K") if out.get(c) is not None]
    if zt:
        out["Z"] = "=" + "+".join(f"{c}{r}" for c in zt)
    at = [c for c in ("X", "S", "M") if out.get(c) is not None]
    if at:
        out["AA"] = "=" + "+".join([f"Y{r}"] + [f"{c}{r}" for c in at])
        # Blank labour -> blank total: "not costed yet" must not read as "free".
        out["AD"] = f'=IF(AC{r}="","",AC{r}+AA{r})'

    if spec.switch_kit and row["AO"] is not None:
        for role, qty in spec.switch_kit:
            col, ref = PC.switch_column(role), cellmap.get(role)
            if not col or not ref:
                continue
            term = f"{ref}*{qty}" if qty != 1 else f"{ref}"
            out[col] = f"={out[col][1:]}+{term}" if col in out else f"={term}"
        out["AO"] = f"=SUM(AE{r}:AN{r})"         # never a hand-typed subset
        out["AP"] = row["AP"]
        out["AQ"] = f"=AO{r}-(AO{r}*AP{r})"
        out["AR"] = row["AR"]
        out["AS"] = f"=AQ{r}+(AQ{r}*AR{r})"  # MARGIN ALWAYS, on the purchase rate
        # Sum the legs the row HAS, exactly as Z and AA above already do. A
        # board-only line has a switch block and no run, so requiring the pipe
        # leg left it with no line total -- and AU is what the BOQ quantity
        # multiplies. Mirrors `price_row`; the two must express the same sum.
        # Guarded on the SWITCH leg, and then summing the legs the row has --
        # mirrors `price_row`, which the "computed must equal the written
        # formula" rule requires. The team leaves these three empty on a line
        # with no switch, and a board-only line has nothing BUT a switch.
        tt = [ck for ck in ("AQ", "V", "Q", "K") if out.get(ck) is not None]
        ut = [ck for ck in ("X", "S", "M", "Y", "AS") if out.get(ck) is not None]
        if "AQ" in out:
            out["AT"] = "=" + "+".join(f"{ck}{r}" for ck in tt)
        if "AS" in out:
            out["AU"] = "=" + "+".join(f"{ck}{r}" for ck in ut)
            out["AV"] = f'=IF(AC{r}="","",AC{r}+AU{r})'
    return out


def finish(ws):
    for col, w in WIDTHS.items():
        ws.column_dimensions[col].width = w
    # NO FREEZE PANES (user, 2026-08-03: "don't worry about freezing... just give
    # me the output without doing any freezing"). Measured off their sheet
    # originally; the user does not want it, and a preference beats a measurement.
    ws.sheet_view.zoomScale = ZOOM
