"""Extract the Legrand Myrius price list by coordinates.

    python legrand_extract.py "<legrand.pdf>" [--page 6] [--raw] [--banners]

The text layer is real and dense but its READING ORDER IS SCRAMBLED:
`get_text("text")` emits body rows, then every running header, then a trailing
pile of bare catalogue numbers. So the page is rebuilt from word coordinates.
Requires PyMuPDF (fitz).

Five traps, in the order they bite:

1. **Split x BEFORE clustering y.** The two columns have INDEPENDENT baselines --
   a left row at y 600 and a right row at y 597 are different products, and
   their wrapped lines interleave. Clustering y first fuses them.

2. **The product photos carry catalogue numbers that look exactly like price
   rows.** They sit at x约51 (left) and x约317 (right), well outside the table.
   Dropping x0 < 95 / < 360 removes them; without it the page yields dozens of
   phantom parts with no price.

3. **MERGE THE WRAPPED LINES OR LOSE THE IDENTITY.** This is the important one.
   `6792 13` and `6792 14` print an IDENTICAL first line -- "20A - Switch - DP -
   1 Way -" -- and are told apart only by their continuation ("2 Module" vs
   "with Indicator - 2 Module"). They are Rs 784 and Rs 838. Unmerged they are
   one indistinguishable product, and the module size is lost as well, because
   the module count has no column of its own.

4. **The catalogue number prints with a space (`6792 00`) except once.** Page 6
   has `679598` unspaced. Both forms must be accepted and normalized.

5. **A code number does NOT tell you what the item is.** The 6793 series holds
   cover plates AND touch switches AND remote units; 6797 and 6798 mix cover
   plates with USB chargers and telephone sockets. Classification comes from the
   printed description and the section banner above the row -- never the prefix.
   (The opposite of Braco's lug list, where the prefix IS the authority.)

`pdfplumber.find_tables()` reports 5-19 "tables" per page here, fragmenting on
the decorative rules. Not usable.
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

# Page geometry, measured off all 8 folios and stable across them.
MID_X = 297.6
DATA_X = {"L": 101.45, "R": 367.61}     # where a catalogue number starts
NOISE_X = {"L": 95.0, "R": 360.0}       # below this is a photo caption
PRICE_X1 = {"L": 257.4, "R": 521.4}     # MRP is right-aligned to here
PACK_X0 = {"L": 261.2, "R": 527.36}     # pack column starts here
BANNER_X = {"L": 96.2, "R": 362.3}      # section headings sit ~5pt left
X_TOL = 3.5
Y_TOL = 3.0
FOOT_Y = 762.0                          # below this is footnotes / folio

_CAT_A = re.compile(r"^6[0-9]{3}$")
_CAT_B = re.compile(r"^[0-9]{2}$")
_CAT_JOINED = re.compile(r"^6[0-9]{5}$")
_NUM = re.compile(r"^[0-9][0-9,]*$")
_PACK = re.compile(r"^[0-9]+(?:/[0-9]+)*$")


def _halves(page):
    """Split the page's words into the two table columns FIRST. TRAP 1 and 2."""
    out = {"L": [], "R": []}
    for w in page.get_text("words"):
        x0, y0, _x1, _y1, txt = w[0], w[1], w[2], w[3], w[4]
        if y0 > FOOT_Y:
            continue
        side = "L" if x0 < MID_X else "R"
        if x0 < NOISE_X[side]:
            continue                                  # TRAP 2: photo caption
        out[side].append((x0, y0, w[2], txt))
    return out


def _lines(words, ytol=Y_TOL):
    buckets = {}
    for w in words:
        buckets.setdefault(round(w[1] / ytol), []).append(w)
    out = []
    for k in sorted(buckets):
        toks = sorted(buckets[k], key=lambda w: w[0])
        out.append({"y": min(t[1] for t in toks), "tokens": toks,
                    "text": " ".join(t[3] for t in toks)})
    return out


def _cat_at_data_x(line, side):
    """The catalogue number if this line STARTS with one at the data x."""
    toks = line["tokens"]
    if not toks:
        return None
    x0, txt = toks[0][0], toks[0][3].strip()
    if abs(x0 - DATA_X[side]) > X_TOL:
        return None
    if _CAT_JOINED.match(txt):
        return txt                                    # TRAP 4: 679598
    if _CAT_A.match(txt) and len(toks) > 1 and _CAT_B.match(toks[1][3].strip()):
        return txt + toks[1][3].strip()
    return None


def _mrp_of(line, side):
    """The right-aligned MRP and its token index, if this line carries one."""
    for i, (_x0, _y, x1, txt) in enumerate(line["tokens"]):
        t = txt.strip().replace(",", "")
        if _NUM.match(t) and abs(x1 - PRICE_X1[side]) <= 6.0:
            return float(t), i
    return None, None


def _pack_of(line, side):
    for x0, _y, _x1, txt in line["tokens"]:
        t = txt.strip()
        if x0 >= PACK_X0[side] - X_TOL and _PACK.match(t):
            return t
    return None


