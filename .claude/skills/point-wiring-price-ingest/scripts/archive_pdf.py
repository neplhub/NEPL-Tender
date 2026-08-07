"""Archive an ingested price list and log the ingest.

    python archive_pdf.py "<master>" "<source.pdf>" "<abs>/Point Wiring/price-lists" \\
        "<Brand>" "<YYYY-MM-DD>" <rows> <PRICE_BASIS> <DATE_BASIS> <SOURCE_KIND> "notes"

COPIES (never moves) the source into `price-lists/<Brand>/<Brand>_<date>.pdf`, so
the file it came from is left exactly where the user put it. A name collision
gets a _v2 / _v3 suffix rather than overwriting history.

Note the signature deviates from the termination version, whose 8th positional
is `ex_gst TRUE|FALSE`. A boolean cannot say "MRP inclusive of GST", and writing
TRUE there would put a falsehood in the audit trail -- so the basis, how the date
was arrived at, and what kind of source it was are three explicit tokens.
"""
import os
import shutil
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def main(master, src, lists_dir, brand, eff, rows, basis, date_basis,
         source_kind, notes=""):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    if not os.path.exists(src):
        print(f"ERROR: source not found: {src}")
        return 1
    if basis not in PW.PRICE_BASIS:
        print(f"ERROR: unknown price_basis {basis!r}, "
              f"expected one of {sorted(PW.PRICE_BASIS)}")
        return 1
    if date_basis not in PW.DATE_BASIS:
        print(f"ERROR: unknown date_basis {date_basis!r}, "
              f"expected one of {sorted(PW.DATE_BASIS)}")
        return 1
    if source_kind not in PW.SOURCE_KINDS:
        print(f"ERROR: unknown source_kind {source_kind!r}, "
              f"expected one of {sorted(PW.SOURCE_KINDS)}")
        return 1

    ext = os.path.splitext(src)[1] or ".pdf"
    dest_dir = os.path.join(lists_dir, brand)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, f"{brand}_{eff}{ext}")
    n = 2
    while os.path.exists(dest):
        dest = os.path.join(dest_dir, f"{brand}_{eff}_v{n}{ext}")
        n += 1
    shutil.copy2(src, dest)

    log = PW.read_sheet(master, "ingestion_log")
    rec = {
        "log_id": PW.next_seq([r.get("log_id") for r in log], "LOG"),
        "brand": brand,
        "original_filename": os.path.basename(src),
        "archived_path": dest,
        "effective_date": eff,
        "date_basis": date_basis,
        "catalog_rows": int(rows),
        "ingested_at": datetime.now().isoformat(timespec="seconds"),
        "price_basis": basis,
        "source_kind": source_kind,
        "notes": notes,
    }
    PW.append_rows(master, "ingestion_log", [rec])
    print(f"archived -> {dest}")
    print(f"logged {rec['log_id']}: {brand} {eff} ({date_basis}), "
          f"{rows} rows, {basis}, {source_kind}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) not in (10, 11):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
