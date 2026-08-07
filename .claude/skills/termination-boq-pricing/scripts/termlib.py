"""Shared library for the cable-termination pricing category.

Single source of truth for:
  - the termination-master schema (sheet -> column order)
  - the item-class taxonomy (gland / shroud / lug / ferrule / tool ...)
  - supplier-text normalization: OD ranges, size+hole tokens, part codes
  - small openpyxl read/append helpers

Scope note: this category covers CABLE TERMINATION ACCESSORIES -- glands,
shrouds, earth tags, lugs, terminals, ferrules and crimping tools. It is a
SEPARATE category from cable pricing (pricing/cable-price-master.xlsx) and from
panel pricing (panels/panel-master.xlsx). Do not merge them: a cable is looked
up by an exact description, a gland by which OD *band* the cable falls into.

This file is dependency-light (openpyxl only). If a second skill in this
category is ever added, COPY it verbatim and keep the copies identical -- the
same rule the cable and panel categories follow.
"""
import re
import unicodedata

import openpyxl

# --------------------------------------------------------------------------
# Schema (must match init_termination_master.py)
# --------------------------------------------------------------------------
SCHEMA = {
    # One row per ORDERABLE part number. Where a supplier prints one product
    # code at three prices (inch / metric / NPT entry thread) that is three
    # rows, because it is three different things to order. Same for the
    # stainless glands, which print an SS304 and an SS316 price on one line.
    "catalog": [
        "part_id", "brand", "item_class", "product_family",
        "product_code", "product_code_norm", "description",
        # lug / terminal / ferrule spec
        "size_mm2", "size_max_mm2", "hole_dia_mm", "length_mm",
        # gland spec
        "od_min_mm", "od_max_mm", "thread_standard", "thread_size",
        "gland_size_mm",
        # shared spec
        "material", "armour_applicability", "protection_ip", "gas_group",
        # a shroud / earth tag belongs to a gland
        "fits_code",
        # commercial
        "rate", "rate_uom", "pack_per_box",
        # version / audit
        "effective_date", "source_pdf", "source_page", "ingested_at",
        "superseded", "superseded_by", "notes",
    ],
    "brands": [
        "canonical_name", "aliases", "has_price_list", "latest_effective",
        "item_classes", "notes",
    ],
    "ingestion_log": [
        "log_id", "brand", "original_filename", "archived_path",
        "effective_date", "catalog_rows", "ingested_at", "ex_gst", "notes",
    ],
    # NO DISCOUNTS SHEET, on the user's instruction (2026-07-27): "I don't want
    # you to create any master [for discounting]... on a case-to-case basis you
    # can just pass the discount. We will tell you." Trade terms move per job
    # and per negotiation, so storing them would go stale silently and quote a
    # wrong net price with full confidence. Every rate in `catalog` is the
    # PRINTED LIST PRICE; a discount is supplied at query time
    # (`find_gland.py --discount`, `find_lug.py --discount`) and never persisted.
    #
    # (cores, size, conductor, armour) -> cable outside diameter, which is what
    # turns a BOQ cable line into a gland OD band. Comes from the CABLE maker's
    # catalogue, not from either termination price list.
    "cable_od": [
        "od_id", "cable_brand", "cores", "size_mm2", "conductor", "armour",
        "od_mm", "od_tol_mm", "source", "effective_date", "notes",
    ],
    # The team's OWN finished answer: this cable -> this gland, per gland kind.
    # `cable_od` is cable physics and answers for any maker; this is the
    # assignment against ONE gland brand's range, so it is a separate sheet.
    # Braco (or any future maker) drops in as more rows here without touching a
    # single diameter, and a maker with no mapping still gets selected by
    # band-searching the same `cable_od` diameter.
    #
    # A row is the team's decision, not a derivation -- where it disagrees with
    # the band arithmetic the row wins and the difference is reported.
    "gland_map": [
        "map_id", "cable_brand", "cores", "size_mm2", "conductor", "armour",
        "gland_brand", "gland_kind", "gland_size_mm", "product_code",
        "resolved_code", "source", "source_row", "effective_date", "notes",
    ],
}

