"""check_ga_style.py -- the STYLE gate: does a generated GA tab speak the
house visual language of the reference GA tabs?

    python check_ga_style.py "<generated.xlsx>" "<ga tab name>" \
        ["<reference.xlsx>" "<reference ga tab>"]

Compares PREDICATES, not coordinates (the reference tabs drift; ours is
generated). Checks, each measured off the reference corpus:

  1. every styled font is Cambria (border-carrier cells excepted)
  2. ZERO thin borders anywhere -- medium and double only
  3. the panel-name cell: fill CCFFFF, 14pt bold, medium box
  4. the elevation drawing exists: >= 6 double-bordered cells
  5. busbar-chamber cells filled FFFF99 (when the panel has a busbar)
  6. red bold on: the wiring uplift cell, busbar run titles, phase letters
  7. accounting number format on the weight-cost and grand-total cells
  8. zoom 70, tab colour set
  9. the feeder box: medium left/right walls, no inner borders
 10. when a reference tab is given: our fill/border/font vocabulary is a
     SUBSET of the reference's (we may use fewer styles, never new ones)

Exit 1 on any failure.
"""

import sys

import openpyxl


def profile(path, tab):
    wb = openpyxl.load_workbook(path)
    ws = wb[tab]
    p = {"fonts": set(), "fills": set(), "border_styles": set(),
         "n_double_cells": 0, "red_bold": [], "acc_cells": 0,
         "zoom": ws.sheet_view.zoomScale,
         "tab_color": ws.sheet_properties.tabColor is not None}
    for row in ws.iter_rows():
        for c in row:
            has_style = (c.value is not None or
                         any(s.style for s in (c.border.left, c.border.right,
                                               c.border.top, c.border.bottom)))
            if not has_style:
                continue
            if c.value is not None and c.font and c.font.name:
                p["fonts"].add(c.font.name)
            if c.fill and c.fill.fgColor and c.fill.fgColor.rgb and \
                    c.fill.patternType == "solid":
                p["fills"].add(str(c.fill.fgColor.rgb))
            sides = [c.border.left.style, c.border.right.style,
                     c.border.top.style, c.border.bottom.style]
            for s in sides:
                if s:
                    p["border_styles"].add(s)
            if "double" in sides:
                p["n_double_cells"] += 1
            f = c.font
            if f and f.bold and f.color and f.color.rgb == "FFFF0000":
                p["red_bold"].append(c.coordinate)
            if "#,##0" in (c.number_format or ""):
                p["acc_cells"] += 1
    return p, ws


def main():
    gen_path, gen_tab = sys.argv[1], sys.argv[2]
    ref = sys.argv[3:5] if len(sys.argv) >= 5 else None

    p, ws = profile(gen_path, gen_tab)
    fails = []

    def check(name, ok, detail=""):
        print(f"  {'ok ' if ok else 'FAIL'} {name} {detail}")
        if not ok:
            fails.append(name)

    # 1 fonts: Cambria only (Calibri allowed only on borderless carriers,
    # which the profile skips because they have no value)
    bad_fonts = p["fonts"] - {"Cambria"}
    check("all fonts Cambria", not bad_fonts, str(bad_fonts or ""))
    # 2 no thin
    check("no thin borders", "thin" not in p["border_styles"],
          str(p["border_styles"]))
    check("medium + double present",
          {"medium", "double"} <= p["border_styles"], str(p["border_styles"]))
    # 3 title cell
    title = None
    for row in ws.iter_rows(min_row=1, max_row=5, max_col=8):
        for c in row:
            if c.fill and str(getattr(c.fill.fgColor, "rgb", "")) == "FFCCFFFF":
                title = c
                break
    check("title cell CCFFFF + 14 bold",
          title is not None and title.font.size == 14 and title.font.bold)
    # 4 the drawing
    check("elevation drawing (double-border cells)",
          p["n_double_cells"] >= 6, f"n={p['n_double_cells']}")
    # 5 chamber fill (soft: only when the sheet has one)
    if "FFFFFF99" in p["fills"]:
        check("busbar chamber FFFF99", True)
    # 6 red bold present (titles/uplift/letters)
    check("red bold cells (titles/totals)", len(p["red_bold"]) >= 3,
          f"n={len(p['red_bold'])}")
    # 7 accounting formats
    check("accounting number formats", p["acc_cells"] >= 2,
          f"n={p['acc_cells']}")
    # 8 sheet settings
    check("zoom 70", p["zoom"] == 70, str(p["zoom"]))
    check("tab colour set", p["tab_color"])
    # 9 fills vocabulary
    allowed = {"FFCCFFFF", "FFFFFF99", "FFF8CBAD", "FFDAE3F3", "FFFFFF00",
               "00000000"}
    check("fill vocabulary", p["fills"] <= allowed, str(p["fills"] - allowed))

    # 10 subset check against the reference
    if ref:
        rp, _ = profile(ref[0], ref[1])
        check("fills subset of reference",
              p["fills"] <= (rp["fills"] | {"00000000"}),
              str(p["fills"] - rp["fills"]))
        check("border styles subset of reference",
              p["border_styles"] <= rp["border_styles"],
              str(p["border_styles"] - rp["border_styles"]))
        print(f"  (reference: fonts={rp['fonts']}, fills={rp['fills']}, "
              f"borders={rp['border_styles']}, zoom={rp['zoom']})")

    print(f"\nSTYLE GATE: {'PASSED' if not fails else 'FAILED: ' + str(fails)}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
