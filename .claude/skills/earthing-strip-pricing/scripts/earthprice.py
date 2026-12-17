"""earthprice.py -- one BOQ line in, one verdict out.

Shared by the dry run (detect_earthing_items.py), the calculator
(calc_earthing.py) and the writer (fill_earthing_columns.py), so the three can
never disagree with each other. Touches no file.

The output block, and the rule that a re-run overwrites it in place rather
than appending another copy beside it, live here too.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earthlib as EL  # noqa: E402

# ---------------------------------------------------------------------------
# The output block
#
# Every header is prefixed "Earthing ..." or is unmistakably ours. A client
# sheet may well already have a `Material` column, and the gland skill claims a
# bare `Reason` -- on a tender carrying both cables and earthing the two blocks
# would clear each other.
# ---------------------------------------------------------------------------
OUT_HEADERS = [
    "Earthing Material", "Density Factor", "Rate/Kg", "Kg per Mtr",
    "Final Rate", "Rate UOM", "Amount",
    "Earthing Confidence", "Earthing Reason",
]
AMOUNT_COL = OUT_HEADERS.index("Amount")
FINAL_COL = OUT_HEADERS.index("Final Rate")
KG_COL = OUT_HEADERS.index("Kg per Mtr")
MONEY_COLS = {OUT_HEADERS.index("Rate/Kg"), FINAL_COL, AMOUNT_COL}
# Cells the writer turns into live formulas: verdict key -> column. Amount is
# not here because it is built from the sheet's own QTY cell, not from a verdict
# the engine can compute on its own.
FORMULA_COLS = {FINAL_COL: "final_formula", KG_COL: "kg_formula"}

# How a re-run finds its own previous block.
ANCHOR_HEADER = "Earthing Material"
# Every header this skill has ever written. Add to it, never edit it -- a
# renamed column that is not listed here gets stranded on the sheet still
# holding the previous run's numbers.
LEGACY_HEADERS = []
ALL_OUR_HEADERS = OUT_HEADERS + LEGACY_HEADERS

# ORDERED, most specific first: `find_header` takes the first label present.
# These were sets until 2026-12-04, so on a header carrying both `ITEM` (the
# item-number column) and `DESCRIPTION` the winner was set-iteration order --
# DISTRIBUTION BOQ-R2 read its item numbers as the description and found no
# strip at all. `ITEM` stays, but last.
_DESC_LABELS = ("DESCRIPTION", "ITEM DESCRIPTION", "MATERIAL DESCRIPTION",
                "DESCRIPTION OF ITEM", "DESCRIPTION OF WORK", "PARTICULARS",
                "ITEM")
_UOM_LABELS = ("UOM", "UNIT", "UNITS", "U.O.M", "U.O.M.")
# a multi-area BOQ (PILOT QTY | UTILITY QTY | ... | Total Qty.): the total wins
_QTY_LABELS = ("TOTAL QTY.", "TOTAL QTY", "TOTAL QUANTITY", "QTY", "QTY.",
               "QUANTITY", "QNTY")
_SR_LABELS = {"SR NO", "SR. NO.", "SR.NO", "SR NO.", "S.NO", "S NO", "SNO",
              "SL NO", "SL. NO.", "SR", "S. NO.", "ITEM NO", "ITEM NO."}

# Kinds another skill or category owns -- reported, not flagged.
_NA_KINDS = {
    "CABLE_TRAY", "LIGHTNING", "PROTECTION_DEVICE", "FLEX_WIRE", "CABLE_SPEC",
    "ELECTRODE", "PLATE", "CHAMBER", "JOB_WORK", "ACCESSORY", "NOT_EARTHING",
    "SCOPE_TEXT", "NO_SIZE",
}
# Kinds that are earthing material but cannot be priced by the metre -- these
# want a human eye, not silence.
_REVIEW_KINDS = {"STRIP_ASSEMBLY", "STRIP_MULTI_RUN", "NOT_A_STRIP",
                 # Round/SWG earthing conductor IS earthing material the team
                 # must quote -- this book just cannot compute it from W x T.
                 # Filed under N/A it would sit among the green FRLS wire that
                 # genuinely belongs to the cable list, and be lost.
                 "ROUND_CONDUCTOR"}

_UOM_MTR = re.compile(r"^(MTR|MTRS|MTR\.|METER|METERS|METRE|METRES|M|RMT|RM|"
                      r"RMT\.|RMTR|RMTR\.|RM\.|MT|MTS)$")
_UOM_KG = re.compile(r"^(KG|KGS|KG\.|KGS\.|KILO|KILOS|KILOGRAM|KILOGRAMS|MT\.)$")
_UOM_PIECE = re.compile(r"^(NOS|NOS\.|NO|NO\.|EACH|EA|SET|SETS|PCS|PC|JOB|LS|"
                        r"L\.S|LOT|PAIR)$")


def _asnum(v):
    """A number stays a number on the sheet. norm_num() is for display; a
    density written as the text "9" cannot be used in a formula."""
    try:
        f = float(v)
        return int(f) if f == int(f) else f
    except (TypeError, ValueError):
        return v


def _blank(reason, status="N/A"):
    return {"material": "", "density": "", "rate_kg": "", "kg_per_m": "",
            "final_rate": "", "uom": "", "amount": "",
            "kg_formula": None, "final_formula": None,
            "confidence": status, "basis": reason, "status": status,
            "kind": ""}


def find_header(grid):
    """The header row and the columns we need, by label -- never by number.

    Future BOQs differ; row numbers do not survive them.
    """
    for r, row in enumerate(grid[:25]):
        # FIRST occurrence of each label, never the last. These working sheets
        # repeat column names -- the gland enquiry carries two `Qty` and three
        # `Rate` columns -- and a plain dict comprehension keeps the last one.
        # That pointed `qty` at an empty gland column, so every row looked like
        # a heading with no quantity and NOTHING was walked at all. Silent zero.
        labels = {}
        for c, v in enumerate(row):
            k = EL.norm_text(v)
            if k and k not in labels:
                labels[k] = c
        desc = next((labels[k] for k in _DESC_LABELS if k in labels), None)
        if desc is None:
            continue
        ours = {EL.norm_text(h) for h in ALL_OUR_HEADERS}
        return {
            "row": r,
            "walk_from": r + 1,
            "inferred": False,
            "desc": desc,
            "uom": next((labels[k] for k in _UOM_LABELS if k in labels), None),
            "qty": next((labels[k] for k in _QTY_LABELS if k in labels), None),
            "sr": next((labels[k] for k in _SR_LABELS if k in labels), None),
            # Columns WE wrote on an earlier run. They are excluded from the
            # text every rule reads, so a re-run cannot read its own previous
            # answer back as if it were the client's input. The gland and panel
            # skills document the same trap.
            "ours": {c for c, v in enumerate(row) if EL.norm_text(v) in ours},
            "width": max((c for c, v in enumerate(row)
                          if v not in (None, "")), default=0) + 1,
        }
    return _infer_header(grid)


def _ours_columns(grid):
    """Columns an earlier run of OURS wrote, found by our own headers.

    Needed before any inference: our `Earthing Reason` column is long free text
    and our `Rate UOM` column reads "Rs/Mtr", so on a re-run they are the two
    best-looking candidates for the client's description and unit columns. That
    is the re-run feedback loop with the columns swapped, and it would price the
    sheet off its own previous output.
    """
    ours_txt = {EL.norm_text(h) for h in ALL_OUR_HEADERS}
    cols = set()
    for row in grid[:25]:
        for c, v in enumerate(row):
            if EL.norm_text(v) in ours_txt:
                cols.add(c)
    return cols


def _is_texty(v):
    """Real prose, not an item number and not a unit token."""
    if not isinstance(v, str):
        return False
    s = v.strip()
    return len(s) >= 8 and any(ch.isalpha() for ch in s)


def _is_uom_token(v):
    u = EL.norm_text(v).replace(" ", "")
    return bool(u) and bool(_UOM_MTR.match(u) or _UOM_KG.match(u)
                            or _UOM_PIECE.match(u))


def _infer_header(grid):
    """No labelled header row at all -- infer the columns from the shape.

    A BOQ section pasted out of a larger tender often arrives with no header:
    the Rayzon earthing extract opens straight into "12.3 EARTHING STRIPs/WIREs:"
    and then lists items with a bare "Mtr." and a number. Every one of those
    lines is perfectly readable, and the whole tab was skipped on one line for
    want of the word DESCRIPTION.

    Inference is structural (which column holds prose, which holds unit tokens,
    which holds numbers) and it has to clear a bar: prose AND a unit-or-quantity
    column. Below that bar the tab is still skipped -- guessing a layout would
    price the wrong cells in silence, which is worse than reporting nothing.
    """
    if not grid:
        return None
    ours = _ours_columns(grid)
    width = max((max((c for c, v in enumerate(r) if v not in (None, "")),
                     default=-1) for r in grid), default=-1) + 1
    if width <= 0:
        return None

    def col(c):
        return [r[c] for r in grid if c < len(r) and r[c] not in (None, "")]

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
    uom, n_uom = pick(_is_uom_token, exclude=set())
    if uom is not None and n_uom < 0.6 * len(col(uom)):
        uom, n_uom = None, 0
    desc, _ = pick(_is_texty, exclude={uom})
    if desc is None:
        return None
    qty, _ = pick(lambda v: isinstance(v, (int, float)) and
                  not isinstance(v, bool), exclude={uom, desc})
    if uom is None and qty is None:
        return None
    sr, _ = pick(lambda v: re.fullmatch(r"\d+(\.\d+)*\.?", str(v).strip())
                 is not None, exclude={uom, desc, qty})
    if sr is not None and sr > desc:
        sr = None          # a serial number sits left of the description

    # Our block's headers go on the FIRST row (its columns past the client's
    # last are empty), and the walk still starts at row 0 so that row's own text
    # is read as section context. The two are different jobs, hence two keys.
    return {"row": 0, "walk_from": 0, "inferred": True,
            "desc": desc, "uom": uom, "qty": qty, "sr": sr,
            "ours": ours, "width": width}


def row_inputs(row, hdr):
    """Everything on the row that is the client's, never ours."""
    return " ".join(str(v) for c, v in enumerate(row)
                    if v not in (None, "") and c not in hdr["ours"])


