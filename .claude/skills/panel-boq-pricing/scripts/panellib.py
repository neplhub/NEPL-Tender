"""Shared library for the panel-pricing skills.

Single source of truth for:
  - the panel-master schema (sheet -> column order)
  - panel item-description / spec normalization (used by BOTH ingest and pricing)
  - the Schneider reference-code grammar (ENW ACB / NSX / Acti9)
  - small openpyxl read/append helpers

Scope note: the panel system prices SCHNEIDER items only. Every other make in a
panel BOM (TEKNIC LEDs, ELMEX terminals, BRACO lugs, REPUTED CTs, wires) has no
price list and is deliberately reported as N/A rather than guessed.

This file is dependency-light (openpyxl only) and is COPIED verbatim into both
skills' scripts/ folders. Keep the two copies identical.
"""
import re
import unicodedata

import openpyxl

# --------------------------------------------------------------------------
# Schema (must match init_panel_master.py)
# --------------------------------------------------------------------------
SCHEMA = {
    # One row per priceable Schneider reference. The PDF tabulates 3P and 4P
    # side-by-side on one line; we explode them so the grain is one buyable part.
    "catalog": [
        "catalog_id", "brand", "price_list", "family", "frame",
        "model", "model_norm", "description", "mrp", "uom",
        "pole_variant", "rating_a", "poles", "icu_ka", "trip_type",
        "trip_setting", "col_label",
        "curve", "voltage", "operation", "trip_unit",
        "effective_date", "source_pdf", "source_page", "ingested_at",
        "superseded", "superseded_by", "notes",
    ],
    # Compositional pricing rules the PDF states in prose, e.g. the ENW ACB
    # tables list only the base ...6S / ...2S trip variants and give the rest as
    # arithmetic ("replace 6S by 6A, Add Rs 13930").
    "adders": [
        "adder_id", "family", "base_suffix", "target_suffix", "operation",
        "amount", "effective_date", "source_page", "notes",
    ],
    # Bridge between the model text a human typed in a sheet and the reference
    # actually printed in the PDF (LV429338_IN -> LV429338).
    "model_aliases": [
        "alias_id", "sheet_text", "model_norm", "catalog_id", "match_method",
        "evidence_rows", "confidence", "notes",
    ],
    "makes": [
        "canonical_name", "aliases", "is_schneider", "has_price_list", "notes",
    ],
    "ingestion_log": [
        "log_id", "brand", "original_filename", "archived_path",
        "effective_date", "catalog_rows", "adder_rows", "ingested_at",
        "ex_gst", "notes",
    ],
}

# A catalog row is uniquely identified by these (for idempotent appends +
# supersession). Numeric members go through norm_num.
CATALOG_KEY = ["brand", "model_norm", "pole_variant", "effective_date"]
ADDER_KEY = ["family", "base_suffix", "target_suffix", "effective_date"]
_NUMERIC_KEY_FIELDS = {"rating_a", "icu_ka", "poles"}


def norm_num(v):
    """Canonical string for a number so 4, 4.0, '4' all compare equal.

    Carried over from pricelib.norm_num -- the cable system hit a real
    idempotency bug when 4 and 4.0 hashed differently.
    """
    if v is None or v == "":
        return ""
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except (TypeError, ValueError):
        return str(v)


# --------------------------------------------------------------------------
# Text normalization
# --------------------------------------------------------------------------
# The reference sheet contains BOTH 'LED INDICATION - ON' (U+002D, 15 rows) and
# 'LED INDICATION - ON' (U+2010, 7 rows). Without dash-folding the keys split
# silently. It also carries a leading TAB on at least one MODEL cell, non-
# breaking spaces, and PUA glyphs trailing PDF references ("33673").
_DASHES = "‐‑‒–—―−­"
_DASH_RE = re.compile("[" + _DASHES + "]")
_WS_RE = re.compile(r"\s+")
# Unicode private-use area -- PDF footnote glyphs land here.
_PUA_RE = re.compile(r"[-]")


def norm_text(s):
    """Fold a free-text cell to a stable comparison key.

    NFKC -> strip PUA glyphs -> fold every Unicode dash to '-' -> collapse
    whitespace -> strip -> upper.
    """
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    s = _PUA_RE.sub("", s)
    s = _DASH_RE.sub("-", s)
    s = _WS_RE.sub(" ", s)
    return s.strip().upper()


_MODEL_STRIP_RE = re.compile(r"[^A-Z0-9.]")


def norm_model(s):
    """Canonical form of a Schneider reference: upper, no glyphs, no separators.

    The '_IN' suffix is deliberately KEPT (the underscore is dropped, the IN is
    not). It is not decoration -- LV431564_IN is the 'Upto 100A' spreader at
    Rs 940 and LV431564 is the '160/250A' spreader at Rs 1,270. Folding them
    together silently merges two different parts at two different prices.
    """
    if s is None:
        return ""
    return _MODEL_STRIP_RE.sub("", norm_text(s))


def match_model(text, catalog_index):
    """Resolve sheet model text against a catalog {model_norm: [rows]}.

    Tiered, and never guesses:
      exact   -- model_norm is in the catalog
      suffix  -- the sheet ref is a prefix of exactly ONE catalog ref
                 (LV525343 -> LV525343FT). Ambiguous prefixes fail.
      None    -- no confident resolution
    Returns (rows, method) or (None, None).
    """
    key = norm_model(text)
    if not key:
        return None, None
    if key in catalog_index:
        return catalog_index[key], "exact"
    hits = [k for k in catalog_index if k.startswith(key)]
    if len(hits) == 1:
        return catalog_index[hits[0]], "suffix"
    return None, None


