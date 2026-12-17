"""Coordinate extraction of Polycab PCC LP No. 06/2026-27 (dtd 21 Oct 2026).

Covers the LT + HT pages the tender pricer searches (LT_POWER / CONTROL / HT):
  p2 Al armoured, p3 Al unarmoured, p4+p6 Cu armoured power, p5+p6 Cu
  unarmoured power, p4/p5 control (armoured / unarmoured), p7 HT 3-core,
  p8 HT 1-core. PDF page numbers (the footer says one lower).
Skipped: p9 solar, p10+ instrumentation / rubber / JFTC / RS485 -- they still
carry their LOG-0003 (Apr-2026) rows.

Every value is snapped to its column header's x-centre, never read left to
right: the Al tables print 2.5 sq.mm with no 1C/3.5C (gap in the MIDDLE), and
the Cu tables print 4-10 sq.mm with no 1C.

Metadata (insulation, armour_type, sheath) mirrors the Apr-2026 rows so each
new row lands on the same variant key and supersedes it.

Usage:  python gen_polycab_lp06.py "<LP06.pdf>" "<out rates.json>"
"""
import sys, json, re
import pymupdf

EFF = "2026-10-21"
SRC = "pricing/price-lists/Polycab/Polycab_2026-10-21.pdf"
rows = []


def lines(page, y0, y1, tol=3.0):
    ws = [w for w in page.get_text("words") if y0 < w[1] < y1]
    out = {}
    for w in sorted(ws, key=lambda w: (w[1], w[0])):
        k = next((k for k in out if abs(k - w[1]) < tol), w[1])
        out.setdefault(k, []).append(w)
    return [sorted(out[k], key=lambda w: w[0]) for k in sorted(out)]


def num(t):
    t = t.replace(",", "")
    return float(t) if re.fullmatch(r"\d+(\.\d+)?", t) else None


def xc(w):
    return (w[0] + w[2]) / 2


def grid(page, y0, y1, size_x_max, anchors, tol=22):
    """{size: {anchor_index: value}} for one table region."""
    out = {}
    for ln in lines(page, y0, y1):
        sz = [w for w in ln if xc(w) < size_x_max and num(w[4]) is not None]
        if not sz:
            continue
        size = num(sz[0][4])
        cells = {}
        for w in ln:
            if xc(w) < size_x_max:
                continue
            v = num(w[4])
            if v is None:
                continue
            i, d = min(((i, abs(xc(w) - a)) for i, a in enumerate(anchors)), key=lambda t: t[1])
            if d <= tol:
                cells[i] = v
        if cells:
            out[size] = cells
    return out


def emit(g, labels, **meta):
    for size, cells in g.items():
        for i, v in cells.items():
            r = dict(meta)
            r.update(cores=labels[i], size_mm2=size, base_rate=v)
            rows.append(r)


def emit_ht(g, labels, cores, **meta):
    """labels[i] = (grade, armour_type, ref) or None to skip (UE columns)."""
    for size, cells in g.items():
        for i, v in cells.items():
            if labels[i] is None:
                continue
            grade, at, ref = labels[i]
            r = dict(meta)
            r.update(voltage_grade=grade, armour_type=at, source_ref=ref,
                     cores=cores, size_mm2=size, base_rate=v)
            rows.append(r)


