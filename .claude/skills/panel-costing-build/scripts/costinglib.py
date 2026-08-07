"""Shared library for the panel-costing-build skill.

Single source of truth for:
  - the kit-master schema (tab -> column order)
  - feeder-header parsing (a client's "320A FP MCCB" -> device/rating/poles)
  - the derivation rules the audit ACTUALLY validated (and the ones it refuted)
  - kit selection, keyed on (archetype, device, role, rating band)

The one rule of this file: **encode what the reference sheets prove, and refuse
to derive what they contradict.** Several plausible-looking rules were tested
against all 5 independent reference workbooks and failed; they are recorded in
REFUTED below so nobody re-adds them.

Dependency-light (openpyxl only). Copied verbatim into the skill's scripts/.
"""
import re
import unicodedata

# --------------------------------------------------------------------------
# Kit-master schema  (a Google Sheet; one dict key per tab)
# --------------------------------------------------------------------------
SCHEMA = {
    # One row per component SLOT in a kit. A kit is an ordered master list with
    # include-flags, NOT a fixed row list: a topological sort over every observed
    # block found zero ordering cycles *within* an archetype, so one canonical
    # order exists and every real feeder block is a subsequence of it. The team
    # already works this way -- BOQ-3's 800A block numbers its rows 1,2,3,8,9,10,
    # skipping 4-7, the fingerprint of deleting rows from a master template.
    "kits": [
        "kit_id", "seq", "item_description", "description_tmpl", "make",
        "qty_expr", "unit", "parent_item", "include_when", "basis_tmpl",
        "source", "notes",
    ],
    # Selection. The 4th key (panel_archetype) is load-bearing: without it,
    # "MCCB outgoing" has 10 conflicting definitions and ZERO rows common to all
    # of them (a 125A MCCB outgoing is 3 rows in BOQ-1 and 9 rows in SLD-3).
    # With it, the same group collapses to one identical sequence.
    # `variant` is a 5th key, used where one (archetype, device, role) genuinely
    # covers two different builds:
    #   - capacitor stages: the FAMILY changes the row list, not just the
    #     numbers. detuned-525 uses ILLUMINATED PUSH BUTTONs; detuned-480 uses
    #     LED INDICATION + a SELECTOR SWITCH. Merged, every stage gets both.
    #   - a DG incomer is not a mains incomer: it carries an AMF relay and a DG-
    #     sensing MCB, and has no VMR.
    "kit_rules": [
        "rule_id", "panel_archetype", "device", "role", "variant",
        "rating_min", "rating_max", "kit_id", "priority", "notes",
    ],
    "archetypes": ["archetype", "description", "source_tabs", "notes"],
    # kW -> starter component sizing. Observed lookup, NOT a formula (see REFUTED).
    "sizing": [
        "table", "key", "mcb_a", "contactor_a", "mpd_range",
        "power_wire_sqmm", "power_terminal_sqmm", "source", "notes",
    ],
    # The capacitor-stage families. There are FIVE, not two.
    "kvar_stages": [
        "family", "stage_kvar", "has_reactor", "reactor_kvar", "reactor_qty",
        "can_kvar", "can_qty", "can_voltage", "contactor_kvar", "contactor_qty",
        "switch_device", "switch_rating_a", "power_wire_sqmm", "source", "notes",
    ],
    "makes": ["item_type", "default_make", "notes"],
    # The MISC. ITEMS and GENERAL tail blocks, appended to every panel.
    "tail_blocks": [
        "archetype", "block", "seq", "item_description", "description_tmpl",
        "make", "qty_expr", "unit", "basis_tmpl", "source", "notes",
    ],
    # Panel-level inputs the client's feeder list does NOT contain. The build
    # stops and asks rather than guess any of these.
    "panel_params": ["param", "description", "required", "example"],
}

KIT_KEY = ["kit_id", "seq"]

