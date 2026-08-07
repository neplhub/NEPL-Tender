"""Validate a catalog.json / adders.json payload BEFORE loading it.

    python validate_payload.py "<catalog.json>"
    python validate_payload.py "<adders.json>" --adders

append_catalog.py is all-or-nothing: one bad row and it refuses the WHOLE write.
On the vision path a payload can be hundreds of rows read across many pages, so
this pre-check finds every problem at once instead of one-per-failed-append. It
NEVER writes anything.

Hard errors (exit 1) -- these would make append_catalog refuse:
  * payload missing brand / effective_date / source_pdf
  * effective_date not YYYY-MM-DD
  * a row with no model
  * a non-null mrp outside 0 < mrp < 50,000,000

Warnings (exit 0, but printed loudly) -- load proceeds, review advised:
  * a row with no source_page (provenance gap -- every row should cite its page)
  * duplicate (model_norm, pole_variant) inside the payload (append will dedupe
    the second, but a dup usually means a double-read)
  * a row with an empty description
The priced vs listed-but-unpriced split is always reported.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402

_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_catalog(payload):
    errors, warns = [], []

    for f in ("brand", "effective_date", "source_pdf"):
        if not str(payload.get(f) or "").strip():
            errors.append(f"payload missing '{f}'")
    eff = str(payload.get("effective_date") or "")
    if eff and not _ISO_RE.match(eff):
        errors.append(f"effective_date '{eff}' is not YYYY-MM-DD")

    rows = payload.get("rows") or []
    if not rows:
        errors.append("payload has no rows")

    priced = unpriced = 0
    seen = {}
    for idx, r in enumerate(rows):
        tag = f"row {idx}"
        model = str(r.get("model") or "").strip()
        if not model:
            errors.append(f"{tag}: no model")
            continue
        tag = f"row {idx} ({model})"

        mrp = r.get("mrp")
        if mrp is None or mrp == "":
            unpriced += 1
        else:
            try:
                v = float(mrp)
            except (TypeError, ValueError):
                errors.append(f"{tag}: mrp '{mrp}' is not a number "
                              "(use null for 'On Request', not text)")
                continue
            if not (0 < v < 50_000_000):
                errors.append(f"{tag}: implausible mrp {v}")
                continue
            priced += 1

        if r.get("source_page") in (None, ""):
            warns.append(f"{tag}: no source_page (every row should cite its page)")
        if not str(r.get("description") or "").strip():
            warns.append(f"{tag}: empty description")

        sig = (PL.norm_model(model), str(r.get("pole_variant") or ""))
        if sig in seen:
            warns.append(f"{tag}: duplicate of row {seen[sig]} "
                         f"(same model+pole_variant; append will skip the 2nd)")
        else:
            seen[sig] = idx

    print(f"payload: brand={payload.get('brand')!r} "
          f"effective_date={payload.get('effective_date')!r}")
    print(f"rows: {len(rows)}  ({priced} priced, {unpriced} listed-but-unpriced)")
    return errors, warns


def validate_adders(payload):
    errors, warns = [], []
    rows = payload if isinstance(payload, list) else payload.get("rows") or []
    if not rows:
        warns.append("no adder rows (fine if this brand has no compositional pricing)")
    for idx, r in enumerate(rows):
        for f in ("family", "base_suffix", "target_suffix", "operation",
                  "amount", "effective_date"):
            if r.get(f) in (None, ""):
                errors.append(f"adder {idx}: missing '{f}'")
        amt = r.get("amount")
        if amt not in (None, ""):
            try:
                float(amt)
            except (TypeError, ValueError):
                errors.append(f"adder {idx}: amount '{amt}' is not a number")
    print(f"adder rows: {len(rows)}")
    return errors, warns


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    path = argv[0]
    is_adders = "--adders" in argv
    if not os.path.exists(path):
        print(f"ERROR: payload not found: {path}")
        return 1
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)

    errors, warns = (validate_adders(payload) if is_adders
                     else validate_catalog(payload))

    for w in warns:
        print(f"  WARN: {w}")
    if errors:
        print(f"\nINVALID: {len(errors)} hard error(s) -- fix before appending:")
        for e in errors:
            print(f"  ERROR: {e}")
        return 1
    print(f"\nOK to append ({len(warns)} warning(s)).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
