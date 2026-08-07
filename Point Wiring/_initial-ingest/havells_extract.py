"""Extract the Havells Standard Wire price list by coordinates.

    python havells_extract.py "<havells.pdf>" [--page 1] [--raw]

Deterministic: this list has a clean text layer, so nothing is transcribed by
hand. Requires PyMuPDF (fitz).

Four traps, each of which silently corrupted the read once:

1. **The colour slot is printed TWO ways.** The Home Shield, higher-size and
   FR-LSH tables use U+2026; the FR 180 m table uses three ASCII full stops.
   Left unfolded, one wire becomes two parts. `pwlib.norm_code` folds both.

2. **The FR 4.0 sq.mm row is SPLIT across two y-lines.** Its size, code and
   packing sit at y 490 and its price sits ALONE at y 495. Any y-clusterer
   drops the price. Every price-only line is merged into the row above.

3. **The rupee glyph extracts as a plain backtick** (U+0060), so every price
   arrives as "` 1350.00".

4. **The higher-size table is two side-by-side 3-column blocks on one visual
   line**, and the right block's header reads "Sq. mm" with a capital S. A line
   there holds TWO products and is split on the second size token.

And one that is not a trap but a rule: **never use `pdfplumber.find_tables()`
on this PDF** -- it detects all four tables with the right row and column counts
but drops the first column entirely, so every row comes back with no size.
"""
import os
import re
import sys

try:
    import fitz
except ImportError:
    print("ERROR: PyMuPDF (fitz) is required. pip install pymupdf")
    raise SystemExit(1)

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "point-wiring-price-ingest", "scripts"))
import pwlib as PW  # noqa: E402

# The four printed table titles, in page order, with the family and coil each
# implies. The coil length is CROSS-CHECKED against the header line's own
# "per NN m" rather than trusted from here.
TABLES = [
    ("STANDARD HTR FR HOME SHIELD PVC CABLES", "HTR_FR_HOME_SHIELD", 90.0,
     "Standard HTR FR Home Shield PVC Cables"),
    ("STANDARD FR PVC CABLES", "FR", 180.0, "Standard FR PVC Cables"),
    ("1100 VOLT CABLE (HIGHER SIZE)", "FR", 1000.0,
     "Single Core FR PVC Insulated 1100 Volt Cable (Higher Size)"),
    ("STANDARD FR LSH PVC CABLES", "FR_LSH", 180.0,
     "Standard FR LSH PVC Cables"),
]

_CODE = re.compile(r"WSFF\S+")
_SIZE = re.compile(r"^(\d+(?:\.\d+)?)$")
_PRICE = re.compile(r"^\d+(?:\.\d+)?$")
_PER_M = re.compile(r"PER\s+(\d+)\s*M\b")
_YTOL = 5.0
# The higher-size table's right-hand block starts here; the left block's price
# ends well before it. Used only to split a two-product line.
_RIGHT_X = 300.0


def lines_of(page, ytol=_YTOL):
    """Cluster words into lines on y, each sorted by x."""
    buckets = {}
    for w in page.get_text("words"):
        buckets.setdefault(round(w[1] / ytol), []).append(w)
    out = []
    for k in sorted(buckets):
        toks = sorted(buckets[k], key=lambda w: w[0])
        out.append({"y": min(t[1] for t in toks),
                    "tokens": [(t[0], t[4]) for t in toks],
                    "text": " ".join(t[4] for t in toks)})
    return out


def _merge_split_prices(lines):
    """Fold a price-only line into the row above it. TRAP 2.

    The FR 4.0 sq.mm row prints as
        y 490  '4.0 sq. mm WSFFDN...L14X07 2 N'
        y 495  '` 20300.00'
    so the price is a line of its own. Without this the row loses its rate and
    an entire wire size prices at nothing.
    """
    out = []
    for ln in lines:
        stripped = [t for _x, t in ln["tokens"] if t not in ("`",)]
        only_price = (stripped and all(_PRICE.match(t) for t in stripped)
                      and len(stripped) <= 2)
        if only_price and out and _CODE.search(out[-1]["text"]):
            # Re-sort by x after merging: the stray price belongs in the price
            # column, which sits LEFT of the packing column it was appended
            # after. Without the re-sort the 4.0 sq.mm row reads its packing
            # count of 2 as the price and Rs 20,300 as the packing.
            merged = sorted(out[-1]["tokens"] + ln["tokens"], key=lambda p: p[0])
            out[-1]["tokens"] = merged
            out[-1]["text"] = " ".join(t for _x, t in merged)
            out[-1]["merged_price"] = True
            continue
        out.append(dict(ln))
    return out


def _roles(tokens):
    """Label each numeric token by the word the PAGE puts next to it.

    The three numeric columns are told apart by their own labels, never by
    position: a SIZE is followed by "sq. mm", a PACK is followed by "N", and a
    PRICE is preceded by the backtick that is Havells' rupee glyph.

    Position is not usable here. `288710.00` and `120` are both bare numbers on
    one line of the higher-size table, and reading them by order put the
    left-hand block's price into the right-hand block's size.
    """
    out = []
    for i, (x, t) in enumerate(tokens):
        tt = t.strip()
        if not _SIZE.match(tt):
            continue
        nxt = tokens[i + 1][1].strip().upper() if i + 1 < len(tokens) else ""
        prv = tokens[i - 1][1].strip() if i > 0 else ""
        if nxt.startswith("SQ"):
            out.append((x, float(tt), "size"))
        elif nxt == "N":
            out.append((x, float(tt), "pack"))
        elif prv == "`":
            out.append((x, float(tt), "price"))
        else:
            out.append((x, float(tt), "?"))
    return out