def walk(grid, hdr):
    """-> [(row_index, description, uom, qty, section_context)].

    Section context is carried down because it is the second line of defence
    on the worst trap in the corpus: `300 x 100mm Size for TUM Earthing` is
    refused on its own wording, and refused again because its section says
    Ladder Tray.
    """
    out = []
    letter_sec, num_sec = "", ""
    for r in range(hdr.get("walk_from", hdr["row"] + 1), len(grid)):
        row = grid[r]
        desc = row[hdr["desc"]] if hdr["desc"] < len(row) else None
        if desc in (None, "") or not str(desc).strip():
            continue
        uom = row[hdr["uom"]] if hdr["uom"] is not None and \
            hdr["uom"] < len(row) else None
        qty = row[hdr["qty"]] if hdr["qty"] is not None and \
            hdr["qty"] < len(row) else None
        sr = row[hdr["sr"]] if hdr["sr"] is not None and \
            hdr["sr"] < len(row) else None

        is_heading = (uom in (None, "") and qty in (None, ""))
        if is_heading:
            # A scope paragraph is not a heading. The Earthing section of this
            # BOQ opens with three paragraphs naming excavation, welding and
            # "cable tray earthing" -- carried down as context it answered for
            # every row beneath it and refused the real strips.
            text = str(desc).strip()
            if len(text) > EL.MAX_HEADING_LEN:
                continue
            s = EL.norm_text(sr)
            if s and re.fullmatch(r"[A-Z]{1,2}", s):
                letter_sec, num_sec = text, ""
            else:
                num_sec = text
            continue

        ctx = " | ".join(x for x in (letter_sec, num_sec) if x)
        out.append((r, str(desc), uom, qty, ctx))
    return out


