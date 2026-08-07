"""Reading aids for a price-list PDF on the generic (vision) ingest path.

    python pdf_pages.py "<pdf>" --plan [--batch 15]
    python pdf_pages.py "<pdf>" --wef
    python pdf_pages.py "<pdf>" --rasterize "5-24" "<out_dir>" [--dpi 200]

This does NOT extract prices. Claude reads the PDF visually and writes the
catalog.json payload; these three modes just make that reading tractable:

  --plan       page count + a batch plan (<=N pages each) so each Read call stays
               within the tool's page limit. Prints the exact page ranges.
  --wef        text-scan for the price list's own 'W.E.F.' / 'with effect from'
               effective date, printed as YYYY-MM-DD. A convenience only -- Claude
               still confirms the date visually. Prints nothing confident if the
               list has no printed date (then ASK the user; never invent one).
  --rasterize  render a page range to PNGs in <out_dir> so a SCANNED (image-only)
               PDF can be read by vision. Writes only into <out_dir> (a scratch
               dir), never near the master.

Read-only against the source PDF. Requires PyMuPDF (fitz).
"""
import os
import re
import sys

import fitz  # PyMuPDF


# --------------------------------------------------------------------------
# --plan
# --------------------------------------------------------------------------
def plan(pdf, batch=15):
    doc = fitz.open(pdf)
    n = doc.page_count
    # Flag pages that carry almost no extractable text -- a hint the list (or a
    # stretch of it) is scanned and will need --rasterize + vision OCR.
    scanned = 0
    sample = min(n, 40)
    for i in range(sample):
        if len(doc.load_page(i).get_text("text").strip()) < 20:
            scanned += 1
    doc.close()

    print(f"pages: {n}")
    print(f"batch plan (<= {batch} pages/read):")
    ranges = []
    start = 1
    while start <= n:
        end = min(start + batch - 1, n)
        ranges.append(f"{start}-{end}" if end > start else f"{start}")
        start = end + 1
    for r in ranges:
        print(f"  {r}")
    print(f"total batches: {len(ranges)}")
    frac = scanned / sample if sample else 0
    if frac > 0.5:
        print(f"WARNING: {scanned}/{sample} sampled pages have almost no text -- "
              f"this looks SCANNED. Use --rasterize and read the PNGs by vision.")
    return 0


# --------------------------------------------------------------------------
# --wef
# --------------------------------------------------------------------------
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun",
     "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

# 'W.E.F. 10-06-2026', 'w.e.f. 16th March 2026', 'with effect from 01.04.2026',
# 'W.E.F 01st Dec 2025', 'effective 10.02.2026'
_WEF_ANCHOR = re.compile(
    r"(?:w\.?\s*e\.?\s*f\.?|with\s+effect\s+from|effective(?:\s+from)?|w\.e\.f)",
    re.I)
_DMY_NUM = re.compile(r"(\d{1,2})\s*[./-]\s*(\d{1,2})\s*[./-]\s*(20\d\d)")
_DMY_TXT = re.compile(
    r"(\d{1,2})\s*(?:st|nd|rd|th)?\s*[-\s]?"
    r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*,?\s*(20\d\d)",
    re.I)


def _iso(d, m, y):
    try:
        d, m, y = int(d), int(m), int(y)
        if 1 <= d <= 31 and 1 <= m <= 12:
            return f"{y:04d}-{m:02d}-{d:02d}"
    except (TypeError, ValueError):
        pass
    return None


def _dates_near_anchor(text):
    out = []
    for a in _WEF_ANCHOR.finditer(text):
        window = text[a.start():a.start() + 60]
        m = _DMY_NUM.search(window)
        if m:
            iso = _iso(m.group(1), m.group(2), m.group(3))
            if iso:
                out.append(iso)
        m = _DMY_TXT.search(window)
        if m:
            iso = _iso(m.group(1), _MONTHS[m.group(2)[:3].lower()], m.group(3))
            if iso:
                out.append(iso)
    return out


def wef(pdf, scan_pages=6):
    doc = fitz.open(pdf)
    hits = []
    for i in range(min(doc.page_count, scan_pages)):
        txt = doc.load_page(i).get_text("text")
        for iso in _dates_near_anchor(txt):
            hits.append((i + 1, iso))
    doc.close()

    if not hits:
        print("effective_date: NONE FOUND near a W.E.F./effective anchor in the "
              "first pages.")
        print("  -> read it off the cover visually; if the list truly prints no "
              "date, ASK the user. Never invent one.")
        return 0
    # Most common candidate wins; report all so a human can sanity-check.
    from collections import Counter
    top = Counter(d for _p, d in hits).most_common(1)[0][0]
    print(f"effective_date (best guess): {top}")
    seen = set()
    for p, d in hits:
        if (p, d) not in seen:
            seen.add((p, d))
            print(f"  p{p}: {d}")
    print("  -> confirm this against the PDF cover before using it.")
    return 0


# --------------------------------------------------------------------------
# --rasterize
# --------------------------------------------------------------------------
def _parse_range(spec, n):
    spec = spec.strip()
    if "-" in spec:
        a, b = spec.split("-", 1)
        lo, hi = int(a), int(b)
    else:
        lo = hi = int(spec)
    lo = max(1, lo)
    hi = min(n, hi)
    return range(lo, hi + 1)


def rasterize(pdf, spec, out_dir, dpi=200):
    doc = fitz.open(pdf)
    os.makedirs(out_dir, exist_ok=True)
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)
    base = os.path.splitext(os.path.basename(pdf))[0]
    written = []
    for pno in _parse_range(spec, doc.page_count):
        pix = doc.load_page(pno - 1).get_pixmap(matrix=mat)
        out = os.path.join(out_dir, f"{base}_p{pno:04d}.png")
        pix.save(out)
        written.append(out)
    doc.close()
    print(f"rasterized {len(written)} page(s) @ {dpi} dpi -> {out_dir}")
    for w in written:
        print(f"  {w}")
    return 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    pdf = argv[0]
    mode = argv[1]
    if not os.path.exists(pdf):
        print(f"ERROR: pdf not found: {pdf}")
        return 1

    if mode == "--plan":
        batch = 15
        if "--batch" in argv:
            batch = int(argv[argv.index("--batch") + 1])
        return plan(pdf, batch)
    if mode == "--wef":
        return wef(pdf)
    if mode == "--rasterize":
        if len(argv) < 4:
            print("usage: pdf_pages.py <pdf> --rasterize \"5-24\" <out_dir> [--dpi 200]")
            return 2
        dpi = 200
        if "--dpi" in argv:
            dpi = int(argv[argv.index("--dpi") + 1])
        return rasterize(pdf, argv[2], argv[3], dpi)

    print(f"unknown mode: {mode}")
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