# --------------------------------------------------------------------------
# Item taxonomy
# --------------------------------------------------------------------------
# Item types Schneider supplies. Verified against the reference workbook: every
# item type that is EVER marked SCHNEIDER is marked SCHNEIDER on 100% of its
# rows (23 types / 130 rows). So item type determines the make -- which is what
# lets us classify a blank sheet that has no MAKE column at all.
SCHNEIDER_ITEM_TYPES = {
    "ACB", "MCCB", "MCB", "CONTROL_MCB", "MPCB",
    "EXTENDED_ROTARY_HANDLE", "SPREADER_LINK", "PHASE_BARRIER",
    "AUX_CONTACT", "AUX_CONTACT_BLOCK",
    "UV_RELEASE", "SHUNT_RELEASE", "CLOSING_COIL", "MOTOR_MECHANISM",
    "AUX_CONTACTOR", "POWER_CONTACTOR", "MAIN_CONTACTOR",
    "STAR_CONTACTOR", "DELTA_CONTACTOR", "CAPACITOR_DUTY_CONTACTOR",
}

# Everything else: recognised, classified, but NOT priced (no price list).
OTHER_ITEM_TYPES = {
    "LED_INDICATION", "PUSH_BUTTON", "EMERGENCY_STOP", "SELECTOR_SWITCH",
    "TNC_SWITCH", "PANEL_LIGHT", "DOOR_LIMIT_SWITCH",
    "MFM", "AMMETER", "VOLTMETER", "CT", "APFC_RELAY", "PLA_RELAY",
    "CT_TERMINAL", "POWER_TERMINAL", "CONTROL_TERMINAL", "FUSE_TB",
    "POWER_WIRE", "CONTROL_WIRE", "CT_WIRE", "EARTHING_WIRE",
    "MULTICORE_CABLE", "MPD",
    "NEUTRAL_LINK", "LUGS_FERRULING",
    "CAPACITOR", "REACTOR", "TIMER", "VMR", "RELAY", "OLR",
    "SPACE_HEATER", "THERMOSTAT", "COOLING_FAN", "AIR_FILTER", "NET_GRILL",
    "VFD", "VSS", "ASS",
    # IMCC (design-team ABB) vocabulary, 2026-07-16
    "IMCC_MODULE", "PROTOCOL_CONVERTER", "SURGE_SUPPRESSOR",
}

ITEM_TYPES = SCHNEIDER_ITEM_TYPES | OTHER_ITEM_TYPES | {"FABRICATION", "UNKNOWN"}

# Raw ITEM DESCRIPTION -> canonical type. Keys are norm_text()'d at load, so the
# U+2010 / U+002D variants and double-spaces collapse onto one entry here.
# Order matters only in that _ITEM_PATTERNS is consulted after this exact map.
_ITEM_EXACT = {
    "ACB": "ACB",
    "MCCB": "MCCB",
    "MCCB - CVS": "MCCB",
    "MCB": "MCB",
    "CONTROL MCB": "CONTROL_MCB",
    "EXTENDED ROTARY HANDLE": "EXTENDED_ROTARY_HANDLE",
    "SPREADER LINK": "SPREADER_LINK",
    "PHASE BARRIER": "PHASE_BARRIER",
    "AUXILIARY CONTACT": "AUX_CONTACT",
    "AUXILIARY CONTACT BLOCK": "AUX_CONTACT_BLOCK",
    "AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR": "AUX_CONTACT_BLOCK",
    "AUXILIARY CONTACTOR": "AUX_CONTACTOR",
    "POWER CONTACTOR": "POWER_CONTACTOR",
    "MAIN CONTACTOR": "MAIN_CONTACTOR",
    "STAR CONTACTOR": "STAR_CONTACTOR",
    "DELTA CONTACTOR": "DELTA_CONTACTOR",
    "CAPACITOR DUTY CONTACTOR": "CAPACITOR_DUTY_CONTACTOR",
    "UV RELEASE": "UV_RELEASE",
    "SHUNT RELEASE - MX": "SHUNT_RELEASE",
    "CLOSING COIL - XF": "CLOSING_COIL",
    "MOTOR MECHNISM - MCH": "MOTOR_MECHANISM",  # sic: misspelled in the sheet
    "MOTOR MECHANISM - MCH": "MOTOR_MECHANISM",
    "LUGS & FERRULING": "LUGS_FERRULING",
    "NEUTRAL LINK": "NEUTRAL_LINK",
    "CT FOR METER": "CT",
    "CT FOR APFC": "CT",
    "CT TERMINAL": "CT_TERMINAL",
    "POWER TERMINAL": "POWER_TERMINAL",
    "CONTROL TERMINAL": "CONTROL_TERMINAL",
    "CT WIRE": "CT_WIRE",
    "POWER WIRE": "POWER_WIRE",
    "CONTROL WIRE": "CONTROL_WIRE",
    "CONTROL WIRE - MPD": "CONTROL_WIRE",
    "EARTHING WIRE": "EARTHING_WIRE",
    "MULTICORE CABLE": "MULTICORE_CABLE",
    "MPD": "MPD",
    "MFM": "MFM",
    "AMMETER": "AMMETER",
    "VOLTMETER": "VOLTMETER",
    "CAPACITOR": "CAPACITOR",
    "REACTOR": "REACTOR",
    "APFC RELAY": "APFC_RELAY",
    "PLA RELAY WITH BASE": "PLA_RELAY",
    "CONTROL RELAY WITH BASE": "RELAY",
    "TIMER": "TIMER",
    "STAR-DELTA TIMER": "TIMER",
    "VMR": "VMR",
    "TNC SWITCH": "TNC_SWITCH",
    "EMG. STOP": "EMERGENCY_STOP",
    "SPACE HEATER": "SPACE_HEATER",
    "THERMOSTATE": "THERMOSTAT",  # sic
    "THERMOSTAT": "THERMOSTAT",
    "PANEL LIGHT - LED": "PANEL_LIGHT",
    "DOOR LIMIT SWITCH": "DOOR_LIMIT_SWITCH",
    "VFD": "VFD",
    "VSS": "VSS",
    "ASS": "ASS",
    "COOLING FAN": "COOLING_FAN",
    "FAN WITH FILTER": "COOLING_FAN",
    "NET GRILL": "NET_GRILL",
    # IMCC (design-team ABB) vocabulary, 2026-07-16
    "OPENING COIL": "SHUNT_RELEASE",       # the YO / opening release
    "IMCC": "IMCC_MODULE",                 # UMC100.3 motor controller
    "IMCC MODULE": "IMCC_MODULE",
    "SURGE SUPPRESSOR": "SURGE_SUPPRESSOR",
    "TRIP ALARM CONTACT FOR MPCB": "AUX_CONTACT",
    "STAR DELTA - TIMER": "TIMER",
    "DIGITAL AMP METER - 3 PHASE": "AMMETER",
    "DIGITAL VOLT METER - 3 PHASE": "VOLTMETER",
    "FAN": "COOLING_FAN",
    "FILTER": "AIR_FILTER",
    "N-LINK": "NEUTRAL_LINK",
    "N - LINK": "NEUTRAL_LINK",
}

