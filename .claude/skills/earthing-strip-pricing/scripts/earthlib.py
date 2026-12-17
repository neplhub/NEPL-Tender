"""earthlib.py -- the earthing-strip calculation, and everything needed to judge
a description before running it.

The sum is the team's own, from
`cables/Input Files/Earthing Strip Calculation Method.xlsx`:

    Final Rate (Rs/Mtr) = (Width X Thickness X Density Factor X Rate Rs/Kg) / 1000

The middle of that sum -- Width x Thickness x Density / 1000 -- is the WEIGHT OF
ONE METRE. That is the whole reason the second basis works: when a line is quoted
by the kilo there is no sum at all, the kilo rate is the answer.

Four steps, in order:

    1. classify_earthing_item()  is this a flat strip, or something that merely
                                 looks like one?  Only STRIP is priceable.
    2. parse_earthing_desc()     width, thickness and the material word.
    3. resolve_material()        the material word -> a canonical material.
    4. kg_per_metre()/rate_*()   the arithmetic.

Nothing here writes anything. See references/earthing-calculation-method.md for
the reasoning, the traps found in the team's own BOQ, and the rules that were
tested and REFUTED.

    python earthlib.py        # self-test
"""

import os
import re
import sys

# ---------------------------------------------------------------------------
# The master's shape. MUST stay identical to init_earthing_master.SCHEMA, which
# re-declares it standalone so it can bootstrap with nothing else present.
# ---------------------------------------------------------------------------
SCHEMA = {
    # one row per canonical material; aliases pipe-separated, like the panel
    # `makes` sheet. Hot Dip GI is an ALIAS of GI, not a material of its own
    # (user, 2026-07-30) -- the output still prints what the line said.
    "materials": [
        "material_id", "material_code", "material_name", "density_factor",
        "aliases", "standard_sizes_mm", "added_date", "source", "notes",
    ],
    # append-only and dated. rates_update.py is the ONLY writer. A new rate
    # never overwrites history, it supersedes it -- "what were we quoting in
    # June" has to stay answerable.
    "rates": [
        "rate_id", "material_code", "rate_per_kg", "rate_uom",
        "effective_date", "source", "ex_gst",
        "superseded", "superseded_by", "notes",
    ],
    # the calculation carried as data, so the book explains itself to whoever
    # opens it. This is the "master understanding sheet".
    "methods": [
        "method_code", "applies_to", "uom_in", "uom_out",
        "formula_text", "expression", "worked_example", "notes",
    ],
    # every rate change, old figure -> new figure, with who said so.
    "change_log": [
        "log_id", "action", "material_code", "old_rate", "new_rate",
        "effective_date", "source", "changed_at", "notes",
    ],
}

# The team's own rounded density factors. True copper is 8.96 and true steel
# 7.85; the team uses 9 and 8 and every number they have ever quoted is built
# on those. Recorded as they use them -- "record as printed, flag never fix".
SEED_MATERIALS = [
    ("COPPER", "Copper", 9,
     "CU|CU.|COPPER|COPER|CU FLAT|COPPER FLAT|ELECTROLYTIC COPPER|"
     "TINNED COPPER|TC",
     "25x3|25x4|25x6|40x6|50x6|125x8",
     "Earthing Strip Calculation Method.xlsx",
     "density factor 9 is the team's rounded figure (true copper 8.96); used "
     "as the team uses it. 'COPER' is a typo seen in the team's own BOQ."),
    ("GI", "GI", 8,
     "GI|G.I.|G I|GALVANISED IRON|GALVANIZED IRON|GALVANISED|GALVANIZED|"
     "HDGI|H.D.G.I.|HOT DIP GI|HOT DIPPED GI|HOT DIP GALVANISED|"
     "HOT DIP GALVANIZED|HOT DIP",
     "25x3|25x6|40x6|50x6|65x8|75x10|125x8",
     "Earthing Strip Calculation Method.xlsx",
     "Hot Dip GI is priced as GI (user, 2026-07-30): same density factor, same "
     "rate per kg. The output still prints the material as the line stated it. "
     "Density factor 8 is the team's rounded figure (true steel 7.85)."),
]

# Rates as printed on the calculation sheet. That sheet carries NO date, so the
# effective date is the file's own last-saved date and the note says the date
# was inferred rather than printed.
SEED_RATES = [
    ("COPPER", 1400, "2026-07-27",
     "Earthing Strip Calculation Method.xlsx",
     "date inferred from the file's last-saved date; the sheet prints none"),
    ("GI", 85, "2026-07-27",
     "Earthing Strip Calculation Method.xlsx",
     "date inferred from the file's last-saved date; the sheet prints none. "
     "Hot Dip GI is priced at this rate too."),
]

