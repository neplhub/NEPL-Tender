"""gafmt.py -- the HOUSE GA-sheet format, measured off the team's own tabs.

COPIED VERBATIM into panel-costing-build/scripts/ -- keep the copies
identical. Two renderers, one spec: `apply` (openpyxl) and
`sheets_requests` (Sheets API). Change one, change both.

The visual language (profiled from GA-C1, SACHIN GA-PCC, SWINTOO GA-PDB):
  * Cambria everywhere -- 11 body, 12 bold anchors/section sums, 14 bold
    panel title / H-W-D / grand totals; RED for busbar titles, phase
    letters, labour totals, BB labour, grand totals.
  * Exactly TWO border weights, never thin: MEDIUM frames every
    table/block; DOUBLE draws the elevation (that is what makes it look
    like an engineering drawing).
  * Four fills only: CCFFFF panel-name cell, FFFF99 busbar-chamber cells,
    F8CBAD / DAE3F3 depth callouts.
  * Gridlines ON, zoom 70 (xlsx only -- the Sheets API has no zoom
    property), coloured tab, accounting number formats on money cells.

`galib.ga_matrix` hands us a SPEC (styles per cell, border ops per region,
merges, widths/heights, sheet settings); nothing here re-derives geometry.
"""

# -- palette / constants, exact values off the reference tabs ---------------
CAMBRIA = "Cambria"
RED = "FFFF0000"
GREY = "FF808080"
TITLE_FILL = "FFCCFFFF"     # panel-name cell
BB_FILL = "FFFFFF99"        # busbar-chamber cells in the drawing
DEPTH_FILL_A = "FFF8CBAD"   # 'D - 1000' callout
DEPTH_FILL_B = "FFDAE3F3"   # 'D - 1200' callout

# accounting formats, copied verbatim from GA-C1
ACC_FMT = '_ * #,##0_ ;_ * \\-#,##0_ ;_ * "-"??_ ;_ @_ '
ACC2_FMT = '_ * #,##0.00_ ;_ * \\-#,##0.00_ ;_ * "-"??_ ;_ @_ '

# tab colour: reference uses theme accent @ tint -0.5; effective RGB kept
# for the Sheets API, which has no theme colours
TAB_THEME = 4
TAB_TINT = -0.499984740745262
TAB_RGB = "2E4E6B"

# style key -> attributes. Font name is Cambria on EVERY style; size 11,
# black, no wrap unless said. NO style carries a border -- borders are
# region ops in the spec, never per-style (a cell can sit on two frames).
STYLES = {
    "panel_title":  dict(size=14, bold=True, fill=TITLE_FILL, halign="center"),
    "bold":         dict(bold=True),
    "val":          dict(),
    "val_c":        dict(halign="center"),
    "bold_c":       dict(bold=True, halign="center"),
    "left":         dict(halign="left"),
    "red":          dict(color=RED, halign="center"),
    "red_bold":     dict(bold=True, color=RED, halign="center"),
    "red14":        dict(size=14, bold=True, color=RED, halign="center"),
    "big14":        dict(size=14, bold=True, halign="center"),
    "elev_content": dict(bold=True, wrap=True, halign="center"),
    "elev_bb":      dict(bold=True, wrap=True, halign="center", fill=BB_FILL),
    "elev_stack":   dict(wrap=True, halign="center"),
    "depth_a":      dict(size=12, bold=True, fill=DEPTH_FILL_A, halign="center"),
    "depth_b":      dict(size=12, bold=True, fill=DEPTH_FILL_B, halign="center"),
    "money":        dict(bold=True, halign="center", numfmt=ACC_FMT),
    "money_plain":  dict(halign="center", numfmt=ACC_FMT),
    "kg":           dict(size=12, bold=True, halign="center", numfmt=ACC2_FMT),
    "grand":        dict(size=12, bold=True, color=RED, halign="center",
                         numfmt=ACC_FMT),
    "rate_anchor":  dict(size=12, bold=True, halign="center"),
    "note":         dict(size=9, italic=True, color=GREY, halign="left"),
}


def _font(kw):
    from openpyxl.styles import Font
    return Font(name=CAMBRIA, size=kw.get("size", 11),
                bold=kw.get("bold", False), italic=kw.get("italic", False),
                color=kw.get("color"))


def _apply_borders(ws, ops):
    """Region border ops -> per-cell Border objects, MERGING edges when two
    regions share a cell (the feeder-box wall meets a block frame)."""
    from openpyxl.styles import Border, Side
    sides = {}  # (r, c) -> {edge: style}

    def put(r, c, edge, style):
        sides.setdefault((r, c), {})[edge] = style

    for op in ops:
        r0, c0, r1, c1 = op["range"]
        for edge, style in (op.get("edges") or {}).items():
            if edge == "left":
                for r in range(r0, r1 + 1):
                    put(r, c0, "left", style)
            elif edge == "right":
                for r in range(r0, r1 + 1):
                    put(r, c1, "right", style)
            elif edge == "top":
                for c in range(c0, c1 + 1):
                    put(r0, c, "top", style)
            elif edge == "bottom":
                for c in range(c0, c1 + 1):
                    put(r1, c, "bottom", style)
        if op.get("inner_v"):
            for c in range(c0, c1):
                for r in range(r0, r1 + 1):
                    put(r, c, "right", op["inner_v"])
        if op.get("inner_h"):
            for r in range(r0, r1):
                for c in range(c0, c1 + 1):
                    put(r, c, "bottom", op["inner_h"])

    for (r, c), e in sides.items():
        assert all(s in ("medium", "double") for s in e.values()), \
            f"thin border sneaked in at {(r, c)}"
        cell = ws.cell(r, c)
        old = cell.border
        cell.border = Border(
            left=Side(style=e.get("left")) if e.get("left") else old.left,
            right=Side(style=e.get("right")) if e.get("right") else old.right,
            top=Side(style=e.get("top")) if e.get("top") else old.top,
            bottom=Side(style=e.get("bottom")) if e.get("bottom") else old.bottom,
        )


