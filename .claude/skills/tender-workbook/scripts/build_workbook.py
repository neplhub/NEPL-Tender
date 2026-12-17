"""Build the ONE pricing workbook for a tender job (standard for every tender).

    python build_workbook.py "<job folder>"

Reads the job's background files and writes `Working/<tender> - PRICING WORKBOOK.xlsx`:

    Status          running counter per tab: exact / check / no price / vendor quote / ...
    Final           the tender's own columns (A..Total Qty) + the 7 supply columns
                    (LP, Disc, Net Rate, Amount, Margin, Net Rate, Amount), LP auto-filled,
                    very light green = exact, light red = check or no price
    Summary         the tender's own summary sheet, re-pointed at Final (supply only)
    Categorization  the whole tender + its sort (category, route, confidence), designed
    <category tabs> only that category's lines, raw layout, with their headings
    Unsorted        lines no rule could sort

Inputs, all inside the job folder:
    Working/Categorization/*_CATEGORIZED.xlsx    (tender-categorize --append-cols)
    Working/Cables/*_PRICED.xlsx                 (tender-cable-pricing)        optional
    Working/Termination/*_CATEGORIZED.xlsx       (termination-boq-pricing)     optional
    workspace.json  "tab_overrides":   [{"tab": "Cables", "sno": ["10.33", ...], "why": "..."}]
                    "route_overrides": [{"route": "Vendor Quotation", "sno": [...], "why": "..."}]
                    (a team re-tag for THIS tender; a line re-tagged away from Price List
                    carries no auto price)
                    "confirmed": [{"sno": [...], "why": "..."}]  a "Check" price the user has
                    accepted for THIS tender - shown as exact (green)

Nothing in the background files is changed. Rows are matched by row number, and the script
stops if a background file's descriptions do not line up with the sorted file.
"""
import copy
import datetime
import glob
import json
import os
import re
import sys

import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.views import SheetView

sys.stdout.reconfigure(encoding="utf-8")

# ── look ──────────────────────────────────────────────────────────────────────
GREEN = PatternFill("solid", fgColor="EAF5EA")      # very subtle: exact, good to go
RED = PatternFill("solid", fgColor="F9DADC")        # team must check
HEAD = PatternFill("solid", fgColor="1F3864")
HEAD_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
SUBHEAD = PatternFill("solid", fgColor="D9E1F2")
BODY_FONT = Font(name="Calibri", size=10)
BOLD = Font(name="Calibri", size=10, bold=True)
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

# pastel chip per tab, used on the Categorization tab only
CHIP = ["DDEBF7", "FCE4D6", "E2EFDA", "FFF2CC", "EDE1F5", "DDF3F1", "F8E1EC", "E7E6E6",
        "FBE5C8", "D9EAD3", "E0E7F5", "F4E3D7", "E6F0E0", "F2F2F2"]

# ── which tab a line goes to ─────────────────────────────────────────────────
TAB_OF_CATEGORY = {
    "panel": "Panels",
    "earthing": "Earthing",
    "wiring": "Point Wiring",
    "cable tray & accessories": "Cable Tray",
    "fabrication": "Fabrication",
    "light": "Lights",
    "busduct": "Busduct",
    "ups": "UPS",
    "transformer": "Transformer",
    "switches & accessories": "Switches & Accessories",
    "la (lightning arrester) / lps (lightning protection system)": "Lightning Protection",
    "miscellaneous": "Miscellaneous",
    "scada upgradation": "SCADA",
}
TERMINATION_SUBS = {"termination", "ht termination", "lug", "plastic gland"}
UNSORTED = "Unsorted"
# tabs that have a pricing step today, and where that step leaves its file
ENGINES = {
    "Cables": ("Cables", "*_PRICED.xlsx"),
    "Glands & Lugs": ("Termination", "*_CATEGORIZED.xlsx"),
}
TAB_ORDER_FIRST = ["Cables", "Glands & Lugs", "Earthing", "Point Wiring", "Panels"]

RESULTS = ["Exact", "Check", "No price", "Vendor quote", "Calculation", "Not started",
           "Free issue", "Tender note"]


def norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def tab_for(category, sub):
    c = norm(category)
    if not c:
        return UNSORTED
    if c == "cables & termination":
        return "Glands & Lugs" if norm(sub) in TERMINATION_SUBS else "Cables"
    if c in TAB_OF_CATEGORY:
        return TAB_OF_CATEGORY[c]
    name = re.sub(r"[\[\]:*?/\\]", " ", str(category)).strip()
    return re.sub(r"\s+", " ", name)[:31]


def pct(v):
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*%?\s*$", str(v or ""))
    return float(m.group(1)) if m else None


def one(pattern, what, required=True):
    hits = [p for p in glob.glob(pattern) if not os.path.basename(p).startswith("~$")]
    if len(hits) > 1:
        sys.exit(f"STOP: more than one {what} found: {hits}")
    if not hits and required:
        sys.exit(f"STOP: no {what} found ({pattern})")
    return hits[0] if hits else None


