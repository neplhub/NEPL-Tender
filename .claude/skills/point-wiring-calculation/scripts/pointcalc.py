"""pointcalc.py -- the arithmetic. Spec + rate table + job profile -> one priced row.

Shared by the dry run and the writer so the two can never disagree -- the shape
`earthprice.py` and `glandprice.py` already use in this repo.

MARGIN ALWAYS (user, 2026-07-30: "We have to consider margin always"). Every sell
rate is the purchase rate plus a margin:

    purchase = MRP - MRP x purchase_disc
    sell     = purchase + purchase x sell_margin

There is no sell-side discount anywhere in this engine. The team's own sheets have
used both models across projects and they settled it: margin is the rule.

    python pointcalc.py     # self-test, reproduces the team's own five rows
"""
from __future__ import annotations

import sys

import mastersheet as MS      # for ACTION_VENDOR only; mastersheet imports no engine
import pointlib as PL

# The switch block's ten columns, AE..AN, in the sheet's order.
SWITCH_COLUMNS = [
    ("BOX_1M", "AE"), ("BOX_3M", "AF"), ("PLATE_1M", "AG"), ("PLATE_3M", "AH"),
    ("SWITCH_6A", "AI"), ("SWITCH_16A", "AJ"), ("SOCKET_6A", "AK"),
    ("SOCKET_16A", "AL"), ("FAN_REGULATOR", "AM"), ("BELL_PUSH", "AN"),
]
# Roles the team's grid has no column of its own for. They are still summed into
# AO -- the total is SUM(AE:AN) over what is present, and these ride in the
# nearest free slot with the substitution named in the row's basis.
#
# EVERY priced role MUST land in a column. AO is written as `=SUM(AE:AN)`, so a
# role with no column is added to the computed total and silently DROPPED by the
# sheet's own formula -- the report says one number and the workbook shows
# another. That is exactly what happened to RJ-45/11 (a 907.00 outlet vanishing
# into a box-plus-plate total). `check_columns()` is the guard.
SPILL_COLUMNS = {"SWITCH_6A_2WAY": "AI", "PLATE_2M": "AG", "BOX_2M": "AE",
                 "SWITCH_DP": "AJ",
                 # AN is the grid's flex slot: the team head it "6A Bell push MRP"
                 # on one job and "RJ-45/11" on the next. Whatever the job uses,
                 # the header follows the contents -- see pointfmt.an_label().
                 "DATA_RJ45": "AN", "DATA_RJ11": "AN"}


def switch_column(role):
    """The AE..AN column a switch-block role is written to, or None."""
    return dict(SWITCH_COLUMNS).get(role) or SPILL_COLUMNS.get(role)


def check_columns(roles):
    """Roles that would be summed into AO but written to no cell. Must be empty."""
    return sorted(r for r in roles if switch_column(r) is None)


# A run priced BY THE METRE rather than by the point -- the mains / sub-mains
# lines and the bare "25mm pipe" material line. They take the smaller lumpsum on
# every sheet that splits it.
MAIN_LINE_TYPES = frozenset({PL.MAIN_LINE, PL.MATERIAL_PIPE})

# Conduit roles that are METAL. They are priced from the master price list's own
# Vendor Inquiry rows (rev02: MS 106, GI 280) -- no PVC list covers them, and the
# team quotes them directly rather than substituting.
METAL_PIPE_ROLES = frozenset({"PIPE_MS", "PIPE_GI"})


def is_metal_pipe(role):
    """A metal pipe role, with or without the size suffix a conduit LINE carries
    (`PIPE_GI` on a point line, `PIPE_GI_19` on a conduit line -- see
    `Spec.pipe_role`). Tested by prefix so both spellings answer alike; a plain
    `in METAL_PIPE_ROLES` silently said "not metal" for every sized role and sent
    them down the PVC-substitution path."""
    if not role:
        return False
    return any(role == r or role.startswith(r + "_") for r in METAL_PIPE_ROLES)


