"""pointlib.py -- turn a BOQ line's own words into a point spec.

The description is the base (user, 2026-07-30). Everything here reads the line's text
and nothing else; rates come from the MasterPricingSheet via `mastersheet.py`.

Every decision returns a value AND a basis, and anything assumed beyond the client's
words carries a reduced confidence naming the assumption -- the same discipline the
panel and gland skills use. A confident wrong answer is the only unacceptable outcome.

    python pointlib.py        # self-test
"""
from __future__ import annotations

import math
import re
import sys

import pwlib as PW

# --- point types ------------------------------------------------------------
PRIMARY = "PRIMARY"
SECONDARY = "SECONDARY"
SWITCHBOARD = "SWITCHBOARD"
MAIN_LINE = "MAIN_LINE"
FAN = "FAN"
BELL = "BELL"
EXHAUST_FAN = "EXHAUST_FAN"
AC = "AC"
TWO_WAY_LIGHT = "TWO_WAY_LIGHT"
SOCKET_6A_POINT = "SOCKET_6A_POINT"
SOCKET_16A_POINT = "SOCKET_16A_POINT"
MULTI_GANG = "MULTI_GANG"
DATA_OUTLET = "DATA_OUTLET"          # RJ-45 / RJ-11
COMPUTER_BOARD = "COMPUTER_BOARD"    # house board: 2 switches + 3 sockets
MATERIAL_PIPE = "MATERIAL_PIPE"      # "25mm pipe" -- conduit by the metre, no point
# A SCHEDULE-OF-MATERIALS BOQ prices every component on its own line instead of
# bundling them into a point rate: the wire by the metre in one section, the
# conduit by the metre in another, the modular board in a third and its back box
# in a fourth. 100TPM section 8 is written that way -- 8.3 is wire, 8.4-8.7 is
# conduit, 8.2.1/8.2.2 are boards "Without GI Back Box" and 8.2.3 is the box.
# Each of these buys ONE thing, so each prices ONE leg; folded into a point type
# they would each acquire a whole point's worth of parts nobody asked for.
MATERIAL_WIRE = "MATERIAL_WIRE"      # "2.5 sqmm wires" by the metre -- wire only
MATERIAL_BOX = "MATERIAL_BOX"        # "3 Module" back box, per piece -- box only

POINT_TYPES = {PRIMARY, SECONDARY, SWITCHBOARD, MAIN_LINE, FAN, BELL, EXHAUST_FAN,
               AC, TWO_WAY_LIGHT, SOCKET_6A_POINT, SOCKET_16A_POINT, MULTI_GANG,
               DATA_OUTLET, COMPUTER_BOARD, MATERIAL_PIPE, MATERIAL_WIRE,
               MATERIAL_BOX}

# The team writes these lines in shorthand. Expanded BEFORE classification so
# "16A sw soc" reads the same as "16A switch socket". `swicth` is their own typo.
_ABBREV = [
    (r"\bSWICTH\b", "SWITCH"), (r"\bSW\b", "SWITCH"),
    (r"\bSOC\b", "SOCKET"), (r"\bSKT\b", "SOCKET"),
    (r"\bBD\b", "BOARD"), (r"\bREG\b", "REGULATOR"),
]


def expand(desc):
    """Normalized text with the team's shorthand written out."""
    t = PW.norm_text(desc or "")
    for pat, full in _ABBREV:
        t = re.sub(pat, full, t)
    return t

# House defaults when the description states no length at all (SOP).
HOUSE_LENGTH = {PRIMARY: 6.0, SECONDARY: 3.0, MAIN_LINE: 1.0,
                MATERIAL_PIPE: 1.0, MATERIAL_WIRE: 1.0}
# Priced per metre: the "1.0" above is the unit these are quoted in, not a house
# assumption about an unstated run. See `parse_length`.
PER_METRE = (MAIN_LINE, MATERIAL_PIPE, MATERIAL_WIRE)
# Buys exactly one thing. Every other leg is absent BY DESIGN on these, so an
# absent role is the right answer there and never a problem -- the same reasoning
# that stopped a conduit-only line from being failed for carrying no wire.
MATERIAL_ONLY = {MATERIAL_PIPE, MATERIAL_WIRE, MATERIAL_BOX}
# SOP: "Normally we use 1sqmm wire X 2C". Vadodara prices every point line off its
# 1 sq.mm row. Used only when the line names no size, and always flagged.
HOUSE_WIRE_MM2 = 1.0
HOUSE_WIRE_FAMILY = "FR"

# The four house standard items carry a FIXED fitting recipe, not a length
# derivation -- they are marked "not in boq" on the team's sheet. Kept as typed.
FIXED_KIT = {FAN: (1, 9, 5, 3), BELL: (1, 9, 5, 3), EXHAUST_FAN: (1, 9, 5, 3)}

# --- how a switch board is put together -------------------------------------
# THE RULE (learned from the Vadodara project sheet, 7 rows for 7): the plate and
# the box are sized by ADDING UP THE MODULES of the devices that sit in them.
# A switch is 1 module, a socket 2, a fan regulator 2.
MODULES = {
    "SWITCH_6A": 1, "SWITCH_6A_2WAY": 1, "SWITCH_16A": 1, "BELL_PUSH": 1,
    "SOCKET_6A": 2, "SOCKET_16A": 2, "FAN_REGULATOR": 2, "SWITCH_DP": 2,
    # Read off the same Legrand folios: the 16A 2-way switch (679210) is 1M like
    # its 1-way twin, and a 3-pin socket is 3M (679226/679229). The 25A socket and
    # the modular MCB are NOT in the loaded book -- their module counts are taken
    # from the nearest part Legrand does print (a 3-pin socket 3M, a DP device 2M)
    # so the PLATE still sizes sensibly while the device itself reports missing.
    "SWITCH_16A_2WAY": 1, "SOCKET_25A": 3, "MCB_DP_25A": 2, "MCB_SP": 1,
}
# Roles the loaded price book has no part for, so a line asking for one must say
# which part is missing rather than silently substituting a near neighbour.
NO_LISTED_PART = {"SOCKET_25A", "MCB_DP_25A", "MCB_SP"}
# The sizes Legrand actually makes. A total that falls between them snaps UP --
# there is no 5M or 7M plate, so a 7-module board takes an 8M plate and 8M box.
PLATE_SIZES = [1, 2, 3, 4, 6, 8, 12]
BOX_SIZES = [1, 3, 4, 6, 8, 12]        # the 1M box is the "1/2 module" part

# DEVICES only -- the plate and box are derived from the module count, never
# hardcoded. (role, qty)
SWITCH_DEVICES = {
    FAN: [("SWITCH_6A", 1), ("FAN_REGULATOR", 1)],           # 1+2 = 3M
    BELL: [("BELL_PUSH", 1)],                                # 1M
    EXHAUST_FAN: [("SWITCH_6A", 1), ("SOCKET_6A", 1)],       # 1+2 = 3M
    AC: [("SWITCH_DP", 1)],                                  # 2M
    SOCKET_6A_POINT: [("SWITCH_6A", 1), ("SOCKET_6A", 1)],   # 1+2 = 3M
    SOCKET_16A_POINT: [("SWITCH_16A", 1), ("SOCKET_16A", 1)],  # 1+2 = 3M
    # A house board: 2 switches (2M) + 3 sockets (6M) = 8M, off the PPMH sheet
    # (AI=Z3*2, AK=Z5*3, AH=8M plate). Its name states no devices, so the kit is
    # the house recipe.
    COMPUTER_BOARD: [("SWITCH_6A", 2), ("SOCKET_6A", 3)],
    DATA_OUTLET: [],          # the outlet itself is added by rating, below
    MAIN_LINE: [],
    MATERIAL_PIPE: [],
    MATERIAL_WIRE: [],
    # A back box on its own line. Its ONE part is the box, sized by the module
    # count the line itself prints ("3 Module"), and it is added in
    # `parse_switch_kit` rather than here because the size is read, not fixed.
    MATERIAL_BOX: [],
}
# RJ-45 / RJ-11 data outlets. One module each, in a 1M plate and box.
DATA_ROLES = [("RJ45", "DATA_RJ45"), ("RJ11", "DATA_RJ11")]
# SECONDARY is NOT in the table above on purpose. A looped secondary point normally
# carries no switch (SOP; Vadodara 22-b is empty) -- but the line can ask for one,
# and then it gets one (the earlier BOQ's L-5 says "2 way switch to be consider").
# The description governs, so this is decided per line, not per type.
_SWITCH_MENTION = re.compile(r"\bSWITCH\b|\bBELL\s*PUSH\b")

# "Primary Light Point CONTROLLED BY 10 Amp MCB ... EXCLUDING MCB (For High Bay
# Lights)" (Test 1 E.1.3). The control device is an MCB in the distribution board,
# which is how a high-bay circuit is actually switched -- there is no wall switch
# at the point at all, and the line then says the MCB itself is out of scope. So
# the switch block is EMPTY: no switch, no plate, no box.
#
# The default in `parse_switch_kit` is a 1-way 6A switch, and applied here it
# invented a switch + 1M plate + 1M box on all 45 points -- 312.12 each, 14,045
# of switchgear the BOQ explicitly excludes. The line states its own control
# device; read it rather than defaulting past it.
_MCB_CONTROLLED = re.compile(r"\bCONTROLLED?\s+BY\b[^.]{0,40}?\bMCBS?\b")

# A SWITCH BOARD NAMED AS A ROUTE ENDPOINT IS WHERE THE LINE GOES, NOT WHAT IT IS.
#
# CLAUDE.md already records this for the sub-mains case -- "(DB TO SWITCH BOARD)
# is where the sub-mains goes, not what the item is" -- but that guard only fires
# on two counted conductor groups, which is cable-schedule language. 100TPM 8.1.1
# writes the same fact in point language and states ONE group:
#
#   (a) "Circuit point From LDB TO SWITCH BOARD - Avg Length 25 Mtr..."
#   (b) "Primary point From SWITCH BOARD TO First Light Fitting - Avg Length 10..."
#
# Both matched SWITCHBOARD on the endpoint, and a SWITCHBOARD is built x2 (it is
# switched from both ends), so line (b) -- which calls itself a PRIMARY POINT in
# its own first two words -- was priced as a doubled board.
#
# The subject test is positional and needs no vocabulary: a board that is the
# ITEM is described ("...switch-socket Switchboard with 3R, 4 sq.mm..."), while a
# board that is a DESTINATION sits immediately beside FROM or TO.
_BOARD_AS_ROUTE = re.compile(
    r"\b(?:FROM|TO)\s+(?:THE\s+)?SWITCH\s*BOARD\b|"
    r"\bSWITCH\s*BOARD\s+TO\b")
# "6A switch socket SEPARATE" -- two boards, not one combined plate
_SEPARATE_RE = re.compile(r"\bSEPARATE\b|\bSEPERATE\b")


def plate_and_box(modules):
    """A module total -> the plate and box that hold it. Snaps UP to a real size."""
    if not modules:
        return []
    plate = next((s for s in PLATE_SIZES if s >= modules), PLATE_SIZES[-1])
    box = next((s for s in BOX_SIZES if s >= modules), BOX_SIZES[-1])
    return [(f"PLATE_{plate}M", 1), (f"BOX_{box}M", 1)]

