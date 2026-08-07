"""Single entrypoint for tender Step-1 categorization.

Reads the tender BOQ (Google Sheet or local .xlsx), runs the deterministic
classifier against the master rulebook, and writes two output tabs:
  - "Categorization (Step 1)"  — 13-column routing table
  - "Categorization Summary"   — counts by category / action / scope / confidence

No manual steps required; re-running is safe (tabs are recreated from scratch).

Usage — Google Sheet (requires service-account.json):
  python categorize_tender.py "<sheet_url_or_id>" \\
      [--service-account "<path/to/sa.json>"] \\
      [--tab "<raw BOQ tab name>"] \\
      [--master "<master_sheet_id>"]

Usage — local xlsx (no auth needed):
  python categorize_tender.py --local "<boq.xlsx>" "<out.xlsx>" \\
      [--tab "<sheet name>"]

The master Google Sheet id defaults to the project master:
  1gDlUWG0KjpXGXzqMONUMwL_3Q-ia4S3uk0pAuAfvLcw

Anchor checks printed at the end:  PASS / FAIL for known classification
expectations so regressions are immediately visible.
"""
import sys
import os
import json
import re
import argparse
from pathlib import Path

# ── path setup: scripts/ lives inside the skill directory ──────────────────
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import boqdetect
import classify as _classify
import sheetwriter

MASTER_ID_DEFAULT = "1gDlUWG0KjpXGXzqMONUMwL_3Q-ia4S3uk0pAuAfvLcw"

# ── known anchor checks (update when golden values change) ──────────────────
_ANCHORS = [
    # (fragment of description, expected_category, expected_action_contains)
    # Keyword context-gating: 11kV/6.6kV must fire on cables, not on panels
    ("xlpe",                      "Cables & termination",  "Price List"),
    ("tap-off box",               "Busduct",               "Vendor Quotation"),
    ("distribution board",        "Panel",                 "Vendor Quotation"),
    ("earthing strip",            "Earthing",              "Calculation"),
    ("cable end termination",     "Cables & termination",  ""),   # heading — skip action check
    ("switchgear",                "Panel",                 "Vendor Quotation"),
]


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


# ── master rulebook loading ─────────────────────────────────────────────────

def load_master(ss):
    """Read Keywords, Subcategories, Scopes tabs.  Returns (keywords, subcats, scopes)."""
    import sheetio
    keywords  = sheetio.read_tab_records(ss, "Keywords")
    subcats   = sheetio.read_tab_records(ss, "Subcategories")
    # Scopes tab is optional — fall back gracefully
    try:
        scopes = sheetio.read_tab_records(ss, "Scopes")
    except KeyError:
        scopes = []
    return keywords, subcats, scopes


def _get(rec, *keys):
    """Return first non-empty value for any of the given keys (case-insensitive search)."""
    # build lowercase map once
    lower = {k.lower(): v for k, v in rec.items()}
    for k in keys:
        v = lower.get(k.lower(), "")
        if v and v.strip():
            return v.strip()
    return ""


def _normalise_keyword_record(rec):
    """Map master Keywords tab columns to the classifier's schema.

    Actual column names (from the live sheet):
      'Match keyword / phrase (lowercase, in Description)', 'Category',
      'Sub-category', 'Priority (1=highest)', 'Notes'
    Optional future columns: 'Requires Context', 'Suppressed By'
    """
    kw   = _get(rec, "match keyword / phrase (lowercase, in description)",
                     "keyword", "keywords", "match keyword")
    cat  = _get(rec, "category")
    sub  = _get(rec, "sub-category", "subcategory")
    prio = _get(rec, "priority (1=highest)", "priority") or "2"
    return {
        "keyword":          kw.lower(),
        "category":         cat,
        "subcategory":      sub,
        "priority":         prio,
        "requires_context": _get(rec, "requires context", "requires_context"),
        "suppressed_by":    _get(rec, "suppressed by", "suppressed_by"),
    }


