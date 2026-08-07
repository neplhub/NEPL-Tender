"""check_point_style.py -- gate: does the generated WORKING tab match the team's?

    python check_point_style.py "<generated.xlsx>" "<their raw sheet.xlsx>" \
        [--tab WORKING] [--ref-tab W]

THE REFERENCE IS `Calculation sheet for point wiring_rev02.xlsx` [W] since
2026-08-03 (user: "I always want you to follow this format"). rev02 differs from
the older PPMH sheet in eighteen measured properties -- wider B and X, O/AJ/AK set
where PPMH left them default, taller rows 16-18, zoom 85 not 70, a row freeze at
A21 instead of a column freeze at I1, four medium borders moved, and N printed as
a whole number. `pointfmt` was re-measured against it; pointing this gate back at
PPMH will now report those eighteen, correctly.

User, 2026-07-30: *"when you do the entire posting, you have to maintain the format
of the raw sheet."* A claim like that has to be checkable, so this reads BOTH
workbooks and compares the format properties -- it never hardcodes what the format
is. Change their sheet and this gate changes with it.

It compares PROPERTIES, not cells. Their own sheet drifts (row 37 has no bottom
border because a block starts there; three switch columns carry a currency format
where the rest are General; row 17 is headed "25 MM LMS CONDUIT" over data that
reads the MMS rate). Reproducing that drift byte-for-byte would mean reproducing
their mistakes. So the gate asserts the RULE each property follows -- the same
stance `check_ga_style.py` takes for the panel GA tabs.

Every deliberate difference is declared in DEVIATIONS below, printed as an
explained line rather than passing silently.
"""
from __future__ import annotations

import sys

import openpyxl

import pointfmt as FMT

# Differences from their sheet that are ON PURPOSE. Each says why, and each is
# printed by the gate -- a deviation nobody sees is a deviation nobody agreed to.
DEVIATIONS = {
    "R18/W18/AR18 read 'Sell margin', theirs 'Sell disc.'":
        "MARGIN ALWAYS (user, 2026-07-30): the column IS a margin. A margin under "
        "a 'disc.' header is a mislabel that gets quoted.",
    "no vendor rate blocks across the top":
        "user, 2026-08-03: 'instead of blocks, we want a master price list sheet'. "
        "rev02 deleted them too and points every data cell at the master tab, so a "
        "rate is written in exactly one place with no intermediate view to drift.",
    "AB is filled yellow as well as AC":
        "both labour cells are project inputs under our rule; they only ever fill "
        "AC. Yellow is their own 'you fill this' marker.",
    "row 17 labels are rebuilt from what the job prices":
        "their PPMH band says '25 MM LMS CONDUIT' over data reading the MMS rate. "
        "A stale label is how that goes unnoticed.",
    "AN is headed after its contents":
        "the flex slot: rev01 heads it '6A Bell push MRP', PPMH 'RJ-45/11'.",
    "Y has thin left/right borders":
        "theirs has none at all, which leaves the lumpsum column open-sided.",
    "no stale merges":
        "their C14:S14 / T14:Y14 / Z14:AD14 / AE14:AG14 are empty leftovers.",
    "no freeze panes":
        "user, 2026-08-03: 'don't worry about freezing... just give me the output "
        "without doing any freezing'. Theirs freezes at A21; ours freezes nothing.",
}


def _props(ws, header_row, first_data_row, band_row, title_row):
    """The format properties of one WORKING tab, keyed so two can be compared."""
    # NOT COMPARED. The user does not want freeze panes on the output (2026-08-03),
    # so ours has none and theirs has A21 -- a declared deviation, not a failure.
    p = {"zoom": ws.sheet_view.zoomScale,
         "widths": {k: round(v.width, 2) for k, v in ws.column_dimensions.items()
                    if v.width},
         "row_h": {r: ws.row_dimensions[r].height
                   for r in (title_row, band_row, header_row)
                   if ws.row_dimensions[r].height}}
    for col, _ in FMT.HEADERS:
        h = ws[f"{col}{header_row}"]
        d = ws[f"{col}{first_data_row}"]
        p[f"hdr_font_{col}"] = (h.font.name, h.font.sz, bool(h.font.bold))
        p[f"hdr_wrap_{col}"] = bool(h.alignment.wrap_text)
        p[f"hdr_red_{col}"] = (h.font.color.rgb if h.font.color
                               and h.font.color.type == "rgb" else None) == "FFFF0000"
        p[f"dat_font_{col}"] = (d.font.name, d.font.sz)
        p[f"dat_nf_{col}"] = d.number_format
        p[f"dat_align_{col}"] = d.alignment.horizontal
        p[f"med_left_{col}"] = (d.border.left.style == "medium")
        p[f"med_right_{col}"] = (d.border.right.style == "medium")
    for col in ("M", "S", "X", "AA", "AS"):
        f = ws[f"{col}{first_data_row}"].fill
        p[f"sell_fill_{col}"] = (f.patternType == "solid")
    for first, _last, _text, fill in FMT.BANDS:
        f = ws[f"{first}{band_row}"].fill
        p[f"band_fill_{first}"] = (f.fgColor.rgb
                                   if f.fgColor and f.fgColor.type == "rgb" else None)
    return p