def resolve_basis(uom, job_basis=None):
    """-> (basis, why). MTR or KG.

    The row's own unit decides; a job-level override wins when the whole
    enquiry is known to be by weight.
    """
    if job_basis:
        b = EL.norm_text(job_basis)
        b = "KG" if b.startswith("K") else "MTR"
        return b, f"basis {b} set for the job"
    u = EL.norm_text(uom).replace(" ", "")
    if _UOM_KG.match(u):
        return "KG", f"UOM {EL.norm_text(uom)} -- quoted by weight"
    if _UOM_MTR.match(u):
        return "MTR", ""
    if _UOM_PIECE.match(u):
        return "PIECE", f"UOM {EL.norm_text(uom)} -- sold per piece, not by length"
    if not u:
        return "MTR", "no UOM on the row; metre basis assumed"
    return "MTR", f"UOM {EL.norm_text(uom)} not recognised; metre basis assumed"


def price_row(desc, uom, qty, section, book, job_basis=None, as_of=None):
    """One line -> one verdict. Never raises, always explains itself."""
    kind, why = EL.classify_earthing_item(desc, section)
    if kind != EL.PRICEABLE_KIND:
        status = "REVIEW" if kind in _REVIEW_KINDS else "N/A"
        v = _blank(why, status)
        v["kind"] = kind
        return v

    parsed = EL.parse_earthing_desc(desc)
    if not parsed:
        v = _blank("calls itself a strip but no width x thickness could be "
                   "read", "REVIEW")
        v["kind"] = kind
        return v

    code, stated, mat_why = EL.resolve_material(desc, book["materials"])
    if code is None:
        v = _blank(mat_why, "REVIEW")
        v["kind"] = kind
        return v

    mrow = EL.material_row(book["materials"], code)
    density = mrow.get("density_factor")

    rrow, rate_why = EL.live_rate(book["rates"], code, as_of=as_of)
    if rrow is None:
        v = _blank(f"{stated} {parsed['size_label']} -- {rate_why}", "REVIEW")
        v["kind"] = kind
        return v
    rate_kg = rrow.get("rate_per_kg")
    eff = str(rrow.get("effective_date") or "")[:10]

    basis, basis_why = resolve_basis(uom, job_basis)
    w, t = parsed["width_mm"], parsed["thickness_mm"]
    kg_m = EL.kg_per_metre(w, t, density)

    # `bits` is the full audit trail -- it goes to `basis`, which the markdown
    # report prints and where length is free. `whys` is the short answer to the
    # ONE question the sheet's Reason cell exists for: why is this not 100%.
    # See brief_reason().
    conf = 100
    bits = [f"{stated} {parsed['size_label']}"]
    whys = []
    if mat_why:
        bits.append(mat_why)
        # A material substitution (Hot Dip GI priced as plain GI) does not move
        # the confidence -- same factor, same rate -- but it IS a decision the
        # estimator could disagree with, so it survives onto the row even at
        # 100%. The line still prints the material as it was written.
        whys.append(mat_why)

    if basis == "PIECE":
        v = _blank(f"{stated} {parsed['size_label']} -- {basis_why}; a length "
                   "is needed before a piece can be priced", "REVIEW")
        v["kind"] = kind
        return v

    # The calculation goes IN the cell, as a live formula, exactly as the team's
    # own `Earthing Strip Calculation Method.xlsx` writes it (`=125*8*8*85/1000`
    # in its Final Rate column). User, 2026-07-30: "I always want you to show the
    # calculation as well... just show the calculation in the final rate." So
    # there is no separate working column -- the rate cell IS the working, and it
    # still displays 680.00. Literal numbers, not cell references: their sheet
    # does it that way, and the point is to SEE the four figures.
    nw, nt, nd = EL.norm_num(w), EL.norm_num(t), EL.norm_num(density)
    kg_formula = f"={nw}*{nt}*{nd}/1000"
    if basis == "KG":
        final = float(rate_kg)
        final_formula = None       # no formula is run: the per-kg rate IS the rate
        uom_out = "Rs/Kg"
        bits.append("quoted by weight -- no formula run, the per-kg rate is "
                    "the rate")
        bits.append(f"{EL.norm_num(round(kg_m, 4))} Kg/Mtr if ever needed by "
                    "length")
    else:
        final = EL.rate_per_metre(w, t, density, rate_kg)
        # Divide by 1000 LAST, as the team's formula does -- `kg*rate` gives
        # 3780.0000000000005, the same maths and a visibly different number.
        final_formula = f"={nw}*{nt}*{nd}*{EL.norm_num(rate_kg)}/1000"
        uom_out = "Rs/Mtr"
        bits.append(f"{EL.norm_num(w)}x{EL.norm_num(t)}x{EL.norm_num(density)}"
                    f"/1000 = {EL.norm_num(round(kg_m, 4))} Kg/Mtr")

    bits.append(f"Rs {EL.norm_num(rate_kg)}/Kg w.e.f. {eff}")

    if basis_why and basis != "KG":
        conf = min(conf, 75)
        bits.append(basis_why)
        whys.append(basis_why)
    if not EL.is_standard_size(w, t, mrow.get("standard_sizes_mm")):
        conf = min(conf, 90)
        note = f"{parsed['size_label']} is not one of the sizes on hand"
        bits.append(note)
        whys.append(note)
    if rate_why:
        conf = min(conf, 75)
        bits.append(rate_why)
        whys.append(rate_why)
    cover = EL._NEEDS_EYE.search(EL.norm_text(desc))
    if cover:
        # Name what was actually found. "tinning" on a line that said PVC
        # sleeves is the kind of wrong-but-safe reason the skill forbids.
        conf = min(conf, 60)
        note = (f"CONFIRM: {cover.group(0).lower()} is a covering this rate "
                "does not cover -- bare strip only")
        bits.append(note)
        whys.append(note)

    # The material-only caveat is a standing condition of every figure this
    # skill produces, not a per-row doubt. It stays on `basis` (report) and the
    # writer states it ONCE under the block; repeating it on every row is what
    # made a 100% line carry 200 characters saying nothing was wrong with it.
    bits.append(EL.MATERIAL_ONLY_NOTE)

    return {
        "material": stated,
        "density": _asnum(density),
        "rate_kg": float(rate_kg),
        "kg_per_m": round(kg_m, 4),
        "final_rate": round(final, 2),
        "uom": uom_out,
        "amount": "",          # the writer makes this a live formula
        "kg_formula": kg_formula,
        "final_formula": final_formula,
        "confidence": f"{conf}%",
        "basis": " · ".join(b for b in bits if b),
        "_whys": whys,
        "status": "PRICED",
        "kind": kind,
    }


