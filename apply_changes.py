"""
Adds a CATEGORY column to the 10.1 detail sheet (between B and C) and bifurcates
the 'Control Cables and Terminations' summary row into 'Control Cables' +
'Terminations'.  Manual cell moves (values + styles + merges + widths + formula
rewrites) because openpyxl insert_cols/insert_rows do NOT carry styles/merges.

Usage: python apply_changes.py <in.xlsx> <out.xlsx>
"""
import sys, re
from copy import copy
import openpyxl
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter, column_index_from_string
from openpyxl.formula.tokenizer import Tokenizer, Token
from openpyxl.styles import PatternFill, Alignment

IN, OUT = sys.argv[1], sys.argv[2]
DETAIL = "10.1 NON-CR ELECTRICAL"
SUMMARY = "SUMMERY "

# ----------------------------------------------------------------- helpers
def copy_style(src, dst):
    if src.has_style:
        dst.font = copy(src.font)
        dst.border = copy(src.border)
        dst.fill = copy(src.fill)
        dst.number_format = src.number_format
        dst.protection = copy(src.protection)
        dst.alignment = copy(src.alignment)

_ref = re.compile(r"^(\$?)([A-Za-z]{1,3})(\$?)(\d+)$")
def _shift_ref(val, ins):
    if "!" in val:                      # external / sheet-qualified -> leave
        return val
    out = []
    for p in val.split(":"):
        m = _ref.match(p)
        if not m:
            return val
        ci = column_index_from_string(m.group(2))
        if ci >= ins:
            ci += 1
        out.append(f"{m.group(1)}{get_column_letter(ci)}{m.group(3)}{m.group(4)}")
    return ":".join(out)

def rewrite_formula(f, ins):
    toks = Tokenizer(f)
    parts = []
    for t in toks.items:
        if t.type == Token.OPERAND and t.subtype == Token.RANGE:
            parts.append(_shift_ref(t.value, ins))
        else:
            parts.append(t.value)
    return "=" + "".join(parts)

# ----------------------------------------------------------------- load
wb = openpyxl.load_workbook(IN)

# ================================================================= SUMMARY
sm = wb[SUMMARY]
assert str(sm.cell(12, 2).value).strip().lower().startswith("control cables and termin"), \
    "Row 12 is not the Control Cables row: %r" % sm.cell(12, 2).value

TOTAL_NONCR = 318                       # F23, unchanged by the split
maxr, maxc = sm.max_row, sm.max_column
# shift rows 13..maxr down by one (values + styles), bottom-up
for r in range(maxr, 12, -1):
    for c in range(1, maxc + 1):
        s = sm.cell(r, c); d = sm.cell(r + 1, c)
        d.value = s.value
        copy_style(s, d)
# copy row heights down too
for r in range(maxr, 12, -1):
    if r in sm.row_dimensions:
        sm.row_dimensions[r + 1].height = sm.row_dimensions[r].height

# new row 13 = Terminations : start from a clean copy of row 12's styling
for c in range(1, maxc + 1):
    copy_style(sm.cell(12, c), sm.cell(13, c))

# row 12 -> Control Cables (8 items)
sm.cell(12, 2).value = "Control Cables"
sm.cell(12, 6).value = 8
sm.cell(12, 7).value = 8 / TOTAL_NONCR
# H12 stays 'Done / Filled' (green)

# row 13 -> Terminations (8 items); not priced by cable lookup -> blank status
sm.cell(13, 1).value = None            # sub-row of category I, no new letter
sm.cell(13, 2).value = "Terminations"
sm.cell(13, 6).value = 8
sm.cell(13, 7).value = 8 / TOTAL_NONCR
sm.cell(13, 8).value = None
sm.cell(13, 8).fill = PatternFill(fill_type=None)   # drop the green

# ================================================================= DETAIL
ws = wb[DETAIL]
INS = 3                                 # new column C
maxr, maxc = ws.max_row, ws.max_column

# 0) unmerge everything first (MergedCells are read-only and block the shift)
old_merges = [str(m) for m in ws.merged_cells.ranges]
for m in old_merges:
    ws.unmerge_cells(m)

# 1) shift columns INS..maxc right by one (values + styles), right-to-left
for c in range(maxc, INS - 1, -1):
    for r in range(1, maxr + 1):
        s = ws.cell(r, c); d = ws.cell(r, c + 1)
        d.value = s.value
        copy_style(s, d)

# 2) initialise the new category column (col INS): clear value, borrow B's style
for r in range(1, maxr + 1):
    cc = ws.cell(r, INS)
    cc.value = None
    copy_style(ws.cell(r, 2), cc)
    cc.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

# 3) rewrite every formula (refs to columns >= INS bump by one)
for row in ws.iter_rows():
    for cell in row:
        v = cell.value
        if isinstance(v, str) and v.startswith("="):
            cell.value = rewrite_formula(v, INS)

# 4) re-merge ranges with shifted coordinates
for m in old_merges:
    cr = openpyxl.worksheet.cell_range.CellRange(m)
    c1 = cr.min_col + 1 if cr.min_col >= INS else cr.min_col
    c2 = cr.max_col + 1 if cr.max_col >= INS else cr.max_col
    ws.merge_cells(start_row=cr.min_row, start_column=c1,
                   end_row=cr.max_row, end_column=c2)

# 5) fix column widths (shift dims for cols >= INS by one)
dims = ws.column_dimensions
saved = {}
for letter in list(dims.keys()):
    idx = column_index_from_string(letter)
    if idx >= INS:
        d = dims[letter]
        saved[idx] = (d.width, d.hidden)
        del dims[letter]
for idx, (w, h) in saved.items():
    nl = get_column_letter(idx + 1)
    if w is not None:
        dims[nl].width = w
    dims[nl].hidden = h
dims[get_column_letter(INS)].width = 26.0

# 6) build summary letter -> category-name map (non-CR block, rows 4..22 of sm)
letter_to_cat = {}
for r in range(4, 23):
    a = sm.cell(r, 1).value
    b = sm.cell(r, 2).value
    if isinstance(a, str) and len(a.strip()) == 1 and a.strip().isalpha():
        letter_to_cat[a.strip()] = (b or "").strip()

# 7) assign category per detail row
current = None
in_I = False
sub_term = False
past_data = False
for r in range(1, maxr + 1):
    a = ws.cell(r, 1).value
    b = ws.cell(r, 2).value
    if isinstance(a, str) and ("GRAND TOTAL" in a.upper() or a.strip().upper() == "NOTES"):
        past_data = True
    if past_data:
        cat = ""
    elif a is None and b is None:
        cat = ""                                   # spacer row
    elif isinstance(a, str) and len(a.strip()) == 1 and a.strip().isalpha():
        L = a.strip()
        if L == "I":
            in_I, sub_term, current = True, False, "Control Cables"
        else:
            in_I, current = False, letter_to_cat.get(L, (b or "").strip())
        cat = current
    else:
        if in_I and isinstance(b, str) and "termination" in b.lower():
            sub_term = True
        if in_I:
            current = "Terminations" if sub_term else "Control Cables"
        cat = current or ""
    tgt = ws.cell(r, INS)
    if not isinstance(tgt, MergedCell):     # title/notes rows are merged -> skip
        tgt.value = cat

# 8) header for the new column (match the dark-blue header band of B9)
hdr = ws.cell(9, INS)
hdr.value = "CATEGORY"
copy_style(ws.cell(9, 2), hdr)

wb.save(OUT)
print("saved", OUT)
