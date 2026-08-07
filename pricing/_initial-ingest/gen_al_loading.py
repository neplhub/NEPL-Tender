"""Generate the ALUMINIUM LT-power loading rules for both brands.

The first ingest took only the copper loadings, so every aluminium LT line
priced at base with no FRLS loading at all -- silently, because the loaded
column simply repeated the base rate. Both lists publish the aluminium table:

  RR Kabel p2  "H) FR-LSH / LSZH Loading - (Inner / Outer Sheath)"
  Polycab p3   "FRLS Loading Factor / Power (Al.)"   -- identical figures

                       FR-LSH              LSZH
                    inner   outer      inner   outer
  1C  upto 16.0       NA    15%          NA    37.5%
  1C  25.0-50.0       NA    15%          NA    30%
  1C  70.0 & above    NA    11.5%        NA    26%
  MC  upto 16.0      15%    11.5%      22.5%   30%
  MC  25.0-50.0      11.5%  11.5%      18%     22.5%
  MC  70.0 & above    7.5%   7.5%      22.5%   18%

Stored as inner+outer SUMMED, which is the convention the existing HT rule was
ingested under (`source_ref: "p7 FRLS inner+outer (7.5+7.5)"` -> 15%).

Each brand keeps its OWN sheath_family spelling -- RR writes FR-LSH, Polycab
writes FRLS -- because `_family_match` scores an exact spelling as a better
match than an interpreted one, and rewriting one brand into the other's word
would quietly downgrade every match to "interpreted".

NOTE: `append_loading.py` is NOT idempotent. Run this ONCE per brand.

Run:   python gen_al_loading.py "<staging dir>"
Emits: rr_al_loading.json, polycab_al_loading.json
"""
import json, os, sys

# (cores_scope, size_min, size_max, FR inner, FR outer, LSZH inner, LSZH outer)
BANDS = [
    ("1",      0,  16, None, 15.0,  None, 37.5),
    ("1",     25,  50, None, 15.0,  None, 30.0),
    ("1",     70, 9999, None, 11.5, None, 26.0),
    ("2-9999", 0,  16, 15.0, 11.5,  22.5, 30.0),
    ("2-9999", 25, 50, 11.5, 11.5,  18.0, 22.5),
    ("2-9999", 70, 9999, 7.5, 7.5,  22.5, 18.0),
]

BRANDS = [
    ("RR Kabel", "2026-05-02", "FR-LSH", "p2 Al H) FR-LSH/LSZH loading (inner/outer)"),
    ("Polycab", "2026-04-04", "FRLS", "p3 Al FRLS loading factor / Power (Al.)"),
]


def main():
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    for brand, eff, fr_family, ref in BRANDS:
        rules = []
        for scope, lo, hi, fi, fo, zi, zo in BANDS:
            what = "1-core" if scope == "1" else "multicore"
            for family, inner, outer in ((fr_family, fi, fo), ("LSZH", zi, zo)):
                total = (inner or 0) + outer
                parts = (f"{inner} inner + {outer} outer" if inner
                         else f"{outer} outer only (no inner sheath loading printed)")
                rules.append({
                    "product_type": "LT_POWER", "conductor": "Al",
                    "sheath_family": family, "loading_value": total,
                    "size_min_mm2": lo, "size_max_mm2": hi,
                    "cores_scope": scope,
                    "source_ref": f"{ref} [{what} {lo}-{hi}]",
                    "notes": f"{parts} = {total}%; applies on the base PVC rate",
                })
        fn = f"{brand.split()[0].lower()}_al_loading.json"
        json.dump({"brand": brand, "effective_date": eff, "rows": rules},
                  open(os.path.join(out_dir, fn), "w", encoding="utf-8"), indent=1)
        print(f"  {brand:10} {len(rules)} aluminium loading rules -> {fn}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