# --------------------------------------------------------------------------
# Rules the audit REFUTED. Do not re-add these; they were tested and they fail.
# --------------------------------------------------------------------------
REFUTED = {
    "kit_key_without_archetype":
        "Keying kits on (device, role, rating) alone gives 'MCCB outgoing' 10 "
        "conflicting definitions with 0 common rows. Archetype is required.",
    "apfc_incomer_next_frame_strictly_greater":
        "115 kVAr computes to 159.99 A (not 160.0); 'next frame > I' predicts "
        "160A but the sheet uses 200A. Use the 1.1x rule -- and even that fails "
        "the 600 kVAr ACB case (834 A -> they used 1250A), which is REVIEW.",
    "kvar_50_implies_mccb":
        "BOQ-1's 50 kVAr stage is TWO 25 kVAr sub-blocks on 63A MCBs, and "
        "SLD-2's stage MCCBs carry no spreader link. Use the 1.8x rule.",
    "two_capacitor_stage_kits":
        "There are five: plain-440V (x2 flavours), detuned-480V (ratio NOT "
        "constant), detuned-525V (x1.324), and a fixed contactor-less bank.",
    "led_on_colour_is_derivable":
        "Holds for ACBs (incomer GREEN/RED, outgoing RED/GREEN) and TRIP=AMBER "
        "is 37/37. But capacitor stages contradict themselves inside ONE tab: "
        "SLD-2's 10 kVAr stage is RED/GREEN, its 20/50/100 kVAr are GREEN/RED. "
        "Per-kit field with a default; never a rule.",
    "ka_from_rating":
        "Breaking capacity tracks the PANEL's fault level, not the feeder. The "
        "same 250A feeder appears at 25, 36 and 70 kA in different panels. It "
        "is a panel parameter -- ask, never guess.",
    "phase_barrier_ge_400":
        "Fails both ways: the 800A MCCB has NO phase barrier in all 4 of its "
        "appearances, while 250A/315A INCOMERS do have one. Band 400-630 "
        "outgoing in PCC (6/6); on incomers it is author discretion.",
}

# --------------------------------------------------------------------------
# Text normalization  (lifted verbatim from panellib.py -- keep behaviour identical)
# --------------------------------------------------------------------------
# The corpus contains BOTH 'LED INDICATION - ON' (U+002D) and the same string
# with U+2010 (ALLREF's MCC tab). Without dash-folding the keys split silently.
_DASHES = "‐‑‒–—―−­"
_DASH_RE = re.compile("[" + _DASHES + "]")
_WS_RE = re.compile(r"\s+")
_PUA_RE = re.compile(r"[-]")


def norm_num(v):
    """Canonical string for a number so 4, 4.0, '4' all compare equal."""
    if v is None or v == "":
        return ""
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except (TypeError, ValueError):
        return str(v)


def norm_text(s):
    """Fold a free-text cell to a stable comparison key.

    NFKC -> strip PUA glyphs -> fold every Unicode dash -> collapse whitespace
    -> strip -> upper. The whitespace collapse is what makes the corpus's
    double-spaced 'POWER  WIRE' compare equal to 'POWER WIRE'.
    """
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    s = _PUA_RE.sub("", s)
    s = _DASH_RE.sub("-", s)
    s = _WS_RE.sub(" ", s)
    return s.strip().upper()


# --------------------------------------------------------------------------
# Item aliases
# --------------------------------------------------------------------------
# The corpus spells the same part several ways, and the misspellings are the
# team's own long-standing house vocabulary. Fold them to ONE canonical key so
# the kit library does not grow a duplicate row per typo -- but the canonical
# string itself lives in the kit master, where the team can change it. We are
# not silently "correcting" their wording; we are stopping it splitting the key.
ITEM_ALIASES = {
    "AUXILARY CONTACT": "AUXILIARY CONTACT",          # sic
    "SPREDER LINK": "SPREADER LINK",                  # sic
    "CONTROL TERMINALS": "CONTROL TERMINAL",
    "POWRE WIRE": "POWER WIRE",                       # sic (BOQ-2)
    "POWRE TERMINAL": "POWER TERMINAL",               # sic (BOQ-2)
    "ACB - C-POWER": "ACB",                           # a range name, not a part
    "MOTOR MECHANISM - MCH": "MOTOR MECHNISM - MCH",  # the team's spelling wins
    "ROTARY HANDLE": "EXTENDED ROTARY HANDLE",
    "FAN WITH FILTER": "COOLING FAN",
    "THERMOSTATE": "THERMOSTAT",                      # sic
}