# Fallback regex patterns, first match wins. These absorb the "FOR <load>"
# suffix family (MCB FOR UV / MCB FOR DG SENSING / MCB FOR HT PANEL) -- the
# suffix is load context, not spec, so they are all plain control MCBs.
_ITEM_PATTERNS = [
    (r"^MCB FOR\b", "CONTROL_MCB"),
    (r"^CONTROL MCB\b", "CONTROL_MCB"),
    (r"^MCCB\b", "MCCB"),
    (r"^MCB\b", "MCB"),
    (r"^ACB\b", "ACB"),
    (r"^MPCB\b", "MPCB"),
    (r"\bROTARY HANDLE\b", "EXTENDED_ROTARY_HANDLE"),
    (r"\bSPREADER\b", "SPREADER_LINK"),
    (r"\bPHASE BARRIER\b", "PHASE_BARRIER"),
    (r"^ADD ON BLOCK\b", "AUX_CONTACT_BLOCK"),   # IMCC: "ADD ON BLOCK OF CONTACTOR"
    (r"\bAUXILIARY CONTACT BLOCK\b", "AUX_CONTACT_BLOCK"),
    (r"\bAUXILIARY CONTACT\b", "AUX_CONTACT"),
    (r"\bAUXILIARY CONTACTOR\b", "AUX_CONTACTOR"),
    (r"\bCAPACITOR DUTY CONTACTOR\b", "CAPACITOR_DUTY_CONTACTOR"),
    (r"\bCONTACTOR\b", "POWER_CONTACTOR"),
    (r"\bUV RELEASE\b|\bUNDER ?VOLTAGE\b", "UV_RELEASE"),
    (r"\bSHUNT RELEASE\b|\bMX\b|\bOPENING COIL\b", "SHUNT_RELEASE"),
    (r"\bCLOSING COIL\b|\bXF\b", "CLOSING_COIL"),
    (r"\bMOTOR MECH\w*\b|\bMCH\b", "MOTOR_MECHANISM"),
    # IMCC (design-team ABB) vocabulary, 2026-07-16
    (r"^I/C MCB\b|^O/G MCB\b", "CONTROL_MCB"),
    (r"\bROTERY HANDLE\b", "EXTENDED_ROTARY_HANDLE"),   # sic, house spelling
    (r"^EXTENDED HANDLE\b", "EXTENDED_ROTARY_HANDLE"),
    (r"^EMG\.? ?STOP\b", "EMERGENCY_STOP"),
    (r"^PROTOCOL CONVERTER\b", "PROTOCOL_CONVERTER"),
    (r"^M1M\b", "MFM"),
    (r"^FAN AND FILTER\b", "COOLING_FAN"),
    (r"^VFD\b", "VFD"),
    (r"^LED INDICATION\b|^INDICATION\b|^INDICATION LAMP\b", "LED_INDICATION"),
    (r"\bILLUMINATED PUSH BUTTON\b|^PUSH BUTTON\b", "PUSH_BUTTON"),
    (r"\bSELECTOR SWITCH\b", "SELECTOR_SWITCH"),
    (r"\bAIR ?FILTER\b", "AIR_FILTER"),
    (r"\bCOOLING FAN\b", "COOLING_FAN"),
    (r"\bNET GRILL\b", "NET_GRILL"),
    (r"\bFUSE TB\b", "FUSE_TB"),
    (r"\bPOWER TERMINAL\b", "POWER_TERMINAL"),
    (r"\bCONTROL WIRE\b", "CONTROL_WIRE"),
    (r"\bPOWER WIRE\b", "POWER_WIRE"),
    (r"\bOLR\b|\bOVERLOAD RELAY\b", "OLR"),
]

# Fabrication / labour / service rows. They live INSIDE the item tabs (they are
# not confined to the -GA tabs) and must be excluded there too. Every exclusion
# carries a reason so nothing is ever dropped silently.
EXCLUSIONS = [
    (r"^ENCLOSURE\b", "fabrication - enclosure"),
    (r"\bBUSBAR\b|^FIRST JOINT\b|^I/C\s*-\s*\d+\s*A\b", "fabrication - busbar"),
    (r"^BB LABOUR\b|^WIRING\b|^DESIGN\b", "labour"),
    (r"^PVC CHANNELS\b|^GASKETING\b|^TALLY PLATES\b", "fabrication - consumables"),
    (r"^TRANSPORTATION\b|^UNLOADING\b", "service - logistics"),
    (r"^COM+I?SSIONING\b", "service - commissioning"),
]


def classify_item(item_text):
    """Map a raw ITEM DESCRIPTION onto a canonical type.

    Returns (item_type, exclusion_reason). exclusion_reason is non-None only for
    fabrication/labour/service rows, which are never priced.
    """
    t = norm_text(item_text)
    if not t:
        return "UNKNOWN", None
    for pat, reason in EXCLUSIONS:
        if re.search(pat, t):
            return "FABRICATION", reason
    if t in _ITEM_EXACT:
        return _ITEM_EXACT[t], None
    for pat, itype in _ITEM_PATTERNS:
        if re.search(pat, t):
            return itype, None
    return "UNKNOWN", None


def is_schneider_item(item_type):
    return item_type in SCHNEIDER_ITEM_TYPES


