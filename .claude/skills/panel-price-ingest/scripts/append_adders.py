"""Append trip-unit adder rules into panels/panel-master.xlsx.

    python append_adders.py "<panel-master.xlsx>" "<adders.json>"

The ENW ACB tables print only the base 6S / 2S trip variants and publish every
other variant as arithmetic ("replace 6S by 6A ... Add Rs 13,930"). Without these
rules no real ACB in a BOM can be priced, because BOMs specify the metering trip
units (6A / 6E), not the base one.

IDEMPOTENT -- dedupes on (family, base_suffix, target_suffix, effective_date).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402


def main(master, payload_path):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    with open(payload_path, encoding="utf-8") as f:
        payload = json.load(f)

    eff = payload["effective_date"]
    existing = PL.read_sheet(master, "adders")
    seen = {PL.adder_sig(r) for r in existing}
    ids = [r.get("adder_id") for r in existing]

    out, skipped = [], 0
    for r in payload["rows"]:
        rec = {
            "family": r["family"],
            "base_suffix": r["base_suffix"],
            "target_suffix": r["target_suffix"],
            "operation": r["operation"],
            "amount": r["amount"],
            "effective_date": eff,
            "source_page": r.get("source_page"),
            "notes": r.get("notes", ""),
        }
        sig = PL.adder_sig(rec)
        if sig in seen:
            skipped += 1
            continue
        seen.add(sig)
        rec["adder_id"] = PL.next_seq(ids, "ADD")
        ids.append(rec["adder_id"])
        out.append(rec)

    if out:
        PL.append_rows(master, "adders", out)
    print(f"adders: +{len(out)} rules, {skipped} already present "
          f"(idempotent skip)")
    for r in out:
        sign = "+" if r["operation"] == "ADD" else "-"
        print(f"   {r['base_suffix']} -> {r['target_suffix']}: "
              f"{sign}Rs {r['amount']:,.0f}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