# The four gland kinds the End Termination Kit master assigns per cable. These
# are the sheet's own column headings, not our invention.
#   SC  single-compression medium duty (IP55)
#   DC  double-compression medium duty (IP65)
#   WP  weatherproof, armoured or unarmoured (IP66)   -- Metal Craft MCW
#   FLP flameproof (IP66)                             -- Metal Craft MCF
GLAND_KINDS = ("SC", "DC", "WP", "FLP")

# A catalog row is uniquely identified by these, for idempotent appends and for
# supersession. thread_standard and material are IN the key on purpose: MCF 07
# is a different orderable part at each of three thread standards, and SSW 001S
# is a different part in SS304 and SS316.
CATALOG_KEY = [
    "brand", "item_class", "product_code_norm", "thread_standard",
    "material", "effective_date",
]
# Same variant, ignoring the date -- this is what supersession groups on.
VARIANT_KEY = [k for k in CATALOG_KEY if k != "effective_date"]

# A cable_od row is identified by the cable, not by a part number: the same
# (cores, size, conductor, armour) from one maker has one diameter.
CABLE_OD_KEY = [
    "cable_brand", "cores", "size_mm2", "conductor", "armour", "effective_date",
]

# A gland_map row is the same cable identity PLUS which maker's range and which
# gland kind it was decided for. The kind is in the key because one cable has
# four different right answers (SC / DC / WP / FLP), and the gland brand is in
# it because Metal Craft's answer must never stand in for anyone else's.
GLAND_MAP_KEY = [
    "cable_brand", "cores", "size_mm2", "conductor", "armour",
    "gland_brand", "gland_kind", "effective_date",
]

# --------------------------------------------------------------------------
# Controlled vocabularies
# --------------------------------------------------------------------------
ITEM_CLASSES = {
    # cable entry
    "GLAND", "SHROUD", "EARTH_TAG", "STOPPING_PLUG", "REDUCER_ADAPTER",
    # crimped terminations
    "LUG_RING", "LUG_RING_INSULATED", "LUG_FORK", "LUG_FORK_INSULATED",
    "LUG_PIN", "LUG_TUBE", "LUG_REDUCER", "LUG_SNAP_ON", "LUG_SOLDER_RING",
    "LUG_ALUMINIUM", "LUG_BIMETAL",
    # sleeves / connectors
    "END_SLEEVE", "END_SLEEVE_TWIN", "INLINE_CONNECTOR",
    # equipment and consumables
    "TOOL", "CONSUMABLE",
}

# Which classes are lug-shaped (spec is size + hole) vs gland-shaped (spec is
# an OD band). Drives validation -- a GLAND with no OD band is an error, a
# LUG_RING with no OD band is normal.
GLAND_SHAPED = {"GLAND", "SHROUD", "EARTH_TAG", "STOPPING_PLUG",
                "REDUCER_ADAPTER"}
LUG_SHAPED = {c for c in ITEM_CLASSES if c.startswith("LUG_")} | {
    "END_SLEEVE", "END_SLEEVE_TWIN", "INLINE_CONNECTOR"}

MATERIALS = {
    "BRASS", "BRASS_NICKEL", "NYLON", "SS304", "SS316",
    "CU", "AL", "BIMETAL", "PVC", "LSF", "STEEL", "NA",
}

# ET = the supplier's inch/BSP "Entry Thread" column. They print ET, Metric and
# NPT prices side by side for the SAME product code and they are NOT equal:
# MCF 07 is 1708 / 1759 / 1831. Never collapse them, never guess which one.
THREAD_STANDARDS = {"ET", "METRIC", "NPT", "PG", "NA"}

ARMOUR_APPLICABILITY = {"armoured", "unarmoured", "NA"}

