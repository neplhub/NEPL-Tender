"""The pricing engine: a categorized BOQ sheet in, one answer per row out.

Shared by detect_gland_items.py (which prints) and fill_gland_columns.py
(which writes). Nothing here touches a file.

`price_sheet()` walks the rows, and `price_row()` produces exactly one verdict
per line. A row is only ever priced against the gland ranges -- lugs, tape,
clamps and the stopping plug come back N/A with the reason NAMED, because
silence is not zero.
"""
import os
import re
import sys

from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glandlib as GL  # noqa: E402
import luglib as LL  # noqa: E402
import termlib as TL  # noqa: E402

# The block written to the right of the client's/triage columns.
#
# SIX columns, shaped like the team's own working sheet (user, 2026-07-27):
# their gland group is Size / Rate / Disc / Net Rate, and we fill the first two
# and leave the commercial pair for them, plus a confidence and a reason.
#
# Everything else the engine knows -- the diameter it used and where it came
# from, the thread, the cheaper plain-diameter alternate -- goes INTO the
# reason text rather than into columns of its own. A wide block nobody reads is
# worse than a narrow one they do.
# The block reproduces `U1-PP-Gland-Lot-1 - Working.xlsx` COLUMN FOR COLUMN
# (user, 2026-07-30: "follow the formatting exactly as per the working of this
# sheet"). Two header rows -- a merged group band over a column row -- exactly
# as the team writes it:
#
#   |        Gland          |             Lug             |    Shroud     |Total|
#   | Size Rate Disc NetRate| Qty Rate Total Disc NetRate | Rate Disc Net |Rate |
#
# Three things about this layout are the TEAM's decision, not ours:
#   * the Lug group exists and is written EMPTY (user: "keep the lug section
#     blank for now"). Lug selection is a real choice we cannot make yet -- see
#     SKILL.md. An empty priced column is honest; omitting the group would
#     quietly change the shape of their sheet.
#   * Shroud has NO Size column. The team records only its rate. Which shroud it
#     is goes in the Reason, where it costs no width -- and it is fully
#     determined by the gland anyway.
#   * TWO discount columns, one for the gland and one for the shroud. Their own
#     sheet discounts them differently (0.45 vs 0.40), so folding them into one
#     would silently change a quotation.
#
# Confidence and Reason are OURS and have no counterpart on the team's sheet.
# They sit after Total Rate under their own band, so the Gland/Lug/Shroud/Total
# span is byte-for-byte theirs. They are not optional: "propose, don't assert"
# is the rule that keeps a confidently wrong gland from shipping.
#
# (group, header, kind). A group of "" means the header cell is merged
# VERTICALLY across both header rows, which is how the team writes Total Rate.
BLOCK = [
    ("Gland",  "Size",       "gland_size"),
    ("Gland",  "Rate",       "gland_rate"),
    ("Gland",  "Disc",       "gland_disc"),
    ("Gland",  "Net Rate",   "gland_net"),
    # Blank, but each keeps its own kind so it still carries the team's number
    # format. A Lug Rate column formatted General would render whatever they
    # type there unformatted -- "left for later" must not mean "left broken".
    ("Lug",    "Qty",        "lug_qty"),
    ("Lug",    "Rate",       "lug_rate"),
    ("Lug",    "Total Rate", "lug_total"),
    ("Lug",    "Disc",       "lug_disc"),
    ("Lug",    "Net Rate",   "lug_net"),
    ("Shroud", "Rate",       "shroud_rate"),
    ("Shroud", "Disc",       "shroud_disc"),
    ("Shroud", "Net Rate",   "shroud_net"),
    ("",       "Total Rate", "total"),
    ("Basis",  "Confidence", "conf"),
    ("Basis",  "Reason",     "reason"),
]
KINDS = [k for _, _, k in BLOCK]
COL = {k: i for i, k in enumerate(KINDS)}          # kind -> offset in the block
BLOCK_WIDTH = len(BLOCK)
assert len(set(KINDS)) == len(KINDS), "every column needs its own kind"

# Kinds this step creates but never fills -- the three discounts. They are the
# user's, supplied per job, and nothing here may put a number in them.
# (The Lug group was in this set until 2026-07-30, when the user gave the lug
# selection rule. It is priced now.)
BLANK_KINDS = {"gland_disc", "shroud_disc", "lug_disc"}

# The team's own number formats, lifted from their sheet rather than invented.
MONEY_FMT = '_ * #,##0.00_ ;_ * \\-#,##0.00_ ;_ * "-"??_ ;_ @_ '
PCT_FMT = "0%"
MONEY_KINDS = {"gland_rate", "gland_net", "shroud_rate", "shroud_net", "total",
               "lug_rate", "lug_total", "lug_net"}
PCT_KINDS = {"gland_disc", "shroud_disc", "lug_disc"}

# The group cell the writer finds an earlier run's block by. Generic headers
# like "Size"/"Rate"/"Disc" are NOT safe anchors -- a client sheet could easily
# carry a column called Rate -- so the anchor is the group band above them.
ANCHOR_GROUP = "Gland"

# Every DISTINCTIVE header this skill has ever written, so a re-run can find and
# clear an older block's whole span. Changing the column list must never leave
# orphaned columns from a previous shape stranded on the sheet still holding its
# numbers -- the block has been ten, six, nine and now fifteen columns wide.
#
# The current headers are NOT in this list: they are generic ("Size", "Rate",
# "Disc") because the team's sheet is, and matching those against a client sheet
# would be a real hazard. The current block is found by ANCHOR_GROUP instead.
LEGACY_HEADERS = [
    "Gland Type (auto)", "Cable OD (mm)", "OD Basis", "Gland Size (auto)",
    "Thread", "Gland Rate (list)", "Alternate Size", "Alternate Rate",
    "Gland Basis",
    # the 6-column cut
    "Gland Size", "Gland Rate", "Disc %", "Net Rate", "Gland Confidence",
    "Reason",
    # the 9-column cut that added the shroud
    "Shroud Size", "Shroud Rate", "Net Gland Rate", "Net Shroud Rate",
]
ALL_OUR_HEADERS = list(LEGACY_HEADERS)

# Column labels we accept for the inputs, matched on normalized text.
_DESC_LABELS = {"MATERIAL DESCRIPTION", "DESCRIPTION", "ITEM DESCRIPTION",
                "DESCRIPTION OF ITEM", "DESCRIPTION OF ITEMS"}
_CABLE_LABELS = {"CABLE DETAILS", "CABLE DETAIL"}
_SUBCAT_LABELS = {"SUB-CATEGORY", "SUBCATEGORY", "SUB CATEGORY"}
_SR_LABELS = {"SR NO", "SR. NO.", "SR.NO", "S.NO", "SNO", "SR NO."}
_CODE_LABELS = {"MATERIAL CODE", "ITEM CODE", "CODE"}

# Sub-categories the triage step uses for things this engine does not price.
# Naming the reason is the whole point -- "not priced" must never read as free.
#
# LUG and TERMINAL used to sit here, on the grounds that size + hole does not
# identify a lug. That WAS true and was the honest answer, but the user supplied
# the missing half on 2026-07-30 -- copper is bought on hole 10 -- so lugs are
# priced now and the guard had to come off. The triage step labels 9 rows of the
# first job "Lug", and with the guard in place not one of them would price.
#
# Ferrules stay: they are end sleeves, sized on conductor and barrel length, and
# nobody has given a selection rule for them.
_NOT_OURS = {
    "FERRULE": "ferrule -- in the Braco book; selection rule not given yet",
}


_REF_RE = re.compile(r"^=\+?\$?([A-Z]{1,3})\$?(\d+)$")


