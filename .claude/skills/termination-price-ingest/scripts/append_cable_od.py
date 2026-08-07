"""Load a cable outside-diameter reference sheet into the master's `cable_od`.

    python append_cable_od.py "<termination-master.xlsx>" "<Cable Outer Dia.xlsx>" \
        --brand POLYCAB [--sheet "Sheet1"] [--effective 2026-07-15] [--dry-run]

A cable OD is what turns a BOQ cable line into a gland OD band, and it comes
from the CABLE maker's catalogue -- neither termination price list carries one.
`cable_od` was created empty and reserved for exactly this, so this is an
append, not a schema change.

IDEMPOTENT. Dedupes on (cable_brand, cores, size_mm2, conductor, armour,
effective_date), so re-running adds nothing.

Expected sheet shape: a header row, then one row per cable with a description
column and an OD column:

    Sr. No. | Description                       | OD (mm)
    1       | 50Sqmm X 3C Al. Armoured Cable    | 25.5 +/- 2

Rows with no OD are REPORTED and skipped, never invented -- "we do not have
this diameter" is a different answer from "this cable has no diameter". Rows
that are section labels rather than cables (the reference sheet carries a bare
`FLP Glands` row) are skipped the same way.

--- the tolerance trap -------------------------------------------------------
The reference workbook stores its "+/-" as a literal U+FFFD REPLACEMENT
CHARACTER: the cell really holds '25.5 � 2'. The glyph was already lost
when that file was saved. termlib.norm_text maps U+FFFD to a double quote (it
was added for the inch marks in the gland tables), so tolerance parsing MUST
run on the raw cell value, before any normalization. parse_od_tolerance below
does; do not "tidy" it to use norm_text.
"""
import json
import os
import re
import sys
from datetime import datetime

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402

# Every separator the sheets have actually used for a tolerance, plus the
# damaged one. U+FFFD is the important member -- see the module docstring.
_TOL_SEP = r"(?:±|�|\+/-|\+-|-{2,})"

_NUM = r"\d+(?:\.\d+)?"
_OD_RE = re.compile(
    r"^\s*(" + _NUM + r")\s*(?:" + _TOL_SEP + r"\s*(" + _NUM + r")\s*)?$")

# "50Sqmm X 3C Al. Armoured Cable" / "95Sqmm X 3.5C Cu. Flexible Cable"
_SPEC_RE = re.compile(
    r"(?P<size>" + _NUM + r")\s*SQ\.?\s*MM\s*[X*]\s*(?P<cores>" + _NUM + r")\s*C\b",
    re.I)

_CONDUCTOR = [("AL", r"\bAL\b|\bALU"), ("CU", r"\bCU\b|\bCOPPER\b")]
# Flexible cable is unarmoured by construction, and the reference sheet says
# "Flexible" where it means "no armour". Both spellings land on `unarmoured`
# because that is the word the catalog's armour_applicability column uses.
_ARMOUR = [("armoured", r"\bARMOUR"), ("unarmoured", r"\bUNARMOUR|\bFLEXIBLE\b")]


def parse_od_tolerance(raw):
    """'25.5 <sep> 2' -> (25.5, 2.0);  '31' -> (31.0, None);  junk -> (None, None).

    Takes the RAW cell value. Do not pre-normalize it.
    """
    if raw is None:
        return (None, None)
    if isinstance(raw, (int, float)):
        return (float(raw), None)
    s = str(raw).strip()
    if not s:
        return (None, None)
    m = _OD_RE.match(s)
    if not m:
        return (None, None)
    tol = m.group(2)
    return (float(m.group(1)), float(tol) if tol is not None else None)


def parse_cable_row(desc):
    """'50Sqmm X 3C Al. Armoured Cable' -> dict, or None if not a cable line."""
    if not desc:
        return None
    t = TL.norm_text(desc)
    m = _SPEC_RE.search(t)
    if not m:
        return None
    conductor = next((c for c, pat in _CONDUCTOR if re.search(pat, t)), None)
    armour = next((a for a, pat in _ARMOUR if re.search(pat, t)), None)
    return {
        "cores": TL.snap_cores(float(m.group("cores"))),
        "size_mm2": TL.snap_size(float(m.group("size"))),
        "conductor": conductor,
        "armour": armour,
    }


def _find_columns(ws):
    """Locate the header row and the description / OD columns by their labels."""
    for r in range(1, min(ws.max_row, 12) + 1):
        cells = {c: TL.norm_text(ws.cell(row=r, column=c).value)
                 for c in range(1, min(ws.max_column, 20) + 1)}
        desc_c = next((c for c, v in cells.items()
                       if v in ("DESCRIPTION", "CABLE", "CABLE DESCRIPTION")), None)
        od_c = next((c for c, v in cells.items() if v.startswith("OD")), None)
        if desc_c and od_c:
            return r, desc_c, od_c
    return None, None, None


