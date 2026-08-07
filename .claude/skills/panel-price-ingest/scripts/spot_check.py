"""Spot-check loaded catalog rows for a brand against known parts.

    python spot_check.py "<panel-master.xlsx>" "<Brand>" "<known.json>"

The brand-agnostic QA gate (the generic replacement for extract_schneider's
--verify). Vision reading can transpose a digit or drop a row; this checks a
handful of parts the business actually knows against what was loaded.

<known.json> is a list of parts you trust, e.g.
    [
      {"model": "XT1B160TMD160", "mrp": 12345, "pole_variant": "3P"},
      {"model": "XT2N160", "mrp": 18990}
    ]
'mrp' and 'pole_variant' are optional. If you have no such list for a brand,
re-open a few random PDF pages and confirm the loaded numbers by eye instead.

For each known part, resolves against the NON-superseded catalog rows for that
brand (via panellib.norm_model, exact then unique-prefix) and classifies:
  MATCH          model found and (if given) mrp equals the loaded mrp
  PRICE-MISMATCH model found but the loaded mrp differs from the known mrp
  NOT-FOUND      no confident catalog row for that model
Exit 1 if anything is PRICE-MISMATCH or NOT-FOUND.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402


def build_index(master, brand):
    """{model_norm: [rows]} for this brand's non-superseded catalog rows."""
    idx = {}
    for r in PL.read_sheet(master, "catalog"):
        if str(r.get("brand") or "").strip().upper() != brand.strip().upper():
            continue
        if str(r.get("superseded")) == "True":
            continue
        idx.setdefault(str(r.get("model_norm") or ""), []).append(r)
    return idx


def main(master, brand, known_path):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    if not os.path.exists(known_path):
        print(f"ERROR: known-parts file not found: {known_path}")
        return 1
    with open(known_path, encoding="utf-8") as f:
        known = json.load(f)

    idx = build_index(master, brand)
    print(f"spot-check: {brand} -- {len(idx)} distinct models loaded, "
          f"{len(known)} known part(s) to check\n")

    bad = 0
    for k in known:
        model = str(k.get("model") or "").strip()
        rows, method = PL.match_model(model, idx)
        if not rows:
            print(f"  [NOT-FOUND]      {model}")
            bad += 1
            continue
        # If a pole_variant is given, prefer the row that matches it.
        pv = k.get("pole_variant")
        row = rows[0]
        if pv:
            for r in rows:
                if str(r.get("pole_variant") or "") == str(pv):
                    row = r
                    break
        loaded_mrp = row.get("mrp")
        want_mrp = k.get("mrp")
        if want_mrp is None:
            print(f"  [MATCH]          {model} -> {row.get('model')} "
                  f"(mrp {loaded_mrp}, {method}, p{row.get('source_page')})")
            continue
        try:
            same = abs(float(loaded_mrp) - float(want_mrp)) < 0.5
        except (TypeError, ValueError):
            same = False
        if same:
            print(f"  [MATCH]          {model} -> {row.get('model')} "
                  f"@ {loaded_mrp} ({method}, p{row.get('source_page')})")
        else:
            print(f"  [PRICE-MISMATCH] {model} -> loaded {loaded_mrp}, "
                  f"known {want_mrp} (p{row.get('source_page')})")
            bad += 1

    print()
    if bad:
        print(f"SPOT-CHECK FAILED: {bad}/{len(known)} part(s) wrong. "
              "Re-read the cited pages before signing off.")
        return 1
    print(f"SPOT-CHECK PASSED: {len(known)}/{len(known)} parts match.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