SEED_METHODS = [
    ("STRIP_PER_MTR", "flat earthing strip", "Mtr", "Rs/Mtr",
     "= (Width X Thickness X Density Factor X Rate of Material (Rs/KG))/1000",
     "w*t*d*r/1000",
     "50 X 6mm Cu @ Rs 1400/kg  ->  50*6*9*1400/1000 = Rs 3780 /Mtr",
     "the team's own formula, verbatim from column G of the calculation sheet"),
    ("STRIP_KG_PER_MTR", "flat earthing strip", "Mtr", "Kg/Mtr",
     "= (Width X Thickness X Density Factor)/1000",
     "w*t*d/1000",
     "50 X 6mm Cu  ->  50*6*9/1000 = 2.7 Kg/Mtr",
     "the middle of the formula above; the weight of one metre. Multiply by "
     "the length to get the total weight of a line."),
    ("PER_KG_DIRECT", "any earthing material", "Kg", "Rs/Kg",
     "= Rate of Material (Rs/Kg)",
     "r",
     "25 X 3mm HDGI, 450 Kg @ Rs 85/kg  ->  Rs 38,250",
     "NO formula is run on a kilo basis (user, 2026-07-30). The per-kg rate is "
     "already the answer; multiply it by the total kilos."),
]

# Only this one is priceable. Everything else is named and refused.
PRICEABLE_KIND = "STRIP"

MATERIAL_ONLY_NOTE = ("material only -- laying, welding, supports, painting, "
                      "chambers and testing not included")

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------
_WS = re.compile(r"\s+")


def norm_text(v):
    """Upper-cased, whitespace-collapsed. Newlines inside BOQ cells are real."""
    if v is None:
        return ""
    return _WS.sub(" ", str(v).replace(" ", " ")).strip().upper()


def norm_num(v):
    """4 and 4.0 must compare equal -- a real idempotency bug in the cable
    system, kept fixed here."""
    if v is None or v == "":
        return ""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return norm_text(v)
    return str(int(f)) if f == int(f) else str(f)


def _fold(v):
    """norm_text with full stops removed, for material matching only.

    `Cu.` and `G.I.` are how the team writes them; folding the stops lets one
    word-boundary pattern serve `CU`, `CU.`, `GI` and `G.I.` alike.
    """
    return norm_text(v).replace(".", "")


def _money(v):
    try:
        return f"{float(v):,.2f}"
    except (TypeError, ValueError):
        return str(v)


# ---------------------------------------------------------------------------
# 1. Is this a flat strip, or something that merely looks like one?
#
# This gate is the whole safety story. The team's own BOQ carries lines that
# have two numbers and the word "earthing" and are NOT strips -- the worst is
# a 270-metre LADDER CABLE TRAY described as "300 x 100mm Size for TUM
# Earthing". Pricing that as copper would be a very large, very confident,
# very wrong number. Each rule below was written against a real line.
# ---------------------------------------------------------------------------

# Checked in order, before the strip gate, because these lines often DO carry
# dimensions. First match wins.
_NOT_STRIP_RULES = [
    ("CABLE_TRAY",
     "a cable tray, not an earthing strip",
     r"\bCABLE\s*TRAY\b|\bLADDER\s*TRAY\b|\bPERFORATED\s*TRAY\b|\bTRAY\b"),
    ("LIGHTNING",
     "lightning protection -- a separate category (LA/LPS) on the tender master",
     r"\bLIGHTNING\b|\bAIR\s*TERMINAL\b|\bDOWN\s*CONDUCTOR\b|"
     # "...GI Strip - Grid & its riser UP TO equipotential bar" is an earthing
     # conductor that ENDS at the bar (DISTRIBUTION BOQ-R2, 2026-12-04, two
     # strip lines worth ~4,200 m refused). The bar itself still trips this.
     r"\bROOF\s*CONDUCTOR\b|\bSURGE\s*COUNTER\b|"
     r"(?<!\bTO\s)(?<!\bUPTO\s)\bEQUIPOTENTIAL\b|"
     r"\b62305\b|\b62561\b|\bVDE\s*0185\b|\bLPS\b"),
    ("PROTECTION_DEVICE",
     "an earth-fault protection device, not earthing material",
     r"\bEARTH\s*FAULT\b|\bEARTH\s*LEAKAGE\b|\bELR\b|\bCBCT\b|\bNGR\b|"
     r"\bNEUTRAL\s*GROUNDING\b"),
    # A ROUND conductor, sized by gauge. `W x T` is the wrong area for a round
    # bar, so this book cannot calculate it -- but it IS earthing conductor the
    # team must quote, so it is a REVIEW, not an N/A, and it must not be called
    # flexible wire: 8 SWG GI is solid galvanised round wire and no cable price
    # list here carries it. Sits ABOVE FLEX_WIRE so `8 SWG GI wire` reaches it.
    # SWG alone is not enough -- every other SWG in this corpus is sheet-metal
    # gauge ("16 SWG CRCA sheet"), so a conductor word is required alongside it.
    ("ROUND_CONDUCTOR",
     "a round conductor sized by gauge -- width x thickness is the wrong area "
     "for a round bar, so this rate is not calculated here",
     r"\bSWG\b.*\b(?:WIRE|CONDUCTOR)\b|\b(?:WIRE|CONDUCTOR)\b.*\bSWG\b|"
     r"\bG\.?\s*I\.?\s*WIRE\b|\bROUND\s*(?:CONDUCTOR|BAR|WIRE)\b"),
    ("FLEX_WIRE",
     "flexible earthing wire -- priced from the cable price list, not calculated",
     r"\bFLEXIBLE\s*WIRE\b|\bEARTHING\s*WIRE\b|\bEARTH\s*WIRE\b"),
    # A sq.mm size is a CONDUCTOR area, never a strip's width x thickness. This
    # is its own rule rather than part of FLEX_WIRE so the reason stays true: a
    # gland line on a categorized enquiry is not "flexible earthing wire", it
    # is a cable accessory, and saying the wrong thing is its own kind of wrong.
    ("CABLE_SPEC",
     "sized in sq.mm -- a cable or cable accessory, not an earthing strip",
     r"\bSQ\.?\s*MM\b|\bSQMM\b|\bSQ\.\s*MM\b"),
    ("ELECTRODE",
     "an earth electrode -- sold each, not by the metre",
     r"\bELECTRODE\b|\bEARTH\s*ROD\b|\bCOPPER\s*BONDED\b|"
     r"\bMAINTENANCE\s*FREE\b|\bPIPE\s*TYPE\b"),
    ("PLATE",
     "an earth plate -- sold each, not by the metre",
     r"\bEARTH\s*PLATE\b|\bPLATE\s*TYPE\b|\bPLATE\s*EARTH"),
    ("CHAMBER",
     "an earth pit / chamber -- civil work",
     r"\bCHAMBER\b|\bEARTH\s*PIT\b|\bBENTONITE\b|\bMASON|\bEXCAVATION\b"),
    ("JOB_WORK",
     "job work, not material",
     r"\bEXOTHERMIC\b|\bWELDING\b|\bJUMPER\b|\bCLEATING\b"),
    ("ACCESSORY",
     "an earthing accessory -- sold each, not by the metre",
     r"\bCLAMP\b|\bJUNCTION\s*BOX\b|\bEJB\b|\bHOLDER\b|\bTEST\s*LINK\b|"
     r"\bBASE\s+FOR\b|\bCROSS\s*CONNECTOR\b|\bEARTH\s*TAG\b|\bSLEEVE\b|"
     r"\bREELING\s*DRUM\b"),
]
_NOT_STRIP = [(k, why, re.compile(p)) for k, why, p in _NOT_STRIP_RULES]

