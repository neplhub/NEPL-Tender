"""Load the team's cable -> gland assignment into the master's `gland_map`.

    python append_gland_map.py "<termination-master.xlsx>" "<gland_map.json>" \
        [--dry-run]

`cable_od` says how thick the cable is. THIS sheet says which gland the team
puts on it -- their own finished answer, per gland kind, against one maker's
range. Selection becomes a lookup instead of a band search, and the band search
survives only for cables this sheet does not carry.

IDEMPOTENT. Dedupes on (cable, gland_brand, gland_kind, effective_date).

--- the gate this script IS ------------------------------------------------
Every row is resolved against the live catalog before it is written, and a row
that will not resolve is REFUSED, not written with a blank:

  WP / FLP columns hold a printed product code -> it must exist in the catalog.
  SC / DC columns hold a gland SIZE in mm -> it must exist as `gland_size_mm`
      in that kind's medium-duty family. Metal Craft prints no part numbers on
      those pages at all, which is why the size is the identity there.

A mapping that points at a part the price book does not carry is worse than no
mapping: it quotes a model nobody can order. So a code that does not resolve
stops this script rather than landing in the master to be discovered later.

The resolved catalog code is stored alongside the printed one in
`resolved_code`, so the join is recorded rather than recomputed on every query.
For SC/DC that value is one of OUR synthetic `~` identities -- internal only,
and it must never reach a purchase order. Pricing prints the family and the
size for those.

--- band disagreement is reported, never corrected ---------------------------
Where the team's chosen gland does not contain the sheet's own diameter, that is
THEIR decision (an up-size for a thicker armour, an equipment thread they had to
match). It is loaded as given and printed as a warning. Silently "fixing" it
would overwrite the judgment this sheet exists to record.
"""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402

# Which catalog family a (kind, armour) pair must resolve into. The armour split
# is real: the weatherproof range is two different products, and their OD bands
# differ (MCW 07 is 33-37 armoured, MCW 07 UN is 33-36 unarmoured).
FAMILY = {
    ("METAL CRAFT", "SC", "armoured"): "SC MEDIUM DUTY IP55",
    ("METAL CRAFT", "SC", "unarmoured"): "SC MEDIUM DUTY IP55",
    ("METAL CRAFT", "DC", "armoured"): "DC MEDIUM DUTY IP65",
    ("METAL CRAFT", "DC", "unarmoured"): "DC MEDIUM DUTY IP65",
    ("METAL CRAFT", "WP", "armoured"): "WEATHERPROOF ARMOURED IP66",
    ("METAL CRAFT", "WP", "unarmoured"): "DC UNARMOURED WEATHERPROOF IP66",
    ("METAL CRAFT", "FLP", "armoured"): "FLAMEPROOF IIA/IIB IP66",
    # No unarmoured flameproof range exists in either book. The sheet dashes
    # that column on every unarmoured row, so this pair should never occur --
    # and if it ever does, it must fail loudly rather than resolve to something.
}


def _live(recs):
    """Catalog rows that are not superseded."""
    return [r for r in recs
            if TL.norm_text(r.get("superseded")) not in ("TRUE", "1", "YES")]


def resolve(kind, armour, gland_brand, code, size, cat_by_code, cat_by_size):
    """-> (resolved_code, catalog_row, error). Never guesses."""
    # norm_text upper-cases; the armour vocabulary is lower-case throughout the
    # master ('armoured' / 'unarmoured'), so fold it back before the lookup.
    fam = FAMILY.get((TL.norm_text(gland_brand), kind,
                      TL.norm_text(armour).lower()))
    if fam is None:
        return None, None, (f"no catalog family is defined for {gland_brand} "
                            f"{kind} {armour} -- and that combination should "
                            f"not exist")
    if code:
        hits = cat_by_code.get(TL.norm_code(code), [])
        if not hits:
            return None, None, f"code {code!r} is not in the catalog"
        infam = [h for h in hits if h.get("product_family") == fam]
        if not infam:
            got = sorted({h.get("product_family") for h in hits})
            return None, None, (f"code {code!r} exists but in {got}, not in "
                                f"the expected {fam!r}")
        return infam[0].get("product_code"), infam[0], None
    if size is not None:
        hits = cat_by_size.get((fam, TL.norm_num(size)), [])
        if not hits:
            return None, None, (f"no {fam} part at {TL.norm_num(size)} mm")
        return hits[0].get("product_code"), hits[0], None
    return None, None, "row carries neither a code nor a size"