def brief_reason(v):
    """What goes in the sheet's Reason cell. -> a short string, often empty.

    User instruction, 2026-07-30: "for all where you are mentioning 100%, don't
    give me the reason." So the cell answers exactly one question -- *why is
    this not 100%* -- and says nothing at all when there is nothing to answer.
    A 100% row is clean size + clean material + live rate; the arithmetic that
    produced it is already sitting in the Density Factor, Rate/Kg and Kg per Mtr
    columns beside it, so restating it in prose buries the rows that DO need an
    eye. Same rule the gland skill follows.

    Nothing is lost: the full pointer list stays on `basis`, and the markdown
    report prints it, where length is free.
    """
    # REVIEW and N/A first -- those rows carry no percentage and their whole
    # explanation IS why nothing was priced. A REVIEW that does not say why it
    # is a REVIEW is useless.
    if conf_pct(v) is None:
        return str(v.get("basis") or "")
    return " · ".join(str(w).strip() for w in (v.get("_whys") or [])
                      if str(w).strip())


def verdict_values(v):
    """The verdict as output cells, in OUT_HEADERS order.

    Amount is None: ours to create, never ours to fill with a value. The
    writer replaces it with a guarded formula over the sheet's own QTY cell.
    """
    return [v["material"], v["density"], v["rate_kg"], v["kg_per_m"],
            v["final_rate"], v["uom"], None,
            v["confidence"], brief_reason(v)]


