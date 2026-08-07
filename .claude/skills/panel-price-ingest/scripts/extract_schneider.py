"""Extract a priceable catalog from a Schneider price-list PDF.

    python extract_schneider.py "<pdf>" "<out_dir>" [--verify "<models.json>"]

The PDF is a bundle of ~15 separate Schneider price lists (EasyPact NW ACB,
EasyPact EZC/CVS, ComPact NSX, Acti 9, TeSys, VarSet APFC, ...). Layouts differ
between them, so this does NOT assume fixed geometry. It works off the one thing
that is stable everywhere: a Schneider *reference* token, and the price that sits
immediately to its right in the same table row.

Method
------
1. Words with coordinates (PyMuPDF), clustered into rows by y.
2. Strong reference tokens (those containing letters -- LV525343FT, ENW212N4NW6S,
   A9N1P06C) establish where the "Reference" columns are on that page.
3. Bare-numeric legacy references (33673, 29450) are only accepted when they land
   in one of those established reference columns -- otherwise a price would be
   mistaken for a reference.
4. Pole count comes from the column header ("Three Pole Reference" / "Four Pole
   Reference") by x-position, so the 3P and 4P halves of one printed row explode
   into two catalog rows -- one buyable part each.
5. Rating and breaking capacity come from the left-hand columns of the same row,
   with the breaking capacity carried forward (it is printed once per merged
   block).
6. Trip-unit adder rules ("replace 6S by 6A, Add Rs 13930") are parsed separately
   -- the ENW tables only print the base 6S/2S variants and give the rest as
   arithmetic. Without these, no ACB in a real BOM can be priced.

Writes catalog.json + adders.json to <out_dir>.
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

import fitz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402

# --------------------------------------------------------------------------
# Token patterns
# --------------------------------------------------------------------------
# A "strong" reference always contains letters, so it can never be confused with
# a price. These anchor the reference columns on each page.
STRONG_REF_RE = re.compile(
    r"^(?:"
    r"LV\d{5,6}[A-Z_]*"          # LV525343FT, LV432598, LV429338_IN
    r"|ENW\d{3}[A-Z]\d[A-Z]{2}\d[A-Z]"   # ENW212N4NW6S
    r"|MTZ[0-9A-Z.]{5,}"                 # MTZ350H16.0A4PED
    r"|A9[A-Z0-9]{4,}"                   # A9N1P06C, A9N3P25DGN
    r"|EZC[0-9A-Z]{4,}"                  # EZC100H3025
    r"|C\d{2,3}[A-Z]\d{2}[A-Z][0-9A-Z_]*"  # C25H46A250, C080H46AFME
    r"|LC1[A-Z0-9]{4,}"                  # LC1E1210M7
    r"|LA[A-Z0-9]{3,}"                   # LAEN22
    r"|CA[DE][0-9A-Z]{3,}"               # CAE22M5, CAD32M5
    r"|MVS\d{3,}"                        # MVS15511
    r"|GV[0-9A-Z]{3,}"                   # GV2ME, MPCBs
    r"|[A-Z]{2,5}\d{3,}[A-Z0-9_]*"       # generic catch-all with letters first
    r")$"
)
# Legacy Schneider references are bare 5-digit numbers (33673, 29450, 32493).
# Indistinguishable from a price on text alone -- only accepted inside a known
# reference column.
LEGACY_REF_RE = re.compile(r"^\d{5}$")
PRICE_RE = re.compile(r"^\d{1,3}(?:,\d{3})+$|^\d{2,8}$")
RATING_RE = re.compile(r"^(\d+(?:\.\d+)?)A$", re.I)
ICU_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*kA$", re.I)

# Prices below this are almost certainly not MRPs (they are ratings, page
# numbers, quantities). Schneider's cheapest listed part is a few hundred rupees.
MIN_PRICE = 100
MAX_PRICE = 50_000_000

Y_TOL = 3.0     # points; rows are ~9-12pt apart
COL_TOL = 22.0  # points; how close a token must be to a column's x to belong


def rows_of(page):
    """Cluster a page's words into rows: [(y, [(x, word), ...]), ...]."""
    buckets = defaultdict(list)
    for x0, y0, _x1, _y1, word, *_ in page.get_text("words"):
        buckets[round(y0 / Y_TOL)].append((x0, word))
    return [(k * Y_TOL, sorted(v)) for k, v in sorted(buckets.items())]