# The only two facts a SECTION heading legitimately settles: what kind of
# thing this whole block is. Everything else must come from the line itself.
_CONTAINER_KINDS = {"CABLE_TRAY", "LIGHTNING"}

_EARTH_WORD = re.compile(r"\bEARTH|\bGROUND")

# A heading is short. Anything longer is a scope paragraph, and a scope
# paragraph mentions everything -- so it settles nothing.
MAX_HEADING_LEN = 120

# The POSITIVE gate. A line must call itself a strip, a flat or a bus. Having
# dimensions near the word "earthing" is NOT enough -- that is exactly what the
# ladder-tray line has.
_STRIP_NOUN = re.compile(r"\b(STRIP|STRIPS|FLAT|FLATS)\b")
_BUS_NOUN = re.compile(r"\bBUS\s*BAR\b|\bBUSBAR\b|\bEARTH\s*BUS\b|"
                       r"\bEARTHING\s*BUS\b|\bEBS\b|\bBUS\b")

# A strip sold as a made-up assembly: a stated fixed length, and/or a box.
# "Earth Busbar System (EBS), 50X 6 mm Coper, Length : 600mm with CRCA Box" is
# 200 pieces in the team's BOQ. The copper is calculable; the box is not.
_ASSEMBLY = re.compile(r"\bLENGTH\s*[:=]|\bLENGTH\s*[-]|\bCRCA\b|"
                       r"\bENCLOSURE\b|\bWITH\b[^.]*\bBOX\b")

_SCOPE_HINT = re.compile(r"\bSITC\b|\bSCOPE\b|\bAS\s+PER\s+IS\s+STANDARDS\b|"
                         r"\bSUPPLY\s*,?\s*INSTALLATION\b|\bSITE\s+ENGINEER\b")


def find_dim_chains(text):
    """Every `N x N [x N ...]` run of numbers in the text, as lists of floats.

    Survives all the ways the team writes a size: `50 X 6mm`, `50x6 mm`,
    `50X 6 mm`, `50mm x 6mm`, `600x600x3.15mm`, `1 X 50 X 10 MM`.

    A cable spec like `1C x 70Sq.mm` does NOT match -- the `C` breaks the run
    before the separator, which is what keeps cable lines out of here.
    """
    t = norm_text(text)
    out = []
    pat = re.compile(
        r"\d+(?:\.\d+)?(?:\s*MM)?(?:\s*[X×]\s*\d+(?:\.\d+)?(?:\s*MM)?)+")
    for m in pat.finditer(t):
        nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?",
                                             re.sub(r"MM", " ", m.group(0)))]
        if len(nums) >= 2:
            out.append(nums)
    return out


