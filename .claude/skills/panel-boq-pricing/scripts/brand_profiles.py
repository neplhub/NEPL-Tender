"""Per-brand pricing profiles for fill_panel_sheet.py.

The engine routes every costing row by its MAKE cell (via the master's
`makes` sheet) to ONE brand's catalog slice, then prices it with that brand's
profile:

- SCHNEIDER has a hand-built profile: the reference-prefix RULES, the
  ACB composition (resolve_acb + adders) and the frame-band step functions.
  All of it moved here VERBATIM from fill_panel_sheet.py -- behaviour is
  unchanged and the 19 golden anchors prove it.
- Every other brand with catalog rows gets the GENERIC profile: order-code
  lookup -> type-string match -> spec-field match, all against the master
  only. Confidence is capped when the pick rests on vision-ingested spec
  fields alone. Brand-specific refinements (a bespoke RULES table, an
  accessory frame function) can be added here later without touching the
  engine.

Per-slice partitioning preserves the old fence's safety property: a brand's
rules and references only ever see that brand's rows, so a ComPact-style
'C63...' regex can never match an ABB/Siemens 'C...' reference.

This module is NOT copied into panel-price-ingest (ingest is brand-generic
already); panellib.py remains the only copied-verbatim file.
"""
import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# ==========================================================================
# SCHNEIDER (moved verbatim from fill_panel_sheet.py)
# ==========================================================================
# How each Schneider item type is found in the catalog.
#   model_re     -- the reference family it must belong to
#   desc_re      -- matched against the catalog row's printed description
#   match        -- spec fields that must agree exactly
#   parent_frame -- the part is selected by the PARENT breaker's frame
#   parent_family-- ACB accessories and MCCB accessories are different parts;
#                   pick the range that matches the parent device
#   voltage      -- the catalog row states a voltage range the spec must fall in
SCHNEIDER_RULES = {
    "MCB": {"model_re": r"^A9N", "match": ["rating_a", "poles", "curve", "icu_ka"]},
    "CONTROL_MCB": {"model_re": r"^A9N",
                    "match": ["rating_a", "poles", "curve", "icu_ka"]},
    # trip_setting is what separates LV525343 (adjustable overload, Rs 53,380)
    # from LV525343FT (fixed thermal, Rs 45,240). A BOM rarely states it, so the
    # domain default (adjustable) is applied and called out in the remark.
    "MCCB": {"model_re": r"^(LV5|C\d)",
             "match": ["rating_a", "poles", "icu_ka", "trip_type"],
             "prefer": "trip_setting", "prefer_default": PL.DEFAULT_TRIP_SETTING},

    # These match against the row's OWN label (the text after the last '|'), not
    # the section heading above it -- the heading 'Spreaders & Phase Barriers'
    # sits on both, so matching the full string made every spreader look like a
    # phase barrier and vice versa.
    "EXTENDED_ROTARY_HANDLE": {"desc_re": r"extended rotary handle",
                               "parent_frame": True},
    "SPREADER_LINK": {"leaf_re": r"spreader", "parent_frame": True,
                      "match": ["poles"]},
    "PHASE_BARRIER": {"leaf_re": r"phase barrier", "parent_frame": True},
    "MOTOR_MECHANISM": {"desc_re": r"motor mechanism", "parent_frame": True,
                        "parent_family": True},

    # 29450 is the auxiliary contact itself. LV429451 is the SDE *adapter* and
    # 29452 is the low-level variant -- both sit under the same heading and would
    # otherwise outrank the part actually wanted.
    "AUX_CONTACT": {"desc_re": r"\bOF\b.*\bSD\b|auxiliary contact",
                    "exclude_re": r"adapter|low level|\blow\b",
                    "parent_family": True},
    "AUX_CONTACT_BLOCK": {"model_re": r"^LAE", "contacts": True},

    "UV_RELEASE": {"desc_re": r"under\s*voltage|undervoltage",
                   "parent_family": True, "voltage": True},
    "SHUNT_RELEASE": {"desc_re": r"shunt release|opening release",
                      "parent_family": True, "voltage": True},
    "CLOSING_COIL": {"desc_re": r"closing release|closing coil",
                     "parent_family": True, "voltage": True},
}

