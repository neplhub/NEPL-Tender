"""galib.py -- shared library for the panel GA (General Arrangement) system.

This file is COPIED VERBATIM into panel-costing-build/scripts/ so that
build_costing.py can generate GA tabs in the same run. Keep the two copies
identical (same rule as pricelib.py and panellib.py).

What lives here:
  * text/number normalization (mirrors costinglib conventions)
  * the physics constants the team's GA sheets encode in their formulas
  * a SAFE arithmetic-expression parser for reading the team's formulas
    (numbers, + - * / ( ), same-sheet cell refs -- never eval())
  * the busbar grammar: run titles ("O/G - 1250A - PHASE - 2 NO.") and
    bar-size labels ("2 x 80 x 10")
  * the GA_CELLS contract: the fixed summary cells every GENERATED GA tab
    guarantees, which the costing tab's live links point at
  * plan_ga(): feeder schedule + learned rules -> GAModel (pure data)
  * ga_matrix(): GAModel -> cell matrix + kinds for gafmt to render

Run `python galib.py` for the self-test.
"""

import json
import os
import re
import unicodedata

# --------------------------------------------------------------------------
# Normalization (same folding rules as costinglib.norm_text)
# --------------------------------------------------------------------------

_PUA_RE = re.compile(r"[-]")
_DASH_RE = re.compile(r"[‐-―−]")
_WS_RE = re.compile(r"\s+")


def norm_text(s):
    """NFKC -> strip PUA -> fold dashes -> collapse whitespace -> upper."""
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    s = _PUA_RE.sub("", s)
    s = _DASH_RE.sub("-", s)
    s = _WS_RE.sub(" ", s)
    return s.strip().upper()


def norm_num(v):
    """4 and 4.0 must compare equal (the cable system's real idempotency bug)."""
    if v is None or v == "":
        return ""
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except (TypeError, ValueError):
        return str(v)


# --------------------------------------------------------------------------
# Physics constants -- as the team's own formulas encode them
# --------------------------------------------------------------------------
# kg per metre of bar = (width_mm * thickness_mm / 1000) * density.
# The 2.7/8.93 are g/cm3 written so that the product comes out in kg/m.
DENSITY = {"AL": 2.7, "CU": 8.93}

# Amps per mm2 of bar cross-section. The team's sheets divide amps by these.
# CU_JOINT is the short incomer connection copper on big ACB panels (1.6).
CURRENT_DENSITY = {"AL": 0.8, "CU": 1.0, "CU_JOINT": 1.6}

# Neutral bar = half the phase section -- EXCEPT UPS/IT loads, where harmonic
# currents demand a FULL neutral. plan_ga flags, never silently resizes.
NEUTRAL_FRACTION = 0.5

# Standard panel heights the corpus snaps to (mm).
STANDARD_HEIGHTS = [1800, 2000, 2100, 2200, 2350]

# A shipping section wider than this must be split for transport.
TRANSPORT_WIDTH_MM = 2500


# --------------------------------------------------------------------------
# Safe arithmetic expression parser
# --------------------------------------------------------------------------
# The team's GA knowledge lives in formulas: '=E8*4*60', '=F17*1.3',
# '=320/0.8', '=(2100+1500)*3', '=310+15', '=$W$4'. learn_ga needs to READ
# those. eval() is out of the question; this is a tiny recursive-descent
# parser over numbers, + - * / ( ) and cell references.

_TOKEN_RE = re.compile(
    r"\s*(?:(?P<num>\d+\.?\d*|\.\d+)"
    r"|(?P<ref>\$?[A-Z]{1,3}\$?\d+)"
    r"|(?P<op>[-+*/()]))"
)


class ExprError(ValueError):
    pass


def tokenize_expr(expr):
    """'=(2100+1500)*3' -> ['(', 2100.0, '+', 1500.0, ')', '*', 3.0]"""
    s = expr.lstrip("=").lstrip("+")  # '=+H2' happens in the corpus
    tokens, pos = [], 0
    while pos < len(s):
        m = _TOKEN_RE.match(s, pos)
        if not m:
            raise ExprError(f"unparseable at {s[pos:]!r} in {expr!r}")
        if m.group("num") is not None:
            tokens.append(float(m.group("num")))
        elif m.group("ref") is not None:
            tokens.append(("ref", m.group("ref").replace("$", "")))
        else:
            tokens.append(m.group("op"))
        pos = m.end()
    return tokens


def eval_expr(expr, resolve=None):
    """Evaluate a simple Excel arithmetic formula.

    `resolve(ref)` supplies cell values ('W4' -> 470). Functions (SUM etc.),
    cross-sheet refs and ranges are OUT of scope -- raise ExprError so the
    caller can fall back to the cached value instead of a wrong number.
    """
    if re.search(r"[A-Za-z]{2,}\s*\(|!|:", str(expr)):
        raise ExprError(f"not simple arithmetic: {expr!r}")
    tokens = tokenize_expr(str(expr))
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def atom():
        t = take()
        if t == "(":
            v = add()
            if take() != ")":
                raise ExprError(f"missing ) in {expr!r}")
            return v
        if t == "-":
            return -atom()
        if t == "+":
            return atom()
        if isinstance(t, float):
            return t
        if isinstance(t, tuple) and t[0] == "ref":
            if resolve is None:
                raise ExprError(f"no resolver for {t[1]} in {expr!r}")
            v = resolve(t[1])
            if v is None or isinstance(v, str):
                raise ExprError(f"unresolvable ref {t[1]} in {expr!r}")
            return float(v)
        raise ExprError(f"unexpected {t!r} in {expr!r}")

    def mul():
        v = atom()
        while peek() in ("*", "/"):
            if take() == "*":
                v *= atom()
            else:
                v /= atom()
        return v

    def add():
        v = mul()
        while peek() in ("+", "-"):
            if take() == "+":
                v += mul()
            else:
                v -= mul()
        return v

    v = add()
    if pos[0] != len(tokens):
        raise ExprError(f"trailing tokens in {expr!r}")
    return v


def expr_terms(expr):
    """Top-level '+' terms of a simple formula, as strings.

    '=310+15' -> ['310', '15'];  '=125+35' -> ['125', '35'].
    Used to keep the human's judgment expression visible as evidence.
    """
    s = str(expr).lstrip("=").lstrip("+")
    terms, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "+" and depth == 0:
            terms.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        terms.append(cur)
    return [t.strip() for t in terms if t.strip()]


# --------------------------------------------------------------------------
# Busbar grammar
# --------------------------------------------------------------------------

# '2 x 80 x 10', ' 4 x 125 x 10', '1 x 25 x 6' -- bars x width x thickness.
_BAR_RE = re.compile(r"^\s*(\d+)\s*[xX]\s*(\d+)\s*[xX]\s*(\d+)\s*$")


def parse_bar_label(s):
    """'2 x 80 x 10' -> (2, 80, 10); None if it isn't a bar label."""
    if s is None:
        return None
    m = _BAR_RE.match(str(s))
    if not m:
        return None
    n, w, t = (int(g) for g in m.groups())
    # A bar wider than 400mm or thicker than 25mm isn't a busbar label,
    # it's a coincidence (e.g. '1 x 800 x 2' panel dimensions note).
    if not (1 <= n <= 6 and 10 <= w <= 200 and 5 <= t <= 12):
        return None
    return (n, w, t)


def bar_label(n, w, t):
    return f"{n} x {w} x {t}"


def bar_area(n, w, t):
    return n * w * t


def bar_kg_per_m(w, t, material):
    """kg per metre per stack of one bar: (w*t/1000) * density."""
    return (w * t / 1000.0) * DENSITY[material]


# Run titles across the corpus:
#   'GEB - 4000A  - PHASE '        'DG - 5000A  - NEUTRAL '
#   'O/G - 1250A - PHASE  - 2 NO.' 'O/G - 630A - N- 4 NOS.'
#   'I/C - 320A - PH  - GEB  - 1 NO.'
#   'BB CHAMBER  - 5000A - PHASE ' 'BB1 + BB2 - 2500A - PHASE '
#   'H+V - 320A - BB - PH'         'V - 320A - BB - N  '
#   'EARTHING - E'                 'CU 1ST JOINT - 5000A - PH'
_AMP_RE = re.compile(r"\b(\d{2,5})\s*A\b")
_COUNT_RE = re.compile(r"\b(\d+)\s*NOS?\.?\s*$")


def parse_run_title(s):
    """Classify a busbar-run title. None if the text isn't one.

    Returns {kind, amps, conductor, count, raw} where
      kind      incomer | outgoing | chamber | riser | earthing | cu_joint
      conductor PH | N | E
    """
    t = norm_text(s)
    if not t or len(t) > 70:
        return None
    amps = _AMP_RE.search(t)
    cm = _COUNT_RE.search(t)
    count = int(cm.group(1)) if cm else 1
    body = _COUNT_RE.sub("", t)

    # The elevation-grid cells ('O/G\n1000A FP\nACB' -> 'O/G 1000A FP ACB',
    # 'I/C-APFC 200A TP MCCB') look like titles but are layout labels. A real
    # run title always names its conductor -- PH / PHASE / N / NEUTRAL / E.
    has_conductor = bool(re.search(r"\b(PH|PHASE|N|NEUTRAL|E)\b", body))

    if "EARTH" in body:
        kind, conductor = "earthing", "E"
    elif "CU 1ST JOINT" in body or "1ST JOINT" in body:
        kind = "cu_joint"
        conductor = "N" if re.search(r"-\s*N\b", body) else "PH"
    elif "CHAMBER" in body or "CHMABER" in body or re.match(r"^(H\+V|H \+ V|V)\s*-", body):
        # the horizontal/vertical main-bus chamber runs (typo is real data)
        kind = "chamber"
        conductor = "N" if re.search(r"-\s*(N|NEUTRAL)\s*$", body) else "PH"
    elif re.match(r"^BB\s*\d", body) or "BB1" in body or "BB2" in body:
        kind = "riser"
        conductor = "N" if re.search(r"-\s*(N|NEUTRAL)\s*$", body) else "PH"
    elif re.match(r"^O/G\b", body):
        if not has_conductor:
            return None
        kind = "outgoing"
        conductor = "N" if re.search(r"-\s*(N|NEUTRAL)\b", body) else "PH"
    elif re.match(r"^(I/C|GEB|DG|MSEB|ATS|TR|TRAFO|MAIN)\b", body):
        if not has_conductor:
            return None
        kind = "incomer"
        conductor = "N" if re.search(r"-\s*(N|NEUTRAL)\b", body) else "PH"
    else:
        return None

    if amps is None and kind != "earthing":
        return None
    return {
        "kind": kind,
        "amps": int(amps.group(1)) if amps else None,
        "conductor": conductor,
        "count": count,
        "raw": norm_text(s),
    }