# --------------------------------------------------------------------------
# MAKE -> brand resolution (the `makes` sheet is the router)
# --------------------------------------------------------------------------
# A costing row's MAKE cell decides which brand's catalog slice is searched.
# The cell is often compound ("SCHNEIDER/ SECURE/REPUTED", "AE/REPUTED") and
# full of house spellings, so resolution is token-wise against the `makes`
# sheet: canonical names outrank aliases, and placeholder rows (REPUTED/STD --
# "no model may be emitted") rank last. That last rule matters: REPUTED also
# appears as an alias token under real makes (SUBODHAN/SECURE/SALZER), and
# without the ranking a placeholder cell would silently route to one of them.

_MAKE_SPLIT_RE = re.compile(r"[/|,+&]")

# Token OWNERSHIP: a row's canonical name always beats another row's alias
# claim on the same token (this is what stops SECURE's alias list from
# swallowing the REPUTED placeholder). Placeholder-last applies later, to the
# ordering of a compound cell's candidates -- not to token ownership.
_RANK_CANONICAL, _RANK_ALIAS = 0, 1


def _is_placeholder_make(row):
    notes = norm_text(row.get("notes"))
    return "PLACEHOLDER" in notes or norm_text(row.get("canonical_name")) == "REPUTED"


def build_makes_index(makes_rows):
    """`makes` sheet rows -> {token: (rank, canonical, is_placeholder)}.

    Both canonical names and alias strings are tokenized on the same
    separators as the sheet cells, so a compound alias like
    'SECURE/ELMEASURE/REPUTED' contributes its individual tokens.
    """
    idx = {}

    def put(token, rank, canonical, placeholder):
        token = norm_text(token)
        if not token:
            return
        best = idx.get(token)
        if best is None or rank < best[0]:
            idx[token] = (rank, canonical, placeholder)

    for row in makes_rows:
        canonical = norm_text(row.get("canonical_name"))
        if not canonical:
            continue
        placeholder = _is_placeholder_make(row)
        put(canonical, _RANK_CANONICAL, canonical, placeholder)
        for tok in _MAKE_SPLIT_RE.split(str(row.get("aliases") or "")):
            put(tok, _RANK_ALIAS, canonical, placeholder)
    return idx


def resolve_make(cell_text, makes_index):
    """MAKE cell -> {'candidates': [canonical...], 'placeholders': set,
                     'unmatched': [token...]}.

    candidates keep the cell's own order except that placeholder makes sink
    to the end. An empty cell returns no candidates -- the caller falls back
    to the item-type taxonomy (the behaviour a sheet with no MAKE column
    always had).
    """
    out = {"candidates": [], "placeholders": set(), "unmatched": []}
    t = norm_text(cell_text)
    if not t:
        return out
    real, placeholders = [], []
    for tok in _MAKE_SPLIT_RE.split(t):
        tok = tok.strip()
        if not tok:
            continue
        hit = makes_index.get(norm_text(tok))
        if hit is None:
            out["unmatched"].append(tok)
            continue
        _, canonical, placeholder = hit
        bucket = placeholders if placeholder else real
        if canonical not in real and canonical not in placeholders:
            bucket.append(canonical)
    out["candidates"] = real + placeholders
    out["placeholders"] = set(placeholders)
    return out


# --------------------------------------------------------------------------
# Spec parsing
# --------------------------------------------------------------------------
# Every field returns None when absent, so the caller can inherit it from the
# parent feeder (the same layering price_tender.py does with current_spec).
_RATING_RE = re.compile(r"(\d+(?:\.\d+)?)\s*A\b(?!/)", re.I)
_ICU_RE = re.compile(r"(\d+(?:\.\d+)?)\s*KA\b", re.I)
_CURVE_RE = re.compile(r"\b([BCD])\s*CURVE\b", re.I)
_VOLT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*V\s*(?:AC|DC)?\b", re.I)
_KVAR_RE = re.compile(r"(\d+(?:\.\d+)?)\s*KVAR\b", re.I)
_SQMM_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:SQ\.?\s*MM|SQMM|MM2)", re.I)
_CT_RE = re.compile(r"(\d+)\s*(?:-\s*\d+\s*)*/\s*(\d+)\s*A\b", re.I)
_VA_RE = re.compile(r"(\d+(?:\.\d+)?)\s*VA\b", re.I)
_CONTACTS_RE = re.compile(r"(\d+)\s*NO\s*\+\s*(\d+)\s*NC", re.I)
_DETUNE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*DETUNE", re.I)

_POLES = [
    (r"\bFP\b|\b4P\b|\bFOUR POLE\b", 4),
    (r"\bTPN?\b|\b3P\b|\bTHREE POLE\b", 3),
    (r"\bDP\b|\b2P\b|\bTWO POLE\b", 2),
    (r"\bSP\b|\b1P\b|\bSINGLE POLE\b", 1),
]
_COLOURS = [
    (r"\bRED\b", "RED"), (r"\bGREEN\b", "GREEN"), (r"\bAMBER\b", "AMBER"),
    (r"\bBLUE\b", "BLUE"), (r"\bYELLOW\b", "YELLOW"), (r"\bWHITE\b", "WHITE"),
]


def normalize_poles(text):
    t = norm_text(text)
    for pat, n in _POLES:
        if re.search(pat, t):
            return n
    return None


# LSIG / ETS name an electronic trip unit by its protection functions. A BOM that
# says both 'TM BASED' and 'WITH LSIG PROTECTION' is self-contradictory (MCC:185
# does exactly this) -- and LSIG wins, because only a microprocessor unit can
# deliver it. The contradiction is still reported rather than quietly resolved.
_MP_RE = re.compile(
    r"\bMP BASED\b|\bMICROPROCESSOR\b|\bELECTRONIC\b|\bLSIG\b|\bLSI\b|\bETS\s*\d")
_TM_RE = re.compile(r"\bTM BASED\b|\bTHERMAL[- ]MAGNETIC\b|\bTMD?\b")


def normalize_trip_type(text):
    """MCCB trip unit: thermal-magnetic vs microprocessor/electronic."""
    t = norm_text(text)
    if _MP_RE.search(t):
        return "MP"
    if _TM_RE.search(t):
        return "TM"
    return None


