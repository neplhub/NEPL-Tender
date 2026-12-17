"""Gland selection for a client's termination BOQ: parse, classify, choose.

All of the judgment lives here, in one testable place. `python glandlib.py`
runs the self-test.

The rule is the team's own, printed in their calculation sheet:

    "Glands are selected based on Cable's Outer Dia (OD)."
    "If the cable is armoured, the gland can be chosen from DC, SC, WP or FP.
     If the cable is unarmoured/Flexible, the Gland selected shall be PVC
     Gland or Unarmoured Gland."

Four steps, in order:
  1. parse_cable_spec   -- cores x size x conductor out of the description
  2. classify_gland     -- which product family the description is asking for
  3. resolve_od         -- which diameter to select on, and where it came from
  4. select_gland       -- which gland fits that diameter, and what it costs

Nothing here writes anything. See references/gland-selection-rules.md for the
reasoning and for the rules that were tested and REFUTED.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402

_NUM = r"\d+(?:\.\d+)?"

# ---------------------------------------------------------------------------
# 1. The cable in the client's description
# ---------------------------------------------------------------------------
# How clients write the area unit. Three spellings are all in this corpus:
#   "95 SQ.MM" / "95 SQMM"  -- U1-PP, Test 1, Test 2
#   "300 MM2"               -- Test 3, which writes mm-squared with a superscript
#                              (U+00B2); `TL.norm_text` folds that to a plain 2
#   "300 MM"                -- the bare unit, e.g. "4C x 16mm AL"
# Without the MM2 form every line of Test 3 read as "not a cable" and the whole
# sheet came back N/A. Order matters: SQ.MM first, then MM2, then bare MM, so the
# longest spelling wins and "MM2" is never truncated to "MM" leaving a stray 2.
_AREA = r"(?:SQ\.?\s*MM|MM\s*2|MM)"

# "3.5C X 95 SQ.MM AL CABLE ..." / "3C X 1.5 SQ.MM CU ..." / "12C X 1.5 SQ.MM"
_SPEC_CORES_FIRST = re.compile(
    r"(?P<cores>" + _NUM + r")\s*C(?:ORE)?S?\s*[X*×]\s*(?P<size>" + _NUM +
    r")\s*" + _AREA, re.I)
# "95Sqmm X 3.5C ..." -- the diameter reference sheet's word order
# The typographic multiplication sign (U+00D7, "3C × 2.5") counts as X: Ketul's
# BOQ writes every line that way and all 14 termination sets read "not a cable".
_SPEC_SIZE_FIRST = re.compile(
    r"(?P<size>" + _NUM + r")\s*" + _AREA + r"\s*[X*×]\s*(?P<cores>" + _NUM +
    r")\s*C(?:ORE)?S?\b", re.I)

_CONDUCTOR = [("AL", r"\bAL\b|\bALU|\bALLUMIN|\bALUMIN"),
              ("CU", r"\bCU\b|\bCOPPER\b")]


def _selftest_armour_forms():
    """Which texts mean "the CABLE is unarmoured". Asserted at import time.

    The false positive here cost 12 lines of Test 3 their armour clamp.
    """
    for yes in ("4C x 4 mm2 CU Flexible Cable", "3C X 2.5 UNARMOURED CABLE",
                "1C x 630 sq.mm UN-ARMOURED", "flexible copper cable"):
        assert is_unarmoured(yes), yes
    for no in ("earthing the glands and armour of the cable with common earth "
               "bar or flexible copper mesh",
               "3.5C x 300 mm2 AL Armoured Cable",
               "flexible copper braid for gland earthing"):
        assert not is_unarmoured(no), no


def _selftest_area_forms():
    """The three area spellings in this corpus, asserted at import time.

    Cheap, and it fails loudly the moment someone simplifies `_AREA`.
    """
    for text in ("3.5C X 95 SQ.MM AL", "3.5C X 95 SQMM AL",
                 "3.5C X 95 MM2 AL", "3.5C X 95 MM AL"):
        assert _SPEC_CORES_FIRST.search(text), text


def parse_cable_spec(desc):
    """'3.5C X 95 SQ.MM AL CABLE ...' -> {cores, size_mm2, conductor}.

    Returns None when the text does not describe a cable at all.

    The conductor is left None when unstated -- and it very often is
    ("3C X 2.5 SQ.MM CABLE GLAND DC FLP GLAND..."). Guessing it here would be
    inventing a fact; resolve_od decides whether it actually matters.
    """
    if not desc:
        return None
    t = TL.norm_text(desc)
    m = _SPEC_CORES_FIRST.search(t) or _SPEC_SIZE_FIRST.search(t)
    if not m:
        return None
    return {
        "cores": TL.snap_cores(float(m.group("cores"))),
        "size_mm2": TL.snap_size(float(m.group("size"))),
        "conductor": next((c for c, p in _CONDUCTOR if re.search(p, t)), None),
    }


# ---------------------------------------------------------------------------
# 2. Which gland the description is asking for
# ---------------------------------------------------------------------------
# What the DESCRIPTION asks for, brand-independently. Order matters: the FIRST
# match wins, and FLP/WP are listed before DC/SC on purpose.
#
# Every line in this corpus reads "DC FLP GLAND" or "DC WP GLAND", where DC
# means double-compression. The flameproof and weatherproof series ARE
# double-compression, so letting the DC token win would route the whole job to
# the medium-duty range -- a completely different product at a third of the
# price. FLP and WP outrank DC and SC. This was a live trap, not a hypothetical.
_KIND_RULES = [
    # (kind, label, description pattern, gas_group)
    ("flameproof-IIC", "flameproof IIC", r"\bIIC\b", "IIC"),
    # "EXPLOSION PROOF" is how a tender heading says flameproof (DOC-EL-57,
    # "... LT CABLE TERMINATION - EXPLOSION PROOF", 2026-12-17).
    ("flameproof", "flameproof",
     r"\bFLP\b|\bFP\b|\bFLAME\s*PROOF\b|\bEXPLOSION[\s-]*PROOF\b", "IIA-IIB"),
    ("weatherproof", "weatherproof", r"\bWP\b|\bWEATHER\s*PROOF\b", "NA"),
    # "HEAVY DUTY double compression" names no range in either book. The team
    # buys weatherproof for it (user decision, 2026-12-17), so it is priced from
    # the weatherproof range - armoured or unarmoured by the cable, as always.
    # Must sit ABOVE dc-medium, or the bare DC token routes it to medium duty.
    ("weatherproof", "weatherproof",
     r"\bHEAVY[\s-]*DUTY\b[\s,]*(?:\w+[\s,]+){0,2}?(?:DC\b|DOUBLE[\s-]*COMP)", "NA"),
    # [\s-]*: "double-compression" (hyphenated) is as common as the spaced form
    ("dc-medium", "double compression", r"\bDC\b|\bDOUBLE[\s-]*COMP", "NA"),
    ("sc-medium", "single compression", r"\bSC\b|\bSINGLE[\s-]*COMP", "NA"),
]

# Which product_family each brand actually calls that kind. The master now
# holds TWO gland brands whose family names have nothing in common -- Metal
# Craft's "FLAMEPROOF IIA/IIB IP66" against Braco's "DC NICKEL-PLATED BRASS,
# ARMOURED, FLAMEPROOF". Hardcoding one brand's names silently makes the
# engine single-brand, and matching on family name alone across brands would
# let one maker's price answer for another. Brand slices never cross: a row is
# priced against ONE brand's families, named here.
#
# A missing entry is a real answer -- Braco's book has no IIC-specific
# flameproof range, and the row must say so rather than fall back to its
# ordinary flameproof gland.
BRAND_FAMILIES = {
    "METAL CRAFT": {
        "flameproof-IIC": ["FLAMEPROOF IIC IP66"],
        "flameproof": ["FLAMEPROOF IIA/IIB IP66"],
        "weatherproof": ["WEATHERPROOF ARMOURED IP66"],
        "dc-medium": ["DC MEDIUM DUTY IP65"],
        "sc-medium": ["SC MEDIUM DUTY IP55"],
        "unarmoured": ["DC UNARMOURED WEATHERPROOF IP66"],
    },
    "BRACO": {
        "flameproof": ["DC NICKEL-PLATED BRASS, ARMOURED, FLAMEPROOF"],
        "weatherproof": ["DC NICKEL-PLATED BRASS, ARMOURED, WEATHERPROOF"],
        "sc-medium": ["SC BRASS COMMERCIAL SERIES"],
        "unarmoured": ["DC NICKEL-PLATED BRASS, UNARMOURED"],
    },
}

DEFAULT_BRAND = "METAL CRAFT"

# An unarmoured or flexible cable cannot take an armoured gland at all -- the
# armour clamp has nothing to grip. Both brands carry an unarmoured range, so
# these route there rather than failing.
#
# UNARMOUR / UN-ARMOUR are unambiguous. "FLEXIBLE" is NOT: a scope note says
#     "...earthing the glands and armour of the cable with common earth bar or
#      FLEXIBLE copper mesh."
# where flexible describes the EARTHING BRAID, not the cable. Matching it there
# routed all 12 armoured lines of Test 3 into the unarmoured range -- cheaper
# glands that physically cannot clamp an armoured cable. Live bug, and the third
# of this exact shape after the lug metal and "XLPE insulated".
#
# So FLEXIBLE only counts when it is attached to the CABLE. Same proximity test
# as the insulated lug.
_UNARMOURED_RE = re.compile(r"\bUNARMOUR|\bUN-?ARMOUR", re.I)
_FLEX_CABLE_RE = re.compile(
    # FLEX is the short form a heading uses: "1.1KV, HR, PVC, CU, FLEX, FR,
    # CABLE (Y)" and "CU, FLEX cable- GREEN YELLOW" (DOC-EL-57, 2026-12-17).
    r"\bFLEX(?:IBLE)?\b[\s,/-]*(?:\w+[\s,/-]+){0,2}?(?:CABLE|CORE|CONDUCTOR)"
    r"|(?:CABLE|CORE|CONDUCTOR)S?[\s,/-]*(?:\w+[\s,/-]+){0,2}?\bFLEX(?:IBLE)?\b",
    re.I)


def is_unarmoured(text):
    """Does this text say the CABLE is unarmoured or flexible?"""
    t = TL.norm_text(text or "")
    return bool(_UNARMOURED_RE.search(t) or _FLEX_CABLE_RE.search(t))

# The PLURAL is not optional. Test 3's scope reads "Double compression brass
# cable glandS" and "double compression glandS shall be considered", and with
# `\bGLAND\b` neither matched -- the note was not recognised as a scope, so all 16
# cable lines came back "not a gland line". Live bug.
_GLAND_TOKEN = re.compile(r"\bGLANDS?\b", re.I)


def is_gland_line(desc):
    return bool(_GLAND_TOKEN.search(desc or ""))


def classify_gland(desc, brand=DEFAULT_BRAND):
    """-> {families, gas_group, armour, label, assumed} or None if not a gland.

    `assumed` names anything we defaulted rather than read, so the row can say
    so. The gas group is the big one: 'FLP' alone does not say which gas group
    is required, and IIC is a different certification at about 5% more. We
    default to IIA/IIB -- what the team picked on every line of this job -- and
    declare it. That is a certification decision, so it gets said out loud.
    """
    if not desc:
        return None
    t = TL.norm_text(desc)
    fams = BRAND_FAMILIES.get(TL.norm_text(brand), {})
    unarmoured = is_unarmoured(t)

    def _out(kind, label, gas, armour, assumed):
        if kind not in fams:
            return {"families": [], "gas_group": gas, "armour": armour,
                    "label": label, "assumed": assumed,
                    "undecidable": f"{brand} has no {label} range in the "
                                   f"price book as ingested"}
        return {"families": fams[kind], "gas_group": gas, "armour": armour,
                "label": label, "assumed": assumed, "undecidable": None}

    for kind, label, pat, gas in _KIND_RULES:
        if not re.search(pat, t):
            continue
        assumed = []
        if unarmoured:
            # The kind cannot survive the armour change: an unarmoured cable
            # has no armour to clamp, and neither brand certifies an
            # unarmoured flameproof gland.
            if kind.startswith("flameproof"):
                return {"families": [], "gas_group": None,
                        "armour": "unarmoured", "label": label, "assumed": [],
                        "undecidable": "description asks for a flameproof "
                                       "gland on an unarmoured/flexible cable; "
                                       "the book has no unarmoured flameproof "
                                       "range"}
            return _out("unarmoured", "unarmoured weatherproof", "NA",
                        "unarmoured", assumed)
        if gas == "IIA-IIB" and "IIA" not in t and "IIB" not in t:
            assumed.append("gas group not stated; priced as IIA/IIB "
                           "(IIC is a different certification and dearer)")
        return _out(kind, label, gas, "armoured", assumed)

    if unarmoured:
        return _out("unarmoured", "unarmoured weatherproof", "NA", "unarmoured",
                    ["kind of gland not stated; unarmoured/flexible cable, so "
                     "priced from the unarmoured range"])
    return None


# ---------------------------------------------------------------------------
# 3. Which diameter to select on
# ---------------------------------------------------------------------------
# The client writes the cable diameter in a free-text cell:
#     "Make - Polycab, Dia-34.5 +/- 3"      -> diameter, with tolerance
#     "Make - Polycab, Gland Hole - 63MM"   -> NOT a diameter; a flag
#     "Make - Polycab, Please check in Polycab Catalogue"  -> nothing
#
# Same U+FFFD trap as the reference workbook: the tolerance separator may be a
# damaged replacement character. Parse the RAW text, never a normalized copy.
_TOL_SEP = r"(?:±|�|\+/-|\+-)"
_DIA_RE = re.compile(
    r"\bDIA\.?\s*[-:]?\s*(?P<od>" + _NUM + r")"
    r"(?:\s*" + _TOL_SEP + r"\s*(?P<tol>" + _NUM + r"))?", re.I)
_HOLE_RE = re.compile(
    r"\bGLAND\s*HOLE\s*[-:]?\s*(?P<hole>" + _NUM + r")\s*MM", re.I)


def parse_client_od(cell):
    """-> (od, tol, hole_mm). Any of them may be None."""
    if cell is None:
        return (None, None, None)
    s = str(cell)
    m = _DIA_RE.search(s)
    od = float(m.group("od")) if m else None
    tol = float(m.group("tol")) if m and m.group("tol") else None
    h = _HOLE_RE.search(s)
    hole = float(h.group("hole")) if h else None
    return (od, tol, hole)


def _newest(rows):
    """Keep only the rows carrying the latest effective_date.

    `cable_od` is append-only, so one cable can hold a diameter from more than
    one reference document. The End Termination Kit master (2026-07-30) says
    3.5C x 95 Al armoured is 37.2 mm where the older sheet said 34.5 -- and that
    is a different gland. Newest reference wins, exactly as a re-issued price
    list supersedes the one before it; picking whichever row happened to be
    first in the sheet would make the answer depend on load order.
    """
    if not rows:
        return rows
    latest = max(TL.norm_text(r.get("effective_date")) for r in rows)
    return [r for r in rows if TL.norm_text(r.get("effective_date")) == latest]


def _od_table_lookup(od_rows, spec, armour):
    """Find this cable in the master's cable_od table. -> (row, note) or (None, why)."""
    if not spec:
        return None, "cable size/cores not readable from the description"
    hits = _newest([r for r in od_rows
                    if TL.norm_num(r.get("cores")) == TL.norm_num(spec["cores"])
                    and TL.norm_num(r.get("size_mm2")) == TL.norm_num(spec["size_mm2"])
                    and TL.norm_text(r.get("armour")) == TL.norm_text(armour)])
    if not hits:
        return None, "not in the diameter reference table"
    if spec.get("conductor"):
        exact = [r for r in hits
                 if TL.norm_text(r.get("conductor")) == spec["conductor"]]
        if exact:
            return exact[0], None
        return None, (f"table has this cable but not in "
                      f"{spec['conductor']}")
    # Conductor unstated in the description. One candidate is safe to use and
    # say so; two that disagree is a real ambiguity and must not be guessed.
    if len(hits) == 1:
        return hits[0], (f"description does not say Al or Cu; the table has "
                         f"only {hits[0].get('conductor')}")
    ods = {TL.norm_num(r.get("od_mm")) for r in hits}
    if len(ods) == 1:
        return hits[0], "description does not say Al or Cu; both agree"
    return None, ("description does not say Al or Cu and the table gives "
                  "different diameters for each")