class Profile:
    """The commercial inputs. Taken from the team's sheet as-is (user, 2026-07-30);
    changeable per job without touching the engine."""

    # Khilli / patti / tape. The SOP says "lumpsum 10-15 rupees".
    #
    # THE RUN-LENGTH BAND IS REFUTED (2026-08-03). It was read off one workbook;
    # the three REV_02 sheets contradict it and each other, and what they agree on
    # is a different shape entirely -- ONE figure for points and a smaller one for
    # mains lines, chosen per job:
    #
    #     PPMH rev01/rev02   points 15   mains 15   (1 m main line still 15)
    #     Test 1 REV_02      points 10   mains  5   (at 7.5, 4, 18 AND 10 m)
    #     Vadodara REV_02    points 10   mains  5   (at 6, 3 and 12 m)
    #
    # A band on length gets Test 1's 18 m and 10 m wrong (it would say 15), and
    # PPMH's 1 m main line wrong (it would say 10). Length does not predict it;
    # the job does. So it is a PROJECT INPUT with a point/mains split, defaulted
    # to the SOP's own range and always stated on the row.
    LUMPSUM_POINT = 15.0        # a wiring point
    LUMPSUM_MAIN = 15.0         # a mains / sub-mains run, priced per metre

    # MARGIN ALWAYS (user, 2026-07-30): every sell rate is the purchase rate plus a
    # margin. No sell-side discount anywhere -- a "sell discount off MRP" is not a
    # model this engine offers, because the team confirmed margin is the rule.
    DEFAULTS = {
        "wire_purchase_disc": 0.58, "wire_sell_margin": 0.35,
        "pipe_purchase_disc": 0.00, "pipe_sell_margin": 0.35,
        "access_purchase_disc": 0.00, "access_sell_margin": 0.35,
        "switch_purchase_disc": 0.60, "switch_sell_margin": 0.35,
    }

    def __init__(self, base=None, per_line=None, labour=None, vendor_rates=None,
                 vendor_make=None):
        # Items with no price list at all -- their rate comes from a vendor inquiry
        # and is passed per job, never stored (user, 2026-07-30).
        self.vendor_rates = vendor_rates or {}
        self.vendor_make = vendor_make
        self.base = dict(self.DEFAULTS)
        if base:
            self.base.update(base)
        self.per_line = per_line or {}
        # Labour is a PROJECT input, like the discounts and margins -- it is left
        # blank for the team to type, and the totals that depend on it are written
        # as live formulas over the empty cell (user, 2026-07-30).
        self.labour = labour or {}

    def get(self, line_no, key):
        over = self.per_line.get(line_no, {})
        if key in over:
            return over[key]
        return self.base[key]

    def lumpsum_for(self, line_no, length_m, point_type=None):
        """(amount, why). Per-line override > job figure > the point/mains default.

        `length_m` is no longer consulted -- see LUMPSUM_POINT above. It stays in
        the signature because every caller has it and a future job rule may want
        it; taking it and ignoring it is honest, silently keeping a refuted band
        was not.
        """
        over = self.per_line.get(line_no, {})
        if "lumpsum" in over:
            return over["lumpsum"], f"lumpsum {over['lumpsum']:g} stated for this line"
        is_main = point_type in MAIN_LINE_TYPES
        key = "lumpsum_main" if is_main else "lumpsum_point"
        if key in self.base:
            return self.base[key], (f"lumpsum {self.base[key]:g} for a "
                                    f"{'mains run' if is_main else 'point'}, "
                                    f"from the job inputs")
        if "lumpsum" in self.base:
            return self.base["lumpsum"], (f"lumpsum {self.base['lumpsum']:g}, "
                                          f"one figure for the whole job")
        amt = self.LUMPSUM_MAIN if is_main else self.LUMPSUM_POINT
        return amt, (f"lumpsum {amt:g} for a {'mains run' if is_main else 'point'} "
                     f"-- house default, not stated for this job; CONFIRM")

    def labour_for(self, line_no):
        return self.labour.get(line_no)


class PricedRow:
    """One WORKING row. `cells` holds every computed column by its letter."""

    def __init__(self, spec):
        self.spec = spec
        self.cells = {}
        self.notes = list(spec.notes)
        self.problems = []
        self.corrections = []
        self.status = spec.status
        self.confidence = spec.confidence
        # Every catalogue record this row actually priced against, so the row can
        # be checked as a whole -- against the make the BOQ asked for, at the end
        # of `price_row`. Recorded where the rate is FETCHED, so a leg added later
        # is covered without anyone remembering to add it here.
        self.parts_used = []

    def used(self, rec):
        if rec is not None:
            self.parts_used.append(rec)
        return rec

    def note(self, t):
        if t:
            self.notes.append(t)

    def problem(self, t):
        self.problems.append(t)
        self.status = "REVIEW"

    def cap(self, pct, why):
        """Lower the confidence to `pct` and say why. Never raises it -- a row
        already less certain for another reason must not be talked back up."""
        if self.confidence > pct:
            self.confidence = pct
            self.note(why)

    def __getitem__(self, k):
        return self.cells.get(k)

    def get(self, k, default=None):
        return self.cells.get(k, default)

    def __repr__(self):
        return (f"<PricedRow {self.spec.line_no} {self.status} "
                f"{self.confidence}% AU={self.cells.get('AU')}>")


