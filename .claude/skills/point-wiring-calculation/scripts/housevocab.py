"""housevocab.py -- the team's OWN wording for each role, and the master-list layout.

MEASURED off `Calculation sheet for point wiring_rev02.xlsx` [M] on 2026-08-03, the
same stance `pointfmt` takes for the WORKING tab: nothing here is invented. The
master price list we hand back has to read like the one they wrote, so a role's
Category / Sub-category / Description come from their sheet, not from prettifying
the role name (`Box 1M` is *their* "1/2m metalbox", and no rule generates that).

A role NOT in this table still gets a row -- see `describe()` -- because leaving a
needed item off the list is far worse than describing it in our own words. The row
says so, so nobody mistakes our phrasing for theirs.
"""
from __future__ import annotations

import re

# role -> (Category, Sub-category, Description) exactly as rev02 prints them,
# INCLUDING its double spaces ("1m  plate", "3m  plate") -- that is their file.
VOCAB = {
    "BEND": ("Pipe & accessories", "Pipe Accessories", "25mm bend"),
    "BOX_1M": ("Switch & accessories", "Switch-socket", "1/2m metalbox"),
    "BOX_2M": ("Switch & accessories", "Switch-socket", "1/2m metalbox"),
    "BOX_3M": ("Switch & accessories", "Switch-socket", "3m metal box"),
    "COUPLER": ("Pipe & accessories", "Pipe Accessories", "COUPLER"),
    "JB_1WAY": ("Pipe & accessories", "Pipe Accessories", "25mm 1 way JB"),
    "JB_4WAY": ("Pipe & accessories", "Pipe Accessories", "25mm 4 way JB"),
    "PIPE_GI": ("Pipe & accessories", "Pipe", "25mm conduit (GI)"),
    "PIPE_HMS": ("Pipe & accessories", "Pipe", "25mm conduit (HMS)"),
    "PIPE_LMS": ("Pipe & accessories", "Pipe", "25mm conduit (LMS)"),
    "PIPE_MMS": ("Pipe & accessories", "Pipe", "25mm conduit (MMS)"),
    "PIPE_MS": ("Pipe & accessories", "Pipe", "25mm conduit (MS)"),
    "PLATE_1M": ("Switch & accessories", "Switch-socket", "1m  plate"),
    "PLATE_2M": ("Switch & accessories", "Switch-socket", "2m plate"),
    "PLATE_3M": ("Switch & accessories", "Switch-socket", "3m  plate"),
    "SADDLE": ("Pipe & accessories", "Pipe Accessories", "25 mm Saddle"),
    "SWITCH_6A": ("Switch & accessories", "Switch-socket", "6A Switch 1Way 1M"),
    "SWITCH_6A_2WAY": ("Switch & accessories", "Switch-socket", "6A Switch 2Way 1M"),
    "WIRE_FR_1": ("Wire", "FR wire", "1 Sqmm"),
    "WIRE_FR_1.5": ("Wire", "FR wire", "1.5 Sqmm"),
    "WIRE_FR_2.5": ("Wire", "FR wire", "2.5 Sqmm"),
    "WIRE_FR_4": ("Wire", "FR wire", "4 Sqmm"),
    "WIRE_FR_LSH_1": ("Wire", "FRLS wire", "1 Sqmm"),
    "WIRE_FR_LSH_1.5": ("Wire", "FRLS wire", "1.5 Sqmm"),
    "WIRE_FR_LSH_2.5": ("Wire", "FRLS wire", "2.5 Sqmm"),
    "WIRE_FR_LSH_4": ("Wire", "FRLS wire", "4 Sqmm"),
}

# Their block order down the page: switches first, then the conduit run, then wire.
CATEGORY_ORDER = ["Switch & accessories", "Pipe & accessories", "Wire"]
SUB_ORDER = ["Switch-socket", "Pipe", "Pipe Accessories", "FRLS wire", "FR wire"]

# Their header row, in their order. `Make` sits in H with G left empty, and is
# written ONCE per make-block and inherited down -- `mastersheet.load` reads it
# that way, so writing it on every row would round-trip differently from theirs.
COLUMNS = ["Category ", "Sub-category", "Description", "Code", "MRP", "Action",
           None, "Make"]
TITLE = "POINT WIRING MATERIAL"

# What a role's make is when the picker has not resolved a part (an unpriced
# vendor line still belongs on the list, with its make named).
DEFAULT_MAKE = {"PIPE_MS": "Vendor", "PIPE_GI": "Vendor"}


