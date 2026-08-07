"""Output matrix builders and format-request generators.

Neither gspread nor openpyxl is imported here; callers supply the integer
gid when they need format requests.  Both the gspread flow and the --local
openpyxl flow share these builders.
"""

# ── categorization columns appended to the right of the original BOQ ────────

CAT_HEADERS = [
    "Category", "Sub-category",
    "Action-1 (Price List)", "Action-2 (Vendor Quotation)", "Action-3 (Calculation)",
    "Scope", "Remarks", "Confidence",
]
_CAT_WIDTHS = [140, 140, 90, 110, 100, 120, 200, 90]  # px, one per CAT_HEADERS

# ── legacy 13-column layout (used only by the local --xlsx flow) ─────────────

WORKING_HEADERS = [
    "Section", "S.No", "Description", "Unit", "Total Qty",
    "Category", "Sub-category",
    "Action-1 (Price List)", "Action-2 (Vendor Quotation)", "Action-3 (Calculation)",
    "Scope", "Remarks", "Confidence",
]
_CI = {h: i for i, h in enumerate(WORKING_HEADERS)}

WORKING_TAB = "Categorization (Step 1)"
SUMMARY_TAB = "Categorization Summary"

# ── colour constants ─────────────────────────────────────────────────────────

HDR_BG   = {"red": 0.122, "green": 0.220, "blue": 0.392}   # #1F3864
HDR_FG   = {"red": 1.0,   "green": 1.0,   "blue": 1.0}
AMBER_BG = {"red": 0.988, "green": 0.898, "blue": 0.804}   # #FCE5CD
AMBER_FG = {"red": 0.498, "green": 0.310, "blue": 0.0}     # #7F4F00

# openpyxl hex equivalents (used by the --local xlsx flow).
# MUST be 8-digit ARGB with an FF alpha: openpyxl pads a 6-digit string to
# "00RRGGBB", i.e. alpha 00 = fully transparent, and the header renders with
# NO colour at all while still looking correct in the file.  Same trap the
# gland skill documents ("00B0F0" stores as 0000B0F0, never FF00B0F0).
HDR_BG_HEX   = "FF1F3864"
AMBER_BG_HEX = "FFFCE5CD"
AMBER_FG_HEX = "FF7F4F00"

# ── scope index builder ──────────────────────────────────────────────────────

def build_scope_index(scope_records):
    """Extract scope names from the Scopes tab (used for validation).

    The actual Scopes tab maps scope-name -> typical action, not
    category -> scope.  Scope assignment is handled by _lookup_scope()
    using an internal category-based mapping.
    """
    names = set()
    for rec in scope_records:
        for k, v in rec.items():
            if "scope" in k.lower() or "division" in k.lower():
                if v and v.strip():
                    names.add(v.strip())
                break
    return names


# Internal scope derivation: category/sub-category -> division string.
_CAT_TO_SCOPE = {
    "panel":                   "Panel Division",
    "busduct":                 "Panel Division",
    "light":                   "Lighting Division",
    "wiring":                  "Wiring Division",
    "switches & accessories":  "Wiring Division",
}
_SUB_TO_SCOPE = {
    "liasoning": "Service Scope",
    "service":   "Service Scope",
}


def _lookup_scope(cat, sub, scope_index):
    """Derive the Scope string from category + subcategory."""
    c = (cat or "").strip().lower()
    s = (sub or "").strip().lower()
    for frag, scope in _SUB_TO_SCOPE.items():
        if frag in s:
            return scope
    for frag, scope in _CAT_TO_SCOPE.items():
        if frag in c:
            return scope
    return ""


# ── working matrix ───────────────────────────────────────────────────────────