# --------------------------------------------------------------------------
# Costing-tab pairing (minimal find_header, same labels as learn_kits)
# --------------------------------------------------------------------------

def has_item_header(ws):
    """True if the sheet carries an ITEM DESCRIPTION + DESCRIPTION header row
    in rows 1-30 -- i.e. it is a costing/BOM tab, not a GA/TOTAL tab."""
    for r in range(1, min(31, ws.max_row + 1)):
        vals = [norm_text(ws.cell(r, c).value) for c in range(1, 11)]
        if "ITEM DESCRIPTION" in vals and "DESCRIPTION" in vals:
            return True
    return False


_GA_NAME_RE = re.compile(r"(^GA\b|^GA-|-GA\s*$|\bGA\s*$)", re.I)


def is_ga_name(name):
    return bool(_GA_NAME_RE.search(str(name).strip()))


def ga_tab_name(panel_tab_name):
    """The generated GA tab's name for a costing tab. ONE helper used by both
    sheet creation and cross-sheet formula strings, so they can never drift
    (Excel's 31-char tab limit would otherwise truncate one and not the other).
    """
    return ("GA-" + str(panel_tab_name))[:31]


def ga_ref(panel_tab_name, cell):
    """A cross-sheet reference to the generated GA tab, quoted for both Excel
    and Google Sheets."""
    return f"='{ga_tab_name(panel_tab_name)}'!{cell}"


def classify_general_item(text):
    """Which GA-derived quantity a costing GENERAL row carries, off its
    ITEM DESCRIPTION. Returns 'enclosure' | 'busbar_AL' | 'busbar_CU' |
    'busbar' | 'wiring' | 'bb_labour' | None.

    Matches on how the row STARTS: the enclosure's own house wording
    contains the word BUSBAR ('... WIRE AND BUSBAR COVER WITH ... PVC
    SLEEVES'), and 'CURRENT DENSITY' contains 'CU' -- naive containment
    picks the wrong branch/metal.
    """
    t = norm_text(text)
    if not t:
        return None
    if t == "WIRING":
        return "wiring"
    if t == "BB LABOUR" or t.startswith("BB LABOUR"):
        return "bb_labour"
    if t.startswith("ENCLOSURE") or "SHEET STEEL ENCLOSURE" in t:
        return "enclosure"
    if re.match(r"^(AL|CU)?[ .]*BUSBAR\b", t) and \
            "SUPPORT" not in t and "LABOUR" not in t:
        if re.search(r"\bCU\b", t):
            return "busbar_CU"
        if re.search(r"\bAL\b", t):
            return "busbar_AL"
        return "busbar"
    return None


# --------------------------------------------------------------------------
# The link contract
# --------------------------------------------------------------------------
# The generated GA tab reproduces the TEAM's layout, which has no fixed
# summary block -- so the contract is the KEYS, and the cell positions are
# COMPUTED per sheet by ga_cellmap() (a pure function over the GAModel).
# ga_matrix() and the link writers (_ga_fill / build_ga) both call it, so
# they can never disagree. A key can resolve to ("const", value) when the
# quantity has no cell on this sheet (e.g. cu_kg on an AL-only panel).

GA_LINK_KEYS = ("wiring_total", "bb_labour", "al_kg", "cu_kg",
                "al_rate", "cu_rate", "enclosure_kg", "fab_rate")


# --------------------------------------------------------------------------
# GA master loading
# --------------------------------------------------------------------------

STD_BAR_WIDTHS = [20, 25, 30, 40, 50, 60, 75, 80, 100, 125, 160, 200]
STD_BAR_THICK = [5, 6, 10]

# Short-circuit withstand (IEC 60865 adiabatic, 1 s): area_mm2 >= Isc/K.
# K ~ 76 A/mm2*sqrt(s) for AL, ~143 for CU. An expert CHECK, never a resize.
SC_K = {"AL": 76.0, "CU": 143.0}


def _mode(vals):
    """Most common value; ties resolved to the smallest (conservative)."""
    from collections import Counter
    if not vals:
        return None
    counts = Counter(vals)
    top = max(counts.values())
    return sorted(v for v, n in counts.items() if n == top)[0]


def _median(vals):
    if not vals:
        return None
    s = sorted(vals)
    return s[len(s) // 2]


def load_ga(ga_dir):
    """Load panels/_ga into one lookup structure with derived indices.

    DS-estimator, non-orphan observations drive every default; JP (RAYZON)
    rows are retained in the raw files but excluded here.
    """
    def _load(name, default=None):
        p = os.path.join(ga_dir, name)
        if not os.path.exists(p):
            return default if default is not None else []
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)

    def _ds(rows):
        return [r for r in rows
                if r.get("estimator") == "DS" and not r.get("orphan")]

    labour = _ds(_load("labour_rates.json"))
    bars = _ds(_load("bar_choices.json"))
    lengths = _ds(_load("run_lengths.json"))
    stats = _ds(_load("tab_stats.json"))
    bb = _ds(_load("bb_labour_rates.json"))
    uplifts = _ds(_load("wiring_uplift.json"))
    metal = _load("metal_rates.json")
    wmodel = _load("weight_model.json", {})

    gm = {"ga_dir": ga_dir, "weight_model": wmodel}

    # labour rate index: (device, amps|kvar) -> [(date, rate)]; rates DRIFT
    # over time (AUTISM's Dec-2025 rates sit below the 2026 ones), so the
    # lookup prefers the newest vintage. MCB is per-pole.
    li, pp = {}, []
    for r in labour:
        dev = norm_text(r["device"]).rstrip(".")
        if dev == "MCB" and r.get("per_pole"):
            pp.append(r["per_pole"])
        key = (dev, r.get("kvar") or r.get("amps"))
        li.setdefault(key, []).append((r.get("date") or "", r["rate"]))
    gm["labour_idx"] = li
    gm["per_pole"] = _mode(pp) or 60.0
    gm["uplift"] = _mode([u["uplift"] for u in uplifts]) or 1.3
    # the misc labour lump the team drops under the feeder table
    # (GA-C1: 4000 unlabelled; SHESH: 8000 'MISL')
    gm["misc_lump"] = _median([r["rate"] for r in labour
                               if norm_text(r["device"]) == "LUMP"
                               and r.get("rate")])

    # bar choice index: (material, kind, conductor, amps) -> [labels]
    bi = {}
    for b in bars:
        if not b.get("material") or not b.get("amps"):
            continue
        key = (b["material"], b["kind"], b["conductor"], b["amps"])
        bi.setdefault(key, []).append(b["label"])
    gm["bar_idx"] = bi

    # earthing bars, attributed to the tab's incomer band
    tab_inc = {(s["workbook"], s["tab"]): s.get("incomer_a") for s in stats}
    earth = []
    for b in bars:
        if b["kind"] == "earthing":
            inc = tab_inc.get((b["workbook"], b["tab"]))
            if inc:
                earth.append((inc, b["label"]))
    gm["earthing_bars"] = sorted(earth)

    # run-length rules
    per_drop, chamber_slack, earth_slack, inc_base, cu_base = [], [], [], [], []
    for l in lengths:
        base, cnt = l.get("base_mm"), l.get("count") or 1
        if not base:
            continue
        if l["kind"] == "outgoing" and cnt:
            per_drop.append(base / cnt)
        elif l["kind"] == "chamber" and l.get("w"):
            chamber_slack.append(base - l["w"])
        elif l["kind"] == "earthing" and l.get("w"):
            earth_slack.append(base - l["w"])
        elif l["kind"] == "incomer":
            inc_base.append(base / cnt)
        elif l["kind"] == "cu_joint":
            cu_base.append(base / cnt)
    gm["per_drop_mm"] = _median(per_drop) or 850
    gm["chamber_slack_mm"] = _median(chamber_slack) or 800
    gm["earth_slack_mm"] = _median(earth_slack) or 150
    gm["incomer_base_mm"] = _median(inc_base) or 1000
    gm["cu_joint_base_mm"] = _median(cu_base) or 500

    # layout stats: module heights + depth by class
    stacks_by_cls, depth_by_cls, cch = {}, {}, []
    compart = set(wmodel.get("compartmentalized_classes",
                             ["PCC", "MCC", "IMCC", "APFC", "SCREW"]))
    for s in stats:
        cls = "compartmentalized" if s["cls"] in compart else "distribution"
        for v in (s.get("stacks") or []):
            stacks_by_cls.setdefault(cls, []).append(v)
        d = s.get("d")
        if not d and s.get("d_text"):
            nums = re.findall(r"\d{3,4}", s["d_text"])
            d = max(float(x) for x in nums) if nums else None
        if d:
            depth_by_cls.setdefault(s["cls"], []).append(d)
    gm["module_mm"] = {c: _mode(v) for c, v in stacks_by_cls.items()}
    gm["depth_by_cls"] = {c: _mode(v) for c, v in depth_by_cls.items()}
    gm["compart_classes"] = compart

    # C-channel lumps by panel width, and vacant-feeder ratio
    vac_ratio = []
    for s in stats:
        if s.get("w"):
            wa = next((a for a in (wmodel.get("classes", {})
                                   .get("compartmentalized", {})
                                   .get("anchors", []) +
                                   wmodel.get("classes", {})
                                   .get("distribution", {})
                                   .get("anchors", []))
                       if a["tab"] == s["tab"] and a.get("c_channel")), None)
            if wa:
                cch.append((s["w"], wa["c_channel"]))
        if s.get("vacant") and s.get("n_outgoing"):
            vac_ratio.append(s["vacant"] / s["n_outgoing"])
    gm["c_channel_by_w"] = sorted(cch)
    gm["vacant_ratio"] = _median(vac_ratio) or 0.15

    # BB labour rates
    gm["bb_per_amp"] = _mode([b["rate"] for b in bb if b["kind"] == "per_amp"]) or 2.5
    gm["bb_per_kg"] = _mode([b["rate"] for b in bb if b["kind"] == "per_kg"]) or 60.0

    # current metal rates (dated)
    cur = {}
    for r in metal:
        if not r.get("superseded"):
            m = r["material"]
            # several same-date observations can coexist; keep the highest
            # (conservative for costing) and note the spread
            if m not in cur or r["rate"] > cur[m]["rate"]:
                cur[m] = {"rate": r["rate"], "date": r["effective_date"],
                          "source": r.get("source", "")}
    gm["rates"] = cur
    return gm


