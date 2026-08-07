"""Find the NON-single-core Havells cables. Read-only.

    python find_cable.py "<master>" --cores 3 --size 2.5
    python find_cable.py "<master>" --pairs 10
    python find_cable.py "<master>" --class CABLE_LAN
    python find_cable.py "<master>" --classes
    python find_cable.py "<master>" --code WSMFDSKG31X5 [--discount 40]

Separate from `find_wire.py` ON PURPOSE, and the split is the point of it.
A point-wiring lookup for "2.5 sq.mm wire" must return the single-core house
wire at Rs 73.11 a metre, never the 3-core sheathed cable at Rs 225.76 -- a 3x
error that would look entirely plausible on a costing sheet. `find_wire.py`
searches WIRE_SHAPED and this searches CABLE_SHAPED; neither can return the
other's rows.

These arrived on 2026-07-30 with the full 8-page Havells list. The 2-page
extract carried single-core only, which is why the book's schema said "single
core only" and had no `cores` column -- that stopped being true rather than
having been wrong.

Note the price basis: Havells' terms page states its LIST PRICES INCLUDE GST.
Every figure printed here is therefore tax-inclusive, and a trade discount off
it recovers less than the same percentage off an ex-tax figure.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402

_LABEL = {
    "WIRE_MULTICORE": "multicore round sheathed flexible, 2-19 core",
    "CABLE_SUBMERSIBLE": "flat 3-core submersible",
    "CABLE_TELECOM": "telecom switchboard, sized by PAIRS",
    "CABLE_COAXIAL": "co-axial TV / CCS co-axial",
    "CABLE_CCTV": "CCTV 3+1 and 4+1",
    "CABLE_SPEAKER": "twin-core speaker",
    "CABLE_LAN": "UTP Cat-6 LAN",
}


def main(master, cores=None, size=None, pairs=None, cls=None, code=None,
         discount=None, classes=False, show_all=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    rows = [r for r in PW.read_sheet(master, "catalog")
            if r.get("item_class") in PW.CABLE_SHAPED
            and (show_all or not r.get("superseded"))]
    if not rows:
        print("No multicore / telecom / coax cable is loaded in this book.")
        return 1

    if classes:
        seen = {}
        for r in rows:
            seen.setdefault(r.get("item_class"), 0)
            seen[r["item_class"]] += 1
        print("cable classes loaded (NOT single-core -- see find_wire.py):")
        for c in sorted(seen):
            print(f"   {c:20s} {seen[c]:3d}  {_LABEL.get(c, '')}")
        return 0

    if code:
        want = PW.norm_code(code)
        rows = [r for r in rows if PW.norm_code(r.get("product_code")) == want]
    if cls:
        rows = [r for r in rows
                if str(r.get("item_class")) == cls.strip().upper()]
    if cores is not None:
        rows = [r for r in rows
                if PW.norm_num(r.get("cores")) == PW.norm_num(cores)]
    if size is not None:
        rows = [r for r in rows
                if PW.norm_num(r.get("size_mm2")) == PW.norm_num(size)]
    if pairs is not None:
        rows = [r for r in rows
                if PW.norm_num(r.get("pairs")) == PW.norm_num(pairs)]

    if not rows:
        print("No cable matches. Try --classes to see what is loaded.")
        print("Single-core house wire is a different tool: find_wire.py")
        return 1

    print(f"{len(rows)} candidate(s):\n")
    for r in sorted(rows, key=lambda x: (str(x.get("item_class")),
                                         x.get("cores") or 0,
                                         x.get("pairs") or 0,
                                         x.get("size_mm2") or 0)):
        bits = []
        if r.get("cores"):
            bits.append(f"{int(r['cores'])} core")
        if r.get("pairs"):
            bits.append(f"{int(r['pairs'])} pair")
        if r.get("size_mm2"):
            bits.append(f"{r['size_mm2']} sq.mm")
        print(f"  {r.get('product_code'):16s} {r.get('brand')} "
              f"{r.get('item_class')}  {', '.join(bits)}")
        print(f"     {r.get('description')}")
        coil = r.get("coil_length_m")
        print(f"     printed      : Rs {float(r['rate']):,.2f} per "
              f"{float(coil):.0f} m coil" if coil else
              f"     printed      : Rs {float(r['rate']):,.2f}")
        if r.get("rate_per_m") is not None:
            print(f"     per metre    : Rs {float(r['rate_per_m']):.4f}")
        print(f"     price basis  : {r.get('price_basis')} "
              f"(list dated {r.get('effective_date')}, "
              f"{r.get('date_basis')})")
        if discount is not None and r.get("rate") is not None:
            net = PW.apply_discount(float(r["rate"]), float(discount))
            per_m = (net / float(coil)) if coil else None
            print(f"     less {float(discount):g}%   : Rs {net:,.2f}"
                  + (f"  =  Rs {per_m:.4f} per metre" if per_m else ""))
        print()

    if discount is not None:
        print(f"The {float(discount):g}% is YOURS for this query only -- no "
              "discount is stored in this book, ever.")
    if any(r.get("price_basis") == "LIST_INCL_GST" for r in rows):
        print("Havells' list prices INCLUDE GST (its terms page says so). "
              "A discount off these recovers less than the same percentage "
              "off an ex-tax figure -- do not treat them as ex-GST.")
    print("Single-core house wire is NOT here: use find_wire.py. Armoured and "
          "control cable belong to the CABLE price book, a different "
          "category.")
    return 0


def _opt(name, cast=str):
    if name in sys.argv:
        return cast(sys.argv[sys.argv.index(name) + 1])
    return None


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        args[0], cores=_opt("--cores", int), size=_opt("--size", float),
        pairs=_opt("--pairs", int), cls=_opt("--class"), code=_opt("--code"),
        discount=_opt("--discount", float), classes="--classes" in sys.argv,
        show_all="--all" in sys.argv))
