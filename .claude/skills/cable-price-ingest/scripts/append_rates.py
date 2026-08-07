"""Append normalized rate rows from a JSON payload to the price master.

JSON payload format:
{
  "brand": "RR Kabel",
  "effective_date": "2026-05-02",
  "source_pdf": "pricing/price-lists/RR Kabel/RR Kabel_2026-05-02.pdf",
  "rows": [
     {"product_type":"LT_POWER","voltage_grade":"1.1kV","conductor":"Cu",
      "insulation":"XLPE","armour":"armoured","armour_type":"round_wire",
      "cores":3,"size_mm2":6,"base_rate":978,"base_sheath":"PVC_ST2",
      "source_ref":"p1 Cu Armoured","notes":""},
     ...
  ]
}

Per-row fields override the top-level brand/effective_date/source_pdf.
Adds: rate_id, rate_uom=Rs/m, ingested_at=now, superseded=FALSE.
Validation: base_rate>0, known enums. Idempotent: skips an exact duplicate
of (variant key + effective_date) that already exists in the master.

Usage: python append_rates.py "<master.xlsx>" "<payload.json>"
"""
import sys, json
from datetime import datetime
import pricelib as PL

vkey = PL.variant_sig


def main(master, payload_path):
    payload = json.load(open(payload_path, encoding="utf-8"))
    brand = payload.get("brand")
    eff = payload.get("effective_date")
    src = payload.get("source_pdf", "")
    rows = payload["rows"]

    existing = PL.read_sheet(master, "rates")
    existing_ids = [r.get("rate_id") for r in existing]
    # existing (variant key + effective_date) signatures for idempotency
    seen = set()
    for r in existing:
        seen.add(vkey(r) + (str(r.get("effective_date")),))

    prefix = "".join(w[0] for w in (brand or "X").split()[:3]).upper() or "RT"
    now = datetime.now().strftime("%Y-%m-%dT%H:%M")

    records, skipped, errors = [], 0, []
    for i, row in enumerate(rows):
        rec = dict(row)
        rec.setdefault("brand", brand)
        rec.setdefault("effective_date", eff)
        rec.setdefault("source_pdf", src)
        rec["rate_uom"] = "Rs/m"
        rec["ingested_at"] = now
        rec["superseded"] = False
        rec["superseded_by"] = ""

        # validation
        try:
            if float(rec.get("base_rate")) <= 0:
                raise ValueError("base_rate<=0")
        except (TypeError, ValueError):
            errors.append(f"row {i}: bad base_rate {rec.get('base_rate')!r}")
            continue
        if rec.get("product_type") not in PL.PRODUCT_TYPES:
            errors.append(f"row {i}: bad product_type {rec.get('product_type')!r}")
            continue
        if rec.get("conductor") not in PL.CONDUCTORS:
            errors.append(f"row {i}: bad conductor {rec.get('conductor')!r}")
            continue
        if rec.get("armour") not in PL.ARMOURS:
            errors.append(f"row {i}: bad armour {rec.get('armour')!r}")
            continue

        sig = vkey(rec) + (str(rec.get("effective_date")),)
        if sig in seen:
            skipped += 1
            continue
        seen.add(sig)
        rec["rate_id"] = PL.next_seq(existing_ids + [r.get("rate_id") for r in records], prefix)
        records.append(rec)

    if errors:
        print("VALIDATION ERRORS (no rows written):")
        for e in errors:
            print("  -", e)
        return 1

    n = PL.append_rows(master, "rates", records) if records else 0
    print(f"rates: appended {n}, skipped {skipped} duplicate(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