def resolve_refs(values, formulas):
    """Fill cells whose cached value is missing but whose formula is a plain
    same-sheet reference (`=B451`, `=+B451`, `=$B$451`).

    A workbook last saved by openpyxl carries NO cached values -- so a
    termination line written `=+B451` (pointing at the cable line above it)
    reads as blank, and the whole 8.2 block of DISTRIBUTION BOQ-R2 came back
    "not a gland" after the cable step had re-saved the file (2026-12-04).
    Only bare references are followed; anything with arithmetic stays blank.
    """
    from openpyxl.utils import column_index_from_string

    def val(r, c, depth=0):
        v = values[r][c] if r < len(values) and c < len(values[r]) else None
        if v is not None or depth > 10:
            return v
        f = formulas[r][c] if r < len(formulas) and c < len(formulas[r]) else None
        m = _REF_RE.match(f) if isinstance(f, str) else None
        if not m:
            return None
        return val(int(m.group(2)) - 1, column_index_from_string(m.group(1)) - 1,
                   depth + 1)

    return [[val(r, c) for c in range(len(row))] for r, row in enumerate(values)]


def find_block(grid, hdr_row):
    """Where an earlier run's block starts. -> (start_col, span) or (None, None).

    Two ways, because the block has changed shape four times:
      * the CURRENT layout is found by its group band -- the `Gland` cell in the
        row ABOVE the column headers. Its own column headers are generic
        ("Size", "Rate", "Disc") and matching those against a client sheet would
        be a real hazard, so they are never used as an anchor.
      * older layouts are found by their distinctive headers, which sat on the
        header row itself.
    """
    if hdr_row > 0:
        band = grid[hdr_row - 1]
        hit = [c for c, v in enumerate(band)
               if TL.norm_text(v) == TL.norm_text(ANCHOR_GROUP)]
        if hit:
            return min(hit), (min(hit), min(hit) + BLOCK_WIDTH - 1)
    ours = {TL.norm_text(h) for h in ALL_OUR_HEADERS}
    hit = [c for c, v in enumerate(grid[hdr_row]) if TL.norm_text(v) in ours]
    if hit:
        return min(hit), (min(hit), max(hit))
    return None, None


def _is_texty(v):
    """Real prose -- not an item number, not a unit token."""
    if not isinstance(v, str):
        return False
    s = v.strip()
    return len(s) >= 8 and any(ch.isalpha() for ch in s)


# Deliberately broad. This vocabulary is only a SANITY BAR on the inferred
# layout, never a classifier -- it decides whether the tab is tabular enough to
# read at all, and every real decision is still made by the engine off the
# description. A termination line is "Nos", but an extract pasted out of a
# larger tender carries whatever the parent BOQ used.
_UNIT_TOKENS = {"NOS", "NO", "NOS.", "NO.", "EACH", "EA", "SET", "SETS",
                "PCS", "PC", "PAIR", "LOT", "MTR", "MTRS", "M", "RM",
                "KG", "KGS", "SQM", "LM"}


def _is_unit_token(v):
    return TL.norm_text(v).replace(" ", "").rstrip(".") in \
        {t.rstrip(".") for t in _UNIT_TOKENS}


def _infer_header(grid):
    """No labelled header row at all -- infer the columns from the shape.

    A BOQ section pasted out of a larger tender arrives with no header at all:
    this tender's per-category extracts (End-Termination-Working and its three
    siblings) open straight into "4.2 | LT Cable termination With Double
    Compression weather proof Cable Gland" and then list the cables under a bare
    "Nos" and a number. Every one of those lines is perfectly readable, and the
    whole tab was refused on one line for want of the word DESCRIPTION.

    Inference is structural -- which column holds prose, which holds unit
    tokens, which holds numbers -- and it has to clear a bar: prose AND a
    unit-or-quantity column. Below that bar the tab is still refused, because
    guessing a layout prices the wrong cells in silence, which is worse than
    reporting nothing. This mirrors `earthprice._infer_header`, which was built
    for the same shape.

    On a RE-RUN our own two header rows are already on the sheet, so the band is
    found first and the header row is pinned to it rather than re-inferred. That
    also gives `ours`, which must be excluded before any column scoring: our
    Reason column is the longest prose on the sheet and would otherwise win the
    description slot -- the re-run feedback loop with the columns swapped.
    """
    if not grid:
        return None

    # 1. Our own block, if an earlier run wrote one. The band sits one row above
    #    our column headers, which is what pins the header row on a re-run.
    band = next((r for r, row in enumerate(grid[:15])
                 if any(TL.norm_text(v) == TL.norm_text(ANCHOR_GROUP)
                        for v in row)), None)
    hdr_row = band + 1 if band is not None else 0
    walk_from = hdr_row + 1 if band is not None else 0
    start, span = find_block(grid, hdr_row)
    ours = set(range(span[0], span[1] + 1)) if start is not None else set()

    width = 0
    for row in grid:
        for c, v in enumerate(row):
            if v not in (None, ""):
                width = max(width, c + 1)
    if width <= 0:
        return None

    def col(c):
        return [r[c] for r in grid[walk_from:] if c < len(r)
                and r[c] not in (None, "")]

    def pick(score, exclude, minimum=2):
        best, best_n = None, 0
        for c in range(width):
            if c in exclude or c in ours:
                continue
            n = sum(1 for v in col(c) if score(v))
            if n > best_n:
                best, best_n = c, n
        return (best, best_n) if best_n >= minimum else (None, 0)

    # The unit column first: it is the most distinctive shape on the sheet, and
    # it must be a MAJORITY of its own cells -- a stray "Nos." in a notes column
    # is not a unit column.
    uom, n_uom = pick(_is_unit_token, exclude=set())
    if uom is not None and n_uom < 0.6 * len(col(uom)):
        uom, n_uom = None, 0
    desc, _ = pick(_is_texty, exclude={uom})
    if desc is None:
        return None
    qty, _ = pick(lambda v: isinstance(v, (int, float))
                  and not isinstance(v, bool), exclude={uom, desc})
    if uom is None and qty is None:
        return None
    sr, _ = pick(lambda v: TL.norm_text(v)
                 and all(p.isdigit() for p in TL.norm_text(v).rstrip(".").split("."))
                 and any(ch.isdigit() for ch in TL.norm_text(v)),
                 exclude={uom, desc, qty})
    if sr is not None and sr > desc:
        sr = None              # a serial number sits left of the description

    return {
        "row": hdr_row, "walk_from": walk_from, "inferred": True,
        "desc": desc, "cable": None, "subcat": None, "sr": sr, "code": None,
        "ours": ours, "block": start, "width": width,
    }


def _compact(s):
    """Letters/digits only: "D E S C R I P T I O N" -> "DESCRIPTION",
    "Sr. No" -> "SRNO". Tender BOQs letter-space their headers."""
    return "".join(ch for ch in TL.norm_text(s) if ch.isalnum())


def find_header(grid):
    """Locate the header row and the columns we need, by label not by number."""
    for r, row in enumerate(grid[:15]):
        labels = {}
        for c, v in enumerate(row):
            if v in (None, ""):
                continue
            labels.setdefault(TL.norm_text(v), c)
            labels.setdefault(_compact(v), c)
        # match each label set on its compact form too
        def _find(keys):
            for k in keys:
                for kk in (k, _compact(k)):
                    if kk in labels:
                        return labels[kk]
            return None
        desc = _find(_DESC_LABELS)
        if desc is None:
            continue
        # Columns WE wrote on an earlier run, identified by POSITION from the
        # block start rather than by header text -- the current headers are too
        # generic to match on safely. They are excluded from the text we read the
        # client's intent out of: our own "METRIC M50" would otherwise be read
        # back as the client stating metric, and every re-run would confirm its
        # own previous answer. The panel skill documents the same trap for its
        # MODEL column.
        start, span = find_block(grid, r)
        if start is not None:
            ours = set(range(span[0], span[1] + 1))
        else:
            ours = set()
        return {
            "row": r,
            "desc": desc,
            "cable": _find(_CABLE_LABELS),
            "subcat": _find(_SUBCAT_LABELS),
            "sr": _find(_SR_LABELS),
            "code": _find(_CODE_LABELS),
            "ours": ours,
            "block": start,
            "width": max((c for c, v in enumerate(row)
                          if v not in (None, "")), default=0) + 1,
        }
    # No labelled header anywhere. An extract pasted out of a bigger tender is
    # still readable from its shape -- but only if it clears the bar.
    return _infer_header(grid)


def row_inputs(row, hdr):
    """Everything the CLIENT put on this row, as one string.

    "Always look at all the inputs" (user, 2026-07-27) -- so this is the whole
    row, not just the description: the make, the remarks and the cable-details
    cell all carry instructions. Our own output columns are excluded.
    """
    return " | ".join(str(v) for c, v in enumerate(row)
                      if v is not None and c not in hdr.get("ours", ()))


