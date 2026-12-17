"""Price the cable line items in a tender BOQ against the price master.

Detects cable sheets + sections dynamically (never hardcodes rows), inherits
section-header specs, looks up rates per brand, computes base + FRLS-loaded
rates + a confidence score, flags non-cable items as N/A, writes a priced copy
of the workbook and a markdown report.

Usage:
  python price_tender.py "<boq.xlsx>" "<cable-price-master.xlsx>" "<out_dir>" [--dry-run] [--make-list "<make-list.xlsx>"]

--dry-run prints the detected/classified items and does not write anything.
"""
import sys, os, re, shutil
from datetime import date
import openpyxl
import pricelib as PL

# ----------------------------------------------------------------------- specs
LENGTH_UNITS = {"meter", "meters", "mtr", "mtrs", "m", "rmt", "rm", "rmtr"}

EXCLUSIONS = [  # (regex, reason)  -- first match wins
    (r"\bF\.?O\b|fibre|fiber|optic", "fibre-optic cable - not in cable price lists"),
    (r"earthing|\(green\)|flexible\s+wire", "flexible earthing wire - not in power-cable lists"),
    (r"termination|gland|\blug\b|jointing|\bjoint\b|shroud", "termination/jointing item - not a cable"),
    (r"conduit|cable tray|\btray\b|unistrut|saddle|clamp|sealing|MCT", "tray/conduit/support/sealing item"),
    (r"point wiring|cable wiring|wiring -|\bwiring\b", "wiring works item - not a supply cable"),
    (r"FRLS Wire|building wire", "FRLS building wire - not in power-cable price lists"),
]

# Class-5 fine-stranded flexible cable. Priced since the LDC list was ingested
# (2026-08-07); before that it was an EXCLUSION because no flexible rates
# existed. The wording matters: "flexible CABLE" is this product, while
# "flexible WIRE ... for equipment earthing" stays excluded above - that is an
# earthing conductor the team sources separately, and the exclusion is listed
# first so it still wins.
# "flexible un armoured cable" (2026-12-04 DISTRIBUTION BOQ row 937) puts the
# armour word between the two -- still this product, never XLPE armoured.
FLEXIBLE_RE = re.compile(
    r"flexible\s+(?:(?:un|non)[\s-]*armou?red\s+)?cable|\bflex\.?\s+cable", re.I)
# A section header writes the spec as a comma list, so "flex" and "cable" are
# not adjacent: "1.1KV, HR, PVC, CU, FLEX, FR, CABLE (Y)" (DOC-EL-57 row 338).
# Used on HEADERS only - an item line still needs FLEXIBLE_RE's tighter form.
HEADER_FLEX_RE = re.compile(r"\bflex(?:ible)?\b[^.;]*\bcable\b", re.I)
# "(Scope Includes Termination)" on a cable line means the rate must cover the
# termination too; the line is still a length of cable (DOC-EL-57 row 341,
# 30,630 m). The cable is priced here and the termination by the gland step.
# Wire COMBINATIONS ("wire + earth wire") never reach this: the composite check
# runs first. A single multi-core FR wire is a cable (user, 2026-12-17).
UNEARTHED_RE = re.compile(r"\bun[\s-]*earthed\b|\(\s*UE\s*\)|\d\s*UE\b|\bUE\s+grade\b", re.I)
SCOPE_TERM_RE = re.compile(r"\(\s*scope\s+includes?\s+terminations?\s*\)", re.I)
# The FRLS range is a SEPARATE product at its own price, not a loading on the
# plain one (3C x 2.5 is 302.00 against 298.00 Rs/m).
FRLS_RE = re.compile(r"\bFRLS\b|\bFR-?LSH\b|\bFRLSH\b", re.I)

SPEC_KEYWORDS = re.compile(
    r"kv\b|conductor|copper|alumin|xlpe|\bpvc\b|armour|armor|insulat|frls|lszh|lshf|sheath",
    re.I)
CATEGORY_WORDS = re.compile(
    r"power cable|control cable|lighting cable|power socket|mv cable|lv cable|"
    r"other distribution|earthing", re.I)