def _desc_tokens(line, side, skip, stop=None):
    """Description text: the tokens between the code and the MRP.

    Bounded by the MRP's own token INDEX, not by an x threshold. A blanket
    threshold clipped the description's last word -- the wrapped "1 Module"
    became "Module" and "100 Watts" became "100" -- which silently destroyed
    both the module size and the fan-regulator wattage.
    """
    out = []
    for i, (x0, _y, _x1, txt) in enumerate(line["tokens"]):
        if i < skip:
            continue
        if stop is not None and i >= stop:
            break
        if x0 >= PACK_X0[side] - X_TOL:
            continue
        out.append(txt)
    return out


def records_on(page, pageno):
    """Every priced Legrand row on one page, with its banner and description."""
    recs = []
    for side in ("L", "R"):
        lines = _lines(_halves(page)[side])
        banner = None
        cur = None
        for ln in lines:
            cat = _cat_at_data_x(ln, side)
            mrp, mrp_i = _mrp_of(ln, side)
            x0 = ln["tokens"][0][0] if ln["tokens"] else 1e9

            if cat and mrp is not None:
                # --- a DATA ROW: close the previous record, open this one
                if cur:
                    recs.append(cur)
                skip = 1 if _CAT_JOINED.match(ln["tokens"][0][3].strip()) else 2
                cur = {
                    "product_code": (cat if _CAT_JOINED.match(cat)
                                     else f"{cat[:4]} {cat[4:]}"),
                    "code_printed_unspaced": bool(
                        _CAT_JOINED.match(ln["tokens"][0][3].strip())),
                    "mrp": mrp,
                    "pack": _pack_of(ln, side),
                    "desc_parts": _desc_tokens(ln, side, skip, stop=mrp_i),
                    "banner": banner,
                    "source_page": pageno,
                    "side": side,
                    "y": ln["y"],
                }
                continue

            # --- a BANNER. Pure geometry: a section heading starts at x约96.2
            #     and a wrapped description never starts left of x约139, so the
            #     two are ~40pt apart and cannot be confused. An earlier
            #     word-based test misfired on every banner ending "230V AC"
            #     and swallowed them into the row above.
            if abs(x0 - BANNER_X[side]) <= X_TOL:
                if cur:
                    recs.append(cur)
                    cur = None
                banner = ln["text"].strip()
                continue

            if cur is None or mrp is not None:
                continue

            # --- a CONTINUATION line. TRAP 3: this is where the identity and
            #     the module size live for a wrapped description.
            cur["desc_parts"].extend(_desc_tokens(ln, side, 0))

        if cur:
            recs.append(cur)

    for r in recs:
        r["description"] = re.sub(r"\s+", " ", " ".join(r["desc_parts"])).strip()
        del r["desc_parts"]
    return recs


_DESC_HINT = re.compile(
    r"\bMODULE|WAY\b|WITH\b|INDICATOR|SHUTTER|WATTS?\b|AC\b|MM\b|TYPE\b",
    re.I)


def _looks_like_description(text):
    """Is this wrapped description text rather than a new section banner?

    A banner names a product family ("Switches 6A - 230V AC"); a continuation
    finishes a sentence ("Module", "with Indicator - 2 Module"). Both can start
    at the banner x, so the words decide.
    """
    return bool(_DESC_HINT.search(text))


def extract(pdf):
    doc = fitz.open(pdf)
    out = []
    for i in range(len(doc)):
        out.extend(records_on(doc[i], i + 1))
    return out


def main(pdf, only_page=None, raw=False, banners=False):
    doc = fitz.open(pdf)
    if raw:
        pages = [only_page] if only_page else range(1, len(doc) + 1)
        for p in pages:
            for side in ("L", "R"):
                print(f"===== page {p} side {side} =====")
                for ln in _lines(_halves(doc[p - 1])[side]):
                    x0 = ln["tokens"][0][0]
                    print(f"{ln['y']:7.1f} x{x0:7.2f} {ln['text']}")
        return 0

    recs = extract(pdf)
    if only_page:
        recs = [r for r in recs if r["source_page"] == only_page]
    if banners:
        seen = []
        for r in recs:
            if r["banner"] not in seen:
                seen.append(r["banner"])
                print(f"p{r['source_page']} {r['banner']}")
        return 0

    for r in recs:
        ms, lo, hi = PW.parse_module_size(r["description"])
        print(f"p{r['source_page']}{r['side']} {r['product_code']:8s} "
              f"{r['mrp']:>8,.0f}  {str(ms or '-'):8s} "
              f"pack {str(r['pack'] or '-'):10s} "
              f"| {r['description'][:58]:58s} | {(r['banner'] or '-')[:32]}")
    codes = [PW.norm_code(r["product_code"]) for r in recs]
    print(f"\n{len(recs)} priced rows, {len(set(codes))} distinct codes")
    dups = [c for c in set(codes) if codes.count(c) > 1]
    if dups:
        print(f"  DUPLICATE codes: {sorted(dups)}")
    nomod = [r["product_code"] for r in recs
             if PW.parse_module_size(r["description"])[0] is None]
    print(f"  {len(nomod)} rows print no module size")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    pg = int(args[args.index("--page") + 1]) if "--page" in args else None
    raise SystemExit(main(args[0], only_page=pg, raw="--raw" in args,
                          banners="--banners" in args))
