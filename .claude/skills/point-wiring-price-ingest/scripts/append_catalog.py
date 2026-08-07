"""Append extracted catalog rows into pricing/point-wiring-master.xlsx.

    python append_catalog.py "<point-wiring-master.xlsx>" "<catalog.json>"

Payload contract: references/payload-schema.md.

IDEMPOTENT. Dedupes on (brand, product_code_norm, effective_date), so re-running
an ingest adds nothing. The cable system's append_loading.py is NOT idempotent
and duplicates rules on a re-run -- that footgun is deliberately not repeated.

Note what is NOT in the dedupe key: `item_class`. It is our taxonomy, not the
supplier's, so putting it in the identity would let a reclassification on a
re-read mint a SECOND LIVE ROW for one printed code instead of superseding the
first -- a silent price doubling. spot_check.py guards it instead.

Two derived columns are computed here so nothing downstream re-derives them:
  - product_code_norm  (folds Havells' two colour-slot printings, and the
                        Legrand space, into one identity)
  - rate_per_m         (rate / coil_length_m -- what the team's calculation
                        sheet writes by hand as `=8300/180`)
"""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402

# part_id prefix per brand. Explicit entries avoid id collisions from a
# brand[:3] fallback; an unknown brand still falls back to it.
_PREFIX = {
    "HAVELLS": "HAV",
    "LEGRAND": "LEG",
    "PRECISION": "PRE",
}

# Columns copied straight through from the payload when present.
_PASSTHROUGH = [
    "item_class", "product_family", "product_code", "description",
    "size_mm2", "wire_family", "colours_available",
    "conduit_od_mm", "conduit_od2_mm", "conduit_grade", "conduit_material",
    "wall_thickness_mm", "ways", "box_style", "box_depth", "pack_region",
    "module_size", "module_min", "module_max", "finish",
    "current_rating_a", "rating_w", "pole_config", "variant_tag",
    "rate", "coil_length_m", "pack_qty", "pack_printed", "hsn_code",
    "stock_status", "source_page", "notes",
    # Added 2026-07-30 with the full books. `cores` and `pairs` identify the
    # Havells multicore and telecom cables; the three size_* columns carry the
    # geometry of everything that has no conduit OD at all (trunking, adaptable
    # and all-weather boxes, circular lids, cable ties).
    "cores", "pairs", "size_w_mm", "size_h_mm", "size_d_mm",
]

_DEFAULTS = {
    "conduit_grade": "NA",
    "conduit_material": "NA",
    "box_style": "NA",
    "box_depth": "NA",
    "pack_region": "NA",
    "module_size": "NA",
    "finish": "NA",
    "pole_config": "NA",
    "stock_status": "NA",
    "variant_tag": "",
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
    basis = payload["price_basis"]
    date_basis = payload.get("date_basis", "ASSUMED")
    source_kind = payload.get("source_kind", "PRICE_LIST_PDF")
    src = payload.get("source_pdf", "")
    rows = payload["rows"]
    if not rows:
        print("ERROR: payload has no rows")
        return 1

    existing = PW.read_sheet(master, "catalog")
    seen = {PW.variant_sig(r) for r in existing}
    ids = [r.get("part_id") for r in existing]
    prefix = _PREFIX.get(brand.upper(), brand[:3].upper())

    now = datetime.now().isoformat(timespec="seconds")
    out, skipped, bad = [], 0, []

    for r in rows:
        code = (r.get("product_code") or "").strip()
        if not code:
            bad.append("row with no product_code")
            continue
        if r.get("item_class") not in PW.ITEM_CLASSES:
            bad.append(f"{code}: unknown item_class {r.get('item_class')!r}")
            continue

        rec = {k: r.get(k, _DEFAULTS.get(k)) for k in _PASSTHROUGH}
        # An omitted field must still pick up its default, not land as None.
        for k, v in _DEFAULTS.items():
            if rec.get(k) is None:
                rec[k] = v

        uom = r.get("rate_uom", "per_piece")
        rec.update({
            "brand": brand,
            "product_code": code,
            "product_code_norm": PW.norm_code(code),
            "price_basis": basis,
            "rate_uom": uom,
            "effective_date": eff,
            "date_basis": date_basis,
            "source_kind": source_kind,
            "source_pdf": src,
            "ingested_at": now,
            "superseded": False,
            "superseded_by": None,
        })
        # Sizes go through the snappers so 1.0 and 1, or 25.0 and 25, can never
        # become two parts.
        rec["size_mm2"] = PW.snap_size(rec.get("size_mm2"))
        for f in ("conduit_od_mm", "conduit_od2_mm"):
            rec[f] = PW.snap_od(rec.get(f))
        # A blank rate is kept ON PURPOSE: "listed but this document does not
        # price it" is a different answer from "no such part".
        if rec.get("rate") == "":
            rec["rate"] = None
        # The one derived commercial figure, computed in exactly one place.
        rec["rate_per_m"] = PW.rate_per_metre(rec.get("rate"), uom,
                                              rec.get("coil_length_m"))

        sig = PW.variant_sig(rec)
        if sig in seen:
            skipped += 1
            continue
        seen.add(sig)
        rec["part_id"] = PW.next_seq(ids, prefix)
        ids.append(rec["part_id"])
        out.append(rec)

    if bad:
        print(f"REFUSING: {len(bad)} invalid rows, nothing written:")
        for b in bad[:10]:
            print("   ", b)
        return 1

    if out:
        PW.append_rows(master, "catalog", out)
    priced = sum(1 for r in out if r.get("rate") is not None)
    per_m = sum(1 for r in out if r.get("rate_per_m") is not None)
    synth = sum(1 for r in out if PW.is_synthetic(r["product_code"]))
    print(f"catalog: +{len(out)} rows ({priced} priced, {len(out) - priced} "
          f"listed-but-unpriced), {skipped} already present (idempotent skip)")
    print(f"   brand {brand}, effective {eff} ({date_basis}), "
          f"price basis {basis}")
    if per_m:
        print(f"   {per_m} rows carry a derived per-metre rate")
    if synth:
        print(f"   {synth} rows carry a synthetic code -- the supplier printed "
              "no part number for them")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
