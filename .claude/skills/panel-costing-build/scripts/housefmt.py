"""The house costing-sheet format, in one place.

Everything here was measured off the team's own workbooks (the DS-COSTING_*
files under Documents/Darshna Shah/), not invented:

    row 1-13   discount table   col A = % (0.00%), col B = category label
    row 14     brand banner     A14:B14 'SCHNEIDER', H14:I14 'LEGRAND'
    row 15     panel title      merged A:L, dark maroon 660033, white 14pt bold
    row 16     column header    pale cyan CCFFFF, 11pt bold, wrapped, h=30
    section    A / B / C bands  dark teal 215967, white Calibri Light 11 bold
    block      a feeder header  mid grey 808080, white Calibri Light 11 bold
    item       a component      Calibri 10, thin box, wrapped, v-centred
    total      the TOTAL line   Calibri 12 bold, no fill

A row's kind decides its band; `to_matrix` hands us that list so nothing here
has to guess from the text.

The two columns the team does NOT have -- Confidence and Basis -- are ours, and
are deliberately styled as a margin note: smaller, grey, outside the priced box,
with the confidence cell colour-coded so the eye lands on the rows a human must
check. The palette is the same one `panel-boq-pricing` uses, so a reviewer sees
one colour language across both skills.

Contrast is set, never inherited: every fill here names its own font colour.
"""

# -- the measured palette ---------------------------------------------------
MAROON = "FF660033"     # panel title band
CYAN = "FFCCFFFF"       # column header
TEAL = "FF215967"       # A / B / C section bands
GREY = "FF808080"       # feeder block headers (theme 0, tint -0.5)
WHITE = "FFFFFFFF"
BLACK = "FF000000"

# confidence colour-coding -- shared with panel-boq-pricing/format_panel_columns
CONF_FILL = {
    "100%": "FFD9F0D4",   # trust it
    "90%": "FFFFF2CC",    # glance at it
    "75%": "FFFFF2CC",
    "60%": "FFFCD9BA",    # confirm it
    "50%": "FFFCD9BA",
    "REVIEW": "FFF5CCCC",  # human needed
}
INK = "FF1F1F1F"        # readable on every pastel above

# accounting formats, copied verbatim from the reference workbook
MRP_FMT = '_ * #,##0_ ;_ * \\-#,##0_ ;_ * "-"??_ ;_ @_ '
NET_FMT = '_(* #,##0_);_(* \\(#,##0\\);_(* "-"??_);_(@_)'
PCT_FMT = "0.00%"

# A..L are the team's columns; M/N are our margin note.
WIDTHS = {"A": 10.1, "B": 27.3, "C": 35.4, "D": 18.6, "E": 18.1, "F": 7.4,
          "G": 10.4, "H": 8.5, "I": 10.4, "J": 10.0, "K": 11.3, "L": 13.4,
          "M": 11.0, "N": 58.0}
LAST = 12               # column L -- the last column inside the priced box
NCOLS = 14              # through N


def _thin():
    from openpyxl.styles import Border, Side
    s = Side(style="thin")
    return Border(left=s, right=s, top=s, bottom=s)


def apply(ws, kinds, hdr_row=16):
    """Style a worksheet that `to_matrix` has already populated.

    `kinds` is one entry per written row: "", "section", "block", "item" or
    "total" (the pre-header rows are "").
    """
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    box = _thin()
    fill = lambda c: PatternFill("solid", fgColor=c)  # noqa: E731

    for col, w in WIDTHS.items():
        ws.column_dimensions[col].width = w

    # -- discount table (rows 1-13) + brand banner (row 14) -----------------
    for r in range(1, 14):
        a, b = ws.cell(r, 1), ws.cell(r, 2)
        a.number_format = PCT_FMT
        a.alignment = Alignment(horizontal="center", vertical="center")
        a.border = b.border = box
        a.font = b.font = Font(name="Calibri", size=10)
        b.alignment = Alignment(horizontal="left", vertical="center")
    for c in (1, 2):
        cell = ws.cell(14, c)
        cell.font = Font(name="Calibri", size=11, bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = box
    ws.merge_cells("A14:B14")

    # -- panel title (row 15) ----------------------------------------------
    for c in range(1, LAST + 1):
        cell = ws.cell(15, c)
        cell.fill = fill(MAROON)
        cell.font = Font(name="Calibri", size=14, bold=True, color=WHITE)
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)
        cell.border = box
    ws.merge_cells(f"A15:{get_column_letter(LAST)}15")
    ws.row_dimensions[15].height = 18.75

    # -- column header (row 16) --------------------------------------------
    for c in range(1, NCOLS + 1):
        cell = ws.cell(hdr_row, c)
        cell.fill = fill(CYAN)
        cell.font = Font(name="Calibri", size=11, bold=True, color=BLACK)
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)
        cell.border = box
    ws.row_dimensions[hdr_row].height = 30

    # -- body ---------------------------------------------------------------
    # Alignment per column, matching the reference: text left, keys centred,
    # money right.
    align = {1: "center", 2: "left", 3: "left", 4: "center", 5: "center",
             6: "center", 7: "center", 8: "center", 9: "right", 10: "center",
             11: "right", 12: "right", 13: "center", 14: "left"}
    numfmt = {9: MRP_FMT, 10: PCT_FMT, 11: NET_FMT, 12: NET_FMT}

    in_general = False
    for r in range(hdr_row + 1, len(kinds) + 1):
        kind = kinds[r - 1]
        band = {"section": TEAL, "block": GREY}.get(kind)
        if kind == "section":
            # GENERAL's rows carry no DESCRIPTION -- the team gives their long
            # item text the whole of B:C. No other item row is merged.
            in_general = str(ws.cell(r, 2).value or "").upper().startswith(
                "GENERAL")

        for c in range(1, LAST + 1):
            cell = ws.cell(r, c)
            cell.border = box
            cell.number_format = numfmt.get(c, "General")
            cell.alignment = Alignment(horizontal=align[c], vertical="center",
                                       wrap_text=True)
            if band:
                cell.fill = fill(band)
                cell.font = Font(name="Calibri Light", size=11, bold=True,
                                 color=WHITE)
            elif kind == "total":
                cell.font = Font(name="Calibri", size=12, bold=True)
            else:
                cell.font = Font(name="Calibri", size=10)

        # Confidence + Basis: our margin note, outside the priced box.
        conf = ws.cell(r, 13)
        basis = ws.cell(r, 14)
        for cell in (conf, basis):
            cell.font = Font(name="Calibri", size=9, italic=True, color=INK)
            cell.alignment = Alignment(horizontal=align[cell.column],
                                       vertical="center", wrap_text=True)
        shade = CONF_FILL.get(str(conf.value).strip())
        if shade:
            conf.fill = fill(shade)
            conf.font = Font(name="Calibri", size=9, bold=True, color=INK)

        if kind in ("section", "total") or (kind == "item" and in_general):
            ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)

        if band:
            ws.row_dimensions[r].height = 18.0


