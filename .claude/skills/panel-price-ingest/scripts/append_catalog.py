"""Append extracted catalog rows into panels/panel-master.xlsx.

    python append_catalog.py "<panel-master.xlsx>" "<catalog.json>"

Payload (as written by extract_schneider.py):
    {"brand": "SCHNEIDER", "effective_date": "YYYY-MM-DD",
     "source_pdf": "...", "rows": [ {model, mrp, rating_a, poles, ...}, ... ]}

IDEMPOTENT. Dedupes on (brand, model_norm, pole_variant, effective_date), so
re-running an ingest adds nothing. The cable system's append_loading.py is NOT
idempotent and duplicates rules on a re-run -- that footgun is deliberately not
repeated here.
"""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402

# Catalog-id prefix per brand. Explicit entries avoid two hazards of the
# brand[:3] fallback: id collisions (SIEMENS/SUBODHAN both -> 'SUB') and the '&'
# glyph from names like 'L&K'. Unknown brands still fall back to brand[:3].upper().
_PREFIX = {
    "SCHNEIDER": "SCH",
    "ABB": "ABB",
    "LEGRAND": "LEG",
    "SIEMENS": "SIE",
    "LAURITZ KNUDSEN": "LNK",
    "ELMEASURE": "ELM",
    "EPCOS": "EPC",
    "TEKNIC": "TEK",
    "FUSE": "FUS",
    "EXCEL": "EXC",
    "SUBODHAN": "SUB",
}


def main(master, payload_path):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    with open(payload_path, encoding="utf-8") as f:
        payload = json.load(f)

    brand = payload.get("brand", "SCHNEIDER")
    eff = payload["effective_date"]
    src = payload.get("source_pdf", "")
    rows = payload["rows"]
    if not rows:
        print("ERROR: payload has no rows")
        return 1

    existing = PL.read_sheet(master, "catalog")
    seen = {PL.catalog_sig(r) for r in existing}
    ids = [r.get("catalog_id") for r in existing]
    prefix = _PREFIX.get(brand.upper(), brand[:3].upper())

    now = datetime.now().isoformat(timespec="seconds")
    out, skipped, bad = [], 0, []

    for r in rows:
        model = (r.get("model") or "").strip()
        if not model:
            bad.append("row with no model")
            continue
        mrp = r.get("mrp")
        if mrp is not None and not (0 < float(mrp) < 50_000_000):
            bad.append(f"{model}: implausible mrp {mrp}")
            continue

        rec = {
            "brand": brand,
            "price_list": (r.get("family") or "")[:120],
            "family": (r.get("family") or "")[:120],
            "frame": r.get("frame"),
            "model": model,
            "model_norm": PL.norm_model(model),
            "description": (r.get("description") or "")[:200],
            "mrp": mrp,
            "uom": r.get("uom", "Rs/no"),
            "pole_variant": r.get("pole_variant") or "",
            "rating_a": r.get("rating_a"),
            "poles": r.get("poles"),
            "icu_ka": r.get("icu_ka"),
            "trip_type": r.get("trip_type"),
            # Adjustable vs fixed overload: the only thing separating LV525343
            # (Rs 53,380) from LV525343FT (Rs 45,240).
            "trip_setting": r.get("trip_setting"),
            "col_label": r.get("col_label"),
            "curve": r.get("curve"),
            "voltage": r.get("voltage"),
            "operation": r.get("operation"),
            "trip_unit": r.get("trip_unit"),
            "effective_date": eff,
            "source_pdf": src,
            "source_page": r.get("source_page"),
            "ingested_at": now,
            "superseded": False,
            "superseded_by": None,
            # 'On Request' / dash rows are kept ON PURPOSE: the engine must be
            # able to say "this part exists but this list does not price it",
            # which is a different answer from "no such part".
            "notes": r.get("notes", ""),
        }
        sig = PL.catalog_sig(rec)
        if sig in seen:
            skipped += 1
            continue
        seen.add(sig)
        rec["catalog_id"] = PL.next_seq(ids, prefix)
        ids.append(rec["catalog_id"])
        out.append(rec)

    if bad:
        print(f"REFUSING: {len(bad)} invalid rows, nothing written:")
        for b in bad[:10]:
            print("   ", b)
        return 1

    if out:
        PL.append_rows(master, "catalog", out)
    priced = sum(1 for r in out if r["mrp"] is not None)
    print(f"catalog: +{len(out)} rows ({priced} priced, {len(out) - priced} "
          f"listed-but-unpriced), {skipped} already present (idempotent skip)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