# ── reading the sorted tender ────────────────────────────────────────────────
class Layout:
    """Where everything is on the tender sheet. Found from header text, not fixed letters."""

    def __init__(self, ws):
        self.ws = ws
        self.hdr = self.cat_col = None
        for r in range(1, 20):
            for c in range(1, ws.max_column + 1):
                if norm(ws.cell(r, c).value) == "category":
                    self.hdr, self.cat_col = r, c
                    break
            if self.hdr:
                break
        if not self.hdr:
            sys.exit("STOP: the sorted file has no 'Category' column - run tender-categorize first")
        h = {norm(ws.cell(self.hdr, c).value): c for c in range(1, ws.max_column + 1)
             if ws.cell(self.hdr, c).value is not None}
        self.sort = {k: h.get(k) for k in ("category", "sub-category", "action-1 (price list)",
                                           "action-2 (vendor quotation)",
                                           "action-3 (calculation)", "remarks", "confidence")}
        nxt = self.hdr + 1
        self.top = nxt if not (ws.cell(nxt, 1).value or ws.cell(nxt, 2).value) else self.hdr
        self.sno = next((c for k, c in h.items() if k.startswith(("sr", "s.no", "sl"))), 1)
        self.desc = next((c for k, c in h.items() if "desc" in k), 2)
        self.unit = next((c for k, c in h.items() if k.rstrip(".") in ("unit", "uom", "units")),
                         None)
        qtys = [c for k, c in h.items() if "total qty" in k] or \
               [c for k, c in h.items() if k.startswith(("qty", "quantity")) and c < self.cat_col]
        if not self.unit or not qtys:
            sys.exit("STOP: could not find the Unit / Total Qty columns on the tender sheet")
        self.qty = max(qtys)
        self.make = next((c for k, c in h.items() if "make" in k and c < self.cat_col), None)
        supply = next((c for k, c in h.items() if k == "supply"), None)
        if not supply or supply != self.qty + 1:
            sys.exit("STOP: no 'Supply' block right after Total Qty. This tender needs the 7 supply "
                     "columns added first - ask the user how they want them laid out.")
        self.lp = supply
        self.amount = supply + 6                    # LP Disc Net Amount Margin Net Amount
        groups = sorted(c for c in h.values() if c > supply and c < self.cat_col
                        and norm(ws.cell(self.hdr, c).value) not in ("",))
        self.supply_end = (groups[0] - 1) if groups else self.amount
        self.last = max(r for r in range(1, ws.max_row + 1)
                        if any(ws.cell(r, c).value is not None for c in range(1, self.qty + 1)))

    def is_item(self, r):
        u = self.ws.cell(r, self.unit).value
        q = self.ws.cell(r, self.qty).value
        return bool(str(u or "").strip()) or (q not in (None, "") and not str(q).startswith("="))

    def is_total(self, r):
        if any(str(self.ws.cell(r, c).value or "").startswith("=")
               for c in range(self.lp, self.cat_col)):
            return True
        return bool(re.search(r"^\s*(end\b|.*\btotal\b|taxes)", norm(self.ws.cell(r, self.desc).value)))

    def is_section(self, r):
        d = norm(self.ws.cell(r, self.desc).value)
        s = str(self.ws.cell(r, self.sno).value or "").strip()
        return bool(re.match(r"^part[\s\-]*[a-z]{1,2}\b", d)) or bool(re.fullmatch(r"[A-Za-z]{1,2}\.?", s))

    def route(self, r):
        parts = [self.ws.cell(r, self.sort[k]).value for k in
                 ("action-1 (price list)", "action-2 (vendor quotation)", "action-3 (calculation)")
                 if self.sort.get(k)]
        return " + ".join(str(p).strip() for p in parts if p and str(p).strip())


# ── reading the pricing steps ────────────────────────────────────────────────
def check_aligned(lay, ws, label):
    for r in range(lay.top + 1, lay.last + 1):
        a, b = norm(lay.ws.cell(r, lay.desc).value), norm(ws.cell(r, lay.desc).value)
        if lay.is_item(r) and a != b:
            sys.exit(f"STOP: {label} does not line up with the sorted file at row {r}. "
                     f"Re-run that pricing step on the current sorted file.")


def approved_text(lay, r):
    """The tender's own approved-make text for a line: nearest one above, same Part."""
    if not lay.make:
        return ""
    for rr in range(r, lay.top, -1):
        v = lay.ws.cell(rr, lay.make).value
        if v and str(v).strip():
            return str(v)
        if rr != r and lay.is_section(rr):
            break
    return ""


def read_cables(lay, path):
    ws = openpyxl.load_workbook(path, data_only=True)[lay.ws.title]
    check_aligned(lay, ws, os.path.basename(path))
    cols = [c for c in range(lay.cat_col, ws.max_column + 1)
            if ws.cell(lay.hdr, c).value and c > max(v for v in lay.sort.values() if v)]
    heads = [str(ws.cell(lay.hdr, c).value) for c in cols]
    brands = {}
    for c, hname in zip(cols, heads):
        m = re.match(r"(.+?)\s+(Base Rate|Loaded Rate|Confidence)", hname)
        if m:
            brands.setdefault(m.group(1), {})[m.group(2)] = c
    note_c = next((c for c, hname in zip(cols, heads) if "note" in hname.lower()), None)
    out = {}
    for r in range(lay.top + 1, lay.last + 1):
        vals = [ws.cell(r, c).value for c in cols]
        if all(v is None for v in vals):
            continue
        appr = norm(approved_text(lay, r))
        priced = []
        for b, cc in brands.items():
            rate = ws.cell(r, cc.get("Loaded Rate", 0)).value if cc.get("Loaded Rate") else None
            if isinstance(rate, (int, float)) and rate > 0:
                ok = (not appr) or norm(b) in appr or norm(b).split()[0] in appr.split()
                priced.append((rate, b, pct(ws.cell(r, cc["Confidence"]).value), ok))
        note = str(ws.cell(r, note_c).value or "") if note_c else ""
        if not priced:
            if "not a per-length" in note:
                note = ("A kit / set, not cable by the metre - no cable price applies. "
                        "Check its category (likely a termination kit for a vendor quote).")
            out[r] = dict(vals=vals, price=None, conf=None, why=note or "no cable price")
            continue
        good = [p for p in priced if p[3]]
        pool = good or priced
        rate, b, conf, _ = min(pool)
        why = f"{b} {'FR/loaded' if 'loaded +' in note else 'list'} rate"
        if conf is not None and conf < 100:
            why += f", {int(conf)}% match - {note}"
        if not good:
            conf = min(conf or 0, 60)
            why = (f"No price list for the approved makes ({approved_text(lay, r).strip()}); "
                   f"used {b}. " + why)
        out[r] = dict(vals=vals, price=rate, conf=conf, why=why)
    return heads, out