def detect_insulation(text):
    t = (text or "").lower()
    if "xlpe" in t:
        return "XLPE"
    if "pvc insulat" in t:
        return "PVC"
    return None


def detect_armour_type(text):
    t = (text or "").lower()
    if "round wire" in t or "round-wire" in t:
        return "round_wire"
    if "strip" in t:
        return "strip"
    return None


def parse_spec(text):
    """Extract any spec fields present in a header or item line."""
    return {
        "voltage_grade": PL.normalize_grade(text),
        "conductor": PL.normalize_conductor(text),
        "insulation": detect_insulation(text),
        "armour": PL.normalize_armour(text),
        "armour_type": detect_armour_type(text),
        "sheath_family": PL.normalize_sheath_family(text),
    }


def grade_class(grade):
    """LT grades (0.6/1.1 kV) are interchangeable for matching; HT must match."""
    if grade in (None, "1.1kV", "0.6kV"):
        return "LT"
    return grade


def classify_product_type(grade, category):
    if grade in ("3.3kV", "6.6kV", "11kV", "22kV", "33kV"):
        return "HT"
    if category and "control" in category.lower():
        return "CONTROL"
    return "LT_POWER"


# ------------------------------------------------------------------- detection
def find_header_row(ws, scan=20):
    """Return (row_idx, {desc,unit,qty col indexes}) or None."""
    for r in range(1, min(scan, ws.max_row) + 1):
        labels = {}
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=r, column=c).value
            if v is None:
                continue
            s = str(v).strip().lower()
            if s.startswith("description"):
                labels["desc"] = c
            elif s == "unit" or s.startswith("unit") or s == "uom" or s.startswith("uom"):
                labels.setdefault("unit", c)
            elif re.fullmatch(r"total\s+(qty\.?|quantity)", s):
                # a multi-area BOQ (PILOT QTY | UTILITY QTY | ... | Total Qty.)
                # -- the total wins over any per-area column (2026-12-04)
                labels["qty"] = c
            elif s.startswith("quantity") or s in ("qty", "qty."):
                labels.setdefault("qty", c)
        if {"desc", "unit", "qty"} <= labels.keys():
            return r, labels
    return None


# Headers an earlier run of OURS wrote. They must be found and excluded BEFORE
# any structural inference: `Cable Pricing Note` is long free text and is the
# best-looking candidate on the sheet for the client's own description column,
# so without this a re-run would price the sheet off its own previous output.
OUR_HEADER_RX = re.compile(
    r"(base rate \(rs\./m\)|loaded rate \(rs\./m\)|confidence|cable pricing note)\s*$", re.I)

_UNIT_TOKENS = {
    "mtr", "mtrs", "m", "meter", "meters", "rmt", "rm", "rmtr", "km",
    "nos", "no", "set", "sets", "each", "kg", "kgs", "sqm", "sq.m", "cum",
    "lot", "ls", "job", "pair", "pairs", "point", "pts", "ltr", "litre", "mm",
}


def _our_columns(ws, scan=25):
    cols = set()
    for r in range(1, min(scan, ws.max_row) + 1):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=r, column=c).value
            if isinstance(v, str) and OUR_HEADER_RX.search(v.strip()):
                cols.add(c)
    return cols


def _is_unit_token(v):
    return str(v).strip().lower().rstrip(".") in {t.rstrip(".") for t in _UNIT_TOKENS}


