"""Which list, which date -- read the ingestion log and the live brand state.

    python report_ingestion_log.py "<termination-master.xlsx>"

Answers the only question anyone asks of the log: for each brand, what is the
newest price list we hold, when did it take effect, and how much of it is
actually priced.
"""
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402


def main(master):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1

    log = TL.read_sheet(master, "ingestion_log")
    cat = TL.read_sheet(master, "catalog")
    live = [r for r in cat if not r.get("superseded")]

    print(f"{len(log)} ingest(s), {len(cat)} catalog rows "
          f"({len(live)} live)\n")

    if not log:
        print("Nothing ingested yet.")
        return 0

    per_brand = defaultdict(list)
    for r in log:
        per_brand[r.get("brand")].append(r)

    for brand in sorted(per_brand):
        entries = sorted(per_brand[brand],
                         key=lambda r: str(r.get("effective_date") or ""))
        newest = entries[-1]
        bl = [r for r in live if r.get("brand") == brand]
        priced = sum(1 for r in bl if r.get("rate") is not None)
        classes = Counter(r.get("item_class") for r in bl)

        print(f"{brand}")
        print(f"   newest list : {newest.get('effective_date')} "
              f"({newest.get('original_filename')})")
        print(f"   archived    : {newest.get('archived_path')}")
        print(f"   live parts  : {len(bl)}  ({priced} priced, "
              f"{len(bl) - priced} listed-unpriced)")
        print(f"   covers      : {', '.join(sorted(classes))}")
        print(f"   ex-GST      : {newest.get('ex_gst')}")
        if newest.get("notes"):
            print(f"   notes       : {newest.get('notes')}")
        if len(entries) > 1:
            older = ", ".join(str(e.get("effective_date")) for e in entries[:-1])
            print(f"   history     : {len(entries) - 1} older list(s): {older}")
        print()

    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