def main(pdf, out):
    d = pymupdf.open(pdf)
    LT = dict(product_type="LT_POWER", voltage_grade="1.1kV", insulation="XLPE",
              base_sheath="PVC_ST2", notes="")
    al_a = dict(LT, conductor="Al", armour="armoured", armour_type="round_wire")
    al_u = dict(LT, conductor="Al", armour="unarmoured", armour_type="NA")
    cu_a = dict(LT, conductor="Cu", armour="armoured", armour_type="round_wire")
    cu_u = dict(LT, conductor="Cu", armour="unarmoured", armour_type="NA")
    C5 = [1, 2, 3, 3.5, 4]

    # p2 / p3 Al: header x-centres 1C 192, 2C 272, 3C 352, 3.5C 434, 4C 514
    emit(grid(d[1], 205, 520, 140, [192, 272, 352, 434, 514]), C5,
         source_ref="LP06 p2 Al Armoured", **al_a)
    emit(grid(d[2], 175, 520, 140, _anchors(d[2], 5)), C5,
         source_ref="LP06 p3 Al Unarmoured", **al_u)

    # Cu armoured power: p4 (4-16) 1C..7C, p6 top (25-1000) 1C..5C
    emit(grid(d[3], 180, 230, 130, [164, 228, 292, 357, 421, 485, 550]),
         [1, 2, 3, 4, 5, 6, 7], source_ref="LP06 p4/p6 Cu Armoured (2XWY/2XFY)", **cu_a)
    emit(grid(d[5], 165, 340, 135, [173, 245, 316, 387, 459, 530]),
         [1, 2, 3, 3.5, 4, 5], source_ref="LP06 p4/p6 Cu Armoured (2XWY/2XFY)", **cu_a)
    # Cu unarmoured power: p5 (4-16) 1C..4C, p6 bottom (25-1000) 1C..4C
    emit(grid(d[4], 218, 275, 180, [226, 294, 380, 460]), [1, 2, 3, 4],
         source_ref="LP06 p5/p6 Cu Unarmoured (2XY)", **cu_u)
    emit(grid(d[5], 434, 600, 135, [173, 245, 316, 387, 459]), C5,
         source_ref="LP06 p5/p6 Cu Unarmoured (2XY)", **cu_u)

    # Control 1.5 / 2.5, two side-by-side halves (cores | 1.5 | 2.5)
    CT = dict(product_type="CONTROL", voltage_grade="1.1kV", conductor="Cu",
              insulation="XLPE", base_sheath="PVC_ST2", notes="")
    for pg, y0, y1, halves, arm, at, ref in [
            (3, 265, 372, [(100, 164, 228), (430, 485, 550)], "armoured", "round_wire",
             "LP06 p4 Cu Control Armoured"),
            (4, 314, 440, [(150, 226, 294), (390, 460, 539)], "unarmoured", "NA",
             "LP06 p5 Cu Control Unarmoured")]:
        for ln in lines(d[pg], y0, y1):
            for (cx, a15, a25) in halves:
                core = [w for w in ln if abs(xc(w) - (cx - 10)) < 15 and num(w[4])]
                if not core:
                    continue
                for anchor, size in ((a15, 1.5), (a25, 2.5)):
                    v = [w for w in ln if abs(xc(w) - anchor) < 20 and num(w[4])]
                    if v:
                        rows.append(dict(CT, armour=arm, armour_type=at, source_ref=ref,
                                         cores=num(core[0][4]), size_mm2=size,
                                         base_rate=num(v[0][4])))

    HT = dict(product_type="HT", conductor="Al", insulation="XLPE", armour="armoured",
              base_sheath="PVC_ST2", notes="")
    # p7 HT 3-core: 6.6E 148, 11E 252, 11UE 335, 22E 405, 33E 475, 33UE 545
    lab3 = [("6.6kV", "strip", "LP06 p7 HT 3-core Al [3.3UE/6.6E] (earthed grade)"),
            ("11kV", "strip", "LP06 p7 HT 3-core Al [6.6UE/11E] (earthed grade)"),
            None,
            ("22kV", "strip", "LP06 p7 HT 3-core Al [22E] (earthed grade)"),
            ("33kV", "strip", "LP06 p7 HT 3-core Al [33E] (earthed grade)"),
            None]
    emit_ht(grid(d[6], 192, 335, 90, [148, 252, 335, 405, 475, 545]), lab3, 3, **HT)
    # p8 HT 1-core: (strip, round) pairs per grade
    lab1, anc1 = [], [80, 123, 166, 209, 253, 296, 339, 382, 426, 469, 512, 555]
    for g, tag in [("6.6kV", "3.3UE/6.6E"), ("11kV", "6.6UE/11E"), (None, ""),
                   ("22kV", "22E"), ("33kV", "33E"), (None, "")]:
        for at in ("strip", "round_wire"):
            lab1.append(None if g is None else
                        (g, at, f"LP06 p8 HT 1-core Al [{tag}] {at} (earthed grade)"))
    emit_ht(grid(d[7], 152, 222, 60, anc1, tol=18), lab1, 1, **HT)

    json.dump({"brand": "Polycab", "effective_date": EFF, "source_pdf": SRC,
               "rows": rows}, open(out, "w"), indent=1)
    print(f"{len(rows)} rows -> {out}")


def _anchors(page, n):
    """x-centres of the 'N Core' header words (number + 'Core')."""
    ws = page.get_text("words")
    out = []
    for i, w in enumerate(ws):
        if w[4] == "Core" and i and num(ws[i - 1][4]) is not None and w[1] < 250:
            out.append((ws[i - 1][0] + w[2]) / 2)
    out = sorted(out)[:n]
    assert len(out) == n, out
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