_BOILERPLATE = ("W.E.F.", "se.com", "NORMAL STOCK", "For details", "Note:",
                "Price List", "Please contact", "For Details")


def page_header(rows):
    """The product-family banner printed across the top of a price page.

    Taken from the topmost WORD rows, not from get_text() line order -- the
    line order puts the 'W.E.F. June 10th' boilerplate first and would bury the
    family name.
    """
    out = []
    for y, row in rows:
        if y > 60:
            break
        txt = " ".join(w for _x, w in row).strip()
        if not txt or txt.isdigit():
            continue
        if any(txt.startswith(s) for s in _BOILERPLATE):
            continue
        out.append(txt)
    return " / ".join(out[:2])[:120]


# Accessory tables split their reference columns by the MCCB FRAME the accessory
# fits, and the frame range is printed as the column header:
#
#   Rotary Handles      100/160/250A -> Reference @282 | 400/630A -> Reference @418
#                       LV429338_IN  ------^             LV432598_IN ------^
#
# That is precisely the choice a human makes when filling these rows, so the
# column label is the single most valuable thing on an accessory page. Capture it.
_AMP_RANGE_RE = re.compile(r"(\d+)(?:\s*/\s*(\d+))*\s*A\b")


_LABEL_NOISE = {"Reference", "Unit", "MRP", "[`]", "Description", "Type", "*",
                "**", "#"}


def header_blocks(rows):
    """[(y, {ref_col_x: label}), ...] -- one entry per table header on the page.

    Must be scoped by y, not merged page-wide: page 23 stacks FOUR tables
    (auxiliary contacts, motor mechanism, voltage releases, rotary handles) whose
    reference columns land on nearly the same x. Merging them page-wide gave the
    rotary handles the voltage-release table's header ('Shunt Release'), which is
    exactly the kind of silently-wrong answer this system must not produce.
    """
    blocks = []
    for y, row in rows:
        ref_xs = sorted(x for x, w in row if w == "Reference")
        if not ref_xs:
            continue
        labels = {}
        for x in ref_xs:
            above = []
            for yy, r2 in rows:
                # only the 1-2 printed lines directly above this header row
                if not (0 < y - yy <= 14):
                    continue
                above += [w for xx, w in r2
                          if abs(xx - x) <= 30 and w not in _LABEL_NOISE]
            labels[x] = " ".join(above).strip()
        blocks.append((y, labels))
    return blocks


def label_poles(label):
    if re.search(r"\bFour\b|\b4P\b", label or ""):
        return 4
    if re.search(r"\bThree\b|\b3P\b", label or ""):
        return 3
    return None


def label_frames(label):
    """'100/160/250A' -> ['NSX100','NSX160','NSX250'];  '400/630A' -> [400,630].

    This is what lets an accessory be looked up by its PARENT breaker's frame.
    """
    if not label:
        return None
    m = re.search(r"((?:\d+\s*/\s*)*\d+)\s*A\b", label)
    if not m:
        return None
    amps = [int(a) for a in re.findall(r"\d+", m.group(1))]
    if not amps or any(a > 1600 for a in amps):
        return None
    frames = [PL.frame_band(a) for a in amps]
    # 'Upto 100A only' means exactly the 100A frame, not everything below it.
    return "|".join(dict.fromkeys(f for f in frames if f)) or None


# The MCCB trip unit is not printed per row -- it is the identity of the whole
# table ('Fixed Thermal Magnetic' vs 'built-in LSIG Electronic trip unit ETS 6').
def page_trip_type(text):
    t = text.upper()
    # Check electronic first: those pages are unambiguous.
    if re.search(r"ELECTRONIC TRIP|\bLSIG\b|\bETS\s*\d|MICROLOGIC|MICROPROCESSOR",
                 t):
        return "MP"
    # 'Fixed Thermal / Fixed Magnetic' is laid out in two columns, so the words
    # are NOT adjacent in the text stream -- requiring 'THERMAL MAGNETIC' as a
    # phrase silently matched nothing on the whole EasyPact CVS TM range.
    if re.search(r"\bTMD\b", t) or ("THERMAL" in t and "MAGNETIC" in t):
        return "TM"
    return None