# Flameproof glands are certified per gas group and priced differently:
# MCF 07 (IIA/IIB) is 1708, MCF IIC 07 is 1794 at the same OD band.
GAS_GROUPS = {"IIA-IIB", "IIC", "NA"}

RATE_UOMS = {"per_piece", "per_set"}


# --------------------------------------------------------------------------
# Normalization
# --------------------------------------------------------------------------
def norm_num(v):
    """Canonical string for a number so 4, 4.0, '4' all compare equal.

    Carried over from pricelib/panellib -- the cable system hit a real
    idempotency bug when 4 and 4.0 hashed differently.
    """
    if v is None or v == "":
        return ""
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except (TypeError, ValueError):
        return str(v)


_DASHES = "‐‑‒–—―−­"
_DASH_RE = re.compile("[" + _DASHES + "]")
_WS_RE = re.compile(r"\s+")
_PUA_RE = re.compile(r"[-]")
# Both suppliers print inch marks as ", '', U+2033 and the curly quotes.
_QUOTES = {"‘": "'", "’": "'", "“": '"', "”": '"',
           "′": "'", "″": '"', "�": '"'}


def norm_text(s):
    """Fold a free-text cell to a stable comparison key.

    NFKC -> strip PDF private-use glyphs -> fold every Unicode dash to '-' ->
    normalize inch marks -> collapse whitespace -> strip -> upper.
    """
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    s = _PUA_RE.sub("", s)
    for bad, good in _QUOTES.items():
        s = s.replace(bad, good)
    s = _DASH_RE.sub("-", s)
    s = _WS_RE.sub(" ", s)
    return s.strip().upper()


_CODE_STRIP_RE = re.compile(r"[^A-Z0-9./]")


def norm_code(s):
    """Canonical form of a supplier part code.

    Suppliers are inconsistent about spaces and separators inside their own
    catalogue numbers -- Braco prints both 'ESI-1.5-12' and 'ESI 1.5-12', and
    'CT - 05' with spaces around the dash. Folding to letters/digits/dot/slash
    makes those the same part. The slash is KEPT because Metal Craft's smaller
    glands are identified by a fractional thread size (BPW 3/8") and dropping
    it would merge 3/8" with 38.
    """
    return _CODE_STRIP_RE.sub("", norm_text(s))


def variant_sig(rec, key=None):
    """Stable signature tuple for a catalog row's identity."""
    return tuple(norm_code(rec.get(k)) if k == "product_code_norm"
                 else norm_text(rec.get(k))
                 for k in (key or CATALOG_KEY))


# --------------------------------------------------------------------------
# Supplier-text parsers
# --------------------------------------------------------------------------
_NUM = r"\d+(?:\.\d+)?"
_OD_RE = re.compile(r"^\s*(" + _NUM + r")\s*-+\s*(" + _NUM + r")\s*$")


def parse_od_range(text):
    """'08 - 12' / '16.5-18.5' / '9.0-13.5' -> (8.0, 12.0) / ...

    Returns (None, None) when the cell is not a range. Both suppliers print
    the band with wildly varying spacing and leading zeros.
    """
    m = _OD_RE.match(norm_text(text))
    if not m:
        return (None, None)
    lo, hi = float(m.group(1)), float(m.group(2))
    return (lo, hi) if lo <= hi else (hi, lo)