def _parse_group(tokens):
    """One (size, code, price, pack) group out of an ordered token run."""
    codes = [(x, t.strip()) for x, t in tokens if _CODE.match(t.strip())]
    if not codes:
        return None
    roles = _roles(tokens)

    def first(kind):
        vals = [v for _x, v, k in roles if k == kind]
        return vals[0] if vals else None

    size, price, pack = first("size"), first("price"), first("pack")
    # The higher-size table prints no packing column, so a lone unlabelled
    # number to the right of the code is the price.
    if price is None:
        code_x = codes[0][0]
        spare = [v for x, v, k in roles if k == "?" and x > code_x]
        price = spare[0] if spare else None
    return {"size_mm2": size, "product_code": codes[0][1], "rate": price,
            "pack_qty": int(pack) if pack is not None else None}


def rows_on(page, pageno):
    """Every wire row on a page, tagged with its table's family and coil."""
    lines = _merge_split_prices(lines_of(page))
    rows = []
    family, coil, fam_label = None, None, None

    for ln in lines:
        up = PW.norm_text(ln["text"])
        for needle, fam, cl, label in TABLES:
            if needle in up:
                family, coil, fam_label = fam, cl, label
                break
        # The header line states the coil length. Trust the page over TABLES.
        m = _PER_M.search(up)
        if m and family:
            printed = float(m.group(1))
            if coil and printed != coil:
                print(f"  NOTE p{pageno}: header says per {printed:.0f} m for "
                      f"{fam_label}, table map said {coil:.0f} -- using the page")
            coil = printed
        if not _CODE.search(ln["text"]):
            continue
        if family is None:
            print(f"  WARN p{pageno}: a wire row before any table title: "
                  f"{ln['text'][:60]}")
            continue

        # TRAP 4: a higher-size line carries TWO products, one per block.
        codes = [(x, t) for x, t in ln["tokens"] if _CODE.match(t.strip())]
        if len(codes) > 1:
            # Cut before each block's own SIZE token -- identified by the
            # "sq. mm" that follows it, never by being the next bare number.
            size_xs = [x for x, _v, k in _roles(ln["tokens"]) if k == "size"]
            cuts = [x for x in size_xs if x > codes[0][0]]
            bounds = [0.0] + cuts + [1e9]
            groups = [[(x, t) for x, t in ln["tokens"]
                       if bounds[i] <= x < bounds[i + 1]]
                      for i in range(len(bounds) - 1)]
            groups = [g for g in groups if any(_CODE.match(t.strip())
                                               for _x, t in g)]
        else:
            groups = [ln["tokens"]]

        for g in groups:
            parsed = _parse_group(g)
            if not parsed or parsed["rate"] is None:
                print(f"  WARN p{pageno}: no price parsed from "
                      f"{' '.join(t for _x, t in g)[:70]}")
                continue
            parsed.update({"wire_family": family, "coil_length_m": coil,
                           "product_family": fam_label, "source_page": pageno,
                           "split_row": bool(ln.get("merged_price"))})
            rows.append(parsed)
    return rows


def extract(pdf):
    doc = fitz.open(pdf)
    out = []
    for i in range(len(doc)):
        out.extend(rows_on(doc[i], i + 1))
    return out


def main(pdf, only_page=None, raw=False):
    doc = fitz.open(pdf)
    if raw:
        pages = [only_page] if only_page else range(1, len(doc) + 1)
        for p in pages:
            print(f"===== page {p} =====")
            for ln in _merge_split_prices(lines_of(doc[p - 1])):
                print(f"{ln['y']:7.1f} {ln['text']}")
        return 0

    rows = extract(pdf)
    bad = 0
    for r in rows:
        dec = PW.parse_wire_code(r["product_code"])
        flag = ""
        if dec is None:
            flag = "  <-- CODE DOES NOT DECODE"
            bad += 1
        else:
            probs = []
            if PW.norm_num(dec["size_mm2"]) != PW.norm_num(r["size_mm2"]):
                probs.append(f"size {dec['size_mm2']}!={r['size_mm2']}")
            if dec["wire_family"] != r["wire_family"]:
                probs.append(f"family {dec['wire_family']}!={r['wire_family']}")
            if dec["coil_length_m"] != r["coil_length_m"]:
                probs.append(
                    f"coil {dec['coil_length_m']}!={r['coil_length_m']}")
            if probs:
                flag = "  <-- " + ", ".join(probs)
                bad += 1
        rpm = PW.rate_per_metre(r["rate"], "per_coil", r["coil_length_m"])
        print(f"p{r['source_page']} {r['wire_family']:20s} "
              f"{r['size_mm2']:>6} sq.mm  {r['product_code']:18s} "
              f"{r['rate']:>13,.2f} /{r['coil_length_m']:.0f}m "
              f"= {rpm:>10,.4f}/m  pack {r['pack_qty']}"
              f"{'  [split row]' if r['split_row'] else ''}{flag}")
    print(f"\n{len(rows)} rows, {bad} failing the code cross-check")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    pg = None
    if "--page" in args:
        pg = int(args[args.index("--page") + 1])
    raise SystemExit(main(args[0], only_page=pg, raw="--raw" in args))
