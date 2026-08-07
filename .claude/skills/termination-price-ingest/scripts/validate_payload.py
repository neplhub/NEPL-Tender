"""Gate a catalog payload BEFORE anything is written to the master.

    python validate_payload.py "<catalog.json>"

Exits non-zero on any ERROR. Warnings are printed and do not block -- they are
things a human should eyeball, not things that are definitely wrong.

The payload contract lives in references/payload-schema.md.
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402

# Nothing in either list comes near these; a hit means a decimal point moved.
RATE_MIN, RATE_MAX = 0.10, 500_000.0
# Neither supplier makes a gland outside this span.
OD_MIN, OD_MAX = 1.0, 200.0


def main(payload_path):
    with open(payload_path, encoding="utf-8") as f:
        payload = json.load(f)

    errors, warnings = [], []

    for field in ("brand", "effective_date", "source_pdf", "rows"):
        if not payload.get(field):
            errors.append(f"payload missing required field: {field}")
    if errors:
        _report(errors, warnings)
        return 1

    eff = payload["effective_date"]
    if len(eff) != 10 or eff[4] != "-" or eff[7] != "-":
        errors.append(f"effective_date must be YYYY-MM-DD, got {eff!r}")

    rows = payload["rows"]
    seen = {}
    classes = Counter()

    for i, r in enumerate(rows):
        tag = f"row {i} ({r.get('product_code') or '<no code>'})"

        cls = r.get("item_class")
        if cls not in TL.ITEM_CLASSES:
            errors.append(f"{tag}: unknown item_class {cls!r}")
            continue
        classes[cls] += 1

        code = (r.get("product_code") or "").strip()
        if not code:
            errors.append(f"{tag}: no product_code -- use termlib.synth_code() "
                          "for parts the supplier prints without one")
            continue

        thread = r.get("thread_standard", "NA")
        if thread not in TL.THREAD_STANDARDS:
            errors.append(f"{tag}: unknown thread_standard {thread!r}")
        material = r.get("material", "NA")
        if material not in TL.MATERIALS:
            errors.append(f"{tag}: unknown material {material!r}")
        if r.get("armour_applicability", "NA") not in TL.ARMOUR_APPLICABILITY:
            errors.append(f"{tag}: bad armour_applicability "
                          f"{r.get('armour_applicability')!r}")
        if r.get("gas_group", "NA") not in TL.GAS_GROUPS:
            errors.append(f"{tag}: bad gas_group {r.get('gas_group')!r}")

        # --- the identity must be unique WITHIN the payload ---------------
        rec = dict(r, product_code_norm=TL.norm_code(code),
                   brand=payload["brand"], effective_date=eff)
        sig = TL.variant_sig(rec)
        if sig in seen:
            errors.append(f"{tag}: duplicate identity, already at row "
                          f"{seen[sig]} -- same code, thread and material")
        else:
            seen[sig] = i

        # --- price -------------------------------------------------------
        rate = r.get("rate")
        if rate is not None and rate != "":
            try:
                rate = float(rate)
            except (TypeError, ValueError):
                errors.append(f"{tag}: rate is not a number: {r.get('rate')!r}")
                rate = None
            if rate is not None and not (RATE_MIN <= rate <= RATE_MAX):
                errors.append(f"{tag}: implausible rate {rate}")
        # A blank rate is LEGAL and meaningful -- "listed but this document
        # does not price it" is a different answer from "no such part".

        # --- shape-specific spec -----------------------------------------
        lo, hi = r.get("od_min_mm"), r.get("od_max_mm")
        if cls in TL.GLAND_SHAPED:
            # A SHROUD/EARTH_TAG is sized by its parent gland, so it may carry
            # fits_code instead of a band of its own.
            has_band = lo is not None and hi is not None
            # A shroud is sized by the gland it goes on. That link is either a
            # parent part number (fits_code) or -- where the supplier prints a
            # shroud column against a gland RANGE with no part numbers at all
            # -- the gland size in mm. Either one identifies it.
            identified = (has_band or r.get("fits_code")
                          or r.get("gland_size_mm") is not None)
            if not identified:
                # A gland is normally selected by the cable OD it fits, but not
                # every range is tabulated that way: Braco's SIBG heavy-duty
                # glands are listed by ENTRY THREAD SIZE only, with no OD
                # column at all. That is the supplier's choice, not missing
                # data, so a stated thread size identifies the part too.
                if cls == "GLAND" and not r.get("thread_size"):
                    errors.append(f"{tag}: a GLAND needs an OD band or, where "
                                  "the list tabulates by thread, a thread_size")
                else:
                    warnings.append(f"{tag}: {cls} has no OD band, fits_code "
                                    "or gland_size_mm -- nothing ties it to a "
                                    "gland")
            if has_band:
                if float(lo) > float(hi):
                    errors.append(f"{tag}: OD band runs backwards {lo}-{hi}")
                if not (OD_MIN <= float(lo) and float(hi) <= OD_MAX):
                    errors.append(f"{tag}: OD band out of range {lo}-{hi}")
        elif cls in TL.LUG_SHAPED:
            if r.get("size_mm2") is None:
                warnings.append(f"{tag}: {cls} has no size_mm2")
            smax = r.get("size_max_mm2")
            if smax is not None and r.get("size_mm2") is not None \
                    and float(smax) < float(r["size_mm2"]):
                errors.append(f"{tag}: size range runs backwards "
                              f"{r['size_mm2']}-{smax}")

        if r.get("fits_code") and cls not in ("SHROUD", "EARTH_TAG"):
            warnings.append(f"{tag}: fits_code set on a {cls}")

        if TL.is_synthetic(code) and not r.get("notes"):
            warnings.append(f"{tag}: synthetic code with no note saying why")

    _report(errors, warnings)
    if not errors:
        print(f"\nOK: {len(rows)} rows, {len(classes)} item classes")
        for c, n in classes.most_common():
            print(f"   {c:<22} {n}")
        unpriced = sum(1 for r in rows if r.get("rate") in (None, ""))
        if unpriced:
            print(f"   ({unpriced} listed but unpriced -- kept on purpose)")
    return 1 if errors else 0


def _report(errors, warnings):
    if errors:
        print(f"REFUSING: {len(errors)} error(s), nothing should be written:")
        for e in errors[:40]:
            print("   ERROR:", e)
        if len(errors) > 40:
            print(f"   ... and {len(errors) - 40} more")
    if warnings:
        print(f"{len(warnings)} warning(s):")
        for w in warnings[:20]:
            print("   warn:", w)
        if len(warnings) > 20:
            print(f"   ... and {len(warnings) - 20} more")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
