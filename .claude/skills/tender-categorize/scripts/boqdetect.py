"""Generic BOQ structure auto-detector (pure, no network).

Scans the raw grid of a tender spreadsheet to locate the header row,
identify key columns (description, unit, qty, section-code, sub-code),
and yield normalised line-item dicts.

Column synonyms cover the variety seen across Indian electrical BOQs;
extend the sets if a new tender introduces new header names.
"""
import re

# ── column header synonym sets (all lowercase after strip) ──────────────────

_DESC_SYNS = {
    "description", "particulars", "item", "description of work",
    "item description", "item / description", "name of work",
    "description / specification", "item of work",
    "material description", "material desc", "description of material",
    "material / description",
    # Plurals.  "Descriptions" heads both real BOQ tabs of the DS New BOQ
    # project (INFRA WORK / INTERNAL WORK); matching only the singular skipped
    # both tabs in one line and left the workbook looking like a 92-item BOQ
    # when it is a 210-item one.  Same silent-zero as the UOM/UNIT case.
    "descriptions", "items", "particular",
}
# "Unit." with a full stop heads the DOC-EL-57 BOQ (SAMPLE PARTY, 2026-12-17);
# without it the whole 856-row tab was skipped as "no header row".
_UNIT_SYNS  = {"unit", "uom", "units", "unit.", "uom.", "units."}
_QTY_SYNS   = {"qty", "quantity", "quantities", "nos", "no.", "no"}
_TOTAL_MARK = {"total", "sum", "grand"}     # token that marks the aggregate qty column
_SNO_SYNS   = {
    "s.no", "sno", "sr.no", "sr no", "s no", "sl.no", "sl no",
    "item no", "item no.", "item#", "#", "code", "ref", "serial no",
    "s/n", "sr.", "sr",
}

# Serial headers are written every possible way -- "SR.NO", "Sr. No.", "S No",
# and (when a header cell wraps in the source) "SR.\nNO".  Matching the literal
# spellings alone left the serial column unclaimed on the Adani BOQ, and the
# qty matcher then hit the bare token "no" INSIDE "sr. no" and read every
# serial number as the quantity.  Compare with punctuation and spacing removed
# so every spelling of the same header lands in one place.
_SNO_COMPACT = {
    "sno", "srno", "slno", "serialno", "itemno", "sn", "sr", "code", "ref", "#",
}


def _compact(s):
    """'Sr. No.' / 'SR.\\nNO' -> 'srno' (punctuation and spacing removed)."""
    return re.sub(r"[^a-z0-9#]", "", (s or "").lower())

# A sub-code looks like "CAB 5.2.1" or "LW 1" or "5.2.1" or "1.2.3"
_SUBCODE_PAT = re.compile(r"^[A-Za-z]{0,6}\s*\d[\d.]*$")


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _squeeze(s):
    """Collapse spaced-out letters: 'D E S C R I P T I O N' → 'description'."""
    words = s.split()
    if len(words) > 2 and all(len(w) == 1 for w in words):
        return "".join(words)
    return s


def _cell(row, idx):
    """Safe positional fetch from a grid row; returns '' on missing/None."""
    if idx is None or idx < 0 or idx >= len(row):
        return ""
    v = row[idx]
    return str(v).strip() if v is not None else ""


