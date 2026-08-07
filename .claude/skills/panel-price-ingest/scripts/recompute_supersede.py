"""Recompute the superseded flags on the catalog.

    python recompute_supersede.py "<panel-master.xlsx>"

Append-only history: when a newer price list is ingested, the older rows for the
same (brand, model_norm, pole_variant) stay in the sheet but are marked
superseded, pointing at the row that replaced them. The pricing engine only ever
reads non-superseded rows.
"""
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402


def main(master):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1

    wb = openpyxl.load_workbook(master)
    ws = wb["catalog"]
    cols = PL.SCHEMA["catalog"]
    ix = {c: i + 1 for i, c in enumerate(cols)}

    groups = {}
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, ix["catalog_id"]).value is None:
            continue
        key = (
            str(ws.cell(r, ix["brand"]).value),
            str(ws.cell(r, ix["model_norm"]).value),
            str(ws.cell(r, ix["pole_variant"]).value),
        )
        groups.setdefault(key, []).append(r)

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
        win_id = ws.cell(winner, ix["catalog_id"]).value
        for r in rows[1:]:
            ws.cell(r, ix["superseded"]).value = True
            ws.cell(r, ix["superseded_by"]).value = win_id
            superseded += 1

    wb.save(master)
    print(f"catalog: {len(groups)} distinct parts, "
          f"{superseded} rows marked superseded")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
