"""partpicker.py -- pick the ONE part the team buys, straight from the price book.

Phase 1, step 2-3 (user, 2026-07-30): "I will not give you the master price list. You
have to derive the items based on the description and get the pricing from the PDF."

The price book cannot be queried naively -- "fan regulator" returns 14 candidates
across finishes and module sizes. This module holds the RULES that cut that to one,
every one of them evidenced by a part the team actually bought on the Vadodara or the
earlier project sheet. Anything it cannot cut to one is returned as a REVIEW with the
candidates listed, never guessed.

    python partpicker.py "<point-wiring-master.xlsx>"     # gate: 26 known parts
"""
from __future__ import annotations

import re
import sys

import mastersheet as MS
import pwlib as PW

# The team buys the Myrius WHITE range -- every Legrand block on both sheets is
# headed "LEGRAND MYRIUS WHITE".
FINISH = "CLASSIC_WHITE"

# ...and the brand must be pinned SEPARATELY from the finish, because the finish
# stopped identifying it. Anchor's Roma Classic White landed in the book on
# 2026-08-03 carrying finish CLASSIC_WHITE too, so `FINISH` alone no longer cuts
# the pool to one maker -- and since every modular tie-break below falls back on
# "cheapest taken", Roma (the value range: a 4M box is Rs 121 against Legrand's
# Rs 226) would have silently become the quoted brand on every plate and box.
# WHICH BRAND TO QUOTE IS A COMMERCIAL DECISION, not a tie-break. Every rule and
# every golden anchor in this module is evidenced against a Legrand part the team
# actually bought, so Legrand stays the default and a second brand is opted into,
# never fallen into.
MODULAR_BRAND = "LEGRAND"


# This is BRAND SLICES NEVER CROSS -- the rule the panel and termination categories
# already state, which this picker was missing.
def _is_brand(rec, brand=None):
    return PW.norm_text(rec.get("brand")) == PW.norm_text(brand
                                                          or MODULAR_BRAND)


# Variants the team never buys on either project, and which otherwise leave four
# candidates where the book prints one plain part:
#   "Anti - Bacterial"  -- a separate premium range (a 1M plate is 278 vs 248)
#   "with Fan/Light Marking" -- pre-printed switches (230 vs 160)
# Excluded globally so a plain "modular switch" resolves to the plain part.
GLOBAL_EXCLUDE = [r"ANTI\s*-?\s*BACTERIAL", r'\bMARKING\b']
# Wire is quoted per metre off the 180 m coil on both projects.
WIRE_COIL_M = 180.0

_WANT = re.compile
# role -> (item_class, [must-match phrases], [must-NOT-match phrases], module_size)
# The phrases are matched against the printed description, which is the only thing
# that reliably identifies a Legrand part (the catalogue prefix does not).
RULES = {
    "SWITCH_6A":      ("SWITCH", [r"\b6A\b", r"1\s*WAY"], [r"INDICATOR", r"DP"], "1M"),
    "SWITCH_6A_2WAY": ("SWITCH", [r"\b6A\b", r"2\s*WAY"], [r"INDICATOR", r"DP"], "1M"),
    "SWITCH_16A":     ("SWITCH", [r"\b16A\b", r"1\s*WAY", r"INDICATOR"], [r"DP"], "1M"),
    # 100TPM 8.2.2.13 puts a 16A 1-way AND a 16A 2-way switch on one board.
    # Legrand prints both at 1M (679209 / 679210).
    "SWITCH_16A_2WAY": ("SWITCH", [r"\b16A\b", r"2\s*WAY"], [r"DP", r"INDICATOR"], "1M"),
    "SWITCH_DP":      ("SWITCH", [r"\b20A\b", r"\bDP\b", r"INDICATOR"], [], "2M"),
    "SOCKET_6A":      ("SOCKET", [r"\b6A\b", r"SHUTTER", r"3\s*PIN", r"ISI"],
                       [r"ANTI", r"16A"], "2M"),
    "SOCKET_16A":     ("SOCKET", [r"6\s*/\s*16A", r"SHUTTER", r"ISI"], [r"ANTI"], "2M"),
    "BELL_PUSH":      ("PUSH_BUTTON", [r"BELL\s*PUSH", r"1\s*WAY"], [r"INDICATOR"], "1M"),
    "FAN_REGULATOR":  ("FAN_REGULATOR", [r"100\s*WATT", r"ISI"],
                       [r"8\s*STEP", r"BLDC"], "2M"),
    # Data outlets -- Legrand prints them as RJ-45 / RJ-11 sockets
    "DATA_RJ45":      ("DATA_OUTLET", [r"RJ\s*-?\s*45"], [], "1M"),
    "DATA_RJ11":      ("DATA_OUTLET", [r"RJ\s*-?\s*11"], [], "1M"),
}
# Plates and boxes are picked purely by module size.
PLATE_CLASS, BOX_CLASS = "COVER_PLATE", "BOX_METAL_FLUSH"