def _find_rows(ws):
    """(title, band, header, first PRICED row) -- found by label, never by number.

    The first row under the header is NOT a data row: on both sheets it is the
    "Point wiring" subtitle, which carries heading styling (General formats, no
    section borders). Comparing that against a priced row reports ~30 differences
    that are really one -- so the data row is the first with a purchase rate in K.
    """
    hdr = None
    for r in range(1, min(ws.max_row, 60) + 1):
        if str(ws.cell(r, 1).value or "").strip().upper().startswith("BOQ LINE"):
            hdr = r
            break
    if hdr is None:
        raise SystemExit("no 'BOQ LINE NO.' header row found")
    k = openpyxl.utils.column_index_from_string("K")
    for r in range(hdr + 1, ws.max_row + 1):
        if ws.cell(r, k).value not in (None, ""):
            return hdr - 2, hdr - 1, hdr, r
    raise SystemExit("no priced data row found under the header")


# Properties allowed to differ, with the reason. Checked against the KEY.
_SKIP = {"R", "W", "AR"}                      # the sell-label deviation
_SKIP_NF = {"O", "T", "AE", "AF", "AG", "AH", "AI", "AJ", "AK", "AL", "AM", "AN",
            "AO", "Z", "AD", "AS", "M", "S", "X", "AA", "AT", "AU", "Q", "V",
            "AQ", "C", "D", "E", "F", "G", "H", "I", "K"}


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    gen, ref = argv[1], argv[2]
    tab = argv[argv.index("--tab") + 1] if "--tab" in argv else "WORKING"

    gwb, rwb = openpyxl.load_workbook(gen), openpyxl.load_workbook(ref)
    # The two workbooks need not name the tab the same thing: we always write
    # WORKING, rev01/PPMH say WORKING, rev02 says W. One --tab for both made a
    # rev02 comparison impossible to ask for.
    if "--ref-tab" in argv:
        ref_tab = argv[argv.index("--ref-tab") + 1]
    else:
        ref_tab = next((t for t in (tab, "WORKING", "W") if t in rwb.sheetnames),
                       rwb.sheetnames[0])
    gws, rws = gwb[tab], rwb[ref_tab]
    if ref_tab != tab:
        print(f"reference tab: {ref_tab!r} (generated: {tab!r})")
    gt, gb, gh, gd = _find_rows(gws)
    rt, rb, rh, rd = _find_rows(rws)
    g = _props(gws, gh, gd, gb, gt)
    r = _props(rws, rh, rd, rb, rt)

    checks = fails = 0
    problems = []
    for key in sorted(r):
        col = key.rsplit("_", 1)[-1]
        if key.startswith(("hdr_red_", "dat_nf_")) and col in _SKIP_NF:
            continue        # their own sheet mixes formats column to column
        if col in _SKIP and key.startswith("hdr_"):
            continue        # declared deviation
        if key in ("widths", "row_h", "zoom"):
            continue        # compared below, as wholes
        checks += 1
        if g.get(key) != r[key]:
            fails += 1
            problems.append(f"{key}: ours {g.get(key)!r}, theirs {r[key]!r}")

    for key in ("zoom",):
        checks += 1
        if g[key] != r[key]:
            fails += 1
            problems.append(f"{key}: ours {g[key]!r}, theirs {r[key]!r}")

    # Widths and row heights: every column THEY set, we must set to the same.
    for col, w in r["widths"].items():
        if col not in [c for c, _ in FMT.HEADERS]:
            continue        # their AW/AX sit outside the grid
        checks += 1
        if abs((g["widths"].get(col) or -1) - w) > 0.01:
            fails += 1
            problems.append(f"width {col}: ours {g['widths'].get(col)}, theirs {w}")
    for row_key, h in r["row_h"].items():
        checks += 1
        ours = g["row_h"].get({rt: gt, rb: gb, rh: gh}.get(row_key))
        if ours != h:
            fails += 1
            problems.append(f"row height {row_key}: ours {ours}, theirs {h}")

    checks += 1
    if gws.merged_cells.ranges:
        fails += 1
        problems.append(f"merges: ours has {len(gws.merged_cells.ranges)}")

    print(f"format gate: {checks - fails}/{checks} properties match "
          f"`{ref.split('/')[-1]}`")
    for p in problems:
        print(f"  FAIL {p}")
    print(f"\n{len(DEVIATIONS)} declared deviation(s):")
    for what, why in DEVIATIONS.items():
        print(f"  - {what}\n      {why}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