# --------------------------------------------------------------------------
# plan_ga -- feeder schedule -> GAModel (pure data, no rendering)
# --------------------------------------------------------------------------

def incomer_amps(panel):
    """The one helper both plan_ga and Builder.panel_rows use, so the two
    can never disagree on what the panel's incomer rating is."""
    amps = [f.get("rating_a") or 0 for f in panel.get("feeders", [])
            if f.get("role") == "incomer"]
    return max(amps) if amps else 0


def _busbar_material(params):
    t = norm_text(params.get("busbar_material") or "AL")
    mat = "CU" if "CU" in t else "AL"
    m = re.search(r"CD[\s-]*([\d.]+)", t)
    cd = float(m.group(1)) if m else CURRENT_DENSITY[mat]
    return mat, cd


def _latest_mode(dated_rates):
    """Mode of the NEWEST vintage: rates drift over time, so a 2026 build
    must not average in 2025 numbers."""
    if not dated_rates:
        return None, 0
    newest = max(d for d, _ in dated_rates)
    recent = [r for d, r in dated_rates if d == newest] or \
             [r for _, r in dated_rates]
    return _mode(recent), len(dated_rates)


def _labour_rate(gm, device, amps=None, kvar=None, poles=None):
    """(rate, conf, basis). Exact precedent -> nearest -> REVIEW."""
    dev = norm_text(device).rstrip(".")
    if dev == "MCB":
        pp = gm["per_pole"]
        return (poles or 4) * pp, "90%", f"{poles or 4} poles x Rs.{pp:g}/pole (house rate)"
    if dev in ("CAP", "CAPACITOR"):
        dev = "CAP"
    key_val = kvar or amps
    rates = gm["labour_idx"].get((dev, key_val))
    if rates:
        r, n = _latest_mode(rates)
        return r, "90%", (f"house rate for {key_val}"
                          f"{'kVAr' if kvar else 'A'} {dev} "
                          f"({n} precedents, newest vintage)")
    # nearest precedent, same device
    cands = [(k[1], v) for k, v in gm["labour_idx"].items()
             if k[0] == dev and k[1]]
    if cands and key_val:
        near = min(cands, key=lambda c: abs(c[0] - key_val))
        if 0.4 <= near[0] / key_val <= 2.5:
            r, _ = _latest_mode(near[1])
            return r, "75%", (f"nearest precedent: {near[0]:g}"
                              f"{'kVAr' if kvar else 'A'} {dev} rate")
    return None, "REVIEW", f"no labour precedent for {device} {key_val or ''}"


def _bar_for(gm, material, kind, conductor, amps, required_mm2):
    """(bars(n,w,t), conf, basis). Precedent first, standard sizing last."""
    labels = gm["bar_idx"].get((material, kind, conductor, amps))
    if labels:
        lab = _mode(labels)
        b = parse_bar_label(lab)
        if b:
            return b, "90%", f"team's own choice for {amps}A {kind} ({len(labels)} precedents)"
    # nearest amps, same kind+conductor -- close neighbours only; a far
    # neighbour is a guess, and standard sizing + REVIEW beats a guess
    cands = [(k[3], v) for k, v in gm["bar_idx"].items()
             if k[0] == material and k[1] == kind and k[2] == conductor]
    if cands and amps:
        near = min(cands, key=lambda c: abs(c[0] - amps))
        if 0.75 <= near[0] / amps <= 1.35:
            b = parse_bar_label(_mode(near[1]))
            if b and bar_area(*b) >= (required_mm2 or 0) * 0.95:
                return b, "75%", f"nearest precedent: {near[0]:g}A {kind} bar"
    # smallest standard combination >= required
    if required_mm2:
        best = None
        for n in (1, 2, 3, 4):
            for w in STD_BAR_WIDTHS:
                for t in (10, 6, 5):
                    if n * w * t >= required_mm2 and (w / t) >= 2:
                        area = n * w * t
                        if best is None or area < best[1]:
                            best = ((n, w, t), area)
        if best:
            return best[0], "REVIEW", (f"no precedent at {amps}A -- smallest "
                                       f"standard section >= {required_mm2:.0f} mm2")
    return None, "REVIEW", f"cannot size bar for {amps}A"


def _c_channel(gm, w_mm):
    """Nearest precedent lump by panel width. Always a human call."""
    if not gm["c_channel_by_w"]:
        return None, "REVIEW", "no C-channel precedent"
    near = min(gm["c_channel_by_w"], key=lambda c: abs(c[0] - w_mm))
    return near[1], "REVIEW", (f"nearest precedent: Rs.{near[1]:g} on a "
                               f"{near[0]:.0f}mm-wide panel -- confirm")


def _weight(gm, cls_key, h, w, d, n_sections):
    m = gm["weight_model"].get("classes", {}).get(cls_key)
    if not m:
        return None
    hm, wm, dm = h / 1000.0, w / 1000.0, d / 1000.0
    env = 2 * (hm * wm + hm * dm + wm * dm)
    part = max(0, (n_sections or 1) - 1) * hm * dm
    mid = m["k_env"] * env + m["k_part"] * part
    lo_pct, hi_pct = m["residual_band_pct"]
    return {"mid": round(mid), "low": round(mid * (1 + lo_pct / 100.0)),
            "high": round(mid * (1 + hi_pct / 100.0)),
            "band_pct": [lo_pct, hi_pct], "n_anchors": m["n_anchors"]}


def _panel_class(panel):
    a = norm_text(panel.get("archetype") or "")
    name = norm_text(panel.get("name") or "")
    for cls in ("APFC", "IMCC", "MCC", "PCC"):
        if cls in a or cls in name:
            return cls, "compartmentalized"
    return ("PDB" if "PDB" in a or "PDB" in name else "DIST"), "distribution"


def _max_ka(params):
    ka = params.get("fault_level_ka")
    if isinstance(ka, list):
        vals = [k.get("ka") for k in ka if k.get("ka")]
        return max(vals) if vals else None
    return ka