# Which catalog families belong to which parent device.
SCHNEIDER_ACB_FAMILY_RE = re.compile(r"EasyPact NW|MasterPact|MTZ", re.I)
SCHNEIDER_MCCB_FAMILY_RE = re.compile(r"CVS|NSX|ComPact", re.I)

# Schneider item types that this price list genuinely cannot price. Saying WHY
# beats a bare 'no match' -- the reviewer needs to know whether to hunt for a
# different list or query the reference.
SCHNEIDER_UNPRICEABLE = {
    "AUX_CONTACTOR": "TeSys control relays (CAE...) are not in this price list",
    "POWER_CONTACTOR": "Easy TeSys contactors (LC1E...) are not in this price "
                       "list; it carries only the TeSys D/Deca range, whose "
                       "references are printed incomplete (a coil-voltage code "
                       "must be appended), so no safe price can be derived",
    "MAIN_CONTACTOR": "see POWER_CONTACTOR - Easy TeSys (LC1E) not in this list",
    "STAR_CONTACTOR": "see POWER_CONTACTOR - Easy TeSys (LC1E) not in this list",
    "DELTA_CONTACTOR": "see POWER_CONTACTOR - Easy TeSys (LC1E) not in this list",
    "CAPACITOR_DUTY_CONTACTOR": "capacitor-duty contactor references in this "
                                "list are incomplete (coil-voltage code needed)",
    "MPCB": "MPCB range not ingested from this price list",
}


def resolve_acb(spec, catalog, adders):
    """ACB references are composed, not looked up.

        ENW  2      12       N          4       NW          6S
             frame  rating   breaking   poles   operation   trip unit

    The price tables print only the base 6S/2S trip variants; the metering trip
    units a real BOM asks for are published as arithmetic (+13,930 for 6A).
    """
    blank = {"model": "", "mrp": None, "conf": 0, "remark": ""}
    rating, poles = spec.get("rating_a"), spec.get("poles")
    if not rating or not poles:
        return dict(blank, remark="ACB rating/poles not stated - REVIEW")

    enw = [c for c in catalog
           if str(c.get("model_norm") or "").startswith("ENW")
           and PL.norm_num(c.get("rating_a")) == PL.norm_num(rating)
           and PL.norm_num(c.get("poles")) == PL.norm_num(poles)
           and _num(c.get("mrp"))]
    if not enw:
        return dict(blank, conf=0,
                    remark=f"no {rating:.0f}A {poles:.0f}P ACB priced in this "
                           "list - REVIEW")

    # 'EDO TYPE' in a BOM means electrically-operated draw-out -> the NW variant.
    want_op = "NW" if spec.get("edo") else "MW"
    pick = [c for c in enw if str(c.get("operation")) == want_op] or enw
    # Anchor on the TS6 series: it is the one whose metering trip units (6A/6E)
    # the panels actually specify, and the published adders are relative to 6S.
    base6 = [c for c in pick if str(c.get("trip_unit")) == "6S"]
    pick = base6 or sorted(pick, key=lambda c: _num(c["mrp"]))
    base = pick[0]

    add = [a for a in adders
           if str(a.get("base_suffix")) == str(base.get("trip_unit"))
           and str(a.get("target_suffix")) == "6A"]
    model, mrp = base["model"], _num(base["mrp"])
    remark = (f"composed from base reference {base['model']} "
              f"(p{base['source_page']}, Rs {mrp:,.0f})")
    if add:
        a = add[0]
        amt = _num(a["amount"])
        mrp = mrp + (amt if a["operation"] == "ADD" else -amt)
        model = model[:-2] + "6A"
        remark += (f" + Rs {amt:,.0f} for the 6A metering trip unit "
                   f"(p{a['source_page']})")

    icu = spec.get("icu_ka")
    if icu:
        remark += (f". WARNING: the BOM asks for {icu:.0f}kA but this price list "
                   f"carries only the N and C breaking series for ENW - the "
                   f"H-series reference in the old sheet is not in it. The ACB "
                   f"price must be confirmed with Schneider.")
    return {"model": model, "mrp": mrp, "conf": 40, "remark": remark}


