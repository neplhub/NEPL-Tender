"""Shared library for the cable-pricing skills.

Single source of truth for:
  - the price-master schema (sheet -> column order)
  - cable description normalization (used by BOTH ingest and pricing)
  - small openpyxl read/append helpers

This file is intentionally dependency-light (openpyxl only) and is COPIED
verbatim into both skills' scripts/ folders. Keep the two copies identical.
"""
import re
import openpyxl

# --------------------------------------------------------------------------
# Schema (must match init_master.py)
# --------------------------------------------------------------------------
SCHEMA = {
    "rates": [
        "rate_id", "brand", "product_type", "voltage_grade", "conductor",
        "insulation", "armour", "armour_type", "cores", "size_mm2",
        "base_rate", "rate_uom", "base_sheath", "effective_date", "ingested_at",
        "source_pdf", "source_ref", "superseded", "superseded_by", "notes",
    ],
    "loading_rules": [
        "rule_id", "brand", "product_type", "conductor", "sheath_family",
        "loading_kind", "loading_value", "size_min_mm2", "size_max_mm2",
        "cores_scope", "effective_date", "source_ref", "superseded", "notes",
    ],
    "brands": [
        "canonical_name", "aliases", "has_price_list", "latest_effective",
        "column_prefix",
    ],
    "ingestion_log": [
        "log_id", "brand", "original_filename", "archived_path",
        "effective_date", "rows_added", "rules_added", "ingested_at",
        "ex_gst", "notes",
    ],
}

# The fields that together uniquely identify a cable variant (for supersession).
# `armour_type` is part of the identity, not decoration: Polycab's 1-core HT
# table prices the SAME grade and size as both `Al. Flat Strip Armoured` and
# `Al. Round Armoured` (240 sq.mm at 6.6kV is 2025 vs 2350). Without it the two
# collapse to one variant and one of the rates is lost as a duplicate. Adding
# the field can only refine existing groups -- no live row in the master shares
# the other eight fields with another -- so supersession is unaffected.
# `base_sheath` is identity for the same reason: the fire-survival pages price
# an identical XLPE cores x size twice, once FRLS-sheathed and once
# zero-halogen (25 sq.mm 3C is 3684 vs 3789), and the project-packing flexible
# block prices one size across FRLF / FRLS-H / HFFR. Without it each pair
# collapses and the dearer row is dropped as a duplicate.
VARIANT_KEY = [
    "brand", "product_type", "voltage_grade", "conductor", "insulation",
    "armour", "armour_type", "cores", "size_mm2", "base_sheath",
]
# numeric fields within the variant key (normalized so 4 == 4.0)
_NUMERIC_KEY_FIELDS = {"cores", "size_mm2"}


def norm_num(v):
    """Canonical string for a number so 4, 4.0, '4' all compare equal."""
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except (TypeError, ValueError):
        return str(v)


def norm_txt(v):
    """Canonical string for a key field so an ABSENT value is one value.

    A field left empty in a payload is written to Excel as "" and read back
    as None, so `str()` alone signs the same variant two ways ("" then
    "None") and the idempotency check misses: re-ingesting the instrumentation
    and telephone families -- the ones with no voltage grade -- appended all
    351 rows a second time instead of skipping them. Same class of bug as
    `norm_num` and 4 vs 4.0.
    """
    return "" if v is None else str(v).strip()


def variant_sig(rec):
    """Stable signature tuple for a rate record's variant key."""
    return tuple(
        norm_num(rec.get(k)) if k in _NUMERIC_KEY_FIELDS else norm_txt(rec.get(k))
        for k in VARIANT_KEY
    )

# Controlled vocabularies (validation).
#
# The families past the first four are NOT power cables and are deliberately
# their own product_type rather than a flag on an existing one. Two reasons:
# `product_type` is in the variant key, so a 2-PAIR instrumentation cable at
# 1.5 sq.mm cannot collide with a 2-CORE one (the same page prices both, at
# 216 and 421); and `price_tender.lookup()` only ever searches HT / LT_POWER /
# CONTROL, so these rows can never be returned for an ordinary cable line by
# accident. Pair/triad/quad counts are carried in `cores` -- the count of
# whatever the family's unit is -- with the unit named by the product_type.
PRODUCT_TYPES = {
    "HT", "LT_POWER", "CONTROL", "BUILDING_WIRE",
    "SOLAR",                                        # 1.9/3.3 kV Al
    "RUBBER",                                       # EPR elastomeric
    "FIRE_SURVIVAL",
    "INSTR_CORE", "INSTR_PAIR", "INSTR_TRIAD", "INSTR_QUAD",
    "INSTR_IO_PAIR", "INSTR_IO_TRIAD",              # individual + overall shielded
    "TELEPHONE_PAIR",
    "RS485_PAIR",
    # Class-5 fine-stranded flexible (LDC list). Each is its own type because
    # they are separate ranges at separate prices for the SAME cores x size --
    # 3C x 2.5 is 29,800 plain and 30,200 FRLS per 100 m coil -- and
    # base_sheath is not in the variant key, so a shared type would collapse
    # them and lose one rate as a duplicate.
    "FLEXIBLE", "FLEXIBLE_FRLS", "FLEXIBLE_BRAIDED", "FLEXIBLE_BMS",
    "FLEXIBLE_SC",                                  # single core, project packing
    "WELDING",
}
CONDUCTORS = {"Cu", "Al"}
ARMOURS = {"armoured", "unarmoured"}