def canon_item(s):
    """Canonical ITEM DESCRIPTION key (alias-folded)."""
    t = norm_text(s)
    return ITEM_ALIASES.get(t, t)


# --------------------------------------------------------------------------
# Standard frames
# --------------------------------------------------------------------------
MCB_FRAMES = [6, 10, 16, 20, 25, 32, 40, 50, 63]
MCCB_FRAMES = [100, 125, 160, 200, 250, 320, 400, 500, 630, 800]
ACB_FRAMES = [800, 1000, 1250, 1600, 2000, 2500, 3200, 4000, 5000, 6300]
ALL_FRAMES = sorted(set(MCB_FRAMES + MCCB_FRAMES + ACB_FRAMES))

VOLTS = 415.0
SQRT3 = 1.7320508075688772


def line_current(kvar, volts=VOLTS):
    """Line current drawn by a kVAr bank at `volts`."""
    return kvar * 1000.0 / (SQRT3 * volts)


def next_frame(amps, frames=None, tol=0.01):
    """Smallest standard frame that carries `amps`.

    `tol` exists because the arithmetic lands a hair over a frame and the team
    still uses that frame: a 20 kVAr stage computes to 50.08 A and they fit a
    50A MCB, not a 63A. Without the tolerance every such case rounds up one
    frame and the BOM is wrong. Kept at 1% -- the widest real overshoot in the
    corpus is 0.16%, so anything looser starts under-sizing genuine loads.
    """
    if amps is None:
        return None
    frames = frames or ALL_FRAMES
    threshold = amps * (1.0 - tol)
    for f in frames:
        if f >= threshold:
            return f
    return None


# --------------------------------------------------------------------------
# Derivations that the audit CONFIRMED
# --------------------------------------------------------------------------
STAGE_MULTIPLIER = 1.8   # stage switching device
STAGE_MIN_A = 16         # smallest TP D-curve MCB stocked
APFC_INCOMER_MULTIPLIER = 1.1  # IEC 60831 capacitor overcurrent allowance


def stage_device(stage_kvar):
    """Switching device for one capacitor stage.

    1.8 x I_stage, rounded to a standard frame, floored at 16A. Verified against
    every stage in the corpus: 5->16, 10->25, 20->50, 25->63, 50->125, 100->250.

    Returns (device, rating_a). <=63A is an MCB (D curve); >=100A is an MCCB.
    """
    target = STAGE_MULTIPLIER * line_current(stage_kvar)
    rating = next_frame(max(target, STAGE_MIN_A))
    if rating is None:
        return (None, None)
    return ("MCB" if rating <= 63 else "MCCB", rating)


# CT primaries are stocked in standard ratios, so a 630A feeder is metered by a
# 600/5A CT, not a '630/5A' one -- which does not exist. Verified against every
# CT in the corpus; the only rating that shifts is 630.
CT_PRIMARIES = [50, 75, 100, 125, 150, 200, 250, 300, 320, 400, 500, 600, 800,
                1000, 1250, 1600, 2000, 2500, 3200, 4000, 5000]


def ct_primary(rating_a):
    """Nearest standard CT primary for a feeder rating."""
    if rating_a is None:
        return None
    return min(CT_PRIMARIES, key=lambda p: (abs(p - rating_a), p))


def apfc_incomer(bank_kvar):
    """Incomer breaker for an APFC bank.

    `next frame > 1.1 x I`. Fits 4/5 observed (115->200, 100->160, 510->800,
    80->125). It does NOT fit the 600 kVAr case, which is in the ACB band and
    where the team used 1250A against a computed 834 A -- so anything landing
    above the MCCB range is returned as REVIEW rather than guessed.

    Returns (device, rating_a, confidence) where confidence is 'REVIEW' when the
    rule is out of its validated range.
    """
    amps = line_current(bank_kvar)
    target = APFC_INCOMER_MULTIPLIER * amps
    if target > MCCB_FRAMES[-1]:
        # ACB band: the one place the rule is known to fail.
        return ("ACB", next_frame(target, ACB_FRAMES), "REVIEW")
    return ("MCCB", next_frame(target, MCCB_FRAMES), "60%")