def resolve_od(spec, client_cell, od_rows, armour="armoured"):
    """Decide the diameter to select on.

    PRECEDENCE: the diameter reference master (`cable_od`) FIRST, then the
    client's own note as a fallback, then nothing.

    The master wins on the user's standing instruction (2026-07-27): *"I always
    want you to use the details as per our outer diameter reference master
    sheet."* It is the team's own controlled document, checked once and reused
    across every job, where a client's free-text note is written per enquiry by
    someone with no stake in the gland. Note this is the OPPOSITE of the
    client-first rule that governs panel costing -- there the client names
    components we must quote; here they are quoting a physical measurement the
    team already holds authoritatively.

    Where BOTH sources have a diameter and they disagree, the master is used
    and the disagreement is reported -- never silently dropped.

    Returns a dict:
        od_nominal  the diameter
        od_select   what we actually select on = nominal + tolerance
        source      'master' | 'client' | None
        basis       one line saying where it came from
        hole_mm     a client-stated gland hole, carried as a FLAG only
        confidence  100 for the master, 90 for the client's note as fallback
    """
    c_od, c_tol, hole = parse_client_od(client_cell)
    row, note = _od_table_lookup(od_rows, spec, armour)

    if row is not None:
        t_od = float(row["od_mm"])
        t_tol = float(row["od_tol_mm"]) if row.get("od_tol_mm") else None
        sel = t_od + (t_tol or 0)
        tol_txt = f"+{TL.norm_num(t_tol)}" if t_tol else ""
        basis = (f"OD master {TL.norm_num(row.get('size_mm2'))}sqmm x "
                 f"{TL.norm_num(row.get('cores'))}C "
                 f"{row.get('conductor') or ''} = {TL.norm_num(t_od)}"
                 f"{tol_txt}={TL.norm_num(sel)}mm").replace("  ", " ")
        if note:
            basis += f" ({note})"
        conf = 100
        if c_od is not None and TL.norm_num(c_od) != TL.norm_num(t_od):
            conf = 75
            basis += (f" -- NOTE client says {TL.norm_num(c_od)}mm; used the "
                      "OD master")
        return {
            "od_nominal": t_od, "od_select": sel, "od_tol": t_tol,
            "source": "master", "hole_mm": hole, "confidence": conf,
            "basis": basis,
        }

    if c_od is not None:
        sel = c_od + (c_tol or 0)
        tol_txt = f"+{TL.norm_num(c_tol)}" if c_tol else ""
        return {
            "od_nominal": c_od, "od_select": sel, "od_tol": c_tol,
            "source": "client", "hole_mm": hole, "confidence": 90,
            "basis": (f"client note {TL.norm_num(c_od)}{tol_txt}="
                      f"{TL.norm_num(sel)}mm -- not in the OD master ({note})"),
        }

    return {
        "od_nominal": None, "od_select": None, "od_tol": None,
        "source": None, "hole_mm": hole, "confidence": None,
        "basis": f"no cable diameter available -- {note}, and the client's "
                 "note gives none either",
    }


