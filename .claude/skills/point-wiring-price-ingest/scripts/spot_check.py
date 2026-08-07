"""Per-brand QA on the point-wiring master, plus the golden anchors.

    python spot_check.py "<point-wiring-master.xlsx>" [--brand "<Brand>"] [--anchors]

Read-only. Two halves:

  * a COUNT report -- what is loaded, by brand and item class, priced vs
    listed-but-unpriced, plus the integrity checks that do not move when a new
    price list arrives.
  * the ANCHORS -- figures transcribed off the printed pages by hand, each with
    a comment saying where it came from and why it is worth pinning. An anchor
    for a brand that is not yet ingested reports PENDING, not FAIL, so anchors
    can be written BEFORE the data lands and act as that ingest's gate.

Exit code is non-zero if any anchor or integrity check fails.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402

# --------------------------------------------------------------------------
# Golden anchors: (brand, code, rate, rate_per_m, module_size, note)
# rate_per_m is None for anything sold per piece. module_size is None where the
# check does not apply. Every figure below was read off the PDF page.
# --------------------------------------------------------------------------
ANCHORS = [
    # --- HAVELLS, List Price w.e.f. 08-Jan-2026, ex-GST -------------------
    # The team's calculation sheet derives its wire rate by hand as `=8300/180`
    # and `=20300/180`; these two anchor that arithmetic to the printed coil.
    ("HAVELLS", "WSFFDN…L11X57", 8300.00, 8300.0 / 180.0, None,
     "FR 1.5 sq.mm / 180 m -- the sheet's own =8300/180"),
    ("HAVELLS", "WSFFDN...L14X07", 20300.00, 20300.0 / 180.0, None,
     "FR 4.0 sq.mm / 180 m -- THE SPLIT ROW: its price prints on a separate "
     "line from its code, and an unmerged read gives the packing count of 2"),
    # Anchoring the FR *and* the FR-LSH 2.5 is what proves the two families
    # never merge. The team's sheet has 76.0833 hardcoded, which is the FR-LSH
    # figure sitting under a heading that otherwise holds FR prices.
    ("HAVELLS", "WSFFDN...L12X57", 13160.00, 13160.0 / 180.0, None,
     "FR 2.5 sq.mm / 180 m"),
    ("HAVELLS", "WSFFFN…L12X57", 13695.00, 13695.0 / 180.0, None,
     "FR-LSH 2.5 sq.mm / 180 m -- the sheet's hardcoded 76.0833"),
    # Third family, third coil length, and the proof that WSFFDN is not "FR":
    # the same prefix carries Home Shield, separated only by the coil letter.
    ("HAVELLS", "WSFFDN…A12X57", 5790.00, 5790.0 / 90.0, None,
     "HTR FR Home Shield 2.5 sq.mm / 90 m -- WSFFDN but NOT FR"),
    ("HAVELLS", "WSFFDN…A1X507", 1350.00, 15.0, None,
     "HTR FR Home Shield 0.5 sq.mm / 90 m"),
    # Rs 13.16 million: termlib's Rs 500,000 ceiling would have refused the
    # whole higher-size table.
    ("HAVELLS", "WSFFDN…G1400", 13159990.00, 13159.99, None,
     "FR 400 sq.mm / 1000 m, right-hand block of the two-column table"),
    ("HAVELLS", "WSFFFN…L16X07", 31675.00, 31675.0 / 180.0, None,
     "FR-LSH 6.0 sq.mm vs FR 6.0 at 30440 -- the pair the team's sheet folds "
     "under one heading"),

    # --- LEGRAND Myrius, MRP inclusive of GST ----------------------------
    # 6792 00 is the version signal: the team's older sheet carries 148 (their
    # April 2025 list), rev01 and this PDF both say 160.
    ("LEGRAND", "6792 00", 160.0, None, "1M",
     "6A switch 1 way 1M -- 148 in the team's older sheet, 160 here"),
    ("LEGRAND", "6792 01", 292.0, None, "1M",
     "6A switch 2 way 1M -- unchanged across both sheets, which is why 6792 00 "
     "alone is the version tell"),
    # The continuation-merge gate. These two print an IDENTICAL first line
    # ("20A - Switch - DP - 1 Way -") and are Rs 54 apart; unmerged they are one
    # indistinguishable product with no module size.
    ("LEGRAND", "6792 13", 784.0, None, "2M",
     "20A DP switch 2M -- identical first line to 6792 14"),
    ("LEGRAND", "6792 14", 838.0, None, "2M",
     "20A DP switch WITH INDICATOR 2M -- the continuation line is the only "
     "thing that separates it from 6792 13"),
    # The fan point's kit: wattage plus module size, not wattage alone.
    ("LEGRAND", "6792 39", 1168.0, None, "1M",
     "fan regulator 100 W 1M -- 1144 in the team's older sheet"),
    ("LEGRAND", "6792 40", 1340.0, None, "2M",
     "fan regulator 100 W 360 deg 2M"),
    ("LEGRAND", "6792 20", 326.0, None, "1M",
     "6A bell push 1M, the bell point's switch -- 290 in the older sheet"),
    ("LEGRAND", "6792 35", 278.0, None, "2M",
     "6A socket 2M -- 238 in the older sheet"),
    ("LEGRAND", "6792 30", 592.0, None, "2M",
     "6/16A socket 2M -- 506 in the older sheet"),
    # The team's older sheet prices "1m plate" as 6795 02 / Rs 258, which is
    # actually the TWO module plate. Anchoring 01 and 02 together makes that
    # off-by-one un-reintroducible.
    ("LEGRAND", "6795 01", 248.0, None, "1M", "cover plate 1M Classic White"),
    ("LEGRAND", "6795 02", 258.0, None, "2M", "cover plate 2M Classic White"),
    ("LEGRAND", "6795 03", 272.0, None, "3M", "cover plate 3M Classic White"),
    # The module RANGE case, and a genuine same-price coincidence: 6890 07 and
    # 6890 08 are both Rs 170. The older sheet has 150 for the 3M box.
    ("LEGRAND", "6890 07", 170.0, None, "1-2M",
     "metal flush box 1/2 module -- the SOP's '1M backbox'"),
    ("LEGRAND", "6890 08", 170.0, None, "3M",
     "metal flush box 3 module -- SAME price as 6890 07, genuinely; do not "
     "'fix' it"),
    # The one code printed without its space, on folio 239.
    ("LEGRAND", "679598", 2314.0, None, "18M",
     "cover plate 18M Sonic Silver -- printed UNSPACED, the only such row"),

    # --- PRECISION PVC conduit and fittings ------------------------------
    # The team's sheet carries 30.75 for 25 mm LMS and 35.25 for MMS; both have
    # moved.
    ("PRECISION", "PRCS 25L", 32.75, 32.75, None,
     "25 mm LMS conduit per metre -- 30.75 in the team's sheet"),
    ("PRECISION", "PRCS 25LNI", 32.75, 32.75, None,
     "the North India bundle: same rate, its own catalogue number"),
    ("PRECISION", "PRCS 25M", 37.50, 37.50, None,
     "25 mm MMS conduit per metre -- 35.25 in the team's sheet"),
    ("PRECISION", "PRCS 25H", 46.50, 46.50, None, "25 mm HMS conduit"),
    ("PRECISION", "PFRL 25MS", 39.50, 39.50, None,
     "25 mm FRLS MMS -- FRLS is a MATERIAL, MMS a GRADE; orthogonal"),
    ("PRECISION", "PRCS 63L", 159.00, 159.00, None, "63 mm LMS, largest pipe"),
    # The team prices EVERY conduit accessory at a flat Rs 40. These four show
    # that is wrong in both directions.
    ("PRECISION", "PRCB 254L", 40.75, None, None,
     "25 mm 4-way junction box -- the SOP's one-per-point box; the team uses a "
     "flat 40 for every accessory"),
    ("PRECISION", "PRCB 253L", 36.75, None, None, "25 mm 3-way junction box"),
    ("PRECISION", "PRCB 252AL", 32.00, None, None,
     "25 mm ANGLE 2-way box -- same price as the THROUGH 2-way but a different "
     "product with a different code"),
    ("PRECISION", "PRCB 252SL", 32.00, None, None, "25 mm THROUGH 2-way box"),
    ("PRECISION", "PRCB 251DL", 46.50, None, None,
     "25 mm DEEP terminal 1-way box with lid and screw"),
    ("PRECISION", "PRCB 254DL", 57.75, None, None,
     "25 mm DEEP 4-way box -- the deep range stops at 32 mm"),
    ("PRECISION", "PRBS 25", 10.00, None, None,
     "25 mm space bar saddle -- the SOP's one-per-metre item, at Rs 10 not 40"),
    ("PRECISION", "PRBN 25", 15.00, None, None,
     "25 mm slip bend -- the SOP's one-per-5-metres item"),
    ("PRECISION", "PCR 25", 8.00, None, None,
     "25 mm coupler -- the SOP's one-per-3-metres item"),

    # --- ANCHOR (by Panasonic), Roma Classic White, dated 2026-08-03 -------
    # Every figure below is the MRP as PRINTED -- read off the UMA Sales
    # Corporation sheet and off the photographed catalogue page, never taken
    # from this book's own output. The stored rate is the MRP; the sheet's
    # 55%/53% distributor discount is deliberately not in the book, so an
    # anchor that quietly matched a discounted figure would prove the opposite
    # of what it is here to prove.
    ("ANCHOR", "21011", 77.00, None, None,
     "10A 1 way switch -- THE BLANK-DISCOUNT ROW: its discount cell is empty "
     "while its printed net is computed at 55% like every other row"),
    ("ANCHOR", "21984", 406.00, None, "2M",
     "32A 1 way DP switch with indicator -- one of the 8 rows whose module "
     "count the sheet actually prints"),
    ("ANCHOR", "22546", 441.00, None, "1M", "1M step fan regulator"),
    ("ANCHOR", "21204", 250.00, None, None,
     "buzzer -- THE ROW THAT DOES NOT RECONCILE WITH ITSELF: printed 53% "
     "gives 138.65, the sheet prints 132.75, which is 55%. The MRP is what is "
     "stored, so this anchor holds whichever way that is read"),
    # Tresa and Lira are two plate ranges at ONE module count and they are not
    # the same price. Anchoring both 3M plates is what would catch them being
    # folded into one product_family on a re-read.
    ("ANCHOR", "30238WH", 191.00, None, "3M", "Tresa 3M cover plate"),
    ("ANCHOR", "35300WH", 173.00, None, "3M",
     "Lira 3M cover plate -- Rs 18 BELOW its Tresa twin at the same module "
     "count; two ranges, never one"),
    ("ANCHOR", "30384WH", 392.00, None, "8M",
     "Tresa '8MH' plate -- 8 modules, horizontal; the orientation is a variant "
     "tag, not a ninth module"),
    # The concealed GI boxes, off the photographed page.
    ("ANCHOR", "21780", 73.00, None, "1-2M",
     "1 or 2 module GI box -- ANCHOR WRITES THE RANGE WITH 'or' where Legrand "
     "writes '1/2'. Read as a plain count it would record as 2M and stop "
     "answering a 1M query"),
    ("ANCHOR", "30453", 207.00, None, "8-9M",
     "8 or 9 module horizontal GI box"),
    ("ANCHOR", "21474", 207.00, None, "8M",
     "8 module rectangular GI box -- SAME price as 30453 at a different module "
     "size and shape, exactly as printed; do not 'fix' it"),
]


def _report(master, only_brand=None):
    rows = PW.read_sheet(master, "catalog")
    brands = PW.read_sheet(master, "brands")
    if only_brand:
        key = PW.norm_text(only_brand)
        rows = [r for r in rows if PW.norm_text(r.get("brand")) == key]

    live = [r for r in rows if not r.get("superseded")]
    print(f"catalog: {len(rows)} rows, {len(live)} live")

    # Two of the integrity checks below are assertions about the BOOK, not about
    # one brand's slice -- "a 1M/2M/3M plate and backbox resolve" and "metal
    # conduit is priced from a real list". Run against a --brand slice they
    # count rows that were filtered out and report a failure on a correct book:
    # `--brand ANCHOR` found 0 of Precision's 10 metal pipes, and
    # `--brand PRECISION` would fail the plate check because Precision sells no
    # plates. A gate that fails on correct output teaches everyone to ignore it,
    # so these two always see the whole catalog.
    book_live = [r for r in PW.read_sheet(master, "catalog")
                 if not r.get("superseded")] if only_brand else live

    by = {}
    for r in live:
        by.setdefault(r.get("brand"), {}).setdefault(
            r.get("item_class"), []).append(r)
    for b in sorted(by):
        n = sum(len(v) for v in by[b].values())
        up = sum(1 for v in by[b].values() for r in v if r.get("rate") is None)
        bases = sorted({r.get("price_basis") for v in by[b].values() for r in v})
        print(f"\n{b}: {n} live parts ({n - up} priced, {up} "
              f"listed-but-unpriced), basis {'|'.join(bases)}")
        for c in sorted(by[b], key=lambda k: -len(by[b][k])):
            print(f"   {c:22s} {len(by[b][c]):>4}")

    synth = [r for r in live if PW.is_synthetic(r.get("product_code"))]
    if synth:
        print(f"\n{len(synth)} live rows carry a synthetic '~' code -- ours, "
              "never quotable at a supplier")

    # ---------------- integrity ------------------------------------------
    print("\n--- integrity ---")
    fails = 0

    def chk(ok, label, detail=""):
        nonlocal fails
        print(f"{'OK  ' if ok else 'FAIL'} {label}"
              + (f" -- {detail}" if detail and not ok else ""))
        if not ok:
            fails += 1

    # The derived per-metre rate must equal the printed coil price divided by
    # the printed coil length. This is the number the calculation sheet uses.
    bad = []
    for r in live:
        if r.get("item_class") not in PW.LENGTH_PRICED:
            continue
        want = PW.rate_per_metre(r.get("rate"), r.get("rate_uom"),
                                 r.get("coil_length_m"))
        got = r.get("rate_per_m")
        if want is None and got is None:
            continue
        if want is None or got is None or abs(float(want) - float(got)) > 1e-9:
            bad.append(f"{r.get('product_code')}: {got} != {want}")
    chk(not bad, "every length-priced row's per-metre rate = rate / length",
        "; ".join(bad[:5]))

    # A wire code is self-describing, so it can be re-derived and compared.
    bad = []
    for r in live:
        if r.get("item_class") not in PW.WIRE_SHAPED:
            continue
        dec = PW.parse_wire_code(r.get("product_code"))
        if dec is None:
            bad.append(f"{r.get('product_code')}: will not decode")
        elif PW.norm_num(dec["size_mm2"]) != PW.norm_num(r.get("size_mm2")) \
                or dec["wire_family"] != r.get("wire_family") \
                or float(dec["coil_length_m"]) != float(r.get("coil_length_m")):
            bad.append(f"{r.get('product_code')}: decodes to {dec}")
    chk(not bad, "every wire code re-decodes to its own row's spec",
        "; ".join(bad[:5]))

    # item_class is OUT of the identity key on purpose, so this is the guard:
    # one printed code must never be filed under two of our classes.
    seen = {}
    bad = []
    for r in live:
        k = (PW.norm_text(r.get("brand")), PW.norm_code(r.get("product_code")))
        c = r.get("item_class")
        if k in seen and seen[k] != c:
            bad.append(f"{r.get('product_code')}: {seen[k]} and {c}")
        seen[k] = c
    chk(not bad, "no code is filed under two item classes within a brand",
        "; ".join(bad[:5]))

    bad = [r.get("product_code") for r in live
           if r.get("item_class") in PW.MODULE_REQUIRED
           and r.get("module_size") in (None, "", "NA")]
    chk(not bad, "every cover plate and box states a module size",
        ", ".join(bad[:8]))

    bad = [r.get("product_code") for r in live
           if r.get("item_class") in PW.CONDUIT_SHAPED
           and r.get("conduit_od_mm") in (None, "")]
    chk(not bad, "every conduit and fitting states an OD", ", ".join(bad[:8]))

    bad = [r.get("product_code") for r in live
           if r.get("item_class") == "JUNCTION_BOX"
           and (r.get("ways") not in (1, 2, 3, 4)
                or r.get("box_style") in (None, "", "NA"))]
    chk(not bad, "every junction box states ways AND style "
                 "(ways alone never identifies one)", ", ".join(bad[:8]))

    # The North India twin is the same pipe in a different bundle. If a rate was
    # mistyped on one of the pair, this is what catches it -- and on a list with
    # no text layer it is the only arithmetic check available.
    by_code = {(PW.norm_text(r.get("brand")),
                PW.norm_code(r.get("product_code"))): r for r in live}
    bad = []
    for (b, code), r in by_code.items():
        if not code.endswith("NI"):
            continue
        base = by_code.get((b, code[:-2]))
        if base is None:
            bad.append(f"{r.get('product_code')}: no base twin")
        elif base.get("rate") is not None and r.get("rate") is not None \
                and abs(float(base["rate"]) - float(r["rate"])) > 0.005:
            bad.append(f"{r.get('product_code')}: {r['rate']} != base "
                       f"{base['rate']}")
    chk(not bad, "every North India code has a base twin at the same rate",
        "; ".join(bad[:5]))

    sigs = [PW.variant_sig(r) for r in live]
    dup = {s for s in sigs if sigs.count(s) > 1}
    chk(not dup, "no duplicate live identities", str(list(dup)[:3]))

    # A price basis is a property of the DOCUMENT, so a brand carrying two means
    # two lists got merged.
    bad = [b for b in by
           if len({r.get("price_basis") for v in by[b].values() for r in v}) > 1]
    chk(not bad, "no brand mixes two price bases", ", ".join(bad))

    known = {PW.norm_text(r.get("canonical_name")) for r in brands}
    bad = sorted({r.get("brand") for r in live
                  if PW.norm_text(r.get("brand")) not in known})
    chk(not bad, "every brand in the catalog is a registered brand",
        ", ".join(bad))

    # Kit-readiness: the SOP asks for a 1M / 2M / 3M plate and backbox by name,
    # so the book is only useful if each of those resolves.
    missing = []
    for m in (1, 2, 3):
        for cls in ("COVER_PLATE", "BOX_METAL_FLUSH"):
            hit = [r for r in book_live if r.get("item_class") == cls
                   and r.get("module_min") is not None
                   and float(r["module_min"]) <= m <= float(r["module_max"])]
            if not hit:
                missing.append(f"{m}M {cls}")
    chk(not missing, "a 1M / 2M / 3M plate and backbox each resolve "
                     "(what the SOP's point kits ask for)", ", ".join(missing))

    # METAL CONDUIT, reversed 2026-07-30. This check used to assert the
    # opposite -- that no MS or GI row could exist -- because the excerpt
    # carried none and no price list for BEC or AKG was ever found, so the only
    # way to answer a metal query would have been to substitute a PVC rate.
    # The full Precision book prices metal conduit outright (folio 13,
    # Sr 350-359), so the honest guard is no longer "never answer" but "only
    # ever answer from a real list": every metal row must carry a rate and name
    # the document it came from.
    metal = [r for r in book_live
             if r.get("item_class") == "CONDUIT"
             and r.get("conduit_material") in ("MS", "GI")]
    chk(len(metal) == 10,
        "metal conduit is priced from a real list (Precision folio 13: "
        "5 G.I. + 5 M.S. sizes)",
        f"expected 10 rows, found {len(metal)}")
    unsourced = [r.get("product_code") for r in live
                 if r.get("conduit_material") in ("MS", "GI")
                 and (r.get("rate") in (None, "")
                      or not str(r.get("source_pdf") or "").strip())]
    chk(not unsourced,
        "no metal row is priced without naming its source document",
        ", ".join(str(c) for c in unsourced[:5]))
    # The team's own calculation workbook carries MS at Rs 106/m and GI at
    # Rs 280/m against brands with no list behind either. Nothing in this book
    # may quietly reproduce those: a figure here must come off a printed page.
    ghosts = [r.get("brand") for r in metal
              if str(r.get("brand")).upper() in ("BEC", "AKG")]
    chk(not ghosts,
        "no metal conduit is attributed to BEC or AKG (still no list for "
        "either)", ", ".join(str(g) for g in ghosts[:5]))

    return fails


def _check_anchors(master):
    live = [r for r in PW.read_sheet(master, "catalog")
            if not r.get("superseded")]
    ix = {(PW.norm_text(r.get("brand")), PW.norm_code(r.get("product_code"))): r
          for r in live}
    loaded = {PW.norm_text(r.get("brand")) for r in live}

    print("\n--- golden anchors ---")
    ok = pend = fail = 0
    for brand, code, rate, rpm, module, note in ANCHORS:
        b = PW.norm_text(brand)
        tag = f"{brand} {code}"
        if b not in loaded:
            print(f"PEND {tag:32s} {note}")
            pend += 1
            continue
        r = ix.get((b, PW.norm_code(code)))
        if r is None:
            print(f"FAIL {tag:32s} not in the book -- {note}")
            fail += 1
            continue
        probs = []
        if rate is not None:
            got = r.get("rate")
            if got is None or abs(float(got) - rate) > 0.005:
                probs.append(f"rate {got} != {rate}")
        if rpm is not None:
            got = r.get("rate_per_m")
            if got is None or abs(float(got) - rpm) > 1e-6:
                probs.append(f"per_m {got} != {rpm}")
        if module is not None and r.get("module_size") != module:
            probs.append(f"module {r.get('module_size')} != {module}")
        if probs:
            print(f"FAIL {tag:32s} {'; '.join(probs)} -- {note}")
            fail += 1
        else:
            print(f"OK   {tag:32s} {note}")
            ok += 1
    print(f"\nanchors: {ok} passed, {fail} failed, {pend} pending "
          "(brand not yet ingested)")
    return fail


def main(master, only_brand=None, anchors=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    fails = _report(master, only_brand)
    if anchors:
        fails += _check_anchors(master)
    return 1 if fails else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    brand = None
    if "--brand" in args:
        brand = args[args.index("--brand") + 1]
    raise SystemExit(main(args[0], brand, "--anchors" in args))