def _rate(table, role, row, what):
    """A rate, or None with the reason recorded. Never zero for 'missing'."""
    if role is None:
        row.problem(f"{what}: nothing to look up")
        return None
    rec, prob = table.require(role)
    if prob:
        row.problem(f"{what}: {prob}")
        return None
    row.used(rec)
    return rec.mrp


def price_row(spec, table, profile):
    """Spec + rates + profile -> a fully computed WORKING row."""
    row = PricedRow(spec)
    c = row.cells
    ln = spec.line_no

    if spec.status == "N/A":
        row.status = "N/A"
        return row

    # A line can legitimately carry NO length -- a switch-socket point or a
    # multi-gang board is a board only, and the team leaves its wire, pipe and
    # fitting cells empty (Vadodara 22-e, 22-f, 27). Price the switch block alone
    # rather than calling the whole row a failure.
    n = spec.length_m
    board_only = not n and bool(spec.switch_kit)
    if board_only:
        row.note("board only -- the line states no run length, so no wire, conduit "
                 "or fittings are priced")

    # -- STEP 1-2: wire. Three conductors, each rate x length.
    # A conduit-only line carries no wire BY DESIGN, so an absent wire role is
    # the right answer there, not a problem: asking for one turned Adani's 4.7
    # ("Supply & laying of 20/25 mm diameter PVC conduit", 1,050 m) into a REVIEW
    # with its pipe and fittings correctly priced and sitting unused. Each leg
    # stands on its own -- the rule the switch block already follows.
    # A MATERIAL line buys exactly one thing, so every other leg is absent BY
    # DESIGN. `pipe_expected` is the mirror of the rule the conduit-only line
    # already had: 100TPM's 8.3 is 8,970 m of wire sold by the metre with the
    # conduit priced two sections further down, and asking it for a pipe raised
    # "this line names no pipe -- ASK which pipe to use" on a line that will
    # never name one, flooring an otherwise complete row to REVIEW.
    wire_expected = not board_only and spec.point_type not in (
        PL.MATERIAL_PIPE, PL.MATERIAL_BOX)
    pipe_expected = not board_only and spec.point_type not in (
        PL.MATERIAL_WIRE, PL.MATERIAL_BOX)
    wrate = _rate(table, spec.wire_role, row, "wire") if wire_expected else None
    erate = None
    if wrate is not None and n:
        rec = table.get(spec.wire_role)
        # The earth is its own conductor at its own size ("2.5X2C + 1.5X1C").
        # Where it differs from the phase and the table cannot price it, SAY SO --
        # falling through to the phase rate quietly prices a 1.5 earth at the 2.5
        # rate, which is a wrong number nobody can see. `_rate` records the reason.
        if spec.earth_role != spec.wire_role:
            erate = _rate(table, spec.earth_role, row, "earth wire")
            if erate is not None:
                row.note(f"earth priced at its own size, {table.get(spec.earth_role).code}"
                         f" @ {erate:.4f}/m")
        else:
            erate = wrate
    if wrate is not None and n and erate is not None:
        if spec.point_type == PL.MATERIAL_WIRE:
            # WIRE SOLD BY THE METRE IS ONE CONDUCTOR, NOT THREE.
            #
            # The three conductor columns exist because a POINT pulls a phase, a
            # neutral and an earth down one run, so its metres are counted once
            # and paid for three times. A wire LINE is the opposite: the BOQ's
            # quantity is already the total metres of single-core wire to be
            # supplied. 100TPM 8.3.2 is 7,970 m written that way, and filling all
            # three columns priced it as 23,910 m -- 606,000 rupees of wire that
            # nobody ordered, on a row that read 85% OK.
            #
            # Only the phase column is written, so `=D+F+H` still holds with F
            # and H genuinely empty.
            c["C"] = wrate
            c["D"] = wrate * n
            c["I"] = c["D"]
            row.note(f"wire by the metre: ONE conductor, not three -- the BOQ's "
                     f"quantity is already the total metres of single-core wire")
        else:
            c["C"] = c["E"] = wrate
            c["G"] = erate
            c["D"] = c["F"] = wrate * n
            c["H"] = erate * n
            # I MUST equal the written formula `=D+F+H`. Multiplying by a conductor
            # count instead silently disagrees with the sheet the moment a line is
            # not the usual three conductors.
            c["I"] = c["D"] + c["F"] + c["H"]
            if spec.conductors != 3:
                row.note(f"description states {spec.conductors} conductors; the "
                         f"grid has three conductor columns, so it is priced as "
                         f"three")
        c["J"] = profile.get(ln, "wire_purchase_disc")
        c["L"] = profile.get(ln, "wire_sell_margin")
        c["K"] = c["I"] - c["I"] * c["J"]
        c["M"] = c["K"] + c["K"] * c["L"]        # margin ON THE PURCHASE RATE
        row.note(f"wire {rec.code} @ {wrate:.4f}/m x {n:g} m x {spec.conductors} "
                 f"({rec.make}, {rec.basis or 'basis not recorded'})")

    # -- STEP 3: pipe.
    # A metal conduit is priced as metal where the master price list carries it
    # (a Vendor Inquiry row), and falls back to PVC only when it does not -- the
    # substitution is the fallback now, not the rule (2026-08-03).
    pipe_role, metal_fallback = spec.pipe_role, None
    if spec.pipe_unanswered and pipe_expected:
        # The line named no pipe and nobody has said which to use. Ask; do not
        # price a guess. `conduit_grade` in the job profile answers it.
        row.problem("conduit: this line names no pipe -- ASK which pipe to use, "
                    "then set `conduit_grade` in the job profile")
    if pipe_expected and is_metal_pipe(pipe_role) and \
            table.get(pipe_role) is None:
        metal_fallback = pipe_role
        pipe_role = "PIPE_" + PL.METAL_SUBSTITUTE
    prate = _rate(table, pipe_role, row, "conduit") if pipe_expected else None
    if prate is not None and n:
        rec = table.get(pipe_role)
        c["N"] = prate
        c["O"] = prate * n
        c["P"] = profile.get(ln, "pipe_purchase_disc")
        c["Q"] = c["O"] - c["O"] * c["P"]
        c["R"] = profile.get(ln, "pipe_sell_margin")
        c["S"] = c["Q"] + c["Q"] * c["R"]          # margin ADDED to purchase
        row.note(f"conduit {rec.code} @ {prate:g}/m x {n:g} m ({rec.make})")
        if metal_fallback:
            row.cap(75, f"the description asks for "
                        f"{metal_fallback.split('_',1)[1]} conduit and the master "
                        f"price list has no rate for it, so PVC "
                        f"{PL.METAL_SUBSTITUTE} is quoted instead -- add a vendor "
                        f"rate for it to price the metal")

    # -- STEP 4: fittings. THE ACCESSORY MATCHES THE CONDUIT'S MATERIAL: a metal
    # run takes the metal (Vendor Inquiry) saddle/bend/coupler/JB, a PVC run takes
    # the Precision ones. rev02 lists both and its MS lines use the metal set.
    prefer = (MS.ACTION_VENDOR if is_metal_pipe(spec.pipe_role)
              and metal_fallback is None else None)
    jb, sad, bnd, cpl, jb1 = spec.fittings
    want = [("JB_4WAY", jb), ("SADDLE", sad), ("BEND", bnd), ("COUPLER", cpl),
            ("JB_1WAY", jb1)]
    total, missing, parts = 0.0, [], []
    for role, qty in want:
        if not qty:
            continue
        rec, prob = table.require(role, prefer_action=prefer)
        if prob:
            missing.append(prob)
            continue
        row.used(rec)
        total += rec.mrp * qty
        parts.append(f"{qty}x {rec.code or role} @ {rec.mrp:g}")
    if missing:
        for m in missing:
            row.problem(f"fittings: {m}")
    elif not any(q for _r, q in want):
        # NO FITTINGS WANTED IS NOT ZERO FITTINGS COSTING ZERO. This branch used
        # to run unconditionally, so a row that asks for none -- a board, a coil
        # of wire, a length of flexible conduit -- got T = V = X = 0.00, and that
        # zero then propagated: AA summed a leg the row does not have and came
        # out 0.00, so 8.2.2.11 (whose 25 A MCB and 25 A socket the book cannot
        # price at all) reported a line total of ZERO instead of REVIEW.
        #
        # "Not priced" reading as "free" is the one failure every blank in this
        # engine exists to prevent, and here it was arriving through a total.
        row.note("no conduit fittings on this line")
    else:
        c["T"] = total
        c["U"] = profile.get(ln, "access_purchase_disc")
        c["V"] = c["T"] - c["T"] * c["U"]
        c["W"] = profile.get(ln, "access_sell_margin")
        c["X"] = c["V"] + c["V"] * c["W"]          # margin ADDED, not subtracted
        row.note("fittings: " + ", ".join(parts))

    # -- STEP 5-6: sundries and the totals without switches.
    if not board_only:
        c["Y"], why = profile.lumpsum_for(ln, n, spec.point_type)
        row.note("khilli/patti/tape " + why)
        if why.endswith("CONFIRM"):
            row.cap(90, "the sundries lumpsum was not stated for this job")
    # SUM THE LEGS THIS ROW ACTUALLY HAS -- the same rule `row_formulas` already
    # applies, and it has to be the same here or the computed value and the
    # formula written beside it disagree. Demanding all three legs left every
    # schedule-BOQ line with a priced component and NO TOTAL: 7,970 m of wire and
    # 1,650 m of conduit each carried its own rate and summed to nothing, which
    # reads as free rather than as costed.
    zt = [k for k in ("V", "Q", "K") if k in c]
    if zt:
        c["Z"] = sum(c[k] for k in zt)
    at = [k for k in ("X", "S", "M") if k in c]
    if at:
        c["AA"] = c.get("Y", 0.0) + sum(c[k] for k in at)  # lumpsum ALWAYS in
    # Labour is a project input. The cell is left BLANK and AD/AV are still wired
    # to it, so typing a labour figure completes the totals with no recalculation
    # of anything else.
    lab = profile.labour_for(ln)
    if lab is not None:
        c["AC"] = lab
        if "AA" in c:
            c["AD"] = c["AC"] + c["AA"]
    else:
        row.note("labour left blank for the project -- AD/AV are wired to it")

    # -- STEP 7: switches. AO = SUM(AE:AN), never a hand-typed subset.
    #
    # EACH LEG STANDS ON ITS OWN. This tested `not row.problems`, so a missing
    # CONDUIT or FITTING rate blanked the whole switch block -- AE..AS empty on a
    # row whose box, plate and switch were all priced at 100%. The conduit leg has
    # nothing to do with the switch leg, and the gland skill already settled the
    # same shape of question: a lug is priced independently of the gland, neither
    # leg may fail the other. Only a problem IN THE SWITCH KIT stops the switch
    # block; the totals that genuinely need the other legs (AT/AU) still guard on
    # their own keys in step 8, so an incomplete row stays incomplete there.
    ao, sw_parts, sw_missing = 0.0, [], []
    for role, qty in spec.switch_kit:
        rec, prob = table.require(role)
        if prob:
            row.problem(f"switch kit: {prob}")
            sw_missing.append(role)
            continue
        row.used(rec)
        col = switch_column(role)
        if col:
            c[col] = c.get(col, 0.0) + rec.mrp * qty
        ao += rec.mrp * qty
        sw_parts.append(f"{qty}x {rec.code or role} @ {rec.mrp:g}")
    if spec.switch_kit and not sw_missing:
        c["AO"] = ao
        c["AP"] = profile.get(ln, "switch_purchase_disc")
        c["AQ"] = ao - ao * c["AP"]
        c["AR"] = profile.get(ln, "switch_sell_margin")
        c["AS"] = c["AQ"] + c["AQ"] * c["AR"]    # margin ON THE PURCHASE RATE
        row.note("switches: " + ", ".join(sw_parts))

    # -- STEP 8: the totals with switches.
    # Same rule again, one row down. A BOARD-ONLY line has a switch block and
    # nothing else, so demanding the wire and pipe legs left 1,500 of 100TPM's
    # boards with their devices, plate and margin all priced and no line total
    # at all -- and AU is the column the quantity multiplies.
    # THE SWITCH LEG IS WHAT MAKES THESE COLUMNS MEAN ANYTHING -- they are headed
    # "with switches", and the team leaves all three EMPTY on a line that has no
    # switch (their L-1&2 sub-mains row). Summing whatever was present filled
    # them on every such line and disagreed with their own sheet in three cells.
    #
    # But within a row that DOES have a switch, sum the legs it has: a board-only
    # line is a switch block and nothing else, and requiring the wire and pipe
    # legs left 1,500 of 100TPM's boards with no line total at all -- and AU is
    # the column the BOQ quantity multiplies.
    if "AQ" in c:
        c["AT"] = sum(c[k] for k in ("AQ", "V", "Q", "K") if k in c)
    if "AS" in c:
        c["AU"] = sum(c[k] for k in ("X", "S", "M", "Y", "AS") if k in c)
        if "AC" in c:
            c["AV"] = c["AC"] + c["AU"]

    # -- THE MAKE THE BOQ ASKED FOR. Not a filter: the price book holds what it
    # holds, and a job still has to be quoted. But a row priced on a different
    # make is a commercial fact about the quote and must be visible on the row
    # rather than buried in a covering note. 100TPM asks for Wipro North West
    # switches and Polycab / Avocab / KEI wire; the book has Legrand and Havells.
    #
    # Capped at 90 rather than flagged as a problem: the PART is right and the
    # PRICE is a real list price, so the row is sound -- what is uncertain is
    # whether the client accepts the maker, which is the estimator's call and
    # exactly what a confidence below 100 is supposed to mark.
    if spec.stated_make:
        used = sorted({r.make for r in row.parts_used if r and r.make})
        wrong = [m for m in used
                 if PL.PW.norm_text(m) not in PL.PW.norm_text(spec.stated_make)]
        if wrong:
            # NOTED ALWAYS, capped separately. `cap` only writes its reason when
            # it actually lowers the score, so a row already at 80% for another
            # reason would have been silently substituted -- and "flag it on
            # every row" is precisely what was asked for. The note is the flag;
            # the cap is the score.
            row.note(f"the BOQ asks for {spec.stated_make} and there is no "
                     f"price list for it; priced on {', '.join(wrong)} instead "
                     f"-- CONFIRM the make is acceptable")
            row.cap(90, None)

    # -- THE FRONT PLATE the BOQ asked for. Same reasoning as the make above: the
    # loaded Legrand folios carry the Classic White plate only, so a clean-room
    # line calling for SS (304) is quoted on the white one and says so. A steel
    # plate is a different product at a different price, and 100TPM has 500 of
    # these boards -- an invisible substitution there is real money.
    if spec.plate_spec and any(
            r for r in row.parts_used
            if r and (r.role or "").startswith("PLATE_")):
        row.note(f"the BOQ asks for a {spec.plate_spec} front plate and the "
                 f"price book carries only the standard white one; priced on "
                 f"the standard plate -- CONFIRM, a {spec.plate_spec} plate is "
                 f"a different part at a different price")
        row.cap(90, None)

    if row.problems:
        row.status = "REVIEW"
    return row