def _schneider_frame(parent):
    """The accessory step function: parent rating -> NSX/NS or ENW frame."""
    return PL.frame_band(parent["spec"].get("rating_a"),
                         "ENW" if parent["item_type"] == "ACB" else None)


# ==========================================================================
# Per-brand gaps for the GENERIC profile (data facts about the ingested
# lists, verified against the master -- keep them honest, not exhaustive).
# Item types the brand's ingested list genuinely cannot price get a named
# reason; everything else goes down the generic ladder. Rows that are listed
# with a null MRP need NO entry -- the 40% listed-but-unpriced path answers
# them correctly.
# ==========================================================================
GENERIC_UNPRICEABLE = {
    "ABB": {
        "ACB": "Emax (E1.2/E2.2...) ACBs are not in the ingested ABB EP book "
               "(it carries Tmax XT up to XT7 only)",
        "CLOSING_COIL": "Emax ACB accessories are not in the ingested ABB EP "
                        "book",
        "MOTOR_MECHANISM": "Emax ACB accessories are not in the ingested ABB "
                           "EP book",
        "VFD": "drives are not in the ingested ABB EP book",
    },
}


# Type scoping for the generic spec-field fallback: which catalog rows are
# even the right KIND of part for this item type. Generic vocabulary (IEC
# terms + family words that appear in printed descriptions), NOT any brand's
# reference grammar -- brand references never appear here.
GENERIC_TYPE_HINTS = {
    "MCB": r"\bMCB\b|MINIATURE CIRCUIT",
    "CONTROL_MCB": r"\bMCB\b|MINIATURE CIRCUIT",
    "MCCB": r"\bMCCB\b|MOULDED CASE|\bTMAX\b|\bXT\d|\bFORMULA\b",
    "MPCB": r"\bMPCB\b|MANUAL MOTOR|\bMMS\b|\bMS\d",
    "POWER_CONTACTOR": r"\bCONTACTOR\b",
    "MAIN_CONTACTOR": r"\bCONTACTOR\b",
    "STAR_CONTACTOR": r"\bCONTACTOR\b",
    "DELTA_CONTACTOR": r"\bCONTACTOR\b",
    "AUX_CONTACTOR": r"CONTACTOR|CONTACTOR RELAY|CONTROL RELAY",
    "CAPACITOR_DUTY_CONTACTOR": r"CAPACITOR.*CONTACTOR|CONTACTOR.*CAPACITOR",
    "OLR": r"OVERLOAD RELAY|THERMAL OVERLOAD",
}


def get_profile(brand):
    """brand (canonical, upper) -> profile dict the engine understands."""
    if brand == "SCHNEIDER":
        return {
            "brand": "SCHNEIDER",
            "display": "Schneider",
            "kind": "schneider",
            "rules": SCHNEIDER_RULES,
            "unpriceable": SCHNEIDER_UNPRICEABLE,
            "acb_family_re": SCHNEIDER_ACB_FAMILY_RE,
            "mccb_family_re": SCHNEIDER_MCCB_FAMILY_RE,
            "acb_resolver": resolve_acb,
            "parent_frame": _schneider_frame,
        }
    return {
        "brand": brand,
        "display": brand,
        "kind": "generic",
        "rules": {},
        "unpriceable": GENERIC_UNPRICEABLE.get(brand, {}),
        "acb_family_re": None,
        "mccb_family_re": None,
        "acb_resolver": None,
        "parent_frame": lambda parent: None,
        "type_hints": GENERIC_TYPE_HINTS,
    }