def main(master, payload, dry_run=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    if not os.path.exists(payload):
        print(f"ERROR: payload not found: {payload}")
        return 1

    with open(payload, encoding="utf-8") as f:
        data = json.load(f)
    rows = data.get("rows", [])
    if not rows:
        print("payload has no rows")
        return 1

    catalog = _live(TL.read_sheet(master, "catalog"))
    cat_by_code, cat_by_size = {}, {}
    for r in catalog:
        cat_by_code.setdefault(TL.norm_code(r.get("product_code")), []).append(r)
        if r.get("gland_size_mm") is not None:
            key = (r.get("product_family"), TL.norm_num(r.get("gland_size_mm")))
            cat_by_size.setdefault(key, []).append(r)

    # The diameters, for the band cross-check below.
    od_by_cable = {TL.cable_sig(r): r for r in TL.read_sheet(master, "cable_od")}

    existing = TL.read_sheet(master, "gland_map")
    seen = {TL.gmap_sig(r) for r in existing}
    ids = [r.get("map_id") for r in existing]
    now = datetime.now().isoformat(timespec="seconds")

    out, dupes, errors, off_band = [], 0, [], []

    for rec in rows:
        code = rec.get("product_code")
        size = rec.get("gland_size_mm")
        resolved, crow, err = resolve(
            rec.get("gland_kind"), rec.get("armour"), rec.get("gland_brand"),
            code, size, cat_by_code, cat_by_size)
        label = (f"{TL.norm_num(rec.get('size_mm2'))}sqmm x "
                 f"{TL.norm_num(rec.get('cores'))}C {rec.get('conductor')} "
                 f"{rec.get('armour')} [{rec.get('gland_kind')}] "
                 f"{code or str(size) + 'mm'}  (sheet row {rec.get('source_row')})")
        if err:
            errors.append(f"{label}: {err}")
            continue

        # Cross-check against the diameter this same sheet gives. A miss is the
        # team's own judgment and is loaded as-is with the note attached.
        note = rec.get("notes") or ""
        od_row = od_by_cable.get(TL.cable_sig(rec))
        if od_row is not None and od_row.get("od_mm") is not None:
            od = float(od_row["od_mm"])
            lo, hi = crow.get("od_min_mm"), crow.get("od_max_mm")
            if lo is not None and hi is not None and not (lo <= od <= hi):
                off_band.append(f"{label}: OD {TL.norm_num(od)} is outside the "
                                f"{TL.norm_num(lo)}-{TL.norm_num(hi)} band of "
                                f"{resolved}")
                note = (note + "; " if note else "") + (
                    f"team's choice: {TL.norm_num(od)}mm sits outside this "
                    f"part's {TL.norm_num(lo)}-{TL.norm_num(hi)} band")

        sig = TL.gmap_sig(rec)
        if sig in seen:
            dupes += 1
            continue
        seen.add(sig)

        row = dict(rec)
        row["resolved_code"] = resolved
        row["notes"] = note
        row["map_id"] = TL.next_seq(ids, "GM")
        ids.append(row["map_id"])
        out.append(row)

    if errors:
        print(f"REFUSED: {len(errors)} row(s) do not resolve against the "
              f"catalog. Nothing was written.\n")
        for e in errors[:40]:
            print("   ", e)
        if len(errors) > 40:
            print(f"    ... and {len(errors) - 40} more")
        return 1

    if dry_run:
        print(f"DRY RUN -- would add {len(out)} rows, {dupes} already present")
    else:
        created = TL.ensure_sheet(master, "gland_map")
        if created:
            print("created the `gland_map` sheet (schema addition, additive)")
        if out:
            TL.append_rows(master, "gland_map", out)
        print(f"gland_map: +{len(out)} rows, {dupes} already present "
              f"(idempotent skip)")

    by_kind = {}
    for m in out:
        by_kind[m["gland_kind"]] = by_kind.get(m["gland_kind"], 0) + 1
    if by_kind:
        print("  per kind: " + ", ".join(f"{k} {v}" for k, v in sorted(by_kind.items())))
    print(f"  all {len(rows)} rows resolved to a live catalog part")

    if off_band:
        print(f"\n{len(off_band)} assignment(s) sit outside the chosen part's "
              f"own OD band. Loaded as the team wrote them -- reported, not "
              f"changed:")
        for o in off_band:
            print("   ", o)
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(argv[0], argv[1], dry_run="--dry-run" in argv))