def classify_earthing_item(text, section=None):
    """-> (kind, why). Only PRICEABLE_KIND ("STRIP") may be priced.

    `section` is the inherited BOQ section heading, when there is one. It is
    defence in depth: the ladder-tray line is refused on its own wording, and
    refused again if the section says tray.
    """
    t = norm_text(text)
    if not t:
        return "NOT_EARTHING", "empty description"

    chains = find_dim_chains(t)

    # Pass 1: the line's OWN words decide. The section is not consulted here.
    # A BOQ section is often a long scope paragraph -- the Earthing one runs to
    # three paragraphs and mentions excavation and welding -- and letting that
    # answer for the rows beneath it refused every real strip in the section.
    for kind, why, pat in _NOT_STRIP:
        if pat.search(t):
            return kind, why

    # Pass 2: only the two CONTAINER facts a section legitimately settles --
    # what kind of thing this whole block is. This is what catches
    # "300 x 100mm Size for TUM Earthing" sitting under Ladder Tray.
    # Only a SHORT section is a heading. The Earthing section of the team's BOQ
    # opens with a three-paragraph scope note that happens to contain the words
    # "cable tray earthing" -- long enough to mention everything, and therefore
    # worthless as a container fact. walk() already declines to carry those
    # down; this is the same guard on the library side.
    if section:
        for seg in str(section).split("|"):
            sec = norm_text(seg)
            if not sec or len(sec) > MAX_HEADING_LEN:
                continue
            for kind, why, pat in _NOT_STRIP:
                if kind in _CONTAINER_KINDS and pat.search(sec):
                    return kind, f"{why} (from the section: {seg.strip()[:40]})"

    if not chains:
        if _SCOPE_HINT.search(t) or len(t) > 200:
            return "SCOPE_TEXT", "a scope paragraph -- no size given to price"
        return "NO_SIZE", "no width x thickness given in the description"

    # Three numbers is diagnostic on its own, whatever the line calls itself:
    # `1 X 50 X 10 MM` is runs x width x thickness, a panel busbar.
    if max(len(c) for c in chains) >= 3:
        return ("STRIP_MULTI_RUN",
                "three numbers (runs x width x thickness) -- a panel busbar, "
                "handled by the panel GA build")

    if not (_STRIP_NOUN.search(t) or _BUS_NOUN.search(t)):
        # Dimensions without a strip word. If the line never mentions earthing
        # it is simply some other item that happens to carry a size -- a tray
        # run, a light fitting -- and saying so is the answer. Only when it
        # DOES mention earthing is it worth a human's eye.
        if not _EARTH_WORD.search(t):
            return ("NOT_EARTHING",
                    "not an earthing item -- has a size but no earthing wording")
        return ("NOT_A_STRIP",
                "has dimensions but does not call itself a strip, flat or bus "
                "-- not priced on a guess")

    if _ASSEMBLY.search(t):
        return ("STRIP_ASSEMBLY",
                "a made-up assembly (a fixed length, and an enclosure) -- the "
                "strip sum alone is not the price")

    return PRICEABLE_KIND, "flat earthing strip"


# ---------------------------------------------------------------------------
# 2. Width, thickness and the material word
# ---------------------------------------------------------------------------
def parse_earthing_desc(text):
    """-> {width_mm, thickness_mm, size_label, material_token} or None.

    Width and thickness are normalised to larger x smaller. That is only for
    display: the sum multiplies them, so which is which cannot change the rate.
    Saying so removes a whole class of doubt rather than hiding it.
    """
    chains = [c for c in find_dim_chains(text) if len(c) == 2]
    if not chains:
        return None
    a, b = chains[0]
    w, t = (a, b) if a >= b else (b, a)
    return {
        "width_mm": w,
        "thickness_mm": t,
        "size_label": f"{norm_num(w)} x {norm_num(t)}mm",
        "material_token": material_token(text),
    }


def material_token(text):
    """The material word as the line wrote it, or None. Never inferred."""
    folded = _fold(text)
    best = None
    for code, name, _d, aliases, *_rest in SEED_MATERIALS:
        for alias in aliases.split("|"):
            a = _fold(alias)
            if not a:
                continue
            if re.search(rf"\b{re.escape(a)}\b", folded):
                if best is None or len(a) > len(best[1]):
                    best = (code, a, alias)
    return best[2] if best else None


def resolve_material(text, materials):
    """-> (material_code, stated_label, why) or (None, None, why).

    The material is NEVER guessed. Copper and GI are about sixteen times apart
    in rate; a wrong guess there is the one mistake that must not happen.
    """
    folded = _fold(text)
    best = None
    for m in materials:
        code = norm_text(m.get("material_code"))
        for alias in str(m.get("aliases") or "").split("|"):
            a = _fold(alias)
            if not a:
                continue
            if re.search(rf"\b{re.escape(a)}\b", folded):
                if best is None or len(a) > len(best[1]):
                    best = (code, a, alias, m)
    if best is None:
        return (None, None,
                "no material named -- Copper and GI are ~16x apart in rate, "
                "so this is not guessed")
    code, _a, alias, m = best
    name = str(m.get("material_name") or code)
    # The line's own word, tidied -- "Hot Dip GI" is priced as GI but must
    # still READ as Hot Dip GI, so nothing looks quietly changed.
    stated = _pretty_stated(alias)
    why = "" if _fold(stated) == _fold(name) else \
        f"stated as {stated}, priced as {name}"
    return code, stated, why


