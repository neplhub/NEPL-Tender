"""Turn the team's End Termination Kit Master Sheet into two payloads.

    python gen_cable_od.py "<End Termination Kit Master Sheet.xlsx>" "<staging dir>" \
        [--brand POLYCAB] [--gland-brand "METAL CRAFT"] [--effective 2026-07-30]

Writes:
    cable_od.json    columns A-F  -- the cable and its outside diameter
    gland_map.json   columns G-J  -- the team's own gland assignment per cable

WHY TWO PAYLOADS, NOT ONE SHEET
-------------------------------
A-F is cable physics: 3.5C x 95 Al armoured is 37.2 mm whoever makes the gland.
G-J is a commercial decision against ONE maker's range. Fold them together and
Metal Craft's product codes become a property of the cable, which they are not --
a second maker could never be added without rewriting the diameters, and a maker
with no mapping at all would look like a cable with no diameter.

Split, the diameter stays the pivot: an unmapped maker is still selected by
band-searching the same OD, which is exactly how the price book already works.

THE SHEET'S SHAPE (read, not assumed -- 367 data rows)
------------------------------------------------------
    A Sr. No.  B Cable Size  C Core  D Al./Cu.  E Armoured/Unarmoured
    F Cable OD (mm)
    G SC Gland  H DC Gland  I Weatherproof Gland  J Flameproof Gland

G and H are NOT product codes. They are gland SIZES in mm (12, 16, 19 ... 75),
which is how the medium-duty ranges are designated -- and how Metal Craft prints
them, since that whole page carries no part numbers at all. They resolve against
`gland_size_mm` in the SC/DC MEDIUM DUTY families. I and J are real Metal Craft
codes (MCW.../MCF...). A dash means "this kind does not apply", and every
unarmoured row dashes the flameproof column because no unarmoured flameproof
range exists in either book.

WHAT THIS SCRIPT WILL NOT DO
----------------------------
Invent. A blank OD is reported and skipped; an unparseable size or core count is
reported and skipped. "We do not have this cable" must never read as "this cable
has no diameter".
"""
import json
import os
import re
import sys
from datetime import datetime

import openpyxl

# termlib lives in the ingest skill; import it from there so the vocabulary and
# the normalizers are the ones the master itself was built with.
_SKILL = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".claude", "skills", "termination-price-ingest", "scripts")
sys.path.insert(0, _SKILL)
import termlib as TL  # noqa: E402

_NUM = r"\d+(?:\.\d+)?"

# "4Sqmm" / "1.5 Sq.mm" / "400SQMM"
_SIZE_RE = re.compile(r"^(" + _NUM + r")\s*SQ\.?\s*MM\.?$", re.I)

# The sheet spells it "Aluminum" (one i) throughout. Both spellings map to the
# catalog's own word, which is what the rest of the system compares against.
_CONDUCTOR = {
    "ALUMINUM": "AL", "ALUMINIUM": "AL", "AL": "AL", "AL.": "AL",
    "COPPER": "CU", "CU": "CU", "CU.": "CU",
}
_ARMOUR = {
    "ARMOURED": "armoured", "ARMORED": "armoured",
    "UNARMOURED": "unarmoured", "UNARMORED": "unarmoured",
}

# Column heading -> the kind of gland that column assigns. Matched on the
# distinguishing word, never on position: a future edit that re-orders or
# re-words the headings must fail loudly here rather than silently swap the
# flameproof column onto the weatherproof one.
_KIND_BY_HEADING = [
    ("FLAMEPROOF", "FLP"),
    ("WEATHERPROOF", "WP"),
    ("SC", "SC"),
    ("DC", "DC"),
]

# The two medium-duty columns give a size; the two others give a code.
_KIND_IS_SIZE = {"SC": True, "DC": True, "WP": False, "FLP": False}

_BLANK = {"", "-", "--", "NA", "N/A", "NIL"}