# --------------------------------------------------------------------------
# The same spec, spoken to the Sheets API
# --------------------------------------------------------------------------
def _rgb(hexstr):
    h = hexstr[-6:]
    return {"red": int(h[0:2], 16) / 255, "green": int(h[2:4], 16) / 255,
            "blue": int(h[4:6], 16) / 255}


def _band(gid, r0, r1, c1, bg, font):
    return {"repeatCell": {
        "range": {"sheetId": gid, "startRowIndex": r0, "endRowIndex": r1,
                  "startColumnIndex": 0, "endColumnIndex": c1},
        "cell": {"userEnteredFormat": {
            "backgroundColor": _rgb(bg),
            "horizontalAlignment": "CENTER", "verticalAlignment": "MIDDLE",
            "wrapStrategy": "WRAP",
            "textFormat": font}},
        "fields": ("userEnteredFormat(backgroundColor,horizontalAlignment,"
                   "verticalAlignment,wrapStrategy,textFormat)")}}


def sheets_requests(gid, kinds, hdr_row=16):
    """The house format as Sheets API requests. Mirror of `apply` above --
    change one, change both."""
    title = {"fontFamily": "Calibri", "fontSize": 14, "bold": True,
             "foregroundColor": _rgb(WHITE)}
    head = {"fontFamily": "Calibri", "fontSize": 11, "bold": True,
            "foregroundColor": _rgb(BLACK)}
    bandfont = {"fontFamily": "Calibri", "fontSize": 11, "bold": True,
                "foregroundColor": _rgb(WHITE)}

    reqs = [
        # widths
        *[{"updateDimensionProperties": {
            "range": {"sheetId": gid, "dimension": "COLUMNS",
                      "startIndex": i, "endIndex": i + 1},
            "properties": {"pixelSize": int(w * 7.5)},
            "fields": "pixelSize"}}
          for i, w in enumerate(WIDTHS.values())],
        _band(gid, 14, 15, LAST, MAROON, title),                  # panel title
        {"mergeCells": {"range": {"sheetId": gid, "startRowIndex": 14,
                                  "endRowIndex": 15, "startColumnIndex": 0,
                                  "endColumnIndex": LAST},
                        "mergeType": "MERGE_ALL"}},
        _band(gid, hdr_row - 1, hdr_row, NCOLS, CYAN, head),      # column header
        {"updateSheetProperties": {
            "properties": {"sheetId": gid,
                           "gridProperties": {"frozenRowCount": hdr_row}},
            "fields": "gridProperties.frozenRowCount"}},
    ]

    # body: one request per contiguous run of the same kind, not per row
    body = {"fontFamily": "Calibri", "fontSize": 10}
    for r in range(hdr_row, len(kinds)):
        kind = kinds[r]
        bg = {"section": TEAL, "block": GREY}.get(kind)
        if bg:
            reqs.append(_band(gid, r, r + 1, LAST, bg, bandfont))
        elif kind == "total":
            reqs.append(_band(gid, r, r + 1, LAST, WHITE,
                              dict(body, fontSize=12, bold=True)))

    # confidence colour-coding, as conditional rules so a re-run cannot leave
    # a stale colour behind
    for i, (label, fill) in enumerate(CONF_FILL.items()):
        reqs.append({"addConditionalFormatRule": {"index": i, "rule": {
            "ranges": [{"sheetId": gid, "startRowIndex": hdr_row,
                        "endRowIndex": len(kinds),
                        "startColumnIndex": 12, "endColumnIndex": 13}],
            "booleanRule": {
                "condition": {"type": "TEXT_EQ",
                              "values": [{"userEnteredValue": label}]},
                # the fill AND the ink -- a rule that repaints one without the
                # other lands white text on a pastel and nobody can read it
                "format": {"backgroundColor": _rgb(fill),
                           "textFormat": {"bold": True,
                                          "foregroundColor": _rgb(INK)}}}}}})
    return reqs
