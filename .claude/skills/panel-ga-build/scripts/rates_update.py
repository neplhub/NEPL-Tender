"""rates_update.py -- the ONLY sanctioned writer for metal_rates.json.

The GA master's rates table is dated and append-only, like the price masters:
a new rate never overwrites history, it supersedes it. learn_ga.py seeds the
file once from the reference corpus and never touches it again.

Usage:
    python rates_update.py "<abs>/panels/_ga" --material AL --rate 480 \
        [--date 2026-07-16] [--source "phone quote, Hindalco dealer"]
    python rates_update.py "<abs>/panels/_ga" --list

Materials: AL, CU (busbar Rs/kg, ex-GST) and FAB_POWDER (fabrication +
powder-coating Rs/kg of enclosure).
"""

import argparse
import datetime
import json
import os
import sys

MATERIALS = ("AL", "CU", "FAB_POWDER")


def load(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def recompute_supersede(rows):
    latest = {}
    for r in rows:
        m = r["material"]
        if m not in latest or r["effective_date"] > latest[m]:
            latest[m] = r["effective_date"]
    for r in rows:
        r["superseded"] = r["effective_date"] != latest[r["material"]]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ga_dir")
    ap.add_argument("--material", choices=MATERIALS)
    ap.add_argument("--rate", type=float)
    ap.add_argument("--date", default=None, help="YYYY-MM-DD; default today")
    ap.add_argument("--source", default="team update")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    path = os.path.join(args.ga_dir, "metal_rates.json")
    rows = load(path)

    if args.list:
        for r in sorted(rows, key=lambda r: (r["material"], r["effective_date"])):
            flag = "  " if r["superseded"] else "->"
            print(f"{flag} {r['material']:11} {r['rate']:>8}  "
                  f"{r['effective_date']}  {r['source']}")
        return

    if not (args.material and args.rate):
        print("need --material and --rate (or --list)")
        sys.exit(2)
    date = args.date or datetime.date.today().isoformat()
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        print(f"bad --date {date!r}, want YYYY-MM-DD")
        sys.exit(2)
    if not (50 <= args.rate <= 5000):
        print(f"rate {args.rate} looks wrong for Rs/kg -- refusing")
        sys.exit(2)

    rows.append({"material": args.material, "rate": args.rate,
                 "effective_date": date, "source": args.source,
                 "superseded": False})
    recompute_supersede(rows)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1, ensure_ascii=False)
    print(f"appended {args.material} = {args.rate} Rs/kg w.e.f. {date} "
          f"({len(rows)} rows total)")


if __name__ == "__main__":
    main()
