"""Recompute supersession flags on `rates` and refresh the `brands` sheet.

For each variant key (brand|product_type|grade|conductor|insulation|armour|
cores|size), the row with the latest effective_date wins (ingested_at breaks
ties). Winners get superseded=FALSE; all older rows superseded=TRUE with
superseded_by=<winner rate_id>.

Then `brands` is refreshed: every brand present in rates gets has_price_list=
TRUE and latest_effective=max effective_date. Existing alias/column_prefix
entries are preserved; new brands are added with sensible defaults.

Usage: python recompute_supersede.py "<master.xlsx>"
"""
import sys
import openpyxl
import pricelib as PL

vkey = PL.variant_sig


def main(master):
    rows = PL.read_sheet(master, "rates")
    groups = {}
    for r in rows:
        groups.setdefault(vkey(r), []).append(r)

    winner_of, superseded_by = {}, {}
    for key, recs in groups.items():
        def sort_key(r):
            return (str(r.get("effective_date") or ""), str(r.get("ingested_at") or ""))
        recs_sorted = sorted(recs, key=sort_key, reverse=True)
        winner = recs_sorted[0]
        winner_of[key] = winner.get("rate_id")
        for r in recs_sorted[1:]:
            superseded_by[r.get("rate_id")] = winner.get("rate_id")

    # write flags back by rate_id
    wb = openpyxl.load_workbook(master)
    ws = wb["rates"]
    cols = PL.SCHEMA["rates"]
    ci = {c: i + 1 for i, c in enumerate(cols)}
    changed = 0
    for row in ws.iter_rows(min_row=2):
        rid = row[ci["rate_id"] - 1].value
        if rid is None:
            continue
        is_sup = rid in superseded_by
        ws.cell(row=row[0].row, column=ci["superseded"]).value = bool(is_sup)
        ws.cell(row=row[0].row, column=ci["superseded_by"]).value = superseded_by.get(rid, "")
        changed += 1

    # refresh brands sheet
    brand_latest = {}
    for r in rows:
        b = r.get("brand")
        d = str(r.get("effective_date") or "")
        if b:
            brand_latest[b] = max(brand_latest.get(b, ""), d)

    bws = wb["brands"]
    bcols = PL.SCHEMA["brands"]
    bci = {c: i + 1 for i, c in enumerate(bcols)}
    existing = {}
    for row in bws.iter_rows(min_row=2):
        name = row[bci["canonical_name"] - 1].value
        if name:
            existing[name] = row[0].row
    for b, latest in brand_latest.items():
        if b in existing:
            rr = existing[b]
            bws.cell(row=rr, column=bci["has_price_list"]).value = True
            bws.cell(row=rr, column=bci["latest_effective"]).value = latest
        else:
            bws.append([b, b, True, latest, b])

    wb.save(master)
    print(f"supersede: {len(superseded_by)} superseded, {len(winner_of)} active variants, "
          f"{changed} rows flagged. brands refreshed: {', '.join(brand_latest)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
