"""Format the auto-derived columns to match the host sheet's own styling.

    python format_panel_columns.py "<sheet url or id>" [--tabs PCC,APFC,MCC,PDB]
        [--service-account PATH]

Normally you do not run this by hand -- fill_panel_sheet.py calls apply() at the
end of every write, so the derived columns are never left as bare text.

Nothing here is hardcoded to one sheet. The styling is SAMPLED from the host tab's
own ITEM DESCRIPTION column -- PER ROW, not once. Sampling a single "body" style
from the first row under the header is wrong: on a real BOM that row is usually a
section band (dark fill, white bold text), and cloning it onto every row leaves
white text sitting on the pale confidence fills -- unreadable. Cloning row-by-row
means a section band stays a band and an item row inherits an item row's style.

On top of the sampled style it adds what the raw text cannot carry:
  - MRP right-aligned with thousands separators, matching the sheet's MRP column
  - Remarks wrapped and given room
  - a banner row saying where the numbers came from
  - confidence colour-coding, so the eye lands on the rows a human must check

CONTRAST IS ENFORCED, NOT ASSUMED. Whatever we clone, and whatever fill a
confidence rule then paints, the text is forced to an ink that is readable on it.
A cell nobody can read is not "styled".
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheetio  # noqa: E402

HEADER = "MODEL (auto)"
NCOLS = 6

# Confidence colour-coding. These are the only fixed colours -- everything else
# is sampled from the host sheet.
GREEN = {"red": 0.85, "green": 0.94, "blue": 0.83}   # 100%  - trust it
YELLOW = {"red": 1.0, "green": 0.95, "blue": 0.80}   # 90/75 - glance at it
ORANGE = {"red": 0.99, "green": 0.85, "blue": 0.73}  # 50/40 - confirm it
RED = {"red": 0.96, "green": 0.80, "blue": 0.80}     # REVIEW - human needed
GREY = {"red": 0.94, "green": 0.94, "blue": 0.94}    # N/A    - out of scope
GREY_TEXT = {"red": 0.42, "green": 0.42, "blue": 0.42}
WHITE = {"red": 1.0, "green": 1.0, "blue": 1.0}
INK = {"red": 0.12, "green": 0.12, "blue": 0.12}     # readable on any pastel

# Per-column presentation: (alignment, number pattern, wrap, font size or None)
# Remarks are two lines of prose in a row sized for one word, so they get a
# smaller font as well as a wider column -- otherwise they clip.
COL_STYLE = [
    ("CENTER", None, "OVERFLOW_CELL", None),    # MODEL (auto)
    ("RIGHT", "#,##0", "OVERFLOW_CELL", None),  # MRP (auto)
    ("CENTER", None, "WRAP", None),             # Confidence
    ("LEFT", None, "WRAP", 9),                  # Remarks
    ("CENTER", None, "WRAP", None),             # Model match?
    ("RIGHT", "+#,##0;-#,##0;0", "OVERFLOW_CELL", None),  # MRP diff
]
COL_WIDTH = [150, 95, 110, 470, 100, 115]

_KEEP = ("backgroundColor", "borders", "textFormat", "horizontalAlignment",
         "verticalAlignment", "wrapStrategy", "padding")


def _lum(c):
    """Relative luminance, 0 (black) .. 1 (white)."""
    c = c or {}
    return (0.2126 * c.get("red", 1.0)
            + 0.7152 * c.get("green", 1.0)
            + 0.0722 * c.get("blue", 1.0))


def _readable_on(bg):
    """The ink to use on a given background."""
    return WHITE if _lum(bg) < 0.55 else INK


def _enforce_contrast(fmt):
    """Force the font colour to something readable on the cell's own fill.

    This is the fix for the real failure: the sampled style can carry a white
    font (section bands do), and a confidence rule then repaints the fill pale
    -- leaving white-on-pale. We never trust the inherited foreground.
    """
    bg = fmt.get("backgroundColor") or WHITE
    tf = dict(fmt.get("textFormat") or {})
    fg = tf.get("foregroundColor")
    # Keep a deliberate, readable colour; replace one that would vanish.
    if fg is None or abs(_lum(fg) - _lum(bg)) < 0.4:
        tf["foregroundColor"] = _readable_on(bg)
    fmt["textFormat"] = tf
    return fmt


def col_letter(n):
    s = ""
    while n >= 0:
        s = chr(n % 26 + 65) + s
        n = n // 26 - 1
    return s


def _clean(fmt):
    """Keep only the visual bits of a sampled format; drop numberFormat (each of
    our columns sets its own) and anything Sheets echoes back but won't accept.
    """
    out = {k: v for k, v in (fmt or {}).items() if k in _KEEP}
    tf = out.get("textFormat")
    if tf:
        out["textFormat"] = {k: v for k, v in tf.items()
                             if k in ("foregroundColor", "fontFamily",
                                      "fontSize", "bold", "italic")}
    return out


def sample_styles(ss, tab, hrow, item_col, last):
    """Lift the host tab's styling from its ITEM DESCRIPTION column.

    Returns (header_format, [row_format per sheet row hrow+1 .. last]).

    Sampled PER ROW. The sheet's own rows are not uniform -- section bands,
    feeder headers and item rows are each styled differently -- so one "body"
    style cloned onto all of them is wrong on most of them, and catastrophically
    wrong when the row it happened to sample was a white-on-dark band.
    """
    a1 = (f"{tab}!{col_letter(item_col)}{hrow + 1}"
          f":{col_letter(item_col)}{max(last, hrow + 2)}")
    meta = ss.fetch_sheet_metadata({"includeGridData": True, "ranges": [a1]})
    rows = meta["sheets"][0]["data"][0].get("rowData", [])

    def at(i):
        try:
            return _clean(rows[i]["values"][0].get("effectiveFormat", {}))
        except (IndexError, KeyError):
            return {}

    head = at(0)
    # Sensible fallbacks if the sheet turns out to be unstyled.
    head.setdefault("backgroundColor", {"red": .8, "green": 1, "blue": 1})
    head.setdefault("textFormat", {"bold": True, "fontSize": 11})
    head["textFormat"]["bold"] = True
    head["horizontalAlignment"] = "CENTER"
    head["verticalAlignment"] = "MIDDLE"
    head["wrapStrategy"] = "WRAP"
    _enforce_contrast(head)

    body = []
    for i in range(1, last - hrow):
        f = at(i)
        f.setdefault("backgroundColor", WHITE)
        f["verticalAlignment"] = "MIDDLE"
        body.append(_enforce_contrast(f))
    return head, body


def _banner_bg(head):
    """A darker shade of the sheet's own header colour, so the banner belongs."""
    bg = head.get("backgroundColor") or {}
    return {k: max(0.0, bg.get(k, 1.0) * 0.42) for k in ("red", "green", "blue")}