def load_catalog(master):
    """Everything the engine reads, in one bag.

    All brands, deliberately: select_gland() and lookup_gland_map() do the
    brand filtering, and it is better that the one place which knows about
    brands is the place that enforces the slice.

    Returns a dict rather than a tuple so a fifth thing can be added later
    without breaking every caller -- which is what happened when the shroud
    and the mapping arrived.
    """
    rows = [r for r in TL.read_sheet(master, "catalog") if not r.get("superseded")]
    return {
        "glands": [r for r in rows if r.get("item_class") == "GLAND"],
        "shrouds": [r for r in rows if r.get("item_class") == "SHROUD"],
        "catalog": rows,
        "od_rows": TL.read_sheet(master, "cable_od"),
        # The team's own cable -> gland assignment. Empty on a master that
        # predates it, in which case every row simply falls through to the
        # band search, exactly as before.
        "gmap": TL.read_sheet(master, "gland_map"),
    }


def _blank(reason):
    return {"type": "", "od": "", "od_basis": "", "code": "", "thread": "",
            "rate": "", "alt_code": "", "alt_rate": "",
            "shroud_code": "", "shroud_rate": "",
            "lug_code": "", "lug_qty": "", "lug_rate": "", "lug_basis": "",
            "confidence": "N/A", "basis": reason, "status": "N/A"}


# ---------------------------------------------------------------------------
# Section scope
# ---------------------------------------------------------------------------
# Some enquiries state the gland ONCE, as a scope note, and then list the cables
# bare:
#
#     "LT Cable termination With Double Compression weather proof Cable Gland
#      with PVC shrouding"
#     "Double / single barrel Al. Lugs for Al. cables and copper lugs for
#      copper cables."
#       1  3.5C x 300 sq.mm AL, XLPE FRLS
#       2  3.5C x 240 sq.mm AL, XLPE FRLS
#
# U1-PP repeated "DC WP GLAND" on every row, so the engine only ever read the
# row. Without inheritance every one of those 25 cable lines comes back N/A even
# though the master carries all 25 -- so the scope is carried down, exactly as
# the cable engine inherits a section spec and the panel walker carries a
# parent breaker's frame down its feeder block.
#
# WHAT IS INHERITED IS A DECISION, NEVER THE TEXT. This is the whole design and
# it is load-bearing:
#   * the gland KIND is one classified decision, so it carries down safely;
#   * the lug METAL cannot. A scope note names BOTH metals ("Al lugs for Al
#     cables and copper lugs for copper cables") and `_METAL_RULES` puts CU
#     first, so concatenating the scope onto each row prices every ALUMINIUM
#     cable with COPPER lugs -- verified on the 300 sq.mm line. The conditional
#     form is detected instead, and resolved per row from that row's OWN
#     conductor.
#
# Note the discriminator is STRUCTURAL, not a length limit: a scope line is one
# that describes no cable. The earthing skill caps a heading at 120 characters
# because it carries heading TEXT down as context; here the paragraph is parsed
# once into two fields and never re-read per row, so its length is irrelevant.
_LUG_NOUN_RE = re.compile(r"\bLUGS?\b|\bSOCKETS?\b")


def section_scope(desc, brand=GL.DEFAULT_BRAND, prev=None):
    """Is this row a scope note? -> the scope it declares, or None.

    `prev` is the scope in force, so a later note updates only the fields it
    actually states rather than blanking the rest.
    """
    if not desc or not str(desc).strip():
        return None
    # A row that describes a cable is an ITEM, never a scope.
    if GL.parse_cable_spec(desc) is not None:
        return None

    kind = GL.classify_gland(desc, brand=brand) if GL.is_gland_line(desc) else None
    if kind is not None and (kind.get("undecidable") or not kind.get("families")):
        kind = None
    rule = LL.parse_metal_rule(desc)
    if rule is None and kind is not None and LL.asks_for_lugs(desc):
        # The note puts lugs in scope but does not say which metal. The team's
        # own rulebook does -- "The material of Lugs vary according to the
        # material of cable" -- so the conductor answers it, as a HOUSE rule at
        # a lower confidence than the client spelling it out.
        rule = LL.HOUSE_METAL_RULE
    if (rule is None and kind is None and (prev or {}).get("kind")
            and _LUG_NOUN_RE.search(TL.norm_text(desc) or "")
            and LL.asks_for_lugs(desc)):
        # A scope note split into bullets, one per row: "> Double compression
        # brass cable glands..." then "> Crimping-type bimetallic lugs/sockets
        # suitable for aluminium/Copper conductors..." (DISTRIBUTION BOQ-R2
        # 8.2, 2026-12-04). The lug bullet names no gland, so it was dropped and
        # 42 termination lines got no lug. Under a gland scope already in force,
        # a bullet that explicitly asks for lugs/sockets sets the same house
        # rule -- metal from each row's own conductor, type from this text.
        rule = LL.HOUSE_METAL_RULE
    # The lug wording is kept only when the metal is settled by a RULE. A line
    # that merely happens to contain "ring" or a metal ("Copper wire earthing
    # ring shall be provided...") must contribute NOTHING -- inheriting a bare
    # metal mention would put copper lugs on the rest of the sheet. Note the
    # `kind is not None` guard above: only a note that also identifies the gland
    # is trusted this far.
    lug_text = desc if rule else None
    if kind is None and rule is None:
        return None

    out = dict(prev or {})
    if kind is not None:
        out["kind"] = kind
        out["kind_from"] = str(desc).strip()
    if rule is not None:
        out["metal_rule"] = rule
        out["lug_text"] = lug_text
    return out


