"""The ONLY sanctioned writer for the `brands` sheet.

    python upsert_brands.py "<master>" --brand "AKG" [--aliases "A.K.G|AKG PIPES"]
        [--has-list TRUE|FALSE] [--price-basis LIST_EX_GST] [--item-classes "CONDUIT"]
        [--notes "..."] [--dry-run] [--reconcile]

Hand-editing the master is forbidden. `recompute_supersede.py` refreshes a
brand's latest date, item classes and basis from the catalog -- but only for
brands that already HAVE catalog rows, so it can never introduce a brand, and it
can never maintain one with no price list. This script is that gap closed.

Only the flags you pass are changed; everything else on an existing row is left
alone. `--reconcile` adds any brand present in `catalog` but missing from
`brands`, which is how a typo'd brand name gets caught rather than hidden.
"""
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def _arg(args, name, cast=str):
    if name in args:
        return cast(args[args.index(name) + 1])
    return None


def _bool(s):
    return str(s).strip().upper() in ("TRUE", "1", "YES", "Y")


def main(master, brand=None, aliases=None, has_list=None, price_basis=None,
         item_classes=None, notes=None, dry_run=False, reconcile=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    if price_basis is not None and price_basis not in PW.PRICE_BASIS:
        print(f"ERROR: unknown price_basis {price_basis!r}, "
              f"expected one of {sorted(PW.PRICE_BASIS)}")
        return 1

    wb = openpyxl.load_workbook(master)
    bws = wb["brands"]
    bix = {c: i + 1 for i, c in enumerate(PW.SCHEMA["brands"])}

    def find(name):
        key = PW.norm_text(name)
        for r in range(2, bws.max_row + 1):
            if PW.norm_text(bws.cell(r, bix["canonical_name"]).value) == key:
                return r
        return None

    changed = []

    if brand:
        r = find(brand)
        if r is None:
            r = bws.max_row + 1
            bws.cell(r, bix["canonical_name"]).value = brand
            bws.cell(r, bix["has_price_list"]).value = False
            bws.cell(r, bix["latest_effective"]).value = ""
            changed.append(f"created {brand}")
        for col, val in (("aliases", aliases),
                         ("price_basis", price_basis),
                         ("item_classes", item_classes),
                         ("notes", notes)):
            if val is not None:
                bws.cell(r, bix[col]).value = val
                changed.append(f"{brand}.{col} = {val!r}")
        if has_list is not None:
            bws.cell(r, bix["has_price_list"]).value = _bool(has_list)
            changed.append(f"{brand}.has_price_list = {_bool(has_list)}")

    if reconcile:
        ws = wb["catalog"]
        ix = {c: i + 1 for i, c in enumerate(PW.SCHEMA["catalog"])}
        in_catalog = set()
        for r in range(2, ws.max_row + 1):
            b = ws.cell(r, ix["brand"]).value
            if b:
                in_catalog.add(str(b))
        for b in sorted(in_catalog):
            if find(b) is None:
                r = bws.max_row + 1
                bws.cell(r, bix["canonical_name"]).value = b
                bws.cell(r, bix["has_price_list"]).value = True
                bws.cell(r, bix["notes"]).value = \
                    "added by --reconcile: had catalog rows but no brands row"
                changed.append(f"reconciled {b} (had catalog rows, no "
                               "brands row -- check for a typo'd brand name)")

    if not changed:
        print("nothing to change")
        return 0
    if dry_run:
        print("--dry-run, nothing written:")
        for c in changed:
            print("   would:", c)
        return 0

    wb.save(master)
    for c in changed:
        print("  ", c)
    print(f"brands: {len(changed)} change(s) written")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or (len(args) < 2 and "--reconcile" not in args):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        args[0],
        brand=_arg(args, "--brand"),
        aliases=_arg(args, "--aliases"),
        has_list=_arg(args, "--has-list"),
        price_basis=_arg(args, "--price-basis"),
        item_classes=_arg(args, "--item-classes"),
        notes=_arg(args, "--notes"),
        dry_run="--dry-run" in args,
        reconcile="--reconcile" in args,
    ))