def parse_size_token(text):
    """Parse Braco's conflated SIZE cell into (size_min, size_max, second).

    The lists pack up to three numbers into one cell and the meaning of the
    last one depends on the table:
        '2.5'        -> (2.5, None, None)      plain size
        '1.5-3.1'    -> (1.5, None, 3.1)       size + bolt hole
        '70-10.2'    -> (70,  None, 10.2)      size + bolt hole
        '4-6-4.1'    -> (4,   6,    4.1)       size RANGE + bolt hole
        '4-6'        -> (4,   6,    None)      size range (E BOLT is its own column)
        '0.5-6'      -> (0.5, None, 6)         ferrule size + barrel length

    `second` is the bolt-hole diameter for lug classes and the barrel length
    for ferrules -- the CALLER decides which column it lands in, because the
    number alone cannot tell you.

    Note the '4--6' typo: Braco prints a doubled dash on three rows of the
    non-insulated ring-terminal table where every other row uses one. The
    regex tolerates runs of dashes so those do not become phantom sizes.
    """
    t = norm_text(text)
    if not t:
        return (None, None, None)
    parts = [p for p in re.split(r"-+", t) if p != ""]
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return (None, None, None)
    if len(nums) == 1:
        return (nums[0], None, None)
    if len(nums) == 2:
        # A two-number cell is size+second, EXCEPT when it is a genuine size
        # range. Ranges only ever run between standard conductor sizes and the
        # second number is larger; a bolt hole is a physical hole diameter and
        # in these lists is always <= 25 while sitting next to a size that is
        # not its neighbour in the standard series.
        lo, hi = nums
        if _is_size_range(lo, hi):
            return (lo, hi, None)
        return (lo, None, hi)
    return (nums[0], nums[1], nums[2])


# The standard conductor series both suppliers tabulate against.
STD_SIZES = [0.5, 0.75, 1.0, 1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95,
             120, 150, 185, 240, 300, 400, 500, 630]


def _is_size_range(lo, hi):
    """True when (lo, hi) are adjacent standard conductor sizes, e.g. 4-6."""
    if lo not in STD_SIZES or hi not in STD_SIZES:
        return False
    i, j = STD_SIZES.index(lo), STD_SIZES.index(hi)
    return 0 < j - i <= 2


def snap_size(v):
    """Snap a parsed size onto the standard series when it is within rounding.

    Guards against a scanned '2,5' or '25' misread. Returns the value unchanged
    when it is not close to any standard size -- this NEVER invents a size, it
    only canonicalizes 1.0 vs 1 and 2.50 vs 2.5.
    """
    if v is None:
        return None
    for s in STD_SIZES:
        if abs(float(v) - s) < 1e-9:
            return s
    return v


# The standard core counts. 3.5 is a real core count, not a typo for 3 or 4:
# a 3.5-core cable has a reduced-section neutral and is the workhorse of every
# LT aluminium run in this corpus.
STD_CORES = [1, 2, 3, 3.5, 4, 5, 6, 7, 8, 10, 12, 14, 16, 19, 24, 27, 30, 37]


def snap_cores(v):
    """Canonicalize a core count so 3.0 and 3 are one thing, 3.5 stays 3.5.

    Like snap_size, this NEVER invents a value -- an unrecognized count is
    returned unchanged so it can be reported rather than silently rounded.
    """
    if v is None:
        return None
    f = float(v)
    for c in STD_CORES:
        if abs(f - c) < 1e-9:
            return c
    return f


def od_sig(rec):
    """Identity of a cable_od row: the cable, not a part number."""
    return tuple(norm_num(rec.get(k)) if k in ("cores", "size_mm2")
                 else norm_text(rec.get(k))
                 for k in CABLE_OD_KEY)


def gmap_sig(rec):
    """Identity of a gland_map row: the cable + whose range + which kind."""
    return tuple(norm_num(rec.get(k)) if k in ("cores", "size_mm2")
                 else norm_text(rec.get(k))
                 for k in GLAND_MAP_KEY)


def cable_sig(rec):
    """The cable alone -- the join between cable_od and gland_map.

    Deliberately excludes the date and the gland columns, so a diameter row and
    its four gland assignments hash to the same thing.
    """
    return tuple(norm_num(rec.get(k)) if k in ("cores", "size_mm2")
                 else norm_text(rec.get(k))
                 for k in ("cable_brand", "cores", "size_mm2", "conductor",
                           "armour"))


_THREAD_RE = re.compile(r"^M\s*(\d+)$")