def price_lug(desc, row_text, catalog, brand=LL.DEFAULT_BRAND, scope=None):
    """The lug half of a row. -> dict, or None when the line names no lug.

    Runs INDEPENDENTLY of the gland: a cable line carries both, and a line like
    "COPPER RING LUGS, 16MM" carries only this one. Neither may depend on the
    other having succeeded.
    """
    text = row_text if row_text is not None else desc
    kind = LL.classify_lug(text)
    inherited = None
    if kind is None and scope and scope.get("lug_text"):
        # The row names no lug; the section's scope note does. Only the metal
        # rule ever gets here (see section_scope), so type and long barrel come
        # from the note and the metal comes from THIS row's conductor.
        spec = GL.parse_cable_spec(desc)
        if spec is None:
            return None
        metal = spec.get("conductor")
        if metal is None:
            # The rule is "aluminium lugs for aluminium cables, copper for
            # copper" and this line says neither. Guessing here would pick the
            # metal out of the scope text, which names both -- exactly the trap
            # the rule exists to avoid.
            return {"code": "", "qty": "", "rate": "", "notes": [],
                    "confidence": None,
                    "basis": "the section says the lug metal follows the "
                             "cable's, but this line does not say aluminium "
                             "or copper"}
        kind = LL.classify_lug(scope["lug_text"], metal=metal, brand=brand)
        if kind is None:
            return None
        # ASCII only: this text is printed to a cp1252 console as well as
        # written to Excel, and a U+2192 arrow crashes the dry run.
        # NOT capped, and not a "why" (user, 2026-07-30: "across the entry, AL
        # and CU are already mentioned... then why have you put 90% against
        # those?"). The conductor is stated on every line, and a lug's metal has
        # to match the conductor it is crimped onto -- an aluminium lug does not
        # go on a copper conductor. So this is DETERMINED, not assumed, whether
        # the client spelled the mapping out or not. It is a detail, at 100%.
        inherited = f"Lug metal: {metal}, matching the cable's conductor"
    if kind is None:
        return None
    out = {"code": "", "qty": "", "rate": "", "basis": "", "notes": [],
           "confidence": None}
    if kind.get("undecidable"):
        out["basis"] = kind["undecidable"]
        return out

    # Size and quantity: from the cable if the line describes one, otherwise
    # from the lug line itself at one piece.
    spec = GL.parse_cable_spec(desc)
    if spec:
        size, qty = spec["size_mm2"], LL.lug_quantity(spec["cores"])
    else:
        bare = LL.parse_standalone_lug(desc)
        if not bare:
            out["basis"] = "cannot read a size for the lug from this line"
            return out
        size, qty = bare["size_mm2"], 1

    # A copper ring stops at 150 sq.mm; above that the team buys a tube terminal
    # (user, 2026-07-30). `family_chain` supplies that substitute, and the note
    # naming it comes back in `notes`.
    chain = LL.family_chain(kind, brand=brand)
    row, basis, notes = LL.select_lug(size, kind["family"], catalog,
                                      metal=kind["metal"], brand=brand,
                                      fallbacks=chain[1:])
    if row is None:
        out["basis"] = basis
        return out

    conf = 100
    metal_word = "aluminium" if kind["metal"] == "AL" else "copper"
    bits = [f"Lug: {metal_word} "
            + ("long-barrel " if kind["long_barrel"] else "")
            + f"{kind['type'].lower().replace('_', ' ')} type",
            f"Lug size: {basis}",
            f"Lug qty: {qty} nos (1 per core, part cores rounded up)"]
    # Several parts can share one size and hole at different prices. Where the
    # team's own sheet settles which one they take, that is a fact and the row
    # stays at 100. Where it does not, taking the dearer is an extrapolation
    # worth real money -- Rs 33.45 vs Rs 52.65 at 25 sq.mm -- so say CONFIRM.
    # A note is a WHY (visible on the row, caps the confidence) when it records
    # a decision the estimator could disagree with -- an unverified tie-break, or
    # a different product supplied because the asked-for one is not made at this
    # size. Everything else is a detail.
    whys, plain = [], []
    if kind.get("substituted"):
        # The asked-for range does not exist for this metal at all -- a copper
        # "bimetallic" lug. Resolved in classify_lug, reported here.
        whys.append(kind["substituted"][len(LL.SUBST):]
                    + f" {row.get('product_code')} at Rs "
                      f"{TL.norm_num(row.get('rate'))}.")
        conf = min(conf, 90)
    for n in notes:
        if n.startswith(LL.SUBST):
            # Name the part and the rate. This is the one case where the row
            # carries a product nobody asked for, and the team's layout has no
            # lug-code column, so the reason is the only place it can be said.
            whys.append(f"{n[len(LL.SUBST):]} "
                        f"{row.get('product_code')} at Rs "
                        f"{TL.norm_num(row.get('rate'))}.")
            conf = min(conf, 90)
        elif "CONFIRM" in n:
            whys.append(n)
            conf = min(conf, 75)
        else:
            plain.append(n)
    bits.extend(plain)
    bits.extend(kind.get("assumed", []))
    if inherited:
        # An inherited metal is a detail when the CLIENT stated the mapping, and
        # a why when it came from our own rulebook instead.
        if inherited.startswith(LL.SUBST):
            whys.append(inherited[len(LL.SUBST):] + ".")
            conf = min(conf, 90)
        else:
            bits.append(inherited)
    out.update(code=row.get("product_code"), qty=qty, rate=row.get("rate"),
               basis=join_pointers(bits, whys, conf), confidence=conf,
               bits=bits, whys=whys)
    return out


def _merge_lug(out, lug):
    """Put the lug's cells on a verdict, whatever the gland leg concluded."""
    if not lug:
        return out
    out["lug_code"] = lug.get("code") or ""
    out["lug_qty"] = lug.get("qty") if lug.get("qty") not in (None, "") else ""
    out["lug_rate"] = lug.get("rate") if lug.get("rate") not in (None, "") else ""
    out["lug_basis"] = lug.get("basis") or ""
    return out


def _restate(out, lug):
    """Append the lug's story to the row's Reason, and fold in its confidence.

    The Lug group has no code column of its own -- the team's sheet has none --
    so which lug it is has to be said here or nowhere.
    """
    if not lug:
        return out
    # A confident gland with a shaky lug is not a confident row.
    lc = lug.get("confidence")
    pct = conf_pct(out)
    conf = min(pct, lc) if (lc is not None and pct is not None) else pct
    if conf is not None:
        out["confidence"] = f"{conf}%"

    # The two legs' pointers are MERGED and rendered once, so the row carries a
    # single "Why NN%" heading covering both. Gluing two rendered blocks
    # together gave the reader two competing headings on one line.
    l_bits = list(lug.get("bits") or [])
    if lug.get("code"):
        l_bits.insert(1, f"Lug part no: {lug['code']}")
    l_whys = list(lug.get("whys") or [])
    if not l_bits and not l_whys and lug.get("basis"):
        # The lug leg failed before it built any pointers (no such part, or the
        # size was unreadable). Its explanation is still owed to the reader --
        # and it is a WHY, not a detail: the line asked for a lug and did not
        # get one, so this kit is incomplete and the row cannot read 100%.
        # (The two legs stay independent -- the gland keeps its own answer and
        # its status -- but ONE confidence is shown per row, and a full mark
        # against a half-priced kit is the misleading kind of right.)
        l_whys = [f"No lug priced: {lug['basis']}. Gland + shroud are firm."]
        conf = min(conf, 60) if conf is not None else 60
        out["confidence"] = f"{conf}%"

    # The merged whys are what the sheet's Reason cell shows, so they have to be
    # stored back -- not just rendered into `basis`.
    merged_whys = list(out.get("_whys") or []) + l_whys
    out["_whys"] = merged_whys
    if out.get("_bits") is not None:
        out["basis"] = join_pointers(list(out["_bits"]) + l_bits,
                                     merged_whys, conf)
    else:
        # A REVIEW or N/A gland verdict carries a plain sentence, not pointers.
        head = [out["basis"]] if out.get("basis") else []
        out["basis"] = join_pointers(head + l_bits, l_whys, conf)
    return out


def _lug_only(lug):
    """A row that names a lug and no gland -- e.g. 'COPPER RING LUGS, 16MM'."""
    out = _merge_lug(_blank(""), lug)
    if lug.get("rate") in (None, ""):
        out.update(confidence="REVIEW", status="REVIEW",
                   basis="lug line, but no rate: " + (lug.get("basis") or ""))
        return out
    out.update(confidence=f"{lug['confidence']}%", status="PRICED",
               basis=f"lug {lug['code']}: {lug['basis']} · no gland on this line")
    return out


def _short_od(od):
    """The diameter arithmetic and its source, compactly.

    `resolve_od` already builds a one-line basis naming the source and any
    disagreement; reuse it rather than re-deriving a second wording that could
    drift out of step with it.
    """
    return od["basis"]


def resolve_thread(row_text, job_thread=None):
    """Which entry thread to price, and why. -> (standard, one-line reason).

    ET is the house default (user, 2026-07-27). Metric or NPT is taken ONLY
    when an input says so -- the correct thread is the tapped hole in the
    equipment, which no cable description can tell you.

    Precedence: what this row says > what the job says > the ET default.
    """
    stated, token = GL.detect_thread(row_text)
    if stated:
        return stated, f"the sheet asks for {stated} ('{token}')"
    if job_thread:
        return TL.norm_text(job_thread), \
            f"{TL.norm_text(job_thread)}, as told to us for this job"
    return GL.THREAD_DEFAULT, "our standard, as nobody asked for a thread"


# ---------------------------------------------------------------------------
# The gland BODY the enquiry asked for
# ---------------------------------------------------------------------------
# A gland body is a PRODUCT, not an attribute. Both books carry moulded nylon
# PG-thread glands (Braco PPG-9..PPG-63, Rs 12-293, banded 4-50 mm) beside the
# brass ones, and on this tender that is the difference between Rs 10k and
# Rs 164k for one section. Nothing here SWITCHES the answer -- brand slices
# never cross and the client's own wording is contradictory ("PVC Double
# Compression": a moulded PG gland is not double-compression). It flags, names
# the range that would serve, and drops the row to CONFIRM.
#
# The discriminator is the documented one: A WORD IN A SCOPE PARAGRAPH BELONGS
# TO THE NOUN IT SITS NEXT TO. "with PVC shrouding" and "PVC hood" describe the
# SHROUD and must contribute nothing -- section 4.2 of this very sheet says both
# over brass glands, and matching a bare "PVC" would flag the whole tender.
_NONMETAL = r"(?:PVC|NYLON|PLASTIC|POLYAMIDE|POLYMER)"
# ... qualifying GLAND, within four words, and NOT qualifying a shroud/hood.
# Nor qualifying the BOX: "PG gland for FRP/PVC ENCLOSURE and metallic gland
# for CRCA/metallic enclosure" (DOC-EL-57 10.5) names the enclosure, and a BOQ
# line that never says which box it goes into is priced METAL (user decision,
# 2026-12-17: "metal gland for all").
_BODY_RE = re.compile(
    rf"\b{_NONMETAL}\b(?!\s+(?:SHROUD|SHROUDING|HOOD|SLEEV|ENCLOSURE|BOX|PANEL|JB\b|HOUSING))"
    r"(?:\s+\S+){0,4}?\s+GLANDS?\b")
