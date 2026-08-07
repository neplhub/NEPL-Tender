"""Extract the NON-single-core Havells tables -- pages 4, 5 and 6.

    python havells_cables.py "<havells.pdf>" [--page 4]

The 2-page extract loaded on 2026-07-30 carried only pages 2 and 3 (single-core
FR, FR-LSH, HTR Home Shield and the higher-size table). The full 8-page list
adds six more cable shapes, and page 8 -- the terms page -- carries the
sentence that changes the whole book's price basis:

    "The List prices are inclusive of GST."

Nothing here is typed by hand. This PDF has a clean text layer in correct
reading order (unlike Legrand's), so every figure is read off the page and
cross-checked against the code where the code is self-describing.

    page  table                              priced      identified by
    ----  ---------------------------------  ----------  ----------------
    4     Standard Multicore Round PVC       per 1000 m  cores + sq.mm
    5     Standard Telecom Switch Board      per 90/180  PAIRS
    5     Standard Flat Submersible          per 1000 m  sq.mm (3 core)
    6     Standard Co-Axial TV               per 90/305  RG type
    6     Standard CCS Co-Axial              per 90/305  RG type
    6     Standard CCTV                      per 90/305  3+1 / 4+1
    6     Standard Speaker                   per 100 m   cores x sq.mm
    6     Standard Computer LAN (UTP CAT 6)  per 100/305 AWG + colour

TRAPS
-----
- **The rupee glyph extracts as a backtick** (U+0060), same as pages 2-3, so
  every price arrives as `` ` 43240.00 ``.
- **A missing entry is printed as dashes, and the dash count VARIES**: page 4
  and the telecom packing column use three (`---`), page 6 uses two (`--`).
  Both mean "not offered / not priced in this document" and both must consume
  their slot, or every later column on that row shifts left by one.
- **The multicore table is THREE core-columns wide** and repeats in four
  bands (2/3/4, 5/6/7, 8/10/12, 14/16/19 core). A row is: one size label
  followed by three (code, price) slots, in band order.
- **2-core stops at 35 sq.mm** while 3- and 4-core run to 95, so the last
  three rows of the first band carry dashes in the first slot.
- **The core letter is not always the digit**: 10 core is `C`, 12 is `A`,
  14 is `E`, 16 is `I`, 19 is `D`. Read off the printed band heading, then
  cross-checked against the code.
- **`WSPNDSKG 31X5` prints WITH a space** where every other code has none.
- **Sr 19 core 4.00 sq.mm prints `WSMFDSKGD4X5`** -- the size field decodes to
  4.5 sq.mm, which is not a size the table has a row for. Every other cell in
  that row is 4.00. Recorded AS PRINTED and flagged; this is a typo in the
  list, not in the transcription, and the whole point of the cross-check is
  that it surfaced rather than being silently normalised.
"""
import os
import re
import sys

import fitz

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "point-wiring-price-ingest", "scripts"))
import pwlib as PW  # noqa: E402

# A price cell: the rupee sign extracts as a backtick.
_PRICE = re.compile(r"^[`₹]\s*([\d,]+\.?\d*)$")
_SIZE = re.compile(r"^([\d.]+)\s*sq\.\s*mm$", re.I)
_PAIRS = re.compile(r"^(\d+)\s*Pair$", re.I)
_CODE = re.compile(r"^WS[A-Z0-9 ]{6,}$")
_DASH = re.compile(r"^-{2,}$")

# The printed band headings on page 4, in the order the bands appear.
_CORE_BANDS = [(2, 3, 4), (5, 6, 7), (8, 10, 12), (14, 16, 19)]
# The letter Havells uses in the code for each core count above 9.
_CORE_LETTER = {10: "C", 12: "A", 14: "E", 16: "I", 19: "D"}


def _lines(pdf, page):
    doc = fitz.open(pdf)
    out = [ln.strip() for ln in doc[page - 1].get_text("text").split("\n")]
    doc.close()
    return [ln for ln in out if ln]


def _price(tok):
    m = _PRICE.match(tok)
    return float(m.group(1).replace(",", "")) if m else None