def apply(ws, spec):
    """Style a worksheet ga_matrix has populated (openpyxl backend)."""
    from openpyxl.styles import Alignment, PatternFill
    from openpyxl.styles.colors import Color
    from openpyxl.utils import get_column_letter

    sheet = spec.get("sheet", {})
    ws.sheet_view.zoomScale = sheet.get("zoom", 70)
    ws.sheet_view.zoomScaleNormal = sheet.get("zoom", 70)
    # gridlines stay ON -- the drawing relies on them; do not touch
    ws.sheet_properties.tabColor = Color(theme=TAB_THEME, tint=TAB_TINT)

    for c, w in spec.get("col_widths", {}).items():
        ws.column_dimensions[get_column_letter(c)].width = w
    for r, h in spec.get("row_heights", {}).items():
        ws.row_dimensions[r].height = h

    for (r, c), key in spec.get("styles", {}).items():
        kw = STYLES[key]
        cell = ws.cell(r, c)
        cell.font = _font(kw)
        cell.alignment = Alignment(horizontal=kw.get("halign"),
                                   vertical="center",
                                   wrap_text=kw.get("wrap", False))
        if kw.get("fill"):
            cell.fill = PatternFill("solid", fgColor=kw["fill"])
        if kw.get("numfmt"):
            cell.number_format = kw["numfmt"]

    _apply_borders(ws, spec.get("borders", []))

    for (r0, c0, r1, c1) in spec.get("merges", []):
        ws.merge_cells(start_row=r0, start_column=c0,
                       end_row=r1, end_column=c1)


# --------------------------------------------------------------------------
# The same spec, spoken to the Sheets API. Mirror of `apply` -- change one,
# change both. (No zoom property exists in the Sheets API; tab colour uses
# the effective RGB since the API has no theme colours.)
# --------------------------------------------------------------------------
def _rgb(hexstr):
    h = hexstr[-6:]
    return {"red": int(h[0:2], 16) / 255, "green": int(h[2:4], 16) / 255,
            "blue": int(h[4:6], 16) / 255}


_B_STYLE = {"medium": "SOLID_MEDIUM", "double": "DOUBLE"}


def sheets_requests(gid, spec):
    reqs = []
    for c, w in spec.get("col_widths", {}).items():
        reqs.append({"updateDimensionProperties": {
            "range": {"sheetId": gid, "dimension": "COLUMNS",
                      "startIndex": c - 1, "endIndex": c},
            "properties": {"pixelSize": int(w * 7.5)}, "fields": "pixelSize"}})
    for r, h in spec.get("row_heights", {}).items():
        reqs.append({"updateDimensionProperties": {
            "range": {"sheetId": gid, "dimension": "ROWS",
                      "startIndex": r - 1, "endIndex": r},
            "properties": {"pixelSize": int(h * 4 / 3)}, "fields": "pixelSize"}})

    reqs.append({"updateSheetProperties": {
        "properties": {"sheetId": gid, "tabColor": _rgb(TAB_RGB)},
        "fields": "tabColor"}})

    for (r, c), key in spec.get("styles", {}).items():
        kw = STYLES[key]
        fmt = {"horizontalAlignment": (kw.get("halign") or "left").upper(),
               "verticalAlignment": "MIDDLE",
               "wrapStrategy": "WRAP" if kw.get("wrap") else "OVERFLOW_CELL",
               "textFormat": {"fontFamily": CAMBRIA,
                              "fontSize": kw.get("size", 11),
                              "bold": kw.get("bold", False),
                              "italic": kw.get("italic", False)}}
        if kw.get("color"):
            fmt["textFormat"]["foregroundColor"] = _rgb(kw["color"])
        if kw.get("fill"):
            fmt["backgroundColor"] = _rgb(kw["fill"])
        if kw.get("numfmt"):
            fmt["numberFormat"] = {"type": "NUMBER", "pattern": kw["numfmt"]}
        reqs.append({"repeatCell": {
            "range": {"sheetId": gid, "startRowIndex": r - 1, "endRowIndex": r,
                      "startColumnIndex": c - 1, "endColumnIndex": c},
            "cell": {"userEnteredFormat": fmt},
            "fields": "userEnteredFormat"}})

    for op in spec.get("borders", []):
        r0, c0, r1, c1 = op["range"]
        body = {"range": {"sheetId": gid,
                          "startRowIndex": r0 - 1, "endRowIndex": r1,
                          "startColumnIndex": c0 - 1, "endColumnIndex": c1}}
        for edge, style in (op.get("edges") or {}).items():
            body[edge] = {"style": _B_STYLE[style]}
        if op.get("inner_v"):
            body["innerVertical"] = {"style": _B_STYLE[op["inner_v"]]}
        if op.get("inner_h"):
            body["innerHorizontal"] = {"style": _B_STYLE[op["inner_h"]]}
        reqs.append({"updateBorders": body})

    for (r0, c0, r1, c1) in spec.get("merges", []):
        reqs.append({"mergeCells": {
            "range": {"sheetId": gid, "startRowIndex": r0 - 1, "endRowIndex": r1,
                      "startColumnIndex": c0 - 1, "endColumnIndex": c1},
            "mergeType": "MERGE_ALL"}})
    return reqs