# Precision fittings. The team's choice is evidenced on both projects:
#   bend    -> PRBL (LONG), not PRBN     (25mm 23.25 / 20mm 14.25)
#   coupler -> PCR <od> L, not PCR <od>  (20mm 6.50, not 6.25)
#   boxes   -> standard depth "<od><ways>L", deep only where no standard exists
CONDUIT_CODE = "PRCS{od}{grade}"
# METAL and FLEXIBLE conduit are in the book (Precision folios 13-14 and the
# flexible range), so they are PICKED, not substituted -- the same reversal
# CLAUDE.md records for MS/GI pipe. Each entry is the codes to try IN ORDER.
#
# The flexible PVC range holds three genuinely different products at one size --
# corrugated PVC (PCCL 25, 26.00), corrugated PP (PCFC 25, 17.00) and steel-wire
# reinforced PVC (PCWR 25, 104.00). A BOQ saying only "PVC flexible conduit"
# does not choose between them, so the plain corrugated PVC one is offered and
# the other two are reported as alternates rather than silently discarded.
SPECIAL_CONDUIT_CODES = {
    "GI":       (["PGIC {od}"], "G.I. conduit pipe"),
    "MS":       (["PMSC {od}"], "M.S. conduit pipe"),
    "FLEX_GI":  (["PGIFC {od}", "PGIFC{od}"], "galvanized steel flexible conduit"),
    "FLEX_PVC": (["PCCL {od}"], "corrugated PVC flexible conduit"),
}
FLEX_PVC_ALTERNATES = ["PCFC {od}", "PCWR {od}"]
# Each is a list of codes to try IN ORDER -- the range is not uniform across sizes.
# The coupler is the clearest case: at 20 mm the book prints PCR 20 (6.25) AND
# PCR 20 L (6.50) and the team buys the L; at 25 mm only PCR 25 exists.
FITTING_CODES = {
    "SADDLE": ["PRBS {od}"],
    "BEND": ["PRBL {od}"],                    # the LONG bend, on both projects
    "COUPLER": ["PCR {od} L", "PCR {od}"],
}
# A 2-way box carries a STYLE letter -- A(ngle) or S(through) -- and no plain
# "PRCB 202L" exists. Both styles are the same price, so either answers the team's
# undifferentiated "20mm 2 way JB"; the angle one is offered first and said so.
JB_CODES = ["PRCB {od}{ways}L", "PRCB {od}{ways}AL", "PRCB {od}{ways}SL"]
JB_DEEP_CODES = ["PRCB {od}{ways}DL", "PRCB {od}{ways}ADL", "PRCB {od}{ways}SDL"]
_GRADE = {"LMS": "L", "MMS": "M", "HMS": "H"}


