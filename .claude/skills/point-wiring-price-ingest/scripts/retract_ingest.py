"""Withdraw an ingest that should never have been in the book.

    python retract_ingest.py "<master>" --brand PRECISION \
        --effective 2026-07-30 --reason "..." [--dry-run]

NOT a general delete, and NOT the way to handle a price change. A newer price
list SUPERSEDES an older one -- that is `recompute_supersede.py`, both rows stay,
and `--as-of` can still reproduce the old quote. Retraction is for the different
case where a set of rows describes a document **that does not exist as
recorded**, so keeping it would keep a falsehood queryable:

  - the rows were read from an EXCERPT and the full document is now loaded, so
    the excerpt's rows are a strict subset carrying the same printed date; or
  - the effective_date itself was INFERRED and has since been contradicted by
    the document's own printed date.

Both applied on 2026-07-30, which is why this exists:

  PRECISION  dated 2026-07-30 USER_STATED, because the 3-folio excerpt printed
             no date. The full book's cover prints "PRICE LIST MAR 05, 2026".
             Superseding would be WORSE than useless here: recompute_supersede
             picks the live row by NEWEST effective_date, so the invented
             2026-07-30 would win over the printed 2026-03-05 and the real
             document would be marked as history.
  HAVELLS    dated correctly (2026-01-08 PRINTED_WEF) but recorded
             LIST_EX_GST, inferred from the phrase "List Price" because the
             2-page extract lacked the terms page. The full list's page 8 says
             "The List prices are inclusive of GST". Same date, same codes, so
             the appender's idempotent skip would keep the WRONG basis and
             silently ignore the corrected rows.

The audit trail is kept, not erased: the `ingestion_log` row survives with
RETRACTED and the reason appended to its notes, so "which list, which date"
still shows that this happened and why. Always `backup_master.py` first.
"""
import os
import sys
from datetime import datetime

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def main(master, brand, effective, reason, dry_run=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    if not reason:
        print("ERROR: --reason is required. A retraction with no recorded "
              "reason is indistinguishable from data loss.")
        return 1

    wb = openpyxl.load_workbook(master)
    ws = wb["catalog"]
    header = [str(c.value) if c.value is not None else "" for c in ws[1]]
    try:
        i_brand = header.index("brand")
        i_eff = header.index("effective_date")
    except ValueError:
        print("ERROR: catalog sheet has no brand/effective_date column")
        return 1

    doomed = []
    for r in range(2, ws.max_row + 1):
        b = ws.cell(row=r, column=i_brand + 1).value
        e = ws.cell(row=r, column=i_eff + 1).value
        if b is None and e is None:
            continue
        if str(b).strip().upper() == brand.strip().upper() and \
                str(e).strip()[:10] == effective.strip():
            doomed.append(r)

    if not doomed:
        print(f"nothing to retract: no {brand} rows at {effective}")
        return 0

    print(f"{brand} @ {effective}: {len(doomed)} catalog row(s) to retract")
    codes = [ws.cell(row=r, column=header.index("product_code") + 1).value
             for r in doomed[:8]]
    print(f"   e.g. {', '.join(str(c) for c in codes)}"
          f"{' ...' if len(doomed) > 8 else ''}")

    # Guard: never retract the ONLY live rows a brand has without saying so.
    others = 0
    for r in range(2, ws.max_row + 1):
        b = ws.cell(row=r, column=i_brand + 1).value
        e = ws.cell(row=r, column=i_eff + 1).value
        if b is not None and str(b).strip().upper() == brand.upper() and \
                str(e).strip()[:10] != effective.strip():
            others += 1
    if others == 0:
        print(f"   NOTE: this removes every {brand} row in the book. Re-ingest "
              "the replacement document immediately after.")

    if dry_run:
        print("--dry-run: nothing written")
        return 0

    for r in reversed(doomed):
        ws.delete_rows(r)

    # Mark, never erase, the log entry.
    stamp = datetime.now().isoformat(timespec="seconds")
    if "ingestion_log" in wb.sheetnames:
        lg = wb["ingestion_log"]
        lh = [str(c.value) if c.value is not None else "" for c in lg[1]]
        marked = 0
        if "brand" in lh and "effective_date" in lh and "notes" in lh:
            ib, ie, inb = (lh.index("brand"), lh.index("effective_date"),
                           lh.index("notes"))
            for r in range(2, lg.max_row + 1):
                b = lg.cell(row=r, column=ib + 1).value
                e = lg.cell(row=r, column=ie + 1).value
                if b is None or str(b).strip().upper() != brand.upper():
                    continue
                if str(e).strip()[:10] != effective.strip():
                    continue
                cell = lg.cell(row=r, column=inb + 1)
                old = str(cell.value or "")
                if "RETRACTED" not in old:
                    cell.value = (f"RETRACTED {stamp}: {reason} "
                                  f"[{len(doomed)} catalog rows removed] "
                                  f"|| {old}")
                    marked += 1
        print(f"ingestion_log: {marked} entry marked RETRACTED "
              "(kept, not deleted -- the audit trail must still show it)")

    wb.save(master)
    print(f"saved {master}")
    print("NOW: re-ingest the replacement document, then run "
          "recompute_supersede.py")
    return 0


def _opt(name, default=None):
    return (sys.argv[sys.argv.index(name) + 1]
            if name in sys.argv else default)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or not _opt("--brand") or not _opt("--effective"):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(args[0], _opt("--brand"), _opt("--effective"),
                          _opt("--reason", ""), "--dry-run" in sys.argv))