def _fallback_desc(role):
    """Our own wording, for a role rev02 never printed. Deliberately plain."""
    if role.startswith("WIRE_"):
        fam, size = role.rsplit("_", 1)
        return f"{size} Sqmm"
    if role.startswith("PIPE_"):
        # THE SIZE IN THE TEXT MUST BE THE SIZE IN THE ROLE. A conduit LINE
        # carries its own size (`PIPE_HMS_19`), and the hardcoded 25 -- correct
        # back when one job had one conduit size -- printed "25mm conduit
        # (HMS_19)" on the master price list: a 19 mm pipe described as 25 mm,
        # on the sheet the estimator approves and orders from. The role knows
        # its own size; read it rather than restating a default beside it.
        grade = role.split("_", 1)[1]
        m = re.match(r"(.+?)_(\d+)$", grade)
        if m:
            return f"{m.group(2)}mm conduit ({m.group(1)})"
        return f"25mm conduit ({grade})"
    m = {"PLATE": "plate", "BOX": "metal box"}
    head, _, tail = role.partition("_")
    if head in m and tail.endswith("M"):
        return f"{tail.lower()} {m[head]}"
    return role.replace("_", " ").title()


def _fallback_cat(role):
    if role.startswith("WIRE_"):
        fam = "FRLS wire" if "FR_LSH" in role else "FR wire"
        return "Wire", fam
    if role.startswith("PIPE_"):
        return "Pipe & accessories", "Pipe"
    if role in ("SADDLE", "BEND", "COUPLER") or role.startswith("JB_"):
        return "Pipe & accessories", "Pipe Accessories"
    return "Switch & accessories", "Switch-socket"


def describe(role):
    """(category, subcategory, description, is_house_wording)."""
    if role in VOCAB:
        cat, sub, desc = VOCAB[role]
        return cat, sub, desc, True
    cat, sub = _fallback_cat(role)
    return cat, sub, _fallback_desc(role), False


def sort_key(role):
    cat, sub, desc, _ = describe(role)
    ci = CATEGORY_ORDER.index(cat) if cat in CATEGORY_ORDER else len(CATEGORY_ORDER)
    si = SUB_ORDER.index(sub) if sub in SUB_ORDER else len(SUB_ORDER)
    return (ci, si, desc)


def _selftest():
    ok = fail = 0

    def chk(label, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"  FAIL {label}: got {got!r}, want {want!r}")

    # their wording, including the double spaces that are really in their file
    chk("box 1M", describe("BOX_1M")[2], "1/2m metalbox")
    chk("plate 1M double space", describe("PLATE_1M")[2], "1m  plate")
    chk("MS conduit", describe("PIPE_MS")[2], "25mm conduit (MS)")
    # A conduit LINE carries its own size, and the text must agree with it.
    chk("19mm conduit says 19", describe("PIPE_HMS_19")[2], "19mm conduit (HMS)")
    chk("25mm conduit says 25", describe("PIPE_GI_25")[2], "25mm conduit (GI)")
    chk("flexible keeps its grade",
        describe("PIPE_FLEX_PVC_25")[2], "25mm conduit (FLEX_PVC)")
    chk("wire 2.5 FRLS", describe("WIRE_FR_LSH_2.5")[2], "2.5 Sqmm")
    chk("wire 2.5 FRLS sub", describe("WIRE_FR_LSH_2.5")[1], "FRLS wire")
    chk("wire 2.5 FR sub", describe("WIRE_FR_2.5")[1], "FR wire")
    chk("house flag set", describe("BOX_1M")[3], True)
    # a role they never printed still gets a row, flagged as our wording
    chk("unknown flagged", describe("PLATE_8M")[3], False)
    chk("unknown described", describe("PLATE_8M")[2], "8m plate")
    chk("unknown box", describe("BOX_6M")[2], "6m metal box")
    chk("unknown cat", describe("SOCKET_16A")[0], "Switch & accessories")
    chk("unknown wire", describe("WIRE_FR_LSH_6")[2], "6 Sqmm")
    chk("unknown wire sub", describe("WIRE_FR_LSH_6")[1], "FRLS wire")
    # block order: switches, then pipe, then pipe accessories, then wire
    order = sorted(["WIRE_FR_LSH_2.5", "SADDLE", "PIPE_MS", "SWITCH_6A"],
                   key=sort_key)
    chk("block order", order, ["SWITCH_6A", "PIPE_MS", "SADDLE", "WIRE_FR_LSH_2.5"])
    print(f"housevocab self-test: {ok}/{ok + fail} passed")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    import sys
    sys.exit(_selftest())
