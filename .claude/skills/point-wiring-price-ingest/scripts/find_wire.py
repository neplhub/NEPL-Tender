"""Which wire, at what rate per metre.

    python find_wire.py "<master>" --size 2.5 [--family FR_LSH] [--colour R]
    python find_wire.py "<master>" --code "WSFFDN...L11X57"
    python find_wire.py "<master>" --size 1.5 --discount 58
    python find_wire.py "<master>" --families

Prints BOTH the printed coil price and the derived rate per metre, because the
coil price is what the list prints and the per-metre rate is what a point costs
against. Read-only.

**Discounts are never stored.** `--discount 58` shows the net beside the printed
figure for this query only, and says so.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def _arg(args, name, cast=str):
    if name in args:
        return cast(args[args.index(name) + 1])
    return None


def main(master, size=None, family=None, code=None, colour=None,
         discount=None, families=False, show_all=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    rows = [r for r in PW.read_sheet(master, "catalog")
            if r.get("item_class") in PW.WIRE_SHAPED
            and (show_all or not r.get("superseded"))]
    if not rows:
        print("No wire is loaded in this book yet.")
        return 1

    if families:
        seen = {}
        for r in rows:
            k = (r.get("brand"), r.get("wire_family"), r.get("coil_length_m"))
            seen.setdefault(k, []).append(r)
        print("wire families loaded:")
        for k in sorted(seen, key=lambda k: (str(k[0]), str(k[1]), k[2] or 0)):
            sizes = sorted({float(r["size_mm2"]) for r in seen[k]})
            print(f"   {k[0]:10s} {k[1]:20s} per {k[2]:.0f} m coil "
                  f"-- {len(seen[k])} sizes: "
                  f"{', '.join(str(s) for s in sizes)}")
        return 0

    if code:
        want = PW.norm_code(code)
        rows = [r for r in rows if PW.norm_code(r.get("product_code")) == want]
    if size is not None:
        rows = [r for r in rows
                if PW.norm_num(r.get("size_mm2")) == PW.norm_num(size)]
    if family:
        key = PW.norm_text(family)
        rows = [r for r in rows if PW.norm_text(r.get("wire_family")) == key]

    if not rows:
        print("No wire matches. Loaded families:")
        return main(master, families=True)

    print(f"{len(rows)} candidate(s):\n")
    for r in sorted(rows, key=lambda r: (str(r.get("wire_family")),
                                         float(r.get("size_mm2") or 0))):
        rate, rpm = r.get("rate"), r.get("rate_per_m")
        coil = r.get("coil_length_m")
        print(f"  {r.get('product_code')}   {r.get('brand')} "
              f"{r.get('wire_family')}  {r.get('size_mm2')} sq.mm")
        if rate is None:
            print("     rate         : LISTED BUT NOT PRICED in this document")
        else:
            print(f"     printed      : Rs {float(rate):,.2f} per "
                  f"{float(coil):.0f} m coil")
            print(f"     per metre    : Rs {float(rpm):,.4f}")
            if discount is not None:
                print(f"     less {float(discount):g}%  : Rs "
                      f"{PW.apply_discount(rate, discount):,.2f} per coil "
                      f"= Rs {PW.apply_discount(rpm, discount):,.4f} /m "
                      "  (NOT stored -- this query only)")
        print(f"     price basis  : {r.get('price_basis')} "
              f"(list dated {r.get('effective_date')}, "
              f"{r.get('date_basis')})")
        print(f"     colours      : {r.get('colours_available')}")
        if colour:
            sku = PW.resolve_colour_code(r.get("product_code"), colour)
            avail = (r.get("colours_available") or "").split("|")
            if sku is None:
                print(f"     colour {colour}     : not a colour code Havells "
                      "prints")
            elif PW.norm_text(colour) not in avail:
                print(f"     colour {colour}     : {sku} -- but {colour} is "
                      f"NOT offered in {r.get('wire_family')}")
            else:
                print(f"     order as     : {sku}")
        if r.get("pack_printed"):
            print(f"     packing      : {r.get('pack_printed')} per master "
                  "carton")
        print()

    print("The printed figure is the list price; nothing here is discounted "
          "unless you passed --discount.")
    print("Single-core house wire only. Multicore, armoured and control cable "
          "live in the CABLE price book, not this one.")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        args[0],
        size=_arg(args, "--size", float),
        family=_arg(args, "--family"),
        code=_arg(args, "--code"),
        colour=_arg(args, "--colour"),
        discount=_arg(args, "--discount", float),
        families="--families" in args,
        show_all="--all" in args,
    ))