class Pick:
    def __init__(self, role, rec=None, reason="", confidence=0, alternates=None):
        self.role = role
        self.rec = rec
        self.reason = reason
        self.confidence = confidence
        self.alternates = alternates or []

    @property
    def code(self):
        return self.rec.get("product_code") if self.rec else None

    @property
    def mrp(self):
        if not self.rec:
            return None
        v = self.rec.get("rate_per_m")
        if v in (None, ""):
            v = self.rec.get("rate")
        return MS.money(v)

    @property
    def description(self):
        return self.rec.get("description") if self.rec else None

    @property
    def make(self):
        return self.rec.get("brand") if self.rec else None

    @property
    def basis(self):
        return self.rec.get("price_basis") if self.rec else None

    @property
    def action_label(self):
        """The team's own `Action` wording: what kind of price this will be.

        A ROLE WITH NO PART IS NOT A PRICELIST ROW. "Pricelist" printed beside an
        empty Code and an empty MRP reads as *the list gave us this, and it costs
        nothing* -- the one reading every blank in this system exists to prevent.
        The book genuinely prices no 25 A socket, no modular MCB and no 19 mm GI
        pipe, so those are a vendor enquiry until somebody sources them, and the
        Action column is where the estimator sees that.
        """
        if getattr(self, "vendor", False) or self.rec is None:
            return "Vendor Inquiry"
        return "Pricelist"

    @property
    def needs_decision(self):
        """Does this item need a human before the list can be approved?

        A VENDOR item has no `rec` and never will -- no price list exists for it --
        but its rate is supplied per job, so it is decided, not open. Testing
        `rec is None` alone marks every vendor line as unresolved and buries the
        items that genuinely are.
        """
        if getattr(self, "vendor", False):
            return False
        return self.rec is None or self.confidence < 100

    def __repr__(self):
        return f"<Pick {self.role} {self.code} {self.mrp}>"


def _by_code(book, code):
    return book.get(PW.norm_code(code))


def _text(rec):
    return PW.norm_text(rec.get("description") or "")


def _plain(pats):
    """The match patterns as words, for a line a human reads.

    The reason text lands in the `Why this part` column of the master price list
    -- a deliverable the user reviews and signs off. Printing the pattern raw put
    a literal regex on that sheet ("matching \\b6A\\b, 1\\s*WAY"), which is our
    vocabulary leaking into theirs. Same rule the Reason cell follows everywhere:
    say it in plain words.
    """
    out = []
    for p in pats:
        t = re.sub(r"\\s\s*[*+?]?", " ", p)   # \s* / \s+ -> a space
        t = t.replace(r"\b", "").replace("-?", "-")
        t = re.sub(r"\s+", " ", t).strip()
        t = re.sub(r"\s*/\s*", "/", t)
        out.append(re.sub(r"\s*-\s*", "-", t))
    return ", ".join(out)


def pick_modular(book, role):
    """A Legrand modular part, by its printed description."""
    cls, musts, nots, mod = RULES[role]
    cands = []
    for rec in book.values():
        if rec.get("item_class") != cls or rec.get("finish") != FINISH:
            continue
        if not _is_brand(rec):
            continue
        if mod and PW.norm_text(rec.get("module_size") or "") != mod:
            continue
        t = _text(rec)
        if all(re.search(p, t) for p in musts) and not any(
                re.search(p, t) for p in nots + GLOBAL_EXCLUDE):
            cands.append(rec)
    if len(cands) == 1:
        return Pick(role, cands[0],
                    f"only {FINISH.lower().replace('_',' ')} {cls.lower()} matching "
                    f"{_plain(musts)} at {mod}", 100)
    if not cands:
        return Pick(role, None,
                    f"no {cls} in the book matches {_plain(musts)} at {mod}", 0)
    # more than one: take the cheapest and say so, listing the rest
    cands.sort(key=lambda r: MS.money(r.get("rate")) or 0)
    return Pick(role, cands[0],
                f"{len(cands)} candidates matched; cheapest taken -- CONFIRM", 60,
                [c.get("product_code") for c in cands[1:]])