def classify_thread(text):
    """'M40' -> ('METRIC', 'M40');  '1 1/2\"' -> ('ET', '1 1/2\"');
       '1 1/4\" NPT' -> ('NPT', '1 1/4\"');  'PG-16' -> ('PG', 'PG-16').

    Returns ('NA', '') for a blank cell. The standard is what the price
    belongs to, so it must come from the COLUMN the price was printed under --
    this function only cross-checks the size text against that column.
    """
    t = norm_text(text)
    if not t:
        return ("NA", "")
    if "NPT" in t:
        return ("NPT", _WS_RE.sub(" ", t.replace("NPT", "")).strip())
    if t.startswith("PG"):
        return ("PG", t)
    if _THREAD_RE.match(t.replace(" ", "")):
        return ("METRIC", t.replace(" ", ""))
    return ("ET", t)


def band_contains(od, lo, hi):
    """Is a cable OD inside a gland's band? Inclusive at both ends.

    Bands are printed back-to-back (08-12, 12-16.5) so the endpoints overlap;
    the caller must break that tie deliberately, this only reports membership.
    """
    if od is None or lo is None or hi is None:
        return False
    return float(lo) <= float(od) <= float(hi)


def synth_code(family, *bits):
    """Build an identity for a part the supplier printed with NO part number.

    Metal Craft's whole medium-duty page (single- and double-compression IP55 /
    IP65) is identified only by size and thread -- there is no catalogue number
    column at all. Those rows still need a stable identity, so we mint one from
    what IS printed and flag it in `notes`. The '~' prefix marks it as ours so
    it can never be mistaken for something to quote at a supplier.
    """
    parts = [norm_text(family)] + [norm_text(b) for b in bits if b not in
                                   (None, "")]
    # Strip any marker already on an input so building an identity FROM a
    # synthetic one (a shroud named after a code-less gland) yields '~A-B',
    # not '~A-~B'.
    body = "-".join(p.replace(" ", "").lstrip("~") for p in parts if p)
    return "~" + body


def is_synthetic(code):
    return str(code or "").startswith("~")


# --------------------------------------------------------------------------
# openpyxl helpers
# --------------------------------------------------------------------------
def ensure_sheet(path, sheet):
    """Create `sheet` with its SCHEMA header row if the master predates it.

    Additive only: an existing sheet is left completely alone, headers and all.
    This is how a schema addition reaches a live price book without a rebuild --
    the same reason `cable_od` was created empty on day one. Returns True if it
    had to create the sheet.
    """
    wb = openpyxl.load_workbook(path)
    if sheet in wb.sheetnames:
        return False
    ws = wb.create_sheet(sheet)
    ws.append(SCHEMA[sheet])
    ws.freeze_panes = "A2"
    wb.save(path)
    return True


def read_sheet(path, sheet):
    """Return list[dict] of rows in `sheet`, keyed by header names."""
    wb = openpyxl.load_workbook(path, data_only=True)
    if sheet not in wb.sheetnames:
        return []
    ws = wb[sheet]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h) if h is not None else "" for h in rows[0]]
    out = []
    for r in rows[1:]:
        if all(v is None for v in r):
            continue
        out.append({headers[i]: r[i] for i in range(len(headers))})
    return out


def append_rows(path, sheet, records):
    """Append list[dict] to `sheet`, aligning to that sheet's header order."""
    wb = openpyxl.load_workbook(path)
    ws = wb[sheet]
    cols = SCHEMA[sheet]
    for rec in records:
        ws.append([rec.get(c, None) for c in cols])
    wb.save(path)
    return len(records)