def page_trip_setting(text):
    """Adjustable vs fixed overload -- the ONLY thing separating LV525343 from
    LV525343FT, which are two different MCCBs at Rs 53,380 and Rs 45,240.

      p17  'EasyPact CVS 100 to 250A Fixed Thermal Fixed Magnetic'   -> FIXED
      p18  'EasyPact CVS 100 to 630A Overload Setting (Ir) 0.7-1xIn' -> ADJ

    LT panels specify the adjustable variant so the breaker can be coordinated;
    the reference workbook's human picks are adjustable every time.
    """
    t = text.upper()
    if re.search(r"OVERLOAD SETTING|\(IR\)|ADJUSTABLE", t):
        return "ADJ"
    if "FIXED THERMAL" in t:
        return "FIXED"
    return None


def extract_page(page, pno, carried=None):
    """Pull priceable (reference, mrp, spec) records off one page.

    carried_trip/_family let a table that spans pages keep its identity: the
    'Fixed Thermal Magnetic' heading is printed once on p17 and the table runs on
    to p18, which says nothing about its trip unit at all.
    """
    carried = carried or {}
    rows = rows_of(page)
    if not rows:
        return [], carried

    # 1. Where are the reference columns? Anchor on strong refs.
    ref_xs = defaultdict(int)
    for _y, row in rows:
        for x, w in row:
            if STRONG_REF_RE.match(w):
                ref_xs[round(x / 5) * 5] += 1
    if not ref_xs:
        return [], carried
    ref_cols = sorted(x for x, n in ref_xs.items() if n >= 1)

    def in_ref_col(x):
        return any(abs(x - c) <= COL_TOL for c in ref_cols)

    # 2. What does each reference column mean? Poles, or an applicable frame
    #    range. Scoped to the nearest table header ABOVE the row being read.
    blocks = header_blocks(rows)

    def label_for(y, x):
        above = [b for b in blocks if b[0] <= y + Y_TOL]
        if not above:
            return ""
        labels = above[-1][1]
        near = [(abs(x - lx), lx) for lx in labels if abs(x - lx) <= COL_TOL]
        return labels[min(near)[1]] if near else ""

    ptext = page.get_text()
    header = page_header(rows) or carried.get("family") or ""
    trip = page_trip_type(ptext)
    setting = page_trip_setting(ptext)
    # A table that runs over a page break states its identity only once.
    if header == carried.get("family"):
        trip = trip or carried.get("trip")
        setting = setting or carried.get("setting")
    out = []
    icu = None      # breaking capacity is printed once per merged block
    section = ""    # last heading line seen above the current row

    for _rowy, row in rows:
        words = [w for _x, w in row]

        # carry forward the block's breaking capacity
        for w in words:
            m = ICU_RE.match(w)
            if m:
                icu = float(m.group(1))

        # a row with no reference is either a heading or noise
        refs = [(x, w) for x, w in row
                if STRONG_REF_RE.match(w) or
                (LEGACY_REF_RE.match(w) and in_ref_col(x))]
        if not refs:
            txt = " ".join(words)
            # Never mistake a table header for a section heading -- that is how
            # 'as per IEC 60947-2 Reference [`]' ended up as a description.
            if ("Reference" in words or "MRP" in words or "[`]" in words):
                continue
            if 3 < len(txt) < 70 and not any(PRICE_RE.match(w) for w in words):
                section = txt
            continue

        # rating for this row (left of the first reference)
        first_ref_x = min(x for x, _w in refs)
        rating = None
        for x, w in row:
            if x < first_ref_x:
                m = RATING_RE.match(w)
                if m:
                    rating = float(m.group(1))

        # 3. Pair each reference with what sits in its price cell.
        #    That cell may hold a number, a dash, or 'On Request'. A dash and
        #    'On Request' are real catalog facts ("this part exists but is not
        #    priced in this list") and must be recorded, not dropped -- otherwise
        #    the engine cannot tell "no such part" from "part exists, no price".
        for i, (x, ref) in enumerate(refs):
            next_ref_x = refs[i + 1][0] if i + 1 < len(refs) else 1e9
            mrp, unpriced = None, None
            for xx, ww in row:
                if not (x < xx < next_ref_x):
                    continue
                # Only a *legacy numeric reference* may be mistaken for a price.
                # Do not skip everything that merely lands on a reference-column
                # x: pages stack several tables, so one table's MRP column sits
                # at the same x as another's Reference column, and skipping on x
                # alone silently dropped LV431563 / LV431564 (both real parts).
                if LEGACY_REF_RE.match(ww) and in_ref_col(xx):
                    continue
                if PRICE_RE.match(ww):
                    v = float(ww.replace(",", ""))
                    if MIN_PRICE <= v <= MAX_PRICE:
                        mrp = v
                        break
                if ww == "-":
                    unpriced = "not priced in this list (dash)"
                    break
                if ww == "On":
                    unpriced = "On Request"
                    break
            if mrp is None and unpriced is None:
                continue

            # Only the text left of the FIRST reference is this row's own label;
            # anything further right is the previous column's spillover.
            desc = " ".join(w for xx, w in row
                            if xx < first_ref_x and not RATING_RE.match(w)).strip()
            lab = label_for(_rowy, x)
            full_desc = (section + (" | " + desc if desc else "")).strip()
            rec = {
                "model": ref,
                "mrp": mrp,
                "rating_a": rating,
                "icu_ka": icu,
                # Poles come from the column header ('Four Pole Reference'), or
                # from the row label when the split is by pole instead
                # ('Spreaders (Set of 4) 4P').
                "poles": label_poles(lab) or PL.normalize_poles(full_desc),
                "curve": None,
                "trip_type": trip,
                "trip_setting": setting,
                # For an accessory this is the whole ballgame: which MCCB frames
                # the part fits, taken from its column header.
                "frame": label_frames(lab),
                "col_label": lab,
                "description": full_desc,
                "family": header,
                "source_page": pno,
                "notes": unpriced or "",
            }
            # The reference itself is a more reliable spec source than the table
            # geometry -- prefer it, fall back to the table.
            for k, v in PL.decode_ref(ref).items():
                if v is not None:
                    rec[k] = v
            out.append(rec)
    return out, {"trip": trip, "setting": setting, "family": header}