def _is_texty(v):
    """Real prose - not an item number, not a unit token."""
    if not isinstance(v, str):
        return False
    s = v.strip()
    return len(s) >= 8 and any(ch.isalpha() for ch in s) and not _is_unit_token(s)


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _infer_header(ws):
    """No labelled header row at all -- infer the columns from the shape.

    A cable section pasted out of a larger tender arrives with the header row
    left behind: `Cables-Calculations-Sheet.xlsx` opens straight into
    "3.1 HT CABLES" and then lists 31 perfectly readable cable lines with a
    bare "Mtr" and a quantity. The whole tab was skipped on one line for want
    of the word DESCRIPTION -- a silent zero that reads as *no cables here*.

    Inference is structural (which column holds prose, which holds unit
    tokens, which holds numbers) and it has to clear a bar: prose AND a
    unit-or-quantity column. Below that bar the tab is still skipped --
    guessing a layout prices the wrong cells in silence, which is worse than
    reporting nothing.
    """
    ours = _our_columns(ws)
    width = max((c for r in range(1, ws.max_row + 1)
                 for c in range(1, ws.max_column + 1)
                 if ws.cell(row=r, column=c).value not in (None, "")), default=0)
    if width == 0:
        return None

    def col(c):
        return [ws.cell(row=r, column=c).value for r in range(1, ws.max_row + 1)
                if ws.cell(row=r, column=c).value not in (None, "")]

    def pick(score, exclude, minimum=2):
        best, best_n = None, 0
        for c in range(1, width + 1):
            if c in exclude or c in ours:
                continue
            n = sum(1 for v in col(c) if score(v))
            if n > best_n:
                best, best_n = c, n
        return best if best_n >= minimum else None

    # The unit column first: the most distinctive shape on the sheet. It must
    # be a MAJORITY of its own cells -- a stray "Nos." in a notes column is
    # not a unit column.
    uom = pick(_is_unit_token, exclude=set())
    if uom is not None and sum(1 for v in col(uom) if _is_unit_token(v)) < 0.6 * len(col(uom)):
        uom = None
    desc = pick(_is_texty, exclude={uom})
    if desc is None:
        return None

    qty = _pick_total_col(ws, width, exclude={uom, desc} | ours)
    if qty is None:
        qty = pick(_is_number, exclude={uom, desc})
    if uom is None and qty is None:
        return None

    return {"row": 1, "walk_from": 1, "inferred": True, "last_col": width,
            "desc": desc, "unit": uom, "qty": qty}


def _pick_total_col(ws, width, exclude):
    """The quantity TOTAL column: one that equals the sum of the numeric
    columns to its left.

    A BOQ that splits quantities by building/area totals them in a final
    column, and the total is the quantity to price against. Picking the
    *densest* numeric column instead lands on whichever area happens to be
    busiest -- on this sheet that is `Miss` (26 values) over `Qty.` (24), a
    per-area column masquerading as the total. Summing is the only signal
    that actually distinguishes them, and it is self-verifying: a rate or an
    amount column will not equal the sum of the quantities to its left.

    The workbook is opened WITHOUT `data_only` (so the client's own formulas
    survive the save), which means a total column typically arrives as the
    literal string `=SUM(E3:AM3)` rather than a number. That is not an
    obstacle to reading it -- it is the strongest statement of intent the
    sheet can make -- so a column of SUM formulas is taken as the total
    directly, and the arithmetic check below is the fallback for a total
    that was typed as a value.
    """
    summed = None
    for c in range(1, width + 1):
        if c in exclude:
            continue
        vals = [ws.cell(row=r, column=c).value for r in range(1, ws.max_row + 1)]
        sums = [v for v in vals if isinstance(v, str) and re.match(r"\s*=\s*SUM\(", v, re.I)]
        # Measured against the column's QUANTIFIED cells only. A quantity
        # column carries text markers where the quantity is not yet fixed --
        # this sheet writes `UR` on seven lines - and those say nothing about
        # whether the column is the total. Counted against every non-empty
        # cell instead, 24 SUM formulas against 31 cells falls under the bar
        # and the total loses to a per-area column.
        quantified = [v for v in vals
                      if _is_number(v) or (isinstance(v, str) and v.lstrip().startswith("="))]
        if len(sums) >= 3 and len(sums) >= 0.8 * len(quantified):
            summed = c           # rightmost qualifying column wins
    if summed is not None:
        return summed

    best = None
    for c in range(1, width + 1):
        if c in exclude:
            continue
        hits = tested = 0
        for r in range(1, ws.max_row + 1):
            v = ws.cell(row=r, column=c).value
            if not _is_number(v):
                continue
            left = [ws.cell(row=r, column=x).value for x in range(1, c)
                    if x not in exclude and _is_number(ws.cell(row=r, column=x).value)]
            if not left:
                continue
            tested += 1
            if abs(sum(left) - v) < 0.01:
                hits += 1
        if tested >= 3 and hits >= 0.8 * tested:
            best = c            # rightmost qualifying column wins
    return best


