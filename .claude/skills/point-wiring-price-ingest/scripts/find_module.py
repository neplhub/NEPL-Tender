"""Which switch, plate or box, and what it costs.

    python find_module.py "<master>" --class SWITCH --rating 6 --ways 1
    python find_module.py "<master>" --class COVER_PLATE --module 3M
    python find_module.py "<master>" --class BOX_METAL_FLUSH --fits 3
    python find_module.py "<master>" --code "6792 00"
    python find_module.py "<master>" --class SWITCH --rating 6 --discount 60
    python find_module.py "<master>" --classes

Named `find_module` and not `find_accessory` on purpose: in point wiring the
junction box, saddle, bend and coupler are accessories too, and they answer a
different question ("what fits 25 mm") which `find_conduit.py` owns. This tool
is the modular front of the switchboard.

`--fits N` finds a carrier whose module RANGE contains N, which is how the SOP's
"1M backbox" resolves to the printed "1/2 Module" box.

**Discounts are never stored.** `--discount` is for this query only.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def _arg(args, name, cast=str):
    if name in args:
        return cast(args[args.index(name) + 1])
    return None


def main(master, cls=None, rating=None, ways=None, module=None, fits=None,
         finish=None, code=None, discount=None, classes=False, show_all=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    rows = [r for r in PW.read_sheet(master, "catalog")
            if r.get("item_class") in PW.MODULAR_SHAPED
            and (show_all or not r.get("superseded"))]
    if not rows:
        print("No modular accessories are loaded in this book yet.")
        return 1

    if classes:
        seen = {}
        for r in rows:
            seen.setdefault(r.get("item_class"), []).append(r)
        print("modular classes loaded:")
        for c in sorted(seen, key=lambda k: -len(seen[k])):
            mods = sorted({r.get("module_size") for r in seen[c]
                           if r.get("module_size") not in (None, "NA")})
            print(f"   {c:22s} {len(seen[c]):>4}"
                  + (f"   modules: {', '.join(mods)}" if mods else ""))
        return 0

    if code:
        want = PW.norm_code(code)
        rows = [r for r in rows if PW.norm_code(r.get("product_code")) == want]
    if cls:
        key = PW.norm_text(cls)
        rows = [r for r in rows if PW.norm_text(r.get("item_class")) == key]
    if rating is not None:
        rows = [r for r in rows
                if PW.norm_num(r.get("current_rating_a")) == PW.norm_num(rating)]
    if ways is not None:
        rows = [r for r in rows
                if PW.norm_num(r.get("ways")) == PW.norm_num(ways)]
    if module:
        key = PW.norm_text(module)
        rows = [r for r in rows if PW.norm_text(r.get("module_size")) == key]
    if fits is not None:
        rows = [r for r in rows
                if r.get("module_min") is not None
                and float(r["module_min"]) <= fits <= float(r["module_max"])]
    if finish:
        key = PW.norm_text(finish)
        rows = [r for r in rows if PW.norm_text(r.get("finish")) == key]

    if not rows:
        print("Nothing matches those filters.\n")
        return main(master, classes=True)

    print(f"{len(rows)} candidate(s):\n")
    for r in sorted(rows, key=lambda r: (str(r.get("item_class")),
                                         float(r.get("module_min") or 0),
                                         str(r.get("product_code")))):
        rate = r.get("rate")
        print(f"  {r.get('product_code'):10s} {r.get('item_class'):18s} "
              f"{str(r.get('module_size')):8s} {r.get('finish')}")
        print(f"     {r.get('description')}")
        if rate is None:
            print("     rate        : LISTED BUT NOT PRICED in this document")
        else:
            print(f"     rate        : Rs {float(rate):,.2f} each")
            if discount is not None:
                print(f"     less {float(discount):g}%  : Rs "
                      f"{PW.apply_discount(rate, discount):,.2f} each"
                      "   (NOT stored -- this query only)")
        if r.get("price_basis") == "MRP_INCL_GST":
            print("     basis       : MRP, INCLUSIVE of all taxes including "
                  "GST -- this is not an ex-GST list price")
        else:
            print(f"     basis       : {r.get('price_basis')}")
        print(f"     list dated  : {r.get('effective_date')} "
              f"({r.get('date_basis')})")
        if r.get("variant_tag"):
            print(f"     variant     : {r.get('variant_tag')}")
        if r.get("pack_printed"):
            print(f"     packing     : {r.get('pack_printed')}")
        print()

    print("Legrand prices here are MRP INCLUSIVE of GST. Never apply a trade "
          "discount to them as if they were an ex-GST list price.")
    print("Myrius range only: no Arteor, no Britzy, and no MCBs, distribution "
          "boards or RCCBs are in this book.")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        args[0],
        cls=_arg(args, "--class"),
        rating=_arg(args, "--rating", float),
        ways=_arg(args, "--ways", int),
        module=_arg(args, "--module"),
        fits=_arg(args, "--fits", int),
        finish=_arg(args, "--finish"),
        code=_arg(args, "--code"),
        discount=_arg(args, "--discount", float),
        classes="--classes" in args,
        show_all="--all" in args,
    ))