# "PG type" is unmistakable on its own: PG is a gland/thread standard, and no
# brass DC range in either book is ordered by a PG size.
_PG_RE = re.compile(r"\bPG\s*-?\s*(?:TYPE|THREAD)\b(?:\s+\S+){0,3}?\s+GLANDS?\b"
                    r"|\bGLANDS?\b(?:\s+\S+){0,3}?\s+PG\s*-?\s*(?:TYPE|THREAD)\b")


def asks_nonmetallic_gland(text):
    """-> the phrase that asked for a moulded / PG-type gland, or None."""
    t = TL.norm_text(text)
    for rx in (_PG_RE, _BODY_RE):
        m = rx.search(t)
        if m:
            return m.group(0)
    return None


# True AND false positives, asserted at import so simplifying the pattern fails
# at once -- the house rule after "insulated", "flexible" and the metal words
# each silently mis-priced a whole sheet.
for _t in ["PVC PG TYPE CABLE GLAND",
           "CABLE GLAND FOR FLEXIBLE CABLE WITH PVC DOUBLE COMPRESSION CABLE GLAND",
           "NYLON CABLE GLAND", "PG TYPE CABLE GLAND"]:
    assert asks_nonmetallic_gland(_t), f"should flag: {_t}"
for _f in [
        # section 4.2 of this tender -- brass glands, PVC describes the SHROUD
        "LT CABLE TERMINATION WITH DOUBLE COMPRESSION WEATHER PROOF CABLE GLAND "
        "WITH PVC SHROUDING",
        "SUPPLY INSTALLATION, AND TERMINATION WITH DOUBLE COMPRESSION WEATHER "
        "PROOF BRASS NICKEL PLEATED CABLE GLAND WITH ALL NECESSARY HARD WEARS "
        "LIKE LUGS & PVC HOOD.",
        "3.5C X 300 SQ.MM AL, XLPE FRLS",
        # the box, not the gland (DOC-EL-57 10.5)
        "THE PG GLAND TO BE CONSIDERED FOR FRP/PVC ENCLOSURE NAD METALLIC GLAND "
        "TO BE CONSIDERED FOR CRCA/METALLIC ENCLOSURE.",
        "DC WP GLAND WITH PVC SHROUD"]:
    assert not asks_nonmetallic_gland(_f), f"should NOT flag: {_f}"
del _t, _f


# ---------------------------------------------------------------------------
# Gland BODY: metal or plastic (user rules, 2026-12-17)
#   1. Nothing said about plastic/metal            -> METAL, no question.
#   2. The line asks for a PG / PVC gland          -> plastic, on an
#      unarmoured / flexible / PVC cable.
#   3. ... but the cable is ARMOURED               -> ASK the user first.
#   4. The tender sets a CONDITION the line cannot settle ("PG gland for PVC
#      enclosure, metallic gland for metallic enclosure", no box named on the
#      line)                                       -> ASK the user first.
#      Their answer is for THAT tender only, passed as --gland-body METAL|PG.
# "ASK" rows stay red until answered; nothing is silently guessed.
# ---------------------------------------------------------------------------
GLAND_BODY = None        # per-tender answer to rule 4: None, "METAL" or "PG"

_PLASTIC_BOX_RE = re.compile(
    r"\b(?:PVC|FRP|PLASTIC|NYLON|POLYCARBONATE|GRP)\b[^.;]{0,20}?\bENCLOSURES?\b")
_METAL_BOX_RE = re.compile(
    r"\b(?:METAL|METALLIC|CRCA|MS|SS|STEEL)\b[^.;]{0,20}?\bENCLOSURES?\b")


def enclosure_condition(text):
    """True when the text makes the gland body depend on the enclosure type."""
    t = TL.norm_text(text or "")
    return bool(_PLASTIC_BOX_RE.search(t) and _METAL_BOX_RE.search(t))


assert enclosure_condition(
    "The PG gland to be considered for FRP/PVC enclosure nad Metallic gland to "
    "be considered for CRCA/metallic enclosure.")
assert not enclosure_condition("DC WP GLAND WITH PVC SHROUD")


def _ask(out, why, conf=60):
    whys = list(out.get("_whys") or []) + [why]
    out["_whys"] = whys
    out["confidence"] = f"{conf}%" if isinstance(conf, int) else conf
    if conf == "REVIEW":
        out["status"] = "REVIEW"
    out["basis"] = join_pointers(list(out.get("_bits") or []), whys,
                                 conf if isinstance(conf, int) else None)
    return out


def _flag_gland_body(out, req_text, primary, od, book, brand):
    """Cap a priced row that was quoted in brass against a PG/PVC request.

    Additive only: the selected gland does not change. A confidently priced
    brass gland where the client asked for a moulded one is exactly the
    "confident wrong answer" this skill exists to prevent.
    """
    if out.get("status") != "PRICED":
        return out
    phrase = asks_nonmetallic_gland(req_text)
    if not phrase:
        if not enclosure_condition(req_text):
            return out                                    # rule 1: metal
        if GLAND_BODY == "METAL":
            bits = list(out.get("_bits") or []) + [
                "Metal gland: the tender's plastic-or-metal-by-enclosure "
                "condition was answered METAL for this tender"]
            out["_bits"] = bits
            out["basis"] = join_pointers(bits, out.get("_whys") or [],
                                         conf_pct(out))
            return out
        return _ask(out, "ASK USER: the tender says plastic (PG) gland for a "
                         "PVC/FRP enclosure and metal for a metal enclosure, "
                         "and this line does not say which enclosure. Priced "
                         "as metal until answered (--gland-body METAL|PG).")
    if "| armoured" in str(out.get("type") or "").lower():
        out.update(code="", rate="", shroud_code="", shroud_rate="")  # no guess
        return _ask(out, f"ASK USER: the line asks for a {phrase.lower()}, but "
                         "the cable is ARMOURED - a plastic gland cannot clamp "
                         "armour. Which gland?", conf="REVIEW")
    fam = TL.norm_text(primary.get("product_family"))
    mat = TL.norm_text(primary.get("material"))
    if "NYLON" in mat or "PG THREAD" in fam:
        return out                      # already answered from a PG range

    # Name the range that WOULD serve, at this diameter, so the estimator can
    # price the alternative without going back to the book.
    alt = None
    dia = od.get("od_select") if od.get("od_select") is not None \
        else od.get("od_nominal")
    if dia is not None:
        cands = [g for g in book.get("glands", [])
                 if "PG THREAD" in TL.norm_text(g.get("product_family"))
                 and g.get("rate") is not None
                 and TL.band_contains(dia, g.get("od_min_mm"),
                                      g.get("od_max_mm"))]
        # Cheapest body first -- nylon before brass-PG -- then the LOWER band,
        # the same tie-break the armoured ranges use.
        cands.sort(key=lambda g: (g.get("rate"), g.get("od_min_mm") or 0))
        alt = cands[0] if cands else None

    # Rule 2 (user, 2026-12-17): a PLASTIC gland is never auto-priced. It goes
    # to VENDOR QUOTATION. The brass gland is taken OFF the row so no list
    # price stands in for it; the PG size is named so the enquiry can be sent.
    # Lugs on the row are unaffected.
    why = (f"VENDOR QUOTATION: the line asks for a {phrase.lower()}; plastic "
           "glands are not auto-priced")
    why += (f". Size to ask for: about {alt.get('product_code')} "
            f"(cable OD {TL.norm_num(dia)} mm)." if alt else ".")
    out.update(code="", rate="", shroud_code="", shroud_rate="")
    return _ask(out, why, conf="REVIEW")