def detect_items(ws):
    """Walk a sheet; return (header_row, last_col, items[])."""
    hdr = find_header_row(ws)
    if hdr:
        hrow, cols = hdr
        # The client's own last column, measured on the header row.
        last_col = max((c for c in range(1, ws.max_column + 1)
                        if ws.cell(row=hrow, column=c).value not in (None, "")),
                       default=ws.max_column)
        walk_from = hrow + 1
    else:
        cols = _infer_header(ws)
        if not cols:
            return None
        # With no header row there is nothing to measure a last column on, so
        # it is measured across ALL rows -- measuring the top row alone would
        # put our block on top of the client's Unit column.
        hrow, last_col, walk_from = cols["row"], cols["last_col"], cols["walk_from"]
    dC, uC, qC = cols["desc"], cols["unit"], cols["qty"]

    current_spec = {}
    current_category = None
    # A section header that names flex cable ("1.1kV, CU, FLEX cable- GREEN
    # YELLOW COLOUR FOR EARTHING", DOC-EL-57 row 342) makes every bare
    # "1CX10 Sq.mm" under it a flexible cable. Checking the item text alone
    # priced 1C 16-150 there as XLPE power cable and left 1C 2.5-10 unpriced.
    header_flex = None          # None, or the header text that said flex
    header_ue = False           # the header asks for the UNEARTHED HT grade
    items = []
    for r in range(walk_from, ws.max_row + 1):
        desc = ws.cell(row=r, column=dC).value
        unit = ws.cell(row=r, column=uC).value if uC else None
        qty = ws.cell(row=r, column=qC).value if qC else None
        if desc is None or str(desc).strip() == "":
            continue
        desc = str(desc).strip()
        has_unit = unit not in (None, "")
        has_qty = qty not in (None, "")

        # header / category rows carry no unit & no qty
        if not has_unit and not has_qty:
            sp = parse_spec(desc)
            if any(sp.values()):              # spec-bearing header -> reset spec
                current_spec = sp
                header_flex = (desc if (FLEXIBLE_RE.search(desc)
                                        or HEADER_FLEX_RE.search(desc)) else None)
                header_ue = bool(UNEARTHED_RE.search(desc))
            if CATEGORY_WORDS.search(desc) and len(desc) < 60:
                current_category = desc
            continue

        # candidate item: must look like a cable (cores x size)
        parsed = PL.parse_description(desc)
        if parsed["cores"] is None or parsed["size_mm2"] is None:
            continue

        item_spec = parse_spec(desc)
        merged = {
            "cores": parsed["cores"], "size_mm2": parsed["size_mm2"],
            "conductor": parsed["conductor"] or item_spec["conductor"] or current_spec.get("conductor"),
            "armour": parsed["armour"] or item_spec["armour"] or current_spec.get("armour"),
            "voltage_grade": item_spec["voltage_grade"] or current_spec.get("voltage_grade"),
            "insulation": item_spec["insulation"] or current_spec.get("insulation"),
            "armour_type": item_spec["armour_type"] or current_spec.get("armour_type"),
            "sheath_family": item_spec["sheath_family"] or current_spec.get("sheath_family"),
            "composite": parsed["composite"],
        }
        merged["product_type"] = classify_product_type(merged["voltage_grade"], current_category)

        # A flexible cable takes NOTHING from the section header. This BOQ's
        # section reads "XLPE insulated ... armoured cables", and inheriting
        # either field priced 1C x 185 flexible against 1C x 185 XLPE ARMOURED
        # at Rs 9,595 - a confident wrong answer. Class-5 flexible is
        # PVC-insulated and is never armoured, so both are asserted, not
        # inherited.
        flex_text = desc if FLEXIBLE_RE.search(desc) else header_flex
        if flex_text:
            merged["product_type"] = ("FLEXIBLE_FRLS" if FRLS_RE.search(flex_text)
                                      else "FLEXIBLE")
            merged["armour"] = "unarmoured"
            merged["armour_type"] = "NA"
            merged["insulation"] = "PVC"
            merged["voltage_grade"] = "1.1kV"

        item = {"row": r, "desc": desc, "unit": unit, "qty": qty,
                "category": current_category, "norm": merged,
                "status": None, "reason": "", "prices": {},
                "unearthed": header_ue or bool(UNEARTHED_RE.search(desc))}
        _classify_status(item)
        items.append(item)
    return hrow, last_col, items


