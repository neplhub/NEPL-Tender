"""learn_ga.py -- extract GA-sheet facts from the reference costing workbooks.

Usage:
    python learn_ga.py "<abs>/Documents/Darshna Shah" "<abs>/panels/_ga"

Walks every costing workbook in the corpus, finds each GA tab, and extracts
the team's own numbers AND the formulas that produced them (the knowledge
lives in the formulas: '=E8*4*60' is a rate rule, '=(2100+1500)*3' is a
run-length rule). Writes panels/_ga/ga-observations.json -- the raw facts
that calibrate_weight.py / aggregation / validate_ga.py / holdout_ga.py all
consume. Extraction is LABEL-ANCHORED, never coordinate-anchored: the GA
template's columns drift per workbook (totals live at X24, W38, Y41, AF118
... depending on the sheet).

Never modifies a workbook. Opens each twice: data_only=False for formulas,
data_only=True for cached values.
"""

import json
import os
import re
import sys

import openpyxl
from openpyxl.utils import get_column_letter, column_index_from_string

import galib as GA

# --------------------------------------------------------------------------
# Corpus walk
# --------------------------------------------------------------------------

SKIP_FILE_RE = re.compile(r"^~\$")  # Excel lock files


def find_workbooks(corpus_dir):
    """Every .xlsx/.xlsm costing workbook under the corpus dir.

    The 'ALL PRISE LIST' folder holds price-list PDFs, not costing books.
    """
    out = []
    for root, dirs, files in os.walk(corpus_dir):
        if "ALL PRISE LIST" in root:
            continue
        for f in files:
            if SKIP_FILE_RE.match(f):
                continue
            if f.lower().endswith((".xlsx", ".xlsm")) and "COSTING" in f.upper() or \
               f.upper().startswith("ALL PANEL REFERENCE"):
                if f.lower().endswith((".xlsx", ".xlsm")):
                    out.append(os.path.join(root, f))
    return sorted(set(out))


def estimator_of(path):
    """JP_COSTING (RAYZON) is a different estimator; profile it separately,
    never blended -- same rule the kit library applies."""
    name = os.path.basename(path).upper()
    if name.startswith("JP_") or name.startswith("JP-"):
        return "JP"
    return "DS"


# --------------------------------------------------------------------------
# Small helpers over the two open copies of a sheet
# --------------------------------------------------------------------------

class Sheet:
    """One GA tab, formulas + cached values, with anchored-merged resolution."""

    def __init__(self, wsf, wsv):
        self.f = wsf
        self.v = wsv
        self.max_row = min(wsf.max_row, 400)
        self.max_col = min(wsf.max_column, 80)

    def formula(self, r, c):
        val = self.f.cell(r, c).value
        return val if isinstance(val, str) and val.startswith("=") else None

    def raw(self, r, c):
        return self.f.cell(r, c).value

    def val(self, r, c):
        return self.v.cell(r, c).value

    def text(self, r, c):
        return GA.norm_text(self.f.cell(r, c).value)

    def resolve(self, ref):
        """Cell-ref resolver for galib.eval_expr, off the cached-value copy."""
        m = re.match(r"^([A-Z]{1,3})(\d+)$", ref)
        if not m:
            return None
        return self.v.cell(int(m.group(2)), column_index_from_string(m.group(1))).value

    def cells(self):
        for row in self.f.iter_rows(min_row=1, max_row=self.max_row,
                                    max_col=self.max_col):
            for c in row:
                if c.value is not None:
                    yield c