def _find_header(ws):
    """Locate the header row and map each gland column to its kind.

    Anchors on the labels. Returns (header_row, cols, kinds) where cols holds
    the A-F column numbers and kinds maps column number -> gland kind.
    """
    for r in range(1, min(ws.max_row, 12) + 1):
        cells = {c: TL.norm_text(ws.cell(row=r, column=c).value)
                 for c in range(1, min(ws.max_column, 24) + 1)}
        od_c = next((c for c, v in cells.items()
                     if v.startswith("CABLE OD") or v == "OD (MM)"), None)
        size_c = next((c for c, v in cells.items() if v == "CABLE SIZE"), None)
        if not (od_c and size_c):
            continue
        core_c = next((c for c, v in cells.items()
                       if v in ("CORE", "CORES", "NO. OF CORE")), None)
        cond_c = next((c for c, v in cells.items()
                       if v.replace(" ", "") in ("AL./CU.", "AL/CU",
                                                 "CONDUCTOR")), None)
        arm_c = next((c for c, v in cells.items()
                      if v.startswith("ARMOURED") or v.startswith("ARMORED")
                      or v == "ARMOUR"), None)
        if not (core_c and cond_c and arm_c):
            continue
        # Gland columns: everything right of the OD column that names a kind.
        kinds = {}
        for c, v in cells.items():
            if c <= od_c or not v:
                continue
            kind = next((k for word, k in _KIND_BY_HEADING if word in v), None)
            if kind and kind not in kinds.values():
                kinds[c] = kind
        return r, {"size": size_c, "core": core_c, "conductor": cond_c,
                   "armour": arm_c, "od": od_c}, kinds
    return None, None, None


def _cell(ws, r, c):
    v = ws.cell(row=r, column=c).value
    return "" if v is None else str(v).strip()


def _is_blank(text):
    return TL.norm_text(text).replace(" ", "") in _BLANK


def parse_size(text):
    """'95Sqmm' -> 95.0.  Returns None rather than guessing."""
    t = TL.norm_text(text)
    m = _SIZE_RE.match(t)
    if not m:
        return None
    return TL.snap_size(float(m.group(1)))


def parse_gland_cell(raw, kind):
    """-> ('size', 16.0) | ('code', 'MCF 01S') | (None, None) for a dash.

    The medium-duty columns hold a number; the weatherproof and flameproof
    columns hold a printed code. Which is which comes from the COLUMN, never
    from whether the cell happens to look numeric.
    """
    if raw is None:
        return (None, None)
    text = str(raw).strip()
    if _is_blank(text):
        return (None, None)
    if _KIND_IS_SIZE[kind]:
        try:
            return ("size", float(text))
        except ValueError:
            return (None, None)
    # A code. Stored exactly as printed -- 'MCF04' with no space is how the
    # sheet writes it in places, and norm_code folds that for lookups.
    return ("code", re.sub(r"\s+", " ", text))


