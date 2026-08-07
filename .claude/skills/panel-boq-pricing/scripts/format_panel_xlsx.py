"""`format_panel_columns.py`, spoken to openpyxl instead of the Sheets API.

Same contract, same two hard-won rules:

  - **Sample per row, not once.** A BOM's rows are not uniform. Sampling one
    "body" style from the first row under the header picks up whatever that row
    happens to be -- usually a dark section band with white bold text -- and
    cloning it onto all 231 rows puts white text on the whole block.
  - **Enforce contrast; never inherit it.** A confidence rule that repaints the
    background owns the readability of that cell, so it sets the font colour
    too. Otherwise the cloned white font lands on pale yellow and the model and
    the MRP are invisible.

Keep this file and `format_panel_columns.py` in step: they are one spec with two
renderers.
"""
from copy import copy

# The confidence palette, identical to the Sheets renderer's.
GREEN = "FFD9F0D4"    # 100%  - trust it
YELLOW = "FFFFF2CC"   # 90/75 - glance at it
ORANGE = "FFFCD9BA"   # 60/50/40 - confirm it
RED = "FFF5CCCC"      # REVIEW - human needed
GREY = "FFF0F0F0"     # N/A    - out of scope
GREY_TEXT = "FF6B6B6B"
INK = "FF1F1F1F"      # readable on every pastel above

CONF_FILL = {
    "100%": GREEN, "90%": YELLOW, "75%": YELLOW,
    "60%": ORANGE, "50%": ORANGE, "40%": ORANGE,
    "REVIEW": RED, "N/A": GREY,
}

# (width, alignment, number format) per derived column, in OUT_COLS order.
COL_STYLE = [
    (20, "center", None),                      # MODEL (auto)
    (12, "right", "#,##0"),                    # MRP (auto)
    (11, "center", None),                      # Confidence
    (60, "left", None),                        # Remarks
    (11, "center", None),                      # Model match?
    (14, "right", "+#,##0;-#,##0;0"),          # MRP diff
]


def _lum(hexrgb):
    h = hexrgb[-6:]
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _readable_on(bg):
    return "FFFFFFFF" if _lum(bg) < 0.5 else INK


def _bg_of(cell):
    f = cell.fill
    if f and f.fill_type == "solid" and f.fgColor and f.fgColor.type == "rgb":
        rgb = f.fgColor.rgb
        if isinstance(rgb, str) and rgb not in ("00000000",):
            return rgb
    return "FFFFFFFF"


def apply(wb, tabs, out_header="MODEL (auto)", verbose=True):
    """Style the derived block on each tab, cloning that tab's own look."""
    from openpyxl.styles import Alignment, Font, PatternFill

    for tab in tabs:
        ws = wb[tab]

        # Find our block and the tab's ITEM DESCRIPTION column, by label.
        hrow = start = item_col = None
        for r in range(1, min(30, ws.max_row) + 1):
            vals = {str(ws.cell(r, c).value or "").strip().upper(): c
                    for c in range(1, ws.max_column + 1)}
            if out_header.upper() in vals and "ITEM DESCRIPTION" in vals:
                hrow, start = r, vals[out_header.upper()]
                item_col = vals["ITEM DESCRIPTION"]
                break
        if hrow is None:
            continue

        width = sum(1 for c in range(start, ws.max_column + 1)
                    if str(ws.cell(hrow, c).value or "").strip())

        # -- header: clone the tab's own header cell, force it bold + centred --
        src = ws.cell(hrow, item_col)
        for i in range(width):
            cell = ws.cell(hrow, start + i)
            cell.font = Font(name=src.font.name, size=src.font.size, bold=True,
                             color=_readable_on(_bg_of(src)))
            cell.fill = copy(src.fill)
            cell.border = copy(src.border)
            cell.alignment = Alignment(horizontal="center", vertical="center",
                                       wrap_text=True)

        # -- body: sample the host row, clone it, then let the confidence
        #    colour-coding overrule the fill AND the ink together --
        conf_col = start + 2
        for r in range(hrow + 1, ws.max_row + 1):
            host = ws.cell(r, item_col)
            host_bg = _bg_of(host)
            for i in range(width):
                cell = ws.cell(r, start + i)
                w, align, numfmt = COL_STYLE[i] if i < len(COL_STYLE) else (
                    14, "left", None)
                cell.fill = copy(host.fill)
                cell.border = copy(host.border)
                cell.font = Font(name=host.font.name,
                                 size=9 if i == 3 else host.font.size,
                                 bold=host.font.bold,
                                 color=_readable_on(host_bg))
                cell.alignment = Alignment(horizontal=align, vertical="center",
                                           wrap_text=(i in (2, 3)))
                if numfmt:
                    cell.number_format = numfmt

            conf = str(ws.cell(r, conf_col).value or "").strip()
            shade = CONF_FILL.get(conf)
            if shade:
                ink = GREY_TEXT if conf == "N/A" else INK
                for i in range(width):
                    cell = ws.cell(r, start + i)
                    cell.fill = PatternFill("solid", fgColor=shade)
                    # the fill and the ink move together, always
                    cell.font = Font(name=cell.font.name, size=cell.font.size,
                                     bold=(conf == "REVIEW"),
                                     italic=(conf == "N/A"), color=ink)

        for i in range(width):
            w = COL_STYLE[i][0] if i < len(COL_STYLE) else 14
            ws.column_dimensions[ws.cell(hrow, start + i).column_letter].width = w

        if verbose:
            print(f"  {tab}: styled {width} derived columns "
                  f"from {ws.cell(hrow, start).column_letter}{hrow}")