# ---------------------------------------------------------------------------
# 3b. The team's own answer, if they have already given one
# ---------------------------------------------------------------------------
# `gland_map` holds the End Termination Kit master's columns G-J: for this
# cable, which gland, per kind. Where it has an entry, that IS the answer --
# looked up, not derived. The band search below survives for cables the sheet
# does not carry, and for makers it does not cover.
#
# User decision, 2026-07-30: the sheet's code stands as printed, with NO
# tolerance added. The team assigned each gland against the nominal diameter
# themselves; re-deriving on nominal + tolerance would up-size roughly half the
# rows and overwrite the judgment the sheet exists to record.
#
# classify_gland's kind -> the sheet's column. 'unarmoured' maps to WP because
# that is where the sheet puts the unarmoured weatherproof codes (MCW ... UN);
# the armour half of the key keeps the two apart. 'flameproof-IIC' is
# deliberately ABSENT: the sheet's flameproof column is the IIA/IIB range
# throughout, so a IIC line has no mapped answer and must fall through to the
# band search rather than be answered with the wrong certification.
KIND_TO_MAP = {
    "flameproof": "FLP",
    "weatherproof": "WP",
    "dc-medium": "DC",
    "sc-medium": "SC",
    "unarmoured": "WP",
}


def lookup_gland_map(spec, armour, kind, map_rows, gland_brand=None):
    """The team's assignment for this cable and kind. -> (row, why-not).

    Matches the cable the same way `_od_table_lookup` does, including the
    conductor rule: stated conductor must match; unstated is accepted only when
    the candidates agree on one answer. A disagreement is a real ambiguity and
    returns nothing rather than a coin-flip.
    """
    want = KIND_TO_MAP.get(kind)
    if want is None:
        return None, f"no mapped column for a {kind} gland"
    if not spec:
        return None, "cable size/cores not readable from the description"
    hits = [r for r in map_rows
            if TL.norm_text(r.get("gland_kind")) == want
            and TL.norm_num(r.get("cores")) == TL.norm_num(spec["cores"])
            and TL.norm_num(r.get("size_mm2")) == TL.norm_num(spec["size_mm2"])
            and TL.norm_text(r.get("armour")) == TL.norm_text(armour)]
    if gland_brand:
        hits = [r for r in hits
                if TL.norm_text(r.get("gland_brand")) == TL.norm_text(gland_brand)]
    hits = _newest(hits)
    if not hits:
        return None, "this cable is not in the End Termination Kit master"
    if spec.get("conductor"):
        exact = [r for r in hits
                 if TL.norm_text(r.get("conductor")) == spec["conductor"]]
        if exact:
            return exact[0], None
        return None, (f"the master has this cable but not in "
                      f"{spec['conductor']}")
    if len(hits) == 1:
        return hits[0], None
    codes = {TL.norm_code(r.get("resolved_code")) for r in hits}
    if len(codes) == 1:
        return hits[0], None
    return None, ("description does not say Al or Cu and the master maps them "
                  "to different glands")