def pick_plate_or_box(book, role):
    """PLATE_3M / BOX_8M -- picked by module size alone."""
    m = re.match(r"(PLATE|BOX)_(\d+)M$", role)
    if not m:
        return Pick(role, None, "not a plate or box role", 0)
    kind, mod = m.group(1), int(m.group(2))
    cls = PLATE_CLASS if kind == "PLATE" else BOX_CLASS
    exact, covering = [], []
    for rec in book.values():
        if rec.get("item_class") != cls:
            continue
        if not _is_brand(rec):
            continue
        if kind == "PLATE" and rec.get("finish") != FINISH:
            continue
        if any(re.search(p, _text(rec)) for p in GLOBAL_EXCLUDE):
            continue
        lo = MS.money(rec.get("module_min"))
        hi = MS.money(rec.get("module_max"))
        size = PW.norm_text(rec.get("module_size") or "")
        if size == f"{mod}M":
            exact.append(rec)
        elif lo is not None and hi is not None and lo <= mod <= hi:
            covering.append(rec)
    for pool, why in ((exact, "exact module size"),
                      (covering, "module range covers it")):
        if len(pool) == 1:
            return Pick(role, pool[0], f"{cls.lower()} at {mod}M ({why})", 100)
        if pool:
            pool.sort(key=lambda r: MS.money(r.get("rate")) or 0)
            return Pick(role, pool[0], f"{len(pool)} at {mod}M ({why}); cheapest "
                                       f"taken -- CONFIRM", 60,
                        [c.get("product_code") for c in pool[1:]])
    return Pick(role, None, f"no {cls.lower()} at {mod}M in the book", 0)


def pick_conduit(book, role, od):
    """PIPE_LMS / PIPE_MMS / PIPE_HMS at the job's conduit size."""
    grade = role.split("_", 1)[1] if "_" in role else "LMS"
    # A CONDUIT LINE carries its own size in the role (`PIPE_HMS_19`), because on
    # a schedule BOQ the size is part of what the line buys and one job-wide `od`
    # cannot serve four conduit sections listing 19 mm and 25 mm each. A point
    # line's role has no suffix and keeps using the job's `od`.
    m = re.match(r"([A-Z_]+?)_(\d+)$", grade)
    if m:
        grade, od = m.group(1), int(m.group(2))
    if grade in SPECIAL_CONDUIT_CODES:
        tmpls, what = SPECIAL_CONDUIT_CODES[grade]
        tried = []
        for tmpl in tmpls:
            code = tmpl.format(od=int(od))
            tried.append(code)
            rec = _by_code(book, code)
            if not rec:
                continue
            alts = []
            if grade == "FLEX_PVC":
                alts = [c for c in (t.format(od=int(od))
                                    for t in FLEX_PVC_ALTERNATES)
                        if _by_code(book, c)]
            note = ("; the book also prints " + ", ".join(alts) +
                    " at this size -- a different flexible range, CONFIRM"
                    if alts else "")
            return Pick(role, rec, f"{od} mm {what}, code {code}{note}",
                        90 if alts else 100, alts)
        return Pick(role, None,
                    f"no {od} mm {what} in the book (tried {', '.join(tried)})", 0)
    if grade not in _GRADE:
        return Pick(role, None, f"{grade} is not a PVC conduit grade", 0)
    code = CONDUIT_CODE.format(od=int(od), grade=_GRADE[grade])
    rec = _by_code(book, code)
    if rec:
        return Pick(role, rec, f"{od} mm {grade} PVC conduit, code {code}", 100)
    return Pick(role, None, f"no {od} mm {grade} conduit in the book (tried {code})", 0)