def _decode_size_field(field):
    """'X50' -> 0.5, '1X5' -> 1.5, '010' -> 10, '095' -> 95, '4X5' -> 4.5.

    Same grammar pwlib.parse_wire_code uses on the single-core codes: X is the
    decimal point in the 3-char field, otherwise it is a zero-padded integer.
    """
    if "X" in field:
        whole, frac = field.split("X", 1)
        return float(f"{whole or 0}.{frac or 0}")
    try:
        return float(int(field))
    except ValueError:
        return None


def multicore(pdf, page=4):
    """Page 4: Standard Multicore Round PVC Cables, per 1000 m."""
    lines = _lines(pdf, page)
    rows, warnings = [], []
    band = -1
    i = 0
    while i < len(lines):
        ln = lines[i]
        # A band heading looks like "2 Core"; the first of the three starts a
        # new band. Only act on the FIRST of each trio.
        if re.match(r"^\d+ Core$", ln):
            n = int(ln.split()[0])
            if band + 1 < len(_CORE_BANDS) and n == _CORE_BANDS[band + 1][0]:
                band += 1
            i += 1
            continue
        m = _SIZE.match(ln)
        if m is None or band < 0:
            i += 1
            continue
        size = float(m.group(1))
        i += 1
        for cores in _CORE_BANDS[band]:
            if i < len(lines) and _DASH.match(lines[i]):
                # Both the code slot AND the price slot are dashed.
                i += 1
                if i < len(lines) and _DASH.match(lines[i]):
                    i += 1
                continue
            if i + 1 >= len(lines):
                break
            code, price_tok = lines[i], lines[i + 1]
            price = _price(price_tok)
            if not _CODE.match(code) or price is None:
                break
            i += 2
            tail = code.replace(" ", "")[len("WSMFDSKG"):]
            letter = _CORE_LETTER.get(cores, str(cores))
            if not tail.startswith(letter):
                warnings.append(
                    f"{code}: band says {cores} core (letter {letter}) but the "
                    f"code's core field is {tail[:1]!r}")
            dec = _decode_size_field(tail[1:])
            if dec is not None and abs(dec - size) > 1e-9:
                warnings.append(
                    f"{code}: printed against {size} sq.mm but the code's size "
                    f"field decodes to {dec}")
            rows.append({"cores": cores, "size_mm2": size, "code": code,
                         "rate": price, "coil": 1000, "page": page})
    return rows, warnings


def telecom(pdf, page=5):
    """Page 5: Standard Telecom Switch Board Cable, by PAIRS.

    Each printed row is: <n> Pair | code(90 m) | price | packing | code(180 m)
    | price. The packing cell is '---' on the 5/10/20 pair rows.
    """
    lines = _lines(pdf, page)
    rows, warnings = [], []
    i = 0
    while i < len(lines):
        m = _PAIRS.match(lines[i])
        if m is None:
            i += 1
            continue
        pairs = int(m.group(1))
        i += 1
        got = []
        pack = None
        while i < len(lines) and len(got) < 2:
            tok = lines[i]
            if _CODE.match(tok) and i + 1 < len(lines):
                p = _price(lines[i + 1])
                if p is not None:
                    got.append((tok, p))
                    i += 2
                    continue
            if _DASH.match(tok) or re.match(r"^\d+\s*N$", tok):
                pack = None if _DASH.match(tok) else int(tok.split()[0])
                i += 1
                continue
            break
        for (code, price), coil in zip(got, (90, 180)):
            tail = code.replace(" ", "")[len("WSTTATE"):]
            letter = tail[:1]
            want = "A" if coil == 90 else "L"
            if letter != want:
                warnings.append(
                    f"{code}: read as the {coil} m column but its coil letter "
                    f"is {letter!r}, not {want!r}")
            rows.append({"pairs": pairs, "code": code, "rate": price,
                         "coil": coil, "pack_qty": pack if coil == 90 else None,
                         "page": page})
    return rows, warnings


