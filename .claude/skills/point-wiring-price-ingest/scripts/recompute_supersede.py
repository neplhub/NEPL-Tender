"""Recompute the superseded flags on the catalog, and refresh `brands`.

    python recompute_supersede.py "<point-wiring-master.xlsx>"

Append-only history: when a newer price list is ingested, the older rows for the
same part stay in the sheet but are marked superseded, pointing at the row that
replaced them. Any future pricing engine only ever reads non-superseded rows.

The grouping key is pwlib.VARIANT_KEY -- brand and product code, but NOT the
date. It deliberately excludes `item_class`: grouping on our own taxonomy would
mean a reclassification stops one row superseding the other, leaving two live
prices for one printed code.
"""
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def main(master):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1

    wb = openpyxl.load_workbook(master)
    ws = wb["catalog"]
    cols = PW.SCHEMA["catalog"]
    ix = {c: i + 1 for i, c in enumerate(cols)}

    groups = {}
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, ix["part_id"]).value is None:
            continue
        rec = {k: ws.cell(r, ix[k]).value for k in PW.VARIANT_KEY}
        groups.setdefault(PW.variant_sig(rec, PW.VARIANT_KEY), []).append(r)

    superseded = 0
    for _key, rows in groups.items():
        rows.sort(
            key=lambda r: (
                str(ws.cell(r, ix["effective_date"]).value or ""),
                str(ws.cell(r, ix["ingested_at"]).value or ""),
            ),
            reverse=True,
        )
        winner = rows[0]
        ws.cell(winner, ix["superseded"]).value = False
        ws.cell(winner, ix["superseded_by"]).value = None
        win_id = ws.cell(winner, ix["part_id"]).value
        for r in rows[1:]:
            ws.cell(r, ix["superseded"]).value = True
            ws.cell(r, ix["superseded_by"]).value = win_id
            superseded += 1

    # --- keep `brands` honest about what is actually loaded --------------
    # Never hand-maintained: latest date, item classes and price basis are all
    # read back out of the catalog. A brand with no catalog rows is left alone,
    # which is how a make with no price list stays visibly listless.
    bws = wb["brands"]
    bcols = PW.SCHEMA["brands"]
    bix = {c: i + 1 for i, c in enumerate(bcols)}
    latest, classes, bases = {}, {}, {}
    for r in range(2, ws.max_row + 1):
        b = ws.cell(r, ix["brand"]).value
        if not b:
            continue
        d = str(ws.cell(r, ix["effective_date"]).value or "")
        latest[b] = max(latest.get(b, ""), d)
        classes.setdefault(b, set()).add(ws.cell(r, ix["item_class"]).value)
        bases.setdefault(b, set()).add(ws.cell(r, ix["price_basis"]).value)
    for r in range(2, bws.max_row + 1):
        name = bws.cell(r, bix["canonical_name"]).value
        if name in latest:
            bws.cell(r, bix["latest_effective"]).value = latest[name]
            bws.cell(r, bix["has_price_list"]).value = True
            bws.cell(r, bix["item_classes"]).value = "|".join(
                sorted(c for c in classes[name] if c))
            bws.cell(r, bix["price_basis"]).value = "|".join(
                sorted(b for b in bases[name] if b))

    wb.save(master)
    print(f"catalog: {len(groups)} distinct parts, "
          f"{superseded} rows marked superseded")
    for b in sorted(latest):
        mixed = " MIXED BASIS" if len(bases[b]) > 1 else ""
        print(f"   {b}: latest list {latest[b]}, "
              f"{len(classes[b])} item classes, "
              f"{'|'.join(sorted(bases[b]))}{mixed}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