def next_seq(existing_ids, prefix):
    """Next zero-padded sequence id like TRM-00001 given existing ids."""
    mx = 0
    for i in existing_ids:
        if i and str(i).startswith(prefix + "-"):
            try:
                mx = max(mx, int(str(i).split("-")[-1]))
            except ValueError:
                pass
    return f"{prefix}-{mx + 1:05d}"


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------
def _selftest():
    checks, failed = 0, []

    def eq(got, want, label):
        nonlocal checks
        checks += 1
        if got != want:
            failed.append(f"{label}: got {got!r}, want {want!r}")

    # --- OD ranges, as printed by both suppliers ------------------------
    eq(parse_od_range("08 - 12"), (8.0, 12.0), "od plain")
    eq(parse_od_range("16.5 - 18.5"), (16.5, 18.5), "od decimal")
    eq(parse_od_range("9.0-13.5"), (9.0, 13.5), "od no spaces")
    eq(parse_od_range("54 - 60"), (54.0, 60.0), "od MCW 011")
    eq(parse_od_range("33-36"), (33.0, 36.0), "od unarmoured MCW 07 UN")
    eq(parse_od_range("2.00 - 6.00"), (2.0, 6.0), "od IP68 PG-7")
    eq(parse_od_range("FL 5"), (None, None), "od not a range")
    eq(parse_od_range(""), (None, None), "od blank")

    # --- Braco's conflated size cells -----------------------------------
    eq(parse_size_token("2.5"), (2.5, None, None), "size plain")
    eq(parse_size_token("1.5-3.1"), (1.5, None, 3.1), "size+hole")
    eq(parse_size_token("70-10.2"), (70.0, None, 10.2), "CT-17 size+hole")
    eq(parse_size_token("4-6-4.1"), (4.0, 6.0, 4.1), "range+hole RF-243")
    eq(parse_size_token("4-6"), (4.0, 6.0, None), "genuine size range")
    eq(parse_size_token("4--6"), (4.0, 6.0, None), "the 4--6 typo")
    eq(parse_size_token("0.5-6"), (0.5, None, 6.0), "ES-08 size+length")
    eq(parse_size_token("25-8.2"), (25.0, None, 8.2), "OC-77")
    eq(parse_size_token(""), (None, None, None), "size blank")
    eq(parse_size_token("TYQK-70"), (None, None, None), "size non-numeric")

    # --- part codes ------------------------------------------------------
    eq(norm_code("CT - 05"), "CT05", "code spaces round dash")
    eq(norm_code("ESI 1.5-12"), "ESI1.512", "code space typo")
    eq(norm_code("ESI-1.5-12"), "ESI1.512", "code dash form -> same part")
    eq(norm_code("MCF IIC 07"), "MCFIIC07", "code gas group kept")
    eq(norm_code("MCW 011S"), "MCW011S", "code trailing S kept")
    eq(norm_code('BPW 3/8"'), "BPW3/8", "code fraction kept")
    checks += 1
    if norm_code("MCF 07") == norm_code("MCF IIC 07"):
        failed.append("gas group must not fold away")

    # --- thread standards -------------------------------------------------
    eq(classify_thread("M40"), ("METRIC", "M40"), "thread metric")
    eq(classify_thread('1 1/2"'), ("ET", '1 1/2"'), "thread inch")
    eq(classify_thread('1 1/4" NPT'), ("NPT", '1 1/4"'), "thread npt")
    eq(classify_thread("PG-16"), ("PG", "PG-16"), "thread pg")
    eq(classify_thread(""), ("NA", ""), "thread blank")

    # --- OD band membership ----------------------------------------------
    checks += 1
    if not band_contains(34.5, 33, 37):
        failed.append("34.5 must sit in the MCF 07 band 33-37")
    checks += 1
    if band_contains(38, 33, 37):
        failed.append("38 must NOT sit in the 33-37 band")

    # --- synthetic identities --------------------------------------------
    eq(is_synthetic(synth_code("MCI SC MEDIUM IP55", "25mm", '1"')), True,
       "synthetic flagged")
    eq(is_synthetic("MCF 07"), False, "real code not flagged")

    # --- numbers and identity --------------------------------------------
    eq(norm_num(4), "4", "num int")
    eq(norm_num(4.0), "4", "num float-int")
    eq(norm_num(2.5), "2.5", "num decimal")
    eq(norm_num(None), "", "num none")
    eq(snap_size(1.0), 1.0, "snap standard")
    eq(snap_size(3.3), 3.3, "snap leaves unknown alone")
    eq(snap_cores(3.0), 3, "cores int")
    eq(snap_cores(3.5), 3.5, "3.5 core is real, not a typo")
    eq(snap_cores(9), 9.0, "cores leaves unknown alone")
    eq(norm_num(snap_cores(3.0)), norm_num(3), "3 and 3.0 cores are one cable")

    # A cable_od row is keyed on the cable. Same cable, different armour, is a
    # different diameter -- fold them and a flexible cable gets an armoured
    # cable's gland.
    od_a = {"cable_brand": "POLYCAB", "cores": 3.5, "size_mm2": 95,
            "conductor": "AL", "armour": "armoured",
            "effective_date": "2026-07-27"}
    checks += 1
    if od_sig(od_a) != od_sig(dict(od_a, cores=3.5)):
        failed.append("same cable_od row must hash equal")
    checks += 1
    if od_sig(od_a) == od_sig(dict(od_a, armour="unarmoured")):
        failed.append("armoured and unarmoured must be different diameters")
    checks += 1
    if od_sig(od_a) == od_sig(dict(od_a, conductor="CU")):
        failed.append("AL and CU must be different diameters")

    # gland_map: one cable has FOUR right answers, one per kind, and Metal
    # Craft's answer must never stand in for another maker's.
    gm = {"cable_brand": "POLYCAB", "cores": 3.5, "size_mm2": 95,
          "conductor": "AL", "armour": "armoured", "gland_brand": "METAL CRAFT",
          "gland_kind": "FLP", "effective_date": "2026-07-30"}
    checks += 1
    if gmap_sig(gm) == gmap_sig(dict(gm, gland_kind="WP")):
        failed.append("FLP and WP are different assignments for one cable")
    checks += 1
    if gmap_sig(gm) == gmap_sig(dict(gm, gland_brand="BRACO")):
        failed.append("one maker's assignment must not answer for another")
    checks += 1
    if gmap_sig(gm) != gmap_sig(dict(gm)):
        failed.append("same gland_map row must hash equal")
    # The join: the diameter row and its four gland rows are ONE cable.
    checks += 1
    if cable_sig(od_a) != cable_sig(gm):
        failed.append("cable_od and gland_map must join on the cable")
    checks += 1
    if cable_sig(gm) == cable_sig(dict(gm, armour="unarmoured")):
        failed.append("armour must separate the join")
    eq(set(GLAND_KINDS), {"SC", "DC", "WP", "FLP"}, "four gland kinds")

    # The identity that matters: one code, three thread standards, three parts.
    base = {"brand": "METAL CRAFT", "item_class": "GLAND",
            "product_code_norm": "MCF07", "material": "BRASS",
            "effective_date": "2026-07-01"}
    a = dict(base, thread_standard="ET")
    b = dict(base, thread_standard="METRIC")
    checks += 1
    if variant_sig(a) == variant_sig(b):
        failed.append("ET and METRIC must be different parts")
    checks += 1
    if variant_sig(a) != variant_sig(dict(a)):
        failed.append("same row must hash equal")
    # ... and one code, two stainless grades, two parts.
    s304 = {"brand": "BRACO", "item_class": "GLAND",
            "product_code_norm": "SSW001S", "thread_standard": "ET",
            "material": "SS304", "effective_date": "2025-12-21"}
    s316 = dict(s304, material="SS316")
    checks += 1
    if variant_sig(s304) == variant_sig(s316):
        failed.append("SS304 and SS316 must be different parts")

    # --- taxonomy sanity ---------------------------------------------------
    checks += 1
    if GLAND_SHAPED & LUG_SHAPED:
        failed.append("an item class cannot be both gland- and lug-shaped")
    checks += 1
    if not (GLAND_SHAPED | LUG_SHAPED | {"TOOL", "CONSUMABLE"}) == ITEM_CLASSES:
        failed.append("every item class must be gland-shaped, lug-shaped, "
                      "TOOL or CONSUMABLE")

    print(f"termlib self-test: {checks - len(failed)}/{checks} passed")
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_selftest())
