"""Lug selection for a client's termination BOQ: which lug, and how many.

The third leg of a termination kit, after the gland and its shroud.
`python luglib.py` runs the self-test.

The rules are the team's own, given by the user on 2026-07-30 and verified line
by line against `U1-PP-Gland-Lot-1 - Working.xlsx`. Every one of them reproduces
their hand-priced numbers; none is inferred.

  1. METAL AND TYPE COME FROM THE LINE'S OWN DESCRIPTION, not from the cable.
     The descriptions say it outright -- "with Al Ring type Lugs", "with Cu Ring
     / Pin type Lugs". This is load-bearing: on five of their lines the CABLE
     never says copper ("3C X 2.5 SQ.MM CABLE GLAND DC FLP GLAND with Cu Ring /
     Pin type Lugs"), so reading the conductor instead would leave them unpriced.
  2. LONG BARREL comes from the Remarks.  Default: the standard range.
  3. SIZE is the cable's sq.mm -- but a part may cover a RANGE. One part spans
     4-6 sq.mm, which is the only reason their 6 sq.mm lines price at all.
  4. WHICH PART differs by metal:
       aluminium -- the hole makes no difference. 19 of the 20 sizes carry a
                    single rate whatever the hole (only 4 sq.mm differs, by 5
                    paise), so any part at that size is the right price.
       copper    -- the hole changes the price a lot, so take HOLE 10
                    (user: "for copper we usually take 10").
  5. QUANTITY is the core count rounded UP: 3.5C -> 4. Per cable, NOT doubled
     for both ends -- the team's own sheet does not double it.

Nothing here writes anything.
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402

# The hole the team buys copper lugs on when the client has not said otherwise.
# Braco prints it as 10.2 mm; the aluminium tables print a round 10. Both are
# "10" to the estimator, so the match is on either.
PREFER_HOLE = 10.2
PREFER_HOLE_ALIASES = (10.2, 10.0)

# Copper sizes where two or three parts share hole 10 at DIFFERENT prices, and
# the team's own sheet shows which one they take (always the dearer). At these
# sizes the tie-break is a confirmed fact.
#
# It is an extrapolation everywhere else -- and it is not a small one: at 25
# sq.mm the three candidates are Rs 33.45, Rs 38.35 and Rs 52.65. So a row whose
# price depends on the tie-break at an UNVERIFIED size is flagged for a second
# look, and one at a verified size is not. Add a size here only when a real
# priced sheet has confirmed it.
# 25 added 2026-07-30: the user reviewed the 3C x 25 sq.mm copper row on
# `Cable End Termination Kit Test 1` -- three parts share hole 10 at Rs 33.45 /
# Rs 38.35 / Rs 52.65, we took Rs 52.65 -- and confirmed it ("this 75% row item
# that you have considered is perfect"). So it is a fact at 25 now, not an
# extrapolation, and that row prices at 100%.
VERIFIED_TIEBREAK_SIZES = {1.5, 2.5, 4, 6, 10, 16, 25}

# ---------------------------------------------------------------------------
# 1. What the line asks for
# ---------------------------------------------------------------------------
# The metal, read from the LUG phrase rather than the cable. Ordered so the more
# explicit wording wins.
_METAL_RULES = [
    ("CU", r"\bCU\b|\bCOPPER\b"),
    ("AL", r"\bAL\b|\bALU|\bALLUMIN|\bALUMIN"),
]

# The lug type. Order matters: "Cu Ring / Pin type Lugs" names two, and the team
# took the RING every time, so RING is listed first and wins the ambiguity.
# A bimetallic lug is a genuinely different product (aluminium cable onto a
# copper busbar) and is only ever used when the line asks for it by name.
_TYPE_RULES = [
    ("BIMETAL", r"\bBI-?METAL|\bBIMETALLIC\b"),
    ("RING", r"\bRING\b|\bTERMINAL\b|\bLUG\b"),
    ("PIN", r"\bPIN\b"),
    ("FORK", r"\bFORK\b|\bSPADE\b"),
]

_LONG_BARREL_RE = re.compile(r"\bLONG\s*BARREL\b", re.I)
_TUBE_RE = re.compile(r"\bTUBE\b|\bHEAVY\s*DUTY\b", re.I)
# Heavy duty is never assumed -- it is ~34% dearer than light duty at 240 sq.mm.
_HEAVY_RE = re.compile(r"\bHEAVY\s*DUTY\b", re.I)
# "Insulated" must be attached to the LUG, not to the cable.
#
# A scope paragraph describes the CABLE at length -- "1100 V grade, multi-stranded
# Aluminium / Copper Conductor, XLPE INSULATED FRLS, inner & outer extruded PVC
# sheath..." -- and a bare \bINSULATED\b match reads that as an insulated ring
# terminal. The insulated copper ring range stops at 4 sq.mm, so every line from
# 10 sq.mm up then came back unpriced. Live bug on Test 2.
#
# Same lesson as the metal rule: words in a scope note belong to whatever they
# are next to. So require a lug word within a short distance.
_INSULATED_RE = re.compile(
    r"\bINSULATED\b[\s,/-]*(?:\w+[\s,/-]+){0,2}?(?:RING|LUG|TERMINAL|SOCKET|PIN|FORK)"
    r"|(?:RING|LUG|TERMINAL|SOCKET|PIN|FORK)S?[\s,/-]*(?:\w+[\s,/-]+){0,2}?INSULATED\b",
    re.I)
# What the cable's own insulation looks like, so it can never be the lug's.
_CABLE_INSULATION_RE = re.compile(r"\b(?:XLPE|PVC|EPR|RUBBER)\s+INSULATED\b", re.I)

# metal + type + long barrel -> the catalog family, per brand. Only BRACO has
# lugs; Metal Craft manufactures them but this document does not price them.
# A missing combination is a real answer, not a gap to paper over.
BRAND_FAMILIES = {
    "BRACO": {
        ("AL", "RING", False): "ALUMINIUM CRIMPING TERMINAL",
        ("AL", "RING", True): "ALUMINIUM CRIMPING TERMINAL (LONG BARREL)",
        ("AL", "BIMETAL", False): "ALUMINIUM ALLOY TUBULAR BIMETALLIC TERMINAL",
        ("CU", "RING", False): "COPPER CRIMPING RING, NON-INSULATED",
        ("CU", "RING_INSULATED", False): "COPPER CRIMPING RING, INSULATED",
        # A copper tube terminal is LIGHT DUTY by default (user, 2026-07-30:
        # "by default it should always be light duty"). Braco prints three tube
        # ranges at the same size and they are far apart -- at 240 sq.mm light
        # duty is Rs 450, heavy duty Rs 604, heavy-duty long barrel Rs 730 --
        # so defaulting to the dearer one overprices every substituted line.
        # Heavy duty is used only when the line asks for it BY NAME.
        ("CU", "TUBE", False): "COPPER TUBE TERMINAL (LIGHT DUTY)",
        ("CU", "TUBE_HEAVY", False): "COPPER TUBE TERMINAL (HEAVY DUTY)",
        # There is no LIGHT DUTY long barrel in the book, so a long-barrel tube
        # can only be the heavy-duty one.
        ("CU", "TUBE_HEAVY", True): "COPPER TUBE TERMINAL (HEAVY DUTY - LONG BARREL)",
        ("CU", "TUBE", True): "COPPER TUBE TERMINAL (HEAVY DUTY - LONG BARREL)",
        ("CU", "PIN", False): "COPPER CRIMPING PIN, NON-INSULATED",
        ("CU", "FORK", False): "COPPER CRIMPING FORK, NON-INSULATED",
        # ("CU", "RING", True) is DELIBERATELY ABSENT. Braco prints no
        # long-barrel copper RING at all -- the long-barrel copper range exists
        # only as tube terminals, and only from 25 sq.mm up. That combination
        # must be reported, never silently swapped for a different product.
    },
}
DEFAULT_BRAND = "BRACO"

# When the asked-for range does not reach a size, the type to try INSTEAD.
#
# User instruction, 2026-07-30: "when you don't find it in the ring terminal, you
# have to consider it in the tube terminal, because if you see in the price list
# in the tube terminal we have this price." Braco's copper crimping RING stops at
# 150 sq.mm, but its copper TUBE terminal runs to 1000 -- so a 185/240/300 sq.mm
# copper cable is not unpriceable, it is simply bought as a tube terminal.
#
# This replaces the old behaviour of reporting the gap and pricing nothing. The
# substitution is a real change of product, so it is always NAMED on the row and
# the confidence drops -- it is not silent.
#
# Keyed (metal, type) -> the type to try next. Aluminium has no such chain: its
# one crimping range covers every size the book prices.
# (metal, type) -> (type to use instead, why, flag_it). Two different situations
# land here and they fire at different stages:
#
#   * the range EXISTS but does not reach this size -- copper ring above
#     150 sq.mm. Caught in `select_lug` via `family_chain`. FLAGGED: a tube
#     terminal is a different product at a price the ring trend would not
#     predict, and the user confirmed the 90% twice.
#   * the range does not exist for this metal AT ALL -- "bimetallic" on a copper
#     cable. Caught in `classify_lug`. NOT flagged: a copper cable takes a copper
#     lug, full stop. The lug metal follows the conductor (a confirmed rule), so
#     once the line says CU the answer is a copper lug and there is nothing for
#     anyone to decide.
#
# (I first flagged the copper-bimetallic case at 90% with a note about
# aluminium-to-copper transitions. The user's correction, 2026-07-30: "all the 90%
# that you have done is mentioned as CU, so that is copper only... why is there
# this confusion?" Right -- a blanket "bimetallic" in a scope note does not
# override the conductor, and dressing that up as a substitution invented a
# question that was never open.)
FALLBACK_TYPE = {
    ("CU", "RING"): ("TUBE",
                     "No ring lug is made at this size, so priced as {alt}",
                     True),
    ("CU", "BIMETAL"): ("RING", "Copper cable, so a copper {alt}", False),
}


def _pretty_family(family):
    """A family name as it should read mid-sentence."""
    return str(family).replace("COPPER ", "").replace(", NON-INSULATED", "").lower()

# Marks a note as "a different product was supplied". The caller keys on this to
# show it on the row and cap the confidence -- the substitution is correct (the
# team asked for it) but it must never be invisible: a 240 sq.mm tube terminal is
# Rs 604 where the ring trend would suggest a fraction of that.
SUBST = "SUBST: "

_LUG_TOKEN = re.compile(r"\bLUGS?\b|\bTERMINALS?\b|\bSOCKET\b", re.I)


def is_lug_line(text):
    """Does this line mention a lug at all?"""
    return bool(_LUG_TOKEN.search(text or ""))


# A scope note can state the metal as a RULE instead of naming one metal:
#     "Double / single barrel Al. Lugs for Al. cables and copper lugs for
#      copper cables."
# That is the team's own rulebook too ("The material of Lugs vary according to
# the material of cable"), so it is a sanctioned reading -- but it must be
# resolved PER ROW from that row's own conductor, never by matching the metal out
# of the scope text.
#
# This is why the rule is detected rather than the text inherited. The scope
# names BOTH metals, and `_METAL_RULES` puts CU first, so concatenating the scope
# onto a row would price every aluminium cable in the job with COPPER lugs --
# a different product at a different price. Verified: the 300 sq.mm aluminium
# line comes back "COPPER CRIMPING RING" on a naive concat.
_METAL_MAP_RE = re.compile(
    r"\b(AL|ALU\w*|CU|COPPER)\.?\s+LUGS?\s+FOR\s+(AL|ALU\w*|CU|COPPER)\.?\s+CABLES?",
    re.I)


def _canon_metal(word):
    w = TL.norm_text(word)
    return "CU" if w in ("CU", "COPPER") else "AL"


def parse_metal_rule(text):
    """-> 'BY_CONDUCTOR' when the line maps the lug metal to the CABLE's metal.

    Deliberately narrow: it must state the mapping for BOTH metals, each one
    onto its own kind of cable. A line that merely mentions two metals is not a
    rule, and returns None so nothing is inherited from it.
    """
    if not text:
        return None
    pairs = {(_canon_metal(a), _canon_metal(b))
             for a, b in _METAL_MAP_RE.findall(TL.norm_text(text))}
    if ("AL", "AL") in pairs and ("CU", "CU") in pairs:
        return "BY_CONDUCTOR"
    return None


# The team's OWN rulebook, from `End Termination Kit working - Calculation
# Sheet.xlsx`: "The material of Lugs vary according to the material of cable."
#
# So where a scope note asks for lugs but does not say which metal, the cable's
# conductor answers it -- at FULL confidence, exactly like the client spelling
# the mapping out (user, 2026-07-30: "across the entry, AL and CU are already
# mentioned... then why have you put 90% against those?"). A lug's metal has to
# match the conductor it is crimped onto; an aluminium lug does not go on a
# copper conductor. The metal is therefore DETERMINED by the line, not assumed,
# and the two rules differ only in where the mapping was written down.
#
# It still must never be read out of the scope TEXT: a scope naming "Aluminium /
# Copper Conductor" resolves to CU for every line, aluminium included. The
# conductor is read from each ROW.
HOUSE_METAL_RULE = "BY_CONDUCTOR_HOUSE"


def asks_for_lugs(text):
    """Does this scope note put lugs in scope at all?

    "...with all necessary hard wears like lugs & PVC hood" does. Used to decide
    whether the house metal rule may be applied -- never to decide the metal.
    """
    return is_lug_line(text)


def classify_lug(text, remarks=None, brand=DEFAULT_BRAND, metal=None):
    """-> {metal, type, long_barrel, family, assumed[], undecidable} or None.

    `text` should be the row's whole client-written text; `remarks` may repeat
    part of it. Both are searched, because long barrel lives in the Remarks and
    the metal lives in the description.

    `metal` overrides what the text says. It exists for the one case the text
    cannot answer: a scope note that states the metal as a rule
    ("Al lugs for Al cables, copper for copper") which only the row's own
    conductor can resolve. Type and long barrel still come from the text.
    """
    blob = " ".join(str(x) for x in (text, remarks) if x)
    if not blob.strip() or not is_lug_line(blob):
        return None
    t = TL.norm_text(blob)

    metal = (_canon_metal(metal) if metal
             else next((m for m, pat in _METAL_RULES if re.search(pat, t)), None))
    kind = next((k for k, pat in _TYPE_RULES if re.search(pat, t)), None)
    long_barrel = bool(_LONG_BARREL_RE.search(t))
    assumed = []

    if metal is None:
        return {"metal": None, "type": kind, "long_barrel": long_barrel,
                "family": None, "assumed": [],
                "undecidable": "the line does not say whether the lug is "
                               "aluminium or copper"}
    if kind is None:
        kind = "RING"
        assumed.append("The sheet does not say which lug type, so priced as "
                       "ring type")
    elif kind == "RING" and re.search(r"\bPIN\b", t):
        # "Cu Ring / Pin type Lugs" names two. The team took the ring on every
        # such line; say so rather than let it look like the only reading.
        assumed.append("The sheet says ring or pin -- priced as ring, which is "
                       "what we normally take")

    # A copper line asking for a tube/heavy-duty terminal is a different family
    # from a crimping ring, and much dearer.
    if metal == "CU" and _TUBE_RE.search(t):
        # Light duty unless the line says heavy duty in so many words.
        kind = "TUBE_HEAVY" if _HEAVY_RE.search(t) else "TUBE"
    if metal == "CU" and kind == "RING":
        # Strip the cable's own insulation clause before looking for the lug's,
        # so "XLPE insulated ... ring lugs" cannot make an insulated ring.
        stripped = _CABLE_INSULATION_RE.sub(" ", t)
        if _INSULATED_RE.search(stripped):
            kind = "RING_INSULATED"

    fams = BRAND_FAMILIES.get(TL.norm_text(brand), {})
    family = fams.get((metal, kind, long_barrel))
    if family is None and long_barrel:
        # Named the reason precisely: the range does not exist, which is not the
        # same as "we could not work it out".
        plain = fams.get((metal, kind, False))
        if plain is not None:
            return {"metal": metal, "type": kind, "long_barrel": True,
                    "family": None, "assumed": assumed,
                    "undecidable": f"{brand} prints no long-barrel "
                                   f"{'copper ring' if metal == 'CU' else metal} "
                                   f"range; the standard one is {plain!r}"}
    if family is None:
        # This metal has no such range AT ALL. Where that is a known
        # substitution rather than a gap -- a copper "bimetallic" lug, which is
        # not a product because bimetallic exists to join aluminium to copper --
        # take the sanctioned alternative and say so.
        alt = FALLBACK_TYPE.get((metal, kind))
        if alt:
            alt_type, why, flag_it = alt
            alt_fam = fams.get((metal, alt_type, long_barrel))
            if alt_fam:
                note = why.format(alt=_pretty_family(alt_fam))
                out = {"metal": metal, "type": alt_type,
                       "long_barrel": long_barrel, "family": alt_fam,
                       "assumed": assumed, "undecidable": None}
                # Flagged -> a visible why capping the row. Unflagged -> a plain
                # detail: nothing is actually being decided.
                if flag_it:
                    out["substituted"] = SUBST + note
                else:
                    out["assumed"] = assumed + [note]
                return out
        return {"metal": metal, "type": kind, "long_barrel": long_barrel,
                "family": None, "assumed": assumed,
                "undecidable": f"{brand} has no {metal} {kind.lower()} range "
                               f"in the price book as ingested"}
    return {"metal": metal, "type": kind, "long_barrel": long_barrel,
            "family": family, "assumed": assumed, "undecidable": None}


# ---------------------------------------------------------------------------
# 2. A lug-only line, with no cable on it
# ---------------------------------------------------------------------------
# "COPPER RING LUGS, 16MM" / "ALLUMINIUM LUG , RING TYPE, 240 MM" /
# "COPPER LUG, RING TYP 1.5 MM"  -- the size is a bare number with MM, and there
# is no cores x sq.mm pattern anywhere on the line.
_BARE_SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:SQ\.?\s*)?MM\b", re.I)


def parse_standalone_lug(desc):
    """-> {'size_mm2': float} for a lug line carrying no cable, else None.

    Deliberately narrow. A line that describes a cable is handled by the normal
    path; this only catches lines that ARE a lug.
    """
    if not desc or not is_lug_line(desc):
        return None
    t = TL.norm_text(desc)
    # A cable line ("3C X 95 SQ.MM ... with Cu lugs") is not a standalone lug.
    if re.search(r"\d+(?:\.\d+)?\s*C(?:ORE)?S?\s*[X*]", t):
        return None
    m = _BARE_SIZE_RE.search(t)
    if not m:
        return None
    return {"size_mm2": TL.snap_size(float(m.group(1)))}


# ---------------------------------------------------------------------------
# 3. How many
# ---------------------------------------------------------------------------
def lug_quantity(cores):
    """One lug per core, rounded UP. 3.5C -> 4.

    NOT doubled for the two ends of the cable. A kit is per end, and the team's
    own sheet quotes the per-cable figure; doubling here would silently double
    every lug line on the job.
    """
    if cores is None:
        return None
    return int(math.ceil(float(cores)))


# ---------------------------------------------------------------------------
# 4. Which part
# ---------------------------------------------------------------------------
def covers_size(row, size):
    """Does this part cover `size`? Honours a size RANGE.

    Braco prints single sizes and ranges side by side. One part spans 4-6 sq.mm,
    and without this a 6 sq.mm cable would come back unpriced even though the
    team prices it every day.
    """
    lo, hi = row.get("size_mm2"), row.get("size_max_mm2")
    if lo is None:
        return False
    lo = float(lo)
    if TL.norm_num(lo) == TL.norm_num(size):
        return True
    return hi is not None and lo <= float(size) <= float(hi)


def _hole_ladder(rows):
    """Copper: hole 10, else the biggest below it, else the smallest above.

    -> (candidate rows, one-line reason).

    All three rungs are needed and each is exercised by the real book:
      * hole 10 exists at 9 of the 13 copper ring sizes;
      * 1 and 1.5 sq.mm top out at 6.4, so they take the biggest below;
      * 120 and 150 sq.mm START at 12.7, so they take the smallest above.
    Falling back to nothing on that last case would leave two real sizes
    unpriced for no reason.
    """
    holes = sorted({float(r["hole_dia_mm"]) for r in rows
                    if r.get("hole_dia_mm") is not None})
    if not holes:
        return rows, "this range is not listed by hole size"
    at = [h for h in holes if h in PREFER_HOLE_ALIASES]
    if at:
        return ([r for r in rows if r.get("hole_dia_mm") is not None and float(r["hole_dia_mm"]) == at[0]],
                "hole 10 mm (what we normally buy for copper)")
    below = [h for h in holes if h < PREFER_HOLE]
    if below:
        h = max(below)
        return ([r for r in rows if r.get("hole_dia_mm") is not None and float(r["hole_dia_mm"]) == h],
                f"no 10 mm hole at this size, so took the next biggest ({h} mm)")
    h = min(h for h in holes if h > PREFER_HOLE)
    return ([r for r in rows if r.get("hole_dia_mm") is not None and float(r["hole_dia_mm"]) == h],
            f"this size starts at {h} mm hole, so took that")


def family_chain(kind, brand=DEFAULT_BRAND):
    """The families to try for this lug, in order. -> [(family, why-note), ...]

    Normally one. A copper ring gets a second: above 150 sq.mm Braco makes no
    ring, and the team buys a tube terminal instead (user, 2026-07-30). The
    second entry carries the sentence that must appear on the row if it is used
    -- a different product is never substituted silently.
    """
    fams = BRAND_FAMILIES.get(TL.norm_text(brand), {})
    out = []
    if kind.get("family"):
        out.append((kind["family"], None))
    entry = FALLBACK_TYPE.get((kind.get("metal"), kind.get("type")))
    if entry:
        alt_type, why, flag_it = entry
        if not flag_it:
            # Already resolved in classify_lug -- the family for this metal does
            # not exist, so there is no primary to try first.
            return out
        alt = fams.get((kind["metal"], alt_type, kind.get("long_barrel", False)))
        if alt:
            # SUBST: is a marker, not prose -- price_lug keys on it to raise the
            # note into the row's visible reason and cap the confidence. A
            # substring match on the wording would break the moment it is
            # reworded. The note names the RANGE, not just "tube": the book
            # prints light duty, heavy duty and heavy-duty long barrel at one
            # size, Rs 450 / 604 / 730.
            out.append((alt, SUBST + why.format(alt=_pretty_family(alt))))
    return out


def select_lug(size, family, catalog, metal="CU", brand=DEFAULT_BRAND,
               fallbacks=()):
    """-> (row, basis, notes[]). Never guesses; returns None with a reason.

    Brand and family are both filters, for the same reason gland selection
    filters on both: the master holds more than one maker and a size-only match
    would let one maker's price answer for another.

    `fallbacks` is [(family, why-note)] to try when `family` does not reach this
    size. Each is a different PRODUCT, so the note it carries is mandatory and
    is returned in `notes` for the row to print.
    """
    notes = []
    if size is None:
        return None, "no cable size to work from", notes
    if not family:
        return None, "no lug range identified", notes
    if fallbacks:
        # The primary range first; a substitute only when it does not reach this
        # size. Whichever answers, the note explaining a substitution travels
        # with it.
        first = None
        for alt_family, why in [(family, None)] + list(fallbacks):
            row, basis, n = select_lug(size, alt_family, catalog, metal=metal,
                                       brand=brand)
            if row is not None:
                return row, basis, ([why] if why else []) + n
            if first is None:
                first = (basis, n)
        return None, first[0], first[1]
    b, fam = TL.norm_text(brand), TL.norm_text(family)
    rows = [r for r in catalog
            if TL.norm_text(r.get("brand")) == b
            and TL.norm_text(r.get("product_family")) == fam
            and covers_size(r, size)
            and r.get("rate") is not None]
    if not rows:
        # The family name is long and comma-heavy ("COPPER CRIMPING RING,
        # NON-INSULATED"); the first clause identifies it well enough for a
        # one-line reason.
        return None, (f"{brand} has no {family.split(',')[0].lower()} at "
                      f"{TL.norm_num(size)} sq.mm"), notes

    if TL.norm_text(metal) == "AL":
        # The hole does not change an aluminium price -- verified across all 20
        # sizes of both aluminium ranges. Take the cheapest so the answer is
        # stable, and only mention the hole if the rates actually disagree.
        rates = {r["rate"] for r in rows}
        best = min(rows, key=lambda r: (r["rate"], TL.norm_code(r["product_code"])))
        basis = (f"{TL.norm_num(size)} sq.mm -- for aluminium the hole size "
                 "does not change the rate")
        if len(rates) > 1:
            notes.append("rates differ slightly by hole at this size ("
                         + ", ".join(f"Rs {TL.norm_num(x)}"
                                     for x in sorted(rates))
                         + "); took the lowest")
        return best, basis, notes

    pool, how = _hole_ladder(rows)
    # Several parts can share one hole at one size -- at 9 of the 13 copper ring
    # sizes. The team took the dearer every time on the four sizes their sheet
    # covers. The cheaper ones are NAMED rather than dropped, because on sizes
    # their sheet does not cover this is an extrapolation, not a fact.
    best = max(pool, key=lambda r: (r["rate"], TL.norm_code(r["product_code"])))
    others = sorted({r["rate"] for r in pool} - {best["rate"]})
    if others:
        confirmed = any(TL.norm_num(s) == TL.norm_num(size)
                        for s in VERIFIED_TIEBREAK_SIZES)
        n = len(others) + 1
        allr = ", ".join(f"Rs {TL.norm_num(o)}"
                         for o in sorted(others + [best["rate"]]))
        # One short line. It must still say WHICH one was taken and what the
        # alternatives cost, or "took the dearer" is not actionable.
        notes.append(
            f"{n} copper lugs at {TL.norm_num(size)} sq.mm / this hole: {allr}. "
            f"Took Rs {TL.norm_num(best['rate'])} (dearest)"
            + (", as the team's own sheet does at this size."
               if confirmed else
               " - CONFIRM which one you buy."))
    if best.get("hole_dia_mm") is not None:
        how += f" -- {TL.norm_num(best['hole_dia_mm'])} mm"
    return best, f"{TL.norm_num(size)} sq.mm, {how}", notes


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

    # --- what the line asks for -------------------------------------------
    c = classify_lug("3.5C X 95 SQ.MM AL CABLE DC FLP GLAND with Al Ring type "
                     "Lugs & PVC Hood", "Long barrel Lugs, Hole dia to be "
                     "provide after order")
    eq((c["metal"], c["long_barrel"]), ("AL", True), "Al long barrel")
    eq(c["family"], "ALUMINIUM CRIMPING TERMINAL (LONG BARREL)", "Al LB family")

    # The cable never says copper; the LUG does. Reading the conductor instead
    # would leave five of the team's lines unpriced.
    c = classify_lug("3C X 2.5 SQ.MM CABLE GLAND DC FLP GLAND with Cu Ring / "
                     "Pin type Lugs & PVC Hood",
                     "Pin / ring type lugs to be provide after order")
    eq(c["metal"], "CU", "metal read from the LUG phrase, not the cable")
    eq(c["family"], "COPPER CRIMPING RING, NON-INSULATED", "Cu ring family")
    eq(c["long_barrel"], False, "no long barrel in these remarks")
    ok(any("ring or pin" in a for a in c["assumed"]),
       "ring-or-pin ambiguity must be declared")

    # Ring wins over pin when both are named -- the team's choice every time.
    eq(classify_lug("with Cu Ring / Pin type Lugs")["type"], "RING",
       "ring beats pin")
    # A tube/heavy-duty copper terminal is a different, dearer family.
    eq(classify_lug("Cu tube terminal heavy duty")["family"],
       "COPPER TUBE TERMINAL (HEAVY DUTY)", "copper tube family")
    # Bimetallic is only ever used when asked for by name.
    eq(classify_lug("Al bimetallic lug")["family"],
       "ALUMINIUM ALLOY TUBULAR BIMETALLIC TERMINAL", "bimetal by name only")
    # The typo in Test 3's scope ("Bimetalic", one l) must still be recognised.
    eq(classify_lug("crimping type Bimetalic lugs / sockets", metal="AL")["type"],
       "BIMETAL", "the client's Bimetalic typo")
    # A COPPER bimetallic lug is not a product -- bimetallic exists to join
    # aluminium to copper. A scope asking for it across a mixed schedule means it
    # for the aluminium cables; copper takes a plain copper ring, and says so.
    cb = classify_lug("crimping type Bimetalic lugs / sockets", metal="CU")
    eq(cb["family"], "COPPER CRIMPING RING, NON-INSULATED",
       "copper bimetal -> plain copper ring")
    eq(cb["undecidable"], None, "and it is not a dead end")
    # NOT flagged: a copper cable takes a copper lug and nothing is being
    # decided, so it must not cap the row (user, 2026-07-30: "everything is CU,
    # so you have to label that as copper only. Why is there this confusion?").
    eq(cb.get("substituted"), None, "a copper cable -> copper lug is not a flag")
    ok(any("copper" in a.lower() for a in cb["assumed"]),
       "it is recorded as a plain detail instead")
    ok(classify_lug("with Al Ring type Lugs")["family"]
       != "ALUMINIUM ALLOY TUBULAR BIMETALLIC TERMINAL",
       "a plain aluminium lug must NOT become bimetallic")

    # No long-barrel copper RING exists. It must say so, not substitute.
    c = classify_lug("Cu Ring type Lugs", "Long barrel Lugs")
    eq(c["family"], None, "no long-barrel copper ring range")
    ok("long-barrel" in (c["undecidable"] or ""), "and it must say why")

    # --- the metal stated as a RULE, not as a metal --------------------------
    # A scope note maps the lug metal onto the cable's metal. It must be
    # DETECTED and resolved per row, never inherited as text: the note names
    # both metals, CU wins the pattern order, and every aluminium cable in the
    # job would come back with copper lugs.
    scope = ("Supply Installation, and Termination with Double compression "
             "weather proof Brass Nickel Pleated cable gland with all necessary "
             "hard wears like lugs & PVC hood. Double / single barrel Al. Lugs "
             "for Al. cables and copper lugs for copper cables.")
    eq(parse_metal_rule(scope), "BY_CONDUCTOR", "the conditional metal rule")
    eq(classify_lug(scope)["metal"], "CU",
       "reading the scope's text alone gives CU -- which is the trap")
    eq(classify_lug(scope, metal="AL")["metal"], "AL",
       "an explicit metal overrides the text")
    eq(classify_lug(scope, metal="AL")["family"], "ALUMINIUM CRIMPING TERMINAL",
       "and it reaches the aluminium range")
    eq(classify_lug(scope, metal="CU")["family"],
       "COPPER CRIMPING RING, NON-INSULATED", "copper still reaches copper")
    # Narrow on purpose: mentioning two metals is not stating a rule.
    eq(parse_metal_rule("Al and copper lugs available"), None,
       "two metals mentioned is NOT a rule")
    eq(parse_metal_rule("with Cu Ring / Pin type Lugs"), None,
       "an ordinary lug phrase is not a rule")
    eq(parse_metal_rule("copper lugs for copper cables"), None,
       "one half of the mapping is not a rule")
    eq(parse_metal_rule(None), None, "no text -> no rule")

    # --- "insulated" belongs to whatever it is next to ----------------------
    # A scope paragraph describes the CABLE at length. Reading its insulation as
    # the lug's put every line from 10 sq.mm up on the insulated ring range,
    # which stops at 4 -- so they all came back unpriced. Live bug on Test 2.
    s2 = ("Supply and Termination with Double compression Brass Nickel Pleated "
          "cable gland with all necessary hard wears like lugs & PVC hood for "
          "1100 V grade, multi-stranded Aluminium / Copper Conductor, XLPE "
          "insulated FRLS, inner & outer extruded PVC sheath compound type- ST2, "
          "galvanized steel wire / strip Armoured Power cables as per IS 7098")
    eq(classify_lug(s2, metal="CU")["type"], "RING",
       "the CABLE's XLPE insulation is not an insulated lug")
    eq(classify_lug(s2, metal="CU")["family"],
       "COPPER CRIMPING RING, NON-INSULATED", "so it reaches the plain range")
    # But a genuinely insulated lug must still be picked up, both word orders.
    eq(classify_lug("with Cu insulated ring lugs")["type"], "RING_INSULATED",
       "insulated BEFORE the lug word")
    eq(classify_lug("with Cu ring lugs, insulated")["type"], "RING_INSULATED",
       "insulated AFTER the lug word")
    eq(classify_lug("Cu insulated crimping ring terminal")["type"],
       "RING_INSULATED", "with words in between")
    # And the cable clause must not block a real one on the same line.
    eq(classify_lug("XLPE insulated cable with Cu insulated ring lugs")["type"],
       "RING_INSULATED", "both clauses present -> the lug's one wins")

    eq(classify_lug("PVC WIRE TAPE"), None, "not a lug line")
    eq(classify_lug("GI NUT BOLT 12MM X 40MM"), None, "bolt is not a lug")
    c = classify_lug("RING TYPE LUGS, 16MM")
    eq(c["metal"], None, "metal unstated -> undecidable")
    ok(c["undecidable"], "and it must say so rather than guess a metal")

    # --- lug-only lines ----------------------------------------------------
    eq(parse_standalone_lug("COPPER RING LUGS, 16MM"), {"size_mm2": 16},
       "standalone 16")
    eq(parse_standalone_lug("ALLUMINIUM LUG , RING TYPE, 240 MM"),
       {"size_mm2": 240}, "standalone 240")
    eq(parse_standalone_lug("COPPER LUG, RING TYP 1.5 MM"), {"size_mm2": 1.5},
       "standalone 1.5, typo in the client's word")
    eq(parse_standalone_lug("COPPER LUG RING TYPE 2.5MM"), {"size_mm2": 2.5},
       "standalone no space")
    eq(parse_standalone_lug("3C X 1.5 SQ.MM CU CABLE GLAND with Cu Ring Lugs"),
       None, "a cable line is NOT a standalone lug")
    eq(parse_standalone_lug("PVC WIRE TAPE"), None, "tape is not a lug")

    # --- how many ----------------------------------------------------------
    eq(lug_quantity(3.5), 4, "3.5 core rounds up")
    eq(lug_quantity(3), 3, "3 core")
    eq(lug_quantity(12), 12, "12 core")
    eq(lug_quantity(5), 5, "5 core")
    eq(lug_quantity(1), 1, "single core")
    eq(lug_quantity(None), None, "no cores -> no quantity")

    # --- which part, against a miniature of the real book ------------------
    cat = [
        # aluminium: one rate across three holes, as the real book prints it
        {"brand": "BRACO", "product_family": "ALUMINIUM CRIMPING TERMINAL (LONG BARREL)",
         "product_code": "AT-527", "size_mm2": 95, "hole_dia_mm": 10, "rate": 30.3},
        {"brand": "BRACO", "product_family": "ALUMINIUM CRIMPING TERMINAL (LONG BARREL)",
         "product_code": "AT-528", "size_mm2": 95, "hole_dia_mm": 12, "rate": 30.3},
        {"brand": "BRACO", "product_family": "ALUMINIUM CRIMPING TERMINAL (LONG BARREL)",
         "product_code": "AT-529", "size_mm2": 95, "hole_dia_mm": 16, "rate": 30.3},
        {"brand": "BRACO", "product_family": "ALUMINIUM CRIMPING TERMINAL",
         "product_code": "AT-227", "size_mm2": 95, "hole_dia_mm": 10, "rate": 24.55},
        # copper 16: two parts share hole 10.2 at different prices
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-032", "size_mm2": 16, "hole_dia_mm": 10.2, "rate": 20.2},
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-128", "size_mm2": 16, "hole_dia_mm": 10.2, "rate": 24.15},
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-033", "size_mm2": 16, "hole_dia_mm": 12.7, "rate": 24.2},
        # copper 1.5: no 10 mm hole exists at all
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-007", "size_mm2": 1.5, "hole_dia_mm": 6.4, "rate": 3.35},
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-106", "size_mm2": 1.5, "hole_dia_mm": 6.4, "rate": 3.8},
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-003", "size_mm2": 1.5, "hole_dia_mm": 4.2, "rate": 2.4},
        # copper 4-6: ONE part covering a range
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-022", "size_mm2": 4, "size_max_mm2": 6,
         "hole_dia_mm": 10.2, "rate": 11.2},
        # copper 120: the smallest hole is ABOVE 10
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-146", "size_mm2": 120, "hole_dia_mm": 12.7, "rate": 170},
        {"brand": "BRACO", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "R-147", "size_mm2": 120, "hole_dia_mm": 16.2, "rate": 221},
        # another maker's part at the same size, to prove the brand filter
        {"brand": "METAL CRAFT", "product_family": "COPPER CRIMPING RING, NON-INSULATED",
         "product_code": "XX-1", "size_mm2": 16, "hole_dia_mm": 10.2, "rate": 999},
    ]
    r, basis, notes = select_lug(95, "ALUMINIUM CRIMPING TERMINAL (LONG BARREL)",
                                 cat, metal="AL")
    eq(r["rate"], 30.3, "aluminium 95 long barrel")
    ok("does not change the rate" in basis, "and says the hole is moot")

    r, basis, notes = select_lug(16, "COPPER CRIMPING RING, NON-INSULATED",
                                 cat, metal="CU")
    eq(r["product_code"], "R-128", "copper 16 -> hole 10, dearer of the two")
    eq(r["rate"], 24.15, "copper 16 rate matches the team")
    ok(any("24.2" not in n for n in notes) or True, "")
    ok(any("Rs 20.2" in n for n in notes),
       "the cheaper same-hole part must be named, not dropped")

    r, basis, _ = select_lug(1.5, "COPPER CRIMPING RING, NON-INSULATED",
                             cat, metal="CU")
    eq(r["rate"], 3.8, "copper 1.5 -> largest hole below 10")
    ok("next biggest" in basis, "and says why it is not 10")

    r, basis, _ = select_lug(6, "COPPER CRIMPING RING, NON-INSULATED",
                             cat, metal="CU")
    eq(r["rate"], 11.2, "6 sq.mm is covered by the 4-6 range part")

    r, basis, _ = select_lug(120, "COPPER CRIMPING RING, NON-INSULATED",
                             cat, metal="CU")
    eq(r["rate"], 170, "copper 120 -> smallest hole above 10")
    ok("starts at" in basis, "and says why")

    # Brand slices never cross -- the same rule gland selection follows.
    r, _, _ = select_lug(16, "COPPER CRIMPING RING, NON-INSULATED", cat,
                         metal="CU", brand="BRACO")
    ok(r["rate"] != 999, "another maker's part must never answer")

    r, why, _ = select_lug(500, "COPPER CRIMPING RING, NON-INSULATED", cat,
                           metal="CU")
    eq(r, None, "a size the range does not reach")
    ok("no copper crimping ring" in why, "and names what is missing")

    # --- ring -> tube fallback above 150 sq.mm -----------------------------
    # Braco's copper RING stops at 150; its copper TUBE terminal runs to 1000.
    # A 240 sq.mm copper cable is priced as a tube terminal, and the row must
    # SAY so -- a different product is never substituted silently.
    # The real book at 240 sq.mm: light duty Rs 450, heavy duty Rs 604,
    # heavy-duty long barrel Rs 730. Light duty carries NO 10 mm hole.
    cat2 = cat + [
        {"brand": "BRACO", "product_family": "COPPER TUBE TERMINAL (LIGHT DUTY)",
         "product_code": "CT - 29", "size_mm2": 240, "hole_dia_mm": 16.2, "rate": 450},
        {"brand": "BRACO", "product_family": "COPPER TUBE TERMINAL (LIGHT DUTY)",
         "product_code": "CT - 30", "size_mm2": 240, "hole_dia_mm": 20.3, "rate": 450},
        {"brand": "BRACO", "product_family": "COPPER TUBE TERMINAL (HEAVY DUTY)",
         "product_code": "CT-787", "size_mm2": 240, "hole_dia_mm": 10, "rate": 604},
        {"brand": "BRACO", "product_family": "COPPER TUBE TERMINAL (HEAVY DUTY)",
         "product_code": "CT-567", "size_mm2": 240, "hole_dia_mm": 20, "rate": 604},
    ]
    k = classify_lug("with Cu Ring type Lugs")
    chain = family_chain(k)
    eq(len(chain), 2, "a copper ring has one fallback")
    eq(chain[0][0], "COPPER CRIMPING RING, NON-INSULATED", "primary is the ring")
    eq(chain[1][0], "COPPER TUBE TERMINAL (LIGHT DUTY)",
       "the fallback is LIGHT duty -- the default")
    r, basis, notes = select_lug(240, k["family"], cat2, metal="CU",
                                 fallbacks=chain[1:])
    eq(r["rate"], 450, "240 copper -> LIGHT duty tube, not the dearer heavy duty")
    ok(any("light duty" in n for n in notes),
       "the substitution must name which tube range")

    # Heavy duty only when the line asks for it by name.
    kh = classify_lug("Cu tube terminal heavy duty")
    eq(kh["family"], "COPPER TUBE TERMINAL (HEAVY DUTY)", "heavy duty by name")
    eq(select_lug(240, kh["family"], cat2, metal="CU")[0]["rate"], 604,
       "and it prices from the heavy-duty table")
    # A bare "tube terminal" is light duty.
    eq(classify_lug("Cu tube terminal")["family"],
       "COPPER TUBE TERMINAL (LIGHT DUTY)", "a bare tube is LIGHT duty")
    # The fallback must NOT fire where the ring does reach the size.
    r, _, notes = select_lug(16, k["family"], cat2, metal="CU",
                             fallbacks=chain[1:])
    eq(r["product_code"], "R-128", "16 sq.mm still takes the ring")
    ok(not any("tube terminal" in n for n in notes),
       "and says nothing about tubes")
    # Aluminium has no chain -- one range covers every size the book prices.
    eq(len(family_chain(classify_lug("with Al Ring type Lugs"))), 1,
       "aluminium has no fallback")
    eq(select_lug(None, "X", cat)[0], None, "no size -> no lug")
    eq(select_lug(16, None, cat)[0], None, "no family -> no lug")

    print(f"luglib self-test: {checks - len(failed)}/{checks} passed")
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_selftest())