def trip_type_conflict(text):
    """True when a description claims BOTH a thermal-magnetic and an electronic
    trip unit. The answer is still MP, but the reviewer must be told.
    """
    t = norm_text(text)
    return bool(_MP_RE.search(t) and _TM_RE.search(t))


# Adjustable vs fixed overload separates LV525343 (Rs 53,380) from LV525343FT
# (Rs 45,240) -- same rating, same poles, same kA, same TM trip. A BOM almost
# never says which, so DEFAULT_TRIP_SETTING encodes the domain default: LT panel
# MCCBs are specified adjustable so they can be coordinated, and the reference
# workbook's human picks are adjustable in every case.
DEFAULT_TRIP_SETTING = "ADJ"


def normalize_trip_setting(text):
    t = norm_text(text)
    if re.search(r"\bFIXED THERMAL\b|\bNON[- ]ADJUSTABLE\b", t):
        return "FIXED"
    if re.search(r"\bADJUSTABLE\b|\bOVERLOAD SETTING\b|\bIR\s*=", t):
        return "ADJ"
    return None


def _num(m):
    if not m:
        return None
    v = float(m.group(1))
    return int(v) if v == int(v) else v


def parse_spec(text):
    """Parse a DESCRIPTION cell into a normalized spec dict.

    Fields absent from the text come back None so the caller can inherit them
    from the parent feeder / section header.
    """
    raw = text or ""
    t = norm_text(raw)
    ct = _CT_RE.search(t)
    con = _CONTACTS_RE.search(t)
    colour = next((c for pat, c in _COLOURS if re.search(pat, t)), None)
    return {
        "raw": raw.strip(),
        "rating_a": _num(_RATING_RE.search(t)),
        "poles": normalize_poles(t),
        "icu_ka": _num(_ICU_RE.search(t)),
        "trip_type": normalize_trip_type(t),
        "trip_conflict": trip_type_conflict(t),
        "trip_setting": normalize_trip_setting(t),
        "curve": (_CURVE_RE.search(t).group(1).upper()
                  if _CURVE_RE.search(t) else None),
        "voltage": _num(_VOLT_RE.search(t)),
        "colour": colour,
        "size_sqmm": _num(_SQMM_RE.search(t)),
        "kvar": _num(_KVAR_RE.search(t)),
        "contacts": (f"{con.group(1)}NO+{con.group(2)}NC" if con else None),
        "ct_ratio": (f"{ct.group(1)}/{ct.group(2)}" if ct else None),
        "va_burden": _num(_VA_RE.search(t)),
        "detuning_pct": _num(_DETUNE_RE.search(t)),
        "edo": bool(re.search(r"\bEDO\b|\bDRAW ?-?OUT\b", t)),
    }


def merge_spec(item_spec, parent_spec):
    """Layer an item's own spec over the inherited parent-feeder spec.

    The item's own value always wins; the parent only fills the None holes.
    Accessories (rotary handle, spreader link, phase barrier, releases) have an
    EMPTY description cell, so in practice they inherit almost everything.
    """
    out = dict(item_spec)
    for k, v in (parent_spec or {}).items():
        if k == "raw":
            continue
        if out.get(k) is None:
            out[k] = v
    return out


# --------------------------------------------------------------------------
# Frame bands
# --------------------------------------------------------------------------
# Accessories are priced by the PARENT breaker's frame, not by their own (they
# have no spec of their own). Verified from the reference workbook:
#   NSX250 frame -> LV429338_IN rotary handle @ 2870, LV431564 spreader @ 1420
#   NSX400/630   -> LV432598_IN rotary handle @ 5100, 32493   spreader @ 3590
#   NS800        -> 33623       rotary handle @ 24990
_NSX_FRAMES = [(100, "NSX100"), (160, "NSX160"), (250, "NSX250"),
               (400, "NSX400"), (630, "NSX630"), (800, "NS800"),
               (1600, "NS1600")]
_ENW_FRAMES = [(1600, "ENW1"), (4000, "ENW2")]


def frame_band(rating_a, family=None):
    """Smallest standard frame that carries `rating_a`.

    This is also how a non-standard requested rating gets resolved: PCC:173 is
    headed '500A FP MCCB' but is fitted with a 630A device, because 500A is not
    a standard frame. Rounding UP to the next frame is the domain-correct move.
    """
    if rating_a is None:
        return None
    table = _ENW_FRAMES if (family or "").upper().startswith("ENW") else _NSX_FRAMES
    for amps, name in table:
        if rating_a <= amps:
            return name
    return table[-1][1]


# --------------------------------------------------------------------------
# Schneider reference grammar
# --------------------------------------------------------------------------
# EasyPact NW ACB references are COMPOSITIONAL, which is why a plain string
# search for the sheet's models fails:
#
#   ENW  2      12       N          4       NW          6S
#   ^    frame  rating   breaking   poles   operation   trip unit
#                        (N | C)            MW=drawout manual
#                                           NW=drawout electrical
#                                           MF=fixed manual
#                                           NF=fixed electrical
#
# The price tables print only the base 6S / 2S trip variants; every other trip
# unit is published as arithmetic ("replace 6S by 6A, Add Rs 13930"). Those
# rules live in the `adders` sheet.
_ENW_RE = re.compile(
    r"^ENW(?P<frame>\d)(?P<rating>\d{2})(?P<breaking>[A-Z])(?P<poles>[34])"
    r"(?P<operation>[MNE][WF])(?P<trip>[0-9][A-Z])$"
)

# The 2-digit rating code follows the standard IEC rating series, NOT amps/100:
# 12 is 1250A (not 1200), 16 is 1600, 25 is 2500, 32 is 3200.
ENW_RATINGS = {
    "06": 630, "08": 800, "10": 1000, "12": 1250, "16": 1600,
    "20": 2000, "25": 2500, "32": 3200, "40": 4000,
}
ENW_CODES = {v: k for k, v in ENW_RATINGS.items()}