# --------------------------------------------------------------------------
# Adder rules ("replace 6S by 6A ... Add Rs 13930")
# --------------------------------------------------------------------------
ADDER_RE = re.compile(
    r"replace\s+(?P<base>[0-9][A-Z])\s+by\s+(?P<target>[0-9][A-Z])",
    re.I)
AMOUNT_RE = re.compile(r"[`₹]\s*([\d,]+)")


def extract_adders(doc):
    """Parse the ENW trip-unit arithmetic. Without these no ACB is priceable."""
    out = []
    seen = set()
    for pno in range(doc.page_count):
        text = doc[pno].get_text()
        if "replace" not in text.lower():
            continue
        # Each rule is a block: an "Add"/"Reduce" word, an amount, and one or
        # more "replace X by Y" examples.
        blocks = re.split(r"(?=\b(?:Add|Reduce)\b)", text)
        for blk in blocks:
            mrep = ADDER_RE.search(blk)
            mamt = AMOUNT_RE.search(blk)
            if not (mrep and mamt):
                continue
            op = "REDUCE" if re.match(r"\s*Reduce\b", blk) else "ADD"
            base = mrep.group("base").upper()
            target = mrep.group("target").upper()
            amount = float(mamt.group(1).replace(",", ""))
            key = ("EasyPact NW", base, target)
            if key in seen:
                continue
            seen.add(key)
            out.append({
                "family": "EasyPact NW",
                "base_suffix": base,
                "target_suffix": target,
                "operation": op,
                "amount": amount,
                "source_page": pno + 1,
                "notes": f"trip-unit variant: replace {base} by {target}",
            })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("out_dir")
    ap.add_argument("--effective-date", default="2026-06-10")
    ap.add_argument("--verify", help="JSON list of models that must resolve")
    args = ap.parse_args()

    doc = fitz.open(args.pdf)
    print(f"Reading {os.path.basename(args.pdf)} ({doc.page_count} pages)...")

    rows, pages_hit = [], 0
    carried = {}
    for pno in range(doc.page_count):
        got, carried = extract_page(doc[pno], pno + 1, carried)
        if got:
            pages_hit += 1
            rows.extend(got)

    # Deduplicate: the bundle reprints its tables in index sections at the back.
    # A priced sighting always beats an unpriced one for the same part.
    best = {}
    for r in rows:
        key = PL.norm_model(r["model"])
        cur = best.get(key)
        if cur is None or (cur["mrp"] is None and r["mrp"] is not None):
            best[key] = r
    catalog = list(best.values())

    for r in catalog:
        r["model_norm"] = PL.norm_model(r["model"])
        r["brand"] = "SCHNEIDER"
        r["uom"] = "Rs/no"
        r["effective_date"] = args.effective_date
        r["source_pdf"] = os.path.basename(args.pdf)
        r["pole_variant"] = f"{r['poles']}P" if r.get("poles") else ""
        r.setdefault("operation", None)
        r.setdefault("trip_unit", None)
        r.setdefault("trip_setting", None)
        if not r.get("frame"):
            r["frame"] = PL.frame_band(r.get("rating_a"))

    adders = extract_adders(doc)

    os.makedirs(args.out_dir, exist_ok=True)
    cpath = os.path.join(args.out_dir, "catalog.json")
    apath = os.path.join(args.out_dir, "adders.json")
    with open(cpath, "w", encoding="utf-8") as f:
        json.dump({"brand": "SCHNEIDER",
                   "effective_date": args.effective_date,
                   "source_pdf": os.path.basename(args.pdf),
                   "rows": catalog}, f, indent=1)
    with open(apath, "w", encoding="utf-8") as f:
        json.dump({"effective_date": args.effective_date, "rows": adders},
                  f, indent=1)

    priced = sum(1 for r in catalog if r["mrp"])
    print(f"  pages with a price table : {pages_hit}/{doc.page_count}")
    print(f"  catalog rows             : {len(catalog)} ({priced} priced, "
          f"{len(catalog) - priced} 'On Request')")
    print(f"  adder rules              : {len(adders)}")
    for a in adders:
        print(f"      {a['base_suffix']} -> {a['target_suffix']}: "
              f"{a['operation']} Rs {a['amount']:,.0f}  (p{a['source_page']})")
    print(f"  wrote {cpath}")
    print(f"  wrote {apath}")

    if args.verify:
        return verify(catalog, args.verify, args.pdf)
    return 0