def _normalise_subcat_record(rec):
    """Map master Subcategories tab columns to the classifier's schema.

    Actual column names:
      'Category', 'Sub-category', 'Action-1 (Price List)',
      'Action-2 (Vendor Quotation)', 'Action-3 (Calculation)', 'Notes'
    """
    cat = _get(rec, "category")
    sub = _get(rec, "sub-category", "subcategory")
    a1  = _get(rec, "action-1 (price list)", "action1", "action-1", "action 1")
    a2  = _get(rec, "action-2 (vendor quotation)", "action2", "action-2", "action 2")
    a3  = _get(rec, "action-3 (calculation)", "action3", "action-3", "action 3")
    return {"category": cat, "subcategory": sub,
            "action1": a1, "action2": a2, "action3": a3}


# ── BOQ reading ─────────────────────────────────────────────────────────────

def read_boq_items(grid):
    """Auto-detect BOQ layout and return (items, header_row, colmap)."""
    result = boqdetect.find_header_row(grid)
    if result is None:
        raise ValueError(
            "Could not find BOQ header row (need at least Description + Unit columns).\n"
            "Check that the correct tab is selected (use --tab)."
        )
    header_row, colmap = result
    print(f"  Header detected at row {header_row + 1}, "
          f"desc=col {colmap['desc'] + 1}, unit=col {colmap['unit'] + 1}, "
          f"qty=col {(colmap['qty'] or 0) + 1 if isinstance(colmap.get('qty'), int) else 'multi'}")

    items = list(boqdetect.iter_items(grid, header_row, colmap))
    print(f"  {len(items)} rows read from BOQ")
    return items, header_row, colmap


# ── anchor checks ────────────────────────────────────────────────────────────

def run_anchor_checks(results):
    passed = failed = skipped = 0
    rows_by_desc = {}
    for r in results:
        d = _norm(r.get("desc_hint", "") or "")
        if d:
            rows_by_desc[d] = r

    for desc_frag, exp_cat, exp_action in _ANCHORS:
        match = None
        for d, r in rows_by_desc.items():
            if desc_frag in d and r.get("kind") == "item":
                match = r
                break
        if match is None:
            skipped += 1
            continue
        cat_ok = exp_cat.lower() in (match.get("category") or "").lower()
        act_ok = (not exp_action or
                  exp_action.lower() in " ".join(
                      [match.get("action1",""), match.get("action2",""), match.get("action3","")]
                  ).lower())
        if cat_ok and act_ok:
            print(f"  PASS  {desc_frag!r} -> {match.get('category')}")
            passed += 1
        else:
            print(f"  FAIL  {desc_frag!r} -> got cat={match.get('category')!r} "
                  f"actions=({match.get('action1')},{match.get('action2')},{match.get('action3')})")
            failed += 1

    print(f"\nAnchor checks: {passed} PASS, {failed} FAIL, {skipped} skipped (desc not in this BOQ)")
    return failed == 0


def _col_letter(n):
    """Convert 1-based column index to A1 column letter(s). e.g. 49 → 'AW'."""
    result = ""
    while n:
        n, rem = divmod(n - 1, 26)
        result = chr(65 + rem) + result
    return result


# ── Sheets flow ─────────────────────────────────────────────────────────────

# Tabs that are pipeline output, never raw BOQ input.  Mirrors pick_tab().
_OUTPUT_SUFFIXES = ("(step 1)", "categorization", "summary", "priced", "_working")


def _is_output_tab(title):
    t = title.lower()
    return any(t.endswith(s) or t.startswith(s.strip("(")) for s in _OUTPUT_SUFFIXES)


def _all_raw_tabs(sheetio, ss):
    """Every worksheet that is a raw BOQ tab (output tabs excluded)."""
    return [ws for ws in ss.worksheets() if not _is_output_tab(ws.title)]