def main(workbook, outdir, cable_brand="POLYCAB", gland_brand="METAL CRAFT",
         effective=None, sheet=None):
    if not os.path.exists(workbook):
        print(f"ERROR: sheet not found: {workbook}")
        return 1
    os.makedirs(outdir, exist_ok=True)

    wb = openpyxl.load_workbook(workbook, data_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    hdr, cols, kinds = _find_header(ws)
    if hdr is None:
        print("ERROR: could not find the header row. Expected 'Cable Size', "
              "'Core', 'Al./Cu.', 'Armoured/Unarmoured' and 'Cable OD (mm)'.")
        return 1

    eff = effective or datetime.now().strftime("%Y-%m-%d")
    src = os.path.basename(workbook)

    od_rows, map_rows = [], []
    no_od, bad_size, bad_core, bad_cond, bad_arm = [], [], [], [], []
    no_gland = []

    for r in range(hdr + 1, ws.max_row + 1):
        size_txt = _cell(ws, r, cols["size"])
        if not size_txt:
            continue
        label = (f"row {r}: {size_txt} / {_cell(ws, r, cols['core'])}C / "
                 f"{_cell(ws, r, cols['conductor'])} / "
                 f"{_cell(ws, r, cols['armour'])}")

        size = parse_size(size_txt)
        if size is None:
            bad_size.append(label)
            continue
        try:
            cores = TL.snap_cores(float(_cell(ws, r, cols["core"])))
        except ValueError:
            bad_core.append(label)
            continue
        conductor = _CONDUCTOR.get(TL.norm_text(_cell(ws, r, cols["conductor"])))
        if conductor is None:
            bad_cond.append(label)
            continue
        armour = _ARMOUR.get(TL.norm_text(_cell(ws, r, cols["armour"])))
        if armour is None:
            bad_arm.append(label)
            continue

        cable = {"cable_brand": cable_brand, "cores": cores, "size_mm2": size,
                 "conductor": conductor, "armour": armour}

        raw_od = ws.cell(row=r, column=cols["od"]).value
        od = None
        if raw_od is not None and not _is_blank(str(raw_od)):
            try:
                od = float(str(raw_od).strip())
            except ValueError:
                od = None
        if od is None:
            no_od.append(label)
        else:
            od_rows.append(dict(cable, **{
                "od_mm": od,
                # The End Termination Kit master prints a single diameter and a
                # finished gland against it. There is no tolerance column, and
                # adding one would change the answer the team already gave.
                "od_tol_mm": None,
                "source": src,
                "effective_date": eff,
                "notes": "End Termination Kit master; nominal OD, no tolerance "
                         "printed",
            }))

        assigned = 0
        for col, kind in sorted(kinds.items()):
            what, val = parse_gland_cell(ws.cell(row=r, column=col).value, kind)
            if what is None:
                continue
            assigned += 1
            map_rows.append(dict(cable, **{
                "gland_brand": gland_brand,
                "gland_kind": kind,
                "gland_size_mm": val if what == "size" else None,
                "product_code": val if what == "code" else None,
                "resolved_code": None,   # filled by append_gland_map
                "source": src,
                "source_row": r,
                "effective_date": eff,
                "notes": "",
            }))
        if assigned == 0 and od is not None:
            no_gland.append(label)

    od_path = os.path.join(outdir, "cable_od.json")
    map_path = os.path.join(outdir, "gland_map.json")
    with open(od_path, "w", encoding="utf-8") as f:
        json.dump({"cable_brand": cable_brand, "effective_date": eff,
                   "source": src, "rows": od_rows}, f, indent=1)
    with open(map_path, "w", encoding="utf-8") as f:
        json.dump({"cable_brand": cable_brand, "gland_brand": gland_brand,
                   "effective_date": eff, "source": src, "rows": map_rows},
                  f, indent=1)

    print(f"source: {src}  (sheet {ws.title!r}, header row {hdr})")
    print(f"gland columns found: "
          f"{', '.join(f'{k}=col {c}' for c, k in sorted(kinds.items()))}")
    print(f"cable_od.json   {len(od_rows)} rows -> {od_path}")
    print(f"gland_map.json  {len(map_rows)} rows -> {map_path}")

    by_kind = {}
    for m in map_rows:
        by_kind[m["gland_kind"]] = by_kind.get(m["gland_kind"], 0) + 1
    print("  per kind: " + ", ".join(f"{k} {v}" for k, v in sorted(by_kind.items())))

    # Everything skipped, itemized. A gap in the reference is a real answer and
    # has to be visible; it must never be mistaken for a cable that has no
    # diameter or no gland.
    for label, items in (("carry NO diameter", no_od),
                         ("unreadable cable size", bad_size),
                         ("unreadable core count", bad_core),
                         ("conductor not Al or Cu", bad_cond),
                         ("armour not stated", bad_arm),
                         ("have a diameter but NO gland in any column",
                          no_gland)):
        if items:
            print(f"\n{len(items)} row(s) {label} -- not loaded:")
            for d in items:
                print("   ", d)
    return 0


def _arg(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


if __name__ == "__main__":
    argv = sys.argv[1:]
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        argv[0], argv[1],
        cable_brand=_arg(argv, "--brand", "POLYCAB"),
        gland_brand=_arg(argv, "--gland-brand", "METAL CRAFT"),
        effective=_arg(argv, "--effective"),
        sheet=_arg(argv, "--sheet"),
    ))
