"""Archive an ingested price-list PDF and log the ingest.

    python archive_pdf.py "<panel-master.xlsx>" "<incoming.pdf>" \
        "<price_lists_dir>" "<Brand>" "<YYYY-MM-DD>" <catalog_rows> \
        <adder_rows> <ex_gst TRUE|FALSE> ["notes"]

COPIES (does not move) the PDF into <price_lists_dir>/<Brand>/<Brand>_<date>.pdf
so the original in Documents/ stays where the team put it. Collisions get a _v2,
_v3 suffix rather than overwriting.
"""
import os
import shutil
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402


def main(master, pdf, lists_dir, brand, eff, cat_rows, add_rows, ex_gst,
         notes=""):
    if not os.path.exists(pdf):
        print(f"ERROR: pdf not found: {pdf}")
        return 1

    dest_dir = os.path.join(lists_dir, brand)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, f"{brand}_{eff}.pdf")
    n = 2
    while os.path.exists(dest):
        dest = os.path.join(dest_dir, f"{brand}_{eff}_v{n}.pdf")
        n += 1
    shutil.copy2(pdf, dest)

    log = PL.read_sheet(master, "ingestion_log")
    rec = {
        "log_id": PL.next_seq([r.get("log_id") for r in log], "LOG"),
        "brand": brand,
        "original_filename": os.path.basename(pdf),
        "archived_path": dest,
        "effective_date": eff,
        "catalog_rows": int(cat_rows),
        "adder_rows": int(add_rows),
        "ingested_at": datetime.now().isoformat(timespec="seconds"),
        "ex_gst": str(ex_gst).upper() == "TRUE",
        "notes": notes,
    }
    PL.append_rows(master, "ingestion_log", [rec])
    print(f"Archived -> {dest}")
    print(f"ingestion_log: +1 row ({rec['log_id']})")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 9:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