def build_working_matrix(items, results, scope_index=None):
    """Return a 2-D list ready for write_matrix (includes header row).

    items       — list of dicts from boqdetect.iter_items()
    results     — list of result dicts from classify.classify()["results"]
    scope_index — dict from build_scope_index(); if None, scope is left blank
    """
    scope_index = scope_index or {}
    rows_by_row = {r["row"]: r for r in results}
    matrix = [WORKING_HEADERS[:]]

    for item in items:
        r    = rows_by_row.get(item["row"], {})
        kind = r.get("kind", "item")
        desc = (item.get("desc") or "")[:90]
        sno  = item.get("sno", "")
        # Section column: prefer subcode (more specific), then sno
        sect = item.get("subcode") or sno
        unit = item.get("unit", "")
        qty  = item.get("qty", "")
        conf = r.get("confidence", "")
        remarks = _remark(r)

        if kind == "header":
            row = [sect, sno, desc, unit, qty, "", "", "", "", "", "", "", ""]
        else:
            scope = _lookup_scope(r.get("category", ""), r.get("subcategory", ""), scope_index)
            row = [
                sect, sno, desc, unit, qty,
                r.get("category", ""),
                r.get("subcategory", ""),
                r.get("action1", ""),
                r.get("action2", ""),
                r.get("action3", ""),
                scope,
                remarks,
                _conf_str(conf),
            ]
        matrix.append(row)

    return matrix


def build_cat_columns(items, results, n_rows, header_row, scope_index=None):
    """Return a 2-D list (n_rows × len(CAT_HEADERS)) for appending to the raw grid.

    Row at header_row (0-based) gets CAT_HEADERS.
    Classified item rows get their categorization data.
    All other rows get blank cells.
    """
    scope_index = scope_index or {}
    rows_by_row = {r["row"]: r for r in results}
    blank = [""] * len(CAT_HEADERS)

    matrix = []
    for ri in range(n_rows):
        if ri == header_row:
            matrix.append(list(CAT_HEADERS))
        elif ri > header_row:
            sp_row = ri + 1  # 1-based spreadsheet row
            r = rows_by_row.get(sp_row)
            if r is not None:
                conf = r.get("confidence", "")
                scope = _lookup_scope(
                    r.get("category", ""), r.get("subcategory", ""), scope_index
                )
                matrix.append([
                    r.get("category", ""),
                    r.get("subcategory", ""),
                    r.get("action1", ""),
                    r.get("action2", ""),
                    r.get("action3", ""),
                    scope,
                    _remark(r),
                    _conf_str(conf),
                ])
            else:
                matrix.append(list(blank))
        else:
            matrix.append(list(blank))

    return matrix


def cat_col_format_requests(sheet_id, header_row, n_orig_cols, n_total_rows):
    """Format requests for the appended categorization columns only.

    header_row   — 0-based row index of the BOQ header in the full grid
    n_orig_cols  — number of original columns (0-based start index of CAT_HEADERS)
    n_total_rows — total rows in the sheet (used as the formatting lower bound)
    """
    cat_start_ci  = n_orig_cols
    cat_end_ci    = n_orig_cols + len(CAT_HEADERS)
    conf_ci       = n_orig_cols + len(CAT_HEADERS) - 1
    hdr_ri        = header_row
    data_start_ri = header_row + 1

    requests = [
        # CAT header cells: dark blue bg, bold white text, centred, wrapped
        {"repeatCell": {
            "range": {
                "sheetId": sheet_id,
                "startRowIndex": hdr_ri, "endRowIndex": hdr_ri + 1,
                "startColumnIndex": cat_start_ci, "endColumnIndex": cat_end_ci,
            },
            "cell": {"userEnteredFormat": {
                "backgroundColor":     HDR_BG,
                "textFormat":          {"bold": True, "foregroundColor": HDR_FG},
                "wrapStrategy":        "WRAP",
                "horizontalAlignment": "CENTER",
            }},
            "fields": "userEnteredFormat(backgroundColor,textFormat,wrapStrategy,horizontalAlignment)",
        }},
        # Confidence data cells: centre-aligned
        {"repeatCell": {
            "range": {
                "sheetId": sheet_id,
                "startRowIndex": data_start_ri, "endRowIndex": n_total_rows,
                "startColumnIndex": conf_ci, "endColumnIndex": conf_ci + 1,
            },
            "cell": {"userEnteredFormat": {"horizontalAlignment": "CENTER"}},
            "fields": "userEnteredFormat.horizontalAlignment",
        }},
        # Column widths for the CAT columns
        *_col_widths_range(sheet_id, cat_start_ci, _CAT_WIDTHS),
    ]

    # Amber conditional format on Confidence column
    for band in ("75%", "60%", "40%", "REVIEW"):
        requests.append({"addConditionalFormatRule": {
            "rule": {
                "ranges": [{
                    "sheetId": sheet_id,
                    "startRowIndex": data_start_ri, "endRowIndex": n_total_rows,
                    "startColumnIndex": conf_ci, "endColumnIndex": conf_ci + 1,
                }],
                "booleanRule": {
                    "condition": {
                        "type":   "TEXT_EQ",
                        "values": [{"userEnteredValue": band}],
                    },
                    "format": {
                        "backgroundColor": AMBER_BG,
                        "textFormat":      {"foregroundColor": AMBER_FG},
                    },
                },
            },
            "index": 0,
        }})

    return requests


