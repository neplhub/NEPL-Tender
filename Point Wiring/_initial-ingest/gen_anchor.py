"""Anchor (by Panasonic) ROMA CLASSIC WHITE -> two catalog payloads.

Two source documents arrived together on 2026-08-03 and stay two ingests,
because they are two different documents with two different publishers:

  1. `ROMA CLASSIC WHITE 2026.pdf` -- a ONE-PAGE sheet issued by UMA SALES
     CORPORATION, Surat, "AUTHORIZED DISTRIBUTORE" for Anchor by Panasonic.
     45 rows: 27 modular devices + 18 cover plates (Tresa and Lira).
     It has a clean text layer and is read deterministically by pdfplumber;
     the transcription below is nevertheless written out in full so the read
     is reviewable without re-opening the PDF.
     `source_kind = VENDOR_QUOTE` -- the MRPs are Anchor's, but the 55%/53%
     discount column is THIS DISTRIBUTOR's offer, not a published Anchor
     figure. Calling it a PRICE_LIST_PDF would put that in the audit trail as
     the manufacturer's own list.

  2. `WhatsApp Image 2026-08-03 at 11.59.50 AM.jpeg` -- a photograph of a page
     of Anchor's own printed catalogue, "CONCEALED GI SHEET METAL BOXES",
     9 rows. `source_kind = PRICE_LIST_PDF` (the manufacturer's published
     list; the member name says PDF but the vocabulary means "the maker's own
     price list", and the archived file keeps its .jpeg extension).

     **The photograph is CROPPED and that is recorded on every row.** The
     column headers are cut off at the top and one whole column is cut off at
     the right edge (it reads "1..." on the first four rows and "5..." on the
     rest -- almost certainly standard packing, but it is NOT readable). The
     figures transcribed as `rate` are the last fully visible column. They are
     read as MRP because that is Anchor's catalogue column order
     (Cat.No. | Description | Dimensions | HSN | MRP | Std. Packing) and
     because they sit sensibly below Legrand's own metal flush box at the same
     module count (Anchor 1-2M Rs 73 vs Legrand 689007 Rs 170 -- Roma is the
     value range). Confirmed with the user before ingesting. `pack_qty` is
     left BLANK rather than guessed at.

NEITHER DOCUMENT PRINTS AN EFFECTIVE DATE. The user set it to 2026-08-03, the
day both arrived, so `date_basis = USER_STATED` on both -- never PRINTED_WEF.
Anchor is a new brand with nothing to supersede, so a receipt date is safe
here in a way it would not be on a brand that already had rows.

    python gen_anchor.py "<staging dir>"

Writes `anchor_catalog.json` (the distributor sheet) and
`anchor_boxes_catalog.json` (the catalogue page) into the staging dir.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".claude", "skills", "point-wiring-price-ingest", "scripts"))
import pwlib as PW  # noqa: E402

BRAND = "ANCHOR"
EFFECTIVE = "2026-08-03"

# --------------------------------------------------------------------------
# 1. UMA SALES CORPORATION distributor sheet -- modular devices
#
# (code, description, mrp, disc_pct_printed, net_with_gst_printed,
#  item_class, module_size_printed, variant_tag)
#
# `module_size_printed` is filled ONLY where the sheet prints one. The sheet
# marks the 2-module variants explicitly ("... 2M") and leaves the 1-module
# ones unmarked, so absence is not proof of 1M -- it is not stated, and a
# guessed module count would size the wrong cover plate downstream. Left
# blank, and reported as the gap it is.
# --------------------------------------------------------------------------
DEVICES = [
    ("21011",  "10A 1 Way Switch",                    77,  None, 40.88, "SWITCH",         None, None),
    ("21022",  "10A 2 Way Switch",                   186,  55,   98.76, "SWITCH",         None, None),
    ("21044",  "10A Bell Push Switch",               193,  55,  102.48, "PUSH_BUTTON",    None, None),
    ("21055",  "10A Bell Push Switch with Ind.",     206,  55,  109.38, "PUSH_BUTTON",    None, "WITH_INDICATOR"),
    ("21554",  "10A Bell Push Switch 2M",            221,  55,  117.35, "PUSH_BUTTON",    "2M", None),
    ("30715",  "10A Bell Push Switch with Ind. 2M",  242,  55,  128.50, "PUSH_BUTTON",    "2M", "WITH_INDICATOR"),
    ("21066",  "20A 1 Way Switch",                   206,  55,  109.38, "SWITCH",         None, None),
    ("21077",  "20A 1 Way Switch With Ind",          245,  55,  130.09, "SWITCH",         None, "WITH_INDICATOR"),
    ("21984",  "32A 1 Way DP Switch With Ind 2M",    406,  55,  215.58, "SWITCH",         "2M", "WITH_INDICATOR"),
    ("21102",  "10A 3 Pin Socket ISI",               179,  55,   95.04, "SOCKET",         None, "ISI"),
    ("30828",  "20A Twin Socket",                    319,  55,  169.38, "SOCKET",         None, "TWIN"),
    ("22546",  "1M Step Regulator",                  441,  55,  234.17, "FAN_REGULATOR",  "1M", "STEP"),
    ("21496",  "2M Step Regulator",                  616,  55,  327.09, "FAN_REGULATOR",  "2M", "STEP"),
    ("20799",  "1M Dimmer",                          545,  55,  289.39, "DIMMER",         "1M", None),
    ("20405",  "25A Motor Starter",                  587,  55,  311.69, "MOTOR_STARTER",  None, None),
    ("21157",  "TV Socket",                          204,  55,  108.32, "AV_OUTLET",      None, None),
    ("20857",  "Telephone Jack RJ 11",               204,  55,  108.32, "DATA_OUTLET",    None, "RJ11"),
    ("34942",  "Telephone Jack RJ 11 Double 1M",     290,  55,  153.99, "DATA_OUTLET",    "1M", "RJ11_DOUBLE"),
    ("35763",  "RJ 45 Cat 6 Jack",                   842,  55,  447.10, "DATA_OUTLET",    None, "RJ45_CAT6"),
    ("21598",  "Blank Plate",                         45,  55,   23.89, "BLANKING_PLATE", None, None),
    ("21180R", "Neon Indicator",                     143,  55,   75.93, "INDICATOR",      None, "NEON"),
    ("20462",  "USB Charger 2100mA 1M",             1480,  55,  785.88, "USB_CHARGER",    "1M", None),
    ("21204",  "Buzzer",                             250,  53,  132.75, "BUZZER",         None, None),
    ("20358",  "Bell Indicator (Hospital Series)",   386,  53,  214.08, "HOSPITALITY",    None, "BELL_INDICATOR"),
    ("21770",  "Key Tag 32A DP",                     941,  53,  521.80, "HOSPITALITY",    None, "KEY_TAG"),
]

# Printed on the same sheet, deliberately NOT emitted -- reported instead.
# Both reasons stand on their own:
#   * no catalogue number is printed against either row, so there is no
#     identity to key on; a synth_code would mint a '~' code for a part the
#     supplier can actually name, which is not what synth_code is for.
#   * an MCB is not a point-wiring item. There is no MCB class among the 62,
#     on purpose -- distribution-board gear is a different category, and it is
#     the same gap already recorded against the Legrand list.
SKIPPED_DEVICES = [
    (None, "MCB SP 6A-32A", 365, 53, 202.42),
    (None, "MCB DP 6A-32A", 790, 53, 438.13),
]

# (module label, tresa code, tresa mrp, lira code, lira mrp) -- all at 55%.
# '8MH' is the 8-module HORIZONTAL plate; it is an 8-module carrier, so the
# module size is 8M and the orientation rides on variant_tag.
PLATES = [
    ("1M",  "30216WH", 149, "35286WH", 149),
    ("2M",  "30227WH", 149, "35297WH", 149),
    ("3M",  "30238WH", 191, "35300WH", 173),
    ("4M",  "30249WH", 223, "35311WH", 212),
    ("6M",  "30250WH", 307, "35322WH", 306),
    ("8MH", "30384WH", 392, "35344WH", 369),
    ("12M", "30271WH", 485, "35355WH", 485),
    ("16M", "34680WH", 545, "35366WH", 550),
    ("18M", "30282WH", 570, "35377WH", 604),
]

# --------------------------------------------------------------------------
# 2. Anchor catalogue page -- concealed GI sheet metal boxes
#
# (code, description as printed, printed dimension triple, mrp)
#
# The dimension triple is printed without a visible unit (the header band is
# cropped away). It is centimetres: 7.9 x 7.5 x 4.6 cm = 79 x 75 x 46 mm is a
# 1/2-module box, and the same figures read as millimetres would be smaller
# than a single module. The MIDDLE figure is the one that grows with the
# module count (7.5 -> 9.9 -> 13.5 -> 20.7), so it is the width and the first
# is the height; the third shrinks to nothing but depth. Stored in mm.
# --------------------------------------------------------------------------
BOXES = [
    ("21780", "1 or 2 Module",             (7.9,  7.5,  4.6),  73),
    ("21452", "3 Module",                  (7.9,  9.9,  4.6), 100),
    ("21791", "4 Module",                  (7.9, 13.5,  5.2), 121),
    ("21463", "6 Module",                  (7.9, 20.7,  5.2), 162),
    ("30453", "8 or 9 Module Horizontal",  (7.9, 23.0,  5.2), 207),
    ("21474", "8 Module Rectangular",     (13.2, 13.5,  5.6), 207),
    ("21485", "12 Module",                (13.2, 20.7,  5.6), 256),
    ("21736", "16 Module",                (14.2, 23.0,  5.6), 293),
    ("21758", "18 Module",                (20.7, 20.7,  6.0), 325),
]

CROP_NOTE = ("Read from a photograph of the printed catalogue page. The column "
             "headers are cropped off the top and one column is cropped off the "
             "right edge (packing, not readable), so pack_qty is blank rather "
             "than guessed. The figure taken as MRP is the last fully visible "
             "column.")


def _module(label_or_text):
    """Module label + range, via pwlib so the payload and the master agree."""
    if label_or_text in (None, ""):
        return (None, None, None)
    if label_or_text == "8MH":                      # 8 Module Horizontal
        return ("8M", 8, 8)
    if label_or_text.endswith("M") and label_or_text[:-1].isdigit():
        n = int(label_or_text[:-1])
        return (f"{n}M", n, n)
    return PW.parse_module_size(label_or_text)


def _device_rows():
    rows = []
    for code, desc, mrp, disc, net, cls, mod, tag in DEVICES:
        spec = PW.parse_electrical_spec(desc)
        ms, lo, hi = _module(mod)
        note = (f"UMA Sales Corporation distributor sheet. MRP Rs {mrp}; the "
                f"sheet's own net is MRP less {disc}% plus 18% GST = "
                f"Rs {net:.2f}. The discount is the distributor's offer and is "
                f"NOT stored -- pass it per job with --discount.")
        if disc is None:
            note = (f"UMA Sales Corporation distributor sheet. MRP Rs {mrp}. "
                    f"THE DISCOUNT CELL IS BLANK on this row, but its printed "
                    f"net of Rs {net:.2f} is MRP less 55% plus 18% GST, the "
                    f"same as every other row in the table. Recorded as "
                    f"printed -- the blank is the sheet's, not ours.")
        elif code == "21204":
            note = (f"UMA Sales Corporation distributor sheet. MRP Rs {mrp}. "
                    f"THE ROW DOES NOT RECONCILE WITH ITSELF: the printed "
                    f"discount of 53% gives Rs 138.65, but the sheet prints "
                    f"Rs {net:.2f}, which is 55%. Recorded as printed and "
                    f"flagged, never 'fixed'.")
        elif code == "21770":
            note = (f"UMA Sales Corporation distributor sheet. MRP Rs {mrp}; "
                    f"MRP less {disc}% plus 18% GST = Rs 521.88 where the "
                    f"sheet prints Rs {net:.2f} -- a one-paise rounding, "
                    f"recorded as printed.")
        row = {
            "item_class": cls,
            "product_family": "Roma Classic White - Modular Devices",
            "product_code": code,
            "description": desc,
            "finish": "CLASSIC_WHITE",
            "rate": float(mrp),
            "rate_uom": "per_piece",
            "source_page": 1,
            "notes": note,
        }
        if ms:
            row.update(module_size=ms, module_min=lo, module_max=hi)
        if tag:
            row["variant_tag"] = tag
        for k in ("current_rating_a", "ways"):
            if spec.get(k) is not None:
                row[k] = spec[k]
        if spec.get("pole_config") not in (None, "NA"):
            row["pole_config"] = spec["pole_config"]
        rows.append(row)
    return rows


def _plate_rows():
    rows = []
    for label, t_code, t_mrp, l_code, l_mrp in PLATES:
        ms, lo, hi = _module(label)
        for family, code, mrp in (("Tresa", t_code, t_mrp),
                                  ("Lira", l_code, l_mrp)):
            desc = f"{family} Plate - {label.replace('MH', 'M Horizontal')}"
            row = {
                "item_class": "COVER_PLATE",
                "product_family": f"Roma Classic White - {family} Plates",
                "product_code": code,
                "description": desc,
                "module_size": ms, "module_min": lo, "module_max": hi,
                "finish": "CLASSIC_WHITE",
                "rate": float(mrp),
                "rate_uom": "per_piece",
                "source_page": 1,
                "notes": (f"UMA Sales Corporation distributor sheet, PLATES "
                          f"table. MRP Rs {mrp}; the sheet's net is MRP less "
                          f"55% plus 18% GST. The code's WH suffix is the "
                          f"white finish. The discount is the distributor's "
                          f"offer and is NOT stored."),
            }
            if label == "8MH":
                row["variant_tag"] = "HORIZONTAL"
            rows.append(row)
    return rows


def _box_rows():
    rows = []
    for code, desc, (h, w, d), mrp in BOXES:
        ms, lo, hi = _module(desc)
        note = (f"Anchor catalogue page 'CONCEALED GI SHEET METAL BOXES'. "
                f"Printed dimensions {h} x {w} x {d} (cm, unit not visible on "
                f"the crop); stored in mm as height x width x depth. "
                f"HSN 85389000. {CROP_NOTE}")
        if code in ("30453", "21474"):
            note += (" Note 30453 (8/9 module horizontal) and 21474 (8 module "
                     "rectangular) are BOTH Rs 207 -- two different boxes at "
                     "one price, as printed. Not an error.")
        rows.append({
            "item_class": "BOX_METAL_FLUSH",
            "product_family": "Roma - Concealed GI Sheet Metal Boxes",
            "product_code": code,
            "description": f"Concealed GI Sheet Metal Box - {desc}",
            "module_size": ms, "module_min": lo, "module_max": hi,
            "finish": "NA",
            "rate": float(mrp),
            "rate_uom": "per_piece",
            "hsn_code": "85389000",
            "size_h_mm": round(h * 10, 1),
            "size_w_mm": round(w * 10, 1),
            "size_d_mm": round(d * 10, 1),
            "source_page": 1,
            "notes": note,
        })
    return rows


def main(staging):
    os.makedirs(staging, exist_ok=True)

    sheet = {
        "brand": BRAND,
        "effective_date": EFFECTIVE,
        "date_basis": "USER_STATED",
        "price_basis": "MRP_INCL_GST",
        "source_kind": "VENDOR_QUOTE",
        "source_pdf": f"Point Wiring/price-lists/ANCHOR/ANCHOR_{EFFECTIVE}.pdf",
        "notes": (
            "Anchor by Panasonic, ROMA CLASSIC WHITE. One-page sheet from UMA "
            "SALES CORPORATION, Surat, authorised distributor. The document "
            "prints MRP, a trade DISCOUNT (55% on most rows, 53% on five), "
            "GST 18% and a net 'Price WithGST' = MRP x (1-disc) x 1.18. "
            "ONLY THE MRP IS STORED: the discount is this distributor's offer "
            "and moves per job and per negotiation, so it is recorded here and "
            "in every row's notes but never in the book -- pass it at query "
            "time with --discount. The MRP is recorded MRP_INCL_GST, the same "
            "basis as Legrand's modular range; note that the document's own "
            "arithmetic nonetheless adds 18% on top of the discounted figure, "
            "which is the ordinary dealer-billing convention. "
            "NO EFFECTIVE DATE IS PRINTED anywhere on the sheet -- only '2026' "
            "in the filename. Dated by the user to the day it arrived. "
            "Two rows are printed WITHOUT a catalogue number (MCB SP and MCB "
            "DP 6A-32A) and are not ingested: an MCB is distribution-board "
            "gear, not a point-wiring item. "
            "The sheet states no module count for 17 of the 25 devices; those "
            "rows carry no module size rather than an assumed 1M."),
        "rows": _device_rows() + _plate_rows(),
    }

    boxes = {
        "brand": BRAND,
        "effective_date": EFFECTIVE,
        "date_basis": "USER_STATED",
        "price_basis": "MRP_INCL_GST",
        "source_kind": "PRICE_LIST_PDF",
        "source_pdf": f"Point Wiring/price-lists/ANCHOR/ANCHOR_{EFFECTIVE}.jpeg",
        "notes": (
            "Anchor by Panasonic, concealed GI sheet metal boxes (the modular "
            "boxes the Roma plates and mechanisms mount into). Photograph of a "
            "page of Anchor's own printed catalogue, so the MRP is the "
            "manufacturer's, with no distributor discount on the page. "
            + CROP_NOTE +
            " NO EFFECTIVE DATE is visible; dated by the user to the day it "
            "arrived. Kept as its own ingest rather than merged into the UMA "
            "Sales sheet because it is a different document by a different "
            "publisher."),
        "rows": _box_rows(),
    }

    for name, payload in (("anchor_catalog.json", sheet),
                          ("anchor_boxes_catalog.json", boxes)):
        path = os.path.join(staging, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=1, ensure_ascii=False)
        print(f"wrote {path}  ({len(payload['rows'])} rows, "
              f"{payload['source_kind']})")

    print(f"\ndeliberately NOT emitted ({len(SKIPPED_DEVICES)} rows printed on "
          f"the UMA Sales sheet):")
    for _, desc, mrp, disc, net in SKIPPED_DEVICES:
        print(f"  {desc:<20} MRP {mrp}  {disc}%  net {net}   "
              f"-- no catalogue number printed, and an MCB is not a "
              f"point-wiring item")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