def enw_rating_amps(code):
    return ENW_RATINGS.get(str(code).zfill(2))


def enw_rating_code(amps):
    return ENW_CODES.get(int(amps))


def parse_enw_ref(ref):
    """Decompose an ENW reference, or None if it isn't one."""
    m = _ENW_RE.match(norm_model(ref))
    if not m:
        return None
    d = m.groupdict()
    return {
        "family": "EasyPact NW",
        "frame": f"ENW{d['frame']}",
        "rating_a": enw_rating_amps(d["rating"]),
        "breaking": d["breaking"],
        "poles": int(d["poles"]),
        "operation": d["operation"],
        "trip_unit": d["trip"],
    }


def build_enw_ref(frame, rating_a, breaking, poles, operation, trip_unit):
    """Compose an ENW reference from a spec. None if the rating is off-series."""
    code = enw_rating_code(rating_a)
    if code is None:
        return None
    return f"ENW{frame}{code}{breaking}{int(poles)}{operation}{trip_unit}"


def enw_base_ref(ref):
    """The base (tabulated) reference for an ENW ref: force the trip unit to
    the ...S variant its family is priced from. Returns (base_ref, trip_unit).
    """
    p = parse_enw_ref(ref)
    if not p:
        return None, None
    base_trip = p["trip_unit"][0] + "S"
    return build_enw_ref(p["frame"][3:], p["rating_a"], p["breaking"],
                         p["poles"], p["operation"], base_trip), p["trip_unit"]


# Acti9 MCB references encode their whole spec:
#   A9N  1P   06   C      GN
#        ^    ^    ^      ^
#        poles amps curve  range suffix
# The range suffix is NOT cosmetic -- it is the breaking capacity, and the two
# ranges are separately priced (A9N1P06CGN = Rs 535 @ 10kA on p94;
# A9N1P06CIN = Rs 601 @ 15kA on p95). A bare 'A9N1P06C' in a BOM is therefore
# ambiguous on the string alone and can only be resolved by its stated kA.
_A9N_RE = re.compile(
    r"^A9N(?P<poles>[1-4])P(?P<rating>\d{2})(?P<curve>[BCD])(?P<suffix>[A-Z]{2})?$")

# ComPact NSX: C 25 H 46 A250 -> frame 250, H=70kA, 4-pole, 250A
#   breaking: F=36kA  N=50kA  H=70kA
_C_RE = re.compile(
    r"^C(?P<frame>\d{2,3})(?P<breaking>[FNHS])(?P<poles>[34])6"
    r"(?:A(?P<rating>\d+)|[A-Z]+)")
_C_BREAKING = {"F": 36, "N": 50, "H": 70, "S": 100}


def decode_ref(ref):
    """Recover spec attributes from a Schneider reference itself.

    More reliable than table geometry, and it is what lets a BOM spec be turned
    back into a catalog lookup. Returns {} for references we cannot decode.
    """
    r = norm_model(ref)

    m = _A9N_RE.match(r)
    if m:
        d = m.groupdict()
        return {
            "family": "Acti 9",
            "poles": int(d["poles"]),
            "rating_a": int(d["rating"]),
            "curve": d["curve"],
            # 'GN' is the IEC 60898 xC60 range (Icn 10kA); 'IN' is the IEC
            # 60947-2 range (Icu 15kA <=40A). Left as None when unsuffixed.
            "icu_ka": {"GN": 10, "IN": 15}.get(d["suffix"] or ""),
        }

    m = _C_RE.match(r)
    if m:
        d = m.groupdict()
        return {
            "family": "ComPact NSX",
            "frame": f"NSX{d['frame']}0" if len(d["frame"]) == 2 else f"NSX{d['frame']}",
            "poles": int(d["poles"]),
            "icu_ka": _C_BREAKING.get(d["breaking"]),
            "rating_a": int(d["rating"]) if d["rating"] else None,
            "trip_type": "MP",
        }

    e = parse_enw_ref(r)
    if e:
        return {
            "family": "EasyPact NW",
            "frame": e["frame"],
            "rating_a": e["rating_a"],
            "poles": e["poles"],
            "operation": e["operation"],
            "trip_unit": e["trip_unit"],
        }
    return {}


# --------------------------------------------------------------------------
# Spec signatures (per item type -- only the attributes that matter)
# --------------------------------------------------------------------------
SIG_FIELDS = {
    "ACB": ["rating_a", "poles", "icu_ka"],
    "MCCB": ["rating_a", "poles", "icu_ka", "trip_type"],
    "MCB": ["rating_a", "poles", "icu_ka", "curve"],
    "CONTROL_MCB": ["rating_a", "poles", "icu_ka", "curve"],
    "MPCB": ["rating_a", "poles"],
    # Accessories carry no spec of their own -- they key on the parent's frame.
    "EXTENDED_ROTARY_HANDLE": ["parent_frame"],
    "SPREADER_LINK": ["parent_frame", "poles"],
    "PHASE_BARRIER": ["parent_frame"],
    "AUX_CONTACT": ["parent_frame"],
    "AUX_CONTACT_BLOCK": ["contacts"],
    "UV_RELEASE": ["parent_device", "voltage"],
    "SHUNT_RELEASE": ["parent_device", "voltage"],
    "CLOSING_COIL": ["parent_device", "voltage"],
    "MOTOR_MECHANISM": ["parent_device"],
    "AUX_CONTACTOR": ["rating_a", "contacts", "voltage"],
    "POWER_CONTACTOR": ["rating_a", "voltage"],
    "MAIN_CONTACTOR": ["rating_a", "voltage"],
    "STAR_CONTACTOR": ["rating_a", "voltage"],
    "DELTA_CONTACTOR": ["rating_a", "voltage"],
    "CAPACITOR_DUTY_CONTACTOR": ["kvar", "voltage"],
}