def price_row(desc, cable_cell, subcat, book,
              brand=GL.DEFAULT_BRAND, row_text=None, job_thread=None,
              scope=None):
    """One BOQ line -> one verdict. Never raises, always explains itself.

    A row can carry a gland, a lug, or both, and the two legs are worked out
    INDEPENDENTLY -- a cable line has both, "COPPER RING LUGS, 16MM" has only
    the lug, and neither may depend on the other having succeeded.

    Gland selection order, since 2026-07-30:
      1. the team's OWN assignment in `gland_map` -- looked up, taken as
         printed, 100%. No tolerance is added; the team already decided.
      2. failing that, the band search on the diameter + tolerance, as before,
         with the reason saying it was derived rather than looked up.
    """
    glands, od_rows = book["glands"], book["od_rows"]
    gmap, shrouds = book.get("gmap", []), book.get("shrouds", [])
    sub = TL.norm_text(subcat)
    for key, why in _NOT_OURS.items():
        if key in sub:
            return _blank(f"not priced here: {why}")

    lug = price_lug(desc, row_text, book.get("catalog", []), scope=scope)

    # A cable line under a scope note that declares the gland IS a gland line,
    # even though the row itself never says the word. Both halves are required:
    # the row must describe a cable, and the scope must have named a kind.
    spec_here = GL.parse_cable_spec(desc)
    inherited_kind = None
    if spec_here is not None and scope and scope.get("kind"):
        inherited_kind = scope["kind"]

    if not GL.is_gland_line(desc) and inherited_kind is None:
        # No gland on this line. If it names a lug, that IS the answer for the
        # row -- it must not come back N/A just because there is no gland.
        return _lug_only(lug) if lug else _blank("Not a gland line.")

    kind = GL.classify_gland(desc, brand=brand)
    scoped = False
    # Only a line that names NO gland borrows the section's. A line whose own
    # words ask for something the book cannot supply (flameproof on an
    # unarmoured cable) stays REVIEW: falling back put an ARMOURED weatherproof
    # gland on unarmoured explosion-proof cables (DOC-EL-57, 2026-12-17).
    if kind is None and inherited_kind is not None:
        kind, scoped = inherited_kind, True
    if kind is None:
        out = _merge_lug(_blank(""), lug)
        # "A refusal reason must be true, not merely safe." A line that mentions
        # a gland but describes NO cable cannot be sized at all -- there is no
        # diameter to work from -- and saying "the kind is not stated" points at
        # the wrong thing. These are the enquiry's instruction lines ("Copper
        # wire earthing ring shall be provided for individual gland
        # termination"), which is a real requirement we do not price, not a
        # gland whose type we failed to read.
        if spec_here is None:
            out.update(confidence="N/A", status="N/A",
                       basis="Instruction line - no cable on it to size "
                             "a gland on.")
            return _restate(out, lug)
        out.update(confidence="REVIEW", status="REVIEW",
                   basis="description does not say what kind of gland "
                         "(flameproof / weatherproof / DC / SC)")
        return _restate(out, lug)
    if kind.get("undecidable"):
        out = _merge_lug(_blank(""), lug)
        out.update(confidence="REVIEW", status="REVIEW",
                   basis=kind["undecidable"])
        return _restate(out, lug)

    spec = GL.parse_cable_spec(desc)
    od = GL.resolve_od(spec, cable_cell, od_rows, armour=kind["armour"])
    type_label = f"{brand} {kind['label']} | {kind['armour']}"
    thread, thread_why = resolve_thread(row_text if row_text is not None
                                        else desc, job_thread)

    # --- 1. the team's own answer -----------------------------------------
    mapped, why_not = GL.lookup_gland_map(spec, kind["armour"], _map_kind(kind),
                                          gmap, gland_brand=brand)
    # What the enquiry asked for, in its own words: this row plus the section
    # note the kind was inherited from. The note is where the body is stated.
    req_text = " | ".join(str(t) for t in
                          (row_text if row_text is not None else desc,
                           (scope or {}).get("kind_from")) if t)

    if mapped is not None:
        primary = GL.mapped_catalog_row(mapped, glands, thread=thread)
        if primary is not None:
            fam = TL.norm_text(primary.get("product_family"))
            mins = [g.get("od_min_mm") for g in glands
                    if TL.norm_text(g.get("brand")) == TL.norm_text(primary.get("brand"))
                    and TL.norm_text(g.get("product_family")) == fam
                    and g.get("od_min_mm") is not None]
            smallest = bool(mins) and primary.get("od_min_mm") is not None \
                and float(primary["od_min_mm"]) <= min(float(m) for m in mins)
            v = _verdict(primary, None, [], od, kind, thread, thread_why,
                         type_label, shrouds, brand, mapped=mapped,
                         scoped=scoped, smallest=smallest)
            v = _flag_gland_body(v, req_text, primary, od, book, brand)
            return _restate(_merge_lug(v, lug), lug)

    if od["od_select"] is None:
        out = _merge_lug(_blank(""), lug)
        out.update(type=type_label, confidence="REVIEW", status="REVIEW",
                   basis=od["basis"])
        if od["hole_mm"]:
            out["basis"] += (f"; client states a {TL.norm_num(od['hole_mm'])} mm "
                             "gland hole, which is not a cable diameter")
        return _restate(out, lug)

    # --- 2. derive it, and say that is what happened ----------------------
    primary, alternate, notes = GL.select_gland(
        od["od_select"], od["od_nominal"], kind["families"], glands,
        brand=brand, thread=thread)

    if primary is None:
        out = _merge_lug(_blank(""), lug)
        out.update(type=type_label, od=od["od_select"], od_basis=od["basis"],
                   confidence="REVIEW", status="REVIEW",
                   basis="; ".join(notes))
        return _restate(out, lug)

    v = _verdict(primary, alternate, notes, od, kind, thread, thread_why,
                 type_label, shrouds, brand, scoped=scoped)
    v = _flag_gland_body(v, req_text, primary, od, book, brand)
    return _restate(_merge_lug(v, lug), lug)