def _from_payload(master, payload, dry_run=False):
    """Load a pre-built cable_od payload (gen_cable_od.py writes one).

    The End Termination Kit master is a different shape from the older
    description+OD sheet this script was written for -- it splits size, cores,
    conductor and armour into their own columns and pairs each cable with a
    finished gland assignment. Rather than teach this parser a second layout,
    that sheet is transcribed by its own generator and lands here as rows.
    Same dedupe, same reporting, one writer for `cable_od` either way.
    """
    with open(payload, encoding="utf-8") as f:
        data = json.load(f)
    rows = data.get("rows", [])
    if not rows:
        print("payload has no rows")
        return 1

    existing = TL.read_sheet(master, "cable_od")
    seen = {TL.od_sig(r) for r in existing}
    ids = [r.get("od_id") for r in existing]
    now = datetime.now().isoformat(timespec="seconds")

    out, dupes, no_od = [], 0, []
    for rec in rows:
        if rec.get("od_mm") is None:
            no_od.append(f"{TL.norm_num(rec.get('size_mm2'))}sqmm x "
                         f"{TL.norm_num(rec.get('cores'))}C "
                         f"{rec.get('conductor')} {rec.get('armour')}")
            continue
        sig = TL.od_sig(rec)
        if sig in seen:
            dupes += 1
            continue
        seen.add(sig)
        row = dict(rec)
        row["od_id"] = TL.next_seq(ids, "OD")
        ids.append(row["od_id"])
        row["ingested_at"] = now
        out.append(row)

    print(f"cable_od source: {data.get('source', os.path.basename(payload))}")
    if dry_run:
        print(f"DRY RUN -- would add {len(out)} rows, {dupes} already present")
    else:
        if out:
            TL.append_rows(master, "cable_od", out)
        print(f"cable_od: +{len(out)} rows, {dupes} already present "
              "(idempotent skip)")
    if no_od:
        print(f"\n{len(no_od)} cable(s) carry NO diameter -- not loaded, and "
              "pricing will mark them REVIEW:")
        for d in no_od:
            print("   ", d)
    return 0


def main(master, workbook, brand="POLYCAB", sheet=None, effective=None,
         dry_run=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    if not os.path.exists(workbook):
        print(f"ERROR: reference workbook not found: {workbook}")
        return 1
    if workbook.lower().endswith(".json"):
        return _from_payload(master, workbook, dry_run=dry_run)

    wb = openpyxl.load_workbook(workbook, data_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    hdr, desc_c, od_c = _find_columns(ws)
    if hdr is None:
        print("ERROR: could not find a header row with a Description and an "
              "OD column. Pass --sheet, or check the workbook.")
        return 1

    # The reference sheet carries no printed date. Record when WE loaded it and
    # which file it came from, rather than inventing an effective date for it.
    eff = effective or datetime.now().strftime("%Y-%m-%d")
    src = os.path.basename(workbook)
    now = datetime.now().isoformat(timespec="seconds")

    existing = TL.read_sheet(master, "cable_od")
    seen = {TL.od_sig(r) for r in existing}
    ids = [r.get("od_id") for r in existing]

    out, skipped_dupe = [], 0
    no_od, not_a_cable, no_conductor = [], [], []

    for r in range(hdr + 1, ws.max_row + 1):
        desc = ws.cell(row=r, column=desc_c).value
        raw_od = ws.cell(row=r, column=od_c).value
        if desc is None and raw_od is None:
            continue
        spec = parse_cable_row(desc)
        if spec is None:
            if desc is not None and str(desc).strip():
                not_a_cable.append(str(desc).strip())
            continue
        od, tol = parse_od_tolerance(raw_od)
        if od is None:
            no_od.append(str(desc).strip())
            continue
        if spec["conductor"] is None:
            no_conductor.append(str(desc).strip())

        rec = dict(spec)
        rec.update({
            "cable_brand": brand,
            "od_mm": od,
            "od_tol_mm": tol,
            "source": src,
            "effective_date": eff,
            "notes": "" if tol is not None else
                     "no tolerance printed against this cable",
        })
        sig = TL.od_sig(rec)
        if sig in seen:
            skipped_dupe += 1
            continue
        seen.add(sig)
        rec["od_id"] = TL.next_seq(ids, "OD")
        ids.append(rec["od_id"])
        rec["ingested_at"] = now
        out.append(rec)

    print(f"cable_od source: {src}  (sheet {ws.title!r}, header row {hdr})")
    if dry_run:
        print(f"DRY RUN -- would add {len(out)} rows, "
              f"{skipped_dupe} already present")
    else:
        if out:
            TL.append_rows(master, "cable_od", out)
        print(f"cable_od: +{len(out)} rows, {skipped_dupe} already present "
              "(idempotent skip)")

    # Report what was NOT loaded. A blank diameter is a real gap in the
    # reference data and the pricing step will mark those cables REVIEW; it
    # must never look like the cable does not exist.
    if no_od:
        print(f"\n{len(no_od)} cable(s) carry NO diameter in this sheet -- "
              "not loaded, and pricing will mark them REVIEW:")
        for d in no_od:
            print("   ", d)
    if no_conductor:
        print(f"\n{len(no_conductor)} row(s) do not say Al or Cu; loaded with "
              "a blank conductor, which pricing resolves only when exactly one "
              "candidate exists:")
        for d in no_conductor:
            print("   ", d)
    if not_a_cable:
        print(f"\n{len(not_a_cable)} non-cable row(s) skipped (section labels):")
        for d in not_a_cable:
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
        brand=_arg(argv, "--brand", "POLYCAB"),
        sheet=_arg(argv, "--sheet"),
        effective=_arg(argv, "--effective"),
        dry_run="--dry-run" in argv,
    ))