def spec_sig(item_type, spec, parent=None):
    """Stable signature tuple for (item_type, spec) -- only the fields that
    actually distinguish a part of this type.
    """
    fields = SIG_FIELDS.get(item_type, ["rating_a", "poles"])
    parent = parent or {}
    vals = []
    for f in fields:
        if f == "parent_frame":
            v = parent.get("frame")
        elif f == "parent_device":
            v = parent.get("item_type")
        else:
            v = spec.get(f)
        vals.append(norm_num(v) if f in _NUMERIC_KEY_FIELDS else str(v or ""))
    return (item_type,) + tuple(vals)


def sig_str(sig):
    return "|".join(str(x) for x in sig)


def catalog_sig(rec):
    """Idempotency signature for a catalog row."""
    return tuple(
        norm_num(rec.get(k)) if k in _NUMERIC_KEY_FIELDS else str(rec.get(k) or "")
        for k in CATALOG_KEY
    )


def adder_sig(rec):
    return tuple(str(rec.get(k) or "") for k in ADDER_KEY)


# --------------------------------------------------------------------------
# openpyxl helpers
# --------------------------------------------------------------------------
def read_sheet(path, sheet):
    """Return list[dict] of rows in `sheet`, keyed by header names."""
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h) if h is not None else "" for h in rows[0]]
    out = []
    for r in rows[1:]:
        if all(v is None for v in r):
            continue
        out.append({headers[i]: r[i] for i in range(len(headers))})
    return out


# Excel rejects control chars outright, and PDF text carries private-use glyphs
# (footnote markers) that ride along inside extracted headings. Scrub at the
# write boundary so no caller can poison the workbook.
_XL_ILLEGAL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f-]")


def clean_cell(v):
    if isinstance(v, str):
        return _XL_ILLEGAL_RE.sub("", v).strip()
    return v


def append_rows(path, sheet, records):
    """Append list[dict] to `sheet`, aligning to that sheet's header order."""
    wb = openpyxl.load_workbook(path)
    ws = wb[sheet]
    cols = SCHEMA[sheet]
    for rec in records:
        ws.append([clean_cell(rec.get(c, None)) for c in cols])
    wb.save(path)
    return len(records)


def next_seq(existing_ids, prefix):
    """Next zero-padded sequence id like PFX-0001 given existing ids."""
    mx = 0
    for i in existing_ids:
        if i and str(i).startswith(prefix + "-"):
            try:
                mx = max(mx, int(str(i).split("-")[-1]))
            except ValueError:
                pass
    return f"{prefix}-{mx + 1:04d}"


