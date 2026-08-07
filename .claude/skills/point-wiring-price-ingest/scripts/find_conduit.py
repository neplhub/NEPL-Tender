"""Which conduit or fitting fits, and what it costs.

    python find_conduit.py "<master>" --od 25 [--grade MMS] [--material PVC_FRLS]
    python find_conduit.py "<master>" --od 25 --class JUNCTION_BOX [--ways 4] [--deep]
    python find_conduit.py "<master>" --code "PRCS 25L"
    python find_conduit.py "<master>" --od 25 --discount 15
    python find_conduit.py "<master>" --classes

The pipe and its fittings share ONE question -- "what fits 25 mm" -- so they
share one tool. Read-only.

Two rules this tool holds to:

* **The grade and the material are independent.** FRLS is what the pipe is made
  of; LMS / MMS / HMS is how much mechanical stress it takes. `--grade MMS`
  returns the plain PVC *and* the FRLS medium-duty pipe, because both are MMS.
* **MS and GI metal conduit ARE in this book now** (2026-07-30). They were out
  of scope while no price list existed for them; the full 26-folio Precision
  book prices both on folio 13, so `--material GI` and `--material MS` return
  real printed rates. What is still absent is a list for BEC or AKG, the two
  brands the team's own workbook names -- a query for those says so rather
  than answering with Precision's numbers.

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


# Metal conduit itself is no longer refused -- Precision folio 13 prices it.
# What is still unanswerable is the two brands the team's own workbook names
# and no list exists for; asking for those must not be quietly answered with
# Precision's rates, which are a different maker's.
_BRANDS_WITH_NO_LIST = ("BEC", "AKG")


def main(master, od=None, grade=None, material=None, cls=None, ways=None,
         code=None, deep=False, discount=None, classes=False, show_all=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    rows = [r for r in PW.read_sheet(master, "catalog")
            if r.get("item_class") in PW.CONDUIT_SHAPED
            and (show_all or not r.get("superseded"))]
    if not rows:
        print("No conduit is loaded in this book yet.")
        return 1

    if classes:
        seen = {}
        for r in rows:
            seen.setdefault(r.get("item_class"), set()).add(
                r.get("conduit_od_mm"))
        print("conduit classes loaded:")
        for c in sorted(seen):
            ods = sorted(o for o in seen[c] if o is not None)
            print(f"   {c:16s} OD "
                  f"{', '.join(str(int(o)) for o in ods)} mm")
        print("\nNOT in this book: MS and GI metal conduit. No price list "
              "exists for BEC or AKG, so nothing here can answer for them.")
        return 0

    if material and PW.norm_text(material) in _BRANDS_WITH_NO_LIST:
        print(f"'{material}' is a BRAND this book has no price list for. The "
              "team's working figures against it (MS 106, GI 280 per metre) "
              "are not backed by any document.")
        print("Precision's own G.I. and M.S. conduit IS priced here -- query "
              "it with --material GI or --material MS -- but it is a "
              "different maker, so do not substitute it silently.")
        return 1

    if code:
        want = PW.norm_code(code)
        rows = [r for r in rows if PW.norm_code(r.get("product_code")) == want]
    if od is not None:
        rows = [r for r in rows
                if PW.norm_num(r.get("conduit_od_mm")) == PW.norm_num(od)]
    if grade:
        key = PW.norm_text(grade)
        rows = [r for r in rows if PW.norm_text(r.get("conduit_grade")) == key]
    if material:
        key = PW.norm_text(material)
        rows = [r for r in rows
                if PW.norm_text(r.get("conduit_material")) == key]
    if cls:
        key = PW.norm_text(cls)
        rows = [r for r in rows if PW.norm_text(r.get("item_class")) == key]
    if ways is not None:
        rows = [r for r in rows
                if PW.norm_num(r.get("ways")) == PW.norm_num(ways)]
    if deep:
        rows = [r for r in rows if r.get("box_depth") == "DEEP"]

    if not rows:
        print("Nothing matches those filters.")
        if deep and od is not None and float(od) > 32:
            print(f"Note: the DEEP box range stops at 32 mm -- there is no "
                  f"{od:g} mm deep box. That is the list, not a gap in the "
                  "read.")
        print()
        return main(master, classes=True)

    print(f"{len(rows)} candidate(s):\n")
    for r in sorted(rows, key=lambda r: (str(r.get("item_class")),
                                         float(r.get("conduit_od_mm") or 0),
                                         str(r.get("product_code")))):
        rate = r.get("rate")
        bits = [f"OD {r.get('conduit_od_mm')} mm"]
        if r.get("conduit_grade") not in (None, "", "NA"):
            bits.append(str(r.get("conduit_grade")))
        if r.get("conduit_material") not in (None, "", "NA"):
            bits.append(str(r.get("conduit_material")))
        if r.get("ways"):
            bits.append(f"{int(r['ways'])} way")
        if r.get("box_style") not in (None, "", "NA"):
            bits.append(str(r.get("box_style")))
        if r.get("box_depth") not in (None, "", "NA", "STANDARD"):
            bits.append(str(r.get("box_depth")))
        if r.get("conduit_od2_mm"):
            bits.append(f"reduces to {int(r['conduit_od2_mm'])} mm")
        if r.get("wall_thickness_mm"):
            bits.append(f"wall {r['wall_thickness_mm']} mm")
        if r.get("pack_region") == "NORTH_INDIA":
            bits.append("NORTH INDIA bundle")
        if r.get("variant_tag"):
            bits.append(str(r.get("variant_tag")))

        print(f"  {r.get('product_code'):14s} {r.get('item_class'):14s} "
              f"{', '.join(bits)}")
        unit = ("per metre" if r.get("rate_uom") == "per_metre" else "each")
        if rate is None:
            print("     rate        : LISTED BUT NOT PRICED in this document")
        else:
            print(f"     rate        : Rs {float(rate):,.2f} {unit}")
            if discount is not None:
                print(f"     less {float(discount):g}%  : Rs "
                      f"{PW.apply_discount(rate, discount):,.2f} {unit}"
                      "   (NOT stored -- this query only)")
        print(f"     basis       : {r.get('price_basis')} "
              f"(list dated {r.get('effective_date')}, {r.get('date_basis')})")
        if r.get("pack_printed"):
            print(f"     packing     : {r.get('pack_printed')}")
        print()

    if any(r.get("price_basis") == "RATE_UNSTATED" for r in rows):
        print("Price basis RATE_UNSTATED: this document has NO terms page at "
              "all -- all 26 folios were read -- so whether the rate is "
              "before or after GST is not stated. Do not assume either.")
    if any(r.get("conduit_material") in ("GI", "MS") for r in rows):
        print("Metal conduit shown here is PRECISION's. The team's workbook "
              "prices MS and GI against BEC and AKG, for which no list "
              "exists -- these are a different maker's rates, not those.")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        args[0],
        od=_arg(args, "--od", float),
        grade=_arg(args, "--grade"),
        material=_arg(args, "--material"),
        cls=_arg(args, "--class"),
        ways=_arg(args, "--ways", int),
        code=_arg(args, "--code"),
        deep="--deep" in args,
        discount=_arg(args, "--discount", float),
        classes="--classes" in args,
        show_all="--all" in args,
    ))
