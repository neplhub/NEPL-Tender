"""Generate the payload for the Polycab FLEXIBLE cable list.

Source: "SINGLE PAGE LDC LP No 03 Dtd 21st May 2026" -- LDC LP No. 03/2026-27,
effective 21 May 2026, ex-GST. This is the list the PCC book does NOT carry:
class-5 fine-stranded flexible cable, which is what a BOQ line reading
"3C x 2.5 Sq. mm CU FRLS Flexible Cable" actually asks for.

TWO THINGS THAT WOULD SILENTLY CORRUPT THIS LIST
------------------------------------------------
1. EVERY RATE IS PER COIL, NOT PER METRE, and the coil is not always 100 m.
   The main tables say "( 100 Mtr Coil)"; the project-packing single-core
   block says "0.75-2.5 (300M)" and "4-6(200M)" IN THE SAME TABLE. Stored as
   printed, a 3C x 2.5 flexible would price at Rs 29,800/m instead of Rs 298.
   `base_rate` is Rs/m -- the master's `rate_uom` exists to guard exactly this
   -- and the printed coil figure is kept in `notes`.

2. THE TABLES ARE INTERLEAVED SIDE BY SIDE, sharing visual lines. On the row
   for 35 sq.mm the welding table prints "16  70200" at x 475/518, which land
   almost exactly on the flexible grid's 16-Core (467) and 24-Core (532)
   column anchors. Snapped across the full width, a welding cable's rate is
   filed as a 24-core flexible rate and nothing looks wrong. So each table is
   read inside an explicit (x, y) WINDOW, resolved by y first and then x --
   never by snapping across the page.

Run:   python gen_polycab_flex.py "<flex.pdf>" "<staging dir>"
Emits: polycab_flex_rates.json
"""
import json, os, re, sys
import pdfplumber
from polycab_ext_extract import lines, num, snap

BRAND = "Polycab"
EFF = "2026-05-21"
SRC = ("pricing/price-lists/Polycab/"
       "SINGLE PAGE LDC LP No 03 Dtd 21st May 2026_260807_112857.pdf")

rows = []


def add(*, coil, printed, **kw):
    """Store Rs/m; keep the printed per-coil figure and its length on the row."""
    kw["base_rate"] = round(printed / coil, 4)
    kw.setdefault("voltage_grade", "1.1kV")
    kw.setdefault("conductor", "Cu")
    kw.setdefault("insulation", "PVC")
    kw.setdefault("armour", "unarmoured")
    kw.setdefault("armour_type", "NA")
    kw.setdefault("base_sheath", "PVC")
    note = f"printed {printed:g} per {coil:g} m coil = {kw['base_rate']:g} Rs/m"
    kw["notes"] = (kw.get("notes", "") + "; " + note).lstrip("; ")
    rows.append(kw)


def win(page, x0, x1, y0, y1):
    """Lines whose words fall inside an explicit window."""
    out = []
    for ln in lines(page):
        sel = [w for w in ln if x0 <= w["x0"] < x1 and y0 <= w["top"] < y1]
        if sel:
            out.append(sel)
    return out


def grid(page, x0, x1, hdr_y, y0, y1, *, core_hdr=True):
    """A `Sqmm | n Core | n Core ...` block inside a window.

    Returns [(size, cores, rate)]. Column anchors come from the block's OWN
    header line, so a neighbouring table cannot contribute a column.
    """
    hdr = win(page, x0, x1, hdr_y - 3, hdr_y + 3)
    if not hdr:
        return []
    anchors, cores = [], []
    for w in hdr[0]:
        v = num(w["text"])
        if v is not None:
            anchors.append(w["x0"])
            cores.append(v)
    out = []
    for ln in win(page, x0, x1, y0, y1):
        toks = [w for w in ln if num(w["text"]) is not None]
        if not toks:
            continue
        # size column = the leftmost token that is not under a core anchor
        if any(abs(toks[0]["x0"] - a) <= 14 for a in anchors):
            continue
        size = num(toks[0]["text"])
        for idx, rate in snap(toks[1:], anchors, tol=16).items():
            out.append((size, cores[idx], rate))
    return out


