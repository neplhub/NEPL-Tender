"""Per-brand QA over the termination master, plus the golden anchor gate.

    python spot_check.py "<termination-master.xlsx>" [--brand BRACO]
    python spot_check.py "<termination-master.xlsx>" --anchors

Reports what actually landed -- counts by item class, price coverage, synthetic
codes, and the integrity checks that matter for this category:

  * every SHROUD / EARTH_TAG `fits_code` resolves to a real GLAND
  * no GLAND is missing its OD band
  * no two live rows share an identity
  * a gland printed at several thread standards has all of them, not one

--anchors replays known-good values read straight off the PDFs and the team's
own working sheet. These are the gate: if an anchor moves, the ingest is wrong.
"""
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402

# (brand, code, thread, material) -> (rate, od_min, od_max, pack, gas_group)
# Every one of these was read off the printed page during the first ingest.
ANCHORS = [
    # --- Metal Craft, W.E.F. 01-07-2026 ------------------------------------
    # The team's own working sheet prices a 3.5C x 95 AL cable (OD 34.5) with
    # MCF 07 at 1759 -- which is the METRIC column, not the inch one.
    ("METAL CRAFT", "MCF 07", "METRIC", "BRASS", 1759.0, 33, 37, 8, "IIA-IIB"),
    ("METAL CRAFT", "MCF 07", "ET", "BRASS", 1708.0, 33, 37, 8, "IIA-IIB"),
    ("METAL CRAFT", "MCF 07", "NPT", "BRASS", 1831.0, 33, 37, 8, "IIA-IIB"),
    # ... and the same code in the IIC gas group is a different, dearer part.
    ("METAL CRAFT", "MCF IIC 07", "ET", "BRASS", 1794.0, 33, 37, 7, "IIC"),
    # working sheet row 3/4: MCW 011S at 3675 = the metric column
    ("METAL CRAFT", "MCW 011S", "METRIC", "BRASS", 3675.0, 52, 56, 2, "NA"),
    ("METAL CRAFT", "MCW 011S", "ET", "BRASS", 3502.0, 52, 56, 2, "NA"),
    # armoured vs unarmoured: different part, different price, different band
    ("METAL CRAFT", "MCW 07", "ET", "BRASS", 1546.0, 33, 37, 8, "NA"),
    ("METAL CRAFT", "MCW 07 UN", "METRIC", "BRASS", 1364.0, 33, 36, 8, "NA"),
    ("METAL CRAFT", "FL 5", "NA", "BRASS", 189.0, 13.0, 16.5, 72, "NA"),
    # --- Braco, W.E.F. 29-09-2026 -----------------------------------------
    # Re-pinned 2026-12-04 to the Sep-2026 list, each value re-read off the
    # printed page (p11/p17/p15/p6/p3). Dec-2025 values were 82.60 / 383 /
    # 7.30 / 539 / 693 / 245 -- still in the master as superseded rows.
    ("BRACO", "CT - 16", "NA", "CU", 120.00, None, None, None, "NA"),
    ("BRACO", "BMT-95", "NA", "BIMETAL", 478.00, None, None, None, "NA"),
    ("BRACO", "AT-218", "NA", "AL", 9.65, None, None, None, "NA"),
    # one line, two stainless grades, two parts
    ("BRACO", "SSW 001S", "ET", "SS304", 640.00, 8, 14, None, "NA"),
    ("BRACO", "SSW 001S", "ET", "SS316", 830.00, 8, 14, None, "NA"),
    ("BRACO", "BPW 3/8\"", "ET", "BRASS_NICKEL", 354.00, 8, 12, None, "NA"),
]


def _live(rows):
    return [r for r in rows if not r.get("superseded")]