_REF = re.compile(r"\$?([A-Z]{1,3})\$?(\d+)")


def evaluate(ws, formula, depth=0):
    """Value of a simple same-sheet arithmetic formula (=A1-(A1*B1)+...), blanks = 0."""
    if not (isinstance(formula, str) and formula.startswith("=")):
        return formula if isinstance(formula, (int, float)) else 0
    if depth > 10:
        return None

    def val(m):
        v = evaluate(ws, ws[f"{m.group(1)}{m.group(2)}"].value, depth + 1)
        return repr(float(v or 0))
    expr = _REF.sub(val, formula[1:])
    if not re.fullmatch(r"[\d\s.+\-*/()e]*", expr):
        return None
    return eval(expr)  # only digits and arithmetic reach this line


def read_glands(lay, path):
    ws = openpyxl.load_workbook(path)[lay.ws.title]
    check_aligned(lay, ws, os.path.basename(path))
    start = max(v for v in lay.sort.values() if v) + 1
    band = lay.hdr - 1
    cols = [c for c in range(start, ws.max_column + 1)
            if ws.cell(lay.hdr, c).value or ws.cell(band, c).value]
    heads, group = [], ""
    for c in cols:
        g, s = ws.cell(band, c).value, ws.cell(lay.hdr, c).value
        if g:
            group = str(g)
        if group.lower() == "basis":
            heads.append(str(s or group))
        elif s and str(s).lower() != group.lower():
            heads.append(f"{group} {s}")
        else:
            heads.append(group)
    total_c = next(c for c, hname in zip(cols, heads) if hname == "Total Rate")
    conf_c = next(c for c, hname in zip(cols, heads) if hname == "Confidence")
    why_c = next(c for c, hname in zip(cols, heads) if hname == "Reason")
    out = {}
    for r in range(lay.top + 1, lay.last + 1):
        vals = [ws.cell(r, c).value for c in cols]
        if all(v is None for v in vals):
            continue
        total = evaluate(ws, ws.cell(r, total_c).value)
        conf_raw = str(ws.cell(r, conf_c).value or "")
        why = str(ws.cell(r, why_c).value or "")
        rec = dict(vals=vals, price=None, conf=None, why=why)
        if isinstance(total, (int, float)) and total > 0 and pct(conf_raw) is not None:
            rec.update(price=total, conf=pct(conf_raw), link=cols.index(total_c))
        elif isinstance(total, (int, float)) and total > 0:
            rec["why"] = "Part of the kit has no price (see the columns): " + why.lstrip("- ")
        elif "VENDOR QUOTATION" in why.upper():
            rec["result"] = "Vendor quote"
        out[r] = rec
    return heads, out, cols


# ── copying tender rows ──────────────────────────────────────────────────────
def copy_cell(src, dst):
    dst.value = src.value
    if src.has_style:
        dst._style = copy.copy(src._style)


def style_head(ws, r1, r2, c, text, width=None):
    cell = ws.cell(r1, c, text)
    cell.fill, cell.font, cell.alignment, cell.border = HEAD, HEAD_FONT, CENTER, BOX
    for rr in range(r1 + 1, r2 + 1):
        x = ws.cell(rr, c)
        x.fill, x.border = HEAD, BOX
    if r2 > r1:
        ws.merge_cells(start_row=r1, start_column=c, end_row=r2, end_column=c)
    if width:
        ws.column_dimensions[L(c)].width = width


def body(cell, value=None, fill=None, bold=False, fmt=None, wrap=True):
    if value is not None:
        cell.value = value
    cell.font = BOLD if bold else BODY_FONT
    cell.border = BOX
    cell.alignment = WRAP if wrap else Alignment(vertical="top")
    if fill:
        cell.fill = fill
    if fmt:
        cell.number_format = fmt


def new_tender_sheet(wb, lay, name):
    """A sheet with the tender's own column widths and its top rows (title + header)."""
    ws = wb.create_sheet(name)
    src = lay.ws
    for c in range(1, lay.qty + 1):
        d = src.column_dimensions[L(c)]
        ws.column_dimensions[L(c)].width = d.width
        ws.column_dimensions[L(c)].hidden = d.hidden
    for r in range(1, lay.top + 1):
        for c in range(1, lay.qty + 1):
            copy_cell(src.cell(r, c), ws.cell(r, c))
        ws.row_dimensions[r].height = src.row_dimensions[r].height
    for m in src.merged_cells.ranges:
        if m.max_row <= lay.top and m.max_col <= lay.qty:
            ws.merge_cells(str(m))
    ws.sheet_view.zoomScale = 85
    return ws