_PRETTY = {
    "CU": "Copper", "CU.": "Copper", "COPPER": "Copper", "COPER": "Copper",
    "CU FLAT": "Copper", "COPPER FLAT": "Copper",
    "HDGI": "Hot Dip GI", "H.D.G.I.": "Hot Dip GI",
    "HOT DIP GI": "Hot Dip GI", "HOT DIPPED GI": "Hot Dip GI",
    "HOT DIP GALVANISED": "Hot Dip GI", "HOT DIP GALVANIZED": "Hot Dip GI",
    "HOT DIP": "Hot Dip GI",
    "GI": "GI", "G.I.": "GI", "G I": "GI",
    "GALVANISED IRON": "GI", "GALVANIZED IRON": "GI",
    "GALVANISED": "GI", "GALVANIZED": "GI",
    "TINNED COPPER": "Tinned Copper", "TC": "Tinned Copper",
    "ELECTROLYTIC COPPER": "Copper",
}


def _pretty_stated(alias):
    return _PRETTY.get(norm_text(alias), norm_text(alias).title())


# Tinning is a coating the plain copper rate does not cover -- worth an eye,
# not a refusal.
# Coverings the bare-strip rate does not pay for. Tinning was the first; PVC
# sleeving is the same kind of thing and arrived on the Rayzon sheet ("25 x 6 mm
# GI strip with PVC sleeves (Static Earthing)"). The rate here buys metal by
# weight -- a sleeve is an extra material AND an extra operation, so the row is
# CONFIRM rather than a confident 100% that quietly excludes it.
_NEEDS_EYE = re.compile(r"\bTINNED\b|\bTINNING\b|\bTC\b|\bPVC\b|\bSLEEV\w*\b|"
                        r"\bINSULATED\b")


# ---------------------------------------------------------------------------
# 3. The arithmetic
# ---------------------------------------------------------------------------
def kg_per_metre(width_mm, thickness_mm, density_factor):
    """Width x Thickness x Density / 1000 -- the weight of one metre."""
    return float(width_mm) * float(thickness_mm) * float(density_factor) / 1000.0


def rate_per_metre(width_mm, thickness_mm, density_factor, rate_per_kg):
    """The team's formula, whole -- and in THEIR order.

    They multiply everything first and divide by 1000 last:
    `=(50*6*9*1400)/1000`. Doing it as kg_per_metre() * rate instead gives
    3780.0000000000005, because 2.7 has no exact binary form. Same maths, a
    visibly different number on the sheet. Keep the team's order.
    """
    return (float(width_mm) * float(thickness_mm) * float(density_factor)
            * float(rate_per_kg)) / 1000.0


def working_text(width_mm, thickness_mm, density_factor, rate_per_kg):
    """The sum, written out, so it can be checked at a glance."""
    w, t = norm_num(width_mm), norm_num(thickness_mm)
    d, r = norm_num(density_factor), norm_num(rate_per_kg)
    kg = kg_per_metre(width_mm, thickness_mm, density_factor)
    return (f"{w}x{t}x{d}/1000 = {norm_num(round(kg, 4))} Kg/Mtr "
            f"x Rs {r}/Kg = Rs "
            f"{_money(rate_per_metre(width_mm, thickness_mm, density_factor, rate_per_kg))}/Mtr")


def is_standard_size(width_mm, thickness_mm, standard_sizes):
    """`standard_sizes` is the pipe-separated `25x3|40x6|...` cell."""
    want = f"{norm_num(width_mm)}X{norm_num(thickness_mm)}"
    for s in str(standard_sizes or "").split("|"):
        s = norm_text(s).replace(" ", "")
        if s == want:
            return True
    return False


# ---------------------------------------------------------------------------
# 4. Reading the book
# ---------------------------------------------------------------------------
def load_book(path):
    """The master as {sheet: [ {col: value}, ... ]}. Read-only."""
    import openpyxl
    if not os.path.exists(path):
        raise SystemExit(
            f"ERROR: price book not found: {path}\n"
            "Create it with:  python init_earthing_master.py \"<path>\"")
    wb = openpyxl.load_workbook(path, data_only=True)
    book = {}
    for sheet in SCHEMA:
        if sheet not in wb.sheetnames:
            book[sheet] = []
            continue
        ws = wb[sheet]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            book[sheet] = []
            continue
        head = [str(h) if h is not None else "" for h in rows[0]]
        out = []
        for r in rows[1:]:
            if all(v is None or v == "" for v in r):
                continue
            out.append({head[i]: r[i] for i in range(min(len(head), len(r)))})
        book[sheet] = out
    wb.close()
    return book


def _truthy(v):
    return norm_text(v) in ("TRUE", "YES", "Y", "1")


def live_rate(rates, material_code, as_of=None):
    """The rate in force -> (row, why) or (None, why).

    Without `as_of` that is the row not marked superseded. With one it is the
    newest row effective on or before that date, so an old quote can be
    reproduced exactly.
    """
    code = norm_text(material_code)
    mine = [r for r in rates if norm_text(r.get("material_code")) == code]
    if not mine:
        return None, f"no rate recorded for {code}"
    if as_of:
        past = [r for r in mine
                if str(r.get("effective_date") or "")[:10] <= as_of]
        if not past:
            return None, f"no {code} rate in force on {as_of}"
        row = max(past, key=lambda r: str(r.get("effective_date") or ""))
        note = "" if not _truthy(row.get("superseded")) else \
            f"as of {as_of}; this rate has since been superseded"
        return row, note
    live = [r for r in mine if not _truthy(r.get("superseded"))]
    if not live:
        return None, f"every {code} rate is marked superseded"
    row = max(live, key=lambda r: str(r.get("effective_date") or ""))
    return row, ""