def run_sheets(args):
    import sheetio

    print("Connecting to Google Sheets …")
    client     = sheetio.get_client(args.service_account)
    tender_ss  = sheetio.open_sheet(client, args.sheet)
    print(f"  Opened tender: {tender_ss.title!r}")

    # Process the named tab if given, else every raw BOQ tab in the workbook.
    if args.tab:
        raw_tabs = [sheetio.pick_tab(tender_ss, args.tab)]
    else:
        raw_tabs = _all_raw_tabs(sheetio, tender_ss)
    if not raw_tabs:
        raise ValueError("No raw BOQ tabs found to categorize.")
    print(f"  Raw tab(s): {', '.join(repr(w.title) for w in raw_tabs)}")

    master_id = args.master or MASTER_ID_DEFAULT
    print(f"Loading master rulebook (id={master_id}) …")
    master_ss = sheetio.open_sheet(client, master_id)
    keywords_raw, subcats_raw, scopes_raw = load_master(master_ss)
    print(f"  Keywords: {len(keywords_raw)}, Subcategories: {len(subcats_raw)}, "
          f"Scopes: {len(scopes_raw)}")

    keywords = [n for r in keywords_raw
                if (n := _normalise_keyword_record(r)) and n["keyword"]]
    subcats  = [n for r in subcats_raw
                if (n := _normalise_subcat_record(r)) and n["category"]]
    scope_idx = sheetwriter.build_scope_index(scopes_raw)

    # Remove any legacy single-name working tab from an older run so its
    # results can't be mistaken for the current per-tab output.
    for ws in tender_ss.worksheets():
        if ws.title == sheetwriter.WORKING_TAB:
            tender_ss.del_worksheet(ws)
            break

    summary_sections = []   # (raw_title, summary) — stacked into one summary tab
    anchors_ok = True

    for raw_ws in raw_tabs:
        print(f"\n=== Categorizing tab {raw_ws.title!r} ===")
        grid = sheetio.read_grid(raw_ws)
        items, header_row, colmap = read_boq_items(grid)

        print("Classifying …")
        out     = _classify.classify({
            "keywords": keywords, "subcategories": subcats, "items": items,
        })
        results = out["results"]
        summary = out["summary"]

        # Attach desc_hint for anchor checks
        item_by_row = {it["row"]: it for it in items}
        for r in results:
            r["desc_hint"] = item_by_row.get(r["row"], {}).get("desc", "")

        _print_summary(summary)

        n_orig_cols = max(len(r) for r in grid) if grid else 0
        cat_cols    = sheetwriter.build_cat_columns(
            items, results, len(grid), header_row, scope_idx
        )

        # ── Per-tab working tab: "<WORKING_TAB> — <raw tab name>" ──
        # The "Categorization …" prefix keeps it out of _all_raw_tabs() on re-run.
        working_title = f"{sheetwriter.WORKING_TAB} — {raw_ws.title}"
        print(f"Writing {working_title!r} tab …")
        dup_ws = sheetio.duplicate_tab(tender_ss, raw_ws, working_title)

        # Expand the duplicated sheet to accommodate the new columns
        n_cat = len(sheetwriter.CAT_HEADERS)
        dup_ws.resize(rows=len(grid), cols=n_orig_cols + n_cat)

        # Write cat columns starting at the first column after the original data
        col_letter = _col_letter(n_orig_cols + 1)
        sheetio.write_matrix_at(dup_ws, cat_cols, col_letter)

        # Apply formatting only to the new cat columns
        w_gid = dup_ws._properties.get("sheetId")
        if w_gid is not None:
            fmt_requests = sheetwriter.cat_col_format_requests(
                w_gid, header_row, n_orig_cols, len(grid)
            )
            sheetio.batch_format(tender_ss, fmt_requests)
            print("  Formatting applied.")

        summary_sections.append((raw_ws.title, summary))

        print("Anchor checks:")
        if not run_anchor_checks(results):
            anchors_ok = False

    # ── One combined summary tab: a section per raw tab, stacked ──
    print(f"\nWriting '{sheetwriter.SUMMARY_TAB}' tab …")
    combined = []
    for title, summary in summary_sections:
        combined += sheetwriter.build_summary_matrix(summary, sheet_title=title)
        combined.append([])
        combined.append([])
    s_ws = sheetio.recreate_tab(
        tender_ss, sheetwriter.SUMMARY_TAB, rows=len(combined) + 10, cols=5
    )
    sheetio.write_matrix(s_ws, combined)

    s_gid = s_ws._properties.get("sheetId")
    if s_gid is not None:
        sheetio.batch_format(
            tender_ss, sheetwriter.summary_format_requests(s_gid, combined)
        )
        print("  Formatting applied.")

    url = f"https://docs.google.com/spreadsheets/d/{tender_ss.id}"
    print(f"\nDone ({len(raw_tabs)} tab(s) categorized).  Open: {url}")


# ── local xlsx flow ──────────────────────────────────────────────────────────

