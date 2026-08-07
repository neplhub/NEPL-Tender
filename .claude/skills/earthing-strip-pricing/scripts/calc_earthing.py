"""calc_earthing.py -- a description in, the final rate out, with the working
shown so it can be checked at a glance.

    python calc_earthing.py "<master>" --desc "50 X 6mm Cu. Earthing Strip"
    python calc_earthing.py "<master>" --desc "..." --qty 2600
    python calc_earthing.py "<master>" --desc "..." --qty 450 --basis KG
    python calc_earthing.py "<master>" --desc "..." --rate-per-kg 1500
    python calc_earthing.py "<master>" --desc "..." --as-of 2026-06-01
    python calc_earthing.py "<master>" --anchors

  --basis KG      quoted by weight: no formula is run, the per-kg rate IS the
                  rate, and --qty is read as kilos.
  --rate-per-kg   a what-if. Nothing is written to the book, and the answer
                  says the figure did not come from it.
  --as-of         reproduce an older quote at the rate that was in force then.
  --anchors       re-derive the team's own four rows and check them.

Writes nothing, ever.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earthlib as EL  # noqa: E402
import earthprice as EP  # noqa: E402

# The team's own calculation sheet, re-derived from its descriptions alone.
# Pinned to the date those rates were in force, so a later rate change cannot
# turn this gate red for the wrong reason.
ANCHOR_AS_OF = "2026-07-27"
ANCHORS = [
    ("50 X 6mm Cu. Earthing Strip", 2.7, 3780.0),
    ("25 X 3mm HDGI Earthing Strip", 0.6, 51.0),
    ("40 X 6mm Cu. Earthing Strip", 2.16, 3024.0),
    ("125 X 8mm GI Earthing Strip", 8.0, 680.0),
]


def _arg(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def _money(v):
    try:
        return f"Rs {float(v):,.2f}"
    except (TypeError, ValueError):
        return str(v)


def _override_rate(book, rate):
    """A what-if rate for every material, in memory only."""
    out = dict(book)
    out["rates"] = [dict(r, rate_per_kg=rate, superseded="FALSE",
                         effective_date="(not from the book)",
                         source="--rate-per-kg, supplied on the command line")
                    for r in book["rates"]]
    return out


def run_anchors(book):
    print("Gate 2 -- the team's own calculation sheet, re-derived from the "
          "descriptions alone")
    print(f"(at the rates in force on {ANCHOR_AS_OF})")
    print("-" * 74)
    bad = 0
    for desc, want_kg, want_rate in ANCHORS:
        v = EP.price_row(desc, "Mtr", None, None, book, as_of=ANCHOR_AS_OF)
        got_kg = v.get("kg_per_m")
        got_rate = v.get("final_rate")
        ok = (got_kg == want_kg and got_rate == want_rate)
        bad += 0 if ok else 1
        print(f"  {'OK  ' if ok else 'FAIL'} {desc:34} "
              f"{EL.norm_num(got_kg):>6} Kg/Mtr  {_money(got_rate):>14}"
              + ("" if ok else
                 f"   want {EL.norm_num(want_kg)} Kg/Mtr {_money(want_rate)}"))
    print("-" * 74)
    print(f"{len(ANCHORS) - bad}/{len(ANCHORS)} anchors reproduced")
    return 1 if bad else 0


def main(master, argv):
    book = EL.load_book(master)

    if "--anchors" in argv:
        return run_anchors(book)

    desc = _arg(argv, "--desc")
    if not desc:
        print("need --desc \"<description>\" (or --anchors)")
        return 2

    what_if = _arg(argv, "--rate-per-kg")
    if what_if:
        book = _override_rate(book, float(what_if))

    basis = _arg(argv, "--basis")
    as_of = _arg(argv, "--as-of")
    qty = _arg(argv, "--qty")
    uom = "Kg" if (basis and EL.norm_text(basis).startswith("K")) else "Mtr"

    v = EP.price_row(desc, uom, qty, None, book, job_basis=basis, as_of=as_of)

    print()
    print(desc.strip())
    print("=" * min(74, max(30, len(desc.strip()))))

    if v["status"] != "PRICED":
        print(f"  {v['status']}: {v['basis']}")
        print()
        return 0 if v["status"] == "N/A" else 1

    print(f"  Material        {v['material']}  "
          f"(density factor {v['density']})")
    print(f"  Rate            Rs {EL.norm_num(v['rate_kg'])} per Kg")
    print(f"  Weight          {EL.norm_num(v['kg_per_m'])} Kg per Mtr")
    print(f"  FINAL RATE      {_money(v['final_rate'])} per "
          f"{'Kg' if v['uom'] == 'Rs/Kg' else 'Mtr'}")

    if qty:
        try:
            q = float(qty)
        except ValueError:
            q = None
        if q is not None:
            unit = "Kg" if v["uom"] == "Rs/Kg" else "Mtr"
            print()
            qlabel = f"{EL.norm_num(q)} {unit}"
            print(f"  {qlabel:<15} = {_money(v['final_rate'] * q)}")
            if unit == "Mtr":
                print(f"  {'total weight':<15} = "
                      f"{EL.norm_num(round(v['kg_per_m'] * q, 2))} Kg")

    print()
    print(f"  Confidence      {v['confidence']}")
    for frag in v["basis"].split(" · "):
        print(f"                  {frag}")
    if what_if:
        print(f"\n  NOTE: priced at Rs {EL.norm_num(what_if)}/Kg supplied on "
              "the command line. Nothing was written to the book.")
    print("\n  Ex-GST. Freight extra.")
    print()
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(a[0], a))