def find_header_row(grid, scan=40):
    """Locate the BOQ header row and return (row_idx, colmap).

    colmap keys:
      'desc'    (int, required) — description column index
      'unit'    (int, required) — unit column index
      'qty'     (int | list[int] | None) — total-qty col, or list of per-bldg cols
      'sno'     (int | None) — serial-number / section-code column
      'subcode' (int | None) — sub-code column immediately right of sno

    Returns None when no suitable header is found within the first `scan` rows.
    The first row that resolves both desc and unit is accepted — this naturally
    skips cover blocks and "Summary of Quotation" index tables.
    """
    for ri, row in enumerate(grid[:scan]):
        normed = [_squeeze(_norm(c)) for c in row]
        desc_idx = unit_idx = qty_idx = sno_idx = subcode_idx = None

        for ci, n in enumerate(normed):
            if desc_idx is None and n in _DESC_SYNS:
                desc_idx = ci
            elif unit_idx is None and n in _UNIT_SYNS:
                unit_idx = ci

        if desc_idx is None or unit_idx is None:
            continue  # not a BOQ header row

        # optional sno: must be to the LEFT of desc.  Resolved BEFORE qty so the
        # serial column can be excluded from qty matching — "Sr No" contains the
        # bare token "no" and would otherwise be picked up as the quantity.
        # A bare "No" / "No." left of the description is a serial number; the
        # same header to the RIGHT of it is a quantity ("No" = nos supplied).
        for ci in range(desc_idx):
            if (normed[ci] in _SNO_SYNS
                    or _compact(row[ci]) in _SNO_COMPACT
                    or normed[ci] in ("no", "no.")):
                sno_idx = ci
                break

        taken = {desc_idx, unit_idx, sno_idx} - {None}

        # qty, in decreasing order of confidence:
        #   1. header carrying both a total marker and a qty token ("Total Qty")
        #   2. exact match against a qty synonym ("Qty" / "Quantity")
        #   3. substring match, ignoring columns already claimed
        for ci, n in enumerate(normed):
            if ci in taken:
                continue
            if any(q in n for q in _QTY_SYNS) and any(t in n for t in _TOTAL_MARK):
                qty_idx = ci
                break
        if qty_idx is None:
            for ci, n in enumerate(normed):
                if ci not in taken and n in _QTY_SYNS:
                    qty_idx = ci
                    break
        if qty_idx is None:
            for ci, n in enumerate(normed):
                if ci not in taken and any(q in n for q in _QTY_SYNS):
                    qty_idx = ci
                    break

        # optional sub-code: column immediately right of sno, whose DATA cells
        # (first few data rows) match the sub-code pattern
        if sno_idx is not None:
            cand = sno_idx + 1
            if cand != desc_idx:
                sample = [
                    _cell(grid[ri + 1 + k], cand)
                    for k in range(min(5, len(grid) - ri - 1))
                    if ri + 1 + k < len(grid)
                ]
                hits = sum(1 for v in sample if v and _SUBCODE_PAT.match(v))
                if hits >= max(1, len(sample) // 2):
                    subcode_idx = cand

        colmap = {
            "desc":    desc_idx,
            "unit":    unit_idx,
            "qty":     qty_idx,
            "sno":     sno_idx,
            "subcode": subcode_idx,
        }
        return ri, colmap

    return None


def detect_quantity_column(grid, header_row, colmap):
    """Return (qty_value_or_col_list, strategy_note).

    If colmap already carries a single qty column, return it directly.
    Otherwise scan for per-building numeric columns (between unit and the
    first rate/amount header) and return their index list so the caller
    can sum them row-by-row.
    """
    if colmap.get("qty") is not None:
        return colmap["qty"], "TOTAL QUANTITY column used directly"

    header = grid[header_row]
    normed = [_norm(c) for c in header]
    unit_ci  = colmap["unit"]
    rate_ci  = len(header)
    _MONEY   = ("rate", "amount", "price", "value", "total amount", "basic amount")

    for ci, n in enumerate(normed):
        if ci > unit_ci and any(t in n for t in _MONEY):
            rate_ci = ci
            break

    per_building = [
        ci for ci in range(unit_ci + 1, rate_ci)
        if ci != colmap.get("qty")
    ]
    if not per_building:
        return None, "no qty column detected"
    return per_building, f"sum of {len(per_building)} per-building columns"


def iter_items(grid, header_row, colmap):
    """Yield dicts {row, sno, subcode, desc, unit, qty} for every data row.

    row is 1-based (spreadsheet row number).  Blank description rows are
    skipped.  When colmap['qty'] is a list, quantities are summed in place.
    """
    qty_col   = colmap.get("qty")
    per_bldg  = None
    if isinstance(qty_col, list):
        per_bldg, qty_col = qty_col, None

    for ri in range(header_row + 1, len(grid)):
        row  = grid[ri]
        desc = _cell(row, colmap["desc"])
        if not desc:
            continue

        unit = _cell(row, colmap["unit"])
        sno  = _cell(row, colmap.get("sno"))
        sub  = _cell(row, colmap.get("subcode"))

        if qty_col is not None:
            qty = _cell(row, qty_col)
        elif per_bldg:
            total = 0.0
            for ci in per_bldg:
                v = _cell(row, ci)
                try:
                    total += float(v.replace(",", ""))
                except (ValueError, AttributeError):
                    pass
            qty = str(int(total)) if total == int(total) else str(round(total, 3))
        else:
            qty = ""

        yield {
            "row":     ri + 1,   # 1-based to match spreadsheet row numbers
            "sno":     sno,
            "subcode": sub,
            "desc":    desc,
            "unit":    unit,
            "qty":     qty,
        }