def _load_master_local(master_path):
    """Load master data from a local .xlsx file (offline fallback)."""
    import openpyxl
    wb = openpyxl.load_workbook(master_path, data_only=True)

    def _sheet_records(sheet_name):
        if sheet_name not in wb.sheetnames:
            return []
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [str(h).strip() if h else "" for h in rows[0]]
        return [
            {headers[ci]: (str(v).strip() if v is not None else "")
             for ci, v in enumerate(row) if ci < len(headers)}
            for row in rows[1:]
            if any(v is not None for v in row)
        ]

    return (
        _sheet_records("Keywords"),
        _sheet_records("Subcategories"),
        _sheet_records("Scopes"),
    )


def _grid_from_xlsx(path, sheet_name=None):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    if sheet_name:
        ws = wb[sheet_name]
    else:
        ws = wb.active
    grid = []
    for row in ws.iter_rows(values_only=True):
        grid.append([str(v).strip() if v is not None else "" for v in row])
    return grid


def _write_xlsx(matrix, summary_matrix, out_path):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.formatting.rule import CellIsRule

    wb = openpyxl.Workbook()

    # ── working sheet ──
    ws = wb.active
    ws.title = sheetwriter.WORKING_TAB
    hdr_fill = PatternFill("solid", fgColor=sheetwriter.HDR_BG_HEX)
    amb_fill = PatternFill("solid", fgColor=sheetwriter.AMBER_BG_HEX)
    hdr_font = Font(bold=True, color="FFFFFF")

    col_widths = [10, 10, 45, 8, 10, 22, 22, 14, 20, 16, 18, 30, 13]
    for ci, w in enumerate(col_widths, start=1):
        ws.column_dimensions[ws.cell(1, ci).column_letter].width = w

    for ri, row in enumerate(matrix, start=1):
        for ci, val in enumerate(row, start=1):
            cell = ws.cell(ri, ci, val)
            if ri == 1:
                cell.fill = hdr_fill
                cell.font = hdr_font
                cell.alignment = Alignment(horizontal="center", wrap_text=True)

    # Conditional amber for Confidence < 90%
    conf_col_letter = ws.cell(1, len(sheetwriter.WORKING_HEADERS)).column_letter
    conf_range = f"{conf_col_letter}2:{conf_col_letter}{len(matrix)}"
    for band in ("75%", "60%", "40%"):
        ws.conditional_formatting.add(
            conf_range,
            CellIsRule(operator="equal", formula=[f'"{band}"'],
                       fill=amb_fill)
        )
    ws.freeze_panes = None   # no freeze pane on generated output (user, 2026-08-03)

    # ── summary sheet ──
    sw = wb.create_sheet(sheetwriter.SUMMARY_TAB)
    for ri, row in enumerate(summary_matrix, start=1):
        for ci, val in enumerate(row, start=1):
            sw.cell(ri, ci, val)

    wb.save(out_path)
    print(f"Wrote {out_path}")


