"""Look up the lugs / terminals that fit a conductor size, and what they cost.

    python find_lug.py "<termination-master.xlsx>" --size 70
    python find_lug.py "<master>" --size 70 --hole 10.2
    python find_lug.py "<master>" --size 70 --class LUG_TUBE
    python find_lug.py "<master>" --code "CT-16"
    python find_lug.py "<master>" --classes            # list the classes
    python find_lug.py "<master>" --size 70 --discount 45     # net at 45% off

READ-ONLY. A query helper over the ingested price book, not the pricing step.

**It will not pick one answer, and that is the point.** Size plus bolt hole does
NOT identify a lug: at 1.5 sq.mm with a 4.2 mm hole Braco lists R-003, R-049 and
R-004 at three different prices, and the catalogue number is the only real
identity. Choosing between them -- ring vs fork vs tube, insulated or not,
standard or long barrel -- is an engineering call on the job, not arithmetic.

No discount is applied unless you pass one. Trade terms are NOT stored -- they
move per job and per negotiation, and a stale stored discount would quote a
wrong net price with full confidence. `--discount 45` shows list and net side
by side; without it you get list price only.
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402


def main(master, size=None, hole=None, code=None, cls=None, brand=None,
         list_classes=False, discount=None):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1

    rows = [r for r in TL.read_sheet(master, "catalog")
            if not r.get("superseded")]
    lugs = [r for r in rows if r.get("item_class") in TL.LUG_SHAPED]

    if list_classes:
        by = defaultdict(int)
        for r in lugs:
            by[r["item_class"]] += 1
        print(f"{len(lugs)} lug / terminal parts in the book:\n")
        for k in sorted(by):
            print(f"   {k:<24} {by[k]}")
        return 0

    if code:
        want = TL.norm_code(code)
        hits = [r for r in lugs if TL.norm_code(r["product_code"]) == want]
        if not hits:
            print(f"No lug with code {code!r} in the book.")
            return 1
    else:
        hits = [r for r in lugs
                if r.get("size_mm2") is not None
                and _fits(size, r.get("size_mm2"), r.get("size_max_mm2"))]
        if hole is not None:
            hits = [r for r in hits
                    if r.get("hole_dia_mm") is not None
                    and abs(float(r["hole_dia_mm"]) - hole) < 0.05]
    if cls:
        hits = [r for r in hits
                if TL.norm_text(r.get("item_class")) == TL.norm_text(cls)]
    if brand:
        hits = [r for r in hits
                if TL.norm_text(r.get("brand")) == TL.norm_text(brand)]

    if not hits:
        print("Nothing in the book matches those filters.")
        print("Only ingested brands are searchable -- check "
              "report_ingestion_log.py before concluding a part does not exist.")
        return 1

    groups = defaultdict(list)
    for r in hits:
        groups[(r["brand"], r["item_class"], r.get("product_family") or "")] \
            .append(r)

    header = f"size {size} sq.mm" if size is not None else f"code {code}"
    if hole is not None:
        header += f", {hole} mm hole"
    print(f"{len(hits)} part(s) for {header}, in "
          f"{len(groups)} famil{'y' if len(groups) == 1 else 'ies'}:\n")

    for (b, icls, fam), items in sorted(groups.items()):
        print(f"  {b}  {icls}  --  {fam}")
        for r in sorted(items, key=lambda r: (r.get("hole_dia_mm") or 0,
                                              r.get("rate") or 0)):
            spec = []
            if r.get("hole_dia_mm") is not None:
                spec.append(f"hole {r['hole_dia_mm']}")
            if r.get("length_mm") is not None:
                spec.append(f"len {r['length_mm']}")
            if r.get("size_max_mm2") is not None:
                spec.append(f"range {r['size_mm2']}-{r['size_max_mm2']}")
            net = (f"   net {float(r['rate']) * (1 - discount / 100.0):>9,.2f}"
                   if discount and r.get("rate") is not None else "")
            print(f"       {str(r['product_code']):<14}"
                  f" Rs {r.get('rate'):>9,.2f}{net}   {', '.join(spec)}")
        print()

    if discount:
        print(f"Net is list less {discount:g}%. The discount was supplied for "
              "this query and is NOT stored.")
    else:
        print("All figures are PRINTED LIST PRICES. Pass --discount <pct> to "
              "see net.")
    if code is None and len(hits) > 1:
        print("Size and hole do NOT identify a lug -- several parts share them "
              "at different prices. Pick on type and duty, then quote the "
              "catalogue number.")
    return 0


def _fits(size, smin, smax):
    if size is None:
        return True
    try:
        size = float(size)
        smin = float(smin)
    except (TypeError, ValueError):
        return False
    if smax in (None, ""):
        return abs(smin - size) < 1e-9
    return smin - 1e-9 <= size <= float(smax) + 1e-9


def _arg(args, name, cast=str):
    if name in args:
        return cast(args[args.index(name) + 1])
    return None


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or ("--size" not in args and "--code" not in args
                    and "--classes" not in args):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        args[0],
        size=_arg(args, "--size", float),
        hole=_arg(args, "--hole", float),
        code=_arg(args, "--code"),
        cls=_arg(args, "--class"),
        brand=_arg(args, "--brand"),
        list_classes="--classes" in args,
        discount=_arg(args, "--discount", float),
    ))