def parse_money(v):
    """'716,112' / '1,990' / 716112.0 / '-' / '' -> float or None."""
    if v is None:
        return None
    s = norm_text(v).replace(",", "").replace("`", "").replace("₹", "")
    s = s.replace("RS.", "").replace("RS", "").strip()
    if not s or s in {"-", "NA", "N/A", "ON REQUEST"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------
if __name__ == "__main__":
    ok = True

    def check(label, got, want):
        global ok
        good = got == want
        ok = ok and good
        print(f"  [{'PASS' if good else 'FAIL'}] {label}: {got!r}"
              + ("" if good else f"  (expected {want!r})"))

    print("norm_num / norm_text")
    check("norm_num(4) == norm_num(4.0)", norm_num(4), norm_num(4.0))
    check("norm_num(3.5)", norm_num(3.5), "3.5")
    # The sheet genuinely contains both of these. They MUST collapse.
    check("U+002D dash", norm_text("LED INDICATION - ON"), "LED INDICATION - ON")
    check("U+2010 dash", norm_text("LED INDICATION ‐ ON"), "LED INDICATION - ON")
    check("double space", norm_text("POWER  TERMINAL"), "POWER TERMINAL")
    check("leading TAB", norm_text("\tENW212H4NW6A"), "ENW212H4NW6A")

    print("norm_model")
    check("PUA glyph stripped", norm_model("33673 "), "33673")
    check("dotted ref kept", norm_model("MTZ350H16.0A4PED"), "MTZ350H16.0A4PED")
    # '_IN' must NOT be folded away: LV431564_IN is the 'Upto 100A' spreader at
    # Rs 940 and LV431564 is the '160/250A' spreader at Rs 1,270. Two parts.
    check("_IN kept", norm_model("LV431564_IN"), "LV431564IN")
    check("bare stays bare", norm_model("LV431564"), "LV431564")
    check("_IN != bare",
          norm_model("LV431564_IN") != norm_model("LV431564"), True)

    print("classify_item")
    check("MCB FOR UV -> CONTROL_MCB", classify_item("MCB FOR UV")[0], "CONTROL_MCB")
    check("MOTOR MECHNISM (sic)", classify_item("MOTOR MECHNISM - MCH")[0],
          "MOTOR_MECHANISM")
    check("THERMOSTATE (sic)", classify_item("THERMOSTATE")[0], "THERMOSTAT")
    check("MCCB - CVS -> MCCB", classify_item("MCCB - CVS")[0], "MCCB")
    check("BB LABOUR excluded", classify_item("BB LABOUR")[1], "labour")
    check("ENCLOSURE excluded",
          classify_item("ENCLOSURE 16 GAUGE CRCA SHEET...")[1],
          "fabrication - enclosure")
    check("LED is not Schneider",
          is_schneider_item(classify_item("LED INDICATION ‐ ON")[0]), False)
    check("MCCB is Schneider",
          is_schneider_item(classify_item("MCCB")[0]), True)
    # IMCC (design-team ABB) vocabulary
    check("OPENING COIL -> SHUNT_RELEASE",
          classify_item("OPENING COIL")[0], "SHUNT_RELEASE")
    check("ROTERY HANDLE (sic)",
          classify_item("ROTERY HANDLE")[0], "EXTENDED_ROTARY_HANDLE")
    check("EXTENDED HANDLE FOR MPCB",
          classify_item("EXTENDED HANDLE FOR MPCB")[0], "EXTENDED_ROTARY_HANDLE")
    check("I/C MCB -> CONTROL_MCB", classify_item("I/C MCB")[0], "CONTROL_MCB")
    check("EMG. STOP PUSH BUTTON",
          classify_item("EMG. STOP PUSH BUTTON")[0], "EMERGENCY_STOP")
    check("IMCC -> IMCC_MODULE", classify_item("IMCC")[0], "IMCC_MODULE")
    check("PROTOCOL CONVERTER ETHERNET",
          classify_item("PROTOCOL CONVERTER ETHERNET")[0], "PROTOCOL_CONVERTER")
    check("M1M 20B - 1 MODBUS -> MFM",
          classify_item("M1M 20B - 1 MODBUS")[0], "MFM")
    check("ADD ON BLOCK OF CONTACTOR",
          classify_item("ADD ON BLOCK OF CONTACTOR -2NO + 2NC")[0],
          "AUX_CONTACT_BLOCK")
    check("TRIP ALARM CONTACT FOR MPCB",
          classify_item("TRIP ALARM CONTACT FOR MPCB")[0], "AUX_CONTACT")
    check("VFD WITH DISPLAY", classify_item(
          "VFD WITH DISPLAY & DOOR MOUNTING KIT")[0], "VFD")

    print("resolve_make  (the makes-sheet router)")
    _mrows = [
        {"canonical_name": "SCHNEIDER", "aliases": "SCHNEIDER ELECTRIC|SE",
         "notes": ""},
        {"canonical_name": "SECURE", "aliases": "SECURE/ELMEASURE/REPUTED|ELMEASURE",
         "notes": ""},
        {"canonical_name": "SALZER", "aliases": "SALZER/REPUTED", "notes": ""},
        {"canonical_name": "REPUTED", "aliases": "STD|REPUTED|MAKE",
         "notes": "PLACEHOLDER - no model may be emitted"},
        {"canonical_name": "ABB", "aliases": "ABB INDIA|ABB LTD", "notes": ""},
    ]
    _midx = build_makes_index(_mrows)
    check("plain ABB", resolve_make("ABB", _midx)["candidates"], ["ABB"])
    r = resolve_make("SCHNEIDER/ SECURE/REPUTED", _midx)
    check("compound routes in order, placeholder last",
          r["candidates"], ["SCHNEIDER", "SECURE", "REPUTED"])
    check("REPUTED flagged placeholder", "REPUTED" in r["placeholders"], True)
    # The collision: REPUTED is an alias under SECURE and SALZER too, but the
    # canonical placeholder row must win the token.
    r = resolve_make("REPUTED", _midx)
    check("bare REPUTED stays placeholder",
          (r["candidates"], r["placeholders"]), (["REPUTED"], {"REPUTED"}))
    check("STD is the placeholder too",
          resolve_make("STD", _midx)["placeholders"], {"REPUTED"})
    check("alias ELMEASURE -> SECURE",
          resolve_make("ELMEASURE", _midx)["candidates"], ["SECURE"])
    check("unmapped named verbatim",
          resolve_make("CHOKE", _midx)["unmatched"], ["CHOKE"])
    check("empty cell -> no candidates",
          resolve_make("", _midx)["candidates"], [])

    print("parse_spec")
    s = parse_spec("630A, FP, 70 KA, MP BASED, WITH O/L, S/C & E/F PROTECTION")
    check("rating", s["rating_a"], 630)
    check("poles", s["poles"], 4)
    check("icu", s["icu_ka"], 70)
    check("trip", s["trip_type"], "MP")
    s = parse_spec("6A, SP, 10 kA, C CURVE")
    check("mcb rating", s["rating_a"], 6)
    check("mcb poles", s["poles"], 1)
    check("mcb curve", s["curve"], "C")
    s = parse_spec("10A, 2 NO + 2 NC, 230V AC")
    check("contacts", s["contacts"], "2NO+2NC")
    check("voltage", s["voltage"], 230)

    print("frame_band  (the accessory step-function)")
    check("250A -> NSX250", frame_band(250), "NSX250")
    check("400A -> NSX400", frame_band(400), "NSX400")
    check("630A -> NSX630", frame_band(630), "NSX630")
    # PCC:173 is headed '500A FP MCCB' but fitted with a 630A device.
    check("500A rounds UP to NSX630", frame_band(500), "NSX630")
    check("800A -> NS800", frame_band(800), "NS800")

    print("ENW reference grammar")
    check("parse ENW212N4NW6S rating",
          parse_enw_ref("ENW212N4NW6S")["rating_a"], 1250)
    check("parse poles", parse_enw_ref("ENW212N4NW6S")["poles"], 4)
    check("build round-trips",
          build_enw_ref("2", 1250, "N", 4, "NW", "6S"), "ENW212N4NW6S")
    # The sheet's ref uses trip unit 6A, which is NOT tabulated -- it is the 6S
    # base plus a published adder.
    check("6A ref -> 6S base", enw_base_ref("ENW212N4NW6A")[0], "ENW212N4NW6S")
    check("6A ref -> trip 6A", enw_base_ref("ENW212N4NW6A")[1], "6A")

    print("decode_ref  (spec recovered from the reference itself)")
    a = decode_ref("A9N1P06CGN")
    check("A9N poles", a["poles"], 1)
    check("A9N rating", a["rating_a"], 6)
    check("A9N curve", a["curve"], "C")
    # This is the disambiguation that matters: GN is the 10kA range (p94),
    # IN is the 15kA range (p95), and they are priced differently (535 vs 601).
    check("A9N ...GN is 10kA", a["icu_ka"], 10)
    check("A9N ...IN is 15kA", decode_ref("A9N1P06CIN")["icu_ka"], 15)
    c = decode_ref("C25H46A250")
    check("NSX frame", c["frame"], "NSX250")
    check("NSX icu (H=70kA)", c["icu_ka"], 70)
    check("NSX poles", c["poles"], 4)
    check("NSX rating", c["rating_a"], 250)

    print("parse_money")
    check("comma money", parse_money("716,112"), 716112.0)
    check("dash -> None", parse_money("-"), None)
    check("On Request -> None", parse_money("On Request"), None)

    print()
    print("SELF-TEST:", "ALL PASS" if ok else "FAILURES ABOVE")
    raise SystemExit(0 if ok else 1)