def _num(v):
    """Cached value as float, or None."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


def _keep_expr(v):
    """A formula string worth keeping as evidence, else None."""
    return v if isinstance(v, str) and v.startswith("=") else None


# --------------------------------------------------------------------------
# Section extractors
# --------------------------------------------------------------------------

_QTY_REF_RE = re.compile(r"^=\s*(?:(?P<pre>\d+\.?\d*)\s*\*\s*)?(?P<ref>[A-Z]{1,3}\d+)"
                         r"(?:\s*\*\s*(?P<f1>\d+\.?\d*))?(?:\s*\*\s*(?P<f2>\d+\.?\d*))?\s*$")


_UPLIFT_RE = re.compile(r"^=\s*([A-Z]{1,3})(\d+)\s*\*\s*(1\.\d+)\s*$")


def extract_labour(sh, warn):
    """The feeder/labour table.

    The most reliable anchor is not the 'LABOUR' header (VGROWN's tabs have
    none) but the WIRING UPLIFT cell: '=<ref>*1.3' where <ref> is a SUM in
    the SAME column -- that column is the labour column, the SUM is the table
    total, and the table rows sit above it. Layout left of the labour column
    is fixed: qty | device | rating | role at -1 | -2 | -3 | -4.
    """
    lab_col = sum_row = None
    uplift = wiring_cell = wiring_total = None
    for c in sh.cells():
        f = sh.formula(c.row, c.column)
        if not f:
            continue
        m = _UPLIFT_RE.match(f.replace(" ", ""))
        if not m:
            continue
        ref_col = column_index_from_string(m.group(1))
        ref_row = int(m.group(2))
        if ref_col != c.column:
            continue
        sf = sh.formula(ref_row, ref_col)
        if sf and _SUM_RE.match(sf):
            lab_col, sum_row = c.column, ref_row
            uplift = float(m.group(3))
            wiring_cell = c.coordinate
            wiring_total = _num(sh.val(c.row, c.column))
            break

    if lab_col is None:
        # fall back to the LABOUR header (some sheets have no uplift cell)
        for c in sh.cells():
            if sh.text(c.row, c.column) == "LABOUR":
                lab_col = c.column
                break
        if lab_col is None:
            warn("no labour table (neither uplift cell nor LABOUR header)")
            return None
        warn("no wiring uplift (=SUM*1.3) cell found")
        sum_row = sh.max_row

    # honour the team's own SUM range: RAYZON's GA-4.4 keeps a lump at G13
    # OUTSIDE its =SUM(G6:G12) -- that lump is not wiring, whatever it is
    r_lo, r_hi = 2, sum_row - 1
    sf = sh.formula(sum_row, lab_col) if sum_row <= sh.max_row else None
    if sf:
        m = _SUM_RE.match(sf)
        if m:
            r_lo, r_hi = int(m.group(2)), int(m.group(4))

    rows, vacant = [], None
    role = ""
    for r in range(2, sum_row + 3):
        rating_txt = sh.text(r, lab_col - 3)
        if "VACANT" in rating_txt:
            vacant = _num(sh.val(r, lab_col - 1))
            continue
        if not (r_lo <= r <= r_hi):
            continue
        f = sh.formula(r, lab_col)
        # the table's own SUMs and the uplift are not feeder rows
        if f and (_SUM_RE.match(f) or _UPLIFT_RE.match(f.replace(" ", ""))):
            continue
        # role inherits downward, from TEXT cells only (col B holds kVAr
        # formulas on APFC sheets -- a formula is never a role)
        role_raw = sh.raw(r, lab_col - 4)
        if isinstance(role_raw, str) and not role_raw.startswith("="):
            role = GA.norm_text(role_raw) or role
        device = sh.text(r, lab_col - 2)
        qty = _num(sh.val(r, lab_col - 1))
        if f:
            m = _QTY_REF_RE.match(f.replace(" ", ""))
            rate = per_pole = None
            if m:
                factors = [g for g in (m.group("pre"), m.group("f1"), m.group("f2")) if g]
                nums = [float(g) for g in factors]
                if len(nums) == 1:
                    rate = nums[0]
                elif len(nums) == 2:
                    # '=E8*4*60' or '=E7*60*4' -- poles x per-pole in either
                    # order; the pole count is the small factor (<= 6)
                    per_pole = max(nums)
                    rate = nums[0] * nums[1]
            try:
                value = GA.eval_expr(f, sh.resolve)
            except GA.ExprError:
                value = _num(sh.val(r, lab_col))
            rows.append({
                "role": role, "rating": rating_txt,
                "device": device, "qty": qty,
                "formula": f, "rate": rate, "per_pole": per_pole,
                "value": value,
            })
        else:
            # a plain number in the labour column is a lump adder; SHESH
            # labels one 'MISL', GA-C1 leaves it unlabelled -- both count
            lump = _num(sh.raw(r, lab_col))
            if lump and lump > 100 and "TOTAL" not in rating_txt:
                rows.append({"role": role, "rating": rating_txt, "device": device,
                             "qty": None, "formula": None, "rate": None,
                             "per_pole": None, "value": lump, "lump": True})

    if not rows:
        warn("labour table empty")
    return {
        "rows": rows,
        "vacant": vacant,
        "uplift": uplift,
        "wiring_cell": wiring_cell,
        "wiring_total": wiring_total,
    }


_NOTE_ANCHORS = {
    "FAB": "fab", "PAINT": "paint", "CABLE ENTRY": "cable_entry",
    "MOUNTING": "mounting", "BUSBAR": "busbar_material",
}


def extract_notes(sh):
    notes = {}
    for c in sh.cells():
        t = sh.text(c.row, c.column).rstrip(" :")
        for anchor, key in _NOTE_ANCHORS.items():
            if t == anchor and key not in notes:
                for cc in range(c.column + 1, min(c.column + 4, sh.max_col + 1)):
                    v = sh.raw(c.row, cc)
                    if v is not None:
                        notes[key] = str(v).strip()
                        break
    return notes


def extract_hwd(sh, warn):
    """The H | W | D triple: three adjacent header cells, values below."""
    for c in sh.cells():
        r, col = c.row, c.column
        if (sh.text(r, col) == "H" and sh.text(r, col + 1) == "W"
                and sh.text(r, col + 2) == "D"):
            h = _num(sh.val(r + 1, col))
            w = _num(sh.val(r + 1, col + 1))
            d_raw = sh.val(r + 1, col + 2)
            d = _num(d_raw)
            return {"h": h, "w": w, "d": d,
                    "d_text": None if d is not None else (str(d_raw).strip() if d_raw else None),
                    "h_formula": _keep_expr(sh.raw(r + 1, col)),
                    "w_formula": _keep_expr(sh.raw(r + 1, col + 1))}
    warn("no H/W/D block")
    return None


_SUM_RE = re.compile(r"^=\s*SUM\(([A-Z]{1,3})(\d+):([A-Z]{1,3})(\d+)\)\s*$", re.I)


def extract_layout(sh, hwd, warn):
    """Section widths (a SUM over one row = panel W) and stack heights
    (a SUM over one column = panel H). Disambiguated against the H/W/D block
    when present -- big sheets carry shipping-group sub-sums too."""
    width_candidates, height_candidates = [], []
    for c in sh.cells():
        f = sh.formula(c.row, c.column)
        if not f:
            continue
        m = _SUM_RE.match(f)
        if not m:
            continue
        c1, r1, c2, r2 = m.group(1), int(m.group(2)), m.group(3), int(m.group(4))
        i1, i2 = column_index_from_string(c1), column_index_from_string(c2)
        total = _num(sh.val(c.row, c.column))
        if total is None:
            continue
        if r1 == r2 and i2 > i1:  # one row, many columns -> widths
            vals = [_num(sh.val(r1, i)) for i in range(i1, i2 + 1)]
            vals = [v for v in vals if v]
            if vals and all(100 <= v <= 3000 for v in vals):
                width_candidates.append({"cell": c.coordinate, "total": total,
                                         "widths": vals})
        elif i1 == i2 and r2 > r1:  # one column, many rows -> stack heights
            vals = [_num(sh.val(r, i1)) for r in range(r1, r2 + 1)]
            vals = [v for v in vals if v]
            if vals and all(50 <= v <= 1200 for v in vals):
                height_candidates.append({"cell": c.coordinate, "total": total,
                                          "stacks": vals})

    def pick(cands, target, lo, hi):
        if target:
            hit = [c for c in cands if abs(c["total"] - target) < 1]
            if hit:
                return max(hit, key=lambda c: len(c.get("widths", c.get("stacks"))))
        plaus = [c for c in cands if lo <= c["total"] <= hi]
        return max(plaus, key=lambda c: c["total"]) if plaus else None

    widths = pick(width_candidates, hwd and hwd.get("w"), 400, 20000)
    heights = pick(height_candidates, hwd and hwd.get("h"), 1200, 2600)
    if not widths:
        warn("no section-width row found")
    if not heights:
        warn("no stack-height column found")
    return {"widths": widths, "stacks": heights}


def extract_weight(sh, warn):
    """WEIGHT blocks: kg-expr | rate-expr | cost | low | spread, next row
    C-channel lump + high, then the sum. A sheet can carry more than one
    (COLOURTEX GA-SCREW MCC costs two enclosures)."""
    blocks = []
    for c in sh.cells():
        if sh.text(c.row, c.column) != "WEIGHT":
            continue
        r, col = c.row, c.column
        kg = _num(sh.val(r, col + 1))
        rate = _num(sh.val(r, col + 2))
        if kg is None or rate is None:
            continue
        blocks.append({
            "kg": kg, "kg_expr": _keep_expr(sh.raw(r, col + 1)),
            "rate": rate, "rate_expr": _keep_expr(sh.raw(r, col + 2)),
            "cost": _num(sh.val(r, col + 3)),
            "low": _num(sh.val(r, col + 4)),
            "high": _num(sh.val(r + 1, col + 4)),
            "c_channel": _num(sh.val(r + 1, col + 3)),
            "total": _num(sh.val(r + 2, col + 3)),
        })
    if not blocks:
        warn("no WEIGHT block")
    return blocks


_DIV_RE = re.compile(r"^=\s*\(?\s*(\d+\.?\d*)\s*/\s*(\d+\.?\d*)\s*\)?(\s*/\s*2)?\s*$")


_REF_RE = re.compile(r"^\$?([A-Z]{1,3})\$?(\d+)$")
_PROD_RE = re.compile(r"^=\s*\+?\s*(\$?[A-Z]{1,3}\$?\d+)\s*\*\s*(\$?[A-Z]{1,3}\$?\d+)\s*$")


def _refs_of(f):
    m = _PROD_RE.match(f.replace(" ", ""))
    if not m:
        return None
    out = []
    for g in (m.group(1), m.group(2)):
        mm = _REF_RE.match(g.replace("$", ""))
        out.append((int(mm.group(2)), column_index_from_string(mm.group(1))))
    return out


def extract_runs(sh, warn):
    """Busbar runs, found LABEL-FIRST and read by FORMULA CHAIN, never by
    column pitch (the pitch drifts: PDB-GA skips a column mid-row).

    Anatomy per run: a bar-size label ('2 x 80 x 10') marks the chosen row.
    In that row a COST cell multiplies WEIGHT x RATE; the WEIGHT cell
    multiplies PER-MM x LENGTH; the PER-MM cell divides KG/M by 1000. The
    required-mm2 cell ('=A/cd' or '=(A/cd)/2') sits one row up; its '/2'
    marks a NEUTRAL run more reliably than the title text does.
    """
    runs = []
    for c in sh.cells():
        bars = GA.parse_bar_label(c.value) if isinstance(c.value, str) else None
        if not bars:
            continue
        r, col = c.row, c.column
        n, w, t = bars

        # --- follow the chain: cost = weight * rate, in this row
        cost = weight = rate = length = kgpm = None
        length_expr = None
        for cc in range(col + 1, min(col + 10, sh.max_col + 1)):
            f = sh.formula(r, cc)
            if not f:
                continue
            refs = _refs_of(f)
            if not refs or any(rr != r for rr, _ in refs):
                continue
            a, b = refs
            va, vb = _num(sh.val(*a)), _num(sh.val(*b))
            if va is None or vb is None:
                continue
            # one factor is a plausible Rs/kg rate, the other the weight kg
            for (wv, wc), (rv, rc) in ((( va, a), (vb, b)), ((vb, b), (va, a))):
                if 100 <= rv <= 2500 and 0 < wv < 3000:
                    wf = sh.formula(wc[0], wc[1])
                    wrefs = _refs_of(wf) if wf else None
                    if not wrefs:
                        continue
                    cost = _num(sh.val(r, cc))
                    weight, rate = wv, rv
                    # weight = per-mm * length
                    (r1, c1), (r2, c2) = wrefs
                    v1, v2 = _num(sh.val(r1, c1)), _num(sh.val(r2, c2))
                    if v1 is not None and v2 is not None:
                        if v1 < v2:
                            permm, length = v1, v2
                            permm_cell = (r1, c1)
                        else:
                            permm, length = v2, v1
                            permm_cell = (r2, c2)
                        kgpm = permm * 1000.0
                        # the length cell usually copies a base-length
                        # formula from the row above -- keep it as evidence
                        length_expr = _keep_expr(sh.raw(r - 1, permm_cell[1] + 1)) \
                            or _keep_expr(sh.raw(r - 1, c2 if length == v2 else c1))
                    break
            if cost is not None:
                break
        if cost is None or weight is None:
            continue  # a bar-like string that isn't a chosen row

        # material off the kg/m value: (w*t/1000)*2.7 vs *8.93
        material = None
        if kgpm:
            for mat in ("AL", "CU"):
                if abs(kgpm - GA.bar_kg_per_m(w, t, mat)) < 0.15 * kgpm:
                    material = mat

        # required mm2 + current density, one row up, near the label column;
        # a '/2' in the formula marks the NEUTRAL run
        required = cd = req_amps = None
        req_half = False
        for cc in range(max(1, col - 2), col + 4):
            req_f = sh.formula(r - 1, cc)
            if req_f:
                m = _DIV_RE.match(req_f)
                if m:
                    req_amps = float(m.group(1))
                    cd = float(m.group(2))
                    required = _num(sh.val(r - 1, cc))
                    req_half = bool(m.group(3))
                    break

        # title: up to 4 rows up, up to 3 cols left (merged anchors)
        title = None
        for dr in range(0, 5):
            for dc in range(0, 4):
                cand = sh.raw(r - dr, col - dc)
                if isinstance(cand, str):
                    parsed = GA.parse_run_title(cand)
                    if parsed:
                        title = parsed
                        break
            if title:
                break
        if title and req_half and title["conductor"] == "PH":
            # the arithmetic outranks the wandering title search
            title = {**title, "conductor": "N"}

        runs.append({
            "title": title, "bars": [n, w, t], "label": GA.bar_label(n, w, t),
            "material": material, "cd": cd, "required_mm2": required,
            "req_half": req_half, "req_amps": req_amps,
            "chosen_mm2": GA.bar_area(n, w, t),
            "kg_per_m": kgpm, "length_mm": length, "length_expr": length_expr,
            "weight_kg": weight, "rate": rate, "cost": cost,
            "cell": c.coordinate,
        })
    if not runs:
        warn("no busbar runs (may be an MCB-only panel)")
    return runs


_PER_AMP_RE = re.compile(r"^=\s*(\d+)\s*\*\s*(2|2\.5|3)\s*(?:\*\s*(\d+))?\s*$")
_PER_KG_RE = re.compile(r"^=\s*\(?\s*[A-Z]{1,3}\d+(\s*\+\s*[A-Z]{1,3}\d+)*\s*\)?"
                        r"\s*\*\s*(50|60)\s*$")


def extract_bb_labour(sh, runs):
    """BB-labour cells: '=320*2.5' / '=1250*2.5*2' (per-amp joints) and
    '=(V26+V31)*60' / '=AB113*60' (per-kg runs). Plus the SUM total(s).

    Guard against layout scratch: '=550*2' (two 550mm sections) matches the
    per-amp shape, so a per-amp candidate must quote an amps value that some
    busbar run actually carries. 2.5 Rs/A is the house rate; 2 and 3 appear
    only against real run amps.
    """
    run_amps = {r["title"]["amps"] for r in runs if r.get("title") and r["title"].get("amps")}
    items = []
    for c in sh.cells():
        f = sh.formula(c.row, c.column)
        if not f:
            continue
        f2 = f.replace(" ", "")
        m = _PER_AMP_RE.match(f2)
        if m:
            amps, rate = float(m.group(1)), float(m.group(2))
            if amps not in run_amps and not (rate == 2.5 and amps >= 100):
                continue
            items.append({"kind": "per_amp", "amps": amps, "rate": rate,
                          "count": float(m.group(3) or 1),
                          "value": _num(sh.val(c.row, c.column)),
                          "cell": c.coordinate})
            continue
        m = _PER_KG_RE.match(f2)
        if m:
            items.append({"kind": "per_kg", "rate": float(m.group(2)),
                          "value": _num(sh.val(c.row, c.column)),
                          "cell": c.coordinate})

    # totals: the sheet's own SUM cells whose range spans the item cells
    # (a big PCC has TWO -- one per AL block and one per CU block)
    item_coords = {(int(re.sub(r"[A-Z]", "", i["cell"])),
                    column_index_from_string(re.sub(r"\d", "", i["cell"])))
                   for i in items}
    sums = []
    for c in sh.cells():
        f = sh.formula(c.row, c.column)
        if not f:
            continue
        m = _SUM_RE.match(f)
        if not m:
            continue
        c1, r1, c2, r2 = m.group(1), int(m.group(2)), m.group(3), int(m.group(4))
        i1, i2 = column_index_from_string(c1), column_index_from_string(c2)
        if i1 != i2:
            continue
        covered = [ic for ic in item_coords
                   if ic[1] == i1 and r1 <= ic[0] <= r2]
        if covered:
            sums.append({"cell": c.coordinate,
                         "value": _num(sh.val(c.row, c.column)),
                         "covers": len(covered)})
    total = None
    if sums:
        total = {"cells": [s["cell"] for s in sums],
                 "value": sum(s["value"] or 0 for s in sums)}
    elif items:
        total = {"cells": [], "value": sum(i["value"] or 0 for i in items),
                 "reconstructed": True}
    return {"items": items, "total": total, "sum_cells": sums}


_KG_TOTAL_RE = re.compile(r"^=\s*([A-Z]{1,3}\d+)\s*/\s*([A-Z]{1,3}\$?\d+)\s*$")


def extract_totals(sh):
    """Grand totals: kg cells of the form '=<cost sum>/<rate anchor>'."""
    totals = []
    for c in sh.cells():
        f = sh.formula(c.row, c.column)
        if not f:
            continue
        m = _KG_TOTAL_RE.match(f.replace("$", ""))
        if m:
            kg = _num(sh.val(c.row, c.column))
            rate_ref = m.group(2)
            rate = sh.resolve(rate_ref)
            cost_ref = m.group(1)
            cost = sh.resolve(cost_ref)
            if kg is None or rate is None or not isinstance(rate, (int, float)):
                continue
            if not (1 <= kg <= 5000 and 200 <= rate <= 2000):
                continue
            totals.append({
                "kg": kg, "rate": float(rate),
                "material": "AL" if rate < 700 else "CU",
                "cost": _num(cost), "cell": c.coordinate,
                "rate_cell": rate_ref,
                "rate_expr": _keep_expr(
                    sh.raw(int(re.sub(r"[A-Z]", "", rate_ref)),
                           column_index_from_string(re.sub(r"\d", "", rate_ref)))),
            })
    return totals


def extract_links(wbf, ga_name):
    """Which costing cells live-link into this GA tab, and from which tabs."""
    links = []
    needle = f"'{ga_name}'!"
    needle2 = f"{ga_name}!"
    for ws in wbf.worksheets:
        if GA.is_ga_name(ws.title):
            continue
        for row in ws.iter_rows(max_row=min(ws.max_row, 400),
                                max_col=min(ws.max_column, 20)):
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("=") and \
                        (needle in c.value or needle2 in c.value):
                    label = ""
                    for lc in range(2, 4):
                        t = GA.norm_text(ws.cell(c.row, lc).value)
                        if t:
                            label = t
                            break
                    links.append({"tab": ws.title, "cell": c.coordinate,
                                  "row_label": label, "formula": c.value})
    return links


# --------------------------------------------------------------------------
# Aggregation: observations -> the GA rule files
# --------------------------------------------------------------------------
# Everything below folds the raw per-tab facts into the small JSON files
# plan_ga() consumes. RULES ARE OBSERVATION TABLES, not formulas: plan_ga
# looks up precedent (exact -> nearest -> REVIEW), it never extrapolates a
# formula the corpus doesn't contain. JP (RAYZON) observations are stored
# but flagged and excluded from the DS defaults -- different estimator.

_DATE_RE = re.compile(r"(\d{1,2})[.-](\d{1,2})[.-](\d{2,4})")


def workbook_date(name):
    """'..._R1_15.04.2026.xlsx' -> '2026-04-15' (the newest date wins --
    filenames sometimes carry a W.E.F. and a revision date)."""
    best = None
    for m in _DATE_RE.finditer(name):
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        if not (1 <= mo <= 12 and 1 <= d <= 31 and 2015 <= y <= 2100):
            continue
        iso = f"{y:04d}-{mo:02d}-{d:02d}"
        best = max(best, iso) if best else iso
    return best


_RATING_A_RE = re.compile(r"(\d{2,5})\s*A\b")
_KVAR_RE = re.compile(r"(\d{1,3})\s*KVAR")
_POLES_RE = re.compile(r"\b(FP|TP|TPN|DP|SP|SPN)\b")


def _parse_rating(txt):
    t = GA.norm_text(txt)
    amps = _RATING_A_RE.search(t)
    kvar = _KVAR_RE.search(t)
    poles = _POLES_RE.search(t)
    return (int(amps.group(1)) if amps else None,
            int(kvar.group(1)) if kvar else None,
            poles.group(1) if poles else None)


def _tab_class(name):
    """Coarse panel class off the tab name, for depth/omission rules."""
    t = GA.norm_text(name)
    for cls in ("APFC", "PCC", "IMCC", "MCC", "MLDB", "MPDB", "PDB",
                "LIGHTING", "UPSDB", "UTILITY", "ELEC", "SCREW"):
        if cls in t:
            return cls
    return "OTHER"


def aggregate(observations, out_dir, verbose=True):
    labour, uplifts, cd_obs, bar_obs = [], [], [], []
    lengths, weights, bb_rates, omissions = [], [], [], []
    metal_obs, fab_obs, tab_stats = [], [], []

    for e in observations:
        if "error" in e:
            continue
        est = e["estimator"]
        wb = e["workbook"]
        date = workbook_date(wb)
        for t in e.get("tabs", []):
            orphan = any("orphan" in w for w in t["warnings"])
            cls = _tab_class(t.get("costing_tab") or t["ga_tab"])
            src = {"workbook": wb, "tab": t["ga_tab"], "estimator": est,
                   "date": date, "orphan": orphan, "cls": cls}

            # labour rates ------------------------------------------------
            L = t.get("labour")
            if L:
                if L["uplift"]:
                    uplifts.append({**src, "uplift": L["uplift"]})
                for r in L["rows"]:
                    if r.get("lump"):
                        labour.append({**src, "device": "LUMP", "amps": None,
                                       "kvar": None, "poles": None,
                                       "rate": r["value"], "per_pole": None,
                                       "role": r["role"]})
                        continue
                    if r["rate"] is None:
                        continue
                    amps, kvar, poles = _parse_rating(r["rating"])
                    labour.append({**src, "device": r["device"] or "?",
                                   "amps": amps, "kvar": kvar, "poles": poles,
                                   "rate": r["rate"], "per_pole": r["per_pole"],
                                   "role": ("incomer" if "I/C" in r["role"]
                                            or "INCOM" in r["role"]
                                            else "outgoing")})

            # busbar runs ---------------------------------------------------
            hwd = t.get("hwd") or {}
            for r in t["runs"]:
                if r.get("alternate"):
                    continue  # side-by-side rate scenarios never teach rules
                ti = r.get("title")
                if r["cd"] and r.get("material"):
                    cd_obs.append({**src, "material": r["material"],
                                   "cd": r["cd"],
                                   "kind": ti["kind"] if ti else None})
                if ti:
                    bar_obs.append({**src, "kind": ti["kind"],
                                    "conductor": ti["conductor"],
                                    "amps": ti["amps"], "count": ti["count"],
                                    "material": r["material"],
                                    "bars": r["bars"], "label": r["label"],
                                    "required_mm2": r["required_mm2"],
                                    "chosen_mm2": r["chosen_mm2"]})
                    # run-length rule: relate the base length to H / W /
                    # per-feeder allowance
                    if r["length_mm"] and ti["amps"]:
                        n_bars = r["bars"][0]
                        phases = 3 if ti["conductor"] == "PH" else 1
                        base = r["length_mm"] / (n_bars * phases) \
                            if n_bars and phases else None
                        lengths.append({**src, "kind": ti["kind"],
                                        "conductor": ti["conductor"],
                                        "count": ti["count"], "base_mm": base,
                                        "expr": r["length_expr"],
                                        "h": hwd.get("h"), "w": hwd.get("w")})
                if r["rate"] and r["rate"] > 100 and r.get("material"):
                    metal_obs.append({**src, "material": r["material"],
                                      "rate": r["rate"]})

            for kt in t.get("kg_totals", []):
                metal_obs.append({**src, "material": kt["material"],
                                  "rate": kt["rate"],
                                  "rate_expr": kt.get("rate_expr")})

            # weight / fab ------------------------------------------------
            # block_index: a tab can cost TWO enclosures (GA-SCREW MCC); the
            # tab's H/W/D describes the FIRST. Later blocks keep the numbers
            # but must not calibrate the dimension model.
            for bi, w in enumerate(t.get("weight_blocks", [])):
                weights.append({**src, "block_index": bi,
                                "kg": w["kg"], "kg_expr": w["kg_expr"],
                                "rate": w["rate"], "rate_expr": w["rate_expr"],
                                "low": w["low"], "high": w["high"],
                                "c_channel": w["c_channel"],
                                "h": hwd.get("h"), "w_mm": hwd.get("w"),
                                "d": hwd.get("d") or None,
                                "d_text": hwd.get("d_text"),
                                "n_sections": len((t["layout"]["widths"] or {}).get("widths", []))
                                              if t["layout"]["widths"] else None,
                                "stacks": (t["layout"]["stacks"] or {}).get("stacks"),
                                "widths": (t["layout"]["widths"] or {}).get("widths")})
                if w["rate"]:
                    fab_obs.append({**src, "rate": w["rate"],
                                    "rate_expr": w["rate_expr"]})

            # bb labour -----------------------------------------------------
            for i in t["bb_labour"]["items"]:
                bb_rates.append({**src, "kind": i["kind"], "rate": i["rate"]})

            # omissions -----------------------------------------------------
            if not t["runs"]:
                omissions.append({**src, "reason": "no busbar runs"})

            # per-tab summary (vacant ratios, depth stats, incomer band) ----
            inc_amps = [r["title"]["amps"] for r in t["runs"]
                        if r.get("title") and r["title"]["kind"] == "incomer"
                        and r["title"].get("amps")]
            n_outgoing = sum(int(r["qty"] or 0) for r in (L["rows"] if L else [])
                             if r.get("role") == "outgoing" and not r.get("lump"))
            tab_stats.append({**src,
                              "incomer_a": max(inc_amps) if inc_amps else None,
                              "n_outgoing": n_outgoing or None,
                              "vacant": L["vacant"] if L else None,
                              "uplift": L["uplift"] if L else None,
                              "wiring_total": L["wiring_total"] if L else None,
                              "bb_labour_total": (t["bb_labour"]["total"] or {}).get("value"),
                              "h": hwd.get("h"), "w": hwd.get("w"),
                              "d": hwd.get("d"), "d_text": hwd.get("d_text"),
                              "stacks": (t["layout"]["stacks"] or {}).get("stacks"),
                              "widths": (t["layout"]["widths"] or {}).get("widths"),
                              "kg_totals": [{"material": k["material"],
                                             "kg": k["kg"], "rate": k["rate"]}
                                            for k in t.get("kg_totals", [])],
                              "has_runs": bool(t["runs"])})

    def dump(name, obj):
        p = os.path.join(out_dir, name)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=1, ensure_ascii=False)
        if verbose:
            print(f"  wrote {name}")

    dump("labour_rates.json", labour)
    dump("tab_stats.json", tab_stats)
    dump("wiring_uplift.json", uplifts)
    dump("cd_observations.json", cd_obs)
    dump("bar_choices.json", bar_obs)
    dump("run_lengths.json", lengths)
    dump("weight_anchors.json", weights)
    dump("bb_labour_rates.json", bb_rates)
    dump("omissions.json", omissions)

    # metal_rates.json is TEAM-MAINTAINED (dated, append-only, via
    # rates_update.py). learn_ga seeds it once and never overwrites it.
    mr_path = os.path.join(out_dir, "metal_rates.json")
    if not os.path.exists(mr_path):
        # 'ALL PANEL REFERENCE' is an assembled display copy -- its filename
        # date is the copy date, its rates are stale donors. Real jobs only.
        def _job(o):
            return not o["workbook"].upper().startswith("ALL PANEL REFERENCE")
        seeded, seen = [], set()
        for o in sorted(metal_obs, key=lambda x: x["date"] or ""):
            if o["estimator"] == "JP" or not o["date"] or not _job(o):
                continue
            key = (o["material"], o["date"], o["rate"])
            if key in seen:
                continue
            seen.add(key)
            seeded.append({"material": o["material"], "rate": o["rate"],
                           "effective_date": o["date"],
                           "source": f"learned:{o['workbook']}",
                           "superseded": False})
        for o in sorted(fab_obs, key=lambda x: x["date"] or ""):
            if o["estimator"] == "JP" or not o["date"] or not _job(o):
                continue
            key = ("FAB_POWDER", o["date"], o["rate"])
            if key in seen:
                continue
            seen.add(key)
            seeded.append({"material": "FAB_POWDER", "rate": o["rate"],
                           "effective_date": o["date"],
                           "source": f"learned:{o['workbook']}",
                           "superseded": False})
        # supersede: newest date per material wins
        latest = {}
        for row in seeded:
            k = row["material"]
            if k not in latest or row["effective_date"] > latest[k]:
                latest[k] = row["effective_date"]
        for row in seeded:
            row["superseded"] = row["effective_date"] != latest[row["material"]]
        dump("metal_rates.json", seeded)
    elif verbose:
        print("  metal_rates.json exists -- left alone (team-maintained)")


# --------------------------------------------------------------------------
# Per-workbook driver
# --------------------------------------------------------------------------

def learn_workbook(path):
    wbf = openpyxl.load_workbook(path, data_only=False)
    wbv = openpyxl.load_workbook(path, data_only=True)
    names = wbf.sheetnames

    entry = {
        "workbook": os.path.basename(path),
        "path": path,
        "estimator": estimator_of(path),
        "tabs": [],
        "skipped": [],
    }

    for i, name in enumerate(names):
        if not GA.is_ga_name(name):
            continue
        wsf = wbf[name]
        if wsf.sheet_state != "visible":
            entry["skipped"].append({"tab": name, "reason": "hidden sheet"})
            continue

        warnings = []
        warn = warnings.append
        sh = Sheet(wsf, wbv[name])

        links = extract_links(wbf, name)
        costing_tab = None
        if links:
            costing_tab = links[0]["tab"]
        elif i > 0 and GA.has_item_header(wbf[names[i - 1]]):
            costing_tab = names[i - 1]
        else:
            warn("orphan GA tab: no live links and no adjacent costing tab")

        labour = extract_labour(sh, warn)
        hwd = extract_hwd(sh, warn)
        layout = extract_layout(sh, hwd, warn)
        weight = extract_weight(sh, warn)
        runs = extract_runs(sh, warn)
        bb_labour = extract_bb_labour(sh, runs)
        totals = extract_totals(sh)
        notes = extract_notes(sh)

        # AUTISM's GA tabs carry THREE parallel busbar scenarios side by
        # side at different Rs/kg. The primary is the topmost-leftmost
        # group PER MATERIAL (a big PCC legitimately runs AL mains + CU
        # first-joints); runs priced off a different rate anchor for the
        # same material are alternates -- kept for the record, excluded
        # from learning and scoring.
        primary_rate = {}
        for t_ in totals:
            primary_rate.setdefault(t_["material"], t_["rate"])
        for r in runs:
            mat_, rt_ = r.get("material"), r.get("rate")
            if mat_ and rt_ and mat_ in primary_rate and \
                    abs(rt_ - primary_rate[mat_]) > 0.5:
                r["alternate"] = True

        # The costing tab's own links are the authority on WHICH cells are
        # the real totals -- AUTISM's GA tabs carry three parallel busbar
        # rate SCENARIOS side by side, and only one is priced.
        linked_refs = set()
        for l in links:
            for m in re.finditer(r"!\$?([A-Z]{1,3})\$?(\d+)", l["formula"]):
                linked_refs.add(f"{m.group(1)}{m.group(2)}")
        if bb_labour.get("sum_cells") and linked_refs:
            hit = [s for s in bb_labour["sum_cells"] if s["cell"] in linked_refs]
            if hit:
                bb_labour["total"] = {
                    "cells": [s["cell"] for s in hit],
                    "value": sum(s["value"] or 0 for s in hit),
                    "from_links": True,
                }

        # a "GA" tab with none of the template sections is not the calc
        # template (SEPPL-ADANI 2021 is a Hensel enclosure buy-out list)
        if labour is None and not runs and not weight:
            entry["skipped"].append({"tab": name,
                                     "reason": "not the GA calc template"})
            continue

        entry["tabs"].append({
            "ga_tab": name,
            "costing_tab": costing_tab,
            "labour": labour,
            "notes": notes,
            "hwd": hwd,
            "layout": layout,
            "weight_blocks": weight,
            "runs": runs,
            "bb_labour": bb_labour,
            "kg_totals": totals,
            "links": links,
            "warnings": warnings,
        })

    wbf.close()
    wbv.close()
    return entry


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    corpus, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)

    books = find_workbooks(corpus)
    print(f"{len(books)} workbooks")
    observations = []
    for path in books:
        print(f"  reading {os.path.basename(path)} ...")
        try:
            entry = learn_workbook(path)
        except Exception as e:  # a corrupt workbook must not sink the corpus
            print(f"    ERROR: {e}")
            observations.append({"workbook": os.path.basename(path),
                                 "path": path, "error": str(e)})
            continue
        n_tabs = len(entry["tabs"])
        n_warn = sum(len(t["warnings"]) for t in entry["tabs"])
        print(f"    {n_tabs} GA tabs, {len(entry['skipped'])} skipped, "
              f"{n_warn} warnings")
        observations.append(entry)

    out = os.path.join(out_dir, "ga-observations.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(observations, fh, indent=1, ensure_ascii=False)
    print(f"wrote {out}")

    aggregate(observations, out_dir)

    # summary
    total_tabs = sum(len(e.get("tabs", [])) for e in observations)
    total_runs = sum(len(t["runs"]) for e in observations
                     for t in e.get("tabs", []))
    print(f"TOTAL: {total_tabs} GA tabs, {total_runs} busbar runs extracted")


if __name__ == "__main__":
    main()