def conf_pct(v):
    """Numeric confidence, or None for N/A and REVIEW."""
    c = str(v.get("confidence", ""))
    return int(c.rstrip("%")) if c.rstrip("%").isdigit() else None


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

    # --- find_header: by label, and the FIRST of a repeated label -----------
    # Shaped on the real gland enquiry, which repeats Qty and Rate. Keeping the
    # last `Qty` pointed at an empty column and walked zero rows -- silently.
    grid = [
        ["CATEGORIZED ENQUIRY", None, None, None, None],
        ["Sr No", "Material Description", "UOM", "Qty", "Remarks",
         "Category", "Size", "Rate", "Qty", "Rate"],
        ["1", "50 X 6mm Cu. Earthing Strip", "Mtr", 120, "", "Earthing",
         "", "", "", ""],
        ["2", "Earthing Junction Box", "Nos.", 4, "", "Earthing", "", "", "", ""],
    ]
    hdr = find_header(grid)
    ok(hdr is not None, "header found on row 2")
    eq(hdr["row"], 1, "header row index")
    eq(hdr["desc"], 1, "Material Description column")
    eq(hdr["uom"], 2, "UOM column")
    eq(hdr["qty"], 3, "the FIRST Qty column, not the repeated one")
    eq(hdr["sr"], 0, "Sr No column")
    rows = walk(grid, hdr)
    eq(len(rows), 2, "both data rows walked despite duplicate headers")
    eq(rows[0][1], "50 X 6mm Cu. Earthing Strip", "first row description")

    # --- our own columns are excluded from what the rules read -------------
    grid2 = [["Sr No", "Description", "UOM", "Qty"] + OUT_HEADERS,
             ["1", "50 X 6mm Cu. Earthing Strip", "Mtr", 10,
              "Copper", 9, 1400, 2.7, 3780, "Rs/Mtr", "", "100%", "prev run"]]
    h2 = find_header(grid2)
    ok(h2["ours"], "our own columns are identified")
    txt = row_inputs(grid2[1], h2)
    ok("prev run" not in txt, "a previous run's reason is not read back")
    ok("Earthing Strip" in txt, "the client's own text still is")

    # --- no header at all --------------------------------------------------
    eq(find_header([["GA CALCULATION"], ["Panel", 1]]), None,
       "a sheet with no DESCRIPTION header and no shape is skipped")

    # --- headers INFERRED: a BOQ section pasted with no header row ---------
    g4 = [[12.3, "EARTHING STRIPs/WIREs:", None, None],
          [None, None, None, None],
          [None, "A" * 300, None, None],                     # scope paragraph
          ["12.2.1", "125 x 8  mm  GI. Strip (Main Grid)", "Mtr.", 3655],
          [None, None, None, None],
          ["12.2.2", "75 x 6  mm  CU Strip (Neutral)", "Mtr.", 860]]
    h4 = find_header(g4)
    ok(h4 is not None and h4["inferred"], "a header-less section is inferred")
    eq(h4["desc"], 1, "the prose column is the description")
    eq(h4["uom"], 2, "the unit-token column is the UOM")
    eq(h4["qty"], 3, "the numeric column is the quantity")
    eq(h4["sr"], 0, "the item-number column sits left of the description")
    eq(h4["row"], 0, "our headers go on the first row")
    w4 = walk(g4, h4)
    eq(len(w4), 2, "both items walked despite blank rows between them")
    ok("EARTHING" in w4[0][4], "row 0 is still read as section context")
    ok("A" * 300 not in w4[0][4], "the scope paragraph is still not context")

    # A re-run must not read OUR columns as the client's. Reason is long prose
    # and Rate UOM reads "Rs/Mtr" -- the two best decoys on the sheet.
    g5 = [[12.3, "EARTHING:", None, None] + OUT_HEADERS,
          ["12.2.1", "125 x 8 mm GI. Strip", "Mtr.", 3655,
           "GI", 8, 85, 8.0, 680, "Rs/Mtr", "", "100%",
           "a long previous reason that must never be read as a description"],
          ["12.2.2", "75 x 6 mm CU Strip", "Mtr.", 860,
           "Copper", 9, 1400, 4.05, 5670, "Rs/Mtr", "", "90%",
           "another long previous reason sitting in our own Reason column"]]
    h5 = find_header(g5)
    ok(h5 is not None and h5["inferred"], "still inferred on a re-run")
    eq(h5["desc"], 1, "the client's description wins over our Reason column")
    eq(h5["uom"], 2, "the client's UOM wins over our Rate UOM column")
    ok("previous reason" not in row_inputs(g5[1], h5),
       "our own previous output is not read back")

    # Below the bar -- prose but no unit and no quantity anywhere.
    eq(find_header([["Notes"], ["some long prose here with no numbers"]]), None,
       "prose alone is not enough to infer a layout")

    # --- headings vs data rows --------------------------------------------
    g3 = [["SL. NO.", "DESCRIPTION", "UNIT", "QUANTITY"],
          ["M", "Earthing ", None, None],                    # letter section
          ["1", "Supply & laying of Copper Flats", None, None],  # sub-heading
          ["1.1", "50x6 mm Copper earth flat", "Meter", 2600],
          ["2", "A" * 200, None, None],                       # scope paragraph
          ["2.1", "25x3 mm Copper flat", "Meter", 100]]
    h3 = find_header(g3)
    w3 = walk(g3, h3)
    eq(len(w3), 2, "only the two priceable rows are walked")
    ok(w3[0][4].startswith("Earthing"), "letter section carried down")
    ok("Supply & laying" in w3[0][4], "sub-heading carried down too")
    ok("A" * 200 not in w3[1][4], "a scope paragraph is NOT carried down")

    # --- the basis switch --------------------------------------------------
    eq(resolve_basis("Mtr")[0], "MTR", "Mtr -> metre basis")
    eq(resolve_basis("Meter")[0], "MTR", "Meter -> metre basis")
    eq(resolve_basis("KG")[0], "KG", "KG -> weight basis")
    eq(resolve_basis("Nos.")[0], "PIECE", "Nos. is neither")
    eq(resolve_basis("Mtr", job_basis="KG")[0], "KG", "job flag overrides")
    eq(resolve_basis("")[0], "MTR", "blank UOM assumes metre")
    ok(resolve_basis("")[1], "...and says it assumed")
    ok(not resolve_basis("Mtr")[1], "a plain Mtr needs no excuse")

    # --- the block contract ------------------------------------------------
    eq(len(OUT_HEADERS), 9, "nine output columns")
    eq(OUT_HEADERS[AMOUNT_COL], "Amount", "AMOUNT_COL points at Amount")
    eq(OUT_HEADERS[FINAL_COL], "Final Rate", "FINAL_COL points at Final Rate")
    eq(ANCHOR_HEADER, OUT_HEADERS[0], "the anchor is the first column")
    ok(all(h in ALL_OUR_HEADERS for h in OUT_HEADERS),
       "every current header is in ALL_OUR_HEADERS")
    ok(verdict_values(_blank("x"))[AMOUNT_COL] is None,
       "Amount is never given a value here")

    # --- the calculation IS the Final Rate cell ----------------------------
    eq(FORMULA_COLS[FINAL_COL], "final_formula", "Final Rate takes a formula")
    eq(FORMULA_COLS[KG_COL], "kg_formula", "Kg per Mtr takes one too")
    ok(OUT_HEADERS.count("Final Rate") == 1 and
       not any("FORMULA" in h.upper() or "WORKING" in h.upper()
               for h in OUT_HEADERS),
       "no separate working column -- the rate cell carries the calculation")
    eq(_blank("x")["final_formula"], None,
       "an N/A row has no formula to show")

    # --- the Reason cell: blank at 100%, one short line below it -----------
    eq(brief_reason({"confidence": "100%", "_whys": [], "basis": "long story"}),
       "", "a 100% row says nothing in the Reason cell")
    eq(brief_reason({"confidence": "90%", "basis": "long story",
                     "_whys": ["75 x 8mm is not one of the sizes on hand"]}),
       "75 x 8mm is not one of the sizes on hand",
       "a 90% row says why it is not 100%")
    eq(brief_reason(_blank("it is a cable tray")), "it is a cable tray",
       "an N/A row keeps its whole explanation")
    eq(brief_reason(_blank("fixed length in a box", "REVIEW")),
       "fixed length in a box", "a REVIEW row keeps its whole explanation")
    ok(EL.MATERIAL_ONLY_NOTE not in
       brief_reason({"confidence": "90%", "_whys": ["short"], "basis": "x"}),
       "the material-only caveat is not repeated on every row")
    eq(conf_pct({"confidence": "90%"}), 90, "conf_pct reads a percent")
    eq(conf_pct({"confidence": "REVIEW"}), None, "REVIEW has no percent")
    eq(_asnum("9"), 9, "a density stays a number")
    ok(isinstance(_asnum(8.0), int), "8.0 becomes 8")

    print(f"earthprice self-test: {checks - len(failed)}/{checks} passed")
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_selftest())