def _classify_status(item):
    desc = item["desc"]
    if item["norm"]["composite"]:
        item["status"], item["reason"] = "na", "composite/building wire - not a standard power cable"
        return
    desc = SCOPE_TERM_RE.sub("", desc)
    for rx, reason in EXCLUSIONS:
        if re.search(rx, desc, re.I):
            item["status"], item["reason"] = "na", reason
            return
    # `Mtr.` and `Mtr` are the same unit. The abbreviating full stop is written
    # inconsistently within a single sheet (this one writes `Mtr.` on its HT
    # line and `Mtr` on all 30 LT lines), and unstripped it refused 750 m of
    # 11kV 300 sq.mm as "not a per-length supply item" -- a punctuation mark
    # reading as a scope decision.
    u = str(item["unit"]).strip().lower().rstrip(".")
    if u not in LENGTH_UNITS:
        item["status"], item["reason"] = "na", f"not a per-length supply item (unit={item['unit']})"
        return
    item["status"] = "price"


# --------------------------------------------------------------------- lookup
def _today():
    return date.today().isoformat()


def _scope_ok(cores, scope):
    if scope in (None, "", "ALL"):
        return True
    s = str(scope)
    if "-" in s:
        a, b = s.split("-")
        return float(a) <= float(cores) <= float(b)
    return float(cores) == float(s)


FR_LS_FAMILIES = {"FRLS", "FR-LSH", "FRLS-ZH", "FR"}


def _family_match(item_fam, rule_fam):
    """Return penalty (0 good, 10 interpreted) or None if incompatible."""
    if item_fam == rule_fam:
        return 0
    if item_fam in FR_LS_FAMILIES and rule_fam in ("FRLS", "FR-LSH"):
        return 10
    if item_fam in ("LSZH", "FRLS-ZH") and rule_fam == "LSZH":
        return 0
    return None


def pick_loading(rules, brand, pt, conductor, size, cores, item_fam):
    cands = []
    for r in rules:
        if str(r.get("superseded")) == "True":
            continue
        if r.get("brand") != brand:
            continue
        if r.get("product_type") not in (pt, "ALL"):
            continue
        if r.get("conductor") not in (conductor, "ALL", None, ""):
            continue
        try:
            if not (float(r.get("size_min_mm2")) <= float(size) <= float(r.get("size_max_mm2"))):
                continue
        except (TypeError, ValueError):
            pass
        if not _scope_ok(cores, r.get("cores_scope")):
            continue
        if item_fam:
            pen = _family_match(item_fam, r.get("sheath_family"))
            if pen is None:
                continue
        else:
            pen = 0
        width = 9999
        try:
            width = float(r.get("size_max_mm2")) - float(r.get("size_min_mm2"))
        except (TypeError, ValueError):
            pass
        cands.append((pen, width, r))
    if not cands:
        return None, None
    cands.sort(key=lambda x: (x[0], x[1]))
    pen, _, rule = cands[0]
    return rule, pen