def pick_fitting(book, role, od):
    """SADDLE / BEND / COUPLER / JB_nWAY at the job's conduit size."""
    if role in FITTING_CODES:
        tried = []
        for tmpl in FITTING_CODES[role]:
            code = tmpl.format(od=int(od))
            tried.append(code)
            rec = _by_code(book, code)
            if rec:
                note = (" (the LONG bend -- the team's choice on both projects)"
                        if role == "BEND" else "")
                return Pick(role, rec, f"{od} mm {role.lower()}, code {code}{note}",
                            100)
        return Pick(role, None,
                    f"no {od} mm {role.lower()} (tried {', '.join(tried)})", 0)

    m = re.match(r"JB_(\d)WAY$", role)
    if not m:
        return Pick(role, None, "unknown fitting role", 0)
    ways = int(m.group(1))
    tried = []
    for tmpls, depth, conf in ((JB_CODES, "standard", 100),
                               (JB_DEEP_CODES, "deep", 75)):
        for tmpl in tmpls:
            code = tmpl.format(od=int(od), ways=ways)
            tried.append(code)
            rec = _by_code(book, code)
            if not rec:
                continue
            style = PW.norm_text(rec.get("box_style") or "")
            note = ""
            if depth != "standard":
                note = (" -- no standard-depth box at this size in the loaded "
                        "folios, the DEEP one is the only one printed; CONFIRM")
            elif style in ("ANGLE", "THROUGH"):
                note = (f" -- the {style.lower()} style; the through/angle pair are "
                        f"the same price, so the line's wording cannot separate them")
            return Pick(role, rec, f"{od} mm {ways}-way junction box, {depth} "
                                   f"depth, code {code}{note}", conf)
    return Pick(role, None,
                f"no {od} mm {ways}-way junction box in the book (tried "
                f"{', '.join(tried)}) -- the Precision excerpt is folios 02/05/07 "
                f"only, so it may be on a missing page", 0)


def pick_wire(book, role):
    """WIRE_FR_2.5 / WIRE_FR_LSH_1 -- family and size, off the 180 m coil."""
    m = re.match(r"WIRE_(FR_LSH|FR)_(\d+(?:\.\d+)?)$", role)
    if not m:
        return Pick(role, None, "not a wire role", 0)
    fam, size = m.group(1), float(m.group(2))
    cands = [r for r in book.values()
             if r.get("item_class") == "WIRE_SINGLE_CORE"
             and r.get("wire_family") == fam
             and MS.money(r.get("size_mm2")) == size
             and MS.money(r.get("coil_length_m")) == WIRE_COIL_M]
    if len(cands) == 1:
        fam_txt = "FR-LSH" if fam == "FR_LSH" else "plain FR"
        return Pick(role, cands[0],
                    f"{size:g} sq.mm {fam_txt}, {WIRE_COIL_M:g} m coil, "
                    f"rate per metre derived from the coil price", 100)
    if not cands:
        return Pick(role, None, f"no {size:g} sq.mm {fam} wire on a "
                                f"{WIRE_COIL_M:g} m coil in the book", 0)
    cands.sort(key=lambda r: MS.money(r.get("rate")) or 0)
    return Pick(role, cands[0], f"{len(cands)} candidates -- cheapest taken; CONFIRM",
                60, [c.get("product_code") for c in cands[1:]])


# Roles that are REAL modular items the loaded folios simply do not price. Named
# individually so a row says WHICH part is missing and why, instead of the
# engine's generic "no rule for role X" -- which reads as a bug in this picker
# rather than as a gap in the book. The distinction matters: one is ours to fix,
# the other is a question for the team. (Legrand's loaded folios are Myrius
# 234-241, which carry no MCBs at all, and the range prints no 25A socket.)
NO_LISTED_PART = {
    "SOCKET_25A": ("a 25 A socket -- Legrand's Myrius range prints 6 A, 6/16 A "
                   "and 16 A sockets only, so there is no 25 A part to quote. "
                   "The nearest is the 16 A 3-pin (679226); it is NOT the same "
                   "rating and is not substituted"),
    "MCB_DP_25A": ("a 25 A DP modular MCB -- the loaded Legrand folios (Myrius "
                   "234-241) carry no MCBs at all. Raise a vendor inquiry or "
                   "ingest the MCB folio"),
    "MCB_SP": ("a modular MCB -- the loaded Legrand folios carry no MCBs at all. "
               "Raise a vendor inquiry or ingest the MCB folio"),
}


