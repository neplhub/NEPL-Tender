"""Append extracted catalog rows into pricing/termination-master.xlsx.

    python append_catalog.py "<termination-master.xlsx>" "<catalog.json>"

Payload contract: references/payload-schema.md.

IDEMPOTENT. Dedupes on (brand, item_class, product_code_norm, thread_standard,
material, effective_date), so re-running an ingest adds nothing. The cable
system's append_loading.py is NOT idempotent and duplicates rules on a re-run
-- that footgun is deliberately not repeated here.

Run validate_payload.py first; this script re-checks the few invariants that
would corrupt the book, but it is not the gate.
"""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402

# part_id prefix per brand. Explicit entries avoid id collisions from a
# brand[:3] fallback; unknown brands still fall back to it.
_PREFIX = {
    "METAL CRAFT": "MCI",
    "BRACO": "BRC",
}

# Columns copied straight through from the payload when present.
_PASSTHROUGH = [
    "item_class", "product_family", "product_code", "description",
    "size_mm2", "size_max_mm2", "hole_dia_mm", "length_mm",
    "od_min_mm", "od_max_mm", "thread_standard", "thread_size",
    "gland_size_mm", "material", "armour_applicability", "protection_ip",
    "gas_group", "fits_code", "rate", "pack_per_box", "source_page", "notes",
]

_DEFAULTS = {
    "thread_standard": "NA",
    "material": "NA",
    "armour_applicability": "NA",
    "gas_group": "NA",
    "rate_uom": "per_piece",
    "notes": "",
}


def main(master, payload_path):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    with open(payload_path, encoding="utf-8") as f:
        payload = json.load(f)

    brand = payload["brand"]
    eff = payload["effective_date"]
    src = payload.get("source_pdf", "")
    rows = payload["rows"]
    if not rows:
        print("ERROR: payload has no rows")
        return 1

    existing = TL.read_sheet(master, "catalog")
    seen = {TL.variant_sig(r) for r in existing}
    ids = [r.get("part_id") for r in existing]
    prefix = _PREFIX.get(brand.upper(), brand[:3].upper())

    now = datetime.now().isoformat(timespec="seconds")
    out, skipped, bad = [], 0, []

    for r in rows:
        code = (r.get("product_code") or "").strip()
        if not code:
            bad.append("row with no product_code")
            continue
        if r.get("item_class") not in TL.ITEM_CLASSES:
            bad.append(f"{code}: unknown item_class {r.get('item_class')!r}")
            continue

        rec = {k: r.get(k, _DEFAULTS.get(k)) for k in _PASSTHROUGH}
        rec.update({
            "brand": brand,
            "product_code": code,
            "product_code_norm": TL.norm_code(code),
            "rate_uom": r.get("rate_uom", "per_piece"),
            "effective_date": eff,
            "source_pdf": src,
            "ingested_at": now,
            "superseded": False,
            "superseded_by": None,
        })
        # Sizes go through snap_size so 1.0 and 1 can never become two parts.
        for f in ("size_mm2", "size_max_mm2"):
            rec[f] = TL.snap_size(rec.get(f))
        # A blank rate is kept ON PURPOSE: "listed but this document does not
        # price it" is a different answer from "no such part".
        if rec.get("rate") == "":
            rec["rate"] = None

        sig = TL.variant_sig(rec)
        if sig in seen:
            skipped += 1
            continue
        seen.add(sig)
        rec["part_id"] = TL.next_seq(ids, prefix)
        ids.append(rec["part_id"])
        out.append(rec)

    if bad:
        print(f"REFUSING: {len(bad)} invalid rows, nothing written:")
        for b in bad[:10]:
            print("   ", b)
        return 1

    if out:
        TL.append_rows(master, "catalog", out)
    priced = sum(1 for r in out if r.get("rate") is not None)
    synth = sum(1 for r in out if TL.is_synthetic(r["product_code"]))
    print(f"catalog: +{len(out)} rows ({priced} priced, {len(out) - priced} "
          f"listed-but-unpriced), {skipped} already present (idempotent skip)")
    if synth:
        print(f"   {synth} rows carry a synthetic code -- the supplier printed "
              "no part number for them")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
