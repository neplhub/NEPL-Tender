"""Coordinate extraction for the Polycab PCC pages the first ingest skipped.

The first ingest took pages 2-9 (Al power, Cu power/control, HT 3-core). This
covers the rest: HT 1-core, solar, instrumentation, telephone, RS 485, rubber
and fire survival.

WHY BY COORDINATES. Two of these tables are sparse, and reading their cells
left-to-right silently puts a rate under the wrong heading:

  * The rubber table's `1 Core` row prints four figures that belong to the LAST
    four size columns (16/25/35/50), not the first four -- read positionally,
    776 lands on 1.5 sq.mm instead of 16, a 5x error on every 1-core line.
  * The fire-survival tables print three figures on sizes 1.5-16 because 3.5
    core does not exist below 25 sq.mm. The gap is in the MIDDLE, so the third
    figure is 4-core; read left-to-right it becomes 3.5-core.

Neither is visible in `extract_text()` output -- both look like ordinary short
rows -- so every table here is snapped to its own header's x positions.

Usage:  python polycab_ext_extract.py "<polycab.pdf>" [--page N]
"""
import sys, re
import pdfplumber

# PDF page index (1-based) -> what is on it. The document's own footer numbers
# are one lower ("Page 7 of 18" is PDF page 8); PDF index is used throughout.
PAGES = {8: "HT 1-core", 9: "solar", 10: "instr overall", 11: "instr io",
         12: "rubber", 13: "telephone", 14: "rs485 pvc", 15: "rs485 lszh",
         16: "fs frls", 17: "fs zh sheath", 18: "fs zh insulation",
         19: "fs aluminium"}


def lines(page, tol=3.0):
    """Words grouped into visual lines, each sorted left to right.

    Grouped by PROXIMITY, not by rounding `top` into fixed buckets. Rounding
    splits a row whenever it straddles a bucket edge, and the halves then look
    like two short rows rather than an error: the HT 1-core `800` row prints
    its size at top 206.3 and its twelve rates at 206.2, which round either
    side of the same boundary, and 18 instrumentation rows lost every rate the
    same way. Both survived as plausible-looking partial rows.
    """
    out, cur, anchor = [], [], None
    for w in sorted(page.extract_words(), key=lambda w: (w["top"], w["x0"])):
        if anchor is not None and abs(w["top"] - anchor) > tol:
            out.append(sorted(cur, key=lambda x: x["x0"]))
            cur, anchor = [], None
        cur.append(w)
        if anchor is None:
            anchor = w["top"]
    if cur:
        out.append(sorted(cur, key=lambda x: x["x0"]))
    return out


def num(tok):
    t = tok.replace(",", "")
    return float(t) if re.fullmatch(r"\d+(\.\d+)?", t) else None


def snap(row_words, anchors, tol=22):
    """Map each numeric word to the nearest column anchor x.

    Returns {anchor_index: value}. A word further than `tol` from every anchor
    is dropped rather than guessed -- a rate that cannot be attributed to a
    column is not a rate we can use.
    """
    out = {}
    for w in row_words:
        v = num(w["text"])
        if v is None:
            continue
        best, bd = None, 1e9
        for i, ax in enumerate(anchors):
            d = abs(w["x0"] - ax)
            if d < bd:
                best, bd = i, d
        if bd <= tol:
            out[best] = v
    return out


def header_anchors(row_words, labels):
    """x of the first word of each column heading, in printed order."""
    xs = []
    for lab in labels:
        for w in row_words:
            if w["text"] == lab:
                xs.append(w["x0"])
                break
    return xs


def main():
    pdf_path = sys.argv[1]
    only = None
    if "--page" in sys.argv:
        only = int(sys.argv[sys.argv.index("--page") + 1])
    with pdfplumber.open(pdf_path) as pdf:
        for pn, what in PAGES.items():
            if only and pn != only:
                continue
            print(f"===== PDF page {pn}  ({what}) =====")
            for ln in lines(pdf.pages[pn - 1]):
                txt = " ".join(w["text"] for w in ln)
                print(f"  {[(w['text'], round(w['x0'])) for w in ln]}"
                      if only else f"  {txt[:150]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