def lookup(item, rates, rules, brand, today):
    n = item["norm"]
    gc = grade_class(n["voltage_grade"])
    # rate-match product types in priority order. The two tables partition the
    # size range, so the fallback is symmetric: control cables >=4mm2 are listed
    # under power, and 1.5/2.5mm2 multi-core exists ONLY under control.
    if n["product_type"] == "CONTROL":
        pt_order = ["CONTROL", "LT_POWER"]
    elif n["product_type"] == "LT_POWER":
        pt_order = ["LT_POWER", "CONTROL"]
    elif n["product_type"] == "FLEXIBLE_FRLS":
        # The FRLS range is tabulated to 35 sq.mm multicore (50/70 to 4 core,
        # 95+ single core only), while the plain range runs the full spread.
        # Where FRLS stops, the list prices the plain range at the SAME figure
        # for every size the two share above 50 sq.mm - so the fallback is a
        # real answer, but it is a substitution and is flagged as one.
        pt_order = ["FLEXIBLE_FRLS", "FLEXIBLE"]
    else:
        pt_order = [n["product_type"]]

    best = None
    matched_pt = None
    for pt in pt_order:
        matches = []
        for r in rates:
            if r.get("brand") != brand or str(r.get("superseded")) == "True":
                continue
            if r.get("product_type") != pt:
                continue
            if n["conductor"] and r.get("conductor") != n["conductor"]:
                continue
            if n["armour"] and r.get("armour") != n["armour"]:
                continue
            if n["insulation"] and r.get("insulation") not in (n["insulation"], None, ""):
                continue
            if PL.norm_num(r.get("cores")) != PL.norm_num(n["cores"]):
                continue
            if PL.norm_num(r.get("size_mm2")) != PL.norm_num(n["size_mm2"]):
                continue
            if grade_class(r.get("voltage_grade")) != gc:
                continue
            if str(r.get("effective_date") or "") > today:
                continue
            matches.append(r)
        if matches:
            best = max(matches, key=lambda r: str(r.get("effective_date") or ""))
            matched_pt = pt
            break
    if best is None:
        return None
    base = float(best["base_rate"])

    # A cable the BOQ did not call "control" but whose size exists only in the
    # control table IS a control cable - the table it is listed in settles the
    # product class, and the loading + confidence must follow it.
    eff_pt = n["product_type"]
    reclassified = (n["product_type"] == "LT_POWER" and matched_pt == "CONTROL")
    if reclassified:
        eff_pt = "CONTROL"

    # Flexible: the sheath IS the product, so no loading is added and the
    # loaded column repeats the base rate rather than going blank. Saying
    # "no loading rule" here would read as a gap in the book when the figure
    # is in fact complete.
    if eff_pt in ("FLEXIBLE", "FLEXIBLE_FRLS"):
        substituted = (n["product_type"] == "FLEXIBLE_FRLS"
                       and matched_pt == "FLEXIBLE")
        note = ("FRLS flexible - the sheath is priced into the base rate, "
                "no loading added")
        if eff_pt == "FLEXIBLE" and not substituted:
            note = "plain flexible - base rate as printed, no loading applies"
        if substituted:
            note = ("SUBST: FRLS range stops before this size; priced from the "
                    "PLAIN flexible range at the same printed figure")
        return {"base": round(base), "loaded": round(base),
                "conf": 90 if substituted else 100, "note": note,
                "ref": best.get("source_ref"), "eff": best.get("effective_date")}

    rule, pen = pick_loading(rules, brand, eff_pt, n["conductor"],
                             n["size_mm2"], n["cores"], n["sheath_family"])
    if rule is not None:
        loaded = round(base * (1 + float(rule["loading_value"]) / 100.0))
        load_note = f"+{rule['loading_value']}% {rule['sheath_family']} ({n['sheath_family'] or 'base'})"
    else:
        # No loading rule for this conductor/type/size. The loaded rate is NOT
        # the base rate -- it is unknown, and printing the base in a column
        # headed "Loaded Rate" reads as *the loading is included* on a figure
        # that is understated. Left blank and stated, the same way an unpriced
        # gland leaves its Net blank rather than showing zero.
        loaded = None
        load_note = (f"NO loading rule for {n['conductor'] or '?'} {eff_pt} "
                     f"{n['sheath_family'] or ''} - base rate only, loading NOT applied")

    if reclassified:
        load_note += "; size listed only in the control table - priced as control cable"

    # confidence: base-match certainty (mirrors the agreed manual rubric)
    # RULES (user, 2026-12-17, all tenders):
    #  * HT cable is priced at the EARTHED grade (e.g. 6.6UE/11E for 11kV) and that
    #    is exact, unless the tender asks for the UNEARTHED grade - then it is checked.
    #  * 2.5 / 1.5 sq mm Cu multi-core that exists only in the control table is
    #    priced as control cable, and that is exact.
    if eff_pt == "HT":
        if item.get("unearthed"):
            conf = 60
            load_note += "; tender asks for UNEARTHED grade - priced at earthed grade, check"
        else:
            conf = 100
            load_note += "; earthed grade"
    elif reclassified:
        conf = 100
    elif eff_pt == "CONTROL":
        conf = 90   # 0.6kV<->1.1kV class + LSHF loading interpretation
    else:
        conf = 100  # exact LT power match
    return {"base": round(base), "loaded": loaded, "conf": conf,
            "note": load_note, "ref": best.get("source_ref"),
            "eff": best.get("effective_date")}