def mapped_catalog_row(map_row, catalog, thread=None):
    """The catalog row (hence the price) behind a gland_map entry.

    The mapping stores the resolved product code, so this is a code lookup, not
    a search. One code can carry up to three prices -- inch / metric / NPT --
    so the thread ranking still applies here exactly as it does after a band
    search; they are three orderable parts, not a discount ladder.
    """
    if not map_row:
        return None
    code = TL.norm_code(map_row.get("resolved_code")
                        or map_row.get("product_code"))
    rows = [g for g in catalog if TL.norm_code(g.get("product_code")) == code]
    if not rows:
        return None
    priced = [g for g in rows if g.get("rate") is not None]
    pool = priced or rows
    return sorted(pool, key=lambda r: _rank_thread(r, thread or THREAD_DEFAULT))[0]


# ---------------------------------------------------------------------------
# 4. Which gland fits
# ---------------------------------------------------------------------------
# A code like MCF 01A is the same OD band as MCF 01 with a different entry
# thread. The plain code is the answer; the A version belongs in the remark.
_A_VARIANT_RE = re.compile(r"\d+A$")


def is_a_variant(code):
    return bool(_A_VARIANT_RE.search(TL.norm_code(code)))


# ---------------------------------------------------------------------------
# Entry thread
# ---------------------------------------------------------------------------
# One gland code carries up to THREE prices -- inch (ET), metric and NPT -- and
# they are different orderable parts, not a discount ladder. MCF 07 is
# 1708 / 1759 / 1831.
#
# **ET is the default** (user, 2026-07-27). Metric or NPT is used ONLY when an
# input actually says so. Which thread is correct is a property of the tapped
# hole in the equipment the cable enters -- a site fact that nothing in a cable
# description can tell you -- so it is read, never inferred.
THREAD_DEFAULT = "ET"

# Read from the row's own text. Ordered: the most explicit wins.
_THREAD_SIGNALS = [
    ("NPT", r"\bNPT\b"),
    ("METRIC", r"\bMETRIC\b|\bMETRIC\s*THREAD\b|\bM\d{2}\b"),
    ("ET", r"\bET\b|\bBSP\b|\bENTRY\s*THREAD\s*ET\b|\bINCH\b"),
]


def detect_thread(text):
    """-> (standard, the words that said so) or (None, None).

    Reads the client's own wording. `M20`/`M40` count as a metric statement --
    a stated metric thread SIZE is a statement of the standard.
    """
    t = TL.norm_text(text)
    if not t:
        return (None, None)
    for std, pat in _THREAD_SIGNALS:
        m = re.search(pat, t)
        if m:
            return (std, m.group(0).strip())
    return (None, None)


def _rank_thread(row, want=THREAD_DEFAULT):
    """Rank a catalog row by how well its thread matches what was asked for.

    NOT a filter. Six of the eleven gland ranges print no price at all in any
    given standard -- the whole medium-duty range is inch-only, one range is
    NPT-only, the flange range has no thread. Filtering would return "no gland
    found" for parts that are in the book and priced. So: rank, take the best
    available, and ALWAYS report which thread the price belongs to.
    """
    std = TL.norm_text(row.get("thread_standard"))
    if std == TL.norm_text(want):
        return 0
    # After the requested one, fall back in the order the book itself is
    # priced: inch is the base column, then metric, then NPT.
    return {"ET": 1, "METRIC": 2, "NPT": 3, "PG": 4, "NA": 5}.get(std, 6)


def _candidates(catalog, od, families, brand):
    """Rows of ONE brand, in one of ITS families, whose band contains `od`.

    Both filters are load-bearing. The master holds two gland brands, and a
    band-only match would happily answer a Metal Craft question with a Braco
    price. Brand slices never cross.
    """
    want = {TL.norm_text(f) for f in families}
    b = TL.norm_text(brand)
    return [g for g in catalog
            if TL.norm_text(g.get("brand")) == b
            and TL.norm_text(g.get("product_family")) in want
            and TL.band_contains(od, g.get("od_min_mm"), g.get("od_max_mm"))]


def _choose(rows, od, thread=THREAD_DEFAULT):
    """Pick one gland from the rows whose band contains `od`.

    Two tie-breaks, both DERIVED FROM the team's own picks, not assumed:

    * Bands abut (12-16.5, then 16.5-18.5), so a diameter landing exactly on
      the join sits in two of them. The LOWER band wins: a band printed
      "37-41" means "fits up to 41". Confirmed against OD 16.5 -> MCF 01S and
      OD 20 -> MCF 02, both matching the team.
    * The plain code beats its A variant (MCF 01 Rs 529 over MCF 01A Rs 561).
    """
    if not rows:
        return None, []
    on_join = (any(float(g["od_max_mm"]) == od for g in rows)
               and any(float(g["od_min_mm"]) == od for g in rows))
    pool = [g for g in rows if float(g["od_max_mm"]) == od] if on_join else rows
    plain = [g for g in pool if not is_a_variant(g.get("product_code"))]
    pool = plain or pool
    by_code = {}
    for g in pool:
        by_code.setdefault(TL.norm_code(g["product_code"]), []).append(g)
    # Cheapest code, then its best-ranked thread. Price is the tie-break of
    # last resort and it agrees with "plain beats A" on every row of the book.
    best_code = min(
        by_code.values(),
        key=lambda gs: (min((g["rate"] for g in gs if g.get("rate") is not None),
                            default=float("inf")),
                        TL.norm_code(gs[0]["product_code"])))
    priced = [g for g in best_code if g.get("rate") is not None]
    return (sorted(priced or best_code, key=lambda r: _rank_thread(r, thread))[0],
            pool)


