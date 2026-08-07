"""mastersheet.py -- read the team's MasterPricingSheet into a rate table.

The MasterPricingSheet is the RATE AUTHORITY for the calculation (user, 2026-07-30:
"the description and the master pricing sheet are the base"). The price book
(pricing/point-wiring-master.xlsx) keeps its MRPs current and traceable; it is not
queried at calculation time, because it cannot pin a part on its own -- asking it for
"fan regulator" returns 14 candidates across finishes.

Columns: Category | Sub-category | Description | Code | MRP | Action | Make | Remark

Three things about this sheet bite if you do not handle them:
  1. `Make` is written ONCE per block and inherited down (row 4 Legrand -> 10,
     18 Precision -> 25, 26 Havells -> 33). Read it per row and you get blanks.
  2. Descriptions are DUPLICATED across the Vendor Inquiry and Pricelist blocks --
     "25 mm Saddle" is there twice, at Rs 40 and Rs 10. Keying on the description
     alone silently picks whichever came last.
  3. A Code may not exist in the price book at all (`PRCB 251L` does not). That is a
     REVIEW, not a rate.
"""
from __future__ import annotations

import re
import sys

import openpyxl

import pwlib as PW

# --- the roles the calculation asks for -------------------------------------
# Wire and pipe roles are parameterised; the rest are fixed slots.
ROLE_SADDLE = "SADDLE"
ROLE_BEND = "BEND"
ROLE_COUPLER = "COUPLER"
ROLE_JB = "JB_{ways}WAY"
ROLE_WIRE = "WIRE_{family}_{size}"
ROLE_PIPE = "PIPE_{grade}"

# switch-block slots, in the sheet's own column order (AE..AN)
SWITCH_SLOTS = [
    ("BOX_1M", "AE"), ("BOX_3M", "AF"), ("PLATE_1M", "AG"), ("PLATE_3M", "AH"),
    ("SWITCH_6A", "AI"), ("SWITCH_16A", "AJ"), ("SOCKET_6A", "AK"),
    ("SOCKET_16A", "AL"), ("FAN_REGULATOR", "AM"), ("BELL_PUSH", "AN"),
]
# slots the sheet has no column for; they ride in the nearest free one and are
# named in the row's basis rather than being silently dropped
EXTRA_SLOTS = ["PLATE_2M", "BOX_2M", "SWITCH_DP", "SWITCH_6A_2WAY"]

ACTION_PRICELIST = "PRICELIST"
ACTION_VENDOR = "VENDOR INQUIRY"

_HDR_LABELS = {
    "category": {"CATEGORY"},
    "subcategory": {"SUB-CATEGORY", "SUB CATEGORY", "SUBCATEGORY"},
    "description": {"DESCRIPTION", "ITEM DESCRIPTION"},
    "code": {"CODE", "CAT NO.", "CAT NO"},
    "mrp": {"MRP", "RATE", "PRICE"},
    "action": {"ACTION"},
    "make": {"MAKE", "BRAND"},
    "remark": {"REMARK", "REMARKS", "NOTE", "NOTES"},
}

_MAKE_CANON = {
    "LEGRAND": "LEGRAND", "PRECISION": "PRECISION",
    "HAVELLS STANDARD": "HAVELLS", "HAVELLS": "HAVELLS",
}


def _canon_make(s):
    t = PW.norm_text(s or "")
    return _MAKE_CANON.get(t, t)


_MONEY_RE = re.compile(r"-?\d+(?:\.\d+)?")