# ---------------------------------------------------------------------- output
def price_workbook(boq, master, out_dir, make_list=None, dry_run=False):
    rates = PL.read_sheet(master, "rates")
    rules = PL.read_sheet(master, "loading_rules")
    brands_sheet = PL.read_sheet(master, "brands")
    brands = [b["canonical_name"] for b in brands_sheet
              if str(b.get("has_price_list")) == "True"]
    today = _today()

    wb = openpyxl.load_workbook(boq)
    summary = {"sheets": [], "priced": 0, "na": 0, "by_brand": {b: {"priced": 0, "na": 0} for b in brands}}
    all_items = []

    for ws in wb.worksheets:
        det = detect_items(ws)
        if not det:
            continue
        hrow, last_col, items = det
        if not items:
            continue
        summary["sheets"].append((ws.title, len(items)))

        # do lookups
        for it in items:
            if it["status"] == "price":
                for b in brands:
                    res = lookup(it, rates, rules, b, today)
                    it["prices"][b] = res
                if all(it["prices"].get(b) is None for b in brands):
                    it["status"] = "na"
                    it["reason"] = "no matching rate in any ingested price list"
            all_items.append((ws.title, it))

        if dry_run:
            continue

        # write columns: 3 per brand + 1 shared note, after last_col
        col = last_col + 1
        brand_cols = {}
        for b in brands:
            prefix = next((x["column_prefix"] for x in brands_sheet if x["canonical_name"] == b), b)
            for label in ("Base Rate (Rs./m)", "Loaded Rate (Rs./m)", "Confidence"):
                ws.cell(row=hrow, column=col, value=f"{prefix} {label}")
                ws.cell(row=hrow, column=col).font = openpyxl.styles.Font(bold=True)
                ws.cell(row=hrow, column=col).alignment = openpyxl.styles.Alignment(wrap_text=True, horizontal="center")
                ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 15
                col += 1
            brand_cols[b] = col - 3
        note_col = col
        ws.cell(row=hrow, column=note_col, value="Cable Pricing Note")
        ws.cell(row=hrow, column=note_col).font = openpyxl.styles.Font(bold=True)
        ws.column_dimensions[openpyxl.utils.get_column_letter(note_col)].width = 40

        for it in items:
            note = it["reason"]
            for b in brands:
                bc = brand_cols[b]
                res = it["prices"].get(b) if it["status"] == "price" else None
                if res:
                    ws.cell(row=it["row"], column=bc, value=res["base"]).number_format = "#,##0"
                    if res["loaded"] is not None:
                        ws.cell(row=it["row"], column=bc + 1, value=res["loaded"]).number_format = "#,##0"
                    ws.cell(row=it["row"], column=bc + 2, value=f"{res['conf']}%").alignment = openpyxl.styles.Alignment(horizontal="center")
                    summary["by_brand"][b]["priced"] += 1
                    # Always surfaced. Suppressing the no-rule case made an
                    # unloaded rate indistinguishable from a loaded one.
                    if res["note"]:
                        note = note or f"loaded {res['note']}"
                else:
                    ws.cell(row=it["row"], column=bc + 2, value="N/A").alignment = openpyxl.styles.Alignment(horizontal="center")
                    summary["by_brand"][b]["na"] += 1
            ws.cell(row=it["row"], column=note_col, value=note)

        for it in items:
            summary["priced" if it["status"] == "price" else "na"] += 1

    if dry_run:
        _print_dryrun(all_items)
        return None, summary, all_items, brands, make_list

    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(boq))[0]
    out_path = os.path.join(out_dir, f"{stem}_PRICED.xlsx")
    wb.save(out_path)
    return out_path, summary, all_items, brands, make_list