def apply(ss, tabs, verbose=True):
    """Format the derived block on each tab. Returns the request count."""
    reqs = []
    for tab in tabs:
        ws = ss.worksheet(tab)
        grid = ws.get_all_values()
        sid = ws._properties["sheetId"]

        hrow = c0 = None
        for r, row in enumerate(grid):
            if HEADER in row:
                hrow, c0 = r, row.index(HEADER)
                break
        if hrow is None:
            if verbose:
                print(f"  {tab}: no '{HEADER}' column, nothing to format")
            continue

        item_col = grid[hrow].index("ITEM DESCRIPTION") \
            if "ITEM DESCRIPTION" in grid[hrow] else 1
        last = len(grid)
        head, body = sample_styles(ss, tab, hrow, item_col, last)

        def rng(r0, r1, a, b):
            return {"sheetId": sid, "startRowIndex": r0, "endRowIndex": r1,
                    "startColumnIndex": a, "endColumnIndex": b}

        # Banner, only if there is a spare row above the header to put it in.
        if hrow >= 1:
            reqs.append({"mergeCells": {
                "range": rng(hrow - 1, hrow, c0, c0 + NCOLS),
                "mergeType": "MERGE_ALL"}})
            reqs.append({"repeatCell": {
                "range": rng(hrow - 1, hrow, c0, c0 + NCOLS),
                "cell": {
                    "userEnteredValue": {"stringValue":
                        "AUTO-DERIVED from the ingested price lists "
                        "(routed per MAKE) - check the Remarks before ordering"},
                    "userEnteredFormat": {
                        "backgroundColor": _banner_bg(head),
                        "borders": head.get("borders"),
                        "horizontalAlignment": "CENTER",
                        "verticalAlignment": "MIDDLE",
                        "textFormat": dict(head.get("textFormat", {}),
                                           bold=True, foregroundColor=WHITE)}},
                "fields": "userEnteredValue,userEnteredFormat"}})

        # Header, cloned from the host sheet.
        reqs.append({"repeatCell": {
            "range": rng(hrow, hrow + 1, c0, c0 + NCOLS),
            "cell": {"userEnteredFormat": head},
            "fields": "userEnteredFormat"}})

        # Body, cloned row by row. Identical adjacent rows are coalesced into one
        # request, so a uniform sheet still costs about as much as before.
        run_start, run_key = 0, json.dumps(body[0], sort_keys=True) if body else None
        for i in range(1, len(body) + 1):
            key = json.dumps(body[i], sort_keys=True) if i < len(body) else None
            if key != run_key:
                reqs.append({"repeatCell": {
                    "range": rng(hrow + 1 + run_start, hrow + 1 + i, c0, c0 + NCOLS),
                    "cell": {"userEnteredFormat": body[run_start]},
                    "fields": "userEnteredFormat"}})
                run_start, run_key = i, key

        # Per-column alignment / number format / wrap / size.
        for i, (halign, pattern, wrap, size) in enumerate(COL_STYLE):
            f = {"horizontalAlignment": halign, "wrapStrategy": wrap}
            fields = ("userEnteredFormat.horizontalAlignment,"
                      "userEnteredFormat.wrapStrategy")
            if pattern:
                f["numberFormat"] = {"type": "NUMBER", "pattern": pattern}
                fields += ",userEnteredFormat.numberFormat"
            if size:
                f["textFormat"] = {"fontSize": size}
                fields += ",userEnteredFormat.textFormat.fontSize"
            reqs.append({"repeatCell": {
                "range": rng(hrow + 1, last, c0 + i, c0 + i + 1),
                "cell": {"userEnteredFormat": f}, "fields": fields}})
            reqs.append({"updateDimensionProperties": {
                "range": {"sheetId": sid, "dimension": "COLUMNS",
                          "startIndex": c0 + i, "endIndex": c0 + i + 1},
                "properties": {"pixelSize": COL_WIDTH[i]},
                "fields": "pixelSize"}})

        # Colour-code by confidence. Rules are keyed on the Confidence column, so
        # re-running the pricing repaints automatically -- no stale fills.
        # Each rule sets the FONT COLOUR as well as the fill. Setting only the
        # fill is what produced white-on-pale-yellow: the rule repainted the
        # background of a row whose cloned font was white. A rule that changes
        # the background owns the contrast of that cell.
        conf = col_letter(c0 + 2)
        r1 = hrow + 2
        rules = [
            (f'=${conf}{r1}="100%"', GREEN, INK, False),
            (f'=OR(${conf}{r1}="90%",${conf}{r1}="75%")', YELLOW, INK, False),
            (f'=OR(${conf}{r1}="60%",${conf}{r1}="50%",${conf}{r1}="40%")',
             ORANGE, INK, False),
            (f'=${conf}{r1}="REVIEW"', RED, INK, False),
            (f'=${conf}{r1}="N/A"', GREY, GREY_TEXT, True),
        ]
        # Clear our own previous rules so repeated runs do not stack them up.
        existing = ws._properties.get("conditionalFormats") or []
        for _ in range(len(existing)):
            reqs.append({"deleteConditionalFormatRule": {"sheetId": sid,
                                                         "index": 0}})
        for idx, (formula, bg, fg, italic) in enumerate(rules):
            fmt = {"backgroundColor": bg,
                   "textFormat": {"foregroundColor": fg, "italic": italic,
                                  "bold": False}}
            reqs.append({"addConditionalFormatRule": {
                "index": idx,
                "rule": {
                    "ranges": [rng(hrow + 1, last, c0, c0 + NCOLS)],
                    "booleanRule": {
                        "condition": {
                            "type": "CUSTOM_FORMULA",
                            "values": [{"userEnteredValue": formula}]},
                        "format": fmt}}}})

        if verbose:
            print(f"  {tab}: styled {col_letter(c0)}:{col_letter(c0 + NCOLS - 1)}"
                  f" (cloned from this sheet's own header/body style)")

    if reqs:
        sheetio.batch_format(ss, reqs)
    return len(reqs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("--tabs", default="PCC,APFC,MCC,PDB")
    ap.add_argument("--service-account")
    args = ap.parse_args()
    ss = sheetio.open_sheet(sheetio.get_client(args.service_account), args.sheet)
    n = apply(ss, [t.strip() for t in args.tabs.split(",") if t.strip()])
    print(f"\napplied {n} formatting requests")
    print("  green = 100%   yellow = 90/75%   orange = 60/50/40%")
    print("  red = REVIEW (needs a human)     grey = N/A (out of scope)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