# --- classification ---------------------------------------------------------
# Ordered: first match wins, so the more specific pattern comes first.
# EXHAUST FAN must beat FAN; SECONDARY must beat PRIMARY's generic "point wiring".
_TYPE_PATTERNS = [
    # Material lines first -- "25mm pipe" is conduit by the metre, no point at all,
    # and would otherwise fall through to a point pattern.
    # "25mm pipe" as its own line, and Adani's "Supply & laying of 20/25 mm
    # diameter PVC conduit" (1,050 m) which states the same item in a sentence.
    # The size need not start the line, but PIPE/CONDUIT must follow it closely
    # so a point line that merely mentions a conduit is not swallowed.
    # The unanchored form must only fire when the PIPE IS THE ITEM. Nearly every
    # point line ends by naming the conduit it is drawn through ("...FRLS wires
    # in 25mm FRLS GI conduit"), and MATERIAL_PIPE is matched first, so without
    # the guard the team's own L-3 and L-6 switchboard lines both became lengths
    # of bare pipe -- a 60 m board priced as 1 m of conduit.
    (MATERIAL_PIPE, re.compile(
        r"^\s*\d+\s*MM\s+(?:PIPE|CONDUIT)\b|"
        r"^(?!.*\b(?:SWITCH|SOCKET|POINT|FAN|BOARD|BELL|REGULATOR)\b)"
        r".*?\d+\s*MM\b[^.]{0,24}?\b(?:PIPE|CONDUIT)\b|"
        # A conduit SECTION HEADING states no size at all -- "GI conduit",
        # "U-PVC Heavy Duty Conduit", "Supply & Installation of GI flexible
        # conduit" -- and the sizes are the lines beneath it ("19mm - 16 SWG
        # thick", "25mm"). The heading is the only place the item is named, so
        # it has to classify for `section_type` to carry it down; without this
        # every one of 100TPM's four conduit sections came back "no
        # point-wiring wording in this line" and 1,650 m went unpriced.
        # Same guard as above, PLUS the conductor words: this alternative needs
        # no size at all, so it is the loosest in the file and the only thing
        # keeping it honest is what the line may NOT say. A run line names both
        # its wire and its conduit ("...3C x 2.5sq.mm ... FRLS WIRE and 25mm
        # Class 'B' MS conduits"), and without WIRE/WIRING in the guard this
        # claimed it as bare pipe -- the exact trap the anchored alternatives
        # above already document, reached by a different route.
        r"^(?!.*\b(?:SWITCH|SOCKET|POINT|FAN|BOARD|BELL|REGULATOR|WIRING|"
        r"WIRES?|CABLES?)\b)"
        r".*\bCONDUITS?\b")),
    # Wire by the metre, its own line -- "1.5 sqmm Wires that is - R or Y or B or
    # Black or Green Wire" (100TPM 8.3.x, 8,970 m of it). A schedule BOQ sells the
    # wire separately from the point, so this line buys CONDUCTOR and nothing
    # else. It must not reach a point pattern: with no length of its own it would
    # inherit the job's primary run and acquire a pipe, fittings and a switch.
    # Guarded on the absence of every point/board word, the same shape
    # MATERIAL_PIPE uses -- a point line that merely names its conductors
    # ("...WITH 3 NOS OF 2.5SQMM PVC FRLS WIRES") must stay a point.
    # The guard must be plural-tolerant and must exclude the ROUTE words. A run
    # line states its conductors the same way this line does -- "...using 3C x
    # 2.5sq.mm flexible Copper FRLS WIRE and 25mm Class 'B' MS CONDUITS" -- and
    # `\bCONDUIT\b` does not match "CONDUITS", so the first cut of this pattern
    # claimed that line as bare wire. What separates them is that a run says
    # where it goes and what it is drawn through; a material line says neither.
    (MATERIAL_WIRE, re.compile(
        r"^(?!.*\b(?:POINT|SWITCH|SOCKET|FAN|BOARD|BELL|REGULATOR|CONDUITS?|"
        r"PIPES?|WIRING|FROM)\b)"
        r".*?\d+(?:\.\d+)?\s*(?:SQ\.?\s*MM|SQMM|MM2)\b[^.]{0,40}?\bWIRES?\b")),
    # A back box on its own line. The whole description is the module size --
    # "2 Module" / "3 Module" -- and it means nothing without its section
    # heading ("8.2.3 GI Back Box"), so the heading is what classifies it and
    # this pattern only has to catch the heading. `section_type` then carries it
    # down to the size-only lines beneath, which is the mechanism a BOQ that
    # states the item once and then lists sizes already relies on.
    (MATERIAL_BOX, re.compile(r"\bBACK\s*BOX\b|\bBACKBOX\b")),
    (DATA_OUTLET, re.compile(r"\bRJ\s*-?\s*(?:45|11)\b")),
    (COMPUTER_BOARD, re.compile(r"\bCOMPUTER\s+BOARD\b")),
    # A MODULAR BOARD -- devices in a front plate, with NO run of its own. A
    # schedule BOQ writes the board as its own line and the wiring as another, so
    # this line buys the devices and the plate only.
    #
    # It must be matched BEFORE the point patterns, and above FAN in particular:
    # 100TPM 8.2.1.11/17/18 read "...modular type switch with press fit type front
    # plate ... with 1 no electronic heavy duty FAN REGULATOR", and \bFAN\b claimed
    # all three as fan POINTS -- a 6 m run, conduit, fittings and a house fan kit
    # invented for a line that is a board on a wall. A fan REGULATOR is a module in
    # a plate, not a fan point, the same way a fan HOOK is a fixing accessory.
    #
    # "Front plate" with a device and no POINT/length wording is unambiguous board
    # language; requiring the absence of the run words is what keeps a real
    # "fan point ... with front plate" out.
    (MULTI_GANG, re.compile(
        r"^(?!.*\b(?:POINT|WIRING|MTR|METRE|METER|LENGTH|RUNNING)\b)"
        r"(?=.*\b(?:SWITCH|SOCKET|MCB|REGULATOR|DIMMER)\b)"
        r".*\b(?:FRONT\s*PLATE|COVER\s*PLATE)\b")),
    (EXHAUST_FAN, re.compile(r"\bEXHAUST\b")),
    (AC, re.compile(r"\bA\.?\s?C\.?\s+POINT\b|\bAIR\s*CONDITION")),
    (BELL, re.compile(r"\bBELL\b")),
    (FAN, re.compile(r"\bFAN\s+POINT\b|\bFAN\b(?!.*\bREGULATOR\b.*\bONLY\b)")),
    # A board carrying several sockets/switches -- "2 nos. of ... and 1 no. of ...".
    # It MUST name a socket or a switch: the mains/sub-mains lines are written the
    # same way ("2 nos. of 1.5 sq mm wires and 1 no. of 1.0 sq mm") and are cable
    # runs, not boards.
    (MULTI_GANG, re.compile(r"(?=.*\b(?:SOCKET|SWITCH)\b)"
                            r"(?:\d+\s*NOS?\.?\s+OF\b.*\bAND\b.*\d+\s*NOS?\.?\s+OF\b|"
                            r"\bON\s+ONE\s+BOARD\b)")),
    # "6A switch socket" / "16A switch socket" -- a switch AND a socket together.
    # A BOQ may instead write "6/16 A x 5 pin 250 volt SOCKET OUTLET point": the
    # same item, spelled with neither "switch socket" nor a board word. Adani's
    # 4.1.4 and 4.1.6 are written that way -- 326 of the job's points -- and
    # matched nothing, so 4.1.6 came back N/A while 4.1.4 fell through to
    # SWITCHBOARD on the incidental words "on switch board" (the board is where
    # the socket sits, not what the item is) and was doubled to a 12 m run.
    # Both spellings live HERE, never in a per-job workaround -- the rule the
    # cable engine states for UOM/UNIT.
    (SOCKET_16A_POINT, re.compile(r"\b(?:6/)?1[56]\s*A\b[^.]{0,20}\bSWITCH\s*-?\s*"
                                  r"SOCKET\b|\bSWITCH\s+SOCKET\b(?=.*\b1[56]\s*A\b)|"
                                  r"\b(?:6/)?1[56]\s*A\b[^.]{0,40}\bSOCKET\s+OUTLET\b")),
    (SOCKET_6A_POINT, re.compile(r"\b[56]\s*A\b[^.]{0,20}\bSWITCH\s*-?\s*SOCKET\b|"
                                 r"\bSWITCH\s+SOCKET\b|"
                                 r"\b[56]\s*A\b[^.]{0,40}\bSOCKET\s+OUTLET\b")),
    # "One light point controlled by two 6A TWO WAY SWITCH" states the two-way
    # after the point, so the POINT-follows-TWO-WAY forms below never matched and
    # it fell through to PRIMARY -- one switch and one run where the item is
    # switched from both ends. Spelled with the WORD "two"; the "- 2 way switch
    # to be consider" note on the team's own L-3/L-4/L-5 uses the DIGIT and is
    # deliberately left to the existing handling.
    (TWO_WAY_LIGHT, re.compile(r"\bTWO\s*-?\s*WAY\b.*\b(?:LIGHT\s+)?POINT\b|"
                               r"\b2\s*-?\s*WAY\s+LIGHT\s+POINT\b|"
                               r"\bTWO\s*-?\s*WAY\s+SWITCH\b")),
    # "WIRING FOR CIRCUIT MAINS" is how Adani heads its 2,850 m of sub-mains.
    (MAIN_LINE, re.compile(r"\bCIRCUIT\s+MAINS?\b|"
                           r"\bCABLE\s+WIRING\b|\bFROM\s+LDB\s+TO\s+SWITCH\s*BOX\b|"
                           r"\bMAIN\s*LINE\b|\bMAINS\s*/\s*SUB\s*-?\s*MAINS\b|"
                           r"\bSUB\s*-?\s*MAINS\b")),
    (SECONDARY, re.compile(r"\bSECONDARY\b|\bHALF\s+POINT\b|\bLOOPED\s+FROM\b")),
    (SWITCHBOARD, re.compile(r"\bSWITCH\s*BOARD\b|\bSITC\b")),
    # "Circuit point" is 100TPM's wording for the full point from the LDB to the
    # switch board -- a POINT (its unit is Nos and it states its own 25 m run),
    # not the per-metre "circuit mains" MAIN_LINE already matches above.
    (PRIMARY, re.compile(r"\bPRIMARY\b|\bFULL\s+POINT\b|\bPOINT\s+WIRING\b|"
                         r"\bLIGHT\s+POINT\b|\bCIRCUIT\s+POINT\b")),
]


def classify_point_type(desc):
    """(point_type, confidence, basis). None when the line is not a wiring point."""
    d = expand(desc)
    if not d:
        return None, 0, "empty description"
    # A SCOPE NOTE IS NOT A LINE ITEM, whatever device word it happens to carry --
    # and this test must run BEFORE the type patterns, not after them. It used to
    # sit at the bottom, reachable only when nothing matched, and guarded just the
    # two board types. So Test-1's method paragraph ("...flexible conduit /
    # inspection L bends, FAN HOOKS wherever required, cable glands & terminations
    # using tinned copper lugs...") matched \bFAN\b, returned FAN at 100%, and was
    # priced as a fan point: a fabricated 2,012.43 item for something the BOQ does
    # not ask for, carrying a fan regulator and a 3M board.
    #
    # A fan HOOK is a fixing accessory, not a fan point -- the third instance of
    # the trap CLAUDE.md records for the gland skill ("insulated" was the cable,
    # "flexible" was the earth braid, "Al/copper" was the mapping). A word in a
    # scope paragraph belongs to the noun beside it, and the paragraph as a whole
    # is not an item.
    if looks_like_scope(desc):
        return None, 0, ("reads as the section's scope note, not a line item "
                         "(it enumerates several device families)")
    for ptype, rx in _TYPE_PATTERNS:
        if rx.search(d):
            # "2 nos. of 1.5 sq mm and 1 no. of 1.0 sq mm ... (DB TO SWITCH BOARD)"
            # is a sub-mains RUN whose route happens to name a switch board. Two
            # counted conductor groups is cable-schedule language -- no board line
            # is ever written that way -- so the run wins over the board wording.
            # Only over the board types: a real point line states ONE group.
            if (ptype in (SWITCHBOARD, MULTI_GANG) and parse_mixed_wire(desc)
                    and not looks_like_scope(desc)):
                return (MAIN_LINE, 90,
                        "two counted conductor groups: a sub-mains run priced per "
                        "metre; the board wording is its route, not the item")
            if ptype == SWITCHBOARD and _BOARD_AS_ROUTE.search(d):
                # The board is this line's destination, not its subject. Keep
                # looking: the line's real type is stated elsewhere in it
                # ("Primary point ...", "Circuit point ...").
                continue
            return ptype, 100, f"description says {rx.search(d).group(0).lower()!r}"
    # A bare run spec with no wording at all -- "2.5X2C + 1.5X1C" (PPMH H.8.x).
    # Two conductor groups and nothing else means a sub-mains run, priced per metre.
    if parse_mixed_wire(desc) and not looks_like_scope(desc):
        return (MAIN_LINE, 90,
                "the line is only a conductor spec (two runs), so it is a "
                "sub-mains run priced per metre")
    if looks_like_scope(desc):
        return None, 0, ("reads as the section's scope note, not a line item "
                         "(it enumerates several device families)")
    return None, 0, "no point-wiring wording in this line"


# --- wire -------------------------------------------------------------------
# A conductor area is written three ways -- "2.5 SQ.MM", "2.5 SQMM" and "2.5 MM2"
# (norm_text folds the superscript in "mm²" to a plain 2). Adani's circuit-mains
# lines use the third: "Phase & Neutral : - 2.5 mm2 Cu. FR WIRE (2 Nos.)", 2,850 m
# of it, and with only the SQ.MM spelling accepted every one of them parsed as
# "no size". The gland skill hit the identical gap on mm2/mm2.
# Longest alternative first, so "SQ MM" cannot be half-matched by "MM".
_SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:SQ\.?\s*MM|MM\s*2\b|MM2\b)")
_CORES_RE = re.compile(r"(\d+(?:\.\d+)?)\s*C\s*[XX*]")
_RUNS_RE = re.compile(r"\b(\d+)\s*R\b")
# A THIRD way of stating the count, after the size instead of before it:
# "Phase & Neutral : - 2.5 mm2 Cu. FR WIRE (2 Nos.)". Left unread, the house
# 3-conductor assumption put a third conductor on Adani's 4.2, which states two.
# NOTE the name: a plain `_NOS_RE` already exists further down this file (the
# multi-gang count) and silently overwrote this one -- the count went unread and
# the house 3-conductor assumption stood. Distinct concepts need distinct names.
_PAREN_NOS_RE = re.compile(r"\(\s*(\d+)\s*NOS?\.?\s*\)")
# "Earth : - 1.0 mm2 Cu. FR WIRE (1 No.)" written as its own row under the run.
_EARTH_ROW_RE = re.compile(r"\s*EARTH\b[^0-9]{0,12}(\d+(?:\.\d+)?)\s*"
                           r"(?:SQ\.?\s*MM|MM\s*2\b|MM2\b)")
_FRLS_RE = re.compile(r"\bFR\s*-?\s*LS(?:H|F)?\b|\bFRLSH?\b|\bLSZH\b|\bLSH\b")


# "2.5X2C + 1.5X1C" -- two 2.5 phase/neutral wires plus one 1.5 earth. The EARTH
# CAN BE A SMALLER SIZE than phase and neutral, and the line says so (PPMH H.8.2/8.3).
_MIX_RE = re.compile(r"(\d+(?:\.\d+)?)\s*X\s*(\d+)\s*C")

# The SAME run written out in words: "2 nos. of 1.5 sq mm wires and 1 no. of 1.0
# sq mm ...". Vadodara 33-a..d are worded, PPMH H.8.x are compact, and they are
# the same product -- read only the compact form and four real sub-mains lines
# come back N/A while their twins on another sheet price fine. Count FIRST here
# ("2 nos. of 1.5"), size second, which is the reverse of the compact form.
_WORDED_MIX_RE = re.compile(
    r"(\d+)\s*NOS?\.?\s*OF\s*(\d+(?:\.\d+)?)\s*SQ\.?\s*MM")

# A THIRD way of writing the same run, and the plainest: "2 Wire x 2.5 sqmm with
# 1.5 mm earth wire" (Test 1 E.2.1-E.2.3). Count first, size second like the
# worded form, but the earth is not a second COUNTED group -- it is named outright
# as "earth wire", so there is exactly one of it.
#
# Read by neither of the two patterns above, all three of Test 1's mains lines
# came back "no point-wiring wording in this line" -- 3,750 + 1,600 + 650 = 6,000
# running metres, the largest quantities on the sheet, silently dropped. A run
# that prices as nothing is the failure mode this repo guards hardest against.
_EARTHED_RUN_RE = re.compile(
    r"(\d+)\s*WIRES?\s*[XX*]\s*(\d+(?:\.\d+)?)\s*SQ\.?\s*MM\b"
    r"(?:.*?\bWITH\b.*?(\d+(?:\.\d+)?)\s*(?:SQ\.?\s*)?MM\b[^.]*?\bEARTH\b)?")


# A section's SCOPE PARAGRAPH also contains "2 Nos. of 1.0 sq.mm and 1 no of 1.0
# sq.mm" -- Vadodara's is 959 characters and describes the whole method: conduits,
# bends, tees, junction boxes, switches, sockets, cover plates, metal boxes,
# holders, ceiling roses. Read as an item it prices a sub-mains run that is not in
# the BOQ at all.
#
# It is told apart STRUCTURALLY -- a scope note enumerates many device families at
# once, where a line item names one thing. (The gland skill's rule: discriminate
# structurally, not by a length cap. The length test is only a backstop, because
# no real line item runs to 400 characters.) Both precedents are in CLAUDE.md.
_FAMILY_WORDS = ("SOCKET", "SWITCH", "CEILING ROSE", "COVER PLATE", "JUNCTION BOX",
                 "HOLDER", "CONDUIT", "REGULATOR", "BELL")
_SCOPE_MAX_LEN = 400

# A scope note is written in ENUMERATION GRAMMAR -- it lists what the work
# "shall include", trailing off in "etc." and "wherever required". A line item
# specifies one deliverable and never hedges. That is the second signal, and it
# is needed once this test gates EVERY line rather than just the two board types
# (see `classify_point_type`), because family count alone cannot separate:
#
#   L-6      "SITC of 2-Way, 3 Nos. 6A switch ... 4 sq.mm ... 25mm FRLS GI
#             conduit"  -> switch + socket + conduit = 3 families, and a REAL
#             switchboard item. Refusing it silently dropped a whole line.
#   Test-1   "Wiring SHALL INCLUDE ALL NECESSARY ... saddles, spacers, bends,
#    row 3    couplings, collars ETC. ... fan hooks WHEREVER REQUIRED ..."
#             -> also 3 families, and not one digit in 462 characters.
#
# "No numbers" looks like the discriminator and is not: the Vadodara scope note
# quotes "2 Nos. of 1.0 sq.mm" and is still a scope note. The hedging is what
# holds -- both scope notes carry it, neither real item does.
_ENUMERATION = re.compile(r"\bETC\b|\bSHALL\s+(?:INCLUDE|BE)\b|\bALL\s+NECESSARY\b|"
                          r"\bWHEREVER\s+REQUIRED\b|\bAS\s+REQUIRED\b|"
                          r"\bAS\s+PER\s+(?:SITE|THE\s+REQUIREMENT)\b|"
                          r"\bCOMPLETE\s+TO\s+THE\s+SATISFACTION\b")


def looks_like_scope(desc):
    """True if this reads as a section scope note rather than one line item."""
    d = PW.norm_text(desc or "")
    if len(d) > _SCOPE_MAX_LEN:
        return True
    if not _ENUMERATION.search(d):
        return False
    return sum(1 for w in _FAMILY_WORDS if w in d) >= 3


