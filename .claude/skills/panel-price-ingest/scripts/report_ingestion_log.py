"""Report which price list was loaded for which brand, and when.

    python report_ingestion_log.py "<panel-master.xlsx>" [--brand ABB]

Answers the standing question 'which price list did we use, and from what date?'
Reads the ingestion_log (one row per ingested PDF) and the catalog (live vs
superseded counts), and prints, per brand and sorted by effective_date:
  effective_date | original_filename | rows | live/superseded | archived PDF

Read-only.
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    master = argv[0]
    want_brand = None
    if "--brand" in argv:
        want_brand = argv[argv.index("--brand") + 1].strip().upper()
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1

    log = PL.read_sheet(master, "ingestion_log")
    catalog = PL.read_sheet(master, "catalog")

    # Live vs superseded catalog counts per (brand, effective_date).
    live = defaultdict(int)
    dead = defaultdict(int)
    for r in catalog:
        key = (str(r.get("brand") or "").upper(), str(r.get("effective_date") or ""))
        if str(r.get("superseded")) == "True":
            dead[key] += 1
        else:
            live[key] += 1

    by_brand = defaultdict(list)
    for row in log:
        by_brand[str(row.get("brand") or "").upper()].append(row)

    brands = sorted(by_brand)
    if want_brand:
        brands = [b for b in brands if b == want_brand]
        if not brands:
            print(f"no ingestion_log rows for brand '{want_brand}'")
            return 0

    print(f"Ingestion log -- {os.path.basename(master)}")
    print(f"{len(log)} price list(s) across {len(by_brand)} brand(s)\n")

    for b in brands:
        rows = sorted(by_brand[b], key=lambda r: str(r.get("effective_date") or ""))
        print(f"== {b} ==")
        for row in rows:
            eff = str(row.get("effective_date") or "?")
            key = (b, eff)
            l, d = live.get(key, 0), dead.get(key, 0)
            state = f"{l} live" + (f", {d} superseded" if d else "")
            print(f"  {eff}  {row.get('original_filename')}")
            print(f"            rows={row.get('catalog_rows')} adders="
                  f"{row.get('adder_rows')} [{state}] ex_gst={row.get('ex_gst')}")
            print(f"            loaded {row.get('ingested_at')} "
                  f"-> {row.get('archived_path')}")
            if row.get("notes"):
                print(f"            note: {row.get('notes')}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