def plan_ga(panel, gm):
    """Feeder schedule + learned rules -> GAModel. Pure data; every
    synthesized value carries (conf, basis); judgment calls carry REVIEW.
    The job JSON's optional per-panel `ga` block overrides at 100%."""
    over = dict(panel.get("ga") or {})
    params = panel.get("params") or {}
    issues = []
    inc_a = incomer_amps(panel)
    mat, cd = _busbar_material(params)
    cls, cls_key = _panel_class(panel)
    module = gm["module_mm"].get(cls_key) or (350 if cls_key == "compartmentalized" else 300)
    ka = _max_ka(params)
    ups_panel = "UPS" in norm_text(panel.get("name") or "") or \
                "UPS" in norm_text(panel.get("archetype") or "")

    feeders = panel.get("feeders", [])
    incomers = [f for f in feeders if f.get("role") == "incomer"]
    outgoing = [f for f in feeders if f.get("role") != "incomer"]

    # ---- labour table ----------------------------------------------------
    lab_rows, wiring_missing = [], False
    for f in feeders:
        if f.get("device") == "APFC" or f.get("kvar"):
            for st in f.get("stages", []) or []:
                rate, conf, basis = _labour_rate(gm, "CAP", kvar=st["kvar"])
                lab_rows.append({
                    "role": f.get("role", "outgoing"), "device": "CAP.",
                    "rating_txt": f"{st['kvar']} KVAR", "qty": st["qty"],
                    "rate": rate, "value": (rate or 0) * st["qty"],
                    "conf": conf, "basis": basis})
                wiring_missing |= rate is None
            continue
        rate, conf, basis = _labour_rate(gm, f.get("device", "?"),
                                         amps=f.get("rating_a"),
                                         poles=f.get("poles"))
        poles_txt = {1: "SP", 2: "DP", 3: "TP", 4: "FP"}.get(f.get("poles"), "FP")
        lab_rows.append({
            "role": f.get("role", "outgoing"), "device": f.get("device", "?"),
            "rating_txt": f"{f.get('rating_a', '?')}A {poles_txt}",
            "qty": f.get("qty", 1),
            "rate": rate, "value": (rate or 0) * f.get("qty", 1),
            "conf": conf, "basis": basis})
        wiring_missing |= rate is None

    n_out = sum(f.get("qty", 1) for f in outgoing if f.get("device") != "APFC")

    # the misc lump the team habitually adds (control wiring sundries) --
    # observed only on substantial boards, never on small DBs
    if gm.get("misc_lump") and n_out >= 8:
        lab_rows.append({"role": "outgoing", "device": "", "rating_txt": "MISC.",
                         "qty": 1, "rate": gm["misc_lump"],
                         "value": gm["misc_lump"], "conf": "REVIEW",
                         "basis": "house misc-labour lump (median of past "
                                  "sheets) -- confirm"})
    if "vacant_feeders" in over:
        vacant = over["vacant_feeders"]
        vac_conf, vac_basis = "100%", "stated in job input"
    else:
        vacant = round(gm["vacant_ratio"] * n_out)
        vac_conf, vac_basis = "REVIEW", (f"proposed {gm['vacant_ratio']:.0%} spare "
                                         f"provision on {n_out} ways -- commercial call")
    uplift = gm["uplift"]
    labour_sum = sum(r["value"] for r in lab_rows)
    wiring_total = round(labour_sum * uplift, 2)
    if wiring_missing:
        issues.append(f"{panel['name']}: some feeder labour rates have no "
                      f"precedent -- wiring total is a floor, not a figure")

    # ---- layout ------------------------------------------------------------
    # column packing: ACBs and the ATS get full sections; MCCB/MCB outgoings
    # stack in 450mm columns; APFC bank gets its own section.
    sections = []
    # an incomer MCCB and its ATS STACK in one section (GA-C1's own layout:
    # the GEB incomer sits below the ATS in the same 450 column); only ACBs
    # demand a full section each
    inc_devs = {norm_text(f.get("device", "")) for f in incomers}
    if inc_devs and inc_devs <= {"MCCB", "ATS"}:
        width = 600 if inc_a >= 400 else 450
        names = " + ".join(f"{f.get('rating_a')}A {norm_text(f.get('device', ''))}"
                           for f in incomers)
        sections.append({"width": width, "content": f"I/C {names}"})
    else:
        for f in incomers:
            dev = norm_text(f.get("device", ""))
            width = 750 if dev == "ACB" else (600 if dev == "MCCB" else 450)
            # kVA-keyed incomers (control transformer) have no amp rating
            tag = (f"{f['kva']} KVA" if f.get("kva")
                   else f"{f.get('rating_a')}A")
            for _ in range(f.get("qty", 1)):
                sections.append({"width": width,
                                 "content": f"I/C {tag} {dev}"})
    chamber = 400 if inc_a >= 800 else 300
    target_h = over.get("height_mm")
    usable = (target_h or max(STANDARD_HEIGHTS)) - chamber
    modules_needed = 0
    for f in outgoing:
        dev = norm_text(f.get("device", ""))
        if dev == "APFC" or f.get("kvar"):
            sections.append({"width": 600,
                             "content": f"{f.get('kvar')} KVAR APFC"})
            continue
        if dev == "ACB":
            for _ in range(f.get("qty", 1)):
                sections.append({"width": 750,
                                 "content": f"O/G {f.get('rating_a')}A ACB"})
        elif dev == "MCB":
            modules_needed += -(-f.get("qty", 1) // 5)  # ~5 MCBs per module row
        else:
            modules_needed += f.get("qty", 1)
    modules_needed += vacant  # spare ways take modules too
    per_col = max(1, int(usable // module))
    n_cols = -(-modules_needed // per_col) if modules_needed else 0
    for _ in range(n_cols):
        sections.append({"width": 450, "content": "O/G column"})
    # one cable alley per two outgoing columns (min one on any feeder panel)
    n_alley = max(1, n_cols // 2) if n_cols else 0
    for _ in range(n_alley):
        sections.append({"width": 300, "content": "CA"})

    if "width_mm" in over:
        w_mm, w_conf, w_basis = over["width_mm"], "100%", "stated in job input"
        if over.get("sections"):
            sections = [{"width": s["width_mm"], "content": s.get("content", "")}
                        for s in over["sections"]]
    else:
        w_mm = sum(s["width"] for s in sections)
        w_conf, w_basis = "REVIEW", (f"proposed: {len(sections)} sections "
                                     f"({n_cols} O/G cols x {per_col} modules, "
                                     f"{n_alley} alley) -- confirm arrangement")
    if target_h:
        h_mm, h_conf, h_basis = target_h, "100%", "stated in job input"
    else:
        col_stack = min(per_col, modules_needed if modules_needed else per_col) * module
        need = chamber + (col_stack if modules_needed else module)
        h_mm = next((s for s in STANDARD_HEIGHTS if s >= need),
                    STANDARD_HEIGHTS[-1])
        h_conf, h_basis = "REVIEW", (f"proposed: {chamber}mm BB chamber + "
                                     f"{module}mm modules, snapped to standard")
    if "depth_mm" in over:
        d_mm, d_conf, d_basis = over["depth_mm"], "100%", "stated in job input"
    else:
        d_mm = gm["depth_by_cls"].get(cls) or (450 if cls_key == "distribution" else 800)
        d_conf, d_basis = "REVIEW", f"house depth for a {cls} panel"

    n_ship = over.get("shipping_sections") or max(1, -(-int(w_mm) // TRANSPORT_WIDTH_MM))
    if n_ship > 1 and "shipping_sections" not in over:
        issues.append(f"{panel['name']}: {w_mm:.0f}mm wide -> {n_ship} shipping "
                      f"sections (transport limit ~{TRANSPORT_WIDTH_MM}mm); "
                      f"joint busbars + labour added")

    # ---- busbar plan -------------------------------------------------------
    runs, bb_labour = [], []
    all_mcb = all(norm_text(f.get("device", "")) == "MCB" for f in incomers) if incomers else True
    if all_mcb and inc_a < 100:
        busbar_omitted = True
        issues.append(f"{panel['name']}: MCB-only board -- no busbar section "
                      f"(house precedent: UPSDB/UTILITY panels); interconnection "
                      f"is wiring, not bus")
    else:
        busbar_omitted = False

        def add_run(kind, name, amps, conductor, count, base_mm, base_basis,
                    material=mat, cdx=None, half=None):
            cdx = cdx or cd
            full_n = ups_panel and conductor == "N"
            req = amps / cdx
            if conductor == "N":
                req = req if full_n else req / 2
            bars, conf, basis = _bar_for(gm, material, kind, conductor, amps, req)
            if bars is None:
                runs.append({"kind": kind, "name": name, "amps": amps,
                             "conductor": conductor, "count": count,
                             "material": material, "cd": cdx,
                             "required_mm2": round(req, 1), "bars": None,
                             "label": None, "conf": "REVIEW", "basis": basis})
                return
            n, w_bar, t_bar = bars
            kgpm = bar_kg_per_m(w_bar, t_bar, material)
            phases = 3 if conductor == "PH" else 1
            total_mm = base_mm * phases * n
            weight = kgpm / 1000.0 * total_mm
            rate_info = gm["rates"].get(material) or {}
            rate = rate_info.get("rate")
            cost = round(weight * rate, 2) if rate else None
            extra = []
            if full_n:
                extra.append("FULL-SIZE NEUTRAL: UPS/IT loads carry harmonic "
                             "currents -- half-neutral rule suspended")
            if ka and kind in ("incomer", "chamber", "riser") and conductor == "PH":
                min_sc = ka * 1000.0 / SC_K[material]
                if bar_area(n, w_bar, t_bar) < min_sc:
                    extra.append(f"SHORT-CIRCUIT CHECK: {bar_label(n, w_bar, t_bar)} "
                                 f"= {bar_area(n, w_bar, t_bar)}mm2 < {min_sc:.0f}mm2 "
                                 f"needed for {ka}kA/1s -- upsize or verify duty")
                    conf = "REVIEW"
            runs.append({"kind": kind, "name": name, "amps": amps,
                         "conductor": conductor, "count": count,
                         "material": material, "cd": cdx,
                         "required_mm2": round(req, 1),
                         "bars": list(bars), "label": bar_label(*bars),
                         "kg_per_m": round(kgpm, 4),
                         "base_mm": round(base_mm), "base_basis": base_basis,
                         "total_mm": round(total_mm),
                         "weight_kg": round(weight, 3), "rate": rate,
                         "cost": cost, "conf": conf,
                         "basis": basis + ("; " + "; ".join(extra) if extra else ""),
                         "full_neutral": full_n})

        for f in incomers:
            dev = norm_text(f.get("device", ""))
            if dev == "CONTROL_TRANSFORMER" or f.get("kva"):
                continue  # kVA-keyed: fed from its own 6A MCB via wiring, not
                # the bus -- the team's GA-IMCC carries exactly one incomer run
            amps, q = f.get("rating_a") or inc_a, f.get("qty", 1)
            base = gm["incomer_base_mm"] * q
            add_run("incomer", f"I/C - {amps}A - {dev}", amps, "PH", q, base,
                    f"{gm['incomer_base_mm']:.0f}mm per incomer connection (house median)")
            add_run("incomer", f"I/C - {amps}A - {dev}", amps, "N", q, base,
                    f"{gm['incomer_base_mm']:.0f}mm per incomer connection (house median)")
            bb_labour.append({"desc": f"joints I/C {amps}A x{q}", "kind": "per_amp",
                              "amps": amps, "count": q,
                              "value": round(amps * gm["bb_per_amp"] * q, 2)})

        ch_base = w_mm + gm["chamber_slack_mm"]
        add_run("chamber", f"BB CHAMBER - {inc_a}A", inc_a, "PH", 1, ch_base,
                f"panel width + {gm['chamber_slack_mm']:.0f}mm slack (house median)")
        add_run("chamber", f"BB CHAMBER - {inc_a}A", inc_a, "N", 1, ch_base,
                f"panel width + {gm['chamber_slack_mm']:.0f}mm slack (house median)")

        if n_ship > 1:
            riser_a = inc_a // 2
            riser_base = h_mm * 2 * (n_ship - 1)
            add_run("riser", f"BB RISERS - {riser_a}A - {n_ship - 1} joint(s)",
                    riser_a, "PH", n_ship - 1, riser_base,
                    "2 x panel height per shipping joint (house precedent)")
            add_run("riser", f"BB RISERS - {riser_a}A", riser_a, "N",
                    n_ship - 1, riser_base,
                    "2 x panel height per shipping joint (house precedent)")
            bb_labour.append({"desc": f"joints risers {riser_a}A x{n_ship - 1}",
                              "kind": "per_amp", "amps": riser_a,
                              "count": n_ship - 1,
                              "value": round(riser_a * gm["bb_per_amp"] * (n_ship - 1), 2)})

        for f in outgoing:
            dev = norm_text(f.get("device", ""))
            if dev in ("MCB", "APFC") or f.get("kvar"):
                continue  # MCBs tap the bus via wiring; APFC stages via kit
            if f.get("rating_a") is None:
                continue  # kW-keyed motor modules (VFD/STARTER) tap the bus via
                # wiring, not drops -- the team's own GA-IMCC / GA-IMCC(MCCB)
                # tabs carry only incomer/chamber/riser runs, no outgoing drops
            amps, q = f.get("rating_a"), f.get("qty", 1)
            base = gm["per_drop_mm"] * q
            add_run("outgoing", f"O/G - {amps}A - {q} NO.", amps, "PH", q, base,
                    f"{gm['per_drop_mm']:.0f}mm drop per feeder (house median)")
            add_run("outgoing", f"O/G - {amps}A - {q} NO.", amps, "N", q, base,
                    f"{gm['per_drop_mm']:.0f}mm drop per feeder (house median)")
            bb_labour.append({"desc": f"joints O/G {amps}A x{q}",
                              "kind": "per_amp", "amps": amps, "count": q,
                              "value": round(amps * gm["bb_per_amp"] * q, 2)})

        # earthing: always AL/GI strip, one run along the panel
        eb = None
        if gm["earthing_bars"]:
            eb = min(gm["earthing_bars"], key=lambda e: abs(e[0] - inc_a))
        e_base = w_mm + gm["earth_slack_mm"]
        e_bars = parse_bar_label(eb[1]) if eb else (1, 30, 10)
        e_kgpm = bar_kg_per_m(e_bars[1], e_bars[2], "AL")
        e_weight = e_kgpm / 1000.0 * e_base * e_bars[0]
        e_rate = (gm["rates"].get("AL") or {}).get("rate")
        runs.append({"kind": "earthing", "name": "EARTHING - E", "amps": None,
                     "conductor": "E", "count": 1, "material": "AL",
                     "cd": None, "required_mm2": None,
                     "bars": list(e_bars), "label": bar_label(*e_bars),
                     "kg_per_m": round(e_kgpm, 4), "base_mm": round(e_base),
                     "base_basis": f"panel width + {gm['earth_slack_mm']:.0f}mm",
                     "total_mm": round(e_base * e_bars[0]),
                     "weight_kg": round(e_weight, 3), "rate": e_rate,
                     "cost": round(e_weight * e_rate, 2) if e_rate else None,
                     "conf": "90%" if eb else "REVIEW",
                     "basis": (f"team's earthing bar near {eb[0]:g}A incomer"
                               if eb else "no earthing precedent"),
                     "full_neutral": False})

        # CU first joint on big ACB incomers
        if any(norm_text(f.get("device", "")) == "ACB" and (f.get("rating_a") or 0) >= 2000
               for f in incomers):
            cu_base = gm["cu_joint_base_mm"]
            add_run("cu_joint", f"CU 1ST JOINT - {inc_a}A", inc_a, "PH", 1,
                    cu_base, "incomer connection copper (house median length)",
                    material="CU", cdx=CURRENT_DENSITY["CU_JOINT"])
            add_run("cu_joint", f"CU 1ST JOINT - {inc_a}A", inc_a, "N", 1,
                    cu_base, "incomer connection copper (house median length)",
                    material="CU", cdx=CURRENT_DENSITY["CU_JOINT"])

        # per-kg labour on the chamber + earthing runs
        run_kg = sum(r["weight_kg"] or 0 for r in runs
                     if r["kind"] in ("chamber", "earthing", "riser"))
        bb_labour.append({"desc": "chamber/riser/earthing runs",
                          "kind": "per_kg", "kg": round(run_kg, 2),
                          "value": round(run_kg * gm["bb_per_kg"], 2)})

    # ---- weight ------------------------------------------------------------
    if "enclosure_kg" in over:
        wt = {"mid": over["enclosure_kg"], "low": over["enclosure_kg"],
              "high": over["enclosure_kg"], "band_pct": [0, 0]}
        wt_conf, wt_basis = "100%", "stated in job input"
    else:
        wt = _weight(gm, cls_key, h_mm, w_mm, d_mm, len(sections))
        wt_conf = "REVIEW"
        wt_basis = (f"calibrated {cls_key} model on {wt['n_anchors']} past "
                    f"panels; band {wt['band_pct'][0]:+.0f}/{wt['band_pct'][1]:+.0f}%"
                    if wt else "no weight model")
    fab = gm["rates"].get("FAB_POWDER") or {}
    if "c_channel_rs" in over:
        cch, cch_conf, cch_basis = over["c_channel_rs"], "100%", "stated in job input"
    else:
        cch, cch_conf, cch_basis = _c_channel(gm, w_mm)

    # ---- totals ------------------------------------------------------------
    al_kg = round(sum(r["weight_kg"] or 0 for r in runs if r["material"] == "AL"), 2)
    cu_kg = round(sum(r["weight_kg"] or 0 for r in runs if r["material"] == "CU"), 2)
    bb_total = round(sum(b["value"] for b in bb_labour), 2)

    stale = []
    import datetime as _dt
    today = _dt.date.today()
    for m, info in gm["rates"].items():
        stale.append(f"{m} Rs.{info['rate']:g}/kg w.e.f. {info['date']}")
        try:
            age = (today - _dt.date.fromisoformat(info["date"])).days
        except ValueError:
            age = None
        if age is not None and age > 90:
            issues.append(f"{panel['name']}: {m} rate is {age} days old "
                          f"(Rs.{info['rate']:g}/kg w.e.f. {info['date']}) -- "
                          f"update with rates_update.py")

    # description text for the costing tab's GENERAL rows
    ga_conf = "90%" if (h_conf == "100%" and w_conf == "100%"
                        and d_conf == "100%") else "75%"
    size_text = f"PANEL SIZE :- {h_mm:.0f}MM H x {w_mm:.0f}MM W x {d_mm:.0f}MM D"
    ph = next((r["label"] for r in runs
               if r["kind"] == "chamber" and r["conductor"] == "PH"), None)
    nn = next((r["label"] for r in runs
               if r["kind"] == "chamber" and r["conductor"] == "N"), None)
    ee = next((r["label"] for r in runs if r["kind"] == "earthing"), None)
    bar_text = ""
    if ph:
        parts = [f"{ph} MM FOR R Y B"]
        if nn:
            parts.append(f"{nn} MM FOR N")
        if ee:
            parts.append(f"{ee} MM FOR E")
        bar_text = "SIZE : " + " / ".join(parts)

    return {
        "panel_name": panel["name"],
        "class": cls, "class_key": cls_key,
        "incomer_a": inc_a, "material": mat, "cd": cd, "ka": ka,
        "ups_panel": ups_panel,
        "ga_conf": ga_conf, "size_text": size_text, "bar_text": bar_text,
        "labour": {"rows": lab_rows, "sum": round(labour_sum, 2),
                   "uplift": uplift, "wiring_total": wiring_total,
                   "vacant": vacant, "vacant_conf": vac_conf,
                   "vacant_basis": vac_basis},
        "notes": {
            "fab": "16 SWG CRCA Sheet",
            "paint": params.get("paint_shade") or "RAL 7035",
            "cable_entry": params.get("cable_entry") or "BOTTOM",
            "mounting": params.get("mounting") or "Floor Mounting",
            "busbar_material": params.get("busbar_material") or mat,
        },
        "layout": {"sections": sections, "h_mm": h_mm, "w_mm": w_mm,
                   "d_mm": d_mm, "chamber_mm": chamber, "module_mm": module,
                   "n_shipping": n_ship,
                   "h": (h_conf, h_basis), "w": (w_conf, w_basis),
                   "d": (d_conf, d_basis)},
        "weight": {**(wt or {}), "conf": wt_conf, "basis": wt_basis,
                   "fab_rate": fab.get("rate"), "fab_date": fab.get("date"),
                   "c_channel": cch, "c_channel_conf": cch_conf,
                   "c_channel_basis": cch_basis},
        "busbar_omitted": busbar_omitted,
        "runs": runs,
        "bb_labour": bb_labour,
        "totals": {"wiring": wiring_total, "bb_labour": bb_total,
                   "al_kg": al_kg, "cu_kg": cu_kg,
                   "enclosure_kg": (wt or {}).get("mid"),
                   "enclosure_rs": (round((wt or {}).get("mid", 0) * fab["rate"])
                                    if wt and fab.get("rate") else None)},
        "rates_used": gm["rates"],
        "rates_stamp": "; ".join(stale),
        "issues": issues,
    }


# --------------------------------------------------------------------------
# ga_matrix -- GAModel -> the TEAM's GA layout (matrix + style spec)
# --------------------------------------------------------------------------
# The generated tab reproduces the reference template cell-for-cell:
#   left   B2:E2 name box (CCFFFF) over a medium-walled feeder/labour table
#          with the build-spec notes inside it; LABOUR column F outside
#   middle the elevation DRAWING (double borders): width row + red bold
#          total, one column per section with per-module content cells,
#          stack heights, red bold height total, C-CHANNEL strip, H/W/D
#   below  the WEIGHT block (A col)
#   right  5-row busbar run groups (red titles, rate anchor at row 4,
#          bold SUM subtotals, medium frames), boxed grand total, kg,
#          BB labour column in red
#   bottom a grey PROPOSAL NOTES block (ours -- the Confidence/Basis story,
#          out of the print geography)
#
# _geometry(model) is PURE and is the single source of placement truth;
# ga_cellmap(model) exposes the 8 linked cells off it. plan_ga's numbers
# are never re-derived here -- render asserts prove the written formulas
# reproduce them.

_BAND_ROWS = 3          # one stack band = 3 sheet rows (the reference anatomy)
_BB_STRIDE = 5          # one busbar run group = 5 sheet rows
_BB_W = 12              # group width incl. the BB-labour column at +11


def _col_letter(c):
    from openpyxl.utils import get_column_letter
    return get_column_letter(c)


def _mod_bands(model):
    """How many module bands the drawing shows, and their mm heights."""
    L = model["layout"]
    k = max(1, int(round((L["h_mm"] - L["chamber_mm"]) / L["module_mm"])))
    return k


def _section_kind(content):
    t = norm_text(content)
    if t == "CA":
        return "CA"
    if t.startswith("I/C"):
        return "IC"
    if "KVAR" in t:
        return "APFC"
    if "O/G" in t:
        return "OG"
    return "OTHER"


def _og_module_items(model):
    """The per-module labels for the O/G columns, the way the team draws
    them: one MCCB per module, MCBs in groups of ~5, spare ways VACANT."""
    items = []
    for r in model["labour"]["rows"]:
        dev = norm_text(r["device"]).rstrip(".")
        if r.get("role") != "outgoing" or dev in ("CAP", "", "ATS"):
            continue
        qty = int(r["qty"] or 0)
        if dev == "MCB":
            left = qty
            while left > 0:
                take = min(5, left)
                items.append(f"FP MCB-{take}")
                left -= take
        elif dev in ("MCCB", "ACB"):
            for _ in range(qty):
                items.append(f"{r['rating_txt']}\n{dev}")
    for _ in range(int(model["labour"]["vacant"] or 0)):
        items.append("VACANT")
    return items


def _geometry(model):
    """All placement, computed once. Returns a dict of region anchors and
    the cellmap. Pure over the model -- ga_matrix and the link writers can
    never disagree."""
    L = model["layout"]
    sections = L["sections"]
    n_sec = len(sections)

    g = {"lbl_col": 7}
    g["sec_cols"] = list(range(8, 8 + n_sec))
    g["stack_col"] = 8 + n_sec
    g["htot_col"] = g["stack_col"] + 1
    g["bb0"] = g["htot_col"] + 1

    # ---- left block rows
    n_lab = len(model["labour"]["rows"])
    g["feeder_r0"] = 4
    g["feeder_r1"] = 3 + n_lab
    g["tot_row"] = g["feeder_r1"] + 1
    g["vac_row"] = g["tot_row"] + 1
    g["sum_row"] = g["vac_row"] + 1
    g["uplift_row"] = g["sum_row"] + 1
    g["notes_r0"] = g["uplift_row"] + 1
    g["notes_r1"] = g["notes_r0"] + 4      # Fab/Paint/Entry/Mounting/Busbar

    # ---- elevation rows
    k = _mod_bands(model)
    g["n_bands"] = k + (0 if model["busbar_omitted"] else 1)  # + chamber band
    g["body_r0"] = 4
    g["body_r1"] = 3 + _BAND_ROWS * g["n_bands"]
    g["cch_row"] = g["body_r1"] + 1
    g["big_panel"] = (model["incomer_a"] or 0) >= 800 or L["n_shipping"] > 1
    g["depth_row"] = g["cch_row"] + 1 if g["big_panel"] else None
    hwd0 = (g["depth_row"] or g["cch_row"]) + 2
    g["hwd_hdr"], g["hwd_val"] = hwd0, hwd0 + 1

    # ---- weight block
    g["wt_row"] = max(g["notes_r1"], g["hwd_val"]) + 2

    # ---- busbar groups (5 rows each, from row 4), AL first then CU
    al_runs = [r for r in model["runs"] if r["material"] != "CU"]
    cu_runs = [r for r in model["runs"] if r["material"] == "CU"]
    g["al_runs"], g["cu_runs"] = al_runs, cu_runs
    row = 4
    g["al_rows"] = []
    for _ in al_runs:
        g["al_rows"].append(row)
        row += _BB_STRIDE
    g["al_grand"] = row + 1 if al_runs else None      # 2-row boxed total
    g["al_kg_row"] = row + 4 if al_runs else None
    row = (g["al_kg_row"] + 2) if al_runs else 4
    g["cu_anchor_row"] = row if cu_runs else None
    g["cu_rows"] = []
    if cu_runs:
        row += 1
        for _ in cu_runs:
            g["cu_rows"].append(row)
            row += _BB_STRIDE
        g["cu_grand"] = row + 1
        g["cu_kg_row"] = row + 4
        row = g["cu_kg_row"] + 1
    g["bb_end"] = row

    # ---- proposal notes
    g["notes_block_r0"] = max(g["wt_row"] + 3, g["bb_end"],
                              g["hwd_val"]) + 2

    # ---- the cellmap (the contract)
    bb0 = g["bb0"]
    rates = model.get("rates_used", {})

    def C(col, r):
        return f"{_col_letter(col)}{r}"

    cm = {
        "wiring_total": C(6, g["uplift_row"]),
        "enclosure_kg": C(2, g["wt_row"]),
        "fab_rate": C(3, g["wt_row"]),
    }
    if model["busbar_omitted"] or not model["runs"]:
        cm["bb_labour"] = ("const", model["totals"]["bb_labour"] or 0)
    else:
        cm["bb_labour"] = C(bb0 + 11, g["al_grand"] or g["cu_grand"])
    cm["al_kg"] = C(bb0 + 8, g["al_kg_row"]) if g["al_kg_row"] else ("const", 0)
    cm["cu_kg"] = (C(bb0 + 8, g["cu_kg_row"]) if cu_runs else ("const", 0))
    cm["al_rate"] = (C(bb0 + 7, 4) if al_runs else
                     ("const", (rates.get("AL") or {}).get("rate") or 0))
    cm["cu_rate"] = (C(bb0 + 7, g["cu_anchor_row"]) if cu_runs else
                     ("const", (rates.get("CU") or {}).get("rate") or 0))
    g["cellmap"] = cm
    return g


def ga_cellmap(model):
    """{link key: 'F18' | ('const', value)} -- the 8 cells the costing
    tab's GENERAL rows live-link to. Pure over the model."""
    return _geometry(model)["cellmap"]


def _display_widths(g, model):
    w = {1: 10.0, 2: 15.9, 3: 14.1, 4: 12.3, 5: 12.1, 6: 11.0,
         g["lbl_col"]: 8.0, g["stack_col"]: 8.4, g["htot_col"]: 11.4}
    for c, s in zip(g["sec_cols"], model["layout"]["sections"]):
        w[c] = 8.0 if _section_kind(s["content"]) == "CA" else 14.5
    bb0 = g["bb0"]
    for off, width in ((0, 9.1), (1, 13.6), (2, 14.7), (3, 10.9), (4, 11.0),
                       (5, 10.3), (6, 9.1), (7, 9.1), (8, 13.9), (9, 9.1),
                       (10, 9.1), (11, 13.9)):
        w[bb0 + off] = width
    return w


def ga_matrix(model):
    """Render the GAModel into (matrix, spec) in the team's layout.
    spec = {ncols, nrows, styles{(r,c):key}, borders[ops], merges,
            row_heights, col_widths, sheet, cellmap} for gafmt."""
    g = _geometry(model)
    L = model["layout"]
    sections = L["sections"]
    bb0, lbl = g["bb0"], g["lbl_col"]
    ncols = bb0 + _BB_W

    cells, styles, merges, borders = {}, {}, [], []
    row_heights = {2: 22.5}

    def put(r, c, v, style=None):
        cells[(r, c)] = v
        if style:
            styles[(r, c)] = style

    def A1(r, c):
        return f"{_col_letter(c)}{r}"

    # ================= 1. name box + feeder/labour table ==================
    put(2, 2, model["panel_name"], "panel_title")
    merges.append((2, 2, 2, 5))
    borders.append({"range": (2, 2, 2, 5),
                    "edges": {"left": "medium", "right": "medium",
                              "top": "medium", "bottom": "medium"}})
    put(2, 6, "LABOUR", "red_bold")

    cap_rows = []
    prev_role = None
    for i, lr in enumerate(model["labour"]["rows"]):
        r = g["feeder_r0"] + i
        row_heights[r] = 18.0
        role = lr["role"].upper()
        if role != prev_role and lr["device"]:
            put(r, 2, "I/C" if role == "INCOMER" else "O/G", "bold_c")
            prev_role = role
        put(r, 3, lr["rating_txt"], "val_c")
        put(r, 4, lr["device"], "val_c")
        if lr["qty"] not in (None, ""):
            put(r, 5, lr["qty"], "val_c")
        dev = norm_text(lr["device"]).rstrip(".")
        if lr["rate"] is None:
            pass                                   # REVIEW row: labour blank
        elif lr.get("basis", "").startswith("house misc") or not dev and not lr["qty"]:
            put(r, 6, lr["value"], "val_c")        # the misc lump, bare value
        elif dev == "MCB":
            m = re.search(r"\b(SP|DP|TP|FP)\b", lr["rating_txt"])
            poles = {"SP": 1, "DP": 2, "TP": 3, "FP": 4}.get(
                m.group(1) if m else "FP", 4)
            pp = lr["rate"] / poles
            put(r, 6, f"=E{r}*{poles}*{pp:g}", "val_c")
        elif dev == "CAP":
            kv = re.search(r"(\d+)\s*KVAR", norm_text(lr["rating_txt"]))
            if kv:
                put(r, 2, f"={kv.group(1)}*E{r}", "val_c")
                cap_rows.append(r)
            put(r, 6, f"=E{r}*{lr['rate']:g}", "val_c")
        else:
            put(r, 6, f"=E{r}*{lr['rate']:g}", "val_c")

    tr = g["tot_row"]
    if cap_rows:
        put(tr, 2, f"=SUM(B{cap_rows[0]}:B{cap_rows[-1]})", "val_c")
    put(tr, 3, "TOTAL FEEDER", "bold_c")
    merges.append((tr, 3, tr, 4))
    og_rows = [g["feeder_r0"] + i for i, lr in enumerate(model["labour"]["rows"])
               if lr["role"] != "incomer" and lr["qty"]]
    if og_rows:
        put(tr, 5, f"=SUM(E{min(og_rows)}:E{max(og_rows)})", "val_c")
    put(g["vac_row"], 3, "VACANT FEEDER", "bold_c")
    merges.append((g["vac_row"], 3, g["vac_row"], 4))
    put(g["vac_row"], 5, model["labour"]["vacant"], "val_c")
    put(g["sum_row"], 6, f"=SUM(F{g['feeder_r0']}:F{g['feeder_r1']})", "red")
    put(g["uplift_row"], 6,
        f"=F{g['sum_row']}*{model['labour']['uplift']:g}", "red_bold")

    notes = model["notes"]
    for i, (label, key) in enumerate((("Fab : ", "fab"), ("Paint : ", "paint"),
                                      ("Cable Entry: ", "cable_entry"),
                                      ("Mounting:", "mounting"),
                                      ("Busbar : ", "busbar_material"))):
        r = g["notes_r0"] + i
        put(r, 2, label, "bold")
        put(r, 3, notes[key], "left")
    borders.append({"range": (3, 2, g["notes_r1"], 5),
                    "edges": {"left": "medium", "right": "medium",
                              "bottom": "medium"}})

    # ================= 2. the elevation drawing ===========================
    s0, s1 = g["sec_cols"][0], g["sec_cols"][-1]
    put(2, s0, f"=SUM({A1(3, s0)}:{A1(3, s1)})", "red14")
    merges.append((2, s0, 2, s1))
    for c, s in zip(g["sec_cols"], sections):
        put(3, c, s["width"], "val_c")

    n_bands = g["n_bands"]
    band_rows = [(g["body_r0"] + _BAND_ROWS * b,
                  g["body_r0"] + _BAND_ROWS * b + _BAND_ROWS - 1)
                 for b in range(n_bands)]
    for r in range(g["body_r0"], g["body_r1"] + 1):
        row_heights[r] = 15.0
    has_chamber = not model["busbar_omitted"]

    # stack-height column: one merged value per band. The LAST band absorbs
    # the snap remainder so the drawn stacks sum EXACTLY to the panel height
    # (the team's own sheets always sum true).
    k_mods = n_bands - (1 if has_chamber else 0)
    base = (L["chamber_mm"] if has_chamber else 0) + (k_mods - 1) * L["module_mm"]
    stacks = ([L["chamber_mm"]] if has_chamber else []) + \
        [L["module_mm"]] * (k_mods - 1) + [L["h_mm"] - base]
    for (r0, r1), mm in zip(band_rows, stacks):
        put(r0, g["stack_col"], mm, "elev_stack")
        merges.append((r0, g["stack_col"], r1, g["stack_col"]))

    # height labels on the left of the drawing
    if has_chamber:
        put(band_rows[0][0], lbl, L["chamber_mm"], "elev_stack")
        merges.append((band_rows[0][0], lbl, band_rows[0][1], lbl))
        if n_bands > 1:
            put(band_rows[1][0], lbl,
                L["module_mm"] * (n_bands - 1), "elev_stack")
            merges.append((band_rows[1][0], lbl, band_rows[-1][1], lbl))
    else:
        put(band_rows[0][0], lbl, L["module_mm"] * n_bands, "elev_stack")
        merges.append((band_rows[0][0], lbl, band_rows[-1][1], lbl))

    # height total: 6-row merged red cell with a medium right fence
    ht0 = min(g["body_r0"] + _BAND_ROWS, g["body_r1"])
    ht1 = min(ht0 + 5, g["body_r1"])
    put(ht0, g["htot_col"],
        f"=SUM({A1(g['body_r0'], g['stack_col'])}:{A1(g['body_r1'], g['stack_col'])})",
        "red14")
    merges.append((ht0, g["htot_col"], ht1, g["htot_col"]))
    borders.append({"range": (g["body_r0"], g["htot_col"],
                              g["body_r1"], g["htot_col"]),
                    "edges": {"right": "medium"}})

    # section content cells (the drawing itself)
    og_items = _og_module_items(model)
    fb = 1 if has_chamber else 0        # first feeder band index
    for c, s in zip(g["sec_cols"], sections):
        kind = _section_kind(s["content"])
        if has_chamber and kind != "CA":
            r0, r1 = band_rows[0]
            put(r0, c, "BUSBAR CHAMBER", "elev_bb")
            merges.append((r0, c, r1, c))
        body0 = band_rows[fb][0] if (has_chamber and kind != "CA") else g["body_r0"]
        if kind == "CA":
            put(g["body_r0"], c, "CA", "elev_content")
            merges.append((g["body_r0"], c, g["body_r1"], c))
        elif kind == "IC":
            parts = [p.strip() for p in
                     re.split(r"\+", s["content"].replace("I/C", "", 1))]
            n_fb = n_bands - fb
            split = max(1, n_fb // max(1, len(parts)))
            b = fb
            for j, p in enumerate(parts):
                b_end = (fb + split * (j + 1) - 1) if j < len(parts) - 1 \
                    else n_bands - 1
                r0 = band_rows[b][0]
                r1 = band_rows[min(b_end, n_bands - 1)][1]
                put(r0, c, ("I/C\n" if j == 0 else "") + p.replace(" ", "\n", 1),
                    "elev_content")
                merges.append((r0, c, r1, c))
                b = b_end + 1
                if b >= n_bands:
                    break
        elif kind == "APFC":
            put(body0, c, s["content"].replace(" APFC", "\nAPFC"),
                "elev_content")
            merges.append((body0, c, band_rows[-1][1], c))
        elif kind == "OG":
            for b in range(fb, n_bands):
                r0, r1 = band_rows[b]
                label = og_items.pop(0) if og_items else "VACANT"
                put(r0, c, label, "elev_content")
                merges.append((r0, c, r1, c))
        else:
            put(body0, c, s["content"], "elev_content")
            merges.append((body0, c, band_rows[-1][1], c))
    if og_items:
        # more feeders than drawn modules -- fold the tail into a note
        model.setdefault("issues", []).append(
            f"{model['panel_name']}: {len(og_items)} module label(s) did not "
            f"fit the drawing -- confirm arrangement")

    # drawing linework: outer + shared walls + band boundaries, all DOUBLE
    borders.append({"range": (g["body_r0"], s0, g["body_r1"], s1),
                    "edges": {"left": "double", "right": "double",
                              "top": "double", "bottom": "double"},
                    "inner_v": "double"})
    for (r0, r1) in band_rows[:-1]:
        borders.append({"range": (r0, s0, r1, s1),
                        "edges": {"bottom": "double"}})

    # C-CHANNEL strip
    cch_style = "double" if model["class_key"] == "distribution" else "medium"
    put(g["cch_row"], s0, "C-CHANNEL", "elev_content")
    merges.append((g["cch_row"], s0, g["cch_row"], s1))
    borders.append({"range": (g["cch_row"], s0, g["cch_row"], s1),
                    "edges": {"left": cch_style, "right": cch_style,
                              "top": cch_style, "bottom": cch_style}})

    # depth callouts on big panels, one per shipping group
    if g["depth_row"]:
        n_ship = L["n_shipping"]
        per = max(1, len(g["sec_cols"]) // n_ship)
        for i in range(n_ship):
            c0 = g["sec_cols"][i * per]
            c1 = g["sec_cols"][min((i + 1) * per - 1, len(g["sec_cols"]) - 1)] \
                if i < n_ship - 1 else s1
            put(g["depth_row"], c0, f"D - {L['d_mm']:.0f}",
                "depth_a" if i % 2 == 0 else "depth_b")
            merges.append((g["depth_row"], c0, g["depth_row"], c1))

    # H/W/D block
    hc = g["sec_cols"][1] if len(g["sec_cols"]) > 3 else g["sec_cols"][0]
    for j, h in enumerate(("H", "W", "D")):
        put(g["hwd_hdr"], hc + j, h, "big14")
    put(g["hwd_val"], hc, f"={A1(ht0, g['htot_col'])}", "red14")
    put(g["hwd_val"], hc + 1, f"=+{A1(2, s0)}", "red14")
    put(g["hwd_val"], hc + 2, L["d_mm"], "red14")

    # ================= 3. WEIGHT block =====================================
    W = model["weight"]
    wr = g["wt_row"]
    row_heights[wr] = 21.6
    put(wr, 1, "WEIGHT", "bold")
    put(wr, 2, W.get("mid"), "val_c")
    put(wr, 3, W.get("fab_rate"), "val_c")
    put(wr, 4, f"=B{wr}*C{wr}", "money")
    put(wr, 5, W.get("low"), "val_c")
    put(wr + 1, 5, W.get("high"), "val_c")
    put(wr, 6, f"=(E{wr + 1}-E{wr})/2", "val_c")
    merges.append((wr, 6, wr + 1, 6))
    put(wr + 1, 4, W.get("c_channel"), "money_plain")
    put(wr + 2, 4, f"=SUM(D{wr}:D{wr + 1})", "money")

    # ================= 4. busbar run groups ================================
    bb_weight_cells = {"chamber": [], "riser": [], "earthing": []}
    kg_cell_of_group = {}

    def render_group(run, T, anchor_row):
        # frame
        borders.append({"range": (T, bb0, T + 4, bb0 + 9),
                        "edges": {"left": "medium", "right": "medium",
                                  "top": "medium", "bottom": "medium"}})
        cond = run["conductor"]
        put(T, bb0, {"PH": "R Y B", "N": "N", "E": "E"}[cond], "red_bold")
        title = run["name"]
        if cond == "N":
            title += " - N"
        if run["count"] > 1 and "NO." not in title:
            title += f" - {run['count']} NO."
        put(T, bb0 + 1, title, "red_bold")
        merges.append((T, bb0 + 1, T, bb0 + 5))
        if run.get("amps"):
            put(T + 1, bb0, f"{run['amps']:g}A", "val_c")
        if run.get("cd") and run.get("amps"):
            req = f"={run['amps']:g}/{run['cd']:g}"
            if cond == "N" and not run.get("full_neutral"):
                req = f"=({run['amps']:g}/{run['cd']:g})/2"
            put(T + 1, bb0 + 1, req, "val_c")
        if not run.get("bars"):
            put(T + 4, bb0 + 8, 0, "money")
            return
        n, w, t = run["bars"]
        phases = 3 if cond == "PH" else 1
        put(T + 1, bb0 + 5, f"=({run['base_mm']:g})*{phases}", "val_c")
        put(T + 2, bb0 + 1, f"={n}*{w}*{t}", "val_c")
        put(T + 2, bb0 + 2, f" {n} x {w} x {t}", "val_c")
        dens = DENSITY[run["material"]]
        put(T + 2, bb0 + 3, f"={w * t / 1000:g}*{dens:g}", "val_c")
        put(T + 2, bb0 + 4, f"={A1(T + 2, bb0 + 3)}/1000", "val_c")
        put(T + 2, bb0 + 5, f"={A1(T + 1, bb0 + 5)}*{n}", "val_c")
        put(T + 2, bb0 + 6,
            f"={A1(T + 2, bb0 + 4)}*{A1(T + 2, bb0 + 5)}", "val_c")
        put(T + 2, bb0 + 7,
            f"=${_col_letter(bb0 + 7)}${anchor_row}", "val_c")
        put(T + 2, bb0 + 8,
            f"={A1(T + 2, bb0 + 6)}*{A1(T + 2, bb0 + 7)}", "val_c")
        put(T + 3, bb0 + 8, 0, "val_c")
        put(T + 4, bb0 + 8,
            f"=SUM({A1(T + 2, bb0 + 8)}:{A1(T + 3, bb0 + 8)})", "money")
        if run["kind"] in bb_weight_cells:
            bb_weight_cells[run["kind"]].append(A1(T + 2, bb0 + 6))
        kg_cell_of_group[id(run)] = A1(T + 4, bb0 + 8)

    rates = model.get("rates_used", {})
    if not model["busbar_omitted"] and model["runs"]:
        if g["al_runs"]:
            put(4, bb0 + 7, (rates.get("AL") or {}).get("rate"), "rate_anchor")
            for run, T in zip(g["al_runs"], g["al_rows"]):
                render_group(run, T, 4)
            subs = [kg_cell_of_group[id(r)] for r in g["al_runs"]
                    if id(r) in kg_cell_of_group]
            gr = g["al_grand"]
            put(gr, bb0 + 7, "AL", "grand")
            merges.append((gr, bb0 + 7, gr + 1, bb0 + 7))
            put(gr, bb0 + 8, "=" + "+".join(subs) if subs else 0, "grand")
            merges.append((gr, bb0 + 8, gr + 1, bb0 + 8))
            borders.append({"range": (gr, bb0 + 8, gr + 1, bb0 + 8),
                            "edges": {"left": "medium", "right": "medium",
                                      "top": "medium", "bottom": "medium"}})
            put(g["al_kg_row"], bb0 + 8,
                f"={A1(gr, bb0 + 8)}/{_col_letter(bb0 + 7)}4", "kg")
        if g["cu_runs"]:
            ar = g["cu_anchor_row"]
            put(ar, bb0 + 1, "CU 1ST JOINT / CU RUNS", "red_bold")
            put(ar, bb0 + 7, (rates.get("CU") or {}).get("rate"), "rate_anchor")
            for run, T in zip(g["cu_runs"], g["cu_rows"]):
                render_group(run, T, ar)
            subs = [kg_cell_of_group[id(r)] for r in g["cu_runs"]
                    if id(r) in kg_cell_of_group]
            gr = g["cu_grand"]
            put(gr, bb0 + 7, "CU", "grand")
            put(gr, bb0 + 8, "=" + "+".join(subs) if subs else 0, "grand")
            borders.append({"range": (gr, bb0 + 8, gr, bb0 + 8),
                            "edges": {"left": "medium", "right": "medium",
                                      "top": "medium", "bottom": "medium"}})
            put(g["cu_kg_row"], bb0 + 8,
                f"={A1(gr, bb0 + 8)}/{_col_letter(bb0 + 7)}{ar}", "kg")

        # ---- BB labour column (+11): joints on their run's subtotal row,
        # the per-kg line on the earthing group's row
        per_amp = [b for b in model["bb_labour"] if b["kind"] == "per_amp"]
        per_kg = [b for b in model["bb_labour"] if b["kind"] == "per_kg"]
        used = set()
        all_runs = list(zip(g["al_runs"] + g["cu_runs"],
                            g["al_rows"] + g["cu_rows"]))
        for item in per_amp:
            for run, T in all_runs:
                if id(run) in used or run["conductor"] != "PH":
                    continue
                if run.get("amps") == item["amps"] and run["count"] == item["count"]:
                    rate = item["value"] / (item["amps"] * item["count"])
                    put(T + 4, bb0 + 11,
                        f"={item['amps']:g}*{rate:g}*{item['count']:g}",
                        "red")
                    used.add(id(run))
                    break
        if per_kg:
            wcells = (bb_weight_cells["chamber"] + bb_weight_cells["riser"]
                      + bb_weight_cells["earthing"])
            earth = next(((r, T) for r, T in all_runs
                          if r["kind"] == "earthing"), all_runs[-1])
            if wcells:
                rate = per_kg[0]["value"] / max(1e-9, sum(
                    r["weight_kg"] or 0 for r in model["runs"]
                    if r["kind"] in ("chamber", "riser", "earthing")))
                put(earth[1] + 4, bb0 + 11,
                    f"=({'+'.join(wcells)})*{round(rate):g}", "red")
        tot_r = g["al_grand"] or g["cu_grand"]
        put(tot_r, bb0 + 11,
            f"=SUM({A1(4, bb0 + 11)}:{A1(g['bb_end'], bb0 + 11)})",
            "red_bold")

    # ================= 5. PROPOSAL NOTES (ours) ============================
    nr = g["notes_block_r0"]
    put(nr, 2, "PROPOSAL NOTES (auto-generated - confirm flagged items)",
        "note")
    lines = []
    Lc = model["layout"]
    for tag, conf, basis in (("LAYOUT W", *Lc["w"]), ("LAYOUT H", *Lc["h"]),
                             ("LAYOUT D", *Lc["d"])):
        if conf != "100%":
            lines.append(f"[{tag}] {conf} - {basis}")
    if model["labour"]["vacant_conf"] != "100%":
        lines.append(f"[VACANT] {model['labour']['vacant_conf']} - "
                     f"{model['labour']['vacant_basis']}")
    if model["weight"].get("conf") != "100%":
        lines.append(f"[WEIGHT] {model['weight']['conf']} - "
                     f"{model['weight']['basis']}")
    lines.append(f"[BASE CHANNEL] {model['weight']['c_channel_conf']} - "
                 f"{model['weight']['c_channel_basis']}")
    for lr in model["labour"]["rows"]:
        if lr["conf"] not in ("100%", "90%"):
            lines.append(f"[LABOUR] {lr['rating_txt']} {lr['device']} "
                         f"{lr['conf']} - {lr['basis']}")
    for r in model["runs"]:
        if r["conf"] not in ("100%", "90%"):
            lines.append(f"[BUSBAR] {r['name']} {r['conductor']} "
                         f"{r['conf']} - {r['basis']}")
    for issue in model.get("issues", []):
        lines.append(f"[ISSUE] {issue}")
    lines.append(f"[RATES] {model['rates_stamp']}")
    for i, line in enumerate(lines, 1):
        put(nr + i, 2, line, "note")

    # ================= assemble + contract asserts =========================
    nrows = nr + len(lines) + 1
    matrix = [["" for _ in range(ncols)] for _ in range(nrows)]
    for (r, c), v in cells.items():
        matrix[r - 1][c - 1] = v

    cm = g["cellmap"]
    # the wiring link must land on the uplift formula
    from openpyxl.utils import column_index_from_string as _cifs
    wr_ref = cm["wiring_total"]
    rr = int(re.sub(r"[A-Z]", "", wr_ref))
    cc = _cifs(re.sub(r"\d", "", wr_ref))
    assert str(matrix[rr - 1][cc - 1]).startswith("=F"), "wiring link broken"
    # render asserts: the written arithmetic reproduces plan_ga's numbers
    lab_sum = 0.0
    for lr in model["labour"]["rows"]:
        lab_sum += lr["value"] or 0
    assert abs(lab_sum * model["labour"]["uplift"]
               - model["totals"]["wiring"]) < 0.01, "wiring drifted in render"
    for run in model["runs"]:
        if run.get("bars") and run.get("weight_kg"):
            n, w, t = run["bars"]
            phases = 3 if run["conductor"] == "PH" else 1
            got = (w * t / 1000) * DENSITY[run["material"]] / 1000 \
                * run["base_mm"] * phases * n
            assert abs(got - run["weight_kg"]) < 0.01, \
                f"run weight drifted: {run['name']}"

    spec = {
        "ncols": ncols, "nrows": nrows,
        "styles": styles, "borders": borders, "merges": merges,
        "row_heights": row_heights,
        "col_widths": _display_widths(g, model),
        "sheet": {"zoom": 70, "gridlines": True},
        "cellmap": cm,
    }
    return matrix, spec


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def _selftest():
    ok = [0]

    def check(name, got, want):
        if got != want:
            raise AssertionError(f"{name}: got {got!r} want {want!r}")
        ok[0] += 1

    # --- expression parser, on REAL corpus formulas
    check("labour poles", eval_expr("=E8*4*60", {"E8": 14}.get), 3360)
    check("uplift", eval_expr("=F17*1.3", {"F17": 20660}.get), 26858.0)
    check("required", eval_expr("=320/0.8"), 400.0)
    check("run length", eval_expr("=(2100+1500)*3"), 10800.0)
    check("weight judgment", eval_expr("=310+15"), 325.0)
    check("rate anchor", eval_expr("=$W$4", {"W4": 470}.get), 470.0)
    check("plus prefix", eval_expr("=+H2", {"H2": 2450}.get), 2450.0)
    check("neutral", eval_expr("=(4000/0.8)/2"), 2500.0)
    check("kgpm", eval_expr("=1.25*2.7"), 3.375)
    check("neg", eval_expr("=700+600-300"), 1000.0)
    for bad in ("=SUM(X6:X7)", "='GA-PCC'!F19", "=X58+X33:X34"):
        try:
            eval_expr(bad)
            raise AssertionError(f"should reject {bad!r}")
        except ExprError:
            ok[0] += 1
    check("terms", expr_terms("=310+15"), ["310", "15"])
    check("terms rate", expr_terms("=1200+35+10"), ["1200", "35", "10"])

    # --- bar labels
    check("bar", parse_bar_label(" 2 x 20 x 10"), (2, 20, 10))
    check("bar4", parse_bar_label(" 4 x 125 x 10"), (4, 125, 10))
    check("bar256", parse_bar_label("1 x 25 x 6"), (1, 25, 6))
    check("not bar", parse_bar_label("PANEL 1 x 800 x 2"), None)
    check("not bar2", parse_bar_label("2100"), None)
    check("kg/m 125x10 AL", round(bar_kg_per_m(125, 10, "AL"), 4), 3.375)
    check("kg/m 80x10 CU", round(bar_kg_per_m(80, 10, "CU"), 4), 7.144)

    # --- run titles, verbatim from the corpus
    t = parse_run_title("GEB - 4000A  - PHASE ")
    check("geb", (t["kind"], t["amps"], t["conductor"]), ("incomer", 4000, "PH"))
    t = parse_run_title("O/G - 1250A - PHASE  - 2 NO.")
    check("og", (t["kind"], t["amps"], t["count"]), ("outgoing", 1250, 2))
    t = parse_run_title("O/G - 630A - N- 4 NOS.")
    check("og n", (t["conductor"], t["count"]), ("N", 4))
    t = parse_run_title("BB CHAMBER  - 5000A - PHASE ")
    check("chamber", t["kind"], "chamber")
    t = parse_run_title("BB1 + BB2 - 2500A - PHASE ")
    check("riser", t["kind"], "riser")
    t = parse_run_title("H+V - 320A - BB - PH")
    check("h+v", t["kind"], "chamber")
    t = parse_run_title("V - 320A - BB - N  ")
    check("v n", (t["kind"], t["conductor"]), ("chamber", "N"))
    t = parse_run_title("EARTHING - E")
    check("earth", (t["kind"], t["conductor"]), ("earthing", "E"))
    t = parse_run_title("CU 1ST JOINT - 5000A - PH")
    check("cu joint", (t["kind"], t["amps"]), ("cu_joint", 5000))
    t = parse_run_title("I/C - 320A - PH  - GEB  - 1 NO.")
    check("ic", (t["kind"], t["amps"]), ("incomer", 320))
    t = parse_run_title("DG - 5000A  - NEUTRAL ")
    check("dg n", (t["kind"], t["conductor"]), ("incomer", "N"))
    t = parse_run_title("I/C - 320A - PH - ATS(ATS'S OUTGOING)")
    check("ats out", (t["kind"], t["conductor"]), ("incomer", "PH"))
    check("not run", parse_run_title("TOTAL FEEDER"), None)
    check("not run2", parse_run_title("BUSBAR CHAMBER"), None)  # grid label, no amps
    # elevation-grid labels must NOT parse as run titles (no conductor token)
    check("grid og", parse_run_title("O/G\n1000A FP\nACB"), None)
    check("grid ic", parse_run_title("I/C-APFC\n200A TP \nMCCB"), None)
    check("grid geb", parse_run_title("GEB-I/C\n320A FP \nMCCB"), None)

    # BUSBAR CHAMBER grid cells carry no amps and no dash-structure -> None
    check("ga name", is_ga_name("GA-PDB "), True)
    check("ga name2", is_ga_name("PCC-GA"), True)
    check("ga name3", is_ga_name("PCC PANEL"), False)
    check("tab name", ga_tab_name("COMMON AREA PANEL - 1"), "GA-COMMON AREA PANEL - 1")
    check("ref", ga_ref("PCC", "R4"), "='GA-PCC'!R4")
    check("link keys", len(GA_LINK_KEYS), 8)
    check("classify enc", classify_general_item(
        "ENCLOSURE 16 GAUGE CRCA SHEET WITH BUSBAR COVER"), "enclosure")
    check("classify bb", classify_general_item(
        "AL BUSBAR FOR 320 AMP CURRENT DENSITY 0.8 A / 1 SQ MM"), "busbar_AL")

    print(f"galib self-test: {ok[0]} checks passed")


if __name__ == "__main__":
    _selftest()