# --- what a section's scope note settles about the WIRE ----------------------
# A scope note carries down, and what is inherited is a DECISION, never the text
# (the rule the gland skill follows). Here the only decision a scope can settle
# is the wire FAMILY -- and it settles it only when the FRLS word is describing
# the WIRE. Test 1 has the same word doing two different jobs, one section apart:
#
#   E.1 (light points)  "...with MS/GI/FRLS PVC/FLEXIBLE CONDUITS/raceways..."
#                       -> FRLS is one of four CONDUIT materials. Says nothing
#                          about the wire; those points stay plain FR.
#   E.2 (mains)         "...circuit mains of FRLS PVC insulated copper WIRES..."
#                       -> FRLS is the WIRE. All three mains lines are FR-LSH.
#
# Lift the token out of its sentence and every light point on the job silently
# becomes FR-LSH on the strength of a word describing plastic pipe. So the test
# is adjacency to a wire noun, the same shape as `glandlib._INSULATED_RE`
# (which requires a lug word within two tokens for exactly this reason).
_SCOPE_WIRE_FRLS = re.compile(
    r"\bFR\s*-?\s*LS[HF]?\b(?:\s+\w+){0,4}?\s+(?:WIRES?|CONDUCTORS?|CABLES?)\b")


def scope_wire_family(desc):
    """The wire family a section scope settles, or None if it settles none."""
    d = PW.norm_text(desc or "")
    if not d:
        return None
    m = _SCOPE_WIRE_FRLS.search(d)
    if not m:
        return None
    # "FRLS PVC/FLEXIBLE conduits ... wires" -- a conduit noun between the two
    # means the FRLS belongs to the pipe, not to the wire further down the list.
    if re.search(r"\bCONDUITS?\b|\bRACEWAYS?\b|\bPIPES?\b", m.group(0)):
        return None
    return "FR_LSH"


def parse_mixed_wire(desc):
    """(pn_size, pn_cores, earth_size, earth_cores) or None if not written that way."""
    d = expand(desc)
    hits = _MIX_RE.findall(d)
    if len(hits) >= 2:
        (a_size, a_n), (b_size, b_n) = hits[0], hits[1]
        return float(a_size), int(a_n), float(b_size), int(b_n)
    worded = _WORDED_MIX_RE.findall(d)
    if len(worded) >= 2:
        (a_n, a_size), (b_n, b_size) = worded[0], worded[1]
        return float(a_size), int(a_n), float(b_size), int(b_n)
    # "2 Wire x 2.5 sqmm with 1.5 mm earth wire" -- one named earth conductor.
    m = _EARTHED_RUN_RE.search(d)
    if m and m.group(3):
        return float(m.group(2)), int(m.group(1)), float(m.group(3)), 1
    return None


def parse_wire_spec(desc):
    """(size_mm2, family, conductors, confidence, basis)."""
    d = expand(desc)
    mixed = parse_mixed_wire(desc)
    if mixed:
        pn, n_pn, e, n_e = mixed
        fam = "FR_LSH" if _FRLS_RE.search(d) else "FR"
        return (pn, fam, n_pn + n_e, 100,
                f"description states the runs separately: {n_pn} x {pn:g} sq.mm "
                f"phase/neutral + {n_e} x {e:g} sq.mm earth")
    m = _SIZE_RE.search(d)
    if not m:
        return None, None, 3, 0, "no wire size in the description"
    size = float(m.group(1))

    family = "FR_LSH" if _FRLS_RE.search(d) else "FR"
    fam_txt = "FRLS" if family == "FR_LSH" else "plain FR"

    mc = _CORES_RE.search(d) or _RUNS_RE.search(d) or _PAREN_NOS_RE.search(d)
    cores = int(float(mc.group(1))) if mc else 3
    # The house pulls single-core wires, not multicore cable: phase + neutral +
    # earth, all at the same size. Every reference row does this.
    basis = (f"description says {size:g} sq.mm {fam_txt}; "
             f"{cores} conductors pulled as single-core wire")
    conf = 100 if mc else 85
    if not mc:
        basis += " (conductor count not stated, 3 assumed)"
    return size, family, cores, conf, basis


# --- length -----------------------------------------------------------------
_RANGE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:-|TO)\s*(\d+(?:\.\d+)?)\s*"
                       r"(?:MTRS?|METERS?|METRES?|M)\b")
_SINGLE_RE = re.compile(r"(?:LENGTH|LENGHT|UPTO|UP\s+TO|CONSIDERED\s+UPTO|MAX)"
                        r"\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*"
                        r"(?:MTRS?|MTS?|METERS?|METRES?|M)\b")


def parse_length(desc, point_type, primary_length=None):
    """(metres, confidence, basis).

    A stated RANGE is taken at its UPPER bound -- 25-30 -> 30, 12-16 -> 16,
    10-12 -> 12, three for three on the team's own sheet.
    """
    d = PW.norm_text(desc or "")
    m = _RANGE_RE.search(d)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        hi, lo = max(lo, hi), min(lo, hi)
        return hi, 100, f"description says {lo:g}-{hi:g} m; upper bound taken"
    m = _SINGLE_RE.search(d)
    if m:
        return float(m.group(1)), 100, f"description says {float(m.group(1)):g} m"

    if point_type in (SWITCHBOARD, TWO_WAY_LIGHT):
        # Two switch positions, so two runs. Vadodara 22-c is 12 m against a 6 m
        # primary -- exactly 2x.
        if primary_length:
            return (primary_length * 2, 90,
                    f"no length stated; 2 x the primary point ({primary_length:g} m)")
        return None, 0, "no length stated and no primary point to double"
    if point_type in (FAN, BELL, EXHAUST_FAN, AC):
        if primary_length:
            return (primary_length, 80,
                    f"house standard item; primary point length ({primary_length:g} m)")
        return HOUSE_LENGTH[PRIMARY], 60, "house default 6 m (SOP), nothing stated"
    # A sub-mains run and a length of pipe are PRICED PER METRE -- the BOQ carries
    # the metres (Test 1's mains are 3,750 / 1,600 / 650 RM) and this engine
    # produces the Rs/m rate they multiply. So the 1 m is the UNIT, not a missing
    # length, and flagging it 60% "no length stated" scores a determined fact as a
    # guess -- the house rule is that a flag must mark a decision the estimator
    # could actually make differently. The point types below it keep their 60%:
    # 6 m primary / 3 m secondary really are SOP assumptions about an unstated run.
    if point_type in PER_METRE:
        return (HOUSE_LENGTH[point_type], 100,
                "priced per metre -- the rate is Rs/m and the BOQ carries the "
                "quantity, so no run length is needed")
    if point_type in HOUSE_LENGTH:
        return (HOUSE_LENGTH[point_type], 60,
                f"no length stated; SOP house default {HOUSE_LENGTH[point_type]:g} m")
    return None, 0, "no length stated"


# --- conduit ----------------------------------------------------------------
_OD_RE = re.compile(r"(\d+)\s*MM\b")
_METAL_RE = re.compile(r"\b(MS|GI)\b")
_PVC_RE = re.compile(r"\bPVC\b")
_TRAY_RE = re.compile(r"\bCABLE\s*TRAY\b")

# The house standard PVC grade -- used ONLY where the line says "PVC" without a
# grade, and as the fallback when a metal pipe has no vendor rate.
METAL_SUBSTITUTE = "LMS"

# The grade meaning "this line names no pipe -- ask". Never priced, never guessed.
ASK = "ASK"

# A conduit SECTION names the pipe once, in its heading, and then lists only the
# sizes -- "8.4 GI conduit" over "19mm - 16 SWG thick", "8.6 U-PVC Heavy Duty
# Conduit" over "25 mm - 2.2mm thick". Read from the heading and carried down.
#
# This is deliberately NOT folded into `ScopeRules.pipe_grade`, which is job-wide
# and first-wins: 100TPM's WIRE section (8.3) says its wire runs "through MS
# Conduits", and a job-wide first-wins field would have locked the whole sheet to
# MS -- pricing the GI section, the U-PVC section and both flexible sections as
# MS pipe. Per-section, reset at each heading, is what the BOQ actually states.
_FLEXIBLE_RE = re.compile(r"\bFLEXIBLE\b|\bFLEX\b")
# Light / Medium / Heavy MECHANICAL STRESS -- the Indian conduit grades (IS 9537).
# "Heavy Duty" in a BOQ heading is the HMS pipe; the price book prints the same
# three grades (PRCS 25L / 25M / 25H at 32.75 / 37.50 / 46.50).
_DUTY_GRADE = [(re.compile(r"\bHEAVY\s*-?\s*DUTY\b|\bHEAVY\s+GAUGE\b|\bHMS\b"), "HMS"),
               (re.compile(r"\bMEDIUM\s*-?\s*DUTY\b|\bMMS\b"), "MMS"),
               (re.compile(r"\bLIGHT\s*-?\s*DUTY\b|\bLMS\b"), "LMS")]


# How far before the word CONDUIT a material may sit and still be describing it.
# "MS Heavy Duty Conduit" needs 14; "U-PVC Heavy Duty Conduit" needs 12. A GI that
# belongs to a pull wire three clauses away does not qualify.
_CONDUIT_CLAUSE = re.compile(r"([A-Z0-9\-/ ]{0,26})\b(?:CONDUITS?|PIPES?)\b")


def _conduit_clause(d):
    """The words immediately before each CONDUIT/PIPE mention, joined.

    Returns None when the text names a conduit but nothing that could describe
    it -- which is a question, not a guess.
    """
    found = [m.group(1) for m in _CONDUIT_CLAUSE.finditer(d)]
    return " | ".join(found) if found else None


def heading_pipe(desc):
    """(grade, basis) that a CONDUIT SECTION HEADING states, or (None, None).

    Returns a PIPE_* role suffix. Never guesses: a heading that names a material
    but no duty ("PVC conduit") returns None so the question stays open, exactly
    as a line that names no pipe does.
    """
    d = PW.norm_text(desc or "")
    if not re.search(r"\bCONDUITS?\b|\bPIPES?\b", d):
        return None, None
    # THE MATERIAL MUST SIT BESIDE THE WORD CONDUIT, not merely somewhere in the
    # same paragraph. 100TPM's scope note reads "...all necessary UPVC conuit with
    # GI pull wire, conduit fittings, conduit accessories like GI saddles, GI
    # spacers, ... flexible conduit / inspection L bends, fan hooks ... using
    # tinned copper lugs" -- the GI belongs to the PULL WIRE and the SADDLES, and
    # a presence test paired it with the word "flexible" further along and
    # returned GI FLEXIBLE CONDUIT for the whole of section 8.1.
    #
    # The paragraph right after it says "...FRLS wire in MS Heavy Duty Conduit",
    # where the MS really is the pipe -- and it is adjacent. Same rule the gland
    # skill settled: a word in a scope paragraph belongs to the noun beside it.
    d = _conduit_clause(d)
    if d is None:
        return None, None
    flexible = bool(_FLEXIBLE_RE.search(d))
    metal = _METAL_RE.search(d)
    if flexible:
        # The book carries four flexible ranges. GI/steel and PVC are the two the
        # BOQ distinguishes; which PVC one (corrugated PVC vs PP vs steel-wire
        # reinforced) is a real choice and `partpicker` reports its alternates.
        if metal or re.search(r"\bGALVANI[SZ]ED\b|\bSTEEL\b", d):
            return "FLEX_GI", f"section heading states GI flexible conduit"
        if _PVC_RE.search(d):
            return "FLEX_PVC", "section heading states PVC flexible conduit"
        return None, None
    if metal:
        return metal.group(1), f"section heading states {metal.group(1)} conduit"
    if _PVC_RE.search(d):
        for rx, grade in _DUTY_GRADE:
            m = rx.search(d)
            if m:
                return grade, (f"section heading says {m.group(0).lower()!r}, "
                               f"which is the {grade} PVC conduit")
        return None, None
    return None, None


def parse_conduit(desc):
    """(od_mm, grade, confidence, basis). `grade` is a PIPE_* role suffix.

    METAL CONDUIT IS PRICED, NOT SUBSTITUTED (corrected 2026-08-03). The old rule
    quoted PVC for an MS/GI line because no PVC price list covers metal. But
    rev02's master price list carries `25mm conduit (MS)` at 106 and
    `25mm conduit (GI)` at 280 as **Vendor Inquiry** rows, and its L-3/L-4/L-5
    price MS directly while L-6 prices GI. That is the vendor-inquiry mechanism
    doing exactly what it exists for, and it is a far better answer than quoting a
    32.75 PVC pipe against a 106 MS one -- a 3x understatement on the pipe leg.

    So MS/GI now resolve to `PIPE_MS` / `PIPE_GI`. If the job's master price list
    has no such row, `pointcalc` falls back to PVC and says so on the row -- the
    substitution survives as a fallback, not as the rule.
    """
    d = PW.norm_text(desc or "")
    m = _OD_RE.search(d)
    od = int(m.group(1)) if m else 25
    od_note = "" if m else " (size not stated, 25 mm assumed)"

    # A CONDUIT MATERIAL ONLY NAMES THE CONDUIT IF THE LINE NAMES A CONDUIT.
    #
    # `PVC`, `MS` and `GI` are read here as the pipe, but each of them describes
    # something else somewhere in a real BOQ: PVC is what the WIRE'S INSULATION is
    # made of, and GI is what a BACK BOX is made of. 100TPM 8.1.1's three point
    # lines read "...With 3 Nos of 2.5Sqmm PVC FRLS Wires" and name no conduit at
    # all -- and the bare \bPVC\b claimed that word for the pipe and returned
    # "PVC LMS" AT 100%. That is the worst possible outcome: it is a wrong answer
    # that also swallows the question, so "which pipe?" was never asked for the
    # only three lines on this BOQ that genuinely need it.
    #
    # This is the third instance of the trap CLAUDE.md records for the gland
    # skill -- "insulated" was the cable, "flexible" was the earth braid -- and
    # the guard is the same shape: the word must belong to the right noun.
    if not re.search(r"\bCONDUITS?\b|\bPIPES?\b", d):
        return od, ASK, 0, ("this line names no conduit -- ASK which pipe to use"
                            + od_note)

    metal = _METAL_RE.search(d)
    if metal:
        asked = metal.group(1)
        return (od, asked, 100,
                f"description asks for {od} mm {asked} conduit, priced as "
                f"{asked} from the master price list{od_note}")
    if _PVC_RE.search(d):
        return od, METAL_SUBSTITUTE, 100, (f"description says PVC, "
                                           f"PVC {METAL_SUBSTITUTE}{od_note}")

    # A LINE THAT NAMES NO PIPE IS A QUESTION, NOT A DEFAULT (user, 2026-08-03:
    # "ideally you should first ask the user which pipe to consider").
    #
    # This used to fall back to the house PVC grade at 75%. On Test 2 the main
    # line reads "cable wiring ... on cable tray" and named no pipe, so LMS was
    # invented and landed on the master price list -- while rev02's own
    # calculation never references LMS at all and puts that same line on **MS at
    # 106**, the pipe the rest of the job uses. The fallback did not just add a
    # spare row; it would have priced the run against the wrong pipe.
    #
    # `ASK` is returned instead of a grade. The job profile answers it per line or
    # job-wide (`conduit_grade`), and until then the row is REVIEW with the
    # question on it -- never a number.
    why = ("cable tray stated and no conduit named" if _TRAY_RE.search(d)
           else "no conduit named on this line")
    return od, ASK, 0, (f"{why} -- ASK which pipe to use{od_note}")


# --- switches ---------------------------------------------------------------
# "TWO-WAY light point" is hyphenated on the PPMH sheet, so the hyphen must be
# optional here too -- without it that line silently priced a 1-way switch.
_TWO_WAY_RE = re.compile(r"\b2\s*-?\s*WAY\b|\bTWO\s*-?\s*WAY\b")
_NOS_RE = re.compile(r"(\d+)\s*NOS?\.?\s")


# Stop at " and " / " with ", NOT at a comma -- the rating itself carries one
# ("2 nos. of 5A, 6 pin sockets"), so a comma terminator reads the device as "5A".
#
# "OF" IS OPTIONAL and "&" ends a clause. A BOQ writes the same board two ways:
# "2 nos. OF 5A sockets" (the team's sheets) and "1 No. 6/16 A ... switch"
# (100TPM 8.2.1.x, 1,000+ boards) -- the second omits "of" entirely, and 8.2.2.13
# separates its two devices with "&" rather than "and". Requiring "of" read none
# of them, so every board line came back "devices could not be read".
_GANG_RE = re.compile(
    r"(\d+)\s*NOS?\.?\s+(?:OF\s+)?([^;]{0,60}?)(?=\s+AND\b|\s*&|\s+WITH\b|[;.]|$)")
