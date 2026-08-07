"""Merge per-batch row files into one catalog.json payload.

    python merge_payload.py "<parts_dir>" "<Brand>" "<YYYY-MM-DD>" \
        "<source_pdf_name>" "<out_catalog.json>"

The generic (vision) path reads a big PDF in page batches, each batch producing a
part-file `rows_*.json` (a bare JSON list of row dicts). This stitches every
part in <parts_dir> into the payload shape append_catalog.py consumes, sorted by
source_page, and reports per-part counts plus in-payload duplicate
(model_norm, pole_variant) pairs across parts (a dup across two parts usually
means two batches read an overlapping page).

Writes only <out_catalog.json>. Validate with validate_payload.py before loading.
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402


def main(parts_dir, brand, eff, source_pdf, out_path):
    parts = sorted(glob.glob(os.path.join(parts_dir, "rows_*.json")))
    if not parts:
        print(f"ERROR: no rows_*.json part files in {parts_dir}")
        return 1

    rows = []
    for p in parts:
        with open(p, encoding="utf-8") as f:
            part = json.load(f)
        if not isinstance(part, list):
            print(f"ERROR: {os.path.basename(p)} is not a JSON list")
            return 1
        print(f"  {os.path.basename(p)}: {len(part)} rows")
        rows.extend(part)

    def _pg(r):
        try:
            return int(r.get("source_page") or 0)
        except (TypeError, ValueError):
            return 0
    rows.sort(key=_pg)

    seen = {}
    dups = 0
    for r in rows:
        sig = (PL.norm_model(r.get("model")), str(r.get("pole_variant") or ""))
        if sig in seen and sig[0]:
            dups += 1
            if dups <= 10:
                print(f"  DUP: {r.get('model')!r} pv={sig[1]!r} on p{_pg(r)} "
                      f"(first seen p{seen[sig]}) -- append will keep the first")
        else:
            seen[sig] = _pg(r)

    payload = {"brand": brand, "effective_date": eff,
               "source_pdf": source_pdf, "rows": rows}
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    priced = sum(1 for r in rows if r.get("mrp") not in (None, ""))
    print(f"merged {len(parts)} part(s) -> {len(rows)} rows "
          f"({priced} priced, {len(rows) - priced} unpriced, {dups} dup pair(s))")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 6:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
