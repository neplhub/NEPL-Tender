"""validate_point_calc.py -- gate 3. Compare the engine against the team's own sheet.

    python validate_point_calc.py "<their Calculation sheet ... .xlsx>" [--tab WORKING]

Runs the engine on the team's OWN rate inputs, so any difference is the arithmetic
and nothing else -- not the price book, not a substitution. Every difference must be
explained; an unexplained one is a failure.

Keyed on the BOQ LINE NO., never on row position: the revisions drift by a row and
an off-by-one silently compares L-4 against L-5. Same lesson the panel costing and
gland skills document.
"""
from __future__ import annotations

import sys

import openpyxl

import mastersheet as MS
import pointcalc as PC
import pointlib as PL
import pwlib as PW

# Where the team's sheet is known to disagree with its own rule. Anything NOT in
# here that differs is an unexplained failure and fails the gate.
EXPLAINED = {
    ("L-4", "X"): "sell margin SUBTRACTED (=T-(T*W)); the rule adds it to purchase",
    ("L-5", "X"): "sell margin SUBTRACTED (=T-(T*W)); the rule adds it to purchase",
    ("L-6", "X"): "sell margin taken off MRP, ignoring the 15% purchase discount",
    ("L-4", "AA"): "inherits the X defect",
    ("L-5", "AA"): "inherits the X defect",
    ("L-6", "AA"): "inherits the X and T defects",
    ("L-4", "AD"): "inherits the X defect",
    ("L-6", "AD"): "inherits the X and T defects",
    ("L-4", "AU"): "inherits the X defect",
    ("L-5", "AU"): "inherits the X defect",
    ("L-6", "AU"): "inherits the X and T defects",
    ("L-4", "AV"): "inherits the X defect",
    ("L-5", "AV"): "inherits the X defect",
    ("L-6", "AV"): "inherits the X and T defects",
    ("L-6", "T"): "20 bends typed where floor(60/5)=12 -- the coupler count pasted twice",
    ("L-6", "V"): "inherits the T defect",
    # Z and AT are both built on V, so the T defect flows into the PURCHASE side
    # too -- exactly 272.00 on this line, not only into the sell side.
    ("L-6", "Z"): "inherits the T defect via V (purchase side)",
    ("L-6", "AT"): "inherits the T defect via V (purchase side)",
    ("L-1&2", "AA"): "lumpsum Y omitted (=X+S+M); every other row is Y+X+S+M",
    ("L-1&2", "AD"): "inherits the AA defect",
    ("L-5", "AD"): "cell is empty in their sheet; every other row carries AC+AA",

    # --- rev01 only: things REV_02 corrected, and the engine follows rev02 -----
    ("L-4", "T"): "rev01 typed 6 couplers for a 16 m run; rev02 corrected it to "
                  "5 = floor(16/3), and the engine follows rev02",
    ("L-4", "V"): "inherits the rev01 coupler count",
    ("L-4", "Z"): "inherits the rev01 coupler count (purchase side)",
    ("L-4", "AT"): "inherits the rev01 coupler count (purchase side)",
    ("L-6", "I"): "rev01 priced L-6's 4 sq.mm wire at the plain FR rate 112.78; "
                  "rev02 corrected it to FR-LSH 117.25, which is what the "
                  "description asks for",
    ("L-6", "K"): "inherits the rev01 wire-family error",

    # --- rev02 only: a typed quantity, reported and never matched -------------
    ("L-5", "T"): "rev02 types 3 couplers for a 12 m run where floor(12/3) is 4. "
                  "12 divides exactly, so no rounding explains it -- kept as the "
                  "rule says and reported, like L-6's 20 bends before rev02 fixed "
                  "them. OPEN WITH THE TEAM.",
    ("L-5", "V"): "inherits the rev02 typed coupler count",
    ("L-5", "Z"): "inherits the rev02 typed coupler count (purchase side)",
    ("L-5", "AT"): "inherits the rev02 typed coupler count (purchase side)",
}

COLS = ["I", "K", "M", "O", "Q", "S", "T", "V", "X", "Z", "AA", "AD",
        "AO", "AQ", "AS", "AT", "AU", "AV"]

# MARGIN ALWAYS is now the rule (user, 2026-07-30: "We have to consider margin
# always"). rev01 sold wire and switches at MRP LESS a discount, so every sell
# column and every total built on one differs from that sheet BY DESIGN. The
# purchase side still reconciles to the paisa, and that is what this gate now
# polices. Listed here rather than dropped so the change stays visible.
_MODEL_CHANGED = {"M", "AS", "AA", "AD", "AU", "AV"}
_MODEL_NOTE = ("margin-always: sell = purchase + margin, where rev01 took a "
               "discount off MRP -- a deliberate model change, not a defect")

# The team's own rate inputs, read off their WORKING tab's blocks.
LINES = [("L-3", PL.L3, None), ("L-4", PL.L4, None), ("L-5", PL.L5, None),
         ("L-6", PL.L6, "GI"), ("L-1&2", PL.L12, None)]


class _R:
    def __init__(self, mrp):
        self.mrp, self.code, self.make, self.basis, self.problem = mrp, "TEAM", "TEAM", None, None


class _T:
    def __init__(self, d):
        self._d = d

    def get(self, role):
        return self._d.get(role)

    def require(self, role, prefer_action=None):
        # One rate per role here, so nothing to prefer -- but the signature must
        # match the real tables (mastersheet.RateTable / partpicker.DerivedTable).
        r = self._d.get(role)
        return (r, None) if r else (None, f"{role} missing")