_SOCKET_W = re.compile(r"\bSOCKET\b|\bPIN\b")
_SWITCH_W = re.compile(r"\bSWITCH\b")
_REGULATOR_W = re.compile(r"\bREGULATOR\b")
# "2 Module" / "3 Module" -- a back box line whose whole description is its size.
_MODULE_COUNT_RE = re.compile(r"\b(\d+)\s*MODULES?\b")
_MCB_W = re.compile(r"\bMCBS?\b")
_BIG_A = re.compile(r"\b(?:5\s*/\s*15|6\s*/\s*16|15|16|20|25)\s*A\b")
# 25 A is its own rating, not "big" -- Legrand's Myrius range prints a 25A switch
# (679216) but NO 25A socket at all, so a 25A socket must ask for its own part and
# be reported missing. Folded into SOCKET_16A it would have quietly priced a
# 6/16A socket (592) against a line asking for 25A.
_A25 = re.compile(r"\b25\s*A\b")
_DP_W = re.compile(r"\bDP\b|\bDOUBLE\s+POLE\b")


def _gang_devices(d):
    """Read "2 nos. of 5A 6 pin sockets and 1 no. of 15 A switch" into devices.

    The stated rating is rounded UP to the part that exists: Legrand makes no 5A
    or 15A, so 5A -> 6A and 15A -> 16A. The team does this on every line.

    A REGULATOR and an MCB are modules too. Reading only sockets and switches
    dropped the fan regulator off 100TPM's 8.2.1.11/17/18 -- a 1,340 part, and
    2 of the board's modules, so the plate came out a size too small as well.
    """
    out = []
    for qty, what in _GANG_RE.findall(d):
        q = int(qty)
        big = bool(_BIG_A.search(what))
        two_way = bool(_TWO_WAY_RE.search(what))
        if _SOCKET_W.search(what):
            if _A25.search(what):
                out.append(("SOCKET_25A", q))
            else:
                out.append(("SOCKET_16A" if big else "SOCKET_6A", q))
        elif _MCB_W.search(what):
            # A modular MCB is a real Myrius-format part in some ranges, but the
            # loaded Legrand folios carry no MCBs at all (CLAUDE.md records the
            # gap). Named as its own role so the row reports WHICH part is
            # missing instead of reading as a board whose devices were unreadable.
            out.append(("MCB_DP_25A" if _DP_W.search(what) else "MCB_SP", q))
        elif _REGULATOR_W.search(what):
            out.append(("FAN_REGULATOR", q))
        elif _SWITCH_W.search(what):
            if _DP_W.search(what):
                out.append(("SWITCH_DP", q))
            elif big:
                out.append(("SWITCH_16A_2WAY" if two_way else "SWITCH_16A", q))
            else:
                out.append(("SWITCH_6A_2WAY" if two_way else "SWITCH_6A", q))
    return out


def parse_switch_kit(desc, point_type):
    """([(role, qty)], confidence, basis).

    Devices come from the point type and the line's own words; the plate and box
    are then SIZED BY THE MODULE TOTAL -- never hardcoded.
    """
    d = expand(desc)
    conf, notes = 100, []

    if point_type == MATERIAL_BOX:
        # The whole line is the size -- "2 Module", "3 Module". Snapped UP to a
        # box Legrand makes, exactly as a board's derived box is: there is no 2M
        # box in the range, so a "2 Module" line takes the 3M one and says so.
        m = _MODULE_COUNT_RE.search(d)
        if not m:
            return [], 40, ("a back box, but the line states no module size -- "
                            "REVIEW")
        want = int(m.group(1))
        box = next((s for s in BOX_SIZES if s >= want), BOX_SIZES[-1])
        why = (f"{want} module back box"
               if box == want else
               f"{want} module back box; the range has no {want}M box, so the "
               f"{box}M one is quoted -- the same snap-up a board's box uses")
        return [(f"BOX_{box}M", 1)], 100, why

    if point_type in (MATERIAL_WIRE, MATERIAL_PIPE):
        return [], 100, (f"{point_type.lower().replace('material_', '')} by the "
                         f"metre -- no switch, plate or box on this line")

    if point_type == SECONDARY and not _SWITCH_MENTION.search(d):
        return [], 100, ("secondary point looped off the primary and the line names "
                         "no switch -- it is operated from the primary")

    # The line names its control device, and it is an MCB in the board, not a
    # switch on the wall. Stated, not assumed, so 100% -- the same rule the lug
    # metal follows ("do not score a stated fact as a guess").
    if _MCB_CONTROLLED.search(d) and not _SWITCH_MENTION.search(d):
        excl = "; the line excludes the MCB itself" if "EXCLUDING" in d else ""
        return [], 100, ("the point is controlled by an MCB in the board, not by a "
                         "switch at the point, so no switch, plate or box is "
                         f"priced{excl}")

    if point_type == DATA_OUTLET:
        flat = d.replace(" ", "").replace("-", "")
        for token, role in DATA_ROLES:
            if token in flat:
                # one module, so a 1M plate and a 1M box
                return ([(role, 1)] + plate_and_box(1), 100,
                        f"{role.replace('DATA_', '')} data outlet, 1 module, "
                        f"in a 1M plate and box")
        return [], 40, "a data outlet, but neither RJ-45 nor RJ-11 is named"

    if point_type in SWITCH_DEVICES:
        devices = list(SWITCH_DEVICES[point_type])
        if not devices:
            return [], 100, (f"{point_type.lower().replace('_', ' ')} carries no "
                             f"switch of its own")
        notes.append(f"house standard {point_type.lower().replace('_',' ')} kit")
        # "separate" = the devices go on their OWN boards, each sized on its own
        # (PPMH H.1.8: a 1M plate for the switch and a 2M plate for the socket,
        # with two boxes -- not one 3M board).
        if _SEPARATE_RE.search(d):
            kit = list(devices)
            for role, qty in devices:
                kit += [(r, q * qty)
                        for r, q in plate_and_box(MODULES.get(role, 1))]
            return kit, 100, ("devices mounted on SEPARATE boards -- each sized on "
                              "its own, not combined into one plate")
    elif point_type == MULTI_GANG:
        devices = _gang_devices(d)
        if not devices:
            return [], 40, "board line, but its devices could not be read -- REVIEW"
        notes.append("devices read from the line: "
                     + ", ".join(f"{q}x {r}" for r, q in devices))
        conf = 80
    else:
        two_way = bool(_TWO_WAY_RE.search(d))
        devices = [("SWITCH_6A_2WAY" if two_way else "SWITCH_6A", 1)]
        notes.append(f"{'2-way' if two_way else '1-way'} 6A switch "
                     f"({'stated' if two_way else 'default; 1-way unless the line says otherwise'})")

    modules = sum(MODULES.get(role, 1) * qty for role, qty in devices)
    kit = devices + plate_and_box(modules)
    notes.append(f"{modules} module(s) -> "
                 + " + ".join(r.replace('_', ' ').lower()
                              for r, _ in plate_and_box(modules)))

    # A TWO-WAY LIGHT POINT is switched from both ends, so the whole board is
    # built twice (Vadodara 22-c). A switchboard line is likewise x2.
    if point_type in (TWO_WAY_LIGHT, SWITCHBOARD):
        kit = [(r, q * 2) for r, q in kit]
        notes.append("x2 -- a two-way point is switched from both ends")

    m = _NOS_RE.search(d)
    if point_type == SWITCHBOARD and m and int(m.group(1)) != 2:
        conf = 70
        notes.append(f"description says {m.group(1)} Nos. but the house sheet "
                     f"builds this x2 -- CONFIRM")
    return kit, conf, "; ".join(notes)


# --- fittings ---------------------------------------------------------------
FLEX_GRADES = ("FLEX_GI", "FLEX_PVC")


def fitting_counts(length_m, point_type, conduit_grade=None):
    """(jb4, saddles, bends, couplers, confidence, basis).

    saddle = length-1 -- exact on all four reference rows (30->29, 16->15,
    12->11, 60->59). bend = floor(len/5): 16->3 and 12->2 are both floors.

    coupler = FLOOR(len/3), corrected from ceil 2026-08-03. Ceil was inferred from
    a single non-integer case (rev01's 16->6) and the REV_02 sheets refute it
    across three jobs and ten lengths:

        30->10  60->20  18->6  6->2      (integer, both rules agree)
        16->5   7.5->2  4->1   10->3     (floor; ceil would give 6, 3, 2, 4)
        12->3   3->0                     (outliers -- floor gives 4 and 1)

    Floor fits 8 of 10, ceil 4 of 10 -- and rev02 *changed* 16 from 6 to 5 and
    12 from 4 to 3 on purpose. The two outliers are reported, never special-cased.
    Physically it is the fence-post again: a 3 m length spans the run, and the
    coupler only joins the ones after the first.
    """
    if point_type in (MATERIAL_WIRE, MATERIAL_BOX):
        # Wire by the metre buys conductor; a back box buys a box. Neither pulls
        # a saddle, a bend or a junction box along with it -- those are the
        # conduit section's own lines on a schedule BOQ.
        return (0, 0, 0, 0, 0, 100,
                f"{point_type.lower().replace('material_', '')} only -- the "
                f"conduit and its fittings are priced on their own lines")
    if point_type == MATERIAL_PIPE and conduit_grade in FLEX_GRADES:
        # FLEXIBLE conduit is not saddled and does not get a junction box per
        # metre -- it is the short drop to a machine or fitting, terminated with
        # glands. The 1-saddle-1-box recipe below was measured on RIGID pipe
        # ("25mm pipe" on the PPMH sheet) and carrying it across is an
        # extrapolation, not a rule. The BOQ says as much itself: its rigid
        # conduit sections (8.4, 8.6) enumerate "all conduit accessories like
        # check nuts, washers, couplings, smooth bends, junction boxes", and its
        # two flexible sections list none at all.
        return (0, 0, 0, 0, 0, 100,
                "flexible conduit by the metre -- no saddles or junction boxes; "
                "the BOQ lists conduit accessories for its rigid sections only")
    if point_type == MATERIAL_PIPE:
        return (0, 1, 0, 0, 1, 100,
                "conduit by the metre: 1 saddle + 1 one-way junction box per metre")
    if point_type == MAIN_LINE:
        return (0, 1, 0, 0, 0, 100,
                "main line is priced per metre: 1 saddle, nothing else")
    if point_type in FIXED_KIT:
        jb, sad, bnd, cpl = FIXED_KIT[point_type]
        return (jb, sad, bnd, cpl, 0, 100,
                "house standard item: fixed fitting kit, as typed on the team's sheet")
    if not length_m:
        return 0, 0, 0, 0, 0, 0, "no length, so no fitting count"
    # FLOOR the length before subtracting, not round: Test 1 REV_02's 7.5 m run
    # carries 6 saddles, and round(7.5)-1 gives 7. Every other reference length is
    # an integer, where the two agree -- which is how the rounding survived.
    n = float(length_m)
    sad = max(int(math.floor(n)) - 1, 0)
    return (1, sad, int(math.floor(n / 5)),
            int(math.floor(n / 3)), 0, 100,
            f"1 four-way JB, {sad} saddles (len-1), "
            f"{int(math.floor(n/5))} bends (1 per 5 m), "
            f"{int(math.floor(n/3))} couplers (1 per 3 m)")


# --- the spec ---------------------------------------------------------------
class Spec:
    """Everything the engine needs, derived from one description."""

    def __init__(self, line_no, description):
        self.line_no = line_no
        self.description = description
        self.point_type = None
        self.wire_size = None
        self.wire_family = None
        # Did the line (or its section's scope note) actually SAY which family,
        # or did the family fall out of the house default / the primary point?
        # Only the second kind may be settled by a job answer -- see
        # `answer_wire_family`.
        self.family_stated = False
        # The earth can be a SMALLER size than phase and neutral ("2.5X2C +
        # 1.5X1C"), and the team's grid has its own earth column for exactly
        # that. Left None it follows the phase size, which is the normal case.
        self.earth_size = None
        self.conductors = 3
        self.length_m = None
        self.conduit_od = 25
        self.conduit_grade = METAL_SUBSTITUTE
        self.switch_kit = []
        # The make this line's SECTION asks for, where the BOQ names one. Not a
        # filter -- the price book holds what it holds -- but a row priced on
        # another make has to say so.
        self.stated_make = None
        # The front-plate material this line's block asks for, where it is not
        # the plain plate the book carries.
        self.plate_spec = None
        self.fittings = (0, 0, 0, 0, 0)
        self.notes = []
        self.confidence = 0
        self.status = "REVIEW"

    @property
    def buys_wire(self):
        """Does this line buy conductor at all?

        A BOARD has no run, and a BACK BOX line buys a box -- neither is ever
        priced for wire (`price_row` has always known this). But the spec still
        carried the SOP house default 1 sq.mm on every one of them, and
        `collect_roles` proposed it: 100TPM's 1,500 board lines put a phantom
        `WIRE_FR_1` on the master price list, an item to be approved that nothing
        would then price. That is the one-walk rule's drift running forwards --
        a role PROPOSED and never asked for -- the mirror of the earth-wire bug
        which ran the other way.
        """
        return not (getattr(self, "_board_only", False)
                    or self.point_type == MATERIAL_BOX)

    @property
    def wire_role(self):
        if (self.wire_size is None or self.wire_family is None
                or not self.buys_wire):
            return None
        return f"WIRE_{self.wire_family}_{PW.norm_num(self.wire_size)}"

    @property
    def earth_role(self):
        """The earth conductor's own role -- the phase role unless it differs."""
        if self.earth_size is None or self.wire_family is None:
            return self.wire_role
        return f"WIRE_{self.wire_family}_{PW.norm_num(self.earth_size)}"

    @property
    def pipe_role(self):
        """The PIPE_* role, or None where the line names no pipe and nobody has
        answered yet. None is deliberate: it keeps an unanswered question out of
        the item list AND out of the pricing, instead of quietly becoming LMS."""
        if self.conduit_grade in (None, ASK):
            return None
        # A CONDUIT LINE'S SIZE IS PART OF WHAT IT BUYS, so it goes in the role.
        #
        # On a point line the conduit size is the job's one conduit size -- the
        # model the whole engine and the team's own MasterPricingSheet vocabulary
        # are built on ("25mm conduit (MS)"), and the role stays `PIPE_MS` there
        # so nothing about an existing job moves.
        #
        # A SCHEDULE BOQ is different: the pipe IS the line item, and 100TPM
        # lists 19 mm and 25 mm under each of its four conduit sections. With one
        # size-less role the rate table holds ONE pipe per grade, so all eight
        # lines would have been priced at whichever size the job default named --
        # the 19 mm U-PVC lines at the 25 mm rate (46.50 against 34.25), and the
        # 19 mm GI lines at a 25 mm rate for a part that does not exist at 19 mm
        # at all. That last one is the worse failure: it reads as priced.
        if self.point_type == MATERIAL_PIPE and self.conduit_od:
            return f"PIPE_{self.conduit_grade}_{int(self.conduit_od)}"
        return f"PIPE_{self.conduit_grade}"

    @property
    def pipe_unanswered(self):
        return self.conduit_grade == ASK

    def _score(self):
        """Confidence and status from the per-leg scores. Re-runnable."""
        # None marks a leg this line does not have (a board's wire, a wire line's
        # conduit). Dropped rather than scored -- see `build_spec`.
        confs = [c for c in (getattr(self, "_confs", None) or []) if c is not None]
        self.confidence = min(confs) if confs else 0
        ok = ((self.switch_kit and getattr(self, "_board_only", False))
              or (self.wire_role and self.length_m)
              # A conduit-only line is COMPLETE with a pipe and no wire. Testing
              # for wire alone left Adani's 1,050 m of "Supply & laying of PVC
              # conduit" as a REVIEW with its pipe and fittings priced and unused.
              or (self.point_type == MATERIAL_PIPE
                  and self.pipe_role and self.length_m)
              # Wire by the metre is COMPLETE with a conductor and no pipe, the
              # mirror of the conduit-only case above. Each leg stands on its own.
              or (self.point_type == MATERIAL_WIRE
                  and self.wire_role and self.length_m))
        self.status = "OK" if (ok and self.confidence >= 60) else "REVIEW"

    def answer_pipe(self, grade):
        """The user said which pipe. Settle it and RE-SCORE the row.

        `parse_conduit` scores an unnamed pipe 0, which floors the row -- rightly,
        while the question is open. Once it is answered the row must be re-scored,
        or a settled line reads 0% REVIEW for ever and the answer looks ignored.
        The figure is 100, not a discount: a stated job input is a fact, and
        "do not score a stated fact as a guess" is the standing rule.
        """
        self.conduit_grade = grade
        ix = getattr(self, "_conduit_conf_ix", None)
        if ix is not None and getattr(self, "_confs", None):
            self._confs[ix] = 100
        self.note(f"this line names no pipe; {grade} used as stated for this job")
        # THE FITTINGS FOLLOW THE PIPE, so they have to be recomputed here: they
        # were derived while the grade was still ASK. A flexible conduit takes
        # neither saddle nor junction box, and without this the answer settled
        # the pipe and left the rigid recipe underneath it -- 50 m of flexible
        # conduit quietly carrying 50 saddles and 50 boxes.
        if self.point_type is not None:
            jb, sad, bnd, cpl, jb1, _c, b = fitting_counts(
                self.length_m, self.point_type, grade)
            if (jb, sad, bnd, cpl, jb1) != self.fittings:
                self.fittings = (jb, sad, bnd, cpl, jb1)
                self.note(b)
        self._score()

    def answer_wire_family(self, family):
        """The user said which wire family this job runs on. Same shape as
        `answer_pipe`: an INPUT, not a reading.

        Applied ONLY where the line and its section's scope note both said
        nothing -- a line that names its own family, or a scope note that
        attaches FRLS to the wire, has already settled it and the job answer must
        not overrule what the client wrote. A sheet banner-headed "FRLSH WIRE"
        above the header row is exactly this case: it never reaches the walk, so
        the four point lines fall to the house default and only the user can say
        which is meant.

        Scored 100, not a discount -- a stated job input is a fact.
        """
        if not family or self.family_stated or self.wire_family is None:
            return
        if self.wire_family == family:
            return
        self.wire_family = family
        self.note(f"the line does not say which wire; "
                  f"{'FRLS' if family == 'FR_LSH' else 'plain FR'} used as "
                  f"stated for this job")
        self._score()

    def note(self, text):
        if text:
            self.notes.append(text)

    def __repr__(self):
        return (f"<Spec {self.line_no} {self.point_type} {self.wire_role} "
                f"{self.length_m}m {self.status} {self.confidence}%>")