def _col_widths_range(sheet_id, start_ci, widths):
    """Column-width requests for len(widths) columns starting at 0-based start_ci."""
    return [
        {"updateDimensionProperties": {
            "range": {
                "sheetId":    sheet_id,
                "dimension":  "COLUMNS",
                "startIndex": start_ci + i,
                "endIndex":   start_ci + i + 1,
            },
            "properties": {"pixelSize": px},
            "fields": "pixelSize",
        }}
        for i, px in enumerate(widths)
    ]


def _remark(r):
    """One-line Remarks cell: the classifier's reason for a sub-90% row.

    Auto-trusted rows (>= 90%) carry no reason, so their Remarks stays blank.
    Falls back to the bare flag if an older result has no 'reason' field.
    """
    reason = (r.get("reason") or "").strip()
    if reason:
        return reason
    flag = r.get("flag", "")
    if flag in ("REVIEW", "CHECK") and r.get("section"):
        return f"{flag}: inherited from '{r['section'][:60]}'"
    return flag if flag in ("REVIEW", "CHECK") else ""


def _band_sort_key(band):
    """Numeric rank for a confidence band label like '90%' or 'REVIEW (no match)'.

    Returns the leading integer (so 100 > 90 > 75 > 60); non-numeric bands
    (e.g. REVIEW) rank -1 so they sort last under reverse=True.
    """
    import re
    m = re.match(r"\s*(\d+)", band or "")
    return int(m.group(1)) if m else -1


def _conf_str(conf):
    if conf == "" or conf is None:
        return ""
    try:
        return f"{int(conf)}%"
    except (TypeError, ValueError):
        return str(conf)


# ── summary matrix ───────────────────────────────────────────────────────────