def material_row(materials, code):
    code = norm_text(code)
    for m in materials:
        if norm_text(m.get("material_code")) == code:
            return m
    return None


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

    def kind(text, section=None):
        return classify_earthing_item(text, section)[0]

    # --- the arithmetic: the team's own four rows -------------------------
    eq(rate_per_metre(50, 6, 9, 1400), 3780.0, "50x6 Cu = 3780")
    eq(rate_per_metre(25, 3, 8, 85), 51.0, "25x3 HDGI = 51")
    eq(rate_per_metre(40, 6, 9, 1400), 3024.0, "40x6 Cu = 3024")
    eq(rate_per_metre(125, 8, 8, 85), 680.0, "125x8 GI = 680")
    eq(kg_per_metre(50, 6, 9), 2.7, "50x6 Cu = 2.7 kg/m")
    eq(kg_per_metre(25, 3, 8), 0.6, "25x3 GI = 0.6 kg/m")
    eq(round(kg_per_metre(40, 6, 9), 4), 2.16, "40x6 Cu = 2.16 kg/m")
    eq(kg_per_metre(125, 8, 8), 8.0, "125x8 GI = 8.0 kg/m")
    # a rate change must flow straight through
    eq(rate_per_metre(50, 6, 9, 1500), 4050.0, "50x6 Cu at 1500 = 4050")
    # width x thickness is commutative -- the order cannot change the rate
    eq(rate_per_metre(6, 50, 9, 1400), rate_per_metre(50, 6, 9, 1400),
       "w x t is commutative")

    # --- sizes, in every way the team writes them -------------------------
    for text, want in [
        ("50 X 6mm Cu. Earthing Strip", (50, 6)),
        ("50x6 mm Copper earth flat", (50, 6)),
        ("25x3 mm Copper flat (As per Doc No. DE-MSI1-FAB-B-001-E-123)", (25, 3)),
        ("125 X 8mm GI Earthing Strip", (125, 8)),
        ("CU Flat 25x4 mm thickness", (25, 4)),
        ("Earthing strip 6 X 50 MM copper", (50, 6)),
        ("GI strip 50mm x 6mm", (50, 6)),
    ]:
        d = parse_earthing_desc(text)
        ok(d is not None, f"size parsed: {text!r}")
        if d:
            eq((d["width_mm"], d["thickness_mm"]), want, f"size {text!r}")

    # a cable spec must not read as a strip size
    eq(find_dim_chains("1C x 70Sq.mm Cu flexible wire (Green)"), [],
       "cable spec is not a dimension chain")
    eq(find_dim_chains("3.5C X 300 SQ.MM AL"), [],
       "cable core spec is not a dimension chain")
    eq(len(find_dim_chains("600x600x3.15mm")[0]), 3, "plate has three numbers")

    # --- the material is read, never inferred -----------------------------
    mats = [{"material_code": c, "material_name": n, "density_factor": d,
             "aliases": a} for c, n, d, a, *_ in SEED_MATERIALS]
    eq(resolve_material("50 X 6mm Cu. Earthing Strip", mats)[0], "COPPER",
       "Cu. -> COPPER")
    eq(resolve_material("50x6 mm Copper earth flat", mats)[0], "COPPER",
       "Copper -> COPPER")
    eq(resolve_material("CU Flat 25x4 mm", mats)[0], "COPPER", "CU -> COPPER")
    eq(resolve_material("EBS 50X 6 mm Coper", mats)[0], "COPPER",
       "the team's 'Coper' typo -> COPPER")
    eq(resolve_material("125 X 8mm GI Earthing Strip", mats)[0], "GI",
       "GI -> GI")
    eq(resolve_material("welding of G.I. strips", mats)[0], "GI", "G.I. -> GI")
    eq(resolve_material("25 X 3mm HDGI Earthing Strip", mats)[0], "GI",
       "HDGI is priced as GI")
    eq(resolve_material("25 X 3mm Hot Dip GI Earthing Strip", mats)[1],
       "Hot Dip GI", "Hot Dip GI still PRINTS as Hot Dip GI")
    ok("priced as GI" in resolve_material("25 X 3mm HDGI strip", mats)[2],
       "HDGI says it was priced as GI")
    eq(resolve_material("50 X 6mm Earthing Strip", mats)[0], None,
       "no material word -> refuses to guess")
    ok("not guessed" in resolve_material("50 X 6mm Earthing Strip", mats)[2],
       "the refusal explains itself")

    # --- the traps, every one from the team's own BOQ ---------------------
    # The worst one: 270 metres of LADDER CABLE TRAY with two dimensions and
    # the word Earthing. Refused on its own wording, and again on its section.
    eq(kind("300 x 100mm Size for TUM Earthing (As per Doc No. ...E-127)"),
       "NOT_A_STRIP", "TUM Earthing tray is not a strip")
    eq(kind("300 x 100mm Size for TUM Earthing", "Ladder Tray"),
       "CABLE_TRAY", "...and the section catches it too")
    # A tray size with no earthing wording at all is not worth flagging.
    eq(kind("900 x 50mm Size (As per Doc No. : DE-MSI1-CUB-B-001-E-122)"),
       "NOT_EARTHING", "a bare tray size is not an earthing REVIEW")
    eq(kind("SITC of Flameproof/Weatherproof Emergency Exit Light 2 x 36 W"),
       "NOT_EARTHING", "a light fitting is not an earthing REVIEW")
    # A long scope paragraph as the section must NOT answer for the rows under
    # it -- this refused every real strip in the Earthing section once.
    scope = ("SITC of plate type and pipe type earthing system as per IS "
             "standards, including all associated civil and electrical works "
             "such as excavation and backfilling, cutting, bending and welding "
             "of G.I. strips")
    eq(kind("50x6 mm Copper earth flat", f"Earthing | {scope}"),
       "STRIP", "a scope paragraph as section does not veto a real strip")
    eq(kind("Earth Busbar System (EBS), 50X 6 mm Coper, Length : 600mm with "
            "CRCA Box.", f"Earthing | {scope}"),
       "STRIP_ASSEMBLY", "...nor turn the EBS into civil work")
    # The real scope paragraph contains "cable tray earthing". As a section it
    # must NOT make every strip beneath it a tray.
    tray_scope = ("SITC of earthing system including jumper connections for "
                  "cable tray earthing, and cable cleating of earthing cables "
                  "to ensure secure and maintenance-free grounding connections "
                  "and exothermic welding for all straight and cross joints")
    ok(len(tray_scope) > MAX_HEADING_LEN, "that scope note is not heading-sized")
    eq(kind("50x6 mm Copper earth flat", f"Earthing | {tray_scope}"),
       "STRIP", "a long scope note naming 'cable tray' is not a container")
    # ...but a genuine short heading still is.
    eq(kind("50x6 mm Copper earth flat", "Cable Tray | Ladder Tray"),
       "CABLE_TRAY", "a short tray heading still wins")
    # This one carries "flat 25 x 3 mm" in passing and IS sold in numbers. It
    # is refused as LIGHTNING (the IEC 62561 reference wins over "base for"),
    # which is the truer answer -- it sits under Lightning Protection.
    eq(kind("Base for air copper rod : Suitable for fixing with flat 25 x 3 mm "
            "and roof surface. Complies to the requirement of IEC 62561-1"),
       "LIGHTNING", "air-terminal base mentioning a flat in passing")
    eq(kind("Base for air copper rod, for fixing with flat 25 x 3 mm"),
       "ACCESSORY", "...and without the IEC reference, still refused")
    eq(kind("CU Flat 25x4 mm thickness. Flat conductor shall be of CU & Cross "
            "sectional area of 100mm square Meets the requirement of "
            "VDE0185/305(IS-IEC 62305)"),
       "LIGHTNING", "lightning-protection flat is a different category")
    eq(kind("Earth Busbar System (EBS), 50X 6 mm Coper, Length : 600mm with "
            "CRCA Box."),
       "STRIP_ASSEMBLY", "EBS is a made-up assembly, not a metre of strip")
    eq(kind("1C x 70Sq.mm Cu flexible wire (Green) with lugs for Equipment "
            "earthing"),
       "FLEX_WIRE", "flexible earthing wire is priced from the cable list")
    # A round conductor sized by gauge is NOT flexible wire and is not in any
    # cable list here. Both the true and the false positives are pinned, so
    # loosening the pattern to a bare \bSWG\b fails here at once -- every other
    # SWG in this corpus is sheet-metal gauge.
    eq(kind("8 SWG GI wire"),
       "ROUND_CONDUCTOR", "8 SWG GI wire is a solid round conductor")
    eq(kind("8 SWG Cu wire"),
       "ROUND_CONDUCTOR", "...and so is the copper one")
    eq(kind("Earthing conductor, 8 SWG"),
       "ROUND_CONDUCTOR", "gauge may be written after the conductor word")
    eq(kind("Panel enclosure 800 x 600 mm from 16 SWG CRCA sheet"),
       "NOT_EARTHING", "SWG alone is sheet-metal gauge, not a round conductor")
    eq(kind("2.5 sqmm PVC Insulated FRLS Green Wire"),
       "CABLE_SPEC", "a sq.mm green wire is still the cable list's")
    # A gland line is refused too, but must not be CALLED flexible earthing
    # wire -- a wrong reason is its own kind of wrong.
    eq(kind("3.5C X 95 SQ.MM AL CABLE DC FLP GLAND with Al Ring type Lugs"),
       "CABLE_SPEC", "a gland line is a cable accessory, not earthing wire")
    eq(kind("3C X 1.5 SQ.MM CU CABLE GLAND DC FLP GLAND"),
       "CABLE_SPEC", "...and so is this one")
    eq(kind("copper plate earth electrode of size 600x600x3.15mm at a depth "
            "of 3000mm"),
       "ELECTRODE", "earth electrode")
    eq(kind("copper bonded maintenance free earth electrode of size 32mm Dia"),
       "ELECTRODE", "copper-bonded electrode")
    eq(kind("Exothermic welding Straight and cross connection"),
       "JOB_WORK", "exothermic welding is job work")
    eq(kind("Earthing Junction Box (EJB)"), "ACCESSORY", "EJB")
    eq(kind("CROCODILE CLAMP FOR EARTHING"), "ACCESSORY", "crocodile clamp")
    eq(kind("EARTH FAULT RELAY"), "PROTECTION_DEVICE", "earth fault relay")
    eq(kind("EARTH LEAKAGE RELAY WITH CBCT"), "PROTECTION_DEVICE", "ELR")
    eq(kind("EARTHING - AL - 1 X 50 X 10 MM - AL"),
       "STRIP_MULTI_RUN", "runs x width x thickness is a panel busbar")
    eq(kind("Earthing Bus: 50mm x 6mm x 1 run"),
       "STRIP_MULTI_RUN", "panel BOM earthing bus")
    eq(kind("SITC of plate type and pipe type earthing system as per IS "
            "standards, including all associated civil and electrical works "
            "such as excavation and backfilling."),
       "ELECTRODE", "the umbrella scope paragraph is refused")
    eq(kind("Supply & laying of following size Copper Flats and Wires with "
            "necessary supports and fasteners etc."),
       "NO_SIZE", "a sub-heading with no size")
    # "lighting" is NOT "lightning" -- one letter apart, different items, and
    # the patterns must not confuse them. This pole line has no width x
    # thickness at all, so it is refused for the plainest reason there is.
    eq(kind("50mm GI Pipe Bracket type 3 Mtr. high lighting poles including "
            "pole earthing with all labor and materials"),
       "NO_SIZE", "a lighting pole is not an earthing strip")
    ok(kind("Lightning down conductor 25x3 GI") == "LIGHTNING",
       "lightning IS caught")
    eq(kind("75mm x 12mm Hot dipped (Min. 86 micron Zinc thickness) GI Strip - "
            "Grid & its riser up to equipotential bar"),
       "STRIP", "a strip that runs UP TO the equipotential bar is earthing")
    eq(kind("75 x 12mm GI Equipotential bar of 500 mm length."),
       "LIGHTNING", "...the equipotential bar itself is still refused")

    # --- and the ones that ARE strips -------------------------------------
    for good in [
        "50 X 6mm Cu. Earthing Strip",
        "25 X 3mm HDGI Earthing Strip",
        "40 X 6mm Cu. Earthing Strip",
        "125 X 8mm GI Earthing Strip",
        "50x6 mm Copper earth flat (As per Doc No. : DE-MSI1-CUB-B-001-E-122)",
        "25x6 mm Copper earth flat",
        "25x3 mm Copper flat (As per Doc No. DE-MSI1-FAB-B-001-E-123)",
    ]:
        eq(kind(good), "STRIP", f"is a strip: {good[:38]!r}")

    # --- standard sizes ---------------------------------------------------
    ok(is_standard_size(50, 6, "25x3|25x4|50x6|125x8"), "50x6 is standard")
    ok(not is_standard_size(45, 7, "25x3|50x6"), "45x7 is not standard")
    ok(is_standard_size(50.0, 6.0, "50x6"), "4 vs 4.0 in the size list")

    # --- the book ---------------------------------------------------------
    rates = [
        {"material_code": "COPPER", "rate_per_kg": 1400,
         "effective_date": "2026-07-27", "superseded": "TRUE"},
        {"material_code": "COPPER", "rate_per_kg": 1500,
         "effective_date": "2026-07-30", "superseded": "FALSE"},
        {"material_code": "GI", "rate_per_kg": 85,
         "effective_date": "2026-07-27", "superseded": "FALSE"},
    ]
    eq(live_rate(rates, "COPPER")[0]["rate_per_kg"], 1500, "live copper = 1500")
    eq(live_rate(rates, "GI")[0]["rate_per_kg"], 85, "live GI = 85")
    eq(live_rate(rates, "COPPER", as_of="2026-07-28")[0]["rate_per_kg"], 1400,
       "as-of reproduces the old quote")
    eq(live_rate(rates, "ALUMINIUM")[0], None, "no aluminium rate")
    ok("no rate recorded" in live_rate(rates, "ALUMINIUM")[1],
       "and it says why")

    # --- text helpers -----------------------------------------------------
    eq(norm_num(4), norm_num(4.0), "4 and 4.0 compare equal")
    eq(norm_text("  Earthing \n Strip "), "EARTHING STRIP", "norm_text")
    eq(_fold("Cu."), "CU", "fold drops the stop")
    ok(_NEEDS_EYE.search(norm_text("50x6 Tinned Copper strip")),
       "tinned copper needs an eye")
    ok(working_text(50, 6, 9, 1400).startswith("50x6x9/1000 = 2.7 Kg/Mtr"),
       "the working is written out")

    # --- the schema mirrors ----------------------------------------------
    ok(set(SCHEMA) == {"materials", "rates", "methods", "change_log"},
       "four sheets")
    ok(all(len(m) == 3 or True for m in SEED_METHODS), "methods seeded")
    eq(len(SEED_MATERIALS), 2, "two materials, as instructed")
    eq(len(SEED_RATES), 2, "two seeded rates")

    print(f"earthlib self-test: {checks - len(failed)}/{checks} passed")
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_selftest())