# The four house standard items are "not in boq" -- their description is a bare
# name, so they take the job's primary point's wire and length.
HOUSE_STANDARD = {FAN, BELL, EXHAUST_FAN, AC}
# These come from a real BOQ line and must carry a spec of their own; a bare
# "Point wiring" with neither a size nor a length is the section subtitle above
# the block, not an item. Same trap the earthing skill documents for headings.
BOQ_DRIVEN = {PRIMARY, SECONDARY, SWITCHBOARD, MAIN_LINE}
# Types that are a BOARD, not a run: the team prices only their switch block and
# leaves wire, conduit and fittings empty, so no length is the right answer.
BOARD_ONLY = {SOCKET_6A_POINT, SOCKET_16A_POINT, MULTI_GANG,
              DATA_OUTLET, COMPUTER_BOARD,
              # A back box on its own line has no run either, and a missing
              # length there is the right answer, not a failure.
              MATERIAL_BOX}


# ── the section's own scope note ─────────────────────────────────────────────
#
# A BOQ commonly states the wiring length and the wire size ONCE, at the top of
# the section, and then lists points that repeat neither. The Adani sheet is the
# standing case: not one of its seven point lines carries a size or a length, so
# read line-by-line every one of them was refused as a subtitle while three of
# the scope's own notes priced as points.
#
# The rule (user, 2026-08-03) is to read the section's main description TOGETHER
# with the line. What is inherited is the DECISION -- a length, a size -- never
# the scope's text: concatenating a scope paragraph onto each line is what makes
# every row match everything, the failure the gland skill records.

# "Consider Wiring Length 6mtr. for a Primary Point and 3mtr. for Secondary Point"
# The unit is followed by a FULL STOP ("6mtr. for a"), so the gap between the
# number and "for" must be allowed to contain it -- an earlier [^.;] version
# matched nothing here and the lengths silently came from the SOP house defaults
# instead, which happen to be the same 6 and 3. A coincidence that hides a broken
# parse is worse than a parse that fails loudly.
_SCOPE_LEN_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:mtr|metre|meter|m)s?\.?\s*(?:for|per)\s+(?:a\s+|the\s+)?"
    r"(primary|secondary)\b", re.I)

# "for LIGHT / FAN/ Exhaust fan etc. - 2 nos. 1.0 Sq.mm, Cu."
# "for Appliances  5/15A plug -  2 nos. 2.5 Sq.mm, Cu. + 1 no. 1.5 Sq.mm, Cu."
_SCOPE_WIRE_RE = re.compile(r"\bfor\s+(?P<dev>[^-\n]{3,70}?)\s*-\s*(?P<spec>[^\n]+)", re.I)
_SCOPE_SIZE_RE = re.compile(r"(\d+)\s*nos?\.?\s*(\d+(?:\.\d+)?)\s*sq\.?\s*mm", re.I)

# The scope names device families in its own words; a point line names the
# device. "Appliances 5/15A plug" and "5 pin socket outlet point" are the same
# family, and no word is common to both -- so the two are folded onto a group.
_WIRE_GROUPS = {
    "LIGHT":     ("light", "fan", "exhaust", "tube", "lamp", "bulb"),
    "APPLIANCE": ("appliance", "plug", "socket", "power"),
}


def _wire_group(text):
    """Which device family this text belongs to, and whether the word was its own."""
    t = PW.norm_text(text or "").lower()
    for grp, words in _WIRE_GROUPS.items():
        for w in words:
            if re.search(r"\b" + w, t):
                return grp, w
    return None, None


# "...shall be done with ISI PVC LMS conduit of min. 20/25 mm.dia."
# The pipe is normally a QUESTION (a line naming none must not be guessed), but a
# section that names it has ANSWERED that question in the BOQ's own words. Reading
# it is not a default -- it is the section's statement.
_SCOPE_PIPE_RE = re.compile(r"\b(LMS|MMS|HMS)\b[^.\n]{0,20}\bCONDUIT\b|"
                            r"\bCONDUIT\b[^.\n]{0,20}\b(LMS|MMS|HMS)\b", re.I)
_SCOPE_PIPE_OD_RE = re.compile(
    r"CONDUIT\b[^.\n]{0,30}?(\d{2})\s*(?:/\s*(\d{2}))?\s*MM|"
    r"(\d{2})\s*(?:/\s*(\d{2}))?\s*MM[^.\n]{0,20}\bCONDUIT\b", re.I)


# "All switchboard with switches cost NOT TO BE CONSIDER in point wiring"
# (100TPM row 6). A schedule BOQ prices the boards on their own lines -- 1,500 of
# them in section 8.2 here -- so a switch on the point rate as well charges for
# them twice. Written either way round: the exclusion word may come before the
# device ("excluding the switch") or after it ("switches ... not to be
# considered"), so both orders are matched, and both require the two to be close.
_NO_SWITCH_RE = re.compile(
    r"\bSWITCH(?:\s*BOARDS?|BOARDS?|ES)?\b[^.]{0,60}?"
    r"\b(?:NOT\s+TO\s+BE\s+CONSIDER(?:ED)?|NOT\s+CONSIDERED?|NOT\s+INCLUDED?|"
    r"EXCLUDED?|EXCLUDING)\b|"
    r"\b(?:EXCLUDED?|EXCLUDING|WITHOUT)\b[^.]{0,40}?\bSWITCH(?:\s*BOARDS?|ES)?\b")
# "Make :- Wipro North West", "Make - Polycab / Avocab / KEI", "Make - Reputed".
# A BOQ names the make it wants once per section, and the price book may not carry
# it -- which is a real commercial fact about the quote, not a detail. Read so the
# row can SAY it was priced on a different make.
_STATED_MAKE_RE = re.compile(r"^\s*MAKES?\s*[:\-]+\s*(.+?)\s*$")
# Procurement placeholders, not makes -- the same distinction the panel skill
# draws for REPUTED / STD. "Make - Reputed" states no preference, so a part from
# any maker satisfies it and there is nothing to flag.
_MAKE_PLACEHOLDERS = {"REPUTED", "REPUTE", "REPUTED MAKE", "STD", "STANDARD",
                      "ANY", "AS APPROVED", "APPROVED", "EQUIVALENT"}


def stated_make(desc):
    """The make a scope line names, or None (including for a placeholder)."""
    m = _STATED_MAKE_RE.match(PW.norm_text(desc or ""))
    if not m:
        return None
    name = re.sub(r"\s+", " ", m.group(1)).strip(" .:-")
    if not name or name in _MAKE_PLACEHOLDERS:
        return None
    return name


# "Clean Room Type With SS (304) Front Plate". A BOQ can call for a plate in a
# material the price book does not carry -- the loaded Legrand folios print the
# Classic White plate only -- and quoting the white one against a stainless-steel
# line is a real price difference that must not be invisible.
#
# Same adjacency rule as the conduit material: the finish word must sit beside
# the words FRONT/COVER PLATE. "Without GI back box" is in the very same heading,
# and a presence test would have read that GI as the plate's material.
_PLATE_CLAUSE = re.compile(
    r"\b(SS|STAINLESS(?:\s+STEEL)?|STEEL|BRASS|GLASS|WOOD(?:EN)?|MIRROR|"
    r"ALUMINI?UM)\b[A-Z0-9()\- ]{0,20}?\b(?:FRONT|COVER)\s*PLATE\b")


def plate_spec(desc):
    """The front-plate material a heading names, or None for a plain plate."""
    m = _PLATE_CLAUSE.search(PW.norm_text(desc or ""))
    return m.group(1) if m else None


def section_key(line_no):
    """The BOQ section a line belongs to -- the first TWO components of its
    number, so 8.2.1.1 and 8.2.3 are both '8.2' while 8.3.1 is '8.3'.

    A stated make belongs to its section and must be cleared when the section
    changes, but NOT at every sub-heading inside it: '8.2' names Wipro two rows
    down and then runs through 8.2.1, 8.2.1.1 ... 8.2.3.4, so clearing on any
    heading throws the make away before a single board line is read. The BOQ's
    own numbering says where a section ends; nothing else has to be inferred.
    """
    if not line_no:
        return None
    parts = str(line_no).strip().split(".")
    if len(parts) < 2 or not parts[0].strip().isdigit():
        return None
    return ".".join(p.strip() for p in parts[:2])


_BACK_BOX_RE = re.compile(r"\bBACK\s*BOX\b|\bBACKBOX\b")
_NO_BACK_BOX_RE = re.compile(r"\b(?:WITHOUT|EXCLUDING|EXCL\.?)\b[^.]{0,24}?"
                             r"\bBACK\s*BOX\b")


class ScopeRules:
    """What a section's scope note settles for the lines beneath it."""

    def __init__(self):
        self.lengths = {}        # PRIMARY/SECONDARY -> metres
        self.wires = {}          # group -> (size, earth_size, scope words)
        self.pipe_grade = None   # LMS / MMS / HMS
        self.pipe_od = None      # mm
        # Does a board on this section include its back box, or does the BOQ sell
        # the box separately? 100TPM heads both of its board sections "... Without
        # GI Back Box" and then prices the boxes in 8.2.3 by module size. Deriving
        # a box onto every board as well would buy 1,227 boxes twice.
        self.box_excluded = None
        # Does a POINT rate carry a switch, or does the BOQ price the boards
        # separately? Set only, never cleared: it is a statement about the job's
        # point wiring, and section 8.2's own board lines are exempted by TYPE
        # rather than by position -- see `build_spec`.
        self.switch_excluded = None

    def __bool__(self):
        return bool(self.lengths or self.wires or self.pipe_grade
                    or self.box_excluded is not None
                    or self.switch_excluded is not None)

    def absorb(self, description):
        """Read one scope line. Later notes refine, they never wipe."""
        d = PW.norm_text(description or "")
        for metres, which in _SCOPE_LEN_RE.findall(d):
            key = PRIMARY if which.lower().startswith("prim") else SECONDARY
            self.lengths.setdefault(key, float(metres))
        for m in _SCOPE_WIRE_RE.finditer(d):
            sizes = _SCOPE_SIZE_RE.findall(m.group("spec"))
            if not sizes:
                continue
            grp, word = _wire_group(m.group("dev"))
            if grp is None:
                continue
            size = float(sizes[0][1])
            earth = float(sizes[1][1]) if len(sizes) > 1 else None
            self.wires.setdefault(grp, (size, earth, m.group("dev").strip()))
        # A back box is either part of the board or its own line, and only the
        # section says which. Both directions are read, because 100TPM states
        # both -- "8.2.1 ... Without GI Back Box" and then "8.2.3 GI Back Box" --
        # and a flag that could only ever be set would carry the exclusion into
        # the very section that sells the boxes.
        if _NO_SWITCH_RE.search(d):
            self.switch_excluded = True
        if _NO_BACK_BOX_RE.search(d):
            self.box_excluded = True
        elif _BACK_BOX_RE.search(d):
            self.box_excluded = False
        if self.pipe_grade is None:
            m = _SCOPE_PIPE_RE.search(d)
            if m:
                self.pipe_grade = (m.group(1) or m.group(2)).upper()
        if self.pipe_od is None:
            m = _SCOPE_PIPE_OD_RE.search(d)
            if m:
                # "min. 20/25 mm" is a range: the larger is what gets installed
                # where both are allowed, and it is the dearer -- never quote the
                # cheaper end of a range the client wrote as a minimum.
                got = [int(g) for g in m.groups() if g]
                if got:
                    self.pipe_od = max(got)

    def length_for(self, point_type):
        """(metres, confidence, basis) or (None, 0, None)."""
        if point_type in self.lengths:
            return (self.lengths[point_type], 100,
                    f"section scope states {self.lengths[point_type]:g} m for a "
                    f"{'primary' if point_type == PRIMARY else 'secondary'} point")
        # A scope that sets a length for "a Primary Point" is describing every
        # full point in the section, not only the ones the engine happens to call
        # PRIMARY. Adani's 4.1.4 and 4.1.6 are socket outlet POINTS -- 326 of
        # them, the job's largest quantity -- and the board-only fallback priced
        # them with no run at all: their switch block only, no wire, no conduit,
        # no fittings. A section that states the run length has said they have a
        # run. Scored below a named match because the mapping is ours, and it
        # cannot fire at all on a sheet whose scope sets no length, so the
        # board-only reading still stands where nothing states otherwise.
        if point_type != SECONDARY and PRIMARY in self.lengths:
            return (self.lengths[PRIMARY], 90,
                    f"section scope states {self.lengths[PRIMARY]:g} m for a primary "
                    f"point; this is a full point, so the same run is taken")
        return None, 0, None

    def wire_for(self, description):
        """(size, earth, confidence, basis) or (None, None, 0, None)."""
        grp, word = _wire_group(description)
        if grp is None or grp not in self.wires:
            return None, None, 0, None
        size, earth, dev = self.wires[grp]
        # The scope's own word appears on the line -> it named this device.
        # Reached through the family (a "socket outlet" under "Appliances
        # 5/15A plug") -> our mapping, so it is declared and scored lower.
        direct = re.search(r"\b" + word, PW.norm_text(dev).lower()) is not None
        basis = (f"section scope: {size:g} sq.mm"
                 + (f" + {earth:g} sq.mm earth" if earth else "")
                 + f" for '{dev}'")
        if not direct:
            basis += f" -- this line's '{word}' read as that family"
        return size, earth, (100 if direct else 90), basis