# --------------------------------------------------------------------------
# Feeder-header parsing
# --------------------------------------------------------------------------
_POLES = [
    (r"\bFP\b|\b4P\b|\bFOUR POLE\b", 4, "FP"),
    (r"\bTPN\b|\bTP\b|\b3P\b", 3, "TP"),
    (r"\bDP\b|\b2P\b", 2, "DP"),
    (r"\bSP\b|\b1P\b", 1, "SP"),
]
# Order matters: MCCB before MCB (else 'MCCB' matches the 'MCB' pattern), and
# the corpus typo 'MCCN' (BOQ-3's 125A feeder header) must resolve to MCCB.
_DEVICES = [
    (r"\bMCCN\b", "MCCB"),          # sic -- BOQ-3 typo
    (r"\bMCCB\b", "MCCB"),
    (r"\bACB\b", "ACB"),
    (r"\bATS\b", "ATS"),
    (r"\bRCBO\b", "RCBO"),          # before RCCB: RCBO must not match \bRCCB\b
    (r"\bRCCB\b", "RCCB"),
    (r"\bMPCB\b", "MPCB"),
    (r"\bMCB\b", "MCB"),
    (r"\bFIXED CAPACITOR\b", "FIXED_CAPACITOR"),   # before KVAR
    # No leading \b: Colourtex writes '25KVAR CAPACITOR' with the number
    # attached, and there is no word boundary between '5' and 'K'.
    (r"KVAR\b", "CAPACITOR_STAGE"),
    (r"\bVFD\b", "VFD"),
    # The DC plug-socket sheets head each feeder by the socket itself:
    # '3-PIN PLUG+SOCKET', '1-PH PLUG+SOCKET'.
    (r"\bPLUG\s*[+&/]?\s*SOCKET\b|\bSOCKET\s*[+&/]?\s*PLUG\b", "PLUG_SOCKET"),
    # Motor starters. The LT PANELS corpus writes them three ways: '15KW S/D
    # STARTER' (IMCC), '50HP/37KW S/D' (Colourtex MCC, no word STARTER), and
    # '12.5HP/9.3KW RDOL' (SCREW-MCC). RDOL must be its own pattern -- \bDOL\b
    # does not match inside RDOL.
    (r"\bRDOL\b", "STARTER"),
    (r"\bS\s*/\s*D\b|\bSTAR DELTA\b", "STARTER"),
    (r"\bDOL\b|\bSTARTER\b", "STARTER"),
    (r"\bCHANGEOVER\b|\bC/O\b", "CHANGEOVER"),
    # The IMCC sheets abbreviate: "CONTROL X'MER : 2 KVA".
    (r"\bCONTROL\s+(?:TRANSFORMER|X'?MER)\b", "CONTROL_TRANSFORMER"),
    # The design-team IMCC sheets cost the panel's communication drawer (IO
    # interfaces, Ethernet switch, SMPS) as its own feeder block.
    (r"\bIMCC MODULE ACCESS\b", "IMCC_MODULE"),
    (r"\bMISC\.?\s*ITEMS?\b", "MISC"),
]
# Starter sub-type: a DOL, a star-delta and an RDOL starter are different
# builds (one contactor vs three + timer), so the sub-type is part of the kit
# variant, never blended. RDOL is checked before DOL for the same \b reason.
_STARTER_TYPES = [
    (r"\bRDOL\b", "RDOL"),
    (r"\bS\s*/\s*D\b|\bSTAR DELTA\b", "SD"),
    (r"\bDOL\b", "DOL"),
]
_RATING_RE = re.compile(r"(\d+(?:\.\d+)?)\s*A\b")
_KVAR_RE = re.compile(r"(\d+(?:\.\d+)?)\s*KVAR\b")
_KW_RE = re.compile(r"(\d+(?:\.\d+)?)\s*KW\b")
_HP_RE = re.compile(r"(\d+(?:\.\d+)?)\s*HP\b")
_KVA_RE = re.compile(r"(\d+(?:\.\d+)?)\s*KVA\b")
_PINS_RE = re.compile(r"([35])\s*-?\s*PIN\b")
_PHASE_RE = re.compile(r"([13])\s*-?\s*PH(?:ASE)?\b")