def main():
    pdf_path, out_dir = sys.argv[1], sys.argv[2]
    counts = {}
    with pdfplumber.open(pdf_path) as pdf:
        P = pdf.pages[1]

        # ---- POLYCAB FLEXIBLE CABLES (100 m coil) -------------------------
        # Full width above y=188.8 (where the side tables start), left of
        # x=330 below it.
        flex = (grid(P, 40, 560, 83.0, 90, 188) +
                grid(P, 40, 330, 83.0, 188, 275))
        for size, cores, rate in flex:
            add(product_type="FLEXIBLE", cores=cores, size_mm2=size,
                coil=100, printed=rate, source_ref="p2 flexible 100m coil")
        # large sizes 95-400, its own header at y=280.1
        big = grid(P, 40, 330, 280.1, 288, 330)
        for size, cores, rate in big:
            add(product_type="FLEXIBLE", cores=size, size_mm2=cores,
                coil=100, printed=rate,
                source_ref="p2 flexible 100m coil (95-400 block)")
        counts["flexible"] = len(flex) + len(big)

        # ---- POLYCAB MULTICORE FLEXIBLE FRLS (100 m coil) -----------------
        n0 = len(rows)
        # Below y=437 the large-size side table starts, and its row LABEL
        # ("1 Core", "2 Core"...) puts a bare digit at x=299 -- one unit from
        # this grid's own 7-Core anchor at x=300. Cut at 290 and the label is
        # out while the real 6-Core column at x=261 is still in. At 330 the
        # label digit was stored as the rate: 10 sq.mm 7-core at Rs 0.01/m.
        frls = (grid(P, 40, 560, 347.3, 354, 437) +
                grid(P, 40, 290, 347.3, 437, 500))
        for size, cores, rate in frls:
            add(product_type="FLEXIBLE_FRLS", cores=cores, size_mm2=size,
                coil=100, printed=rate, base_sheath="FRLS",
                source_ref="p2 multicore flexible FRLS 100m coil")
        # FRLS large sizes (50-400) live in a side table to the RIGHT of the
        # main grid, which the x<290 cut above necessarily excludes. Without
        # it the FRLS range stops at 35 sq.mm and a 1C x 185 FRLS flexible
        # line comes back unpriced although the list prices it.
        #
        # Its own rows need two more windows: on the `3 Core` and `4 Core`
        # lines a NESTED `size 300 400` table starts at x=407, and its cells
        # land within 5-11 units of this table's 95/120/185 anchors -- so
        # those two rows are read only to x=400, and the nested table is read
        # separately.
        n1 = len(rows)
        big_hdr, big_cores = [], []
        for w in win(P, 290, 560, 438, 445)[0]:
            if num(w["text"]) is not None:
                big_hdr.append(w["x0"])
                big_cores.append(num(w["text"]))
        for y0, y1, xmax in ((450, 475, 560), (475, 500, 400)):
            for ln in win(P, 290, xmax, y0, y1):
                toks = [w for w in ln if num(w["text"]) is not None]
                if not toks:
                    continue
                cores = num(toks[0]["text"])          # the "1"/"2" of "n Core"
                for idx, rate in snap(toks[1:], big_hdr, tol=16).items():
                    add(product_type="FLEXIBLE_FRLS", cores=cores,
                        size_mm2=big_cores[idx], coil=100, printed=rate,
                        base_sheath="FRLS",
                        source_ref="p2 multicore flexible FRLS (50-240 block)")
        # nested 300/400 sub-table: header and its single row
        sub_hdr, sub_sizes = [], []
        for w in win(P, 400, 560, 478, 485)[0]:
            if num(w["text"]) is not None:
                sub_hdr.append(w["x0"])
                sub_sizes.append(num(w["text"]))
        for ln in win(P, 420, 560, 490, 500):
            for idx, rate in snap(ln, sub_hdr, tol=16).items():
                add(product_type="FLEXIBLE_FRLS", cores=1,
                    size_mm2=sub_sizes[idx], coil=100, printed=rate,
                    base_sheath="FRLS",
                    source_ref="p2 multicore flexible FRLS (300/400 block)")
        counts["flexible FRLS"] = len(rows) - n0
        counts["  of which 50-400 block"] = len(rows) - n1

        # ---- BRAIDED / BMS -----------------------------------------------
        n0 = len(rows)
        for size, cores, rate in grid(P, 40, 350, 521.2, 528, 622):
            add(product_type="FLEXIBLE_BRAIDED", cores=cores, size_mm2=size,
                coil=100, printed=rate, source_ref="p2 braided 100m coil")
        counts["braided"] = len(rows) - n0
        n0 = len(rows)
        for size, cores, rate in grid(P, 40, 560, 642.2, 649, 716):
            add(product_type="FLEXIBLE_BMS", cores=cores, size_mm2=size,
                coil=100, printed=rate, source_ref="p2 BMS shielded 100m coil")
        counts["BMS shielded"] = len(rows) - n0

        # ---- WELDING CABLES (100 m coil) ---------------------------------
        n0 = len(rows)
        for ln in win(P, 460, 560, 232, 330):
            toks = [w for w in ln if num(w["text"]) is not None]
            if len(toks) != 2:
                continue
            add(product_type="WELDING", cores=1,
                size_mm2=num(toks[0]["text"]), coil=100,
                printed=num(toks[1]["text"]), base_sheath="ELASTOMERIC",
                source_ref="p2 welding cable 100m coil")
        counts["welding"] = len(rows) - n0

        # ---- Project-packing single core: FRLF / FRLS-H / HFFR -----------
        # The ONLY block on the page whose coil is not 100 m, and it carries
        # two different lengths itself: 0.75-2.5 on 300 m, 4-6 on 200 m.
        n0 = len(rows)
        hdr = win(P, 330, 460, 235, 241)
        anchors, fams = [], []
        for w in hdr[0]:
            if w["text"] in ("FRLF", "FRLS-H", "HFFR"):
                anchors.append(w["x0"])
                fams.append(w["text"])
        for ln in win(P, 330, 460, 245, 330):
            toks = [w for w in ln if num(w["text"]) is not None]
            if len(toks) < 2:
                continue
            size = num(toks[0]["text"])
            coil = 300 if size <= 2.5 else 200
            for idx, rate in snap(toks[1:], anchors, tol=22).items():
                add(product_type="FLEXIBLE_SC", cores=1, size_mm2=size,
                    coil=coil, printed=rate, base_sheath=fams[idx],
                    source_ref=f"p2 project packing {fams[idx]}",
                    notes=f"single core, {fams[idx]}, "
                          f"{'0.75-2.5 (300M)' if coil == 300 else '4-6 (200M)'} packing")
        counts["single-core FRLF/FRLS-H/HFFR"] = len(rows) - n0

    os.makedirs(out_dir, exist_ok=True)
    json.dump({"brand": BRAND, "effective_date": EFF, "source_pdf": SRC,
               "rows": rows},
              open(os.path.join(out_dir, "polycab_flex_rates.json"), "w",
                   encoding="utf-8"), indent=1)
    for k, v in counts.items():
        print(f"  {k:32} {v:4} rows")
    print(f"Polycab flexible: {len(rows)} rate rows -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