def build_spec(line_no, description, primary_length=None, primary_wire=None,
               section_family=None, scope=None, section_type=None):
    """One description -> one Spec. Never raises; an unreadable line is REVIEW."""
    s = Spec(line_no, description)
    confs = []

    ptype, c, b = classify_point_type(description)
    if ptype is None and section_type is not None and not looks_like_scope(description):
        # The line states the conductors and the BLOCK'S HEADING states what they
        # are for. Scored below a line that names its own type, because the
        # pairing is ours -- but it is the BOQ's own two halves, not a guess.
        ptype, c, b = section_type, 90, (
            f"the block heading states {section_type.lower().replace('_', ' ')}; "
            f"this line states only the conductors")
    s.point_type = ptype
    s.note(b)
    if ptype is None:
        s.status = "N/A"
        s.confidence = 0
        return s
    confs.append(c)

    size, fam, cores, c, b = parse_wire_spec(description)
    # The line named a size, so the family beside it is the line's own word.
    s.family_stated = size is not None
    _txt = PW.norm_text(description or "")
    _has_len = bool(_RANGE_RE.search(_txt) or _SINGLE_RE.search(_txt))
    scope_size = scope_earth = None
    scope_wire_conf = scope_wire_basis = None
    if scope is not None and size is None:
        scope_size, scope_earth, scope_wire_conf, scope_wire_basis = \
            scope.wire_for(description)
    scope_len = scope.length_for(ptype)[0] if scope is not None else None

    if (size is None and ptype in BOQ_DRIVEN and not _has_len
            and scope_size is None and scope_len is None):
        # a bare "Point wiring" / "Main lines" -- a section subtitle, not a line item.
        # A section whose scope note DOES settle the size or the length is a
        # different case: its lines are real items that simply do not repeat what
        # the section already said, and refusing them drops the whole block.
        s.point_type = None
        s.status = "N/A"
        s.confidence = 0
        s.notes = ["section heading, not a line item (no wire size, no length)"]
        return s
    if size is None and scope_size is not None:
        # Stated by the section, so it is a FACT, not a guess -- do not score a
        # stated fact as an assumption (the rule the gland skill settled).
        size = scope_size
        # The size alone is not a role: `wire_role` needs the FAMILY too, and
        # without it the whole wire leg came back "nothing to look up" on a line
        # whose size the section had just settled. The scope states the family
        # separately ("...copper conductor FR wire"), so take that; the SOP house
        # family is the last resort.
        fam = fam or section_family or HOUSE_WIRE_FAMILY
        if scope_earth is not None:
            s.earth_size = scope_earth
        c, b = scope_wire_conf, scope_wire_basis
    elif size is None and ptype == MATERIAL_BOX:
        # A back box buys a BOX. Falling through to the primary-point wire below
        # put three conductors and a 25 m run on every "3 Module" line.
        c, b = 100, "back box only -- this line buys a box, not wire"
    elif size is None and ptype == MATERIAL_PIPE:
        # A bare conduit line buys PIPE, not wire. Inheriting the job's primary
        # wire put three conductors on Adani's 4.7 -- 1,050 m of "Supply & laying
        # of 20/25 mm diameter PVC conduit" carrying wire nobody asked for, about
        # half the line's rate. The pipe and its fittings are priced below.
        c, b = 100, "conduit only -- this line buys pipe, not wire"
    elif size is None and primary_wire:
        size, fam = primary_wire
        c, b = 80, (f"wire taken from the job's primary point "
                    f"({size:g} sq.mm {'FRLS' if fam == 'FR_LSH' else 'plain FR'})")
    elif size is None and ptype is not None:
        # A point line often names no wire at all -- the SOP's house wire is
        # 1 sq.mm (Vadodara prices every point line off its 1 sq.mm row). Stated at
        # reduced confidence with the assumption named, never silently.
        size, fam = HOUSE_WIRE_MM2, fam or HOUSE_WIRE_FAMILY
        c, b = 60, (f"no wire size in the line; SOP house wire "
                    f"{HOUSE_WIRE_MM2:g} sq.mm assumed -- CONFIRM")
    # The section's scope settled the family and this line does not restate it.
    # Inherited only from a scope that attaches FRLS to a WIRE -- see
    # `scope_wire_family`, which refuses the conduit sense of the same word.
    if section_family and fam != section_family and not _FRLS_RE.search(_txt):
        fam = section_family
        s.family_stated = True
        confs.append(95)
        s.note("FRLS inherited from the section's scope note, which specifies "
               "it for the wire; the line itself does not restate it")
    s.wire_size, s.wire_family, s.conductors = size, fam, cores
    _mixed = parse_mixed_wire(description)
    if _mixed and _mixed[2] != _mixed[0]:
        # "2.5X2C + 1.5X1C" -- price the earth at its own size, as the team's own
        # grid does (their H.8.2 row reads phase 2.5, neutral 2.5, earth 1.5).
        s.earth_size = _mixed[2]
        s.note(f"earth priced at its own {_mixed[2]:g} sq.mm, not the phase size")
    s.note(b)
    # Remember WHICH entry is the wire's, for the same reason the conduit's index
    # is remembered: a board-only line has no run, so its wire leg is an
    # irrelevance and must not be allowed to score the row (below).
    _wire_conf_ix = len(confs)
    confs.append(c)

    length, c, b = parse_length(description, ptype, primary_length)
    if length is None and scope is not None:
        # The section stated the run length for this class of point. Preferred
        # over the SOP house default below, and scored as the stated fact it is.
        s_len, s_c, s_b = scope.length_for(ptype)
        if s_len is not None:
            length, c, b = s_len, s_c, s_b
    s.length_m = length
    # A switch-socket point or a multi-gang board is a BOARD. The team prices only
    # its switch block and leaves wire, conduit and fittings empty (Vadodara 22-e,
    # 22-f, 27), so a missing length is correct here, not a failure.
    board_only = length is None and ptype in BOARD_ONLY
    if board_only:
        s.note("board only -- the line states no run length")
        # A BOARD HAS NO RUN, so it has no wire either -- and the wire leg had
        # just scored 60% for "no wire size in the line; SOP house wire assumed",
        # a CONFIRM about a conductor this line does not buy. On 100TPM's 1,000+
        # modular board lines that 60% (and, below, the conduit leg's 0% for a
        # pipe they will never name) floored every board to REVIEW while its
        # devices, plate and module count were all read at 100%.
        #
        # The rule is the one the switch block and the conduit-only line already
        # follow: each leg stands on its own, and a leg that does not exist on
        # this line cannot fail one that does.
        confs[_wire_conf_ix] = None
    else:
        s.note(b)
        confs.append(c)

    od, grade, c, b = parse_conduit(description)
    s.conduit_od, s.conduit_grade = od, grade
    if ptype in (MATERIAL_WIRE, MATERIAL_BOX) or board_only:
        # This line buys wire, or a box. It has no conduit leg AT ALL, so the
        # "names no pipe -- ASK" score of 0 is not an open question here, it is
        # an irrelevance -- and left in `confs` it floored every one of 100TPM's
        # wire and back-box lines to 0% REVIEW while each was otherwise complete.
        # Each leg stands on its own; a leg that does not exist cannot fail one
        # that does.
        s.conduit_grade = None
        what = ("board" if board_only
                else ptype.lower().replace("material_", "") + " line")
        s.note(f"no conduit on this line -- a {what} buys no pipe, so none is "
               f"asked for")
    else:
        s.note(b)
        # Remember WHICH entry is the conduit's, so answering "which pipe?" can
        # replace it rather than leave the row scored on an unanswered question.
        s._conduit_conf_ix = len(confs)
        confs.append(c)

    kit, c, b = parse_switch_kit(description, ptype)
    if ptype == MULTI_GANG and not kit and not s.length_m:
        # a board line naming no devices and no length is the scope paragraph
        # above the block, not an item
        s.point_type, s.status, s.confidence = None, "N/A", 0
        s.notes = ["section heading, not a line item (no devices, no length)"]
        return s
    if (kit and scope is not None and scope.switch_excluded
            and ptype not in BOARD_ONLY and ptype not in MATERIAL_ONLY):
        # The BOQ says the switchboards are not part of the point rate, and it
        # prices them on their own lines. Exempted BY TYPE, not by position: the
        # scope is job-wide, so a blanket application would have zeroed section
        # 8.2's own 1,500 board lines -- the very items the exclusion is telling
        # us are priced elsewhere.
        kit = []
        b += ("; the scope states switchboards and their switches are NOT part "
              "of the point rate, so no switch, plate or box is priced here -- "
              "the boards are their own lines")
    if (kit and ptype != MATERIAL_BOX and scope is not None
            and scope.box_excluded):
        # The SECTION says the board is supplied without its back box, and the
        # BOQ prices the boxes on their own lines. Dropping the derived box here
        # rather than in `parse_switch_kit` keeps the kit derivation one rule --
        # the plate and box are still both sized off the module total, and what
        # changes is only whether this BOQ buys the box on this line.
        dropped = [r for r, _q in kit if r.startswith("BOX_")]
        if dropped:
            kit = [(r, q) for r, q in kit if not r.startswith("BOX_")]
            b += ("; the section states the board is supplied WITHOUT its back "
                  f"box, so no {', '.join(dropped)} is priced here -- the boxes "
                  "are their own lines")
    s.switch_kit = kit
    s.note(b)
    confs.append(c)

    jb, sad, bnd, cpl, jb1, c, b = fitting_counts(length, ptype, s.conduit_grade)
    s.fittings = (jb, sad, bnd, cpl, jb1)
    # A board-only line has no run, so it has no fittings -- that is the right
    # answer, not a zero-confidence one. Do not let it drag the row's score down.
    if not board_only:
        s.note(b)
        confs.append(c)

    s._confs, s._board_only = confs, board_only
    s._score()
    return s


# --- self-test --------------------------------------------------------------
L3 = ("Point wiring - Primary / Full Point - From Control MCB / Modular Switchbox to "
      "the first light point in the circuit using  3C x 2.5sq.mm flexible Copper FRLS "
      "cable and 25mm Class 'B' MS conduits/cable tray on wall surface. Rate shall "
      "also include modular switch, metal box (min. 16 SWG), Grid plate and front "
      "plate of the box. (Average Point Length: 25-30 meters.) - 2 way switch to be "
      "consider")
L4 = ("Point wiring - Primary / Full Point - From MCBDB / LDB to the first light "
      "point in the circuit using 3C x 2.5sq.mm flexible Copper FRLS cable and 25mm "
      "Class 'B' MS conduits on surface wiring.  (Average Point Length: 12-16 "
      "meters.) - 2 way switch to be consider")
L5 = ("Point wiring - Secondary / Half Point From first light point in the circuit to "
      "the other light points in the same circuit using 3C x 2.5sq.mm flexible Copper "
      "FRLS cable and 25mm Class 'B' MS conduits on wall surface. (Average Point "
      "Length: 10-12 meters.) - 2 way switch to be consider")
L6 = ("SITC of 2-Way, 3 Nos. 6A switch for lighting circuit,  230 volts single phase "
      "16 amps 5 pin switch-socket Switchboard with 3R ,4  sq.mm PVC insulated copper "
      "conductor 1100 volts grade stranded flexible FRLS wires in 25mm FRLS GI conduit")
L12 = ("Cable wiring - From LDB to Switchbox / control MCB using  3C x 2.5sq.mm "
       "flexible Copper FRLS wire and 25mm Class 'B' MS conduits in concealed manner")


