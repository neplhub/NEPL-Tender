"""Rename and move an ingested price-list PDF into the per-brand archive,
and append an ingestion_log row.

Usage:
  python archive_pdf.py "<master.xlsx>" "<incoming_pdf>" "<price_lists_dir>" \
         "<brand>" "<effective_date>" <rows_added> <rules_added> <ex_gst> ["notes"]

Result: moves <incoming_pdf> -> <price_lists_dir>/<Brand>/<Brand>_<date>.pdf
(adds _v2, _v3 on same-date collision) and logs it.
"""
import sys, os, shutil
from datetime import datetime
import pricelib as PL


def main(master, pdf, lists_dir, brand, eff, rows_added, rules_added, ex_gst,
         notes="", log_only=False):
    if not os.path.exists(pdf):
        print(f"ERROR: incoming PDF not found: {pdf}")
        return 1
    original = os.path.basename(pdf)
    if log_only:
        # A LATER ingest of a document that is ALREADY archived -- pages the
        # first pass skipped, say. Moving it again would archive the file on
        # top of itself as `_v2` and make one document look like two lists.
        # Without this the standing advice is to skip archiving entirely,
        # which loses the audit row: the rows land in the master with nothing
        # in `ingestion_log` saying where they came from.
        dest = pdf
    else:
        brand_dir = os.path.join(lists_dir, brand)
        os.makedirs(brand_dir, exist_ok=True)
        base = f"{brand}_{eff}"
        dest = os.path.join(brand_dir, base + ".pdf")
        v = 2
        while os.path.exists(dest):
            dest = os.path.join(brand_dir, f"{base}_v{v}.pdf")
            v += 1
        shutil.move(pdf, dest)

    log = PL.read_sheet(master, "ingestion_log")
    log_id = PL.next_seq([r.get("log_id") for r in log], "LOG")
    PL.append_rows(master, "ingestion_log", [{
        "log_id": log_id, "brand": brand, "original_filename": original,
        "archived_path": dest, "effective_date": eff,
        "rows_added": int(rows_added), "rules_added": int(rules_added),
        "ingested_at": datetime.now().strftime("%Y-%m-%dT%H:%M"),
        "ex_gst": str(ex_gst).upper() in ("TRUE", "1", "YES"),
        "notes": notes,
    }])
    print(f"archived -> {dest}; logged {log_id}")
    return 0


if __name__ == "__main__":
    a = [x for x in sys.argv if x != "--log-only"]
    sys.exit(main(a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8],
                  a[9] if len(a) > 9 else "",
                  log_only="--log-only" in sys.argv))