def pick(book, role, od=25):
    """One role -> one part. `od` is the job's conduit size in mm."""
    if role in NO_LISTED_PART:
        return Pick(role, None, f"the price book prices no {NO_LISTED_PART[role]}", 0)
    if role in RULES:
        return pick_modular(book, role)
    if re.match(r"(PLATE|BOX)_\d+M$", role):
        return pick_plate_or_box(book, role)
    if role.startswith("PIPE_"):
        return pick_conduit(book, role, od)
    if role in FITTING_CODES or role.startswith("JB_"):
        return pick_fitting(book, role, od)
    if role.startswith("WIRE_"):
        return pick_wire(book, role)
    return Pick(role, None, f"no rule for role {role}", 0)


class DerivedRate:
    """One row of the generated master price list. Same shape mastersheet.Rate has,
    so the engine cannot tell where its rates came from."""

    def __init__(self, pick):
        self.role = pick.role
        self.description = pick.description
        self.code = pick.code
        self.mrp = pick.mrp
        self.make = pick.make
        self.action = "Pricelist"
        self.basis = pick.basis
        self.row = None
        self.remark = pick.reason
        self.confidence = pick.confidence
        self.alternates = pick.alternates
        self.problem = None if pick.rec is not None else pick.reason


class DerivedTable:
    """A rate table built from the price book alone -- no MasterPricingSheet."""

    def __init__(self, source):
        self.by_role = {}
        self.rows = []
        self.problems = []
        self.source = source

    def get(self, role):
        return self.by_role.get(role)

    def require(self, role, prefer_action=None):
        # `prefer_action` is accepted and ignored: a derived table holds exactly
        # one part per role, so there is nothing to prefer between. The signature
        # matches mastersheet.RateTable so the engine cannot tell them apart.
        r = self.by_role.get(role)
        if r is None:
            return None, f"{role} was never derived"
        if r.problem:
            return None, r.problem
        if r.mrp is None:
            return None, f"{role} ({r.code or r.description}) has no price"
        return r, None

    def __len__(self):
        return len(self.by_role)


class VendorRate:
    """A rate that came from a VENDOR INQUIRY, not from a price list.

    Some items have no published list at all -- Finolex wire on the PPMH sheet is
    the standing example (user, 2026-07-30: "we don't have the price list. This is
    the vendor inquiry"). The figure is supplied per job and carries `Vendor
    Inquiry` as its action, so nothing downstream can mistake it for a list price.
    """

    def __init__(self, role, rate, make="VENDOR", note=None):
        self.role = role
        self.description = f"{role.replace('_', ' ').title()} (vendor inquiry)"
        self.code = None
        self.mrp = rate
        self.make = make
        self.action = "Vendor Inquiry"
        self.basis = "VENDOR_QUOTE"
        self.row = None
        self.confidence = 100 if rate is not None else 0
        self.alternates = []
        self.remark = note or ("supplied by vendor inquiry -- no price list exists "
                               "for this item, so it is not a list price and must "
                               "not be discounted as one")
        self.problem = None if rate is not None else (
            f"{role} has no price list and no vendor rate was supplied -- "
            f"raise a vendor inquiry")


def build_table(book, roles, od=25, source="price book", vendor_rates=None,
                vendor_make=None):
    """The roles a job needs -> a rate table.

    A role listed in `vendor_rates` is taken from that quote and marked Vendor
    Inquiry; everything else is picked from the price book.
    """
    vendor_rates = vendor_rates or {}
    tbl = DerivedTable(f"{source} (derived, {od} mm conduit)")
    for role in sorted(roles):
        if role in vendor_rates:
            rate = VendorRate(role, vendor_rates[role],
                              make=vendor_make or "VENDOR")
            tbl.by_role[role] = rate
            tbl.rows.append(rate)
            tbl.problems.append(f"{role}: vendor inquiry rate "
                                f"{vendor_rates[role]} -- not from a price list")
            continue
        p = pick(book, role, od)
        rate = DerivedRate(p)
        tbl.by_role[role] = rate
        tbl.rows.append(rate)
        if rate.problem:
            tbl.problems.append(f"{role}: {rate.problem}")
        elif p.confidence < 100:
            tbl.problems.append(f"{role}: {p.reason}")
    return tbl