def verify(catalog, models_path, pdf_path):
    """Gate 1 -- an EXTRACTION gate, not a coverage gate.

    The bar cannot be "every model the sheet uses gets a price", because this
    price list simply does not price everything the panels use (the whole ComPact
    NSX MCCB range is printed 'On Request'; MasterPact MTZ, TeSys LC1E/CAE and the
    ENW 'H' breaking variant are not in the document at all).

    So each model is classified honestly:
      PRICED         resolved, with an MRP
      UNPRICED       in the list, but the price cell says 'On Request' or '-'
      NOT_IN_LIST    the reference does not occur anywhere in the PDF text
      EXTRACTION BUG the reference IS in the PDF text but we failed to find it
                     <-- the only outcome that is a defect. Bar: zero.
    """
    with open(models_path, encoding="utf-8") as f:
        want = json.load(f)

    index = defaultdict(list)
    for r in catalog:
        index[r["model_norm"]].append(r)

    doc = fitz.open(pdf_path)
    tokens = set()
    for i in range(doc.page_count):
        for _x0, _y0, _x1, _y1, w, *_ in doc[i].get_text("words"):
            tokens.add(PL.norm_model(w))
    tokens.discard("")

    buckets = defaultdict(list)
    for m in want:
        sm, smrp = m["model"], m.get("mrp")
        rows, method = PL.match_model(sm, index)
        if rows is None:
            # ENW refs name a trip unit that is not tabulated; the list prices the
            # base ...S variant and publishes the delta as an adder.
            base, _trip = PL.enw_base_ref(sm)
            if base and PL.norm_model(base) in index:
                rows, method = index[PL.norm_model(base)], "composed"

        if rows:
            r = next((x for x in rows if x["mrp"] is not None), rows[0])
            bucket = "PRICED" if r["mrp"] is not None else "UNPRICED"
            buckets[bucket].append((sm, smrp, r["mrp"], r["source_page"],
                                    method, r.get("notes", "")))
            continue

        # A bare reference that prefixes several real ones (A9N1P06C ->
        # A9N1P06CGN @535 and A9N1P06CIN @601) is not an extraction failure --
        # both products exist and are priced. It is genuinely ambiguous on the
        # string alone, and the engine resolves it from the stated kA instead.
        cand = sorted(k for k in index if k.startswith(PL.norm_model(sm)))
        if len(cand) > 1:
            alts = "; ".join(
                f"{k}={index[k][0]['mrp']:,.0f}@{index[k][0]['icu_ka'] or '?'}kA"
                for k in cand if index[k][0]["mrp"])
            buckets["AMBIGUOUS"].append((sm, smrp, None, None, None, alts))
        elif PL.norm_model(sm) in tokens:
            buckets["EXTRACTION BUG"].append((sm, smrp, None, None, None, ""))
        else:
            buckets["NOT_IN_LIST"].append((sm, smrp, None, None, None, ""))

    print("\n=== GATE 1: extraction quality vs the reference sheet's 48 models ===")

    print(f"\n  PRICED ({len(buckets['PRICED'])})  "
          "-- resolved to a live price in this list")
    for sm, smrp, pmrp, pg, method, _n in sorted(buckets["PRICED"]):
        drift = ""
        if smrp and pmrp:
            if abs(smrp - pmrp) <= 0.5:
                drift = "  == sheet"
            else:
                drift = (f"  sheet={smrp:>10,.0f}  pdf={pmrp:>10,.0f}  "
                         f"{(pmrp / smrp - 1) * 100:+5.1f}%")
        print(f"    {sm:<17} p{str(pg):<4} {method:<9} {pmrp:>10,.0f}{drift}")

    print(f"\n  UNPRICED IN LIST ({len(buckets['UNPRICED'])})  "
          "-- part is listed, but the price cell says 'On Request' / '-'")
    for sm, smrp, _p, pg, _m, note in sorted(buckets["UNPRICED"]):
        print(f"    {sm:<17} p{str(pg):<4} {note or 'unpriced':<28} "
              f"(sheet had {smrp:,.0f})" if smrp else f"    {sm:<17} p{pg}")

    print(f"\n  AMBIGUOUS ({len(buckets['AMBIGUOUS'])})  "
          "-- bare reference matches >1 real product; resolved by spec, not string")
    for sm, smrp, _p, _pg, _m, alts in sorted(buckets["AMBIGUOUS"]):
        print(f"    {sm:<17} sheet had {smrp:>8,.0f}   ->  {alts}")

    print(f"\n  NOT IN THIS PRICE LIST ({len(buckets['NOT_IN_LIST'])})  "
          "-- reference does not appear anywhere in the 518 pages")
    for sm, smrp, *_ in sorted(buckets["NOT_IN_LIST"]):
        print(f"    {sm:<17} sheet had {smrp:,.0f}" if smrp else f"    {sm}")

    bugs = buckets["EXTRACTION BUG"]
    if bugs:
        print(f"\n  *** EXTRACTION BUGS ({len(bugs)}) *** "
              "-- in the PDF text but we failed to extract them")
        for sm, smrp, *_ in sorted(bugs):
            print(f"    {sm:<17} sheet had {smrp}")

    n = len(want)
    print(f"\n  {len(buckets['PRICED'])}/{n} priced, "
          f"{len(buckets['AMBIGUOUS'])} ambiguous (spec resolves), "
          f"{len(buckets['UNPRICED'])} unpriced-in-list, "
          f"{len(buckets['NOT_IN_LIST'])} not-in-list, "
          f"{len(bugs)} extraction bugs")
    ok = not bugs
    print("  GATE 1:", "PASS (zero extraction bugs)" if ok
          else f"FAIL ({len(bugs)} extraction bugs)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