# --- self-test: reproduce the team's own five rows --------------------------
class _FakeRate:
    def __init__(self, mrp, code="X", make="TEST", basis=None):
        self.mrp, self.code, self.make, self.basis = mrp, code, make, basis
        self.problem = None


class _FakeTable:
    """The team's OWN rate inputs, so the gate tests the arithmetic, not the book."""

    def __init__(self, rates):
        self._r = rates

    def get(self, role):
        return self._r.get(role)

    def require(self, role, prefer_action=None):
        # One rate per role in the fixture, so there is nothing to prefer -- but
        # the signature must match the real tables or the engine breaks here only.
        r = self._r.get(role)
        if r is None:
            return None, f"{role} is not on the master price list"
        return r, None


def _selftest():
    ok = fail = 0

    def chk(label, got, want, tol=0.01):
        nonlocal ok, fail
        good = got is not None and abs(got - want) < tol
        if good:
            ok += 1
        else:
            fail += 1
            print(f"  FAIL {label}: got {got}, want {want}")

    # the team's own numbers, off their WORKING tab. `PIPE_MS` at 106 is rev02's
    # own Vendor Inquiry rate for the MS conduit L-3/4/5 ask for -- it used to sit
    # under `PIPE_LMS` because metal was substituted with PVC.
    T = _FakeTable({
        "WIRE_FR_LSH_2.5": _FakeRate(76.0833), "WIRE_FR_LSH_4": _FakeRate(112.7778),
        "PIPE_MS": _FakeRate(106.0), "PIPE_GI": _FakeRate(280.0),
        "PIPE_LMS": _FakeRate(32.75),
        "SADDLE": _FakeRate(40.0), "BEND": _FakeRate(40.0),
        "JB_4WAY": _FakeRate(40.0), "COUPLER": _FakeRate(40.0),
        "SWITCH_6A_2WAY": _FakeRate(292.0), "PLATE_1M": _FakeRate(248.0),
        "BOX_1M": _FakeRate(170.0),
    })
    # The team's sheet types Rs 15 on EVERY row including the 1 m main line, so the
    # anchor pins it explicitly. That keeps this gate a test of the arithmetic, not
    # of the lumpsum rule -- which is tested separately below.
    prof = Profile(
        base={"lumpsum": 15.0},
        per_line={"L-6": {"pipe_purchase_disc": 0.56, "pipe_sell_margin": 0.40,
                          "access_purchase_disc": 0.15, "access_sell_margin": 0.0,
                          "switch_sell_disc": 0.45}},
        labour={"L-3": 1500, "L-4": 1380, "L-5": 850, "L-6": 2850, "L-1&2": 45})

    def build(ln, desc, primary=None, wire=None, pipe=None):
        s = PL.build_spec(ln, desc, primary_length=primary)
        if wire:
            s.wire_family = wire
        if pipe:
            s.conduit_grade = pipe
        return price_row(s, T, prof)

    # -- L-3: every column, against the team's sheet
    r = build("L-3", PL.L3)
    # purchase side -- still the team's own figures, to the paisa
    for col, want in (("C", 76.0833), ("D", 2282.499), ("I", 6847.497),
                      ("K", 2875.949), ("N", 106.0), ("O", 3180.0),
                      ("Q", 3180.0), ("T", 1840.0), ("V", 1840.0),
                      ("Y", 15.0), ("Z", 7895.949), ("AO", 710.0),
                      ("AQ", 284.0), ("AT", 8179.949)):
        chk(f"L-3 {col}", r[col], want)
    # sell side -- MARGIN ALWAYS: every sell rate is its purchase plus the margin
    for sell, purch, marg in (("M", "K", "L"), ("S", "Q", "R"), ("X", "V", "W"),
                              ("AS", "AQ", "AR")):
        chk(f"L-3 {sell} = {purch}x(1+{marg})", r[sell],
            r[purch] * (1 + r[marg]))
    chk("L-3 AA", r["AA"], r["Y"] + r["X"] + r["S"] + r["M"])
    chk("L-3 AD", r["AD"], 1500 + r["AA"])
    chk("L-3 AU", r["AU"], r["X"] + r["S"] + r["M"] + r["Y"] + r["AS"])
    chk("L-3 AV", r["AV"], 1500 + r["AU"])
    # 100 now (was 75): the line asks for MS conduit and rev02's master price list
    # carries an MS rate, so nothing is substituted and nothing is assumed. The 75
    # survives for a job whose master has no metal rate -- checked just below.
    chk("L-3 conf", r.confidence, 100)
    # ...and that fallback still works, still says so, and still caps at 75.
    no_metal = _FakeTable({k: v for k, v in T._r.items() if k != "PIPE_MS"})
    rf = price_row(PL.build_spec("L-3", PL.L3), no_metal,
                   Profile(base={"lumpsum": 15.0}))
    chk("L-3 falls back to PVC", rf["N"], 32.75)
    chk("L-3 fallback conf", rf.confidence, 75)
    chk("L-3 fallback says why",
        any("no rate for it" in nt for nt in rf.notes), True)
    if r.status != "OK":
        fail += 1
        print(f"  FAIL L-3 status: {r.status} {r.problems}")
    else:
        ok += 1

    def check_sell_model(r, label, labour=None):
        """MARGIN ALWAYS: every sell rate is its own purchase plus the margin, and
        every total is the sum of its parts. Asserting the RELATIONSHIP, not a magic
        number -- an expectation copied from the engine's own output proves nothing."""
        for sell, purch, marg in (("M", "K", "L"), ("S", "Q", "R"),
                                  ("X", "V", "W"), ("AS", "AQ", "AR")):
            if r[sell] is None:
                continue
            chk(f"{label} {sell} = {purch}x(1+{marg})", r[sell],
                r[purch] * (1 + r[marg]))
        if r["AA"] is not None:
            chk(f"{label} AA", r["AA"], r["Y"] + r["X"] + r["S"] + r["M"])
        if r["AU"] is not None:
            chk(f"{label} AU", r["AU"],
                r["X"] + r["S"] + r["M"] + r["Y"] + r["AS"])
        if labour is not None and r["AD"] is not None:
            chk(f"{label} AD", r["AD"], labour + r["AA"])
            if r["AV"] is not None:
                chk(f"{label} AV", r["AV"], labour + r["AU"])

    # -- L-4 and L-5: purchase side against their sheet, sell side by the model.
    #    T/V RE-ANCHORED TO REV_02 (2026-08-03): rev02 cut L-4's couplers from 6 to
    #    5, so its fittings total is 24 x 40 = 960 where rev01 typed 1000.
    r = build("L-4", PL.L4)
    for col, want in (("I", 3651.998), ("K", 1533.839), ("O", 1696.0),
                      ("T", 960.0), ("V", 960.0)):
        chk(f"L-4 {col}", r[col], want)
    check_sell_model(r, "L-4", 1380)

    # L-5 stays on rev01's 720 (18 x 40) BY THE RULE. rev02 types 680, i.e. 3
    # couplers for a 12 m run where floor(12/3) is 4 -- 12 divides exactly, so no
    # rounding explains it. Kept as the rule says and reported as a typed quantity,
    # the same treatment L-6's 20 bends got before rev02 corrected them.
    r = build("L-5", PL.L5)
    for col, want in (("I", 2738.999), ("K", 1150.379), ("O", 1272.0),
                      ("T", 720.0), ("V", 720.0)):
        chk(f"L-5 {col}", r[col], want)
    check_sell_model(r, "L-5", 850)

    # -- L-6: GI pipe, its own discounts, switches x2, bends by the rule (12)
    r = build("L-6", PL.L6, primary=30.0, pipe="GI")
    for col, want in (("C", 112.7778), ("I", 20300.0), ("K", 8526.0),
                      ("N", 280.0), ("O", 16800.0), ("Q", 7392.0),
                      ("T", 3680.0), ("V", 3128.0), ("AO", 1420.0),
                      ("AQ", 568.0)):
        chk(f"L-6 {col}", r[col], want)
    check_sell_model(r, "L-6", 2850)

    # -- L-1&2: the main line, WITH the lumpsum the team's sheet drops
    r = build("L-1&2", PL.L12)
    for col, want in (("I", 228.25), ("K", 95.865), ("O", 106.0),
                      ("T", 40.0), ("V", 40.0), ("Z", 241.865)):
        chk(f"L-1&2 {col}", r[col], want)
    check_sell_model(r, "L-1&2", 45)
    if r["AU"] is None and r["AO"] is None:
        ok += 1
    else:
        fail += 1
        print("  FAIL L-1&2 should carry no switch block")

    # -- the two commercial models must not be merged
    chk("margin ADDS on pipe", build("L-3", PL.L3)["S"], 4293.0)
    chk("margin ADDS on fittings", build("L-3", PL.L3)["X"], 2484.0)
    r = build("L-4", PL.L4)
    if r["X"] > r["V"]:
        ok += 1
    else:
        fail += 1
        print("  FAIL fittings sell below cost")

    # -- the lumpsum is a JOB INPUT with a point/mains split, NOT a length band
    #    (the band is refuted -- see Profile.LUMPSUM_POINT).
    live = Profile()
    chk("lumpsum ignores length 30", live.lumpsum_for("L-3", 30.0, PL.PRIMARY)[0], 15.0)
    chk("lumpsum ignores length 9", live.lumpsum_for("X", 9.0, PL.PRIMARY)[0], 15.0)
    chk("lumpsum ignores length 18", live.lumpsum_for("X", 18.0, PL.PRIMARY)[0], 15.0)
    chk("lumpsum default says CONFIRM",
        live.lumpsum_for("X", 18.0, PL.PRIMARY)[1].endswith("CONFIRM"), True)
    # Test 1 / Vadodara: points 10, mains 5 -- one job figure, not a band
    t1 = Profile(base={"lumpsum_point": 10.0, "lumpsum_main": 5.0})
    chk("job lumpsum point 7.5 m", t1.lumpsum_for("E.1.1", 7.5, PL.PRIMARY)[0], 10.0)
    chk("job lumpsum point 18 m", t1.lumpsum_for("E.1.3", 18.0, PL.PRIMARY)[0], 10.0)
    chk("job lumpsum point 10 m", t1.lumpsum_for("E.1.4", 10.0, PL.SECONDARY)[0], 10.0)
    chk("job lumpsum mains", t1.lumpsum_for("E.2.1", 1.0, PL.MAIN_LINE)[0], 5.0)
    chk("job lumpsum stated, no CONFIRM",
        t1.lumpsum_for("E.2.1", 1.0, PL.MAIN_LINE)[1].endswith("CONFIRM"), False)
    # PPMH: one figure for the whole job, mains included -- their 1 m main is 15
    ppmh = Profile(base={"lumpsum": 15.0})
    chk("one-figure job, point", ppmh.lumpsum_for("L-3", 30.0, PL.PRIMARY)[0], 15.0)
    chk("one-figure job, main", ppmh.lumpsum_for("L-1&2", 1.0, PL.MAIN_LINE)[0], 15.0)
    chk("lumpsum override wins",
        Profile(per_line={"L-3": {"lumpsum": 12.0}}).lumpsum_for(
            "L-3", 30.0, PL.PRIMARY)[0], 12.0)
    r = price_row(PL.build_spec("L-1&2", PL.L12), T, ppmh)
    chk("main line lumpsum", r["Y"], 15.0)
    chk("main line AA includes it", r["AA"], r["Y"] + r["X"] + r["S"] + r["M"])

    # -- labour is a project input: blank by default, and AD/AV wait on it
    r = price_row(PL.build_spec("L-3", PL.L3), T, live)
    if r["AC"] is None and r["AD"] is None and r["AA"] is not None:
        ok += 1
    else:
        fail += 1
        print(f"  FAIL labour should default blank, got AC={r['AC']} AD={r['AD']}")
    r = price_row(PL.build_spec("L-3", PL.L3), T, Profile(labour={"L-3": 1500}))
    chk("labour supplied flows to AD", r["AD"], r["AA"] + 1500)

    # -- a missing rate is REVIEW and blank, never zero
    r2 = price_row(PL.build_spec("L-9", PL.L3), _FakeTable({}), prof)
    if r2.status == "REVIEW" and r2["I"] is None and r2["T"] is None:
        ok += 1
    else:
        fail += 1
        print(f"  FAIL missing rate should be REVIEW+blank, got {r2.status} {r2['I']}")

    # -- a non-point line prices nothing at all
    r3 = price_row(PL.build_spec("X", "50x6mm copper earthing strip"), T, prof)
    if r3.status == "N/A" and not r3.cells:
        ok += 1
    else:
        fail += 1
        print("  FAIL non-point line should be N/A with no cells")

    print(f"pointcalc self-test: {ok}/{ok + fail} passed")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(_selftest())