def _verdict(primary, alternate, notes, od, kind, thread, thread_why,
             type_label, shrouds, brand, mapped=None, scoped=False, smallest=False):
    """Build the answer for a chosen gland, whichever path chose it.

    One place, so the looked-up and the derived answer can never drift into
    two different confidence rubrics or two different wordings.
    """
    # --- confidence: how certain is the RATE, not how tidy the row looks ---
    # The reason is written as PLAIN-ENGLISH POINTERS, one per line (user,
    # 2026-07-30: "write in simple English pointers so that it is easy to
    # understand"). `bits` are the facts; `whys` are the reasons the confidence
    # is below 100, and they are surfaced FIRST under a "Why NN%" heading --
    # the estimator's question is always "why is this not 100", so the answer
    # must not be buried at the end of a paragraph.
    whys = []
    if mapped is not None:
        # The team's own assignment. 100%: this is not a derivation we could be
        # wrong about, it is the answer they already gave, and the appender
        # proved the part exists in the price list before it was stored.
        conf = 100
        bits = ["Gland: from our End Termination Kit master sheet "
                f"(row {mapped.get('source_row')})"]
        if od.get("od_nominal") is not None:
            bits.append(f"Cable outer dia: {TL.norm_num(od['od_nominal'])} mm")
        if mapped.get("gland_size_mm") is not None:
            bits.append(f"Size {TL.norm_num(mapped['gland_size_mm'])} mm "
                        f"{kind['label']} -- the price list prints no part "
                        "number for this range, so order by size")
        bits.append(f"Thread: {GL.thread_label(primary)} -- {thread_why}")
        thin = re.search(r"([\d.]+)\s*mm sits outside this part's ([\d.]+)-([\d.]+) band",
                         str(mapped.get("notes") or ""))
        if thin and smallest and float(thin.group(1)) < float(thin.group(2)):
            # RULE (user, 2026-12-17, all tenders): a cable a little thinner than
            # the SMALLEST gland of its kind takes that smallest gland, and the
            # price counts as exact. Only when the team's own master already picked
            # that smallest gland - a thinner cable with no team pick stays REVIEW,
            # and a cable too THICK for its band still asks.
            bits.append(f"Cable ({thin.group(1)} mm) is a little thinner than the smallest "
                        f"gland ({thin.group(2)}-{thin.group(3)} mm) - smallest gland used")
        elif mapped.get("notes"):
            conf = min(conf, 60)
            whys.append(str(mapped["notes"]).lstrip("; ")
                        + " -- please confirm")
    else:
        conf = od["confidence"]        # 100 the OD master, 90 the client's note
        bits = [f"Cable outer dia: {_short_od(od)}",
                f"Gland: chosen by size -- this one fits "
                f"{TL.norm_num(primary['od_min_mm'])}-"
                f"{TL.norm_num(primary['od_max_mm'])} mm",
                f"Thread: {GL.thread_label(primary)} -- {thread_why}",
                "This cable is not in our End Termination Kit master sheet, so "
                "the gland was picked from the outer dia"]

    # Every `why` is kept to ONE short line (user, 2026-07-30: "just show the
    # reason in a maximum of one to two lines"). They are the only thing that
    # reaches the sheet's Reason cell, so length here is what the estimator
    # actually has to read.
    if alternate is not None:
        conf = min(conf, 75)
        alt_rate = alternate.get("rate")
        whys.append(f"Sized on dia + tolerance. Without it: "
                    f"{alternate['product_code']}"
                    + (f" Rs {TL.norm_num(alt_rate)}" if alt_rate else "")
                    + " (see Alternate).")
    if any("join" in n for n in notes):
        conf = min(conf, 60)
        whys.append(f"{TL.norm_num(od['od_select'])} mm falls where two gland "
                    "sizes meet; took the smaller.")
    if any("more than one gland" in n for n in notes):
        conf = min(conf, 60)
        whys.append("More than one gland fits this cable - please confirm.")
    if od["hole_mm"]:
        conf = min(conf, 60)
        # "gland hole" must stay in this text: gate 3 keys its explained
        # bucket on the phrase.
        whys.append(f"Sheet asks for a {TL.norm_num(od['hole_mm'])} mm gland "
                    "hole; priced on cable dia - please confirm.")
    if primary.get("rate") is None:
        conf = min(conf, 40)
        whys.append("Gland is listed but no price is printed against it.")
    if kind.get("assumed"):
        bits.append("Gas group not stated -- priced as IIA/IIB (IIC is a "
                    "different approval and costs more)")
    if scoped:
        # Say it plainly. The kind was not on this line; it was inherited
        # from the section note, and the reader must be able to see that.
        bits.append(f"Gland type ({kind['label']}, {kind['armour']}) comes "
                    "from the note at the top of the sheet -- this line does "
                    "not say it")

    # --- the shroud that goes on it ---------------------------------------
    # One kit is one gland AND one shroud, and the team quotes them as two
    # lines. A missing shroud is reported on the row; it never silently
    # reduces the kit to a bare gland.
    shroud, shroud_how = GL.select_shroud(primary, shrouds, brand=brand)
    if shroud is None:
        bits.append(f"Shroud: none found -- {shroud_how}")
    elif shroud.get("rate") is None:
        bits.append(f"Shroud: listed but no price printed ({shroud_how})")
    else:
        bits.append(f"Shroud: {shroud.get('fits_code') or ''} "
                    f"Rs {TL.norm_num(shroud['rate'])}".replace("  ", " "))

    # The gland size is what a purchase order carries, so OUR synthetic
    # identity must never appear in it. Those ranges are printed with no part
    # number at all; the size and the family are the order instruction.
    code = primary.get("product_code")
    if TL.is_synthetic(code):
        code = (f"{TL.norm_num(primary.get('gland_size_mm'))}mm "
                f"{primary.get('product_family')}")
    # Metal Craft prints NO part number against any shroud -- every shroud in
    # the book carries one of our synthetic `~` identities, which must never
    # reach a purchase order. The orderable instruction is what the list itself
    # prints: the PVC shroud for this gland, or for this medium-duty size.
    s_code = (shroud or {}).get("product_code")
    if shroud is not None and TL.is_synthetic(s_code):
        if shroud.get("fits_code"):
            s_code = f"PVC shroud for {shroud['fits_code']}"
        elif shroud.get("gland_size_mm") is not None:
            s_code = f"{TL.norm_num(shroud['gland_size_mm'])}mm PVC shroud"
        else:
            s_code = "PVC shroud"

    return {
        "type": type_label,
        "od": od["od_select"] if od.get("od_select") is not None
              else od.get("od_nominal"),
        "od_basis": od["basis"],
        "code": code,
        "thread": GL.thread_label(primary),
        "rate": primary.get("rate") if primary.get("rate") is not None else "",
        "alt_code": alternate["product_code"] if alternate else "",
        "alt_rate": (alternate.get("rate") or "") if alternate else "",
        "shroud_code": s_code or "",
        "shroud_rate": (shroud.get("rate") if shroud is not None
                        and shroud.get("rate") is not None else ""),
        # Filled by _merge_lug after this returns; the lug leg is worked out
        # independently of the gland and must not be able to fail it.
        "lug_code": "", "lug_qty": "", "lug_rate": "", "lug_basis": "",
        "confidence": f"{conf}%",
        "basis": join_pointers(bits, whys, conf),
        "_bits": bits, "_whys": whys,
        "status": "PRICED",
    }


# One pointer per line, "why" first. Written as a helper so the gland leg, the
# lug leg and the report all read the same.
BULLET = "- "


def brief_reason(v):
    """What goes in the sheet's Reason cell. -> a short string, often empty.

    User instruction, 2026-07-30: "for the 100% match ... don't show anything in
    the reason, and for less than 100%, just show the reason in a maximum of one
    to two lines."

    So the cell answers exactly one question -- *why is this not 100%* -- and
    says nothing at all when there is nothing to answer. A 100% row is the
    engine agreeing with the team's own master sheet; there is no decision for
    anyone to check, and eleven lines of derivation just buries the two rows
    that DO need an eye.

    The full pointer list is not lost: it stays on `basis` and the markdown
    report prints it, so the audit trail survives at full length where length
    is free.
    """
    # REVIEW and N/A first: those rows have no percentage, and their whole
    # explanation is WHY nothing was priced. Checking `_whys` before this
    # returned only the lug's note and silently dropped the gland's -- a REVIEW
    # row that does not say why it is a REVIEW is useless.
    if conf_pct(v) is None:
        return str(v.get("basis") or "")
    whys = [str(w).strip() for w in (v.get("_whys") or []) if str(w).strip()]
    return " ".join(whys)


def join_pointers(bits, whys=(), conf=None):
    """The reason cell: plain-English pointers, one per line.

    User instruction, 2026-07-30: "write in simple English pointers so that it
    is easy to understand." The old single-line "a · b · c" string ran to 400
    characters and was unreadable in a 9-point column.

    Anything that pulled the confidence below 100 goes FIRST, under a heading
    that names the number, because "why is this not 100%" is the only question
    the estimator actually asks of this cell.
    """
    out = []
    clean = [str(b).strip() for b in whys if b and str(b).strip()]
    facts = [str(b).strip() for b in bits
             if b and str(b).strip() and str(b).strip() != "-"]
    if clean:
        out.append(f"Why {conf}%:" if conf is not None else "Please check:")
        out.extend(BULLET + w for w in clean)
        # A blank line and a heading, or the detail bullets read as if they were
        # all part of the warning.
        if facts:
            out.append("")
            out.append("Details:")
    out.extend(BULLET + f for f in facts)
    return "\n".join(out)


def _map_kind(kind):
    """classify_gland's label -> the KIND_TO_MAP key.

    classify_gland returns a human label, not the rule key it matched, so
    recover the key from the label. Kept here rather than changing that
    function's return shape, which the self-tests and the report both read.
    """
    return {"flameproof IIC": "flameproof-IIC",
            "flameproof": "flameproof",
            "weatherproof": "weatherproof",
            "double compression": "dc-medium",
            "single compression": "sc-medium",
            "unarmoured weatherproof": "unarmoured"}.get(kind.get("label"))


