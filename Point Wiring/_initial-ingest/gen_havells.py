"""Build the HAVELLS wire payload from the price list PDF.

    python gen_havells.py "<havells.pdf>" "<out_dir>"

Deterministic end to end: `havells_extract.py` reads the coordinates, this
script gives the rows their meaning, and every row's code is re-decoded by
`pwlib.parse_wire_code` and compared against what was read off the page. A
mismatch REFUSES the payload -- with 32 rows and a self-describing code there is
no excuse for a silent transcription error.

Facts taken from the list, not assumed:
  W.E.F.        08 Jan 2026, printed at the top of BOTH pages
  price basis   "List Price ... as per Regular Terms & Conditions" -> ex-GST
  HSN           8544 on every table
  colours       page 1 footnote: 7 for single-core PVC (FR and Home Shield);
                page 2: 5 for FR-LSH, "any other colour on specific request"

ONE ROW PER BASIC CODE, not per colour. The colour is a placeholder inside the
printed code and all seven colours are the SAME price, so exploding it would
mint 130+ SKU strings Havells never printed and add no information.
`pwlib.resolve_colour_code()` makes the orderable literal at quote time.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "point-wiring-price-ingest", "scripts"))
import havells_cables as HC  # noqa: E402
import havells_extract as HX  # noqa: E402
import pwlib as PW  # noqa: E402

BRAND = "HAVELLS"
EFFECTIVE = "2026-01-08"          # printed: "List Price - w.e.f. 08th Jan., 2026"
DATE_BASIS = "PRINTED_WEF"
# CORRECTED 2026-07-30, when the FULL 8-page list arrived.
#
# The 2-page extract stopped at the tables. Its per-page note reads only
# "Prices are in Indian Rupees (`) as per Regular Terms & Conditions", which
# says nothing about tax, so this book recorded LIST_EX_GST by inference from
# the phrase "List Price".
#
# Page 8 of the full list IS those Regular Terms & Conditions, and it states:
#
#     "Terms & Conditions:
#      - Prices are in Indian Rs.
#      - The List prices are inclusive of GST.
#      - This List Price supercedes all our previous Price Lists. ..."
#
# So the figures are tax-INCLUSIVE. That is not a cosmetic correction: a trade
# discount taken off a tax-inclusive figure recovers less than the same
# percentage off an ex-tax one, and every wire rate the point-wiring
# calculation derives from these coil prices inherits the difference.
PRICE_BASIS = "LIST_INCL_GST"
HSN = "8544"

_COLOURS = {
    "FR": PW.FR_COLOURS,
    "HTR_FR_HOME_SHIELD": PW.FR_COLOURS,
    "FR_LSH": PW.FR_LSH_COLOURS,
}

_NOTE = {
    "HTR_FR_HOME_SHIELD":
        "Standard HTR FR Home Shield; priced per 90 m coil. The code's colour "
        "slot is printed as U+2026 on this table.",
    "FR":
        "Single Core FR PVC, 1100 V, improved fire performance. The colour slot "
        "on the 180 m table is printed as three full stops, not the ellipsis "
        "used elsewhere in the same PDF -- same wire, two printings.",
    "FR_LSH":
        "Single Core FR LSH PVC, 1100 V. LSH = Low Smoke Halogen. Five colours "
        "only; any other colour on specific request.",
}

_PACK_NOTE = ("Standard packing 0.5-6.0 sq.mm is 90 m & 200 m in carton, and "
              "above 10 sq.mm is 1000 m coils. The 200 m project length is "
              "mentioned but NOT PRICED in this document.")


def build(pdf):
    rows_in = HX.extract(pdf)
    rows, bad = [], []
    for r in rows_in:
        code = r["product_code"]
        dec = PW.parse_wire_code(code)
        if dec is None:
            bad.append(f"{code}: does not decode as a Havells wire code")
            continue
        if PW.norm_num(dec["size_mm2"]) != PW.norm_num(r["size_mm2"]):
            bad.append(f"{code}: code says {dec['size_mm2']} sq.mm, page says "
                       f"{r['size_mm2']}")
            continue
        if dec["wire_family"] != r["wire_family"]:
            bad.append(f"{code}: code says {dec['wire_family']}, page says "
                       f"{r['wire_family']}")
            continue
        if float(dec["coil_length_m"]) != float(r["coil_length_m"]):
            bad.append(f"{code}: code says a {dec['coil_length_m']} m coil, "
                       f"page says {r['coil_length_m']}")
            continue

        fam = r["wire_family"]
        note = _NOTE[fam]
        if r["split_row"]:
            note += (" This row's price is printed on a separate line from its "
                     "code in the PDF and was merged back.")
        if r["coil_length_m"] in (90.0, 180.0):
            note += " " + _PACK_NOTE

        rows.append({
            "item_class": "WIRE_SINGLE_CORE",
            "product_family": r["product_family"],
            "product_code": code,
            "description": (
                f"{fam.replace('_', ' ').title()} single core PVC insulated "
                f"copper conductor 1100 V cable, {r['size_mm2']} sq.mm, "
                f"per {r['coil_length_m']:.0f} m coil"),
            "size_mm2": r["size_mm2"],
            "wire_family": fam,
            "colours_available": _COLOURS[fam],
            "rate": r["rate"],
            "rate_uom": "per_coil",
            "coil_length_m": r["coil_length_m"],
            "pack_qty": r["pack_qty"],
            "pack_printed": (f"{r['pack_qty']} N" if r["pack_qty"] else None),
            "hsn_code": HSN,
            "source_page": r["source_page"],
            "notes": note,
        })

    # --- pages 4-6: the six cable shapes the 2-page extract lacked -------
    # Multicore, telecom, submersible, coax, CCS coax, CCTV, speaker and LAN.
    # Read deterministically off the same clean text layer by
    # havells_cables.py; nothing here is hand-typed either.
    more, warn = HC.build_extra(pdf, HSN)
    rows.extend(more)
    for w in warn:
        print("   NOTE", w)

    if bad:
        print(f"REFUSING: {len(bad)} rows fail the code cross-check:")
        for b in bad:
            print("   ", b)
        return None
    return rows


def main(pdf, out_dir="."):
    rows = build(pdf)
    if rows is None:
        return 1
    payload = {
        "brand": BRAND,
        "effective_date": EFFECTIVE,
        "date_basis": DATE_BASIS,
        "price_basis": PRICE_BASIS,
        "source_kind": "PRICE_LIST_PDF",
        "source_pdf": ("Point Wiring/price-lists/HAVELLS/"
                       f"HAVELLS_{EFFECTIVE}.pdf"),
        "notes": ("THE COMPLETE 8-page list, read 2026-07-30. List Price "
                  "w.e.f. 08th Jan 2026. PRICES ARE INCLUSIVE OF GST -- "
                  "page 8 carries the Regular Terms & Conditions that pages "
                  "2-3 only refer to, and it states 'The List prices are "
                  "inclusive of GST'. The earlier 2-page extract lacked that "
                  "page and this book recorded the figures as ex-GST. "
                  "Beyond single-core wire this list also prices multicore "
                  "round sheathed flexible (2-19 core), telecom switchboard "
                  "(by pairs), flat submersible, co-axial TV, CCS co-axial, "
                  "CCTV, speaker and UTP Cat-6 LAN cable -- three of which "
                  "(Cat-6, CCTV, speaker) sit in the team's own calculation "
                  "workbook with the price left blank. A 200 m coil is "
                  "mentioned but NOT priced."),
        "rows": rows,
    }
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "havells_catalog.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)

    # Only single-core rows carry a wire_family; the six cable shapes on
    # pages 4-6 are identified by cores, pairs or a printed label instead, so
    # this summary keys on item_class and sub-splits the wire.
    by_cls = {}
    for r in rows:
        key = r["item_class"]
        if key == "WIRE_SINGLE_CORE":
            key += f" / {r['wire_family']}"
        by_cls[key] = by_cls.get(key, 0) + 1
    print(f"wrote {dest}: {len(rows)} rows")
    for key in sorted(by_cls):
        print(f"   {key}: {by_cls[key]}")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(args[0], args[1] if len(args) > 1 else "."))
