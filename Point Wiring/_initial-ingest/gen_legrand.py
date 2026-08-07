"""Build the LEGRAND Myrius payload from the price list PDF.

    python gen_legrand.py "<legrand.pdf>" "<out_dir>"

`legrand_extract.py` rebuilds the page from word coordinates; this script gives
each row its meaning.

THE CLASSIFICATION RULE, which is the opposite of Braco's lug list: **a Legrand
catalogue number does NOT tell you what the item is.** Verified across all 8
folios -- the 6793 series holds cover plates AND touch switches AND remote
units; 6797 holds cover plates AND USB chargers AND telephone sockets; 6798
holds cover plates AND USB chargers. Every row is classified from its printed
DESCRIPTION first and its section BANNER second. The prefix is used for nothing.

Facts taken from the list, not assumed:
  price basis   "MRP - Maximum Retail Price Inclusive of all taxes including
                GST" -> MRP_INCL_GST. Never discount this as an ex-GST list price.
  range         Myrius only. Folios 234-241 of a much larger book: no Arteor,
                no Britzy, no MCB, no distribution board, no RCCB.
  row count     327 priced rows, asserted. 320 of them are found without the
                photo-caption filter -- the captions mask 7 real rows, and
                there are 126 caption catalogue tokens in the document.
  no date       nothing on any folio prints a W.E.F. date.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "point-wiring-price-ingest", "scripts"))
import legrand_extract as LX  # noqa: E402
import pwlib as PW  # noqa: E402

BRAND = "LEGRAND"
# Nothing on the 8 folios prints an effective date. The team's own rev01 sheet
# is headed "LEGRAND MYRIUS WHITE APRIL 2026" and its figures match this PDF
# exactly (6792 00 = 160, where their older APRIL 2025 sheet carried 148), so
# the date comes from the workbook, on the user's instruction (2026-07-30).
EFFECTIVE = "2026-04-01"
DATE_BASIS = "TEAM_WORKBOOK"
PRICE_BASIS = "MRP_INCL_GST"

EXPECTED_ROWS = 327

# Description-first classification. Ordered: the FIRST rule that matches wins,
# so the more specific phrase must come before the general one ("SWITCH SOCKET"
# before "SWITCH", "BELL PUSH" before "PUSH BUTTON").
_RULES = [
    (r"COVER PLATE", "COVER_PLATE"),
    (r"METAL FLUSH BOX", "BOX_METAL_FLUSH"),
    (r"METAL SURFACE BOX", "BOX_METAL_SURFACE"),
    (r"PLASTIC SURFACE BOX", "BOX_PLASTIC_SURFACE"),
    (r"BLANKING PLATE|DUMMY", "BLANKING_PLATE"),
    (r"CABLE OUTLET", "CABLE_OUTLET"),
    (r"LAMP FOR SWITCH", "INDICATOR"),
    (r"SWITCH SOCKET|SOCKET OUTLET", "SOCKET"),
    (r"SHAVER SOCKET", "SHAVER_SOCKET"),
    (r"USB", "USB_CHARGER"),
    (r"MOTOR STARTER", "MOTOR_STARTER"),
    (r"FAN REGULATOR|TOUCH REGULATOR|TOUCH FAN", "FAN_REGULATOR"),
    (r"DIMMER", "DIMMER"),
    (r"BELL PUSH|PUSH BUTTON", "PUSH_BUTTON"),
    (r"KEY CARD|KEY FOB|DND|MMR|SCRAPER", "HOSPITALITY"),
    (r"EMERGENCY LIGHT|SKIRTING LIGHT|READING LIGHT|TORCH", "LIGHT_MODULE"),
    (r"LOUDSPEAKER|LOUD SPEAKER|VOLUME|SOUND (DIFFUSION|RECEIVER)|BLUETOOTH",
     "SOUND_MODULE"),
    (r"BUZZER", "BUZZER"),
    (r"BELL CALL|INDICATOR PLATE|^INDICATOR|NEON", "INDICATOR"),
    (r"SENSOR", "SENSOR"),
    (r"REMOTE", "TIMER_REMOTE"),
    (r"RJ11|RJ45|CAT\s*[56]|TELEPHONE|DATA|INFORMATION SOCKET|TV SOCKET"
     r"|CO-?AXIAL|TV OUTLET", "DATA_OUTLET"),
    (r"HDMI|AUDIO|VIDEO|VGA|PROJECTOR|SPEAKER SOCKET", "AV_OUTLET"),
    (r"SOCKET", "SOCKET"),
    (r"CURTAIN", "SWITCH"),
    (r"INTERMEDIATE|SWITCH", "SWITCH"),
]
# The banner is the fallback when a description is too terse to classify.
_BANNER_RULES = [
    (r"COVER PLATE", "COVER_PLATE"),
    (r"METAL FLUSH BOX", "BOX_METAL_FLUSH"),
    (r"METAL SURFACE BOX", "BOX_METAL_SURFACE"),
    (r"PLASTIC SURFACE BOX", "BOX_PLASTIC_SURFACE"),
    (r"FAN REGULATOR|DIMMER", "FAN_REGULATOR"),
    (r"PUSH BUTTON", "PUSH_BUTTON"),
    (r"SOCKET", "SOCKET"),
    (r"USB", "USB_CHARGER"),
    (r"MOTOR STARTER", "MOTOR_STARTER"),
    (r"SENSOR", "SENSOR"),
    (r"KEYCARD|DND|MMR", "HOSPITALITY"),
    (r"LIGHT", "LIGHT_MODULE"),
    (r"SPEAKER|SOUND", "SOUND_MODULE"),
    (r"BUZZER", "BUZZER"),
    (r"INDICATOR", "INDICATOR"),
    (r"REMOTE", "TIMER_REMOTE"),
    (r"DATA|VOICE|TV", "DATA_OUTLET"),
    (r"AUDIO|VIDEO", "AV_OUTLET"),
    (r"TOUCH|SWITCH", "SWITCH"),
]

# Mechanism finish by prefix. This is the ONE thing the prefix reliably says,
# and only for mechanisms -- a plate's finish comes from its banner.
_MECH_FINISH = {"6792": "CLASSIC_WHITE", "6793": "CLASSIC_WHITE",
                "6794": "CHARCOAL_GREY"}

_TAG_RULES = [
    (r"WITH INDICATOR", "WITH_INDICATOR"),
    (r"\bISI\b", "ISI"),
    (r"ANTI-?BACTERIAL", "ANTI_BACTERIAL"),
    (r"\bBLDC\b", "BLDC"),
    (r"\bBIG\b|\(BIG\)", "BIG"),
    (r"INTERMEDIATE", "INTERMEDIATE"),
    (r"360", "360_DEG"),
    (r"SHUTTER", "WITH_SHUTTER"),
    (r"\bDND\b", "DND"),
    (r"2 ROWS|3 ROWS|ROWS\*", "MULTI_ROW"),
]


def classify(desc, banner):
    up = PW.norm_text(desc)
    for pat, cls in _RULES:
        if re.search(pat, up):
            return cls, "description"
    up_b = PW.norm_text(banner or "")
    for pat, cls in _BANNER_RULES:
        if re.search(pat, up_b):
            return cls, "banner"
    return None, None


def tags_for(desc, banner):
    up = PW.norm_text(desc) + " " + PW.norm_text(banner or "")
    return [t for pat, t in _TAG_RULES if re.search(pat, up)]


def build(pdf):
    recs = LX.extract(pdf)
    if len(recs) != EXPECTED_ROWS:
        print(f"REFUSING: extracted {len(recs)} priced rows, expected "
              f"{EXPECTED_ROWS}. The page geometry or the caption filter has "
              "moved -- check with --raw before changing this number.")
        return None

    rows, bad, unclassified = [], [], []
    by_code = {}

    for r in recs:
        code = r["product_code"]
        key = PW.norm_code(code)
        desc, banner = r["description"], r["banner"]

        cls, via = classify(desc, banner)
        if cls is None:
            unclassified.append(f"{code}: {desc!r} under banner {banner!r}")
            continue

        ms, lo, hi = PW.parse_module_size(desc)
        spec = PW.parse_electrical_spec(desc)

        # A plate's finish is stated by its banner; a mechanism's is implied by
        # its prefix -- the one thing the prefix does say, and only here.
        finish = PW.classify_finish(banner)
        if finish == "NA":
            finish = PW.classify_finish(desc)
        if finish == "NA":
            finish = _MECH_FINISH.get(key[:4], "NA")

        tags = tags_for(desc, banner)
        if r["code_printed_unspaced"]:
            tags.append("CODE_PRINTED_UNSPACED")
        pack_qty, pack_printed = PW.parse_pack(r["pack"])

        note = (f"Folio {233 + r['source_page']}, "
                f"{'left' if r['side'] == 'L' else 'right'} column, under the "
                f"printed heading {banner!r}. Classified from the {via}: a "
                "Legrand catalogue number does not identify the product "
                "(the 6793/6797/6798 series each mix plates with mechanisms).")
        if r["code_printed_unspaced"]:
            note += (" This code is printed WITHOUT the usual space "
                     "(679598, not 6795 98) -- the only such row in the list.")
        if ms is None and cls in PW.MODULE_REQUIRED:
            bad.append(f"{code}: a {cls} with no module size")

        # --- a code reprinted in two finish sections is ONE part ----------
        if key in by_code:
            prev = by_code[key]
            if abs(float(prev["rate"]) - float(r["mrp"])) > 0.005:
                bad.append(f"{code}: reprinted at two DIFFERENT prices, "
                           f"{prev['rate']} and {r['mrp']}")
            else:
                prev["notes"] += (f" Reprinted identically on folio "
                                  f"{233 + r['source_page']}; one part, "
                                  "one row.")
            continue

        rec = {
            "item_class": cls,
            "product_family": banner or "Myrius",
            "product_code": code,
            "description": desc,
            "module_size": ms or "NA",
            "module_min": lo,
            "module_max": hi,
            "finish": finish,
            "current_rating_a": spec["current_rating_a"],
            "rating_w": spec["rating_w"],
            "ways": spec["ways"],
            "pole_config": spec["pole_config"],
            "variant_tag": "|".join(tags),
            "rate": r["mrp"],
            "rate_uom": "per_piece",
            "pack_qty": pack_qty,
            "pack_printed": pack_printed,
            "source_page": r["source_page"],
            "notes": note,
        }
        by_code[key] = rec
        rows.append(rec)

    if unclassified:
        print(f"REFUSING: {len(unclassified)} rows could not be classified "
              "from their description or banner (add a rule, never guess):")
        for u in unclassified[:15]:
            print("   ", u)
        return None
    if bad:
        print(f"REFUSING: {len(bad)} problem(s):")
        for b in bad[:15]:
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
        "source_pdf": ("Point Wiring/price-lists/LEGRAND/"
                       f"LEGRAND_{EFFECTIVE}.pdf"),
        "notes": (
            "Myrius range only -- folios 234-241 of the full Legrand India "
            "book. NO Arteor, NO Britzy, NO MCBs, NO distribution boards, NO "
            "RCCBs, NO isolators: if a job needs those, a different PDF is "
            "required. Prices are MRP INCLUSIVE of all taxes including GST "
            "(the list's own footnote) -- they are NOT an ex-GST list price and "
            "must not be discounted as one. No effective date is printed "
            "anywhere in the document; dated 01-04-2026 from the team's own "
            "rev01 workbook heading 'LEGRAND MYRIUS WHITE APRIL 2026', whose "
            "figures match this PDF exactly."),
        "rows": rows,
    }
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "legrand_catalog.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)

    by_cls, by_via = {}, {}
    for r in rows:
        by_cls[r["item_class"]] = by_cls.get(r["item_class"], 0) + 1
        via = "banner" if "from the banner" in r["notes"] else "description"
        by_via[via] = by_via.get(via, 0) + 1
    print(f"wrote {dest}: {len(rows)} rows "
          f"(from {EXPECTED_ROWS} printed rows; the difference is codes "
          "reprinted in two finish sections)")
    for c in sorted(by_cls, key=lambda k: -by_cls[k]):
        print(f"   {c}: {by_cls[c]}")
    print(f"   classified from: {by_via}")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(args[0], args[1] if len(args) > 1 else "."))