# A full tender BOQ lists each cable TWICE: once to supply it (in metres) and
# once to terminate it (in numbers), often with the termination's description
# a formula pointing back at the cable line. Without a unit check the gland
# landed on the metre line and the termination line stayed empty -- caught by
# the user on DISTRIBUTION BOQ-R2, 2026-12-04 (13.2.x priced, 13.3.x blank).
_UOM_HEADERS = {"UNIT", "UNITS", "UOM", "U.O.M", "U.O.M."}
_LENGTH_UNITS = {"M", "MTR", "MTRS", "MT", "MTS", "METER", "METERS", "METRE",
                 "METRES", "RM", "RMT", "RMTR", "R.M", "RUNNING METER", "KM"}


def _uom_column(grid, hdr):
    """The unit column by label, or None. Only a LABELLED header row counts:
    on an inferred header there is no label to trust, and without a unit
    column the rule above simply does not apply (behaviour unchanged)."""
    if hdr.get("inferred"):
        return None
    row = grid[hdr["row"]] if hdr["row"] < len(grid) else []
    for c, v in enumerate(row):
        if (TL.norm_text(v) or "") in _UOM_HEADERS:
            return c
    return None


_HEADING_METAL_RE = re.compile(r"\b(?:AL|CU|ALUMINIUM|ALUMINUM|COPPER)\b", re.I)
_HEADING_CABLE_RE = re.compile(r"\bCABLE\b", re.I)
_PART_END_RE = re.compile(r"^\s*(?:END\s+OF\b|PART[\s-]*[A-Z]{1,3}\s*:)", re.I)


def price_sheet(grid, book, brand=GL.DEFAULT_BRAND, job_thread=None, hdr=None):
    """-> (header_info, [(row_index, verdict, context), ...]).

    `hdr` may be supplied by a caller that has already located the header and
    then moved the rows underneath it -- the group-band insertion does exactly
    that. Re-inferring after the insertion would read the blank rows it just
    added; shifting the header it already has cannot.
    """
    hdr = hdr or find_header(grid)
    if hdr is None:
        return None, []
    out = []
    scope = None
    block_head = None   # the cable heading in force, e.g. "1.1kV, CU, XLPE, UNARMOURED ..."
    uom_col = _uom_column(grid, hdr)
    # An inferred header has no label row to skip: its first line is the
    # client's own, and on this tender that first line IS the scope note.
    for r in range(hdr.get("walk_from", hdr["row"] + 1), len(grid)):
        row = grid[r]

        def cell(key):
            c = hdr.get(key)
            return row[c] if c is not None and c < len(row) else None

        desc = cell("desc")
        if desc is None or not str(desc).strip():
            continue
        # A scope note updates what is in force and is not itself priced. It
        # cannot swallow a cable line: section_scope() returns None for any row
        # that describes one.
        # A cable HEADING (no unit, names a conductor, describes no single
        # cable) states the metal, the armour and "EXPLOSION PROOF" once for
        # the bare "4CX10 Sq.mm" lines under it. Read alone those lines lost
        # all three: unarmoured cables took armoured glands, explosion-proof
        # blocks took ordinary ones, and copper lines got no lug (DOC-EL-57,
        # 2026-12-17). The heading names ONE metal and ONE armour, so unlike a
        # scope note it is safe to read alongside the line.
        unit_here = (TL.norm_text(row[uom_col]) if uom_col is not None
                     and uom_col < len(row) else None)
        dtxt = str(desc).strip()
        if (not unit_here and GL.parse_cable_spec(dtxt) is None
                and _HEADING_METAL_RE.search(dtxt) and _HEADING_CABLE_RE.search(dtxt)
                and not GL.is_gland_line(dtxt)):
            block_head = dtxt
        elif _PART_END_RE.search(dtxt):
            block_head = None
        declared = section_scope(desc, brand=brand, prev=scope)
        if declared is not None:
            scope = declared
            out.append((r, _blank("Scope note - its gland/lug instruction is "
                                  "applied to the rows below."), {
                "sr": cell("sr"), "code": cell("code"),
                "desc": str(desc).strip(),
            }))
            continue
        if block_head and GL.parse_cable_spec(dtxt) is not None:
            desc = f"{dtxt} | {block_head}"
        verdict = price_row(desc, cell("cable"), cell("subcat"),
                            book, brand=brand,
                            row_text=row_inputs(row, hdr),
                            job_thread=job_thread, scope=scope)
        if uom_col is not None and verdict.get("status") != "N/A":
            u = TL.norm_text(row[uom_col] if uom_col < len(row) else None)
            u = (u or "").rstrip(".")
            if u in _LENGTH_UNITS:
                verdict = _blank(
                    f"Cable supply line (unit {row[uom_col]}) - its gland and "
                    "lugs belong on the cable end termination line for the "
                    "same cable, not here.")
            elif not u:
                verdict = _blank("No unit on this line - a description or "
                                 "sub-line, not an orderable termination.")
        out.append((r, verdict, {
            "sr": cell("sr"), "code": cell("code"),
            "desc": str(desc).strip(),
        }))
    return hdr, out


def verdict_values(v, row_no, start_col):
    """The verdict as the block's cells, in BLOCK order.

    `row_no` and `start_col` are 1-based sheet coordinates, needed because the
    Net and Total cells are FORMULAS in the team's own idiom.

    Discounts are ours to create but never to fill: the user supplies them per
    job. Written in the team's shape, `=Rate-(Rate*Disc)`, which shows the LIST
    price while the discount cell is empty -- correct, since "undiscounted" is
    exactly what an empty discount means. (The earlier `=IF(disc="","",...)`
    guard was protecting against a different formula shape that would have
    rendered zero.)

    A formula is written only where there is a rate to discount, so an unpriced
    gland or an absent shroud stays genuinely blank instead of showing 0.00.
    """
    def ref(kind):
        return f"{get_column_letter(start_col + COL[kind])}{row_no}"

    has_g = v["rate"] not in ("", None)
    has_s = v.get("shroud_rate") not in ("", None)
    has_l = v.get("lug_rate") not in ("", None)
    out = []
    for _, _, kind in BLOCK:
        if kind == "gland_size":
            out.append(v["code"])
        elif kind == "gland_rate":
            out.append(v["rate"])
        elif kind == "gland_net":
            out.append(f"={ref('gland_rate')}-({ref('gland_rate')}"
                       f"*{ref('gland_disc')})" if has_g else None)
        elif kind == "lug_qty":
            out.append(v.get("lug_qty", ""))
        elif kind == "lug_rate":
            out.append(v.get("lug_rate", ""))
        elif kind == "lug_total":
            # Rate x Qty, the team's own formula. Their Lug group is the only
            # one with a Total column, because a lug is the only line whose
            # quantity varies with the cable.
            out.append(f"={ref('lug_rate')}*{ref('lug_qty')}" if has_l else None)
        elif kind == "lug_net":
            out.append(f"={ref('lug_total')}-({ref('lug_total')}"
                       f"*{ref('lug_disc')})" if has_l else None)
        elif kind == "shroud_rate":
            out.append(v.get("shroud_rate", ""))
        elif kind == "shroud_net":
            out.append(f"={ref('shroud_rate')}-({ref('shroud_rate')}"
                       f"*{ref('shroud_disc')})" if has_s else None)
        elif kind == "total":
            # Sums the three NET cells, exactly as the team's sheet does.
            out.append(f"={ref('gland_net')}+{ref('lug_net')}+{ref('shroud_net')}"
                       if (has_g or has_s or has_l) else None)
        elif kind == "conf":
            out.append(v["confidence"])
        elif kind == "reason":
            # The SHORT reason, and nothing at all on a 100% row. The full
            # pointer list lives on `basis` and goes to the report.
            out.append(brief_reason(v))
        else:
            assert kind in BLANK_KINDS, f"unhandled column kind {kind!r}"
            out.append(None)
    return out


def conf_pct(v):
    """Numeric confidence, or None for N/A and REVIEW."""
    c = str(v.get("confidence", ""))
    return int(c.rstrip("%")) if c.rstrip("%").isdigit() else None