def select_gland(od_select, od_nominal, families, catalog, brand=DEFAULT_BRAND,
                 thread=THREAD_DEFAULT):
    """-> (primary, alternate, notes[]).

    `primary` is the gland for the selection diameter (nominal + tolerance).
    `alternate` is the gland for the nominal diameter alone, when it differs --
    the cheaper option, shown so the estimator can see the cost of the
    tolerance rather than having it silently spent for them.
    """
    notes = []
    if od_select is None:
        return None, None, ["no diameter to select on"]
    if isinstance(families, str):
        families = [families]

    rows = _candidates(catalog, od_select, families, brand)
    primary, pool = _choose(rows, od_select, thread)
    if primary is None:
        return None, None, [
            f"no {brand} gland in the {'/'.join(families)} range covers "
            f"{TL.norm_num(od_select)} mm"]

    if len({TL.norm_code(g["product_code"]) for g in pool}) > 1:
        others = sorted({g["product_code"] for g in pool}
                        - {primary["product_code"]})
        notes.append("more than one gland covers this diameter ("
                     + ", ".join(others) + ")")
    if (any(float(g["od_max_mm"]) == od_select for g in rows)
            and any(float(g["od_min_mm"]) == od_select for g in rows)):
        notes.append(f"{TL.norm_num(od_select)} mm sits exactly on the join "
                     "between two ranges; took the lower")
    if primary.get("rate") is None:
        notes.append("this gland is listed but the price list does not price it")
    # The asked-for thread is not always printed for that part. Say so rather
    # than quoting a different orderable part without comment.
    if TL.norm_text(primary.get("thread_standard")) != TL.norm_text(thread):
        notes.append(f"no {thread} price printed for this gland; used "
                     f"{primary.get('thread_standard')}")

    alternate = None
    if od_nominal is not None and od_nominal != od_select:
        alt, _ = _choose(
            _candidates(catalog, od_nominal, families, brand), od_nominal,
            thread)
        if alt is not None and TL.norm_code(alt["product_code"]) \
                != TL.norm_code(primary["product_code"]):
            alternate = alt
    return primary, alternate, notes


# ---------------------------------------------------------------------------
# 5. The shroud that goes on that gland
# ---------------------------------------------------------------------------
# A shroud is a separate line on the team's own sheet -- counted, discounted and
# quoted on its own -- so it is a separate catalog row here too, not a column on
# the gland. Once the gland is chosen the shroud follows from it deterministically:
#
#   * the coded ranges (weatherproof, flameproof, unarmoured) print a shroud
#     against each gland code, carried in `fits_code`;
#   * the medium-duty ranges print no part numbers at all, so their shrouds are
#     identified by gland size -- one shroud per size, serving both the SC and
#     the DC range.
#
# Verified across the End Termination Kit master: all 46 gland codes it assigns
# have a shroud, and all 15 medium-duty sizes do.
SHROUD_FAMILY_SUFFIX = " - PVC shroud"

# Both medium-duty ranges share one shroud family, keyed on size.
_MEDIUM_DUTY_SHROUD = "MEDIUM DUTY" + SHROUD_FAMILY_SUFFIX


def select_shroud(gland_row, catalog, brand=DEFAULT_BRAND):
    """-> (shroud_row, note). Never guesses; returns None with a reason.

    Takes the CHOSEN gland, not the cable -- whatever picked the gland (the
    team's mapping or the band search), the shroud follows the same part.
    """
    if gland_row is None:
        return None, "no gland chosen, so no shroud"
    b = TL.norm_text(brand)
    shrouds = [s for s in catalog
               if TL.norm_text(s.get("item_class")) == "SHROUD"
               and TL.norm_text(s.get("brand")) == b]
    if not shrouds:
        return None, f"{brand} lists no shrouds"

    code = TL.norm_code(gland_row.get("product_code"))
    hits = [s for s in shrouds if TL.norm_code(s.get("fits_code")) == code]
    how = "printed against this gland code"

    if not hits:
        # Medium duty: no part numbers on either side, so the size is the link.
        fam = TL.norm_text(gland_row.get("product_family"))
        size = gland_row.get("gland_size_mm")
        if "MEDIUM DUTY" in fam and size is not None:
            md_fam = TL.norm_text(_MEDIUM_DUTY_SHROUD)
            hits = [s for s in shrouds
                    if TL.norm_text(s.get("product_family")) == md_fam
                    and TL.norm_num(s.get("gland_size_mm")) == TL.norm_num(size)]
            how = f"medium-duty shroud for a {TL.norm_num(size)} mm gland"
    if not hits:
        return None, (f"no shroud listed against "
                      f"{gland_row.get('product_code')} in this price list")

    hits = _newest(hits)
    # Same thread story as the gland: one shroud can be printed at more than one
    # standard. Prefer a priced row, then rank.
    priced = [s for s in hits if s.get("rate") is not None]
    pool = priced or hits
    shroud = sorted(pool, key=lambda s: (TL.norm_code(s.get("product_code"))))[0]
    if shroud.get("rate") is None:
        how += "; listed but this document does not price it"
    return shroud, how


