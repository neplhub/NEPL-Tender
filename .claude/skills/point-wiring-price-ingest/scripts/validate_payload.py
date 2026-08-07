"""Gate a catalog.json payload BEFORE anything touches the master.

    python validate_payload.py "<staging>/<brand>_catalog.json"

Exits non-zero on any ERROR. Warnings never block -- they are for a human to
eyeball. Contract: references/payload-schema.md.

This runs before backup_master.py, so a refusal costs nothing.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def main(path):
    if not os.path.exists(path):
        print(f"ERROR: payload not found: {path}")
        return 1
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)

    errors, warnings = [], []

    # --- envelope -------------------------------------------------------
    for k in ("brand", "effective_date", "source_pdf", "price_basis", "rows"):
        if not payload.get(k):
            errors.append(f"envelope: missing {k}")
    if errors:
        return _report(errors, warnings)

    eff = str(payload["effective_date"])
    if len(eff) != 10 or eff[4] != "-" or eff[7] != "-":
        errors.append(f"envelope: effective_date {eff!r} is not YYYY-MM-DD")
    if payload["price_basis"] not in PW.PRICE_BASIS:
        errors.append(f"envelope: unknown price_basis "
                      f"{payload['price_basis']!r}")
    db = payload.get("date_basis", "ASSUMED")
    if db not in PW.DATE_BASIS:
        errors.append(f"envelope: unknown date_basis {db!r}")
    elif db != "PRINTED_WEF":
        # Two of the three lists print no date at all. That is legal, but it
        # must be visible rather than silently equivalent to a printed one.
        warnings.append(f"envelope: effective_date is {db}, not printed on the "
                        "list -- confirm it and say so in the report")
    sk = payload.get("source_kind", "PRICE_LIST_PDF")
    if sk not in PW.SOURCE_KINDS:
        errors.append(f"envelope: unknown source_kind {sk!r}")

    rows = payload["rows"]
    seen = {}

    for i, r in enumerate(rows):
        tag = r.get("product_code") or f"row[{i}]"

        code = (r.get("product_code") or "").strip()
        if not code:
            errors.append(f"{tag}: no product_code -- mint one with "
                          "pwlib.synth_code() rather than leaving it blank")
            continue

        cls = r.get("item_class")
        if cls not in PW.ITEM_CLASSES:
            errors.append(f"{tag}: unknown item_class {cls!r}")
            continue

        # --- closed vocabularies ---------------------------------------
        for field, vocab in (("conduit_grade", PW.CONDUIT_GRADES),
                             ("conduit_material", PW.CONDUIT_MATERIALS),
                             ("box_style", PW.BOX_STYLES),
                             ("box_depth", PW.BOX_DEPTHS),
                             ("pack_region", PW.PACK_REGIONS),
                             ("finish", PW.FINISHES),
                             ("pole_config", PW.POLE_CONFIGS),
                             ("stock_status", PW.STOCK_STATUS),
                             ("wire_family", PW.WIRE_FAMILIES),
                             ("rate_uom", PW.RATE_UOMS),
                             ("module_size", PW.MODULE_SIZES)):
            v = r.get(field)
            if v is not None and v != "" and v not in vocab:
                errors.append(f"{tag}: unknown {field} {v!r}")

        # --- identity: two rows for one printed code -------------------
        # This is the check that catches a table transcribed twice, which on a
        # vision-only list is the likeliest single mistake.
        sig = PW.norm_code(code)
        if sig in seen:
            errors.append(f"{tag}: duplicate identity, already at row "
                          f"{seen[sig]} -- a table read twice?")
        else:
            seen[sig] = i

        # --- the rate ---------------------------------------------------
        rate = r.get("rate")
        uom = r.get("rate_uom", "per_piece")
        if rate is not None and rate != "":
            if not _is_num(rate):
                errors.append(f"{tag}: rate {rate!r} is not a number")
            elif not (PW.RATE_MIN <= float(rate) <= PW.RATE_MAX):
                errors.append(f"{tag}: rate {rate} outside "
                              f"{PW.RATE_MIN}-{PW.RATE_MAX}")

        # A coil price is meaningless without the coil length -- it is the
        # divisor for the per-metre rate the calculation sheet consumes.
        if uom == "per_coil":
            cl = r.get("coil_length_m")
            if not _is_num(cl) or float(cl) <= 0:
                errors.append(f"{tag}: rate_uom per_coil needs a positive "
                              f"coil_length_m, got {cl!r}")
        elif r.get("coil_length_m") not in (None, ""):
            warnings.append(f"{tag}: coil_length_m set on a {uom} row")

        # --- shape-specific rules --------------------------------------
        if cls in PW.WIRE_SHAPED:
            if not _is_num(r.get("size_mm2")):
                errors.append(f"{tag}: a wire row needs size_mm2")
            if r.get("wire_family") not in PW.WIRE_FAMILIES:
                errors.append(f"{tag}: a wire row needs a wire_family")
            if uom != "per_coil":
                warnings.append(f"{tag}: wire priced {uom}, not per_coil")
            # The code is self-describing, so it is a free cross-check on the
            # transcription. A mismatch is an ERROR: with 32 rows and a
            # decoder there is no excuse for a silent slip.
            dec = PW.parse_wire_code(code)
            if dec is None:
                warnings.append(f"{tag}: wire code does not decode -- is it a "
                                "Havells basic code?")
            else:
                if _is_num(r.get("size_mm2")) and \
                        PW.norm_num(dec["size_mm2"]) != \
                        PW.norm_num(r.get("size_mm2")):
                    errors.append(
                        f"{tag}: code decodes to {dec['size_mm2']} sq.mm but "
                        f"the row states {r.get('size_mm2')}")
                if dec["wire_family"] != r.get("wire_family"):
                    errors.append(
                        f"{tag}: code decodes to {dec['wire_family']} but the "
                        f"row states {r.get('wire_family')} -- remember "
                        "WSFFDN covers FR *and* Home Shield, separated by the "
                        "coil letter")
                if _is_num(r.get("coil_length_m")) and \
                        float(dec["coil_length_m"]) != \
                        float(r["coil_length_m"]):
                    errors.append(
                        f"{tag}: code decodes to a {dec['coil_length_m']} m "
                        f"coil but the row states {r['coil_length_m']} m")

        elif cls in PW.CABLE_SHAPED:
            # Multicore / telecom / coax / CCTV / speaker / LAN, all Havells
            # pages 4-6. These are NOT single-core wire: a lookup for "2.5
            # sq.mm wire" must never return a 3-core sheathed cable at 14x the
            # price, which is why they are their own classes and are checked
            # on their own terms.
            if uom != "per_coil":
                warnings.append(f"{tag}: cable priced {uom}, not per_coil")
            if r.get("wire_family") is not None:
                errors.append(f"{tag}: wire_family is for SINGLE-CORE wire "
                              "only -- a multicore or telecom cable is not a "
                              "member of the FR / FR-LSH / Home Shield range")
            # Each shape must carry whatever identifies it. A coax or LAN
            # cable genuinely has neither cores nor pairs -- the printed label
            # is its identity -- so those are keyed on the description.
            if cls in ("WIRE_MULTICORE", "CABLE_SUBMERSIBLE"):
                n = r.get("cores")
                if not _is_num(n) or not (2 <= int(n) <= 19):
                    errors.append(f"{tag}: a multicore cable needs cores "
                                  f"2-19, got {n!r}")
                if not _is_num(r.get("size_mm2")):
                    errors.append(f"{tag}: a multicore cable needs size_mm2")
            elif cls == "CABLE_TELECOM":
                n = r.get("pairs")
                if not _is_num(n) or int(n) < 1:
                    errors.append(f"{tag}: telecom cable is sized by PAIRS, "
                                  f"got {n!r}")
            elif not (r.get("description") or "").strip():
                errors.append(f"{tag}: {cls} has no cores and no pairs, so its "
                              "printed label is its only identity -- it must "
                              "carry a description")

        elif cls in PW.RECT_SHAPED:
            # Rectangular or free-form: trunking, adaptable and all-weather
            # boxes, lids, cable ties, cement, tape. No conduit OD exists for
            # any of them, and requiring one would have forced a fiction.
            if r.get("conduit_od_mm") not in (None, ""):
                errors.append(f"{tag}: {cls} has no conduit OD -- its size is "
                              "its own geometry, in size_w_mm/size_h_mm")
            # Some of these genuinely have no mm dimension on the page, and
            # inventing one would be fabricating precision the supplier never
            # printed. Solvent cement is sized in ml; the junction linker's
            # size cell reads "Standard"; and the surface / flush switch boxes
            # and their lids are printed in INCHES only (3" x 3"). Note the
            # contrast with the folio-08 adaptable boxes, which print inches
            # AND the mm equivalent -- those do carry real dimensions.
            _no_geom = {"SOLVENT_CEMENT", "JUNCTION_LINKER",
                        "SURFACE_SWITCH_BOX", "SWITCH_BOX_FLUSH",
                        "SWITCH_BOX_LID"}
            if cls not in _no_geom and not _is_num(r.get("size_w_mm")):
                errors.append(f"{tag}: {cls} needs at least size_w_mm")
            for f in ("size_w_mm", "size_h_mm", "size_d_mm"):
                v = r.get(f)
                if v is not None and v != "" and (
                        not _is_num(v) or float(v) <= 0):
                    errors.append(f"{tag}: {f} {v!r} is not a positive number")
            if cls in ("TRUNKING", "PANEL_TRUNKING", "PANEL_TRUNKING_COVER"):
                if uom != "per_metre":
                    warnings.append(f"{tag}: trunking priced {uom}, "
                                    "not per_metre")

        elif cls in PW.CONDUIT_SHAPED:
            od = r.get("conduit_od_mm")
            if not _is_num(od):
                errors.append(f"{tag}: a conduit-shaped row needs "
                              "conduit_od_mm")
            elif not (PW.OD_MIN <= float(od) <= PW.OD_MAX):
                errors.append(f"{tag}: conduit_od_mm {od} outside "
                              f"{PW.OD_MIN}-{PW.OD_MAX}")
            if cls == "CONDUIT":
                # LMS / MMS / HMS is a PVC concept -- IS 9537 Part 3 grades
                # round PVC conduit by mechanical stress. Metal conduit is
                # Part 2 and has NO such grade: it is specified by wall
                # thickness (1.4-1.6 mm to 32 mm, 1.6-2.0 mm at 40 and 50).
                # Demanding a grade of it would force a fabricated value into
                # the book, so the rule is material-aware rather than the data
                # being bent to fit it.
                _metal = r.get("conduit_material") in ("GI", "MS")
                if (not _metal
                        and r.get("conduit_grade") in (None, "", "NA")
                        and "SPECIAL_SIZE" not in (r.get("variant_tag") or "")):
                    errors.append(f"{tag}: a PVC pipe needs a mechanical grade "
                                  "(or SPECIAL_SIZE with a wall thickness)")
                if _metal and r.get("conduit_grade") not in (None, "", "NA"):
                    errors.append(f"{tag}: metal conduit has no LMS/MMS/HMS "
                                  f"grade, got {r.get('conduit_grade')!r}")
                if r.get("conduit_material") in (None, "", "NA"):
                    errors.append(f"{tag}: a pipe needs a material")
                if uom != "per_metre":
                    warnings.append(f"{tag}: pipe priced {uom}, not per_metre")
            if cls == "JUNCTION_BOX":
                if r.get("ways") not in (1, 2, 3, 4):
                    errors.append(f"{tag}: a junction box needs ways 1-4, got "
                                  f"{r.get('ways')!r}")
                if r.get("box_style") in (None, "", "NA"):
                    # ways alone never identifies a box: angle-2-way and
                    # through-2-way are different products.
                    errors.append(f"{tag}: a junction box needs a box_style -- "
                                  "ways alone does not identify one")
            if cls == "REDUCER" and not _is_num(r.get("conduit_od2_mm")):
                errors.append(f"{tag}: a reducer needs conduit_od2_mm")
            # The North-India twin is the same pipe in a different bundle, so
            # it must be present as its own printed code, at the same rate.
            if str(code).upper().replace(" ", "").endswith("NI") and \
                    r.get("pack_region") != "NORTH_INDIA":
                warnings.append(f"{tag}: code ends NI but pack_region is "
                                f"{r.get('pack_region')!r}")

        else:  # MODULAR_SHAPED
            if uom != "per_piece":
                warnings.append(f"{tag}: a module priced {uom}, not per_piece")
            ms = r.get("module_size")
            if cls in PW.MODULE_REQUIRED and (ms in (None, "", "NA")):
                errors.append(f"{tag}: a {cls} must state its module size -- "
                              "that is what the point kit asks for by name")
            if ms not in (None, "", "NA"):
                lo, hi = r.get("module_min"), r.get("module_max")
                if not _is_num(lo) or not _is_num(hi):
                    errors.append(f"{tag}: module_size {ms} needs "
                                  "module_min and module_max")
                elif lo > hi:
                    errors.append(f"{tag}: module range {lo}-{hi} runs "
                                  "backwards")
                elif not (PW.MODULE_LO <= lo <= PW.MODULE_HI
                          and PW.MODULE_LO <= hi <= PW.MODULE_HI):
                    errors.append(f"{tag}: module range {lo}-{hi} outside "
                                  f"{PW.MODULE_LO}-{PW.MODULE_HI}")
            elif cls not in PW.MODULE_REQUIRED:
                warnings.append(f"{tag}: {cls} states no module size")

        if PW.is_synthetic(code) and not (r.get("notes") or "").strip():
            warnings.append(f"{tag}: synthetic code with no notes explaining "
                            "why the supplier printed none")

    # --- one document, one basis ----------------------------------------
    # A price basis is a property of the DOCUMENT, so a payload that carries two
    # means two lists got merged.
    row_bases = {r.get("price_basis") for r in rows if r.get("price_basis")}
    if len(row_bases) > 1:
        errors.append(f"rows carry {len(row_bases)} different price_basis "
                      f"values {sorted(row_bases)} -- two lists merged?")

    return _report(errors, warnings, len(rows))


def _report(errors, warnings, n_rows=0):
    if warnings:
        print(f"{len(warnings)} warning(s):")
        for w in warnings[:20]:
            print("  WARN ", w)
        if len(warnings) > 20:
            print(f"  ... and {len(warnings) - 20} more")
    if errors:
        print(f"{len(errors)} ERROR(s) -- payload REFUSED:")
        for e in errors[:40]:
            print("  ERROR", e)
        if len(errors) > 40:
            print(f"  ... and {len(errors) - 40} more")
        return 1
    print(f"payload OK: {n_rows} rows, 0 errors, {len(warnings)} warnings")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
