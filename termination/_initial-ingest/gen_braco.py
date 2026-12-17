"""Regenerate the Braco catalog payload from the printed price list.

    python gen_braco.py "<braco.pdf>" "<out_dir>"

Source: Braco Price List 2025, W.E.F. 21.12.2025, 20 pages (3-19 carry data).

The numbers come from `braco_extract.py`, which recovers the grid by
coordinates. THIS file supplies the meaning: every one of the 40 catalogue
prefixes below was matched to its product by reading all 17 data pages
visually. Classification is by **prefix**, never by position, because the
list's side-by-side tables are vertically offset -- page 8's right-hand table
starts higher than its left-hand one, so a single visual line carries an `RI-`
insulated ring terminal AND an `RD-` double-grip one.

Two tables need shaping by hand because their columns break the generic
"one product per CAT column" rule:
  * p18 shrouds -- the PVC and LSF rates come BEFORE the only catalogue number
    on the line (the earth tag's), and those shrouds have no number of their
    own; they are identified by the gland they fit.
  * p19 tools -- priced by crimping range, with the model in a PARTICULARS
    column and no size at all.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "termination-price-ingest", "scripts"))

import braco_extract as BX  # noqa: E402
import termlib as TL  # noqa: E402

BRAND = "BRACO"
EFF = "2025-12-21"
SRC = "termination/price-lists/BRACO/BRACO_2025-12-21.pdf"

# prefix -> (item_class, product_family, material, armour, ip, extra notes)
# `material` None means "decide from the row" (the stainless tables print an
# SS304 and an SS316 price on one line).
GLAND = "GLAND"
PREFIX = {
    # ---- glands, pages 3-6 ------------------------------------------------
    "BPW":  (GLAND, "DC NICKEL-PLATED BRASS, ARMOURED, WEATHERPROOF",
             "BRASS_NICKEL", "armoured", ""),
    "BPF":  (GLAND, "DC NICKEL-PLATED BRASS, ARMOURED, FLAMEPROOF",
             "BRASS_NICKEL", "armoured", ""),
    "BC":   (GLAND, "SC BRASS COMMERCIAL SERIES", "BRASS", "NA", ""),
    "SIBG": (GLAND, "SC HEAVY DUTY BRASS (SIBG)", "BRASS", "NA", ""),
    "FL":   (GLAND, "FLANGE TYPE BRASS", "BRASS", "NA", ""),
    "PPG":  (GLAND, "NYLON, PG THREAD", "NYLON", "NA", ""),
    "PPGM": (GLAND, "NYLON, METRIC THREAD", "NYLON", "NA", ""),
    "BPG":  (GLAND, "BRASS, PG THREAD", "BRASS", "NA", ""),
    "BPGM": (GLAND, "BRASS, METRIC THREAD", "BRASS", "NA", ""),
    "BPT":  (GLAND, "DC NICKEL-PLATED BRASS, UNARMOURED", "BRASS_NICKEL",
             "unarmoured", ""),
    "SSW":  (GLAND, "STAINLESS DC, WEATHERPROOF", None, "NA", ""),
    "SSF":  (GLAND, "STAINLESS DC, FLAMEPROOF", None, "NA", ""),
    # ---- earth tags, page 18 ---------------------------------------------
    "ET":   ("EARTH_TAG", "EARTH TAG", "BRASS", "NA", ""),
    # ---- copper ring terminals, pages 7-8 --------------------------------
    "R":    ("LUG_RING", "COPPER CRIMPING RING, NON-INSULATED", "CU", "NA", ""),
    "RI":   ("LUG_RING_INSULATED", "COPPER CRIMPING RING, INSULATED", "CU",
             "NA", ""),
    "RD":   ("LUG_RING_INSULATED",
             "COPPER CRIMPING RING, INSULATED (DOUBLE GRIP)", "CU", "NA", ""),
    # ---- fork / tongue, pages 9 and 11 -----------------------------------
    "RF":   ("LUG_FORK", "RING TONGUE FORK", "CU", "NA", ""),
    "RFI":  ("LUG_FORK_INSULATED", "RING TONGUE FORK, INSULATED", "CU",
             "NA", ""),
    "RFD":  ("LUG_FORK_INSULATED", "RING FORK (DOUBLE GRIP)", "CU", "NA", ""),
    "F":    ("LUG_FORK", "COPPER CRIMPING FORK, NON-INSULATED", "CU", "NA", ""),
    "FI":   ("LUG_FORK_INSULATED", "COPPER CRIMPING FORK, INSULATED", "CU",
             "NA", ""),
    "FD":   ("LUG_FORK_INSULATED",
             "COPPER CRIMPING FORK, INSULATED (DOUBLE GRIP)", "CU", "NA", ""),
    # ---- page 10 ----------------------------------------------------------
    "OC":   ("LUG_SOLDER_RING", "OPEN CLOSE SOLDERING RING", "CU", "NA", ""),
    "P":    ("LUG_PIN", "COPPER CRIMPING PIN, NON-INSULATED", "CU", "NA", ""),
    "PI":   ("LUG_PIN", "COPPER CRIMPING PIN, INSULATED", "CU", "NA", ""),
    "PD":   ("LUG_PIN", "COPPER CRIMPING PIN, INSULATED (DOUBLE GRIP)", "CU",
             "NA", ""),
    # ---- copper tube terminals, pages 11-12 ------------------------------
    "CT":   ("LUG_TUBE", "COPPER TUBE TERMINAL", "CU", "NA", ""),
    # ---- sleeves / connectors, pages 13-14 -------------------------------
    "ES":   ("END_SLEEVE", "END SEALING FERRULE, NON-INSULATED", "CU",
             "NA", ""),
    "ESI":  ("END_SLEEVE", "END SEALING FERRULE, INSULATED", "CU", "NA", ""),
    "ESIT": ("END_SLEEVE_TWIN", "END SEALING FERRULE, TWIN TYPE (INSULATED)",
             "CU", "NA", ""),
    "ILC":  ("INLINE_CONNECTOR", "HEAVY DUTY COPPER IN-LINE CONNECTOR", "CU",
             "NA", ""),
    "ILCI": ("INLINE_CONNECTOR",
             "HEAVY DUTY COPPER IN-LINE CONNECTOR, INSULATED", "CU", "NA", ""),
    "WPC":  ("LUG_REDUCER", "COPPER CRIMPING REDUCER TERMINAL", "CU", "NA", ""),
    # ---- aluminium, pages 15-16 ------------------------------------------
    "AT":   ("LUG_ALUMINIUM", "ALUMINIUM CRIMPING TERMINAL", "AL", "NA", ""),
    "ILA":  ("INLINE_CONNECTOR", "ALUMINIUM CRIMPING CONNECTOR", "AL",
             "NA", ""),
    "WPA":  ("LUG_REDUCER", "ALUMINIUM CRIMPING REDUCER TERMINAL", "AL",
             "NA", ""),
    # ---- bimetallic, page 17 ---------------------------------------------
    "BMT":  ("LUG_BIMETAL", "BIMETALLIC TERMINAL (FRICTION WELDED)", "BIMETAL",
             "NA", ""),
    "ATB":  ("LUG_BIMETAL", "ALUMINIUM ALLOY TUBULAR BIMETALLIC TERMINAL",
             "BIMETAL", "NA", ""),
    "BTZ":  ("CONSUMABLE", "CORROSION INHIBITING COMPOUND", "NA", "NA", ""),
}

# Sub-families that the prefix alone cannot separate, resolved by where the
# row sits. Both are real distinctions in price, not cosmetic.
def _refine(prefix, code, page, x, y):
    # Thresholds are in PDF POINTS (the page is ~612 x 810), measured off the
    # rows themselves -- not image pixels. Getting the scale wrong silently
    # labels every long-barrel terminal as the cheaper standard one.
    if prefix == "CT":
        if page == 11:
            return "COPPER TUBE TERMINAL (LIGHT DUTY)"
        # p12 stacks long-barrel (rows at y 141-219) above plain heavy-duty
        # (y 264-813).
        return ("COPPER TUBE TERMINAL (HEAVY DUTY - LONG BARREL)" if y < 250
                else "COPPER TUBE TERMINAL (HEAVY DUTY)")
    if prefix == "AT":
        # p15: standard on the left (code cells at x ~150), long barrel on the
        # right (x ~400-450). Both tables share one header band-set, so this
        # is the only thing separating them.
        return ("ALUMINIUM CRIMPING TERMINAL (LONG BARREL)" if x > 300
                else "ALUMINIUM CRIMPING TERMINAL")
    if prefix == "BC" and "LN" in TL.norm_text(code):
        return "SC BRASS, LONG NIPPLE"
    return None


# Snap-on terminals are the one range Braco numbers with bare digits.
SNAP_ON = {"8351", "8352", "8347", "8348"}

# --- page 19, crimping tools: (group, model, crimping range, rate) ---------
TOOLS = [
    ("HYDRAULIC CRIMPING TOOL", "TYQK-70", "4-70mm", 4500.00),
    ("HYDRAULIC CRIMPING TOOL", "TYYQ-120", "10-120mm", 4640.00),
    ("HYDRAULIC CRIMPING TOOL", "TYYQ-120A", "10-120mm", 5280.00),
    ("HYDRAULIC CRIMPING TOOL", "TYQK-240", "16-240mm", 5090.00),
    ("HYDRAULIC CRIMPING TOOL", "TTHS-150", "10-150mm", 28810.00),
    ("HYDRAULIC CRIMPING TOOL", "TYQK-300", "16-300mm", 5290.00),
    ("HYDRAULIC CRIMPING TOOL", "TKYQ-300C", "16-300mm", 13200.00),
    ("HYDRAULIC CRIMPING TOOL", "TKYQ-400", "50-400mm", 31900.00),
    ("HYDRAULIC CRIMPING TOOL", "TKDG-150", "16-150mm", 13720.00),
    ("HYDRAULIC CRIMPING TOOL", "TCYO-430", "50-400mm", 38800.00),
    ("SPLIT UNIT (PUMP) HYDRAULIC CRIMPING TOOL",
     "TFYQ-630 (HAND PUMP TCP-700)", "150-630mm", 34110.00),
    ("SPLIT UNIT (PUMP) HYDRAULIC CRIMPING TOOL",
     "TFYQ-1000 (HAND PUMP TZCB6-5)", "400-1000mm", 70800.00),
    ("MECHANICAL CRIMPING TOOL", "TJY-0650", "6-50mm", 1850.00),
    ("MECHANICAL CRIMPING TOOL", "TJY-06120", "06-120mm", 5470.00),
    ("HYDRAULIC PUMP", "TCP-700", "20kg cm / 700kg cm", 18700.00),
    ("HYDRAULIC PUMP", "TCP-390", "", 12300.00),
    ("HYDRAULIC PUMP", "TCP-630", "", 18700.00),
    ("HAND CRIMPING TOOL", "TDG-I", "0.5-10mm", 760.00),
    ("HAND CRIMPING TOOL", "TDG-II", "0.5-6mm", 760.00),
    ("HAND CRIMPING TOOL", "THD-16L", "1.26-16mm", 1350.00),
    ("HAND CRIMPING TOOL", "TAP-005", "0.5-10mm", 1270.00),
    ("HAND CRIMPING TOOL", "THSC8-6-4", "0.25-6mm", 1300.00),
    ("HAND CRIMPING TOOL", "T-005", "3In1", 2450.00),
]

_PREFIX_RE = re.compile(r"^([A-Za-z]+)")
_RATE_RE = re.compile(r"^\d+(?:\.\d+)?$")


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def build(pdf):
    import fitz
    doc = fitz.open(pdf)
    rows, unknown = [], []

    for pno in range(3, 20):
        page = doc[pno - 1]
        if pno == 18:
            rows += _page18(page)
            continue
        for r in BX.records_on(page):
            code = re.sub(r"\s+", " ", r["cat"]).strip()
            rate = r["rate"].replace(",", "")
            if not code or not _RATE_RE.match(rate):
                continue
            key = code.replace(" ", "")
            m = _PREFIX_RE.match(key)
            if key in SNAP_ON:
                cls, fam, mat, arm = ("LUG_SNAP_ON",
                                      "SNAP ON TERMINAL, NON-INSULATED",
                                      "CU", "NA")
                ip = ""
            elif m and m.group(1).upper() in PREFIX:
                cls, fam, mat, arm, ip = PREFIX[m.group(1).upper()]
            else:
                unknown.append((pno, code))
                continue

            fam = _refine(m.group(1).upper() if m else "", code, pno,
                          r.get("x", 0), r.get("y", 0)) or fam
            kind = r.get("rate_kind") or ""
            if mat is None:
                mat = kind if kind in ("SS304", "SS316") else "NA"

            rec = {
                "item_class": cls,
                "product_family": fam,
                "product_code": code,
                "material": mat,
                "armour_applicability": arm,
                "protection_ip": ip,
                "rate": float(rate),
                "rate_uom": "per_piece",
                "source_page": pno,
                "notes": "",
            }

            # gland spec: an OD band, or -- for the SIBG range -- a thread size
            lo, hi = TL.parse_od_range(r.get("od", ""))
            if lo is not None:
                rec["od_min_mm"], rec["od_max_mm"] = lo, hi
            if r.get("thread_size"):
                rec["thread_standard"] = "METRIC"
                rec["thread_size"] = r["thread_size"]
                rec["notes"] = ("range is tabulated by entry thread size, not "
                                "by cable OD")
            if r.get("nipple"):
                std, size = TL.classify_thread(r["nipple"])
                rec["thread_standard"], rec["thread_size"] = std, size
            # a PG / metric gland states its thread in the code itself
            if cls == GLAND and not rec.get("thread_standard"):
                std, size = TL.classify_thread(
                    code if re.match(r"^(PPG|BPG)", key, re.I) else "")
                if std != "NA":
                    rec["thread_standard"], rec["thread_size"] = std, size

            # lug spec: size, size range, bolt hole / barrel length
            size_txt = r.get("size", "")
            # The in-line connectors are sized `1.5-J-15` -- conductor size,
            # the joint marker J, then the barrel length. The J stops the
            # generic token parser dead, which left all 63 connectors with no
            # size at all.
            mj = re.match(r"^\s*([\d.]+)\s*-\s*J\s*-\s*([\d.]+)\s*$",
                          size_txt, re.I)
            if mj:
                rec["size_mm2"] = TL.snap_size(float(mj.group(1)))
                rec["length_mm"] = float(mj.group(2))
                rows.append(rec)
                continue
            # `800--` / `1000--` in the aluminium tables: a size with the bolt
            # column left blank, printed with the dashes still in place.
            size_txt = re.sub(r"-+\s*$", "", size_txt)
            smin, smax, second = TL.parse_size_token(size_txt)
            if smin is not None:
                rec["size_mm2"] = smin
                if smax is not None:
                    rec["size_max_mm2"] = smax
            if r.get("bolt"):
                rec["hole_dia_mm"] = _num(r["bolt"])
            elif second is not None:
                if cls in ("END_SLEEVE", "END_SLEEVE_TWIN"):
                    rec["length_mm"] = second
                else:
                    rec["hole_dia_mm"] = second
            rows.append(rec)

    if EFF == "2025-12-21":
        # TOOLS is a hand transcription of the Dec-2025 p19 -- never re-stamp
        # it with a later list's date (2026-12-04, Sep-2026 re-issue)
        rows += _tools()
    return rows, unknown


def _page18(page):
    """PVC / LSF shrouds and earth tags.

    The shrouds carry no catalogue number -- the list identifies them by the
    gland they fit -- so they get a synthetic `~` code and a note, exactly as
    Metal Craft's unnumbered ranges do.
    """
    out = []
    for row in BX.raw_rows_on(page):
        cells = dict(zip(row["roles"], row["cells"]))
        gland = cells.get("gland_size", "").strip()
        if not gland:
            continue
        sel = cells.get("shroud_sel", "").strip()
        for role, label, mat in (("rate:PVC", "PVC", "PVC"),
                                 ("rate:LSF", "LSF", "LSF")):
            idx = [i for i, r in enumerate(row["roles"]) if r == role]
            if not idx:
                continue
            val = _num(row["cells"][idx[0]])
            if val is None:
                continue
            out.append({
                "item_class": "SHROUD",
                "product_family": f"{label} SHROUD",
                "product_code": TL.synth_code("SHROUD", label, gland),
                "description": f"{label} shroud for gland {gland}"
                               + (f" (shroud selection {sel})" if sel else ""),
                "fits_code": gland,
                "material": mat,
                "rate": val,
                "rate_uom": "per_piece",
                "source_page": 18,
                "notes": "shroud is identified by the gland it fits; the list "
                         "prints no catalogue number for it",
            })
        # the earth tag on the same line DOES have a number
        et_i = [i for i, r in enumerate(row["roles"]) if r == "cat"]
        rt_i = [i for i, r in enumerate(row["roles"]) if r == "rate:ET"]
        if et_i and rt_i:
            code = row["cells"][et_i[0]].strip()
            val = _num(row["cells"][rt_i[0]])
            if code and val is not None:
                out.append({
                    "item_class": "EARTH_TAG",
                    "product_family": "EARTH TAG",
                    "product_code": code,
                    "description": f"earth tag for gland {gland}",
                    "fits_code": gland,
                    "material": "BRASS",
                    "rate": val,
                    "rate_uom": "per_piece",
                    "source_page": 18,
                    "notes": "",
                })
    return out


def _tools():
    return [{
        "item_class": "TOOL",
        "product_family": group,
        "product_code": model,
        "description": (f"{group.lower()}"
                        + (f", crimping range {rng}" if rng else "")),
        "material": "NA",
        "rate": rate,
        "rate_uom": "per_piece",
        "source_page": 19,
        "notes": "priced by crimping range, not by conductor size",
    } for group, model, rng, rate in TOOLS]


def main(pdf, out_dir, eff=None):
    """`eff` (YYYY-MM-DD) re-runs the same extractor on a later issue of the
    list with the same page layout; output goes to braco_catalog_<eff>.json."""
    global EFF, SRC
    if eff:
        EFF, SRC = eff, f"termination/price-lists/BRACO/BRACO_{eff}.pdf"
    os.makedirs(out_dir, exist_ok=True)
    rows, unknown = build(pdf)

    # dedupe within the payload: a few rows are printed twice across the
    # long-barrel / heavy-duty split, and the gate refuses duplicate identities
    seen, keep = set(), []
    for r in rows:
        sig = (r["item_class"], TL.norm_code(r["product_code"]),
               r.get("thread_standard", "NA"), r.get("material", "NA"))
        if sig in seen:
            continue
        seen.add(sig)
        keep.append(r)

    payload = {
        "brand": BRAND,
        "effective_date": EFF,
        "source_pdf": SRC,
        "ex_gst": True,
        "notes": f"Braco National Price List, W.E.F. {EFF}. Rates per "
                 "piece; taxes extra.",
        "rows": keep,
    }
    dest = os.path.join(out_dir, "braco_catalog.json" if EFF == "2025-12-21"
                        else f"braco_catalog_{EFF}.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)

    from collections import Counter
    by = Counter(r["item_class"] for r in keep)
    print(f"wrote {dest}: {len(keep)} rows "
          f"({len(rows) - len(keep)} duplicate identities dropped)")
    for k, n in by.most_common():
        print(f"   {k:<22} {n}")
    if unknown:
        print(f"\n{len(unknown)} rows with an UNRECOGNISED prefix "
              "(not written -- add them to PREFIX):")
        for pno, code in unknown[:15]:
            print(f"   p{pno} {code}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