def build_summary_matrix(summary, sheet_title=""):
    rows = []
    if sheet_title:
        rows.append([f"CATEGORIZATION SUMMARY — {sheet_title}"])
        rows.append(["Step 1 triage: every line routed to Price List / Vendor Quotation / Calculation."])
        rows.append(["Raw tab untouched."])
        rows.append([])

    total      = summary.get("total_items", 0)
    review     = summary.get("review", 0)
    filled     = total - review
    pct = lambda n: f"{round(100 * n / total)}%" if total else ""

    rows += [
        ["OVERVIEW", "Count"],
        ["Total items", total],
        ["REVIEW (no match)", review],
        [],
        ["FILL STATUS", "Count", "% of items"],
        ["Total line items", total, "100%"],
        ["Filled (Category + Action)", filled, pct(filled)],
        ["Blank / REVIEW (no match)", review, pct(review)],
        [],
        ["CONFIDENCE", "Count"],
    ]
    # Bands in descending confidence order (100% → 60%), REVIEW last.
    for band, cnt in sorted(summary.get("by_confidence", {}).items(),
                            key=lambda x: _band_sort_key(x[0]), reverse=True):
        rows.append([band, cnt])
    rows.append([])

    # 4. BY ACTION (a line may carry more than one action)
    rows.append(["BY ACTION (a line may carry more than one)", "Count"])
    for act, cnt in sorted(summary.get("by_action", {}).items(), key=lambda x: -x[1]):
        rows.append([act, cnt])
    rows.append([])

    # 5. BY CATEGORY & SUB-CATEGORY — one line per (category, sub-category); last.
    by_sub  = summary.get("by_subcategory", {})
    cat_tot = {c: sum(s.values()) for c, s in by_sub.items()}
    rows.append(["BY CATEGORY & SUB-CATEGORY"])
    rows.append(["Category", "Sub-category", "Count"])
    for cat in sorted(by_sub, key=lambda c: -cat_tot[c]):
        for sub, cnt in sorted(by_sub[cat].items(), key=lambda x: -x[1]):
            rows.append([cat, sub, cnt])
    rows.append([])

    return rows


# Row markers used by summary_format_requests() to style the summary tab.
_SUMMARY_SECTIONS = ("OVERVIEW", "FILL STATUS", "CONFIDENCE", "BY ACTION", "BY CATEGORY")
_COL_LABEL_ROW    = ["Category", "Sub-category", "Count"]

BANNER_BG   = {"red": 0.043, "green": 0.106, "blue": 0.220}   # deep navy
COLLABEL_BG = {"red": 0.831, "green": 0.871, "blue": 0.937}   # pale blue
SUBTLE_FG   = {"red": 0.45,  "green": 0.45,  "blue": 0.45}    # grey caption


def summary_format_requests(sheet_id, matrix):
    """Style the (possibly multi-section) summary tab from its content.

    Scans the matrix for banners, section headers and the category column-label
    row — no hardcoded row numbers — so a stacked multi-tab summary formats
    correctly.  Returns Sheets API batchUpdate requests.
    """
    n_cols = 3
    reqs   = []

    def _fmt(ri, *, bg=None, fg=None, bold=False, italic=False,
             size=None, halign=None, merge=False, height=None):
        cell_fmt = {"verticalAlignment": "MIDDLE"}
        if bg is not None:
            cell_fmt["backgroundColor"] = bg
        if halign:
            cell_fmt["horizontalAlignment"] = halign
        tf = {}
        if fg is not None: tf["foregroundColor"] = fg
        if bold:           tf["bold"] = True
        if italic:         tf["italic"] = True
        if size:           tf["fontSize"] = size
        if tf:             cell_fmt["textFormat"] = tf
        reqs.append({"repeatCell": {
            "range": {"sheetId": sheet_id, "startRowIndex": ri, "endRowIndex": ri + 1,
                      "startColumnIndex": 0, "endColumnIndex": n_cols},
            "cell": {"userEnteredFormat": cell_fmt},
            "fields": "userEnteredFormat(backgroundColor,textFormat,"
                      "horizontalAlignment,verticalAlignment)",
        }})
        if merge:
            reqs.append({"mergeCells": {
                "range": {"sheetId": sheet_id, "startRowIndex": ri, "endRowIndex": ri + 1,
                          "startColumnIndex": 0, "endColumnIndex": n_cols},
                "mergeType": "MERGE_ALL",
            }})
        if height:
            reqs.append({"updateDimensionProperties": {
                "range": {"sheetId": sheet_id, "dimension": "ROWS",
                          "startIndex": ri, "endIndex": ri + 1},
                "properties": {"pixelSize": height}, "fields": "pixelSize",
            }})

    for ri, row in enumerate(matrix):
        c0 = row[0] if row and isinstance(row[0], str) else ""
        if c0.startswith("CATEGORIZATION SUMMARY"):
            _fmt(ri, bg=BANNER_BG, fg=HDR_FG, bold=True, size=13,
                 halign="CENTER", merge=True, height=30)
        elif c0.startswith("Step 1 triage") or c0 == "Raw tab untouched.":
            _fmt(ri, fg=SUBTLE_FG, italic=True, size=9, merge=True)
        elif row == _COL_LABEL_ROW:
            _fmt(ri, bg=COLLABEL_BG, bold=True)
        elif c0 and any(c0.startswith(s) for s in _SUMMARY_SECTIONS):
            _fmt(ri, bg=HDR_BG, fg=HDR_FG, bold=True, size=11, height=24)
        elif c0 in ("Total items", "Total line items"):
            _fmt(ri, bold=True)

    # Column widths: A label / category, B sub-category / count, C count / %.
    reqs += _col_widths(sheet_id, [260, 175, 110])
    return reqs