def thread_label(row):
    std = TL.norm_text(row.get("thread_standard"))
    size = str(row.get("thread_size") or "").strip()
    if std in ("", "NA"):
        return "-"
    return f"{std} {size}".strip()


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------
def _selftest():
    checks, failed = 0, []

    def eq(got, want, label):
        nonlocal checks
        checks += 1
        if got != want:
            failed.append(f"{label}: got {got!r}, want {want!r}")

    def ok(cond, label):
        nonlocal checks
        checks += 1
        if not cond:
            failed.append(label)

    # --- the cable in the description ------------------------------------
    eq(parse_cable_spec("3.5C X 95 SQ.MM AL CABLE DC FLP GLAND"),
       {"cores": 3.5, "size_mm2": 95, "conductor": "AL"}, "spec 3.5C AL")
    eq(parse_cable_spec("3C X 1.5 SQ.MM CU CABLE GLAND DC FLP"),
       {"cores": 3, "size_mm2": 1.5, "conductor": "CU"}, "spec 3C CU")
    eq(parse_cable_spec("3C X 2.5 SQ.MM CABLE GLAND DC FLP GLAND"),
       {"cores": 3, "size_mm2": 2.5, "conductor": None}, "conductor unstated")
    eq(parse_cable_spec("3.5C X 185SQ.MM CABLE GLAND DC WP GLAND"),
       {"cores": 3.5, "size_mm2": 185, "conductor": None}, "no space before SQ.MM")
    eq(parse_cable_spec("12C X 1.5 SQ.MM CU CABLE GLAND"),
       {"cores": 12, "size_mm2": 1.5, "conductor": "CU"}, "spec 12C")
    eq(parse_cable_spec("95Sqmm X 3.5C Al. Armoured Cable"),
       {"cores": 3.5, "size_mm2": 95, "conductor": "AL"}, "size-first word order")
    eq(parse_cable_spec("PVC WIRE TAPE"), None, "not a cable")
    eq(parse_cable_spec("ALLUMINIUM LUG , RING TYPE, 240 MM"), None, "lug is not a cable")

    # --- which gland is being asked for ----------------------------------
    # The trap: every line says "DC FLP" / "DC WP". DC must not win.
    c = classify_gland("3.5C X 95 SQ.MM AL CABLE DC FLP GLAND")
    eq(c["families"], ["FLAMEPROOF IIA/IIB IP66"], "DC FLP -> flameproof, not DC")
    eq(c["gas_group"], "IIA-IIB", "FLP defaults to IIA/IIB")
    ok(c["assumed"], "an unstated gas group must be declared")
    c = classify_gland("3.5C X 120 SQ.MM AL CABLE GLAND DC WP GLAND")
    eq(c["families"], ["WEATHERPROOF ARMOURED IP66"],
       "DC WP -> weatherproof, not DC")
    eq(classify_gland("CABLE GLAND IIC FLP")["families"],
       ["FLAMEPROOF IIC IP66"], "IIC beats plain FLP")
    ok(not classify_gland("CABLE GLAND IIC FLP")["assumed"],
       "a stated gas group is not an assumption")
    eq(classify_gland("2.5 SQMM 3C DC GLAND")["families"],
       ["DC MEDIUM DUTY IP65"], "bare DC -> medium duty")
    eq(classify_gland("2.5 SQMM 3C SC GLAND")["families"],
       ["SC MEDIUM DUTY IP55"], "bare SC -> medium duty")
    # Unarmoured / flexible cannot take an armoured gland.
    eq(classify_gland("4C X 4 SQ.MM CU FLEXIBLE CABLE WP GLAND")["families"],
       ["DC UNARMOURED WEATHERPROOF IP66"], "flexible -> unarmoured range")
    eq(classify_gland("4C X 4 SQ.MM UNARMOURED CABLE GLAND")["armour"],
       "unarmoured", "unarmoured cable -> unarmoured gland")
    ok(classify_gland("UNARMOURED CABLE FLP GLAND")["undecidable"],
       "no unarmoured flameproof range exists; must not silently substitute")
    eq(classify_gland("PVC WIRE TAPE"), None, "not a gland at all")
    eq(is_gland_line("3C X 1.5 CABLE GLAND DC FLP"), True, "gland token")
    eq(is_gland_line("COPPER RING LUGS, 16MM"), False, "lug is not a gland line")
    eq(parse_cable_spec("3C × 2.5 sq.mm Cu"),
       {"cores": 3, "size_mm2": 2.5, "conductor": "CU"}, "multiplication sign = X")
    eq((classify_gland("set (double-compression gland + lugs)") or {}).get("label"),
       "double compression", "hyphenated double-compression")

    # --- the same description resolves to different families per brand ----
    # The master holds two gland brands whose family names have nothing in
    # common. One brand's names must never be used to look up another's rows.
    eq(classify_gland("3.5C X 95 AL CABLE DC FLP GLAND", brand="BRACO")["families"],
       ["DC NICKEL-PLATED BRASS, ARMOURED, FLAMEPROOF"],
       "Braco flameproof has its own family name")
    ok(not set(classify_gland("DC FLP GLAND", brand="BRACO")["families"])
       & set(classify_gland("DC FLP GLAND")["families"]),
       "two brands' family names must not overlap")
    # Braco's book has no IIC range: say so, never substitute the plain one.
    c = classify_gland("CABLE GLAND IIC FLP", brand="BRACO")
    eq(c["families"], [], "Braco has no IIC range")
    ok(c["undecidable"], "a missing range must be reported, not substituted")

    # --- the client's diameter cell ---------------------------------------
    eq(parse_client_od("Make - Polycab, Dia-34.5 +/- 3"), (34.5, 3.0, None),
       "dia with tolerance")
    eq(parse_client_od("Make - Polycab, Dia-13 +/- 2"), (13.0, 2.0, None),
       "dia small")
    eq(parse_client_od("Make - Polycab, Dia-50.5 +/- 3"), (50.5, 3.0, None),
       "dia decimal")
    eq(parse_client_od("Dia-31"), (31.0, None, None), "dia without tolerance")
    # The U+FFFD trap, in the client cell as well as the reference sheet.
    eq(parse_client_od("Dia-34.5 � 3"), (34.5, 3.0, None),
       "damaged +/- glyph still parses")
    eq(parse_client_od("Dia-34.5 ± 3"), (34.5, 3.0, None), "real +/- sign")
    # A stated gland hole is a FLAG. It must never come back as a diameter.
    eq(parse_client_od("Make - Polycab, Gland Hole - 63MM"), (None, None, 63.0),
       "gland hole is not a diameter")
    eq(parse_client_od("Make - Polycab, Please check in Polycab Catalogue"),
       (None, None, None), "no diameter stated")
    eq(parse_client_od(None), (None, None, None), "empty cell")

    # --- selection, against a miniature of the real book ------------------
    def g(code, lo, hi, rate, thread="METRIC", size="M20",
          fam="FLAMEPROOF IIA/IIB IP66", brand="METAL CRAFT"):
        return {"product_code": code, "od_min_mm": lo, "od_max_mm": hi,
                "rate": rate, "thread_standard": thread, "thread_size": size,
                "product_family": fam, "item_class": "GLAND", "brand": brand}

    cat = [g("MCF 01S", 12, 16.5, 464), g("MCF 01", 16.5, 18.5, 529),
           g("MCF 01A", 16.5, 18.5, 561, size="M25"),
           g("MCF 02", 18.5, 20, 669), g("MCF 02A", 18.5, 20, 701),
           g("MCF 03", 20, 23, 755)]

    # The tolerance rule: size on nominal + tolerance, show nominal as alternate.
    p, a, _ = select_gland(17, 15, "FLAMEPROOF IIA/IIB IP66", cat)
    eq((p["product_code"], p["rate"]), ("MCF 01", 529), "15+2 -> MCF 01")
    eq((a["product_code"], a["rate"]), ("MCF 01S", 464), "nominal 15 shown as alternate")

    # Boundary -> lower band. Confirmed against the team on both of these.
    p, _, n = select_gland(16.5, 14.5, "FLAMEPROOF IIA/IIB IP66", cat)
    eq(p["product_code"], "MCF 01S", "16.5 on a join -> lower band")
    ok(any("join" in x for x in n), "a boundary hit must be reported")
    p, _, _ = select_gland(20, 18, "FLAMEPROOF IIA/IIB IP66", cat)
    eq(p["product_code"], "MCF 02", "20 on a join -> lower band")

    # Plain code beats its A variant.
    p, _, _ = select_gland(17, 17, "FLAMEPROOF IIA/IIB IP66", cat)
    eq(p["product_code"], "MCF 01", "plain code beats the A variant")
    eq(is_a_variant("MCF 01A"), True, "01A is an A variant")
    eq(is_a_variant("MCF 011S"), False, "011S is not an A variant")
    eq(is_a_variant("MCF IIC 010A"), True, "IIC 010A is an A variant")

    # No alternate when the tolerance did not change the answer.
    p, a, _ = select_gland(15, 13, "FLAMEPROOF IIA/IIB IP66", cat)
    eq(a, None, "no alternate when both diameters give the same gland")

    # Off the end of the range: say so, never stretch the nearest band.
    p, _, n = select_gland(500, 500, "FLAMEPROOF IIA/IIB IP66", cat)
    eq(p, None, "no gland covers 500 mm")
    ok(any("covers 500 mm" in x for x in n),
       "must say no gland fits, naming the brand and the range")

    # Thread preference is a RANK, not a filter -- an inch-only part must
    # still be priced. This is what would have broken six of eleven ranges.
    et_only = [g("~SCMED-25", 12, 16.5, 75, thread="ET", size='3/4"',
                 fam="SC MEDIUM DUTY IP55")]
    p, _, _ = select_gland(15, 15, "SC MEDIUM DUTY IP55", et_only)
    eq((p["product_code"], p["rate"]), ("~SCMED-25", 75), "inch-only part still prices")
    eq(thread_label(p), 'ET 3/4"', "thread named on the row")
    mixed = [g("MCX 01", 12, 16.5, 400, thread="ET", size='3/4"'),
             g("MCX 01", 12, 16.5, 420, thread="METRIC", size="M20"),
             g("MCX 01", 12, 16.5, 440, thread="NPT", size='1/2"')]
    # ET is the DEFAULT -- metric is taken only when an input says so.
    p, _, _ = select_gland(15, 15, "FLAMEPROOF IIA/IIB IP66", mixed)
    eq(p["rate"], 400, "ET is the default thread")
    p, _, _ = select_gland(15, 15, "FLAMEPROOF IIA/IIB IP66", mixed,
                           thread="METRIC")
    eq(p["rate"], 420, "metric when asked for")
    p, _, _ = select_gland(15, 15, "FLAMEPROOF IIA/IIB IP66", mixed,
                           thread="NPT")
    eq(p["rate"], 440, "NPT when asked for")
    # Asking for a thread the part does not carry falls back AND says so.
    p, _, n = select_gland(15, 15, "SC MEDIUM DUTY IP55", et_only,
                           thread="METRIC")
    eq(p["rate"], 75, "falls back when the asked-for thread is not printed")
    ok(any("no METRIC price printed" in x for x in n),
       "a thread fallback must be reported")

    # --- reading the thread out of the client's own words ----------------
    eq(detect_thread("Make - Polycab, Metric thread")[0], "METRIC",
       "the word metric")
    eq(detect_thread("FLP Stopping Plug 19 mm | Metric thread")[0], "METRIC",
       "metric stated in a remarks cell")
    eq(detect_thread("gland with M40 entry")[0], "METRIC",
       "a stated metric SIZE states the standard")
    eq(detect_thread('1 1/4" NPT required')[0], "NPT", "NPT stated")
    eq(detect_thread("BSP entry thread")[0], "ET", "BSP is the inch column")
    eq(detect_thread("3.5C X 95 SQ.MM AL CABLE DC FLP GLAND")[0], None,
       "an ordinary description states no thread")
    eq(detect_thread(""), (None, None), "empty says nothing")
    # M20 must not be read out of a cable size or a code.
    eq(detect_thread("COPPER LUG RING TYPE 2.5MM")[0], None,
       "a lug size is not a thread")

    # A second brand's gland must never answer the first brand's question,
    # even when its band fits and its price is lower.
    two_brands = cat + [g("BRC 9", 12, 16.5, 99,
                          fam="DC NICKEL-PLATED BRASS, ARMOURED, FLAMEPROOF",
                          brand="BRACO")]
    p, _, _ = select_gland(15, 15, "FLAMEPROOF IIA/IIB IP66", two_brands,
                           brand="METAL CRAFT")
    eq(p["product_code"], "MCF 01S", "a Braco gland must not answer for Metal Craft")
    p, _, _ = select_gland(15, 15, ["DC NICKEL-PLATED BRASS, ARMOURED, FLAMEPROOF"],
                           two_brands, brand="BRACO")
    eq(p["product_code"], "BRC 9", "asked for Braco, got Braco")

    # A listed-but-unpriced gland is a real answer, not a missing part.
    unpriced = [g("MCF 99", 12, 16.5, None)]
    p, _, n = select_gland(15, 15, "FLAMEPROOF IIA/IIB IP66", unpriced)
    eq(p["product_code"], "MCF 99", "unpriced gland is still the right gland")
    ok(any("does not price it" in x for x in n), "unpriced must be reported")

    # --- diameter resolution ----------------------------------------------
    od_rows = [
        {"cores": 3.5, "size_mm2": 95, "conductor": "AL", "armour": "armoured",
         "od_mm": 34.5, "od_tol_mm": 3},
        {"cores": 4, "size_mm2": 16, "conductor": "CU", "armour": "armoured",
         "od_mm": 20, "od_tol_mm": 2},
    ]
    # The OD master is the authority; the client's note is only a fallback.
    r = resolve_od(parse_cable_spec("3.5C X 95 SQ.MM AL CABLE DC FLP GLAND"),
                   "Make - Polycab, Dia-34.5 +/- 3", od_rows)
    eq((r["od_nominal"], r["od_select"], r["source"], r["confidence"]),
       (34.5, 37.5, "master", 100), "the OD master wins")
    r = resolve_od(parse_cable_spec("4C X 16 SQ.MM CU CABLE GLAND DC FLP"),
                   "Make - Polycab, Please check in Polycab Catalogue", od_rows)
    eq((r["od_nominal"], r["od_select"], r["source"], r["confidence"]),
       (20, 22, "master", 100), "master used when the client gives nothing")
    # Client note used ONLY where the master does not carry the cable.
    r = resolve_od(parse_cable_spec("6C X 1.5 SQ.MM CU CABLE GLAND DC FLP"),
                   "Make - Polycab, Dia-15.5 +/- 2", od_rows)
    eq((r["od_nominal"], r["od_select"], r["source"], r["confidence"]),
       (15.5, 17.5, "client", 90), "falls back to the client's note")
    ok("not in the OD master" in r["basis"], "the fallback must say why")
    # Disagreement: master wins, and the client's figure is REPORTED.
    r = resolve_od(parse_cable_spec("3.5C X 95 SQ.MM AL CABLE DC FLP GLAND"),
                   "Make - Polycab, Dia-31 +/- 2", od_rows)
    eq((r["od_nominal"], r["source"]), (34.5, "master"),
       "master wins a disagreement")
    ok("client says 31mm" in r["basis"], "a disagreement must be reported")
    eq(r["confidence"], 75, "a disagreement lowers confidence")
    r = resolve_od(parse_cable_spec("5C X 6 SQ.MM CU CABLE GLAND DC FLP"),
                   "Make - Polycab, Please check in Polycab Catalogue", od_rows)
    eq((r["od_select"], r["source"]), (None, None), "no diameter anywhere")
    ok("no cable diameter" in r["basis"], "must say why there is no diameter")
    # A gland hole is carried as a flag and never as a diameter.
    r = resolve_od(parse_cable_spec("3.5C X 120 SQ.MM AL CABLE GLAND DC WP"),
                   "Make - Polycab, Gland Hole - 63MM", od_rows)
    eq(r["hole_mm"], 63.0, "gland hole carried as a flag")
    eq(r["od_select"], None, "gland hole must not become a diameter")
    # Conductor unstated, one candidate -> usable, and it says so.
    r = resolve_od({"cores": 4, "size_mm2": 16, "conductor": None},
                   None, od_rows)
    eq(r["od_select"], 22, "one candidate is usable with the conductor unstated")
    ok("does not say Al or Cu" in r["basis"], "the assumption must be declared")
    # Conductor unstated, two candidates that disagree -> refuse.
    both = od_rows + [{"cores": 4, "size_mm2": 16, "conductor": "AL",
                       "armour": "armoured", "od_mm": 24, "od_tol_mm": 2}]
    r = resolve_od({"cores": 4, "size_mm2": 16, "conductor": None}, None, both)
    eq(r["od_select"], None, "ambiguous conductor must not be guessed")
    # Armour is part of the key -- a flexible cable is a different diameter.
    r = resolve_od({"cores": 3.5, "size_mm2": 95, "conductor": "AL"},
                   None, od_rows, armour="unarmoured")
    eq(r["od_select"], None, "armoured diameter must not be used for flexible")

    # --- newest reference wins --------------------------------------------
    # The same cable from two reference documents. The End Termination Kit
    # master (2026-07-30) supersedes the older sheet, and it is a different
    # gland -- 34.5 lands in MCF 07's 33-37 band, 37.2 does not.
    two = [{"cores": 3.5, "size_mm2": 95, "conductor": "AL",
            "armour": "armoured", "od_mm": 34.5, "od_tol_mm": 3,
            "effective_date": "2026-07-27"},
           {"cores": 3.5, "size_mm2": 95, "conductor": "AL",
            "armour": "armoured", "od_mm": 37.2, "od_tol_mm": None,
            "effective_date": "2026-07-30"}]
    r = resolve_od({"cores": 3.5, "size_mm2": 95, "conductor": "AL"}, None, two)
    eq(r["od_nominal"], 37.2, "newest reference wins")
    eq(r["od_select"], 37.2, "no tolerance printed -> nothing added")
    # Order of the rows must not change the answer.
    r2 = resolve_od({"cores": 3.5, "size_mm2": 95, "conductor": "AL"}, None,
                    list(reversed(two)))
    eq(r2["od_nominal"], 37.2, "newest wins regardless of row order")

    # --- the team's own mapping -------------------------------------------
    gmap = [
        {"cores": 3.5, "size_mm2": 95, "conductor": "AL", "armour": "armoured",
         "gland_brand": "METAL CRAFT", "gland_kind": "FLP",
         "product_code": "MCF 08", "resolved_code": "MCF 08",
         "effective_date": "2026-07-30"},
        {"cores": 3.5, "size_mm2": 95, "conductor": "AL", "armour": "armoured",
         "gland_brand": "METAL CRAFT", "gland_kind": "WP",
         "product_code": "MCW 08", "resolved_code": "MCW 08",
         "effective_date": "2026-07-30"},
        {"cores": 3.5, "size_mm2": 95, "conductor": "AL", "armour": "armoured",
         "gland_brand": "METAL CRAFT", "gland_kind": "SC",
         "gland_size_mm": 38, "resolved_code": '~SCMEDIUMDUTYIP55-38MM-1.1/2"',
         "effective_date": "2026-07-30"},
    ]
    spec95 = {"cores": 3.5, "size_mm2": 95, "conductor": "AL"}
    row, why = lookup_gland_map(spec95, "armoured", "flameproof", gmap)
    eq((row or {}).get("resolved_code"), "MCF 08", "mapped flameproof gland")
    row, why = lookup_gland_map(spec95, "armoured", "weatherproof", gmap)
    eq((row or {}).get("resolved_code"), "MCW 08", "mapped weatherproof gland")
    row, why = lookup_gland_map(spec95, "armoured", "sc-medium", gmap)
    eq((row or {}).get("gland_size_mm"), 38, "mapped SC gland is a size")
    # One cable, four different right answers -- the kind is part of the key.
    ok(lookup_gland_map(spec95, "armoured", "flameproof", gmap)[0]
       is not lookup_gland_map(spec95, "armoured", "weatherproof", gmap)[0],
       "each kind must resolve to its own answer")
    # IIC has no mapped column: the sheet's flameproof column is IIA/IIB
    # throughout, so a IIC line must fall through, never borrow the IIA/IIB code.
    row, why = lookup_gland_map(spec95, "armoured", "flameproof-IIC", gmap)
    eq(row, None, "IIC must not be answered from the IIA/IIB column")
    ok("no mapped column" in why, "and it must say why")
    # Armour is part of the key.
    row, why = lookup_gland_map(spec95, "unarmoured", "flameproof", gmap)
    eq(row, None, "armoured mapping must not answer for an unarmoured cable")
    # A cable the sheet does not carry falls through to the band search.
    row, why = lookup_gland_map({"cores": 5, "size_mm2": 6, "conductor": "CU"},
                                "armoured", "flameproof", gmap)
    eq(row, None, "unmapped cable must fall through")
    ok("not in the End Termination Kit master" in why, "and say so")
    # Brand slices never cross.
    row, why = lookup_gland_map(spec95, "armoured", "flameproof", gmap,
                                gland_brand="BRACO")
    eq(row, None, "Metal Craft's mapping must not answer for Braco")

    # --- the shroud follows the gland -------------------------------------
    cat_s = [
        {"brand": "METAL CRAFT", "item_class": "GLAND", "product_code": "MCF 07",
         "product_family": "FLAMEPROOF IIA/IIB IP66", "rate": 1759},
        {"brand": "METAL CRAFT", "item_class": "SHROUD", "product_code": "PVC 07",
         "product_family": "FLAMEPROOF IIA/IIB IP66 - PVC shroud",
         "fits_code": "MCF 07", "rate": 58},
        {"brand": "METAL CRAFT", "item_class": "SHROUD",
         "product_code": "~SHROUD-MEDIUMDUTY-38MM",
         "product_family": "MEDIUM DUTY - PVC shroud", "gland_size_mm": 38,
         "rate": 30},
        {"brand": "BRACO", "item_class": "SHROUD", "product_code": "BPVC 07",
         "product_family": "SOMETHING - PVC shroud", "fits_code": "MCF 07",
         "rate": 20},
    ]
    s, how = select_shroud(cat_s[0], cat_s)
    eq((s or {}).get("product_code"), "PVC 07", "shroud found by fits_code")
    ok("printed against this gland" in how, "and says how it was found")
    # Medium duty has no part numbers on either side -- size is the link.
    md = {"brand": "METAL CRAFT", "item_class": "GLAND",
          "product_code": '~SCMEDIUMDUTYIP55-38MM-1.1/2"',
          "product_family": "SC MEDIUM DUTY IP55", "gland_size_mm": 38}
    s, how = select_shroud(md, cat_s)
    eq((s or {}).get("gland_size_mm"), 38, "medium-duty shroud found by size")
    # Brand slices never cross here either.
    s, how = select_shroud(cat_s[0], cat_s, brand="BRACO")
    eq((s or {}).get("product_code"), "BPVC 07", "Braco shroud for a Braco query")
    eq(select_shroud(None, cat_s)[0], None, "no gland -> no shroud")

    print(f"glandlib self-test: {checks - len(failed)}/{checks} passed")
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_selftest())