def _print_dryrun(all_items):
    print(f"{'ROW':>4} {'STATUS':6} {'PT':9} {'CORES':>5} {'SIZE':>6} {'CO':2} {'ARM':10} DESC / REASON")
    for sheet, it in all_items:
        n = it["norm"]
        print(f"{it['row']:>4} {it['status'] or '?':6} {str(n['product_type']):9} "
              f"{str(n['cores']):>5} {str(n['size_mm2']):>6} {str(n['conductor'] or ''):2} "
              f"{str(n['armour'] or ''):10} {it['desc'][:40]}  {('['+it['reason']+']') if it['reason'] else ''}")


def read_approved_cable_makes(make_list):
    """Best-effort: collect approved brand names under cable component types."""
    if not make_list or not os.path.exists(make_list):
        return set()
    wb = openpyxl.load_workbook(make_list, data_only=True)
    ws = wb.active
    makes, in_cable, comp = set(), False, None
    for r in ws.iter_rows(values_only=True):
        a = (str(r[0]).strip() if r and r[0] else "")
        b = (str(r[1]).strip() if r and len(r) > 1 and r[1] else "")
        if a:
            comp = a
            in_cable = "cable" in a.lower()
        if in_cable and b:
            makes.add(b)
    return makes


def write_report(out_dir, boq, summary, all_items, brands, make_list):
    stem = os.path.splitext(os.path.basename(boq))[0]
    path = os.path.join(out_dir, f"{stem}_pricing_report.md")
    approved = read_approved_cable_makes(make_list)
    missing = sorted(m for m in approved if not any(m.lower() in b.lower() or b.lower() in m.lower() for b in brands))
    lines = [f"# Cable pricing report - {stem}", "",
             f"- Date priced: {_today()}", f"- Brands with price lists: {', '.join(brands)}",
             f"- Rates are **ex-GST**; loaded rates apply published FRLS/FR-LSH loadings.", "",
             "## Counts", f"- Cable items priced: {summary['priced']}",
             f"- Items marked N/A: {summary['na']}", ""]
    for b in brands:
        bb = summary["by_brand"][b]
        lines.append(f"  - {b}: {bb['priced']} priced, {bb['na']} N/A")
    lines += ["", "## Sheets scanned"]
    for t, n in summary["sheets"]:
        lines.append(f"- {t}: {n} cable line items")
    # low-confidence / interpreted
    lows = [(s, it) for s, it in all_items if it["status"] == "price"
            and any((it["prices"].get(b) or {}).get("conf", 100) < 100 for b in brands)]
    lines += ["", f"## Items needing review (confidence < 100%): {len(lows)}"]
    for s, it in lows:
        confs = {b: (it["prices"].get(b) or {}).get("conf") for b in brands}
        lines.append(f"- row {it['row']}: {it['desc'][:50]} -> {confs}")
    nas = [(s, it) for s, it in all_items if it["status"] == "na"]
    lines += ["", f"## N/A items: {len(nas)}"]
    for s, it in nas:
        lines.append(f"- row {it['row']}: {it['desc'][:55]} - {it['reason']}")
    lines += ["", "## Approved makes (MAKE LIST) without a price list yet"]
    lines.append("- " + (", ".join(missing) if missing else "(none / make-list not provided)"))
    open(path, "w", encoding="utf-8").write("\n".join(lines))
    return path


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    make_list = None
    if "--make-list" in sys.argv:
        make_list = sys.argv[sys.argv.index("--make-list") + 1]
    boq, master, out_dir = args[0], args[1], args[2]
    out_path, summary, all_items, brands, ml = price_workbook(boq, master, out_dir, make_list, dry)
    if dry:
        return 0
    report = write_report(out_dir, boq, summary, all_items, brands, ml)
    print(f"Priced workbook -> {out_path}")
    print(f"Report          -> {report}")
    print(f"Priced {summary['priced']} cable items, {summary['na']} N/A, across sheets "
          f"{[t for t,_ in summary['sheets']]}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