def put_rows(lay, ws, rows, start=None):
    """Copy tender rows (columns A..Total Qty) to ws below its header. Returns src->dst map."""
    src, dst_of = lay.ws, {}
    d = start or lay.top + 1
    for r in rows:
        for c in range(1, lay.qty + 1):
            copy_cell(src.cell(r, c), ws.cell(d, c))
        ws.row_dimensions[d].height = src.row_dimensions[r].height
        dst_of[r] = d
        d += 1
    for m in src.merged_cells.ranges:
        if m.min_row > lay.top and m.max_col <= lay.qty:
            rr = [dst_of.get(x) for x in range(m.min_row, m.max_row + 1)]
            if all(rr) and rr == list(range(rr[0], rr[0] + len(rr))):
                ws.merge_cells(start_row=rr[0], start_column=m.min_col,
                               end_row=rr[-1], end_column=m.max_col)
    return dst_of


# ── main ─────────────────────────────────────────────────────────────────────
def main(job):
    work = os.path.join(job, "Working")
    cat_path = one(os.path.join(work, "Categorization", "*_CATEGORIZED.xlsx"), "sorted file")
    stem = os.path.basename(cat_path)[: -len("_CATEGORIZED.xlsx")]
    out_path = os.path.join(work, f"{stem} - PRICING WORKBOOK.xlsx")
    if os.path.exists(out_path):
        try:
            open(out_path, "r+b").close()
        except PermissionError:
            sys.exit(f"STOP: the workbook is open in Excel - close it and run again:\n  {out_path}")
    wsj = {}
    if os.path.exists(os.path.join(job, "workspace.json")):
        wsj = json.load(open(os.path.join(job, "workspace.json"), encoding="utf-8"))

    wb = openpyxl.load_workbook(cat_path)
    tender = next(ws for ws in wb.worksheets
                  if any(norm(ws.cell(r, c).value) == "category"
                         for r in range(1, 20) for c in range(1, ws.max_column + 1)))
    lay = Layout(tender)
    values = openpyxl.load_workbook(cat_path, data_only=True)[tender.title]

    # tab overrides for this tender only
    override = {}
    for o in wsj.get("tab_overrides", []):
        for s in o.get("sno", []):
            override[str(s).strip()] = (o["tab"], o.get("why", ""))
    confirmed = {str(x).strip(): o.get("why", "") for o in wsj.get("confirmed", [])
                 for x in o.get("sno", [])}
    reroute = {}
    for o in wsj.get("route_overrides", []):
        for s in o.get("sno", []):
            reroute[str(s).strip()] = (o["route"], o.get("why", ""))

    # pricing steps that have run
    engines = {}
    for tab, (folder, pat) in ENGINES.items():
        p = one(os.path.join(work, folder, pat), f"{tab} pricing file", required=False)
        if p:
            reader = read_cables if tab == "Cables" else read_glands
            res = reader(lay, p)
            engines[tab] = (p, res[0], res[1], res[2] if len(res) > 2 else None)

    # 1. walk the tender: tab, headings, result of every line
    lines, tab_rows, last_seen = {}, {}, {}
    section = lvl1 = None
    lvl2, lvl2_id, item_since_lvl2 = [], 0, False
    for r in range(lay.top + 1, lay.last + 1):
        if lay.is_item(r):
            sno = str(tender.cell(r, lay.sno).value or "").strip()
            cat = tender.cell(r, lay.sort["category"]).value
            sub = tender.cell(r, lay.sort["sub-category"]).value
            tab = tab_for(cat, sub)
            why_tab = ""
            if sno in override:
                tab, why_tab = override[sno]
            route = lay.route(r)
            why_route = ""
            if sno in reroute:
                route, why_route = reroute[sno]
            n_given = values.cell(r, lay.lp).value
            rec = dict(row=r, sno=sno, tab=tab, route=route, price=None, conf=None, why=why_tab,
                       cat=cat, sub=sub)
            eng = engines.get(tab)
            got = eng[2].get(r) if eng else None
            if isinstance(n_given, str) and n_given.strip():
                fii = re.search(r"f\.?\s*i\.?\s*i\b", n_given, re.I)
                rec["result"] = "Free issue" if fii else "Tender note"
                rec["why"] = f"Tender says '{n_given.strip()}' in LP"
            elif why_route and "Price List" not in route:
                rec["result"] = ("Vendor quote" if "Vendor Quotation" in route else
                                 "Calculation" if "Calculation" in route else "Not started")
                rec["why"] = why_route
            elif got and got.get("price"):
                rec.update(price=got["price"], conf=got["conf"], why=got["why"])
                rec["result"] = "Exact" if (got["conf"] or 0) >= 100 else "Check"
                if rec["result"] == "Check" and sno in confirmed:
                    rec["result"] = "Exact"
                    rec["why"] = f"{confirmed[sno]} (was: {got['why']})"
            elif got and got.get("result"):
                rec.update(result=got["result"], why=got["why"])
            elif tab == UNSORTED:
                rec["result"] = "Not started"
                rec["why"] = "No sorting rule matched - pick a category"
            elif eng and "Price List" in route:
                rec["result"] = "No price"
                rec["why"] = (got or {}).get("why") or "pricing step found no price for this line"
            elif "Vendor Quotation" in route and "Price List" not in route:
                rec["result"] = "Vendor quote"
            elif "Calculation" in route and "Price List" not in route:
                rec["result"] = "Calculation"
            else:
                rec["result"] = "Not started"
                if not eng:
                    rec["why"] = rec["why"] or "no pricing step for this category yet"
            lines[r] = rec
            out = tab_rows.setdefault(tab, [])
            seen = last_seen.setdefault(tab, {"sec": None, "l1": None, "l2": None})
            if section and seen["sec"] != section:
                out.append(section)
                seen.update(sec=section, l1=None, l2=None)
            if lvl1 and seen["l1"] != lvl1:
                out.append(lvl1)
                seen.update(l1=lvl1, l2=None)
            if lvl2 and seen["l2"] != lvl2_id:
                out.extend(lvl2)
                seen["l2"] = lvl2_id
            out.append(r)
            rec["heads"] = [x for x in (section, lvl1) if x] + list(lvl2)
            item_since_lvl2 = True
        elif lay.is_total(r):
            section = lvl1 = None
            lvl2, lvl2_id, item_since_lvl2 = [], lvl2_id + 1, False
        elif lay.is_section(r):
            section, lvl1 = r, None
            lvl2, lvl2_id, item_since_lvl2 = [], lvl2_id + 1, False
        elif not any(tender.cell(r, c).value not in (None, "") for c in range(1, lay.qty + 1)):
            continue
        elif str(tender.cell(r, lay.sno).value or "").strip():
            lvl1 = r
            lvl2, lvl2_id, item_since_lvl2 = [], lvl2_id + 1, False
        else:
            if item_since_lvl2:
                lvl2, lvl2_id, item_since_lvl2 = [], lvl2_id + 1, False
            lvl2.append(r)

    tabs = [t for t in TAB_ORDER_FIRST if t in tab_rows] + \
        sorted(t for t in tab_rows if t not in TAB_ORDER_FIRST and t != UNSORTED) + \
        ([UNSORTED] if UNSORTED in tab_rows else [])
    chip = {t: PatternFill("solid", fgColor=CHIP[i % len(CHIP)]) for i, t in enumerate(tabs)}

    def result_fill(res):
        return GREEN if res == "Exact" else RED if res in ("Check", "No price") else None

    # 2. category tabs
    for tab in tabs:
        ws = new_tender_sheet(wb, lay, tab)
        dst = put_rows(lay, ws, tab_rows[tab])
        extra = [("Rate for Final (LP)", 14), ("Result", 11), ("Why / note", 42),
                 ("Route", 18), ("Approved make (tender)", 22)]
        eng = engines.get(tab)
        if eng:
            extra += [(h, 12 if len(h) < 14 else 16) for h in eng[1]]
        extra += [("Category", 18), ("Sub-category", 18), ("Sort confidence", 10)]
        c0 = lay.qty + 1
        for i, (h, w) in enumerate(extra):
            style_head(ws, lay.hdr, lay.top, c0 + i, h, w)
        for r, d in dst.items():
            rec = lines.get(r)
            if not rec:
                for i in range(len(extra)):
                    ws.cell(d, c0 + i).border = BOX
                continue
            fill = result_fill(rec["result"])
            got = eng[2].get(r) if eng else None
            k = c0 + 5
            rate = rec["price"]
            if got and got.get("link") is not None and rec["price"] is not None:
                rate = f"={L(k + got['link'])}{d}"
            body(ws.cell(d, c0), rate, fill, fmt="#,##0.00")
            if rec["price"] is not None:
                rec["final"] = f"='{tab}'!{L(c0)}{d}"
            body(ws.cell(d, c0 + 1), rec["result"], fill, bold=True)
            body(ws.cell(d, c0 + 2), rec["why"] or None)
            body(ws.cell(d, c0 + 3), rec["route"] or None)
            body(ws.cell(d, c0 + 4), approved_text(lay, r) if lay.make else None)
            k = c0 + 5
            if eng:
                src_cols = eng[3]
                for i in range(len(eng[1])):
                    v = got["vals"][i] if got else None
                    if src_cols and isinstance(v, str) and v.startswith("="):
                        def move(m, r=r, d=d, k=k, src_cols=src_cols):
                            c = openpyxl.utils.column_index_from_string(m.group(1))
                            if int(m.group(2)) == r and c in src_cols:
                                return f"{L(k + src_cols.index(c))}{d}"
                            return m.group(0)
                        v = "=" + _REF.sub(move, v[1:])
                    num = isinstance(v, (int, float)) or (isinstance(v, str) and v.startswith("="))
                    body(ws.cell(d, k + i), v, fmt="#,##0.00" if num else None)
                k += len(eng[1])
            body(ws.cell(d, k), rec["cat"])
            body(ws.cell(d, k + 1), rec["sub"])
            body(ws.cell(d, k + 2), tender.cell(r, lay.sort["confidence"]).value)
        ws.freeze_panes = ws.cell(lay.top + 1, lay.desc + 1)
        ws.auto_filter.ref = f"A{lay.hdr}:{L(c0 + len(extra) - 1)}{lay.top + max(1, len(dst))}"

    # 2b. Vendor Quotes: every line waiting for a vendor price, grouped by tab, with its
    # headings so a vendor can read it. The team types the quoted rate here; Final picks it up.
    vq = [rec for rec in lines.values() if rec["result"] == "Vendor quote"]
    if vq:
        ws = new_tender_sheet(wb, lay, "Vendor Quotes")
        extra = [("Quoted rate (LP) - team", 15), ("Vendor - team", 20),
                 ("Quote ref / date - team", 18), ("Approved make (tender)", 24),
                 ("Tab", 16), ("Why vendor quote", 44)]
        c0 = lay.qty + 1
        for i, (h, w) in enumerate(extra):
            style_head(ws, lay.hdr, lay.top, c0 + i, h, w)
        d = lay.top + 1
        for tab in tabs:
            group = sorted((x for x in vq if x["tab"] == tab), key=lambda x: x["row"])
            if not group:
                continue
            for c in range(1, c0 + len(extra)):
                ws.cell(d, c).fill = SUBHEAD
                ws.cell(d, c).border = BOX
            ws.cell(d, lay.desc, f"{tab.upper()}  -  {len(group)} line(s) for vendor quote").font = BOLD
            ws.cell(d, lay.desc).hyperlink = f"#'{tab}'!A1"
            d += 1
            rows, done = [], set()
            for rec in group:
                rows += [h for h in rec["heads"] if h not in done]
                done.update(rec["heads"])
                rows.append(rec["row"])
            dst = put_rows(lay, ws, rows, start=d)
            for r, dd in dst.items():
                rec = lines.get(r)
                for i in range(len(extra)):
                    ws.cell(dd, c0 + i).border = BOX
                if not rec:
                    continue
                body(ws.cell(dd, c0), None, fmt="#,##0.00")
                ws.cell(dd, c0).fill = PatternFill("solid", fgColor="FFFBE6")
                body(ws.cell(dd, c0 + 3), approved_text(lay, r) if lay.make else None)
                body(ws.cell(dd, c0 + 4), rec["tab"])
                body(ws.cell(dd, c0 + 5), rec["why"] or f"Route: {rec['route']}")
                rec["final"] = f"='Vendor Quotes'!{L(c0)}{dd}"
            d = max(dst.values()) + 2
        ws.freeze_panes = ws.cell(lay.top + 1, lay.desc + 1)
        ws.auto_filter.ref = f"A{lay.hdr}:{L(c0 + len(extra) - 1)}{d}"

    # 3. categorization tab: the whole tender + its sort, designed
    cz = new_tender_sheet(wb, lay, "Categorization")
    rows = list(range(lay.top + 1, lay.last + 1))
    dst = put_rows(lay, cz, rows)
    heads = [("Approved make (tender)", 22), ("Tab", 16), ("Category", 20), ("Sub-category", 20),
             ("Route", 20), ("Sort confidence", 10), ("Sort remarks", 40), ("Pricing result", 12)]
    c0 = lay.qty + 1
    for i, (h, w) in enumerate(heads):
        style_head(cz, lay.hdr, lay.top, c0 + i, h, w)
    for r, d in dst.items():
        rec = lines.get(r)
        if not rec:
            continue
        conf = tender.cell(r, lay.sort["confidence"]).value
        weak = rec["tab"] == UNSORTED or (pct(conf) is not None and pct(conf) < 90) or \
            str(conf).upper() == "REVIEW"
        body(cz.cell(d, c0), tender.cell(r, lay.make).value if lay.make else None)
        body(cz.cell(d, c0 + 1), rec["tab"], chip[rec["tab"]], bold=True)
        body(cz.cell(d, c0 + 2), rec["cat"], chip[rec["tab"]])
        body(cz.cell(d, c0 + 3), rec["sub"], chip[rec["tab"]])
        body(cz.cell(d, c0 + 4), rec["route"] or None)
        body(cz.cell(d, c0 + 5), conf, RED if weak else None)
        body(cz.cell(d, c0 + 6), tender.cell(r, lay.sort["remarks"]).value)
        body(cz.cell(d, c0 + 7), rec["result"], result_fill(rec["result"]), bold=True)
        cz.cell(d, c0 + 1).hyperlink = f"#'{rec['tab']}'!A1"
    cz.freeze_panes = cz.cell(lay.top + 1, lay.desc + 1)
    cz.auto_filter.ref = f"A{lay.hdr}:{L(c0 + len(heads) - 1)}{lay.top + len(rows)}"

    # 4. Final (user layout, 2026-12-17):
    #      A..Total Qty | Supply Rate, Supply Amount | Installation Rate, Installation Amount
    #      | (gap) | LP, Disc, Net Rate, Amount, Margin, Net Rate, Amount
    #    Supply Rate = the net rate after discount + margin, rounded to the rupee - the
    #    tender's own "Sell Rate" (=ROUND(S,0)) column; Supply Amount = rate x qty.
    #    Installation is left blank. Built by MAPPING the tender's own columns, so its own
    #    formulas, subtotals and grand totals keep working.
    src = tender
    amt = lay.amount
    hdr_row = {c: norm(src.cell(lay.hdr, c).value) for c in range(1, lay.cat_col)}
    groups = sorted(c for c, v in hdr_row.items() if v and c >= lay.lp)
    inst = next((c for c in groups if "install" in hdr_row[c]), None)
    inst_end = (next((c for c in groups if c > inst), lay.cat_col) - 1) if inst else None
    sell_rate, sell_amt = (lay.supply_end - 1, lay.supply_end) if lay.supply_end >= amt + 2 \
        else (None, None)
    N0 = lay.qty + 1
    colmap = {c: c for c in range(1, lay.qty + 1)}
    if sell_rate:
        colmap[sell_rate], colmap[sell_amt] = N0, N0 + 1
    if inst:
        colmap[inst_end - 1], colmap[inst_end] = N0 + 2, N0 + 3
    work0 = N0 + 5                                   # one empty column as a gap
    for i in range(amt - lay.lp + 1):
        colmap[lay.lp + i] = work0 + i
    wl = {k: work0 + (k - lay.lp) for k in range(lay.lp, amt + 1)}
    rate_c, amt_c, irate_c, iamt_c = N0, N0 + 1, N0 + 2, N0 + 3
    ci = openpyxl.utils.column_index_from_string

    def move(f):
        bad = []

        def one_ref(m):
            c = ci(m.group(2))
            if c not in colmap:
                bad.append(c)
                return m.group(0)
            return f"{m.group(1)}{L(colmap[c])}{m.group(3)}{m.group(4)}"
        out = re.sub(r"(?<![A-Za-z_'!])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\d(])", one_ref, f)
        return None if bad else out

    fin = wb.create_sheet("Final")
    for r in range(1, src.max_row + 1):
        for c, d in colmap.items():
            sc, dc = src.cell(r, c), fin.cell(r, d)
            if sc.has_style:
                dc._style = copy.copy(sc._style)
            v = sc.value
            dc.value = move(v) if isinstance(v, str) and v.startswith("=") else v
        if src.row_dimensions[r].height:
            fin.row_dimensions[r].height = src.row_dimensions[r].height
    for c, d in colmap.items():
        sd = src.column_dimensions[L(c)]
        fin.column_dimensions[L(d)].width = sd.width
        fin.column_dimensions[L(d)].hidden = sd.hidden
    fin.column_dimensions[L(work0 - 1)].width = 3
    for m in src.merged_cells.ranges:
        if m.max_col <= lay.qty:
            fin.merge_cells(str(m))
    # headers of the four final columns, styled like the tender's own "Supply" heading
    hs, ss = src.cell(lay.hdr, lay.lp), src.cell(lay.top, lay.lp)
    for c0, title in ((rate_c, "Supply"), (irate_c, "Installation"), (work0, "Supply working")):
        span = 7 if c0 == work0 else 2
        for c in range(c0, c0 + span):
            fin.cell(lay.hdr, c)._style = copy.copy(hs._style)
        fin.cell(lay.hdr, c0).value = title
        fin.cell(lay.hdr, c0).alignment = CENTER
        fin.merge_cells(start_row=lay.hdr, start_column=c0, end_row=lay.hdr,
                        end_column=c0 + span - 1)
    for c, t in ((rate_c, "Rate"), (amt_c, "Amount"), (irate_c, "Rate"), (iamt_c, "Amount")):
        fin.cell(lay.top, c)._style = copy.copy(ss._style)
        fin.cell(lay.top, c).value = t
        fin.cell(lay.top, c).alignment = CENTER
        if fin.column_dimensions[L(c)].width in (None, 0):
            fin.column_dimensions[L(c)].width = 15
    # installation is left blank on every line (user); its subtotals stay, so it can be filled
    for r in lines:
        fin.cell(r, irate_c).value = None
        fin.cell(r, iamt_c).value = None
    # the sheet's own formulas, learnt from its item rows, for priced lines where the tender
    # left them out - otherwise a price would not reach the totals
    def shape(f, r):
        return re.sub(r"(?<![A-Z$])(\$?[A-Z]{1,3})" + str(r) + r"(?!\d)", r"\1{r}", f)
    learn = [rate_c, amt_c] + [wl[k] for k in range(lay.lp + 1, amt + 1)]
    pattern = {}
    for c in learn:
        seen = {}
        for r in lines:
            v = fin.cell(r, c).value
            if isinstance(v, str) and v.startswith("="):
                k = shape(v, r)
                seen[k] = seen.get(k, 0) + 1
        if seen:
            pattern[c] = max(seen, key=seen.get)
    if rate_c not in pattern:                        # tender has no sell-rate column of its own
        pattern[rate_c] = f"=ROUND({L(wl[amt - 1])}{{r}},0)"
        pattern[amt_c] = f"={L(rate_c)}{{r}}*{L(lay.qty)}{{r}}"
    qty_ref = re.compile(r"(?<![A-Z$])\$?" + L(lay.qty) + r"\{r\}")
    for r, rec in lines.items():
        if rec.get("final"):
            q = values.cell(r, lay.qty).value
            for c, f in pattern.items():
                if fin.cell(r, c).value not in (None, ""):
                    continue
                if not isinstance(q, (int, float)) and qty_ref.search(f):
                    continue                    # "RO" (rate only) / "-": no amount, as the tender
                fin.cell(r, c).value = f.replace("{r}", str(r))
    lp_c = wl[lay.lp]
    for r, rec in lines.items():
        fill = result_fill(rec["result"])
        if rec.get("final") and not isinstance(values.cell(r, lay.lp).value, str):
            fin.cell(r, lp_c).value = rec["final"]
        if fill:
            for c in [rate_c, amt_c] + list(range(lp_c, wl[amt] + 1)):
                fin.cell(r, c).fill = fill
            fin.cell(r, lp_c).comment = Comment(
                f"{rec['result']}: {rec['why'] or ''}".strip()[:300], "Pricing")
    fin.auto_filter.ref = f"A{lay.hdr}:{L(wl[amt])}{lay.last}"
    fin.sheet_view.zoomScale = 85
    fin.freeze_panes = fin.cell(lay.top + 1, lay.desc + 1)

    # 5. the tender's Summary sheet now reads Final (same rows, mapped columns)
    for s in wb.worksheets:
        if s in (fin, cz, src) or s.title in tabs or s.title == "Categorization Summary":
            continue
        for row in s.iter_rows():
            for cell in row:
                v = cell.value
                if isinstance(v, str) and re.search(r"'?Table 1'?!", v):
                    def fix(m):
                        c = ci(m.group(1))
                        return f"'Final'!{L(colmap[c])}{m.group(2)}" if c in colmap else "#GONE#"
                    nv = re.sub(r"'?Table 1'?!\$?([A-Z]{1,3})\$?(\d+)", fix, v)
                    cell.value = None if "#GONE#" in nv else nv
    if "Categorization Summary" in wb.sheetnames:
        del wb["Categorization Summary"]
    wb.remove(src)

    # 6. Status
    st = wb.create_sheet("Status", 0)
    st.sheet_view.showGridLines = False
    st.column_dimensions["A"].width = 26
    for c in range(2, 12):
        st.column_dimensions[L(c)].width = 13
    st["A1"] = "PRICING STATUS"
    st["A1"].font = Font(name="Calibri", size=18, bold=True, color="1F3864")
    title = [str(tender.cell(r, lay.desc).value or "").strip() for r in range(1, lay.hdr)]
    st["A2"] = "   |   ".join(t for t in title if t)
    st["A2"].font = Font(name="Calibri", size=10, color="595959")
    st["A3"] = f"Updated {datetime.datetime.now():%d-%m-%Y %H:%M}   |   lines in tender: {len(lines)}"
    st["A3"].font = Font(name="Calibri", size=10, color="595959")
    cols = ["Tab", "Lines", "Exact", "Check", "No price", "Vendor quote", "Calculation",
            "Not started", "Free issue / note", "Done %", "State"]
    for i, h in enumerate(cols):
        style_head(st, 5, 5, i + 1, h)
    st.row_dimensions[5].height = 30
    r = 6
    tot = {k: 0 for k in RESULTS}
    for tab in tabs:
        cnt = {k: 0 for k in RESULTS}
        for rec in lines.values():
            if rec["tab"] == tab:
                cnt[rec["result"]] += 1
        n = sum(cnt.values())
        done = cnt["Exact"] + cnt["Check"] + (cnt["Free issue"] + cnt["Tender note"])
        state = ("Done" if done == n else "Priced - lines to check" if tab in engines and
                 cnt["No price"] + cnt["Check"] else "Priced" if tab in engines else
                 "Not started" if tab != UNSORTED else "Needs a category")
        row = [tab, n, cnt["Exact"], cnt["Check"], cnt["No price"], cnt["Vendor quote"],
               cnt["Calculation"], cnt["Not started"], (cnt["Free issue"] + cnt["Tender note"]), done / n if n else 0, state]
        for i, v in enumerate(row):
            c = st.cell(r, i + 1, v)
            body(c, fill=(GREEN if i == 2 and v else RED if i in (3, 4) and v else None),
                 bold=i == 0, wrap=False)
            if i == 9:
                c.number_format = "0%"
            if i == 0:
                c.hyperlink = f"#'{tab}'!A1"
                c.font = Font(name="Calibri", size=10, bold=True, color="1F3864", underline="single")
        for k in RESULTS:
            tot[k] += cnt[k]
        r += 1
    n = sum(tot.values())
    done = tot["Exact"] + tot["Check"] + (tot["Free issue"] + tot["Tender note"])
    row = ["TOTAL", n, tot["Exact"], tot["Check"], tot["No price"], tot["Vendor quote"],
           tot["Calculation"], tot["Not started"], (tot["Free issue"] + tot["Tender note"]), done / n if n else 0, ""]
    for i, v in enumerate(row):
        c = st.cell(r, i + 1, v)
        body(c, fill=SUBHEAD, bold=True, wrap=False)
        if i == 9:
            c.number_format = "0%"
    r += 1
    if vq:
        c = st.cell(r, 1, f"Vendor Quotes tab: {len(vq)} line(s) waiting for a vendor price - "
                          f"type the quoted rate there and Final picks it up")
        c.hyperlink = "#'Vendor Quotes'!A1"
        c.font = Font(name="Calibri", size=10, bold=True, color="1F3864", underline="single")
    r += 2
    legend = [
        (GREEN, "Exact", "Priced from a price list, exact match - good to go"),
        (RED, "Check", "Priced, but a rough match - team to cross-check"),
        (RED, "No price", "Should come from a price list, but none was found"),
        (None, "Vendor quote", "Waits for a vendor quotation - no auto price"),
        (None, "Calculation", "Priced by calculation (step not built for this tab yet)"),
        (None, "Not started", "No pricing step for this category yet"),
        (None, "Free issue", "The tender marks it F.I.I. (free issue by the client)"),
        (None, "Tender note", "The tender writes its own text in LP (e.g. 'to be indicated in erection')"),
    ]
    st.cell(r, 1, "What the words mean").font = BOLD
    for fill, k, txt in legend:
        r += 1
        body(st.cell(r, 1), k, fill, bold=True, wrap=False)
        st.cell(r, 2, txt).font = BODY_FONT
    r += 2
    st.cell(r, 1, "Discount and margin are left empty for the team. Final = tender columns + "
                  "supply columns, filled from the tabs.").font = Font(name="Calibri", size=9,
                                                                       italic=True, color="595959")
    r += 1
    used = [os.path.relpath(cat_path, job)] + [os.path.relpath(e[0], job) for e in engines.values()]
    st.cell(r, 1, "Built from: " + "  |  ".join(used)).font = Font(name="Calibri", size=9,
                                                                    color="7F7F7F")

    # 7. order and save
    order = ["Status", "Final"] + [s.title for s in wb.worksheets
                                   if s.title not in ("Status", "Final", "Categorization")
                                   and s.title not in tabs] + ["Categorization"] + tabs
    wb._sheets = [wb[t] for t in order]
    wb.active = 0
    for s in wb.worksheets:
        s.sheet_view.tabSelected = s.title == "Status"
    wb.save(out_path)

    print("Wrote", out_path)
    print("Tabs:", ", ".join(order))
    for tab in tabs:
        c = {k: sum(1 for x in lines.values() if x["tab"] == tab and x["result"] == k)
             for k in RESULTS}
        print(f"  {tab:24s}", {k: v for k, v in c.items() if v})
    print("  TOTAL lines", len(lines), {k: v for k, v in tot.items() if v})
    return out_path


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
