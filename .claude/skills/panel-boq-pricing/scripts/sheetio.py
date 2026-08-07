"""Thin gspread wrapper: the only module that calls gspread / google-auth.

All other pipeline modules (boqdetect, classify, sheetwriter) are pure;
they never import this.

Credential resolution order for get_client():
  1. service_account path passed as argument
  2. GOOGLE_APPLICATION_CREDENTIALS environment variable
  3. <skill_root>/config/service-account.json   (two levels up from scripts/)

One actionable error per failure mode so the user knows exactly what to fix.
"""
import os
import re
from pathlib import Path

_SHEET_ID_RE = re.compile(r"/d/([\w-]+)")
_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _sa_default():
    """<project_root>/config/service-account.json.

    Walks upward from scripts/ to the NE Electrical project root, then
    looks in config/.  Falls back to a skill-level config/ if present.
    """
    # scripts/ -> tender-categorize/ -> skills/ -> .claude/ -> NE Electrical/
    project_root = Path(__file__).resolve().parent.parent.parent.parent.parent
    primary = project_root / "config" / "service-account.json"
    if primary.exists():
        return primary
    # fallback: skill-level config/
    return Path(__file__).resolve().parent.parent / "config" / "service-account.json"


def get_client(service_account=None):
    """Return an authorized gspread.Client.

    Raises FileNotFoundError with a setup pointer when no credential file is
    found.  Raises PermissionError with the SA email hint on 403.
    """
    import gspread
    from google.oauth2.service_account import Credentials

    tried = []
    sa_path = None
    for candidate in [
        service_account,
        os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"),
        str(_sa_default()),
    ]:
        if candidate:
            p = Path(candidate)
            tried.append(str(p))
            if p.exists():
                sa_path = p
                break

    if sa_path is None:
        raise FileNotFoundError(
            "Service-account JSON not found.  Tried:\n"
            + "\n".join(f"  {p}" for p in tried)
            + "\nSee references/setup-service-account.md to create one."
        )

    creds = Credentials.from_service_account_file(str(sa_path), scopes=_SCOPES)
    try:
        return gspread.authorize(creds)
    except Exception as exc:
        raise RuntimeError(
            f"gspread.authorize failed: {exc}\n"
            "Check that the Sheets and Drive APIs are enabled in your GCP project."
        ) from exc


def open_sheet(client, url_or_id):
    """Open a spreadsheet by full URL, URL fragment, or bare sheet-id string."""
    m = _SHEET_ID_RE.search(url_or_id)
    sheet_id = m.group(1) if m else url_or_id.strip()
    try:
        return client.open_by_key(sheet_id)
    except Exception as exc:
        msg = str(exc)
        if "403" in msg or "PERMISSION_DENIED" in msg.upper():
            raise PermissionError(
                f"Cannot open sheet id={sheet_id!r}.\n"
                "Share the spreadsheet with the service-account email "
                "(at least Viewer role).\n"
                "See references/setup-service-account.md for the SA email."
            ) from exc
        raise


def list_tabs(ss):
    """Return list of worksheet titles in order."""
    return [ws.title for ws in ss.worksheets()]


def pick_tab(ss, tab_hint=None):
    """Return the worksheet to treat as the raw BOQ tab.

    If tab_hint is given, find by exact title.  Otherwise, if there is only
    one tab, return it.  If there are multiple tabs, print them and raise
    ValueError so the caller can ask the user to specify --tab.
    """
    titles = list_tabs(ss)
    if tab_hint:
        for ws in ss.worksheets():
            if ws.title == tab_hint:
                return ws
        raise ValueError(
            f"Tab {tab_hint!r} not found.  Available tabs: {titles}"
        )
    if len(titles) == 1:
        return ss.worksheets()[0]
    # Multiple tabs: exclude likely output tabs from the list of candidates
    _OUTPUT_SUFFIXES = ("(step 1)", "categorization", "summary", "priced", "_working")
    candidates = [
        t for t in titles
        if not any(t.lower().endswith(s) or t.lower().startswith(s.strip("("))
                   for s in _OUTPUT_SUFFIXES)
    ]
    if len(candidates) == 1:
        return ss.worksheet(candidates[0])
    raise ValueError(
        "Multiple raw tabs found.  Pass --tab '<name>' to select one.\n"
        "Available tabs: " + ", ".join(repr(t) for t in titles)
    )


def read_grid(ws):
    """Return raw list[list[str]] for a worksheet."""
    return ws.get_all_values()


def read_tab_records(ss, tab_name):
    """Return list of header-keyed dicts for a named tab.  Empty rows skipped."""
    try:
        ws = ss.worksheet(tab_name)
    except Exception as exc:
        raise KeyError(
            f"Tab {tab_name!r} not found in master sheet.\n"
            "Check the 'Tender Category Master' Google Sheet has this tab."
        ) from exc
    rows = ws.get_all_values()
    if not rows:
        return []
    headers = [h.strip() for h in rows[0]]
    return [
        {h: (row[ci].strip() if ci < len(row) else "")
         for ci, h in enumerate(headers)}
        for row in rows[1:]
        if any(c.strip() for c in row)
    ]


def recreate_tab(ss, title, rows=500, cols=20):
    """Delete the tab if it exists then create it fresh.  Returns the new ws."""
    for ws in ss.worksheets():
        if ws.title == title:
            ss.del_worksheet(ws)
            break
    return ss.add_worksheet(title=title, rows=rows, cols=cols)


def duplicate_tab(ss, source_ws, new_title):
    """Duplicate source_ws into ss (same spreadsheet) with new_title.

    Deletes any existing tab with new_title first, then calls duplicate_sheet
    which copies all cell values, formatting, merged cells, and column widths.
    Returns the new Worksheet.
    """
    for ws in ss.worksheets():
        if ws.title == new_title:
            ss.del_worksheet(ws)
            break
    src_gid = source_ws._properties.get("sheetId")
    return ss.duplicate_sheet(src_gid, new_sheet_name=new_title)


def write_matrix(ws, values):
    """Write a 2-D list to the worksheet at A1 in one batch call."""
    if not values:
        return
    ws.update(values, value_input_option="RAW")


def write_matrix_at(ws, values, col_letter):
    """Write a 2-D list starting at <col_letter>1 (e.g. 'AW1')."""
    if not values:
        return
    ws.update(values, f"{col_letter}1", value_input_option="RAW")


def batch_format(ss, requests):
    """Execute a list of Sheets API batchUpdate format requests."""
    if not requests:
        return
    ss.batch_update({"requests": requests})