def build_table_from_approval(book, approval, vendor_rates=None, vendor_make=None):
    """The APPROVED item list -> a rate table.

    This is the default path (user, 2026-08-03): the item list is signed off first,
    and only then is a rate attached. So the approved `code` is BINDING -- each role
    is priced at the part the user approved, looked up fresh in the book for its
    current rate.

    If re-picking today would choose a different part, that is recorded as **drift**
    and reported; it is never silently applied. A picker that quietly re-decides
    after sign-off makes the sign-off worthless, and the change would land in a
    quote with nobody having seen it.
    """
    od = approval.get("conduit_od", 25)
    vendor_rates = dict(vendor_rates or {})
    tbl = DerivedTable(f"approved item list ({approval.get('proposed_on') or 'undated'})"
                       f", priced from {approval.get('book') or 'the price book'}")
    tbl.drift = []
    tbl.approved_roles = set()

    for item in approval.get("items", []):
        role = item.get("role")
        if not role:
            continue
        tbl.approved_roles.add(role)

        if role in vendor_rates:
            rate = VendorRate(role, vendor_rates[role], make=vendor_make or "VENDOR")
        elif item.get("action") == "Vendor Inquiry":
            # approved as a vendor inquiry but no rate supplied for this job
            rate = VendorRate(role, None, make=item.get("make") or "VENDOR")
        elif not item.get("code"):
            rate = DerivedRate(Pick(role, None, item.get("remark") or
                                    f"{role} was approved with no part chosen", 0))
        else:
            code = item["code"]
            rec = _by_code(book, code)
            if rec is None:
                rate = DerivedRate(Pick(role, None, f"approved code {code!r} is not "
                                        f"in the price book -- check the code", 0))
            else:
                rate = DerivedRate(Pick(role, rec, f"approved {code}"
                                        + (f" -- {item['remark']}"
                                           if item.get("remark") else ""),
                                        int(item.get("confidence") or 100),
                                        item.get("alternates") or []))
                fresh = pick(book, role, od)
                if fresh.code and PW.norm_code(fresh.code) != PW.norm_code(code):
                    tbl.drift.append(
                        f"{role}: approved {code}, but the picker now chooses "
                        f"{fresh.code} ({fresh.reason}) -- the approved part was "
                        f"used; re-propose if the change is wanted")

        tbl.by_role[role] = rate
        tbl.rows.append(rate)
        if rate.problem:
            tbl.problems.append(f"{role}: {rate.problem}")
    tbl.problems.extend(tbl.drift)
    return tbl


def missing_roles(table, roles):
    """Roles the BOQ asks for that the approval never covered.

    An approval built from an older BOQ silently leaves these unpriced, and an
    unpriced role is a blank cell -- which reads as free, not as missing.
    """
    approved = getattr(table, "approved_roles", None)
    if approved is None:
        return []
    return sorted(set(roles) - approved)


def collect_roles(specs):
    """Every role the job's lines will ask for."""
    roles = set()
    for s in specs:
        if s.point_type is None:
            # AN N/A LINE BUYS NOTHING. A scope note keeps whatever the parsers
            # read out of its prose -- 100TPM's "Supply, Installation, Testing &
            # commissioning of Modular switches, socket outlets..." is refused as
            # an item but still carried the SOP house 1 sq.mm default -- and the
            # wire leg was collected unguarded, so a `WIRE_FR_1` nobody asked for
            # went onto the master price list for approval. Only the pipe leg had
            # this guard; every leg needs it.
            continue
        if s.wire_role:
            roles.add(s.wire_role)
        # The earth is its own conductor at its own size, and `price_row` looks it
        # up by its own role -- so it has to be ON the list. Collecting only the
        # phase left `2 Wire x 2.5 sqmm with 1.5 mm earth wire` with no 1.5 item,
        # and the earth was then priced at the 2.5 rate with nothing said. A role
        # that gets priced and is not proposed is the drift this walk exists to
        # prevent; it just ran in the other direction.
        if s.earth_role:
            roles.add(s.earth_role)
        if s.point_type:
            # None where the line names no pipe -- an unanswered question must not
            # put a guessed item on the master price list.
            if s.pipe_role:
                roles.add(s.pipe_role)
        jb, sad, bnd, cpl, jb1 = s.fittings
        for role, qty in (("JB_4WAY", jb), ("SADDLE", sad), ("BEND", bnd),
                          ("COUPLER", cpl), ("JB_1WAY", jb1)):
            if qty:
                roles.add(role)
        for role, _q in s.switch_kit:
            roles.add(role)
    return roles


