"""Append special-construction loading rules from a JSON payload.

JSON payload format:
{
  "brand": "RR Kabel",
  "effective_date": "2026-05-02",
  "rows": [
    {"product_type":"LT_POWER","sheath_family":"FRLS","loading_kind":"percent",
     "loading_value":11.5,"size_min_mm2":0,"size_max_mm2":6,"cores_scope":"ALL",
     "source_ref":"p1 J) FR-LSH Outer Sheath (Power)","notes":"on base PVC rate"},
    ...
  ]
}

Adds: rule_id, ingested defaults, superseded=FALSE.
Usage: python append_loading.py "<master.xlsx>" "<payload.json>"
"""
import sys, json
import pricelib as PL


def main(master, payload_path):
    payload = json.load(open(payload_path, encoding="utf-8"))
    brand = payload.get("brand")
    eff = payload.get("effective_date")
    rows = payload["rows"]

    existing = PL.read_sheet(master, "loading_rules")
    existing_ids = [r.get("rule_id") for r in existing]
    prefix = ("".join(w[0] for w in (brand or "X").split()[:3]).upper() or "LD") + "-LD"

    records, errors = [], []
    for i, row in enumerate(rows):
        rec = dict(row)
        rec.setdefault("brand", brand)
        rec.setdefault("effective_date", eff)
        rec["loading_kind"] = rec.get("loading_kind", "percent")
        rec["superseded"] = False
        try:
            float(rec["loading_value"])
        except (TypeError, ValueError, KeyError):
            errors.append(f"row {i}: bad loading_value {rec.get('loading_value')!r}")
            continue
        rec["rule_id"] = PL.next_seq(existing_ids + [r.get("rule_id") for r in records], prefix)
        records.append(rec)

    if errors:
        print("VALIDATION ERRORS (no rows written):")
        for e in errors:
            print("  -", e)
        return 1

    n = PL.append_rows(master, "loading_rules", records) if records else 0
    print(f"loading_rules: appended {n}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