def money(v):
    """A rate as a number, or None. PW.norm_num is a KEY normalizer and returns a
    string -- using it here silently turns every MRP into text."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = _MONEY_RE.search(str(v).replace(",", ""))
    return float(m.group(0)) if m else None


# --- description -> role ----------------------------------------------------
_WIRE_SIZE_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*SQ\.?\s*MM\b")
_PIPE_RE = re.compile(r"CONDUIT\s*\(\s*([A-Z]+)\s*\)")
_JB_RE = re.compile(r"\b([1-4])\s*WAY\s*JB\b")
_SADDLE_RE = re.compile(r"\bSADDLE\b")
_BEND_RE = re.compile(r"\bBEND\b")
_COUPLER_RE = re.compile(r"\bCOUPLER\b")

_WIRE_FAMILY = {"FRLS WIRE": "FR_LSH", "FR-LSH WIRE": "FR_LSH", "FRLSH WIRE": "FR_LSH",
                "FR WIRE": "FR"}

# fixed switch-block slots, matched on the description. Ordered: first match wins,
# so the more specific pattern must come first.
_SWITCH_PATTERNS = [
    ("FAN_REGULATOR", re.compile(r"\bFAN\s+REGULATOR\b|\bREGULATOR\b")),
    ("BELL_PUSH", re.compile(r"\bBELL\s*PUSH\b|\bPUSH\s*BUTTON\b")),
    # Any amperage: the SOP says 25A but Legrand's Myrius range has no 25A part,
    # so the team buys a 20A DP. Matching on "25A" alone finds nothing.
    ("SWITCH_DP", re.compile(r"\bDP\b.*\bSWITCH\b|\bSWITCH\b.*\bDP\b|\bDP\b")),
    ("SWITCH_16A", re.compile(r"\b16\s*A\b.*\bSWITCH\b")),
    ("SOCKET_16A", re.compile(r"\b(?:6/)?16\s*A\b.*\bSOCKET\b")),
    ("SOCKET_6A", re.compile(r"\b6\s*A\b.*\bSOCKET\b")),
    ("SWITCH_6A_2WAY", re.compile(r"\b6\s*A\b.*\bSWITCH\b.*\b2\s*WAY\b")),
    ("SWITCH_6A", re.compile(r"\b6\s*A\b.*\bSWITCH\b")),
]
# plates and boxes carry a module size; "1/2M" means the 1M-and-2M box
_PLATE_RE = re.compile(r"^(\d+)(?:/(\d+))?\s*M\b.*\bPLATE\b")
_BOX_RE = re.compile(r"^(\d+)(?:/(\d+))?\s*M\b.*\b(?:METAL\s*)?BOX\b")


def classify_role(description, subcategory=""):
    """Return the role this MasterPricingSheet row fills, or None.

    Returns a list -- one row can fill more than one slot: `1/2m metalbox` is both
    the 1M and the 2M box.
    """
    d = PW.norm_text(description or "")
    sub = PW.norm_text(subcategory or "")
    if not d:
        return []

    m = _PIPE_RE.search(d)
    if m:
        return [ROLE_PIPE.format(grade=m.group(1))]

    m = _JB_RE.search(d)
    if m:
        return [ROLE_JB.format(ways=m.group(1))]
    if _SADDLE_RE.search(d):
        return [ROLE_SADDLE]
    if _BEND_RE.search(d):
        return [ROLE_BEND]
    if _COUPLER_RE.search(d):
        return [ROLE_COUPLER]

    fam = _WIRE_FAMILY.get(sub)
    m = _WIRE_SIZE_RE.match(d)
    if m and fam:
        return [ROLE_WIRE.format(family=fam, size=PW.norm_num(m.group(1)))]

    for role, rx in _SWITCH_PATTERNS:
        if rx.search(d):
            return [role]

    for rx, tmpl in ((_PLATE_RE, "PLATE_{}M"), (_BOX_RE, "BOX_{}M")):
        m = rx.match(d)
        if m:
            sizes = [m.group(1)] + ([m.group(2)] if m.group(2) else [])
            return [tmpl.format(s) for s in sizes]
    return []


class Rate:
    """One priced part, pinned by the team."""

    __slots__ = ("role", "description", "code", "mrp", "make", "action",
                 "basis", "row", "remark", "problem", "category", "subcategory")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))

    @property
    def priced(self):
        return self.mrp is not None and self.problem is None

    def __repr__(self):
        return (f"<Rate {self.role} {self.code or '-'} "
                f"{'' if self.mrp is None else round(self.mrp, 4)} {self.make}>")


class RateTable:
    def __init__(self):
        self.by_role = {}       # role -> Rate  (Pricelist wins)
        self.all_by_role = {}   # role -> [Rate]  EVERY candidate, in sheet order
        self.rows = []          # every row read, in sheet order
        self.problems = []      # human-readable, one per unusable row
        self.source = None

    def get(self, role):
        return self.by_role.get(role)

    def require(self, role, prefer_action=None):
        """Return (rate, problem). Never raises -- a missing rate is a REVIEW.

        `prefer_action` picks a specific commercial row where the sheet carries
        more than one for a role. THE ACCESSORY MUST MATCH THE CONDUIT'S MATERIAL
        (2026-08-03): rev02's master price list lists `25 mm Saddle` twice -- once
        at 40 as a Vendor Inquiry and once at 10 as a Precision Pricelist row --
        and its MS-conduit lines take the 40. That is not a duplicate to be
        de-duplicated; it is the metal saddle beside the PVC one. Taking the
        Pricelist row for an MS run prices a PVC fitting against a metal pipe.
        """
        cands = self.all_by_role.get(role) or (
            [self.by_role[role]] if role in self.by_role else [])
        if not cands:
            return None, f"{role} is not on the master price list"
        r = None
        if prefer_action:
            want = PW.norm_text(prefer_action)
            usable = [c for c in cands
                      if PW.norm_text(c.action or "") == want and not c.problem
                      and c.mrp is not None]
            if usable:
                r = usable[0]
        if r is None:
            r = self.by_role.get(role) or cands[0]
        if r.problem:
            return None, r.problem
        if r.mrp is None:
            return None, f"{role} ({r.code or r.description}) is listed with no MRP"
        return r, None

    def __len__(self):
        return len(self.by_role)


def find_header(ws, max_scan=25):
    """Locate the header row by its labels. Never hardcode a row number."""
    best, best_row, best_n = None, None, 0
    for r in range(1, min(ws.max_row, max_scan) + 1):
        found, n = {}, 0
        for c in range(1, min(ws.max_column, 30) + 1):
            t = PW.norm_text(ws.cell(r, c).value or "")
            if not t:
                continue
            for key, labels in _HDR_LABELS.items():
                if t in labels and key not in found:
                    found[key] = c
                    n += 1
        if n > best_n:
            best, best_row, best_n = found, r, n
    if not best or "description" not in best:
        return None, None
    # The team's sheet puts `Make` a row ABOVE the other headers, so a single-row
    # scan finds every column except that one -- and Make then never inherits.
    # Sweep the neighbouring rows for any label still missing.
    for r in (best_row - 1, best_row + 1):
        if r < 1 or r > ws.max_row:
            continue
        for c in range(1, min(ws.max_column, 30) + 1):
            t = PW.norm_text(ws.cell(r, c).value or "")
            if not t:
                continue
            for key, labels in _HDR_LABELS.items():
                if t in labels and key not in best:
                    best[key] = c
    return best, best_row


# Tab names that ARE the master price list, and tab names that are certainly not.
# rev02 calls its master tab `M` and its calculation tab `W` -- a substring test
# for "MASTER" matches neither, so it silently fell through to sheet 0 (`W`) and
# read the CALCULATION as if it were a rate table. Nothing raised: every role came
# back missing and all nine rows priced REVIEW, which reads as "the master is
# incomplete" rather than "you are reading the wrong sheet".
_MASTER_TABS = {"M", "MASTER", "MASTERPRICELIST", "MASTERPRICINGSHEET",
                "MASTERPRICESHEET", "PRICELIST", "MASTERPRICE"}
_WORKING_TABS = {"W", "WORKING", "CALCULATION", "CALC"}


def _tabkey(name):
    return re.sub(r"[^A-Z0-9]", "", PW.norm_text(name or ""))


def _pick_master_tab(wb, path):
    """(worksheet, problem). Never guesses a calculation tab into a rate table."""
    keys = [(t, _tabkey(t)) for t in wb.sheetnames]
    for t, k in keys:
        if k in _MASTER_TABS:
            return wb[t], None
    for t, k in keys:
        if "MASTER" in k:
            return wb[t], None
    first, fkey = keys[0]
    if fkey in _WORKING_TABS:
        return None, (f"{path} has no master price list tab -- its tabs are "
                      f"{', '.join(wb.sheetnames)}, and {first!r} is a calculation "
                      f"tab. Name the rate tab M / MASTER, or pass --sheet.")
    return wb[first], None


def load(path, sheet_name=None, book=None):
    """Read a MasterPricingSheet into a RateTable.

    `book` is an optional catalog {code_norm: record} from the price book; when given,
    each Code is checked against it and its real `price_basis` attached.
    """
    wb = openpyxl.load_workbook(path, data_only=True)
    tbl_problem = None
    if sheet_name:
        ws = wb[sheet_name]
    else:
        ws, tbl_problem = _pick_master_tab(wb, path)
        if ws is None:
            tbl = RateTable()
            tbl.source = f"{path} [no master price list tab]"
            tbl.problems.append(tbl_problem)
            return tbl

    hdr, hrow = find_header(ws)
    tbl = RateTable()
    tbl.source = f"{path} [{ws.title}]"
    if not hdr:
        tbl.problems.append("no header row found (need at least a Description column)")
        return tbl

    # `Make` is written once per block -- carry it down (gotcha 1).
    # The team's sheet even puts the Make label a row above the others, so read the
    # column if it was found and simply inherit whatever non-empty value appears.
    make, category = "", None
    for r in range(hrow + 1, ws.max_row + 1):
        def cell(key):
            c = hdr.get(key)
            return ws.cell(r, c).value if c else None

        desc = cell("description")
        if desc is None or not str(desc).strip():
            continue
        # A new Category starts a new block, so the inherited Make STOPS here.
        # Without this, LEGRAND (stated once at the top) leaks down into the
        # Vendor Inquiry block below it, which has no make at all.
        cat = PW.norm_text(cell("category") or "")
        if cat and cat != category:
            category, make = cat, ""
        raw_make = cell("make")
        if raw_make and str(raw_make).strip():
            make = _canon_make(raw_make)

        code = (str(cell("code")).strip() if cell("code") is not None else "") or ""
        mrp = money(cell("mrp"))
        action = PW.norm_text(cell("action") or "") or ACTION_PRICELIST
        roles = classify_role(desc, cell("subcategory"))

        problem = None
        basis = None
        if book is not None and code:
            rec = book.get(PW.norm_code(code))
            if rec is None:
                problem = (f"code {code!r} is not in the price book -- "
                           f"check the code (row {r})")
            else:
                basis = rec.get("price_basis")
        if not roles:
            problem = problem or None  # unmapped rows are kept, just not routed

        for role in (roles or [None]):
            rate = Rate(role=role, description=str(desc).strip(), code=code or None,
                        mrp=mrp, make=make, action=action, basis=basis, row=r,
                        remark=cell("remark"), problem=problem,
                        category=cell("category"), subcategory=cell("subcategory"))
            tbl.rows.append(rate)
            if role is None:
                continue
            if problem:
                tbl.problems.append(f"{role}: {problem}")
            tbl.all_by_role.setdefault(role, []).append(rate)
            prev = tbl.by_role.get(role)
            if prev is None or _wins(rate, prev):
                tbl.by_role[role] = rate
    return tbl


def _wins(new, old):
    """Pricelist beats Vendor Inquiry; a priced row beats an unpriced one (gotcha 2)."""
    def rank(r):
        return (0 if r.problem else 1,
                1 if r.mrp is not None else 0,
                1 if r.action == ACTION_PRICELIST else 0)
    return rank(new) > rank(old)


def load_book(path):
    """The price book's live catalog, keyed by normalized product code."""
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb["catalog"]
    hdr = {PW.norm_text(c.value or ""): i for i, c in enumerate(ws[1], start=1)}
    hdr = {k: v for k, v in hdr.items() if k}
    out = {}
    ccol = hdr.get("PRODUCT_CODE_NORM") or hdr.get("PRODUCT_CODE")
    for r in range(2, ws.max_row + 1):
        code = ws.cell(r, ccol).value
        if not code:
            continue
        if PW.norm_text(ws.cell(r, hdr["SUPERSEDED"]).value or "") == "TRUE":
            continue
        out[PW.norm_code(code)] = {
            k.lower(): ws.cell(r, c).value for k, c in hdr.items()
        }
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        print("usage: mastersheet.py <workbook.xlsx> [--book <price-master.xlsx>] "
              "[--sheet NAME]")
        return 2
    path = argv[1]
    book = None
    sheet = None
    if "--book" in argv:
        book = load_book(argv[argv.index("--book") + 1])
    if "--sheet" in argv:
        sheet = argv[argv.index("--sheet") + 1]

    tbl = load(path, sheet_name=sheet, book=book)
    print(f"MasterPricingSheet: {tbl.source}")
    print(f"  {len(tbl.rows)} rows read, {len(tbl)} roles resolved\n")
    for role in sorted(tbl.by_role):
        r = tbl.by_role[role]
        mrp = "     -" if r.mrp is None else f"{r.mrp:10.4f}"
        flag = "  <<< " + r.problem if r.problem else ""
        print(f"  {role:22} {mrp}  {(r.code or '-'):12} {r.make:10} "
              f"{r.action:14} {r.description[:34]}{flag}")

    unmapped = [r for r in tbl.rows if r.role is None]
    if unmapped:
        print(f"\n  {len(unmapped)} row(s) not routed to a role:")
        for r in unmapped:
            print(f"    row {r.row}: {r.description[:60]}")
    if tbl.problems:
        print(f"\n  {len(tbl.problems)} problem(s):")
        for p in tbl.problems:
            print("    *", p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