def submersible(pdf, page=5):
    """Page 5: Standard Flat Three Core Submersible, per 1000 m."""
    lines = _lines(pdf, page)
    rows, warnings = [], []
    for i, ln in enumerate(lines):
        if not ln.startswith("WSPNDSKG"):
            continue
        price = _price(lines[i + 1]) if i + 1 < len(lines) else None
        size = None
        for back in range(i - 1, max(-1, i - 4), -1):
            m = _SIZE.match(lines[back])
            if m:
                size = float(m.group(1))
                break
        if price is None or size is None:
            warnings.append(f"{ln}: could not pair a size and a price")
            continue
        tail = ln.replace(" ", "")[len("WSPNDSKG"):]
        if not tail.startswith("3"):
            warnings.append(f"{ln}: submersible is a THREE core cable but the "
                            f"code's core field is {tail[:1]!r}")
        dec = _decode_size_field(tail[1:])
        if dec is not None and abs(dec - size) > 1e-9:
            warnings.append(f"{ln}: printed against {size} sq.mm but the code "
                            f"decodes to {dec}")
        rows.append({"cores": 3, "size_mm2": size, "code": ln, "rate": price,
                     "coil": 1000, "page": page})
    return rows, warnings


# Page 6 is five small tables that share one shape: a label line, then one or
# two (code, price) slots for the two coil lengths, with '--' for an absent
# one. The label carries the identity, so it is kept verbatim.
_P6_TABLES = [
    ("CABLE_COAXIAL", "Standard Co-Axial TV Cables",
     re.compile(r"^RG \d+ \(Foam\)$"), (90, 305)),
    ("CABLE_COAXIAL", "Standard CCS Co-Axial",
     re.compile(r"^RG \d+ CCS$"), (90, 305)),
    ("CABLE_CCTV", "Standard CCTV Cables",
     re.compile(r"^CCTV \d\+\d$"), (90, 305)),
    ("CABLE_SPEAKER", "Standard Speaker Cables",
     re.compile(r"^Speaker .*Cable 100 m$"), (100,)),
    ("CABLE_LAN", "Standard Computer LAN Cables",
     re.compile(r"^UTP CAT 6 \d+ AWG Lan Cable \w+$"), (100, 305)),
]


def page6(pdf, page=6):
    """Coax, CCS coax, CCTV, speaker and LAN -- all label-then-slots."""
    lines = _lines(pdf, page)
    rows, warnings = [], []
    for i, ln in enumerate(lines):
        for cls, family, pat, coils in _P6_TABLES:
            if not pat.match(ln):
                continue
            j = i + 1
            # A screen column sits between the label and the codes on the two
            # co-axial tables.
            if j < len(lines) and lines[j].startswith("AL. FOIL"):
                j += 1
            for coil in coils:
                if j >= len(lines):
                    break
                if _DASH.match(lines[j]):
                    j += 1
                    if j < len(lines) and _DASH.match(lines[j]):
                        j += 1
                    continue
                if not _CODE.match(lines[j]) or j + 1 >= len(lines):
                    break
                price = _price(lines[j + 1])
                if price is None:
                    break
                rows.append({"item_class": cls, "family": family,
                             "label": ln, "code": lines[j], "rate": price,
                             "coil": coil, "page": page})
                j += 2
            break
    return rows, warnings


def extract_all(pdf):
    rows = {"multicore": multicore(pdf), "telecom": telecom(pdf),
            "submersible": submersible(pdf), "page6": page6(pdf)}
    return rows


# --------------------------------------------------------------------------
# Payload rows
# --------------------------------------------------------------------------
_MULTI_NOTE = (
    "Standard PVC insulated and FR PVC Round Sheathed, copper conductor "
    "(flexible) industrial cable, 1100 V, to IS:694. Priced per 1000 m. "
    "2 core stops at 35 sq.mm; 3 and 4 core run to 95 sq.mm.")
_TELECOM_NOTE = (
    "Standard Telecom Switch Board Cable, unarmoured 0.4 mm ATC, generally "
    "made to TEC specification G/WIR-06/03. Standard packing 90 m in carton, "
    "project packing 180 m poly wrapped. Priced by PAIRS, not by sq.mm.")
_SUB_NOTE = (
    "Standard Flat Three Core PVC Insulated and PVC Sheathed industrial cable "
    "for submersible pumps, 1100 V, to IS:694. Standard packing 100 m; also "
    "available in 500 m +/- 5% on non-returnable wooden drums on demand.")