# --- gate: every part the team actually bought, on both projects -------------
# (role, od, expected code, expected rate). Read off THEIR sheets, never off this
# picker's own output.
GOLDEN = [
    # Legrand -- identical on both projects
    ("SWITCH_6A", 25, "6792 00", 160.0),
    ("SWITCH_6A_2WAY", 25, "6792 01", 292.0),
    ("SWITCH_16A", 25, "6792 11", 468.0),
    ("SWITCH_DP", 25, "6792 14", 838.0),
    ("SOCKET_6A", 25, "6792 35", 278.0),
    ("SOCKET_16A", 25, "6792 30", 592.0),
    ("BELL_PUSH", 25, "6792 20", 326.0),
    ("FAN_REGULATOR", 25, "6792 40", 1340.0),
    ("PLATE_1M", 25, "6795 01", 248.0),
    ("PLATE_2M", 25, "6795 02", 258.0),
    ("PLATE_3M", 25, "6795 03", 272.0),
    ("PLATE_4M", 25, "6795 04", 304.0),
    ("PLATE_6M", 25, "6795 06", 526.0),
    ("PLATE_8M", 25, "6795 08", 576.0),
    ("PLATE_12M", 25, "6795 12", 878.0),
    ("BOX_4M", 25, "6890 09", 226.0),
    ("BOX_6M", 25, "6890 10", 358.0),
    ("BOX_8M", 25, "6890 42", 416.0),
    # Precision at 25 mm (the earlier project)
    ("PIPE_LMS", 25, "PRCS 25L", 32.75),
    ("PIPE_MMS", 25, "PRCS 25M", 37.5),
    ("SADDLE", 25, "PRBS 25", 10.0),
    ("BEND", 25, "PRBL 25", 23.25),
    ("COUPLER", 25, "PCR 25", 8.0),
    ("JB_4WAY", 25, "PRCB 254L", 40.75),
    # Precision at 20 mm (Vadodara)
    ("PIPE_LMS", 20, "PRCS 20L", 23.75),
    ("PIPE_MMS", 20, "PRCS 20M", 26.5),
    ("SADDLE", 20, "PRBS 20", 8.0),
    ("BEND", 20, "PRBL 20", 14.25),
    ("COUPLER", 20, "PCR 20 L", 6.5),
    ("JB_2WAY", 20, "PRCB 202AL", 27.25),
    ("JB_3WAY", 20, "PRCB 203L", 30.0),
    ("JB_4WAY", 20, "PRCB 204L", 31.5),
]


def _gate(bookpath):
    book = MS.load_book(bookpath)
    ok = fail = 0
    for role, od, want_code, want_rate in GOLDEN:
        p = pick(book, role, od)
        got_code = PW.norm_code(p.code or "")
        good = got_code == PW.norm_code(want_code) and p.mrp is not None and \
            abs(p.mrp - want_rate) < 0.01
        if good:
            ok += 1
        else:
            fail += 1
            print(f"  FAIL {role} @{od}mm: got {p.code} / {p.mrp}, "
                  f"want {want_code} / {want_rate}  [{p.reason}]")
    print(f"partpicker golden anchors: {ok}/{ok + fail} passed")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(_gate(sys.argv[1]))