def _write_xlsx_appended(in_path, tab_payloads, summary_matrix, out_path):
    """Copy the raw workbook and append the CAT columns beside each BOQ tab.

    Mirrors the Google Sheets flow (which appends to a duplicate of the raw tab)
    instead of the legacy standalone 13-column table.  The original cells are
    copied byte-for-byte and never touched; the categorization lands in the
    columns immediately after the last used one, on every BOQ tab.

    tab_payloads: list of (tab_name, cat_cols, header_row, n_orig_cols).
    """
    import shutil
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.utils import get_column_letter

    shutil.copyfile(in_path, out_path)
    wb = openpyxl.load_workbook(out_path)

    hdr_fill = PatternFill("solid", fgColor=sheetwriter.HDR_BG_HEX)
    hdr_font = Font(bold=True, color="FFFFFF")
    amb_fill = PatternFill("solid", fgColor=sheetwriter.AMBER_BG_HEX)
    amb_font = Font(color=sheetwriter.AMBER_FG_HEX)
    n_cat    = len(sheetwriter.CAT_HEADERS)

    thin     = Side(style="thin", color="FFBFBFBF")
    box      = Border(left=thin, right=thin, top=thin, bottom=thin)
    body_ctr = Alignment(horizontal="center", vertical="center", wrap_text=True)
    body_lft = Alignment(horizontal="left",   vertical="center", wrap_text=True)

    for tab_name, cat_cols, header_row, n_orig_cols in tab_payloads:
        ws = wb[tab_name]
        start_ci = n_orig_cols + 1                   # 1-based first CAT column
        hdr_ri   = header_row + 1                    # header_row is 0-based
        remarks_off = n_cat - 2                      # Remarks is the only prose column

        for ri, row in enumerate(cat_cols, start=1):
            # A REVIEW row carries no Category AND no Confidence, so the
            # confidence-band rules below can never fire on it -- the rows most
            # needing attention were the only ones left unhighlighted.  Amber
            # them here, where the payload is known, rather than with a formula
            # that would have to guess which column holds the description.
            is_review = ri > hdr_ri and row and row[0] == "" and any(row)
            for off in range(n_cat):
                val = row[off] if off < len(row) else ""
                # Style the whole block, not just the cells that carry text --
                # an unstyled blank leaves a ragged hole in the middle of it.
                cell = ws.cell(ri, start_ci + off, val if val != "" else None)
                if ri == hdr_ri:
                    cell.fill      = hdr_fill
                    cell.font      = hdr_font
                    cell.alignment = body_ctr
                    cell.border    = box
                elif ri > hdr_ri:
                    cell.alignment = body_lft if off == remarks_off else body_ctr
                    cell.border    = box
                    if is_review:
                        # Contrast is enforced, not inherited: a rule that
                        # repaints the fill must set the font colour too.
                        cell.fill = amb_fill
                        cell.font = amb_font

        # No freeze pane, on any generated tab, in any category (user,
        # 2026-08-03).  It also cannot be set positionally here: on a BOQ whose
        # title row is merged across, ws.cell(hdr_ri + 1, 1) returns a
        # MergedCell and openpyxl raises, which killed the whole write after
        # every tab had already been classified.
        ws.freeze_panes = None

        # Column widths (px -> approx Excel char width) for the appended block
        for off, px in enumerate(sheetwriter._CAT_WIDTHS):
            ws.column_dimensions[get_column_letter(start_ci + off)].width = round(px / 7.0, 1)

        # Amber every sub-90% Confidence cell (last CAT column)
        conf_letter = get_column_letter(start_ci + n_cat - 1)
        first_data  = header_row + 2
        conf_range  = f"{conf_letter}{first_data}:{conf_letter}{len(cat_cols)}"
        for band in ("75%", "60%", "40%", "REVIEW"):
            ws.conditional_formatting.add(
                conf_range,
                CellIsRule(operator="equal", formula=[f'"{band}"'],
                           fill=amb_fill, font=amb_font),
            )
        print(f"  {tab_name!r}: {n_cat} columns appended at "
              f"{get_column_letter(start_ci)}, raw cells untouched")

    sw = wb.create_sheet(sheetwriter.SUMMARY_TAB)
    for ri, row in enumerate(summary_matrix, start=1):
        for ci, val in enumerate(row, start=1):
            sw.cell(ri, ci, val)
    for ci, w in enumerate((38, 25, 16), start=1):
        sw.column_dimensions[get_column_letter(ci)].width = w

    wb.save(out_path)
    print(f"Wrote {out_path}")