def build_extra(pdf, hsn):
    """The six non-single-core shapes, as payload rows. -> (rows, warnings)."""
    out, warnings = [], []
    tables = extract_all(pdf)

    got, warn = tables["multicore"]
    warnings.extend(warn)
    for r in got:
        note = _MULTI_NOTE
        if r["code"].replace(" ", "").endswith("D4X5"):
            note += (" AS PRINTED: this cell's code decodes to 4.5 sq.mm "
                     "while the row is 4.00 sq.mm and its 14- and 16-core "
                     "siblings are ...4X0. A typo in Havells' list, recorded "
                     "as printed and never silently normalised.")
        out.append({
            "item_class": "WIRE_MULTICORE",
            "product_family": "Standard Multicore Round PVC Cables",
            "product_code": r["code"],
            "description": (f"Multicore round sheathed flexible PVC, copper, "
                            f"1100 V, {r['cores']} core x {r['size_mm2']} "
                            f"sq.mm, per 1000 m"),
            "cores": r["cores"], "size_mm2": r["size_mm2"],
            "rate": r["rate"], "rate_uom": "per_coil",
            "coil_length_m": r["coil"], "hsn_code": hsn,
            "source_page": r["page"], "notes": note,
        })

    got, warn = tables["telecom"]
    warnings.extend(warn)
    for r in got:
        out.append({
            "item_class": "CABLE_TELECOM",
            "product_family": "Standard Telecom Switch Board Cable",
            "product_code": r["code"],
            "description": (f"Telecom switch board cable, unarmoured 0.4 mm "
                            f"ATC, {r['pairs']} pair, per {r['coil']:.0f} m"),
            "pairs": r["pairs"], "rate": r["rate"], "rate_uom": "per_coil",
            "coil_length_m": r["coil"], "pack_qty": r.get("pack_qty"),
            "hsn_code": hsn, "source_page": r["page"], "notes": _TELECOM_NOTE,
        })

    got, warn = tables["submersible"]
    warnings.extend(warn)
    for r in got:
        out.append({
            "item_class": "CABLE_SUBMERSIBLE",
            "product_family": "Standard Flat Submersible PVC Cables",
            "product_code": r["code"],
            "description": (f"Flat three core PVC submersible cable, 1100 V, "
                            f"3 core x {r['size_mm2']} sq.mm, per 1000 m"),
            "cores": 3, "size_mm2": r["size_mm2"],
            "rate": r["rate"], "rate_uom": "per_coil",
            "coil_length_m": r["coil"], "hsn_code": hsn,
            "source_page": r["page"], "notes": _SUB_NOTE,
        })

    got, warn = tables["page6"]
    warnings.extend(warn)
    for r in got:
        rec = {
            "item_class": r["item_class"],
            "product_family": r["family"],
            "product_code": r["code"],
            "description": f"{r['label']}, per {r['coil']:.0f} m",
            "rate": r["rate"], "rate_uom": "per_coil",
            "coil_length_m": r["coil"], "hsn_code": hsn,
            "source_page": r["page"],
            "notes": (f"Printed row label: {r['label']!r}. "
                      "The three cable types the team's own calculation "
                      "workbook lists with the price left blank -- Cat-6, "
                      "CCTV and speaker -- ARE priced in this full list."),
        }
        if r["item_class"] == "CABLE_SPEAKER":
            m = re.search(r"(\d+)X([\d.]+)\s*sq", r["label"])
            if m:
                rec["cores"] = int(m.group(1))
                rec["size_mm2"] = float(m.group(2))
        out.append(rec)

    return out, warnings


def main(pdf, only=None):
    for name, (got, warn) in extract_all(pdf).items():
        if only and only != name:
            continue
        print(f"=== {name}: {len(got)} rows, {len(warn)} warning(s)")
        for w in warn:
            print("   WARN", w)
        for r in got[:60]:
            print("   ", r)
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    tbl = None
    if "--table" in sys.argv:
        tbl = sys.argv[sys.argv.index("--table") + 1]
    raise SystemExit(main(args[0], tbl))