# --------------------------------------------------------------------------
# openpyxl helpers
# --------------------------------------------------------------------------
def read_sheet(path, sheet):
    """Return list[dict] of rows in `sheet`, keyed by header names."""
    wb = openpyxl.load_workbook(path, data_only=True)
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
    """Next zero-padded sequence id like PFX-0001 given existing ids."""
    mx = 0
    for i in existing_ids:
        if i and str(i).startswith(prefix + "-"):
            try:
                mx = max(mx, int(str(i).split("-")[-1]))
            except ValueError:
                pass
    return f"{prefix}-{mx + 1:04d}"


# --------------------------------------------------------------------------
# Normalization  (THE shared parsing logic)
# --------------------------------------------------------------------------
# `C` may run straight into the `x` ("4cx2.5 mm2", "1cx300sqmm"), where `\b`
# alone never matches -- 2026-12-04 BOQ, 4c x 2.5 silently dropped.
_CORES_RE = re.compile(r"(\d+(?:\.\d+)?)\s*C(?:\b|(?=\s*[x×*]))", re.I)
# `mm²` (superscript two) is how most consultant BOQs print it -- 2026-12-04
# DISTRIBUTION BOQ: every one of its ~40 cable lines was invisible without it.
_SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:sq\.?\s*mm|sqmm|mm2|mm²|mm\^2)", re.I)
# Fallback when no `C` is written: "3.5 x 25 mm2", "1 x 50 mm2". The size unit
# is REQUIRED, so a strip dimension ("50 x 6 mm GI strip") never reads as cores.
_CORES_BARE_RE = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*[x×*]\s*\d+(?:\.\d+)?\s*(?:sq\.?\s*mm|sqmm|mm2|mm²|mm\^2)", re.I)
# composite/building-wire marker: "2R x 1C x 2.5 + 1R x 1C x 1.5", "2C x 4 + 1C x 4"
_COMPOSITE_RE = re.compile(r"\+|(?<!\w)\dR\b", re.I)


def normalize_cores(text):
    m = _CORES_RE.search(text or "")
    if not m and not _COMPOSITE_RE.search(text or ""):
        m = _CORES_BARE_RE.search(text or "")
    if not m:
        return None
    val = float(m.group(1))
    return int(val) if val == int(val) else val


def normalize_size(text):
    m = _SIZE_RE.search(text or "")
    if not m:
        return None
    val = float(m.group(1))
    return int(val) if val == int(val) else val


def normalize_conductor(text):
    t = (text or "").lower()
    if re.search(r"\b(cu|copper)\b", t):
        return "Cu"
    if re.search(r"\b(al|alu|aluminium|aluminum)\b", t):
        return "Al"
    return None


def normalize_armour(text):
    t = (text or "").lower()
    # "un armoured" / "un-armoured" / "non armoured" -- the space variant read
    # as ARMOURED until 2026-12-04
    if re.search(r"\bunarm|\b(un|non)[\s-]+armou?r", t):
        return "unarmoured"
    if re.search(r"\b(ar|arm|armd|armoured|armored)\b", t) or "armour" in t:
        return "armoured"
    return None


def normalize_grade(text):
    """Map free text to a canonical voltage grade label, or None."""
    t = (text or "").lower().replace(" ", "")
    for pat, grade in [
        (r"33kv", "33kV"), (r"22kv", "22kV"), (r"11kv", "11kV"),
        (r"6\.6kv", "6.6kV"), (r"3\.3kv", "3.3kV"),
        (r"1\.1kv|1100v|650/1100|650-1100", "1.1kV"),
        (r"0\.6kv|600v", "0.6kV"),
    ]:
        if re.search(pat, t):
            return grade
    return None


# FRLS / halogen-free sheath family synonyms -> canonical family token.
SHEATH_SYNONYMS = {
    "frls-zh": "FRLS-ZH", "frlszh": "FRLS-ZH", "frls zh": "FRLS-ZH",
    "lszh": "LSZH", "ls0h": "LSZH", "zhfr": "LSZH", "zero halogen": "LSZH",
    "halogen free": "LSZH", "halogenfree": "LSZH",
    "fr-lsh": "FR-LSH", "frlsh": "FR-LSH", "lshf": "FR-LSH", "ls-hf": "FR-LSH",
    "frls": "FRLS", "fr ls": "FRLS", "fr-ls": "FRLS",
    "fr": "FR",
}


def normalize_sheath_family(text):
    t = (text or "").lower()
    # check longest/most-specific tokens first
    for key in ("frls-zh", "frlszh", "frls zh", "fr-lsh", "frlsh", "lshf",
                "lszh", "ls0h", "zhfr", "zero halogen", "halogen free",
                "halogenfree", "frls", "fr ls", "fr-ls", "fr"):
        if key in t:
            return SHEATH_SYNONYMS[key]
    return None


def parse_description(text):
    """Parse a single cable line item into a normalized dict.

    Returns dict with: cores, size_mm2, conductor, armour, composite (bool),
    and `raw`. Fields not present in the text are None (to be inherited from
    the section header by the caller).
    """
    text = text or ""
    composite = bool(_COMPOSITE_RE.search(text))
    return {
        "raw": text.strip(),
        "cores": normalize_cores(text),
        "size_mm2": normalize_size(text),
        "conductor": normalize_conductor(text),
        "armour": normalize_armour(text),
        "composite": composite,
    }


if __name__ == "__main__":
    # quick self-check
    samples = [
        "3C x 6 Sqmm Cu. Ar. Cable",
        "3.5C x 300 Sqmm Cu. Ar. Cable",
        "3C X 4 Sq.mm CU Arm. Cable",
        "2C x 6 sqmm Cu Ar. (DC cable)",
        "2R x 1C x 2.5 + 1R x 1C x 1.5 Sqmm Cu. FRLS Wire",
        "1C x 70Sq.mm Cu flexible wire (Green) for Equipment earthing",
    ]
    for s in samples:
        print(s, "->", parse_description(s))