def _local_raw_tabs(path):
    """Every sheet name in the workbook that is a raw BOQ tab (output tabs excluded)."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True)
    return [t for t in wb.sheetnames if not _is_output_tab(t)]


def run_local(args):
    in_path  = Path(args.local_in)
    out_path = Path(args.local_out)

    if not in_path.exists():
        sys.exit(f"Input file not found: {in_path}")
    if out_path.exists():
        print(f"  Warning: {out_path} will be overwritten.")

    master_path = args.master_local
    if not master_path:
        sys.exit(
            "Local mode requires --master-local <path/to/master.xlsx>.\n"
            "Export the Google Sheet master to xlsx and pass it here."
        )
    print(f"Loading local master from {master_path} …")
    kw_raw, sub_raw, sc_raw = _load_master_local(master_path)

    keywords = [n for r in kw_raw
                if (n := _normalise_keyword_record(r)) and n["keyword"]]
    subcats  = [n for r in sub_raw
                if (n := _normalise_subcat_record(r)) and n["category"]]
    scope_idx = sheetwriter.build_scope_index(sc_raw)

    # Process the named tab if given, else every raw BOQ tab in the workbook.
    tabs = [args.tab] if args.tab else _local_raw_tabs(in_path)
    if not tabs:
        sys.exit("No raw BOQ tabs found to categorize.")
    print(f"Reading {in_path} …")
    print(f"  Candidate tab(s): {', '.join(repr(t) for t in tabs)}")

    tab_payloads     = []   # (tab, cat_cols, header_row, n_orig_cols)
    summary_sections = []   # (tab, summary)
    last             = None # (items, results) of the final tab, for the legacy path
    anchors_ok       = True

    for tab in tabs:
        print(f"\n=== Categorizing tab {tab!r} ===")
        grid = _grid_from_xlsx(in_path, tab)
        try:
            items, header_row, colmap = read_boq_items(grid)
        except ValueError as exc:
            # Not a BOQ tab (a summary/cover sheet has no Description+Unit header).
            print(f"  Skipped — {str(exc).splitlines()[0]}")
            continue

        print("Classifying …")
        out     = _classify.classify({
            "keywords": keywords, "subcategories": subcats, "items": items,
        })
        results = out["results"]
        summary = out["summary"]

        item_by_row = {it["row"]: it for it in items}
        for r in results:
            r["desc_hint"] = item_by_row.get(r["row"], {}).get("desc", "")

        _print_summary(summary)

        tab_payloads.append((
            tab,
            sheetwriter.build_cat_columns(items, results, len(grid), header_row, scope_idx),
            header_row,
            max((len(r) for r in grid), default=0),
        ))
        summary_sections.append((tab, summary))
        last = (items, results)

        print("Anchor checks:")
        if not run_anchor_checks(results):
            anchors_ok = False

    if not tab_payloads:
        sys.exit("No tab in this workbook has a detectable BOQ header row.")

    s_matrix = []
    for title, summary in summary_sections:
        s_matrix += sheetwriter.build_summary_matrix(summary, sheet_title=title)
        s_matrix.append([])
        s_matrix.append([])

    print()
    if args.append_cols:
        _write_xlsx_appended(str(in_path), tab_payloads, s_matrix, str(out_path))
    else:
        items, results = last
        w_matrix = sheetwriter.build_working_matrix(items, results, scope_index=scope_idx)
        _write_xlsx(w_matrix, s_matrix, str(out_path))

    print(f"\nDone ({len(tab_payloads)} tab(s) categorized).  "
          f"Anchor checks: {'all PASS' if anchors_ok else 'FAILURES above'}")


# ── summary printer ──────────────────────────────────────────────────────────

def _print_summary(summary):
    total  = summary.get("total_items", 0)
    review = summary.get("review", 0)
    chk    = summary.get("needs_check", 0)
    print(f"\nClassification summary:")
    print(f"  Total items : {total}")
    print(f"  REVIEW      : {review}  (no match / no action default)")
    print(f"  Needs check : {chk}  (below 90% — amber highlight)")
    print(f"  Auto-trusted: {total - chk}")
    print("  By category:")
    for cat, cnt in sorted(summary.get("by_category", {}).items(), key=lambda x: -x[1]):
        print(f"    {cat}: {cnt}")


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser(
        description="Categorize a tender BOQ (Step 1 triage)"
    )

    mode = p.add_mutually_exclusive_group()
    mode.add_argument("sheet", nargs="?",
                      help="Google Sheet URL or id (online mode)")
    mode.add_argument("--local", nargs=2, metavar=("IN_XLSX", "OUT_XLSX"),
                      help="Local xlsx paths (offline mode, no auth needed)")

    p.add_argument("--service-account", metavar="PATH",
                   help="Path to service-account JSON (default: config/service-account.json)")
    p.add_argument("--tab", metavar="NAME",
                   help="Raw BOQ tab name (default: auto-detect)")
    p.add_argument("--master", metavar="ID",
                   help=f"Master sheet id (default: {MASTER_ID_DEFAULT})")
    p.add_argument("--master-local", metavar="PATH",
                   help="Local master .xlsx (required for --local mode)")
    p.add_argument("--append-cols", action="store_true",
                   help="--local only: copy the raw workbook and APPEND the 8 "
                        "categorization columns beside the BOQ (mirrors the "
                        "Sheets flow) instead of the standalone 13-column table")

    args = p.parse_args()

    if args.local:
        args.local_in  = args.local[0]
        args.local_out = args.local[1]
        run_local(args)
    elif args.sheet:
        run_sheets(args)
    else:
        p.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