def find_line_rows(ws):
    """{line_no: row} from the sheet's own BOQ LINE NO. column."""
    out = {}
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, 1).value
        if v and str(v).strip().upper().startswith("L-"):
            out[str(v).strip()] = r
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = argv[1]
    wb = openpyxl.load_workbook(path, data_only=True)
    if "--tab" in argv:
        tab = argv[argv.index("--tab") + 1]
    else:
        # rev01 names it WORKING, rev02 names it W. Take whichever exists rather
        # than making every caller remember which revision they pointed at.
        tab = next((t for t in ("WORKING", "W") if t in wb.sheetnames),
                   wb.sheetnames[0])
    wv = wb[tab]

    # THE RATES COME FROM THE REFERENCE SHEET ITSELF where it has a master price
    # list tab (rev02's `M`), so this gate keeps testing the arithmetic and never
    # silently measures new code against a superseded revision's rates. rev01 has
    # no such tab -- its rates live in blocks at the top of WORKING -- so its
    # figures stay as literals below.
    mtab = next((t for t in wb.sheetnames if PW.norm_text(t) in ("M", "MASTER",
                 "MASTER PRICE LIST", "MASTERPRICINGSHEET")), None)
    if mtab:
        table = MS.load(path, sheet_name=mtab)
        print(f"rates      : {path} [{mtab}] -- {len(table)} roles")
    else:
        table = _T({
            "WIRE_FR_LSH_2.5": _R(76.0833), "WIRE_FR_LSH_4": _R(112.7778),
            # rev01's 106 was the MS rate all along; it was filed under LMS
            # because metal used to be substituted with PVC.
            "PIPE_MS": _R(106.0), "PIPE_LMS": _R(106.0), "PIPE_GI": _R(280.0),
            "SADDLE": _R(40.0), "BEND": _R(40.0), "JB_4WAY": _R(40.0),
            "COUPLER": _R(40.0), "SWITCH_6A_2WAY": _R(292.0),
            "PLATE_1M": _R(248.0), "BOX_1M": _R(170.0),
        })
        print(f"rates      : rev01 literals (no master price list tab in {path})")
    prof = PC.Profile(
        base={"lumpsum": 15.0},
        per_line={"L-6": {"pipe_purchase_disc": 0.56, "pipe_sell_margin": 0.40,
                          "access_purchase_disc": 0.15, "access_sell_margin": 0.0,
                          "switch_sell_margin": 0.45}},
        labour={"L-3": 1500, "L-4": 1380, "L-5": 850, "L-6": 2850, "L-1&2": 45})

    rowmap = find_line_rows(wv)
    exact = explained = unexplained = absent = 0
    print(f"{'line':7} {'col':4} {'engine':>13} {'their sheet':>13}  verdict")
    print("-" * 76)
    for ln, desc, pipe in LINES:
        spec = PL.build_spec(ln, desc, primary_length=30.0)
        if pipe:
            spec.conduit_grade = pipe
        row = PC.price_row(spec, table, prof)
        r = rowmap.get(ln)
        if not r:
            print(f"{ln:7} -- not found in their sheet")
            continue
        for col in COLS:
            got, theirs = row[col], wv[f"{col}{r}"].value
            if got is None and theirs is None:
                continue
            if theirs is None:
                key = (ln, col)
                if key in EXPLAINED:
                    explained += 1
                    print(f"{ln:7} {col:4} {got:13.2f} {'(empty)':>13}  "
                          f"EXPLAINED: {EXPLAINED[key]}")
                else:
                    absent += 1
                    print(f"{ln:7} {col:4} {got:13.2f} {'(empty)':>13}  "
                          f"absent in their sheet")
                continue
            if got is None:
                unexplained += 1
                print(f"{ln:7} {col:4} {'(none)':>13} {theirs:13.2f}  "
                      f"<<< UNEXPLAINED: engine produced nothing")
                continue
            if abs(got - theirs) < 0.01:
                exact += 1
                continue
            key = (ln, col)
            if col in _MODEL_CHANGED:
                explained += 1
                print(f"{ln:7} {col:4} {got:13.2f} {theirs:13.2f}  "
                      f"EXPLAINED: {_MODEL_NOTE}")
            elif key in EXPLAINED:
                explained += 1
                print(f"{ln:7} {col:4} {got:13.2f} {theirs:13.2f}  "
                      f"EXPLAINED: {EXPLAINED[key]}")
            else:
                unexplained += 1
                print(f"{ln:7} {col:4} {got:13.2f} {theirs:13.2f}  <<< UNEXPLAINED")

    print("\n" + "=" * 76)
    print(f"exact {exact}   explained {explained}   absent {absent}   "
          f"UNEXPLAINED {unexplained}")

    # A gate that compared nothing must NOT report PASS. These LINES are rev01's
    # (L-3 .. L-1&2); pointed at a sheet keyed H.1.1 / I.2.1 every line is "not
    # found", nothing is compared, and `unexplained == 0` reads as a clean pass.
    # Zero comparisons is a wrong reference, not agreement.
    if exact + explained + absent + unexplained == 0:
        print("GATE 3: FAIL -- nothing was compared. None of this gate's line "
              "numbers are in that sheet; it expects the rev01 workbook.")
        return 1
    print("GATE 3: PASS" if unexplained == 0 else "GATE 3: FAIL")
    return 0 if unexplained == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