def _selftest():
    ok = fail = 0

    def chk(label, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"  FAIL {label}: got {got!r}, want {want!r}")

    # -- classification
    for desc, want in ((L3, PRIMARY), (L4, PRIMARY), (L5, SECONDARY),
                       (L6, SWITCHBOARD), (L12, MAIN_LINE),
                       ("Fan Point", FAN), ("Bell Point", BELL),
                       ("Exhaust Fan Point", EXHAUST_FAN),
                       ("A.C. Point ( Circuit Extra )", AC)):
        chk(f"type {want}", classify_point_type(desc)[0], want)
    chk("type none", classify_point_type("Supply of 50x6 copper earthing strip")[0], None)
    chk("type empty", classify_point_type("")[0], None)
    chk("exhaust beats fan", classify_point_type("Exhaust Fan Point")[0], EXHAUST_FAN)
    chk("secondary beats primary",
        classify_point_type("Point wiring - Secondary / Half Point")[0], SECONDARY)

    # -- wire
    for desc, size, fam, cores in ((L3, 2.5, "FR_LSH", 3), (L4, 2.5, "FR_LSH", 3),
                                   (L5, 2.5, "FR_LSH", 3), (L6, 4.0, "FR_LSH", 3),
                                   (L12, 2.5, "FR_LSH", 3)):
        s, f, c, _, _ = parse_wire_spec(desc)
        chk(f"wire size {size}", s, size)
        chk(f"wire family {fam}", f, fam)
        chk(f"wire cores {cores}", c, cores)
    chk("wire plain FR", parse_wire_spec("2.5 sq.mm PVC copper wire")[1], "FR")
    chk("wire FR-LSH hyphen", parse_wire_spec("1.5 sq.mm FR-LSH wire")[1], "FR_LSH")
    chk("wire no size", parse_wire_spec("Point wiring primary")[0], None)
    chk("wire 3R runs", parse_wire_spec("3R ,4 sq.mm FRLS")[2], 3)
    chk("wire conf stated", parse_wire_spec(L3)[3], 100)
    chk("wire conf assumed", parse_wire_spec("2.5 sq.mm FRLS wire")[3], 85)

    # -- length: upper bound of the stated range
    for desc, want in ((L3, 30.0), (L4, 16.0), (L5, 12.0)):
        chk(f"length {want}", parse_length(desc, PRIMARY)[0], want)
    chk("length L6 = 2x primary", parse_length(L6, SWITCHBOARD, 30.0)[0], 60.0)
    chk("length L6 no primary", parse_length(L6, SWITCHBOARD)[0], None)
    chk("length main line", parse_length(L12, MAIN_LINE)[0], 1.0)
    chk("length house primary", parse_length("Point wiring primary", PRIMARY)[0], 6.0)
    chk("length house secondary",
        parse_length("Point wiring secondary", SECONDARY)[0], 3.0)
    chk("length reversed range",
        parse_length("(Average Point Length: 30-25 meters.)", PRIMARY)[0], 30.0)
    chk("length single", parse_length("Length: 18 mtrs", PRIMARY)[0], 18.0)
    chk("length upper conf", parse_length(L3, PRIMARY)[1], 100)

    # -- conduit: METAL IS PRICED AS METAL (rev02), not substituted with PVC.
    #    L-3/4/5 and the main line say "Class 'B' MS conduits" -> PIPE_MS, which
    #    rev02's master price list carries at 106 as a Vendor Inquiry row.
    for desc in (L3, L4, L5, L12):
        chk("conduit od", parse_conduit(desc)[0], 25)
        chk("conduit grade", parse_conduit(desc)[1], "MS")
        chk("conduit metal conf", parse_conduit(desc)[2], 100)
    chk("conduit GI priced as GI", parse_conduit(L6)[1], "GI")
    chk("conduit GI names the material",
        "GI conduit, priced as GI" in parse_conduit(L6)[3], True)
    chk("conduit pvc conf", parse_conduit("25mm PVC conduit")[2], 100)
    chk("conduit default od", parse_conduit("PVC conduit")[0], 25)
    chk("conduit 32mm", parse_conduit("32mm PVC conduit")[0], 32)

    # -- switches
    k, c, _ = parse_switch_kit(L3, PRIMARY)
    chk("switch L3 2-way", k[0], ("SWITCH_6A_2WAY", 1))
    chk("switch L3 plate", k[1], ("PLATE_1M", 1))
    chk("switch L3 box", k[2], ("BOX_1M", 1))
    chk("switch L3 conf", c, 100)
    k, c, b = parse_switch_kit(L6, SWITCHBOARD)
    chk("switch L6 qty", k[0], ("SWITCH_6A_2WAY", 2))
    chk("switch L6 flagged", c, 70)
    chk("switch L6 says confirm", "CONFIRM" in b, True)
    chk("switch main line", parse_switch_kit(L12, MAIN_LINE)[0], [])
    chk("switch 1-way default",
        parse_switch_kit("Point wiring primary", PRIMARY)[0][0], ("SWITCH_6A", 1))

    # -- the module rule, learned from the Vadodara project sheet (7 rows for 7)
    chk("modules snap 1", plate_and_box(1), [("PLATE_1M", 1), ("BOX_1M", 1)])
    chk("modules snap 2", plate_and_box(2), [("PLATE_2M", 1), ("BOX_3M", 1)])
    chk("modules snap 3", plate_and_box(3), [("PLATE_3M", 1), ("BOX_3M", 1)])
    chk("modules snap 5 -> 6", plate_and_box(5), [("PLATE_6M", 1), ("BOX_6M", 1)])
    chk("modules snap 7 -> 8", plate_and_box(7), [("PLATE_8M", 1), ("BOX_8M", 1)])
    chk("modules snap 8", plate_and_box(8), [("PLATE_8M", 1), ("BOX_8M", 1)])

    # 22-a: "One 5A switch controlling primary light point" -> 1-way, 1 module
    k = parse_switch_kit("a) One 5A switch controlling primary light point", PRIMARY)[0]
    chk("vadodara 22-a devices", k[0], ("SWITCH_6A", 1))
    chk("vadodara 22-a plate", k[1], ("PLATE_1M", 1))
    chk("vadodara 22-a box", k[2], ("BOX_1M", 1))
    # 22-b: a looped secondary point carries NO switch
    chk("vadodara 22-b no switch",
        parse_switch_kit("b) Secondary light point looped from nearest primary light "
                         "point (Considered upto 3 mtrs)", SECONDARY)[0], [])
    # 22-c: two-way light point -> 2-way switch, whole board x2
    k = parse_switch_kit("Two Way Light Point", TWO_WAY_LIGHT)[0]
    chk("vadodara 22-c switch", k[0], ("SWITCH_6A_2WAY", 2))
    chk("vadodara 22-c plate", k[1], ("PLATE_1M", 2))
    chk("vadodara 22-c box", k[2], ("BOX_1M", 2))
    # 22-d: fan = switch (1M) + regulator (2M) = 3M
    k = parse_switch_kit("d) One 5A switch controlling one fan point with step "
                         "control humfree Fan Regulator complete", FAN)[0]
    chk("vadodara 22-d plate", ("PLATE_3M", 1) in k, True)
    chk("vadodara 22-d box", ("BOX_3M", 1) in k, True)
    # 22-e / 22-f: switch (1M) + socket (2M) = 3M
    for label, ptype, sw, sk in (("22-e", SOCKET_6A_POINT, "SWITCH_6A", "SOCKET_6A"),
                                 ("22-f", SOCKET_16A_POINT, "SWITCH_16A", "SOCKET_16A")):
        k = parse_switch_kit(f"{label} switch socket", ptype)[0]
        chk(f"vadodara {label} switch", (sw, 1) in k, True)
        chk(f"vadodara {label} socket", (sk, 1) in k, True)
        chk(f"vadodara {label} plate", ("PLATE_3M", 1) in k, True)
        chk(f"vadodara {label} box", ("BOX_3M", 1) in k, True)
    # 22-g: a bell push IS the switch -- 1 module, no 6A switch beside it
    k = parse_switch_kit("g) Call bell point with bell push complete", BELL)[0]
    chk("vadodara 22-g bell", k[0], ("BELL_PUSH", 1))
    chk("vadodara 22-g plate", ("PLATE_1M", 1) in k, True)
    chk("vadodara 22-g no 6A switch",
        any(r == "SWITCH_6A" for r, _ in k), False)
    # 27: 2 sockets (4M) + 1 socket (2M) + 1 switch (1M) = 7M -> snaps to an 8M board
    k = parse_switch_kit("Supply and installation of 2 nos. of 5A, 6 pin sockets and "
                         "1 no. of 5/15 A socket with 1 no. of 15 A switch with "
                         "indicating type all of Modular series on one board",
                         MULTI_GANG)[0]
    chk("vadodara 27 6A sockets", ("SOCKET_6A", 2) in k, True)
    chk("vadodara 27 16A socket", ("SOCKET_16A", 1) in k, True)
    chk("vadodara 27 plate 8M", ("PLATE_8M", 1) in k, True)
    chk("vadodara 27 box 8M", ("BOX_8M", 1) in k, True)

    # -- rating rounds UP to the part that exists: no 5A or 15A in the range
    chk("5A rounds to 6A", _gang_devices("2 NOS. OF 5A, 6 PIN SOCKETS"),
        [("SOCKET_6A", 2)])
    chk("15A rounds to 16A", _gang_devices("1 NO. OF 15 A SWITCH"),
        [("SWITCH_16A", 1)])
    chk("5/15A socket is the 16A part", _gang_devices("1 NO. OF 5/15 A SOCKET"),
        [("SOCKET_16A", 1)])

    # -- Vadodara classification
    for desc, want in (
            ("a) One 5A switch controlling primary light point", PRIMARY),
            ("b) Secondary light point looped from nearest primary", SECONDARY),
            ("Two Way Light Point", TWO_WAY_LIGHT),
            ("6A switch socket", SOCKET_6A_POINT),
            ("16A switch socket", SOCKET_16A_POINT),
            ("g) Call bell point with bell push complete", BELL),
            ("Providng, installing mains / sub-mains of following sizes", MAIN_LINE)):
        chk(f"vadodara type {want}", classify_point_type(desc)[0], want)

    # -- fittings: the team's own rows, exactly, RE-ANCHORED TO REV_02 2026-08-03.
    #    rev02 changed two of these on purpose (16: coupler 6->5, 12: coupler 4->3)
    #    and fixed L-6's pasted bend count (20->12). 12->3 is one below floor and
    #    is reported as a typed quantity, not matched -- see the module docstring.
    for n, want in ((30, (1, 29, 6, 10)), (16, (1, 15, 3, 5)),
                    (12, (1, 11, 2, 4)), (60, (1, 59, 12, 20)),
                    # Test 1 REV_02 and Vadodara REV_02, which only floor explains
                    (7.5, (1, 6, 1, 2)), (4, (1, 3, 0, 1)),
                    (18, (1, 17, 3, 6)), (10, (1, 9, 2, 3)), (6, (1, 5, 1, 2))):
        chk(f"fittings {n}", fitting_counts(n, PRIMARY)[:4], want)
    chk("fittings main line", fitting_counts(1, MAIN_LINE)[:4], (0, 1, 0, 0))
    chk("fittings fan fixed", fitting_counts(30, FAN)[:4], (1, 9, 5, 3))
    chk("fittings bell fixed", fitting_counts(30, BELL)[:4], (1, 9, 5, 3))
    chk("fittings ac full", fitting_counts(30, AC)[:4], (1, 29, 6, 10))
    chk("fittings no length", fitting_counts(None, PRIMARY)[:4], (0, 0, 0, 0))
    chk("fittings bend floors", fitting_counts(19, PRIMARY)[2], 3)
    # floor, not ceil -- 19/3 = 6.33 -> 6. Pinned against the REV_02 evidence
    # (16->5, 7.5->2, 4->1, 10->3), which ceil gets wrong on every one.
    chk("fittings coupler floors", fitting_counts(19, PRIMARY)[3], 6)
    chk("fittings coupler 16", fitting_counts(16, PRIMARY)[3], 5)
    chk("fittings coupler 10", fitting_counts(10, PRIMARY)[3], 3)
    chk("fittings coupler exact", fitting_counts(30, PRIMARY)[3], 10)

    # -- whole specs
    s3 = build_spec("L-3", L3)
    chk("spec L3 type", s3.point_type, PRIMARY)
    chk("spec L3 wire role", s3.wire_role, "WIRE_FR_LSH_2.5")
    chk("spec L3 pipe role", s3.pipe_role, "PIPE_MS")
    chk("spec L3 length", s3.length_m, 30.0)
    chk("spec L3 fittings", s3.fittings, (1, 29, 6, 10, 0))
    chk("spec L3 status", s3.status, "OK")
    s6 = build_spec("L-6", L6, primary_length=30.0)
    chk("spec L6 length", s6.length_m, 60.0)
    chk("spec L6 wire role", s6.wire_role, "WIRE_FR_LSH_4")
    chk("spec L6 fittings", s6.fittings, (1, 59, 12, 20, 0))
    s12 = build_spec("L-1&2", L12)
    chk("spec main length", s12.length_m, 1.0)
    chk("spec main fittings", s12.fittings, (0, 1, 0, 0, 0))
    chk("spec main no switch", s12.switch_kit, [])
    sn = build_spec("X", "Supply of 50x6mm copper earthing strip")
    chk("spec non-point", sn.status, "N/A")
    chk("spec non-point conf", sn.confidence, 0)
    sf = build_spec("F", "Fan Point", primary_length=30.0)
    chk("spec fan length", sf.length_m, 30.0)
    chk("spec fan kit", ("FAN_REGULATOR", 1) in sf.switch_kit, True)
    chk("spec fan plate 3M", ("PLATE_3M", 1) in sf.switch_kit, True)

    # -- the description is the base: FRLS in the text wins
    chk("FRLS wins", build_spec("L-6", L6, 30.0).wire_role, "WIRE_FR_LSH_4")

    # -- PPMH: material and data lines
    for desc, want in (("25mm pipe", MATERIAL_PIPE), ("32mm pipe", MATERIAL_PIPE),
                       ("RJ-45", DATA_OUTLET), ("RJ-11", DATA_OUTLET),
                       ("computer board", COMPUTER_BOARD),
                       ("16A sw soc", SOCKET_16A_POINT),
                       ("2.5X2C + 1.5X1C", MAIN_LINE)):
        chk(f"ppmh type {desc}", classify_point_type(desc)[0], want)
    chk("ppmh abbrev expands", expand("16A sw soc"), "16A SWITCH SOCKET")
    chk("ppmh mixed wire", parse_mixed_wire("2.5X2C + 1.5X1C"), (2.5, 2, 1.5, 1))
    chk("ppmh mixed wire earth smaller", parse_mixed_wire("4X2C + 2.5X1C")[2], 2.5)

    # The same sub-mains run written in words (Vadodara 33-a..d) must read the
    # same as the compact form (PPMH H.8.x) -- count first, size second.
    _w = "2 nos. of 1.5 sq mm wires and 1 no. of 1.0 sq mm PVC Insulated copper"
    chk("worded mains parsed", parse_mixed_wire(_w), (1.5, 2, 1.0, 1))
    chk("worded mains earth own size", build_spec("x", _w).earth_role, "WIRE_FR_1")
    # ...and a route naming a switch board is still a RUN, not a board.
    chk("route naming a board is a run",
        build_spec("x", _w + " wires (DB TO SWITCH BOARD)").point_type, MAIN_LINE)
    # ...while a genuine multi-gang board still names its devices, not sq mm.
    chk("multi-gang unaffected",
        build_spec("x", "2 nos. of 5A, 6 pin sockets and 1 no. of 6A switch"
                   ).point_type, MULTI_GANG)
    # A 959-char scope note carrying the same "2 Nos. of 1.0 sq.mm" phrasing is
    # NOT a run (Vadodara row 20). It enumerates whole device families.
    _scope = ("Providing and making point wiring with conduits with bends, tees, "
              "junction boxes etc., with 2 Nos. of 1.0 sq.mm and 1 no of 1.0 sq.mm "
              "wires, switches, 5 pin socket, modular cover plate, metal box, "
              "angle holder / batten holder / ceiling rose, hylam cover plates")
    chk("scope note is not a run", looks_like_scope(_scope), True)
    chk("scope note refused", build_spec("x", _scope).point_type, None)
    chk("real run is not scope", looks_like_scope("2.5X2C + 1.5X1C"), False)

    # --- Test 1: a method paragraph must not price as a FAN point -------------
    # "fan hooks" is a fixing accessory. The scope test now gates every line, so
    # it must still let real items through -- L-6 names 3 families and is real.
    _t1_scope = (
        "Wiring shall include all necessary MS/GI/FRLS PVC/FLEXIBLE conduits/"
        "raceways with GI pull wire, conduit/raceways fittings and accessories "
        "like saddles, spacers, bends, couplings, collars etc., junction / pull "
        "/ inspection boxes, wires, ferruling at the end of wiring, conduit "
        "supports, bushings lamp holders, ceiling rose, flexible conduit / "
        "inspection L bends , fan hooks wherever required, cable glands & "
        "terminations using tinned copper lugs of crimping type. ")
    chk("fan hooks scope is scope", looks_like_scope(_t1_scope), True)
    chk("fan hooks scope refused", classify_point_type(_t1_scope)[0], None)
    chk("L6 is NOT scope (3 families, no hedging)", looks_like_scope(L6), False)
    chk("L6 still a switchboard", classify_point_type(L6)[0], SWITCHBOARD)

    # --- Test 1: the third phrasing of a sub-mains run ------------------------
    _t1_run = "2 Wire x 2.5 sqmm with 1.5 mm earth wire"
    chk("earthed run parsed", parse_mixed_wire(_t1_run), (2.5, 2, 1.5, 1))
    chk("earthed run is a main line", classify_point_type(_t1_run)[0], MAIN_LINE)
    # The earth is priced at ITS OWN size -- 1.5, not the 2.5 phase/neutral.
    chk("earthed run earth own size", build_spec("x", _t1_run).earth_role,
        "WIRE_FR_1.5")
    chk("earthed run 4.0/2.5", parse_mixed_wire("2 Wire x 4.0 sqmm with 2.5 mm "
                                                "earth wire"), (4.0, 2, 2.5, 1))
    # No earth clause -> not a two-group run, so it must NOT be read as one.
    chk("bare wire count is not a mixed run",
        parse_mixed_wire("2 Wire x 2.5 sqmm"), None)

    # --- Test 1: the SAME WORD in two sections, describing two nouns ---------
    _e1 = ("Wiring shall include all necessary MS/GI/FRLS PVC/FLEXIBLE conduits/"
           "raceways with GI pull wire, conduit fittings and accessories like "
           "saddles, bends, couplings etc., junction boxes, wires, ceiling rose, "
           "lamp holders, fan hooks wherever required")
    _e2 = ("Providing and laying of circuit mains of FRLS PVC insulated copper "
           "Wires laid in with required dia. 2 mm thick Rigid PVC ISI marked "
           "conduit duly in ceiling / beam / wall etc.")
    chk("E.1 scope: FRLS is the CONDUIT", scope_wire_family(_e1), None)
    chk("E.2 scope: FRLS is the WIRE", scope_wire_family(_e2), "FR_LSH")
    chk("inherited family reaches the run",
        build_spec("x", _t1_run, section_family="FR_LSH").wire_family, "FR_LSH")
    chk("no inheritance -> plain FR",
        build_spec("x", _t1_run).wire_family, "FR")
    # A line that states its own family stands with no section note at all.
    chk("line's own FRLS needs no section note",
        build_spec("x", "2 Wire x 2.5 sqmm FRLS with 1.5 mm earth wire",
                   section_family=None).wire_family, "FR_LSH")

    # --- the job's ANSWER to "which wire?" -- an input, not a reading ---------
    # A point line naming no wire at all falls to the house default; only there
    # may the job answer settle the family (Test 1's sheet is banner-headed
    # "FRLSH WIRE" above the header row, so the walk never sees it).
    _t1_pt = "Primary Light Point Controlled by 6 Amp Switch - (Up to 7.5 Mtrs.)"
    _s = build_spec("x", _t1_pt)
    chk("unstated family is not 'stated'", _s.family_stated, False)
    chk("house default before the answer", _s.wire_family, "FR")
    _s.answer_wire_family("FR_LSH")
    chk("job answer settles the family", _s.wire_family, "FR_LSH")
    chk("answered role", _s.wire_role, "WIRE_FR_LSH_1")
    chk("answer is recorded on the row",
        any("stated for this job" in n for n in _s.notes), True)
    # ...and NEVER over what the client actually wrote.
    _own = build_spec("x", "2 Wire x 2.5 sqmm FRLS with 1.5 mm earth wire")
    chk("line's own family is 'stated'", _own.family_stated, True)
    _own.answer_wire_family("FR")
    chk("job answer never overrules the line", _own.wire_family, "FR_LSH")
    _inh = build_spec("x", _t1_run, section_family="FR_LSH")
    chk("scope-settled family is 'stated'", _inh.family_stated, True)
    _inh.answer_wire_family("FR")
    chk("job answer never overrules the scope", _inh.wire_family, "FR_LSH")

    # --- Test 1: an MCB-controlled point carries no wall switch ---------------
    _t1_mcb = ("Primary Light Point Controlled by 10 Amp MCB - (Up to 18 Mtrs.) "
               "Excluding MCB (For High Bay Lights)")
    chk("mcb point has no switch kit", parse_switch_kit(_t1_mcb, PRIMARY)[0], [])
    chk("mcb point is stated, so 100%", parse_switch_kit(_t1_mcb, PRIMARY)[1], 100)
    # ... but a point controlled by a SWITCH still gets one.
    chk("6A switch point keeps its switch",
        parse_switch_kit("Primary Light Point Controlled by 6 Amp Switch - "
                         "(Up to 7.5 Mtrs.)", PRIMARY)[0][0], ("SWITCH_6A", 1))
    chk("ppmh mixed conductors", parse_wire_spec("2.5X2C + 1.5X1C")[2], 3)
    chk("ppmh pipe od read from the line", parse_conduit("32mm pipe")[0], 32)
    chk("ppmh pipe per metre", parse_length("25mm pipe", MATERIAL_PIPE)[0], 1.0)
    chk("ppmh pipe fittings", fitting_counts(1.0, MATERIAL_PIPE)[:5], (0, 1, 0, 0, 1))
    k = parse_switch_kit("RJ-45", DATA_OUTLET)[0]
    chk("ppmh rj45 outlet", k[0], ("DATA_RJ45", 1))
    chk("ppmh rj45 plate", k[1], ("PLATE_1M", 1))
    k = parse_switch_kit("computer board", COMPUTER_BOARD)[0]
    chk("ppmh computer board 8M plate", ("PLATE_8M", 1) in k, True)
    chk("ppmh computer board 8M box", ("BOX_8M", 1) in k, True)
    k = parse_switch_kit("6A switch socket separate", SOCKET_6A_POINT)[0]
    chk("ppmh separate 1M plate", ("PLATE_1M", 1) in k, True)
    chk("ppmh separate 2M plate", ("PLATE_2M", 1) in k, True)
    chk("ppmh two-way hyphen", parse_switch_kit("Two-way light point",
        TWO_WAY_LIGHT)[0][0], ("SWITCH_6A_2WAY", 2))

    # --- 100TPM: a SCHEDULE-OF-MATERIALS BOQ ---------------------------------
    _rt_pre = ("Primary point From Switch Board to First Light Fitting - Avg "
               "Length 10 Mtr. With 3 Nos of 2.5Sqmm PVC FRLS Wires")
    # Every component on its own line -- boards in 8.2, their back boxes in
    # 8.2.3, wire by the metre in 8.3, four kinds of conduit in 8.4-8.7. The
    # engine read 6 of these 64 lines before this block existed.

    # A modular board: devices + front plate, no run. "1 No." with no "of".
    _bd = ("1 No. 6/16 A, 230 V single pole modular type switch with press fit "
           "type front plate complete with all accessories.")
    chk("100tpm board classifies", classify_point_type(_bd)[0], MULTI_GANG)
    chk("100tpm board device", _gang_devices(expand(_bd)), [("SWITCH_16A", 1)])
    # ...and a board line naming a FAN REGULATOR is a board, NOT a fan point.
    _fanbd = (_bd[:-1] + " with 1 no electronic heavy duty fan regulator")
    chk("regulator board is not a fan point",
        classify_point_type(_fanbd)[0], MULTI_GANG)
    chk("regulator is read as a module",
        ("FAN_REGULATOR", 1) in _gang_devices(expand(_fanbd)), True)
    # 1 module switch + 2 module regulator = 3M plate
    chk("regulator board sizes its plate",
        ("PLATE_3M", 1) in parse_switch_kit(_fanbd, MULTI_GANG)[0], True)
    # "&" separates two devices, and a 2-way 16A switch is its own part.
    _amp = ("1no. 16A Modular 1 way switch & 1no. 16A modular 2 way switch in "
            "metal box with press fit type front plate complete with all "
            "accessories.")
    chk("ampersand separates devices", _gang_devices(expand(_amp)),
        [("SWITCH_16A", 1), ("SWITCH_16A_2WAY", 1)])
    # A 25 A socket and a modular MCB are their OWN roles -- never folded into
    # the 16 A parts, which is what a plain "big rating" test would have done.
    _mcb = ("1 No. 25A, 230V DP Modular type MCB with press fit type front plate "
            "complete with all accessories with 1 no 25A 3 Pin Socket.")
    chk("25A MCB is its own role",
        ("MCB_DP_25A", 1) in _gang_devices(expand(_mcb)), True)
    chk("25A socket is its own role",
        ("SOCKET_25A", 1) in _gang_devices(expand(_mcb)), True)

    # The SECTION says the board comes without its back box, and the BOQ prices
    # the boxes separately -- so no box is derived onto the board.
    _sc = ScopeRules()
    _sc.absorb("Non Clean Room Type - Without GI Back Box")
    chk("scope reads 'without back box'", _sc.box_excluded, True)
    _bs = build_spec("8.2.1.1", _bd, scope=_sc)
    chk("board keeps its plate",
        any(r == "PLATE_1M" for r, _q in _bs.switch_kit), True)
    chk("board drops its box",
        any(r.startswith("BOX_") for r, _q in _bs.switch_kit), False)
    chk("board is OK, not REVIEW", _bs.status, "OK")
    # ...and the box section turns the exclusion back off.
    _sc.absorb("GI Back Box")
    chk("box section clears the exclusion", _sc.box_excluded, False)

    # A back box on its own line, sized by the module count it prints. There is
    # no 2M box in the range, so a "2 Module" line snaps UP to the 3M one.
    chk("back box heading classifies",
        classify_point_type("GI Back Box")[0], MATERIAL_BOX)
    chk("back box kit", parse_switch_kit("3 Module", MATERIAL_BOX)[0],
        [("BOX_3M", 1)])
    chk("back box snaps up", parse_switch_kit("2 Module", MATERIAL_BOX)[0],
        [("BOX_3M", 1)])
    _bx = build_spec("8.2.3.2", "3 Module", section_type=MATERIAL_BOX)
    chk("box line buys no wire", _bx.wire_role, None)
    chk("a board proposes no wire either", _bs.wire_role, None)
    # ...and a point line still does.
    chk("a point line still buys wire",
        build_spec("b", _rt_pre).wire_role, "WIRE_FR_LSH_2.5")
    # The PVC in "2.5Sqmm PVC FRLS Wires" is the WIRE'S insulation, not a pipe.
    chk("wire insulation is not a conduit",
        parse_conduit(_rt_pre)[1], ASK)
    chk("a named conduit still reads",
        parse_conduit("in 25mm FRLS GI conduit")[1], "GI")
    chk("box line buys no pipe", _bx.pipe_role, None)
    chk("box line is OK", _bx.status, "OK")

    # Wire by the metre. It must NOT be read as a run (which would give it a
    # pipe, fittings and a switch), and a run must NOT be read as bare wire.
    _w = "2.5 sqmm Wires that is - R or Y or B  or Black or Green Wire"
    chk("wire-by-the-metre classifies", classify_point_type(_w)[0], MATERIAL_WIRE)
    chk("a run is still a run", classify_point_type(L12)[0], MAIN_LINE)
    _ws = build_spec("8.3.2", _w)
    chk("wire line role", _ws.wire_role, "WIRE_FR_2.5")
    chk("wire line buys no pipe", _ws.pipe_role, None)
    chk("wire line has no fittings", _ws.fittings, (0, 0, 0, 0, 0))
    chk("wire line is OK", _ws.status, "OK")

    # A CONDUIT SECTION names the pipe once, in its heading, and lists sizes.
    chk("GI heading", heading_pipe("GI conduit")[0], "GI")
    chk("U-PVC heavy duty heading",
        heading_pipe("U-PVC Heavy Duty Conduit")[0], "HMS")
    chk("GI flexible heading",
        heading_pipe("Supply & Installation of GI flexible conduit")[0], "FLEX_GI")
    chk("PVC flexible heading",
        heading_pipe("Supply & Installation of PVC flexible conduit")[0],
        "FLEX_PVC")
    # A heading naming a material but NO duty stays a question, as a line does.
    chk("plain PVC heading asks", heading_pipe("PVC Conduit")[0], None)
    chk("a non-conduit heading is not a pipe", heading_pipe("GI Back Box")[0], None)
    chk("conduit heading classifies",
        classify_point_type("U-PVC Heavy Duty Conduit")[0], MATERIAL_PIPE)
    # THE SIZE IS PART OF WHAT A CONDUIT LINE BUYS. 19 mm and 25 mm sit under one
    # heading, so one size-less role would price both at whichever size won.
    _p19 = build_spec("8.6.1", "19mm - 2.1mm thick", section_type=MATERIAL_PIPE)
    _p19.answer_pipe("HMS")
    _p25 = build_spec("8.6.2", "25 mm - 2.2mm thick", section_type=MATERIAL_PIPE)
    _p25.answer_pipe("HMS")
    chk("19 mm conduit role", _p19.pipe_role, "PIPE_HMS_19")
    chk("25 mm conduit role", _p25.pipe_role, "PIPE_HMS_25")
    chk("the two sizes are different roles", _p19.pipe_role == _p25.pipe_role,
        False)
    # A POINT line's conduit role keeps the old size-less spelling, which is the
    # team's own MasterPricingSheet vocabulary ("25mm conduit (MS)").
    chk("a point line's pipe role is unsuffixed",
        build_spec("L-3", L3, primary_length=30.0).pipe_role, "PIPE_MS")

    # --- 100TPM: what the SCOPE PARAGRAPHS settle -----------------------------
    # The material must sit BESIDE the word conduit. This paragraph's GI belongs
    # to the pull wire and the saddles; read by presence it returned GI FLEXIBLE
    # CONDUIT for the whole of section 8.1.
    _sc3 = ("Point wiring shall include all necessary UPVC conuit with GI pull "
            "wire, conduit fittings, conduit accessories like GI saddles, GI "
            "spacers, bends, couplings, collars etc., junction / pull / "
            "inspection boxes, wires, conduit supports, bushings lamp holders, "
            "ceiling rose, flexible conduit/ inspection L bends, fan hooks "
            "wherever required & terminations using tinned copper lugs")
    chk("a stray GI is not the conduit", heading_pipe(_sc3)[0], None)
    # ...and the paragraph right after it, where the MS really IS the pipe.
    _sc5 = ("All lighting fixture fans, wiring shall be carried out for primery "
            "wiring using 3 nos. x 1 core x 2.5sqmm copper stranded conductor "
            "660/1100V grade PVC insulated FRLS wire in MS Heavy Duty Conduit.")
    chk("an adjacent MS IS the conduit", heading_pipe(_sc5)[0], "MS")

    # "All switchboard with switches cost not to be consider in point wiring."
    _sc6 = ("From switch board / DB to first light fitting will be termed as "
            "primary point. Light point wiring shall excluded submains wiring "
            "from D.B. to room switch board and switch board to switch board. "
            "All switchboard with switches cost not to be consider in point "
            "wiring.")
    _sw = ScopeRules()
    _sw.absorb(_sc6)
    chk("scope reads the switch exclusion", _sw.switch_excluded, True)
    chk("point drops its switch",
        build_spec("b", _rt_pre, scope=_sw).switch_kit, [])
    # ...but the BOARD lines the exclusion is pointing AT keep theirs. Exempted
    # by TYPE: the scope is job-wide, so a blanket rule zeroes section 8.2.
    _sw.absorb("Non Clean Room Type - Without GI Back Box")
    chk("a board line keeps its switch",
        any(r == "SWITCH_16A" for r, _q in
            build_spec("8.2.1.1", _bd, scope=_sw).switch_kit), True)
    chk("an ordinary job still switches its points",
        len(build_spec("b", _rt_pre, scope=ScopeRules()).switch_kit) > 0, True)

    # Flexible conduit is not saddled and takes no junction box per metre.
    _fx = build_spec("8.5.2", "25mm", section_type=MATERIAL_PIPE)
    _fx.answer_pipe("FLEX_GI")
    chk("flexible conduit has no fittings", _fx.fittings, (0, 0, 0, 0, 0))
    _rg = build_spec("8.4.2", "25 mm - 16 SWG thick", section_type=MATERIAL_PIPE)
    _rg.answer_pipe("GI")
    chk("rigid conduit keeps its fittings", _rg.fittings, (0, 1, 0, 0, 1))

    # --- the MAKE and the FRONT PLATE the BOQ asks for -----------------------
    chk("make read", stated_make("Make :- Wipro North West "), "WIPRO NORTH WEST")
    chk("make read, several", stated_make("Make - Polycab / Avocab / KEI"),
        "POLYCAB / AVOCAB / KEI")
    # "Reputed" states no preference, so there is nothing to flag against.
    chk("a placeholder is not a make", stated_make("Make - Reputed"), None)
    chk("an ordinary line states no make", stated_make("2 Module"), None)
    # A make belongs to its SECTION -- 8.2.1.1 and 8.2.3 are both inside 8.2.
    chk("section of a deep line", section_key("8.2.1.1"), "8.2")
    chk("section of a box line", section_key("8.2.3"), "8.2")
    chk("next section", section_key("8.3.1"), "8.3")
    chk("a lettered line has no section", section_key("a"), None)
    # The plate finish must sit BESIDE the words front plate. This heading also
    # says "Without GI back box", and a presence test read that GI as the plate.
    chk("SS plate read",
        plate_spec("Clean Room Type With SS (304) Front Plate - Without GI back "
                   "box"), "SS")
    chk("a GI back box is not a plate finish",
        plate_spec("Non Clean Room Type - Without GI Back Box"), None)
    chk("a plain plate states no finish",
        plate_spec("1 No. 6/16 A modular switch with press fit type front "
                   "plate"), None)

    # A SWITCH BOARD named as a route endpoint is a destination, not the item.
    _rt = _rt_pre
    chk("route board is not a board line", classify_point_type(_rt)[0], PRIMARY)
    _rt2 = ("Circuit point From LDB to Switch Board - Avg Length 25 Mtr. With 3 "
            "Nos of 2.5Sqmm PVC FRLS Wires")
    chk("circuit point is a full point", classify_point_type(_rt2)[0], PRIMARY)
    chk("circuit point length", build_spec("a", _rt2).length_m, 25.0)
    # ...but a board that is the SUBJECT is still a board.
    chk("a described board is still a board", classify_point_type(L6)[0],
        SWITCHBOARD)

    print(f"pointlib self-test: {ok}/{ok + fail} passed")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(_selftest())