# Standard IEC motor HP -> kW pairs, exactly as the corpus prints them
# ('50HP/37KW', '12.5HP/9.3KW', '20HP/15KW', ...). Used ONLY when the header
# states HP without kW (Yash's IMCC: '5 HP DOL STARTER'). An HP outside this
# table returns kw=None and the feeder lands in REVIEW -- never computed via
# 0.746, which reproduces none of the corpus pairs.
HP_TO_KW = {
    0.5: 0.37, 1: 0.75, 1.5: 1.1, 2: 1.5, 3: 2.2, 5: 3.7, 7.5: 5.5,
    10: 7.5, 12.5: 9.3, 15: 11, 20: 15, 25: 18.5, 30: 22, 40: 30,
    50: 37, 60: 45, 75: 55, 100: 75, 125: 90, 150: 110,
}


def parse_feeder(text):
    """Parse a feeder-block header like '320A FP MCCB', '5 KVAR' or
    '15KW S/D STARTER'.

    Returns a dict with device / rating_a / poles / poles_label / kvar / kw /
    hp / kva / starter_type. Every field is None when absent -- the caller
    decides whether to ask. kw falls back to the standard HP_TO_KW pair when
    only HP is stated; a non-standard HP stays None (REVIEW, never computed).
    """
    t = norm_text(text)
    device = None
    for pat, dev in _DEVICES:
        if re.search(pat, t):
            device = dev
            break
    poles = poles_label = None
    for pat, n, label in _POLES:
        if re.search(pat, t):
            poles, poles_label = n, label
            break
    starter_type = None
    if device == "STARTER":
        for pat, st in _STARTER_TYPES:
            if re.search(pat, t):
                starter_type = st
                break
    kvar = _KVAR_RE.search(t)
    kw = _KW_RE.search(t)
    hp = _HP_RE.search(t)
    kva = _KVA_RE.search(t)
    rating = _RATING_RE.search(t)
    pins = _PINS_RE.search(t)
    phase = _PHASE_RE.search(t)
    kw_val = float(kw.group(1)) if kw else None
    hp_val = float(hp.group(1)) if hp else None
    if kw_val is None and hp_val is not None:
        kw_val = HP_TO_KW.get(hp_val)
    return {
        "raw": t,
        "device": device,
        "rating_a": float(rating.group(1)) if rating else None,
        "poles": poles,
        "poles_label": poles_label,
        "kvar": float(kvar.group(1)) if kvar else None,
        "kw": kw_val,
        "hp": hp_val,
        "kva": float(kva.group(1)) if kva else None,
        "starter_type": starter_type,
        "pins": int(pins.group(1)) if pins else None,
        "phase": int(phase.group(1)) if phase else None,
    }


def feeder_variant(f):
    """The kit-variant string for kW/kVA-keyed devices.

    Motor-starter and VFD kits are per-kW, like capacitor stages are per-kVAr:
    the MPCB, contactor and wire all scale with the motor (a 0.37 kW DOL takes
    a 2.5A MPCB + 9A contactor; a 2.2 kW takes 10A + 26A). One kit per
    (kW, sub-type), selected exactly -- an unseen kW returns no kit and the
    row is REVIEW, because interpolating a contactor model is inventing one.

    Shared by learn_kits (keying what it learned) and build_costing (asking
    for it back) -- the two sides MUST produce the same string.
    """
    dev = f.get("device")
    kw = f.get("kw")
    if dev == "VFD" and kw is not None:
        return f"{norm_num(kw)}KW"
    if dev == "STARTER" and kw is not None:
        return f"{norm_num(kw)}KW-{f.get('starter_type') or 'DOL'}"
    if dev == "CONTROL_TRANSFORMER" and f.get("kva"):
        return f"{norm_num(f['kva'])}KVA"
    # A plug-socket feeder is keyed by the socket, not an amp band: the DC
    # sheets write '3-PIN' / '5-PIN' or '1-PH' / '3-PH'. Kept literal --
    # 3-PIN and 1-PH are usually the same thing, but equating them is a
    # commercial call the sheets never make.
    if dev == "PLUG_SOCKET":
        if f.get("pins"):
            return f"{f['pins']}PIN"
        if f.get("phase"):
            return f"{f['phase']}PH"
    return ""