# ── Sheets API format requests ───────────────────────────────────────────────

def working_format_requests(sheet_id, n_data_rows):
    """Return batchUpdate requests for the working tab.

    sheet_id    — integer gid of the worksheet
    n_data_rows — number of data rows (excluding the header row)
    """
    total_rows = n_data_rows + 1
    conf_ci    = _CI["Confidence"]   # column index 12

    requests = [
        # Freeze header row
        {"updateSheetProperties": {
            "properties": {
                "sheetId":         sheet_id,
                "gridProperties":  {"frozenRowCount": 1},
            },
            "fields": "gridProperties.frozenRowCount",
        }},
        # Header: bold white on dark blue, wrap, centred
        {"repeatCell": {
            "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1},
            "cell": {"userEnteredFormat": {
                "backgroundColor":     HDR_BG,
                "textFormat":          {"bold": True, "foregroundColor": HDR_FG},
                "wrapStrategy":        "WRAP",
                "horizontalAlignment": "CENTER",
            }},
            "fields": "userEnteredFormat(backgroundColor,textFormat,wrapStrategy,horizontalAlignment)",
        }},
        # Confidence column: centre-align
        {"repeatCell": {
            "range": {
                "sheetId": sheet_id,
                "startRowIndex": 1, "endRowIndex": total_rows,
                "startColumnIndex": conf_ci, "endColumnIndex": conf_ci + 1,
            },
            "cell": {"userEnteredFormat": {"horizontalAlignment": "CENTER"}},
            "fields": "userEnteredFormat.horizontalAlignment",
        }},
        # Column widths (px): A=70 B=70 C=300 D=60 E=70 F=140 G=140 H=90 I=110 J=100 K=120 L=200 M=90
        *_col_widths(sheet_id, [70, 70, 300, 60, 70, 140, 140, 90, 110, 100, 120, 200, 90]),
    ]

    # Conditional format: each sub-90% Confidence band → amber fill
    for band in ("75%", "60%", "40%", "REVIEW"):
        requests.append({"addConditionalFormatRule": {
            "rule": {
                "ranges": [{
                    "sheetId": sheet_id,
                    "startRowIndex": 1, "endRowIndex": total_rows,
                    "startColumnIndex": conf_ci, "endColumnIndex": conf_ci + 1,
                }],
                "booleanRule": {
                    "condition": {
                        "type":   "TEXT_EQ",
                        "values": [{"userEnteredValue": band}],
                    },
                    "format": {
                        "backgroundColor": AMBER_BG,
                        "textFormat":      {"foregroundColor": AMBER_FG},
                    },
                },
            },
            "index": 0,
        }})

    return requests


def _col_widths(sheet_id, widths):
    return [
        {"updateDimensionProperties": {
            "range": {
                "sheetId":   sheet_id,
                "dimension": "COLUMNS",
                "startIndex": ci,
                "endIndex":   ci + 1,
            },
            "properties": {"pixelSize": px},
            "fields": "pixelSize",
        }}
        for ci, px in enumerate(widths)
    ]