def main(master, brand=None, anchors_only=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    rows = TL.read_sheet(master, "catalog")
    live = _live(rows)

    if not anchors_only:
        _report(rows, live, brand)
    return _check_anchors(live)


def _report(rows, live, brand):
    scope = [r for r in live
             if not brand or TL.norm_text(r.get("brand")) == TL.norm_text(brand)]
    print(f"catalog: {len(rows)} rows total, {len(live)} live"
          + (f", {len(scope)} for {brand}" if brand else ""))

    by_brand = defaultdict(Counter)
    for r in scope:
        by_brand[r.get("brand")][r.get("item_class")] += 1
    for b in sorted(by_brand):
        bl = [r for r in scope if r.get("brand") == b]
        priced = sum(1 for r in bl if r.get("rate") is not None)
        synth = sum(1 for r in bl if TL.is_synthetic(r.get("product_code")))
        print(f"\n{b}: {len(bl)} parts, {priced} priced, "
              f"{len(bl) - priced} listed-unpriced, {synth} synthetic codes")
        for cls, n in by_brand[b].most_common():
            print(f"   {cls:<22} {n}")

    print("\n--- integrity ---")
    codes = {TL.norm_code(r.get("product_code")) for r in live
             if r.get("item_class") == "GLAND"}
    orphans = [r for r in live
               if r.get("item_class") in ("SHROUD", "EARTH_TAG")
               and r.get("fits_code")
               and TL.norm_code(r["fits_code"]) not in codes]
    print(f"{'OK  ' if not orphans else 'FAIL'} "
          f"shroud/earth-tag parents resolve ({len(orphans)} orphans)")
    for o in orphans[:5]:
        print(f"      {o.get('product_code')} -> {o.get('fits_code')}")

    # A gland is normally selected by the cable OD it fits -- but Braco's SIBG
    # heavy-duty range is tabulated by ENTRY THREAD SIZE with no OD column at
    # all. A stated thread size identifies those, so this must match the rule
    # validate_payload.py enforces or the two gates disagree.
    bandless = [r for r in live if r.get("item_class") == "GLAND"
                and (r.get("od_min_mm") is None or r.get("od_max_mm") is None)
                and not r.get("thread_size")]
    thread_only = [r for r in live if r.get("item_class") == "GLAND"
                   and r.get("od_min_mm") is None and r.get("thread_size")]
    print(f"{'OK  ' if not bandless else 'FAIL'} "
          f"every gland is identified ({len(bandless)} with neither an OD "
          f"band nor a thread size)")
    for b_ in bandless[:5]:
        print(f"      {b_.get('brand')} {b_.get('product_code')}")
    if thread_only:
        print(f"info  {len(thread_only)} glands are listed by thread size "
              "rather than cable OD (Braco SIBG range)")

    sigs = Counter(TL.variant_sig(r) for r in live)
    dupes = [s for s, n in sigs.items() if n > 1]
    print(f"{'OK  ' if not dupes else 'FAIL'} "
          f"no duplicate live identities ({len(dupes)} duplicated)")
    for d in dupes[:5]:
        print(f"      {d}")

    # A gland whose page printed three thread columns should have three rows.
    threads = defaultdict(set)
    for r in live:
        if r.get("item_class") == "GLAND":
            threads[(r.get("brand"), TL.norm_code(r.get("product_code")))].add(
                r.get("thread_standard"))
    multi = sum(1 for v in threads.values() if len(v) > 1)
    print(f"info  {multi} gland codes carry more than one thread standard "
          f"(of {len(threads)})")


def _check_anchors(live):
    ix = {}
    for r in live:
        ix[(TL.norm_text(r.get("brand")), TL.norm_code(r.get("product_code")),
            TL.norm_text(r.get("thread_standard")),
            TL.norm_text(r.get("material")))] = r

    # Anchors for a brand that has not been ingested yet are PENDING, not
    # failures -- they are the gate that brand's ingest will have to clear.
    loaded = {TL.norm_text(r.get("brand")) for r in live}

    print("\n--- golden anchors ---")
    passed, failed, pending = 0, [], []
    for brand, code, thread, mat, rate, lo, hi, pack, gas in ANCHORS:
        if TL.norm_text(brand) not in loaded:
            pending.append(f"{brand} {code}")
            continue
        key = (TL.norm_text(brand), TL.norm_code(code), TL.norm_text(thread),
               TL.norm_text(mat))
        r = ix.get(key)
        label = f"{brand} {code} [{thread}/{mat}]"
        if r is None:
            failed.append(f"{label}: NOT FOUND")
            continue
        probs = []
        if r.get("rate") is None or abs(float(r["rate"]) - rate) > 0.005:
            probs.append(f"rate {r.get('rate')} != {rate}")
        if lo is not None and TL.norm_num(r.get("od_min_mm")) != TL.norm_num(lo):
            probs.append(f"od_min {r.get('od_min_mm')} != {lo}")
        if hi is not None and TL.norm_num(r.get("od_max_mm")) != TL.norm_num(hi):
            probs.append(f"od_max {r.get('od_max_mm')} != {hi}")
        if pack is not None and TL.norm_num(r.get("pack_per_box")) != TL.norm_num(pack):
            probs.append(f"pack {r.get('pack_per_box')} != {pack}")
        if TL.norm_text(r.get("gas_group")) != TL.norm_text(gas):
            probs.append(f"gas_group {r.get('gas_group')} != {gas}")
        if probs:
            failed.append(f"{label}: " + "; ".join(probs))
        else:
            passed += 1

    checked = len(ANCHORS) - len(pending)
    print(f"{passed}/{checked} anchors passed")
    for f in failed:
        print("   FAIL:", f)
    if pending:
        brands = sorted({p.split()[0] for p in pending})
        print(f"   {len(pending)} anchor(s) pending -- not ingested yet: "
              f"{', '.join(brands)}")
    return 1 if failed else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    master = args[0]
    brand = None
    anchors_only = "--anchors" in args
    if "--brand" in args:
        brand = args[args.index("--brand") + 1]
    raise SystemExit(main(master, brand, anchors_only))