# --------------------------------------------------------------------------
# Kit selection
# --------------------------------------------------------------------------
def select_kit(rules, archetype, device, role, rating_a, variant=""):
    """Pick the kit_id for a feeder. Returns None when no kit matches.

    Returning None is a first-class outcome, not an error: the ATS exists only
    in BOQ-1 in the whole corpus, so a sheet with an ATS and no ATS kit must
    emit REVIEW rather than borrow an MCCB kit. The hold-out test relies on this.
    """
    best, best_pri = None, -1
    for r in rules:
        if norm_text(r.get("device")) != norm_text(device):
            continue
        if norm_text(r.get("role")) != norm_text(role):
            continue
        if norm_text(r.get("panel_archetype")) != norm_text(archetype):
            continue
        if norm_text(r.get("variant")) != norm_text(variant):
            continue
        lo, hi = r.get("rating_min"), r.get("rating_max")
        if rating_a is not None:
            if lo not in (None, "") and rating_a < float(lo):
                continue
            if hi not in (None, "") and rating_a > float(hi):
                continue
        pri = int(r.get("priority") or 0)
        if pri > best_pri:
            best, best_pri = r.get("kit_id"), pri
    return best


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------
def _selftest():
    ok = True

    def check(label, got, want):
        nonlocal ok
        good = got == want
        ok = ok and good
        print(f"  {'PASS' if good else 'FAIL'}  {label}: {got!r}"
              + ("" if good else f"  (want {want!r})"))

    print("norm_text")
    # The two dash codepoints must fold to one key, or the kit rows split.
    check("U+2010 dash folds", norm_text("LED INDICATION ‐ ON"),
          "LED INDICATION - ON")
    check("ASCII dash same key", norm_text("LED INDICATION - ON"),
          "LED INDICATION - ON")
    check("double space collapses", norm_text("POWER  WIRE"), "POWER WIRE")
    check("nbsp collapses", norm_text("CONTROL WIRE "), "CONTROL WIRE")

    print("norm_num")
    check("4 == 4.0", norm_num(4), norm_num(4.0))
    check("2.5 kept", norm_num(2.5), "2.5")

    print("frames")
    check("500A -> 500", next_frame(500), 500)
    check("520A -> 630", next_frame(520, MCCB_FRAMES), 630)
    check("tolerance: 50.08 -> 50", next_frame(50.08, MCB_FRAMES), 50)
    # ...but the tolerance must not swallow a real overshoot.
    check("tolerance does not under-size: 55 -> 63", next_frame(55, MCB_FRAMES), 63)

    print("stage_device  (1.8x, floor 16A)")
    for kvar, want in [(5, ("MCB", 16)), (10, ("MCB", 25)), (20, ("MCB", 50)),
                       (25, ("MCB", 63)), (50, ("MCCB", 125)),
                       (100, ("MCCB", 250))]:
        check(f"{kvar} kVAr", stage_device(kvar), want)

    print("apfc_incomer  (next frame > 1.1 x I)")
    check("115 kVAr -> 200A", apfc_incomer(115)[:2], ("MCCB", 200))
    check("100 kVAr -> 160A", apfc_incomer(100)[:2], ("MCCB", 160))
    check("510 kVAr -> 800A", apfc_incomer(510)[:2], ("MCCB", 800))
    check("80 kVAr -> 125A", apfc_incomer(80)[:2], ("MCCB", 125))
    # The one the rule is known NOT to fit -- it must degrade to REVIEW, not lie.
    check("600 kVAr -> REVIEW (ACB band)", apfc_incomer(600)[2], "REVIEW")

    print("parse_feeder")
    f = parse_feeder("320A FP MCCB")
    check("320A FP MCCB", (f["device"], f["rating_a"], f["poles_label"]),
          ("MCCB", 320.0, "FP"))
    f = parse_feeder("63A FP MCB")
    check("63A FP MCB", (f["device"], f["rating_a"]), ("MCB", 63.0))
    f = parse_feeder("125A FP MCCN")   # the BOQ-3 typo must still resolve
    check("125A FP MCCN (typo)", f["device"], "MCCB")
    f = parse_feeder("5 KVAR")
    check("5 KVAR", (f["device"], f["kvar"]), ("CAPACITOR_STAGE", 5.0))
    f = parse_feeder("2.2KW DOL STARTER")
    check("2.2KW DOL STARTER", (f["device"], f["kw"], f["starter_type"]),
          ("STARTER", 2.2, "DOL"))
    f = parse_feeder("320A FP ATS")
    check("320A FP ATS", f["device"], "ATS")

    print("parse_feeder (LT PANELS corpus forms)")
    f = parse_feeder("50HP/37KW S/D")          # Colourtex MCC: no word STARTER
    check("50HP/37KW S/D", (f["device"], f["kw"], f["starter_type"]),
          ("STARTER", 37.0, "SD"))
    f = parse_feeder("12.5HP/9.3KW RDOL")      # SCREW-MCC; \bDOL\b misses RDOL
    check("12.5HP/9.3KW RDOL", (f["device"], f["kw"], f["starter_type"]),
          ("STARTER", 9.3, "RDOL"))
    f = parse_feeder("20 HP DOL STARTER")      # Yash IMCC: HP only -> std pair
    check("20 HP DOL -> 15 kW", (f["device"], f["kw"], f["starter_type"]),
          ("STARTER", 15.0, "DOL"))
    f = parse_feeder("17 HP DOL STARTER")      # non-standard HP -> None, REVIEW
    check("non-std HP -> kw None", f["kw"], None)
    f = parse_feeder("15KW VFD FEEDER")
    check("15KW VFD FEEDER", (f["device"], f["kw"]), ("VFD", 15.0))
    f = parse_feeder("CONTROL X'MER : 2 KVA")
    check("CONTROL X'MER : 2 KVA", (f["device"], f["kva"]),
          ("CONTROL_TRANSFORMER", 2.0))
    f = parse_feeder("IMCC MODULE ACCESS")
    check("IMCC MODULE ACCESS", f["device"], "IMCC_MODULE")
    f = parse_feeder("25KVAR CAPACITOR")       # number attached: no \b before K
    check("25KVAR CAPACITOR", (f["device"], f["kvar"]),
          ("CAPACITOR_STAGE", 25.0))
    f = parse_feeder("3-PIN PLUG+SOCKET")
    check("3-PIN PLUG+SOCKET", (f["device"], f["pins"]), ("PLUG_SOCKET", 3))
    f = parse_feeder("1-PH PLUG+SOCKET")
    check("1-PH PLUG+SOCKET", (f["device"], f["phase"]), ("PLUG_SOCKET", 1))

    print("feeder_variant  (must match between learn_kits and build_costing)")
    check("15 kW S/D", feeder_variant(parse_feeder("15KW S/D STARTER")),
          "15KW-SD")
    check("0.37 kW DOL", feeder_variant(parse_feeder("0.37KW DOL STARTER")),
          "0.37KW-DOL")
    check("VFD", feeder_variant(parse_feeder("15KW VFD FEEDER")), "15KW")
    check("3-PIN socket", feeder_variant(parse_feeder("3-PIN PLUG+SOCKET")),
          "3PIN")
    check("1-PH socket", feeder_variant(parse_feeder("1-PH PLUG+SOCKET")),
          "1PH")
    check("plain MCCB -> no variant",
          feeder_variant(parse_feeder("320A FP MCCB")), "")

    print("select_kit")
    rules = [
        {"panel_archetype": "PCC-metered", "device": "MCCB", "role": "outgoing",
         "rating_min": 400, "rating_max": 630, "kit_id": "K-MCCB-PCC", "priority": 1},
    ]
    check("in band", select_kit(rules, "PCC-metered", "MCCB", "outgoing", 500),
          "K-MCCB-PCC")
    check("out of band -> None",
          select_kit(rules, "PCC-metered", "MCCB", "outgoing", 800), None)
    # No ATS kit exists anywhere -> must be None, never a borrowed MCCB kit.
    check("unknown device -> None",
          select_kit(rules, "PCC-metered", "ATS", "incomer", 320), None)

    print()
    print("SELF-TEST: " + ("ALL PASS" if ok else "FAILURES"))
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if _selftest() else 1)
