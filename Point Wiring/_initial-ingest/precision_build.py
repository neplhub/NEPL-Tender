"""Turn the transcribed folio tables in `precision_folios` into catalog rows.

Split from the transcription on purpose: `precision_folios.py` is WHAT THE PAGE
SAYS and nothing else, this file is what we take it to MEAN. A mistake in the
first is a misreading and is fixed by looking at the PNG again; a mistake here
is a classification and is fixed by argument.

Every table declares its spec EXPLICITLY rather than going through
pwlib.parse_conduit_code. These folios use at least a dozen code grammars
(PT2012 is 20x12 mm of trunking, PGIC 20 is 20 mm of galvanised pipe,
PAB 139119OL is a 139x119 mm enclosure, PCT 150 3.6 is a 150x3.6 mm tie), and
the same trailing letter means different things in different ranges. Widening
the conduit decoder to swallow all of it would make it guess where it currently
refuses, and the folio-02 OD cross-check that depends on it would go soft.

The transcription is cross-checked instead by `precision_folios._dims_in_code`:
the FIRST printed dimension must appear in the code's own digit stream. That
catches a transposed digit, which on a vision-only read is the likeliest slip.
"""
from precision_folios import (  # noqa: F401
    _mk, _box, _fitting, _wh,
    _C_FITTING, _C_PP, _C_GREY, _C_TRUNK, _C_WHITE, _C_TIE,
    HSN_PVC_FITTING, HSN_SOLVENT, HSN_TAPE, HSN_SPRING, HSN_AWB,
    HSN_METAL_PIPE, HSN_METAL_FITTING, HSN_METAL_FAN_BOX,
    HSN_TRUNK_PROFILE, HSN_PANEL_TRUNK, HSN_FLEX_PP, HSN_FLEX_SWR,
    HSN_FLEX_STEEL, HSN_TIE,
    F03_TERMINAL_1W, F03_ANGLE_2W, F03_THROUGH_2W, F03_TEE_3W,
    F03_INTERSECTION_4W, F03_DEEP_TERMINAL_1W, F03_DEEP_ANGLE_2W,
    F03_DEEP_THROUGH_2W, F03_DEEP_TEE_3W,
    F04_DEEP_INTERSECTION_4W, F04_BRANCH_2W_U, F04_BRANCH_3W_Y,
    F04_BRANCH_4W_H, F04_BACK_OUTLET_1W, F04_BACK_OUTLET_THROUGH_2W,
    F04_BACK_OUTLET_ANGLE_2W, F04_BACK_OUTLET_TEE_3W,
    F04_LID_WITH_SCREW, F04_LID_WITHOUT_SCREW, F04_LID_TERMINAL_1W,
    F06_BRANCH_2W_UL, F06_BRANCH_3W_YL, F06_BRANCH_4W_HL,
    F06_BACK_OUTLET_1W_L, F06_BACK_OUTLET_THROUGH_2W_L,
    F06_BACK_OUTLET_ANGLE_2W_L, F06_BACK_OUTLET_TEE_3W_L,
    F06_PP_INTERSECTION_4W, F06_PP_DEEP_INTERSECTION_4W,
    F06_EXTENSION_RING, F06_LOOP_IN_BOX,
    F08_END_CAP, F08_MALE_BUSH, F08_FEMALE_BUSH, F08_ROUND_ELBOW,
    F08_ROUND_TEE, F08_INSPECTION_ELBOW, F08_INSPECTION_TEE,
    F08_INSPECTION_BEND, F08_ADAPTABLE_BOX, F08_SURFACE_SWITCH_BOX,
    F09_SWITCH_BOX_LID, F09_FLUSH_SWITCH_BOX, F09_FAN_BOX,
    F09_METAL_FAN_BOX, F09_SOLVENT_CEMENT, F09_INSULATION_TAPE,
    F09_BENDING_SPRING,
    F11_AWB_OPAQUE_KNOCKOUT, F11_AWB_OPAQUE_NO_KNOCKOUT,
    F11_AWB_TRANSPARENT, F11_PG_GLAND,
    F13_GI_PIPE, F13_MS_PIPE, F13_GI_BOX_TERMINAL_1W,
    F13_MS_BOX_TERMINAL_1W, F13_GI_BOX_THROUGH_2W, F13_MS_BOX_THROUGH_2W,
    F13_GI_BOX_TEE_3W, F13_MS_BOX_TEE_3W,
    F14_GI_BOX_INTERSECTION_4W, F14_MS_BOX_INTERSECTION_4W,
    F14_GI_INSPECTION_BEND, F14_MS_INSPECTION_BEND, F14_MS_NORMAL_BEND,
    F14_GI_NORMAL_BEND,
    F16_MINI_TRUNKING, F16_MAXI_TRUNKING, F16_TRUNK_COUPLER,
    F16_TRUNK_ELBOW, F16_TRUNK_TEE, F16_TRUNK_INTERNAL_BEND,
    F17_TRUNK_EXTERNAL_BEND, F17_TRUNK_4WAY, F17_JUNCTION_LINKER,
    F17_TRUNK_SWITCH_BOX, F17_FAB_ELBOW, F17_FAB_TEE,
    F17_FAB_INTERNAL_ANGLE, F17_FAB_EXTERNAL_ANGLE, F17_FAB_END_CAP,
    F19_PANEL_TRUNK_STD_SLOT, F19_PANEL_TRUNK_THIN_SLOT,
    F19_PANEL_TRUNK_COVER,
    F21_PP_FLEXIBLE, F21_PVC_FLEXIBLE, F22_CORRUGATED_GLAND,
    F22_STEEL_WIRE_PIPE, F22_STEEL_WIRE_GLAND, F22_GALV_STEEL_FLEXIBLE,
    F22_GALV_STEEL_PVC_COATED, F24_CABLE_TIE,
)

_BOX_WITHOUT_LID = "CIRCULAR BOX WITHOUT LID"
_BOX_WITH_LID = "CIRCULAR BOX WITH LID & SCREW"


def build_rows():
    """Every row from the folios the excerpt lacked. -> (rows, problems)."""
    rows, bad = [], []

    def add(pair):
        got, prob = pair
        rows.extend(got)
        bad.extend(prob)

    def tag(pair, value):
        got, prob = pair
        for r in got:
            r["variant_tag"] = value
        return got, prob

    # --- folio 03, PDF page 4: circular box WITHOUT lid ------------------
    F = _BOX_WITHOUT_LID
    for tbl, ways, style, depth, lbl in (
            (F03_TERMINAL_1W, 1, "TERMINAL", "STANDARD", "TERMINAL 1 WAY"),
            (F03_ANGLE_2W, 2, "ANGLE", "STANDARD", "ANGLE 2 WAY"),
            (F03_THROUGH_2W, 2, "THROUGH", "STANDARD", "THROUGH 2 WAY"),
            (F03_TEE_3W, 3, "TEE", "STANDARD", "TEE 3 WAY"),
            (F03_INTERSECTION_4W, 4, "INTERSECTION", "STANDARD",
             "INTERSECTION 4 WAY"),
            (F03_DEEP_TERMINAL_1W, 1, "TERMINAL", "DEEP", "TERMINAL 1 WAY"),
            (F03_DEEP_ANGLE_2W, 2, "ANGLE", "DEEP", "ANGLE 2 WAY"),
            (F03_DEEP_THROUGH_2W, 2, "THROUGH", "DEEP", "THROUGH 2 WAY"),
            (F03_DEEP_TEE_3W, 3, "TEE", "DEEP", "TEE 3 WAY")):
        name = (f"DEEP {F} - {lbl}" if depth == "DEEP" else f"{F} - {lbl}")
        add(_box(tbl, name, "03", 4, ways, style, depth, _C_FITTING))

    # --- folio 04, PDF page 5 --------------------------------------------
    add(_box(F04_DEEP_INTERSECTION_4W, f"DEEP {F} - INTERSECTION 4 WAY",
             "04", 5, 4, "INTERSECTION", "DEEP", _C_FITTING))
    for tbl, ways, style, lbl in (
            (F04_BRANCH_2W_U, 2, "BRANCH_U", "BRANCH 2 WAY (U)"),
            (F04_BRANCH_3W_Y, 3, "BRANCH_Y", "BRANCH 3 WAY (Y)"),
            (F04_BRANCH_4W_H, 4, "BRANCH_H", "BRANCH 4 WAY (H)")):
        add(_box(tbl, f"{F} - {lbl}", "04", 5, ways, style, "STANDARD",
                 _C_FITTING))
    # A back outlet keeps its base style and carries the difference as a tag.
    for tbl, ways, style, lbl in (
            (F04_BACK_OUTLET_1W, 1, "TERMINAL", "BACK OUTLET 1 WAY"),
            (F04_BACK_OUTLET_THROUGH_2W, 2, "THROUGH",
             "BACK OUTLET THROUGH 2 WAY"),
            (F04_BACK_OUTLET_ANGLE_2W, 2, "ANGLE", "BACK OUTLET ANGLE 2 WAY"),
            (F04_BACK_OUTLET_TEE_3W, 3, "TEE", "BACK OUTLET TEE 3 WAY")):
        add(tag(_box(tbl, f"{F} - {lbl}", "04", 5, ways, style, "STANDARD",
                     _C_FITTING), "BACK_OUTLET"))
    _lid_note = (" Sized by the LID's own diameter, not a conduit OD. Printed"
                 " footnote: 65 - For 19/20/25mm JB, DJB & 32 DJB | 80 - For"
                 " 32/40mm JB | 93 - For 50mm JB.")
    for tbl, lbl, tg in ((F04_LID_WITH_SCREW, "CIRCULAR LID WITH SCREW",
                          "WITH_SCREW"),
                         (F04_LID_WITHOUT_SCREW, "CIRCULAR LID WITHOUT SCREW",
                          "WITHOUT_SCREW")):
        for sr, code, dia, pc_box, pc_carton, rate in tbl:
            rec, err = _mk(code, lbl, "04", 5, "CIRCULAR_LID", rate,
                           "per_piece", HSN_PVC_FITTING, pc_box,
                           f"{pc_box}/{pc_carton}", _C_FITTING, _lid_note,
                           dims=(dia,), sr=sr, size_w_mm=dia, variant_tag=tg)
            (bad if err else rows).append(err or rec)
    add(tag(_box(F04_LID_TERMINAL_1W, f"{_BOX_WITH_LID} - TERMINAL 1 WAY",
                 "04", 5, 1, "TERMINAL", "STANDARD", _C_FITTING),
            "WITH_LID"))

    # --- folio 06, PDF page 7 --------------------------------------------
    for tbl, ways, style, lbl in (
            (F06_BRANCH_2W_UL, 2, "BRANCH_U", "BRANCH 2 WAY (U)"),
            (F06_BRANCH_3W_YL, 3, "BRANCH_Y", "BRANCH 3 WAY (Y)"),
            (F06_BRANCH_4W_HL, 4, "BRANCH_H", "BRANCH 4 WAY (H)")):
        add(tag(_box(tbl, f"{_BOX_WITH_LID} - {lbl}", "06", 7, ways, style,
                     "STANDARD", _C_FITTING), "WITH_LID"))
    for tbl, ways, style, lbl in (
            (F06_BACK_OUTLET_1W_L, 1, "TERMINAL", "BACK OUTLET 1 WAY"),
            (F06_BACK_OUTLET_THROUGH_2W_L, 2, "THROUGH",
             "BACK OUTLET THROUGH 2 WAY"),
            (F06_BACK_OUTLET_ANGLE_2W_L, 2, "ANGLE",
             "BACK OUTLET ANGLE 2 WAY"),
            (F06_BACK_OUTLET_TEE_3W_L, 3, "TEE", "BACK OUTLET TEE 3 WAY")):
        add(tag(_box(tbl, f"{_BOX_WITH_LID} - {lbl}", "06", 7, ways, style,
                     "STANDARD", _C_FITTING), "BACK_OUTLET|WITH_LID"))
    add(tag(_box(F06_PP_INTERSECTION_4W,
                 f"PP {_BOX_WITH_LID} - INTERSECTION 4 WAY", "06", 7, 4,
                 "INTERSECTION", "STANDARD", _C_PP, material="PP"),
            "WITH_LID"))
    add(tag(_box(F06_PP_DEEP_INTERSECTION_4W,
                 f"PP DEEP {_BOX_WITH_LID} - INTERSECTION 4 WAY", "06", 7, 4,
                 "INTERSECTION", "DEEP", _C_PP, material="PP"), "WITH_LID"))
    add(_fitting(F06_EXTENSION_RING, "CIRCULAR EXTENSION RING", "06", 7,
                 "EXTENSION_RING", _C_FITTING))
    for sr, code, od, punch, pc_box, pc_carton, rate in F06_LOOP_IN_BOX:
        rec, err = _mk(code, "LOOP IN BOX", "06", 7, "LOOP_IN_BOX", rate,
                       "per_piece", HSN_PVC_FITTING, pc_box,
                       f"{pc_box}/{pc_carton}", _C_FITTING,
                       f" Printed size cell reads '{od} ({punch} punch)'.",
                       dims=(od,), sr=sr, conduit_od_mm=od,
                       variant_tag=f"{punch}_PUNCH")
        (bad if err else rows).append(err or rec)

    # --- folio 08, PDF page 9 --------------------------------------------
    for tbl, lbl, cls, extra in (
            (F08_END_CAP, "END CAP", "END_CAP", ""),
            (F08_MALE_BUSH, "MALE BUSH ADAPTOR", "BUSH_ADAPTOR", ""),
            (F08_FEMALE_BUSH, "FEMALE BUSH ADAPTOR", "BUSH_ADAPTOR", ""),
            (F08_ROUND_ELBOW, "ROUND ELBOW", "ELBOW", ""),
            (F08_ROUND_TEE, "ROUND TEE", "TEE_FITTING", ""),
            (F08_INSPECTION_ELBOW, "INSPECTION ELBOW", "ELBOW",
             " Inspection type."),
            (F08_INSPECTION_TEE, "INSPECTION TEE", "TEE_FITTING",
             " Inspection type."),
            (F08_INSPECTION_BEND, "INSPECTION BEND", "BEND",
             " Inspection type.")):
        got, prob = _fitting(tbl, lbl, "08", 9, cls, _C_FITTING, extra=extra)
        if extra:
            for r in got:
                r["variant_tag"] = "INSPECTION"
        add((got, prob))
    for (sr, code, inch, w, h, d, pc_box, pc_carton, rate,
         knock) in F08_ADAPTABLE_BOX:
        rec, err = _mk(code, "ADAPTABLE BOX WITH LID", "08", 9,
                       "ADAPTABLE_BOX", rate, "per_piece", HSN_PVC_FITTING,
                       pc_box,
                       f"{pc_box if pc_box is not None else '-'}/{pc_carton}",
                       _C_FITTING,
                       f" Printed size {inch} ({w}x{h}x{d} mm)."
                       + (f" {knock}." if knock else ""),
                       dims=(w,), sr=sr, size_w_mm=w, size_h_mm=h,
                       size_d_mm=d)
        (bad if err else rows).append(err or rec)
    for sr, code, inch, pc_box, pc_carton, rate, note in (
            F08_SURFACE_SWITCH_BOX):
        rec, err = _mk(code, "SURFACE SWITCH BOX", "08", 9,
                       "SURFACE_SWITCH_BOX", rate, "per_piece",
                       HSN_PVC_FITTING, pc_box, f"{pc_box}/{pc_carton}",
                       _C_WHITE,
                       f" Printed size {inch}, in inches -- the page gives no"
                       f" mm equivalent.{' ' + note + '.' if note else ''}",
                       dims=None, sr=sr)
        (bad if err else rows).append(err or rec)

    # --- folio 09, PDF page 10 -------------------------------------------
    for tbl, lbl, cls in ((F09_SWITCH_BOX_LID, "SWITCH BOX LID",
                           "SWITCH_BOX_LID"),
                          (F09_FLUSH_SWITCH_BOX, "FLUSH MOUNTED SWITCH BOX",
                           "SWITCH_BOX_FLUSH")):
        for sr, code, inch, pc_box, pc_carton, rate, note in tbl:
            rec, err = _mk(code, lbl, "09", 10, cls, rate, "per_piece",
                           HSN_PVC_FITTING, pc_box, f"{pc_box}/{pc_carton}",
                           _C_WHITE,
                           f" Printed size {inch}, in inches."
                           + (f" {note}." if note else ""),
                           dims=None, sr=sr)
            (bad if err else rows).append(err or rec)
    for sr, code, od, size_text, pc_box, pc_carton, rate, tg in F09_FAN_BOX:
        rec, err = _mk(code, "FAN BOX", "09", 10, "FAN_BOX", rate,
                       "per_piece", HSN_PVC_FITTING, pc_box,
                       f"{pc_box}/{pc_carton}", "Black",
                       f" Printed size cell reads '{size_text}'.",
                       dims=(od,), sr=sr, conduit_od_mm=od, variant_tag=tg)
        (bad if err else rows).append(err or rec)
    for sr, code, od, size_text, pc_box, pc_carton, rate, note in (
            F09_METAL_FAN_BOX):
        rec, err = _mk(code, "METAL FAN BOX WITH ROD", "09", 10, "FAN_BOX",
                       rate, "per_piece", HSN_METAL_FAN_BOX, pc_box,
                       f"{pc_box}/{pc_carton}", "Brown",
                       f" Printed size cell reads '{size_text}'. {note}."
                       " METAL, its own HSN 73072900 -- not the PVC fan box.",
                       dims=(od,), sr=sr, conduit_od_mm=od,
                       conduit_material="MS", variant_tag="WITH_ROD|METAL")
        (bad if err else rows).append(err or rec)
    for sr, code, ml, pc_box, pc_carton, rate in F09_SOLVENT_CEMENT:
        rec, err = _mk(code, "PVC SOLVENT CEMENT", "09", 10, "SOLVENT_CEMENT",
                       rate, "per_piece", HSN_SOLVENT, pc_box,
                       f"{pc_box if pc_box is not None else '-'}/{pc_carton}",
                       "Transparent",
                       f" Printed size {ml}. Priced per TIN, not by length or"
                       " diameter.", dims=None, sr=sr,
                       variant_tag=f"SIZE_{ml}")
        (bad if err else rows).append(err or rec)
    for sr, code, w, length_m, pc_box, pc_carton, rate in F09_INSULATION_TAPE:
        rec, err = _mk(code, "PVC ELECTRICAL INSULATION TAPE", "09", 10,
                       "INSULATION_TAPE", rate, "per_piece", HSN_TAPE,
                       pc_box, f"{pc_box}/{pc_carton}",
                       "Black, White, Red, Green, Blue, Yellow",
                       f" Printed size {w} mm x {length_m} Mtr.",
                       dims=(w,), sr=sr, size_w_mm=w)
        (bad if err else rows).append(err or rec)
    for sr, code, od, gauge, colour, pc_bag, pc_carton, rate in (
            F09_BENDING_SPRING):
        rec, err = _mk(code, f"BENDING SPRING - {gauge} GAUGE", "09", 10,
                       "BENDING_SPRING", rate, "per_piece", HSN_SPRING,
                       pc_bag, f"{pc_bag}/{pc_carton}", colour,
                       " All THREE gauges print IDENTICAL rates (265.00 at"
                       " 20 mm, 351.50 at 25 mm) -- recorded as printed."
                       " Suitable for 19mm LMS and 19mm MMS conduits also.",
                       dims=(od,), sr=sr, conduit_od_mm=od,
                       conduit_material="MS", variant_tag=gauge)
        (bad if err else rows).append(err or rec)

    # --- folio 11, PDF page 12: IP67 all-weather boxes -------------------
    for tbl, lbl, tg in (
            (F11_AWB_OPAQUE_KNOCKOUT,
             "ALL WEATHER BOX - OPAQUE LID WITH KNOCKOUT (ABS)",
             "OPAQUE_LID|KNOCKOUT"),
            (F11_AWB_OPAQUE_NO_KNOCKOUT,
             "ALL WEATHER BOX - OPAQUE LID WITHOUT KNOCKOUT (ABS)",
             "OPAQUE_LID"),
            (F11_AWB_TRANSPARENT,
             "ALL WEATHER BOX - TRANSPARENT LID WITHOUT KNOCKOUT (ABS)",
             "TRANSPARENT_LID")):
        for sr, code, w, h, d, pc_carton, rate in tbl:
            rec, err = _mk(code, lbl, "11", 12, "WEATHERPROOF_BOX", rate,
                           "per_piece", HSN_AWB, pc_carton,
                           f"{pc_carton} Pc/Carton", _C_GREY,
                           f" IP 67, ABS. Printed size {w} x {h} x {d} mm.",
                           dims=(w,), sr=sr, size_w_mm=w, size_h_mm=h,
                           size_d_mm=d, conduit_material="ABS",
                           variant_tag=tg)
            (bad if err else rows).append(err or rec)
    for sr, code, size, pc_carton, rate in F11_PG_GLAND:
        rec, err = _mk(code, "PG GLAND (PP)", "11", 12, "PG_GLAND", rate,
                       "per_piece", HSN_AWB, pc_carton,
                       f"{pc_carton} Pc/Carton", _C_GREY,
                       " Polypropylene, for the all-weather box range.",
                       dims=(size,), sr=sr, conduit_od_mm=size,
                       conduit_material="PP")
        (bad if err else rows).append(err or rec)

    # --- folio 13, PDF page 14: METAL CONDUIT ----------------------------
    # The table that put metal conduit back in scope. The team's own
    # calculation workbook carries MS at Rs 106/m and GI at Rs 280/m against
    # brands BEC and AKG with no list behind either figure; these are the
    # printed Precision rates.
    for tbl, mat, lbl, colour, extra in (
            (F13_GI_PIPE, "GI", "G.I. CONDUIT PIPE", "Silver",
             " Hot-dip galvanised."),
            (F13_MS_PIPE, "MS", "M.S. CONDUIT PIPE", "Black",
             " Treated and painted.")):
        for sr, code, od, pcm, bdl, rate in tbl:
            rec, err = _mk(code, lbl, "13", 14, "CONDUIT", rate, "per_metre",
                           HSN_METAL_PIPE, bdl, f"{pcm} = {bdl} Mtr/Bdl",
                           colour,
                           " IS 9537 Part-2. Wall 1.4-1.6 mm up to 32 mm,"
                           " 1.6-2.0 mm at 40 and 50 mm." + extra,
                           dims=(od,), sr=sr, conduit_od_mm=od,
                           conduit_material=mat, variant_tag="METAL")
            (bad if err else rows).append(err or rec)
    for tbl, mat, ways, style, lbl, colour, folio, page in (
            (F13_GI_BOX_TERMINAL_1W, "GI", 1, "TERMINAL", "TERMINAL 1 WAY",
             "Silver", "13", 14),
            (F13_MS_BOX_TERMINAL_1W, "MS", 1, "TERMINAL", "TERMINAL 1 WAY",
             "Black", "13", 14),
            (F13_GI_BOX_THROUGH_2W, "GI", 2, "THROUGH", "THROUGH 2 WAY",
             "Silver", "13", 14),
            (F13_MS_BOX_THROUGH_2W, "MS", 2, "THROUGH", "THROUGH 2 WAY",
             "Black", "13", 14),
            (F13_GI_BOX_TEE_3W, "GI", 3, "TEE", "TEE 3 WAY", "Silver",
             "13", 14),
            (F13_MS_BOX_TEE_3W, "MS", 3, "TEE", "TEE 3 WAY", "Black",
             "13", 14),
            (F14_GI_BOX_INTERSECTION_4W, "GI", 4, "INTERSECTION",
             "INTERSECTION 4 WAY", "Silver", "14", 15),
            (F14_MS_BOX_INTERSECTION_4W, "MS", 4, "INTERSECTION",
             "INTERSECTION 4 WAY", "Black", "14", 15)):
        pretty = "G.I." if mat == "GI" else "M.S."
        add(tag(_box(tbl,
                     f"{pretty} CIRCULAR BOX WITH LID AND SCREW - {lbl}"
                     " (SCREW TYPE)", folio, page, ways, style, "STANDARD",
                     colour, material=mat, hsn=HSN_METAL_FITTING,
                     chip_upto=0, extra=" Screw type, metal."),
                "METAL|WITH_LID"))

    # --- folio 14, PDF page 15: metal bends -------------------------------
    for tbl, mat, lbl, colour, tg in (
            (F14_GI_INSPECTION_BEND, "GI", "G.I. INSPECTION BEND", "Silver",
             "INSPECTION"),
            (F14_MS_INSPECTION_BEND, "MS", "M.S. INSPECTION BEND", "Black",
             "INSPECTION"),
            (F14_MS_NORMAL_BEND, "MS", "M.S. NORMAL BEND", "Black", "NORMAL"),
            (F14_GI_NORMAL_BEND, "GI", "G.I. NORMAL BEND", "Silver",
             "NORMAL")):
        add(tag(_fitting(tbl, f"{lbl} (SCREW TYPE)", "14", 15, "BEND", colour,
                         material=mat, hsn=HSN_METAL_FITTING,
                         extra=" Screw type, metal."), f"METAL|{tg}"))

    # --- folios 16-17, PDF pages 17-18: mini/maxi trunking ----------------
    add(_wh(F16_MINI_TRUNKING, "PVC MINI TRUNKING PROFILE", "16", 17,
            "TRUNKING", _C_TRUNK, "per_metre", HSN_TRUNK_PROFILE))
    add(_wh(F16_MAXI_TRUNKING, "PVC MAXI TRUNKING PROFILE", "16", 17,
            "TRUNKING", _C_WHITE, "per_metre", HSN_TRUNK_PROFILE))
    for tbl, lbl, folio, page in (
            (F16_TRUNK_COUPLER, "TRUNKING COUPLER (MOULDED)", "16", 17),
            (F16_TRUNK_ELBOW, "TRUNKING ELBOW (MOULDED)", "16", 17),
            (F16_TRUNK_TEE, "TRUNKING TEE (MOULDED)", "16", 17),
            (F16_TRUNK_INTERNAL_BEND, "TRUNKING INTERNAL BEND (MOULDED)",
             "16", 17),
            (F17_TRUNK_EXTERNAL_BEND, "TRUNKING EXTERNAL BEND (MOULDED)",
             "17", 18),
            (F17_TRUNK_4WAY, "TRUNKING 4-WAY (MOULDED)", "17", 18)):
        add(_wh(tbl, lbl, folio, page, "TRUNKING_FITTING", _C_TRUNK,
                "per_piece", HSN_PVC_FITTING))
    for sr, code, pc_box, pc_carton, rate in F17_JUNCTION_LINKER:
        rec, err = _mk(code, "JUNCTION LINKER (POLYPROPYLENE)", "17", 18,
                       "JUNCTION_LINKER", rate, "per_piece", HSN_PVC_FITTING,
                       pc_box, f"{pc_box}/{pc_carton}", _C_TRUNK,
                       " Printed size cell reads 'Standard' -- the page gives"
                       " no dimension.", dims=None, sr=sr,
                       conduit_material="PP")
        (bad if err else rows).append(err or rec)
    for sr, code, inch, pc_box, pc_carton, rate, knock in (
            F17_TRUNK_SWITCH_BOX):
        rec, err = _mk(code, "TRUNKING KNOCKOUT SURFACE SWITCH BOX", "17", 18,
                       "SURFACE_SWITCH_BOX", rate, "per_piece",
                       HSN_PVC_FITTING, pc_box, f"{pc_box}/{pc_carton}",
                       _C_WHITE,
                       f" Printed size {inch}, in inches. {knock} available.",
                       dims=None, sr=sr, variant_tag="TRUNKING_KNOCKOUT")
        (bad if err else rows).append(err or rec)
    for tbl, lbl in ((F17_FAB_ELBOW, "TRUNKING ELBOW (FABRICATED)"),
                     (F17_FAB_TEE, "TRUNKING TEE (FABRICATED)"),
                     (F17_FAB_INTERNAL_ANGLE,
                      "TRUNKING INTERNAL ANGLE (FABRICATED)"),
                     (F17_FAB_EXTERNAL_ANGLE,
                      "TRUNKING EXTERNAL ANGLE (FABRICATED)"),
                     (F17_FAB_END_CAP, "TRUNKING END CAP (FABRICATED)")):
        got, prob = _wh(tbl, lbl, "17", 18, "TRUNKING_FITTING", _C_WHITE,
                        "per_piece", HSN_PVC_FITTING)
        for r in got:
            r["variant_tag"] = "FABRICATED"
            r["pack_printed"] = r["pack_printed"].replace("Pc/Box", "Pc/Bag")
        add((got, prob))

    # --- folio 19, PDF page 20: panel trunking ----------------------------
    for tbl, lbl, tg in (
            (F19_PANEL_TRUNK_STD_SLOT, "PVC PANEL TRUNKING - STANDARD SLOT",
             "STANDARD_SLOT"),
            (F19_PANEL_TRUNK_THIN_SLOT, "PVC PANEL TRUNKING - THIN SLOT",
             "THIN_SLOT")):
        add(tag(_wh(tbl, lbl, "19", 20, "PANEL_TRUNKING", _C_GREY,
                    "per_metre", HSN_PANEL_TRUNK, material="PVC_FRLS",
                    swap=True,
                    extra=" FRLS. The printed size is H x W here, the reverse"
                          " of the mini/maxi profile table."), tg))
    for sr, code, w, pcm, carton, rate in F19_PANEL_TRUNK_COVER:
        rec, err = _mk(code, "PVC PANEL TRUNKING - TOP COVER", "19", 20,
                       "PANEL_TRUNKING_COVER", rate, "per_metre",
                       HSN_PANEL_TRUNK, carton, f"{pcm} = {carton} Mtr",
                       _C_GREY,
                       " FRLS. One dimension only: the width it covers.",
                       dims=(w,), sr=sr, size_w_mm=w,
                       conduit_material="PVC_FRLS")
        (bad if err else rows).append(err or rec)

    # --- folios 21-22, PDF pages 22-23: flexible conduit ------------------
    for tbl, lbl, mat, colour in (
            (F21_PP_FLEXIBLE, "CORRUGATED FLEXIBLE CONDUIT (PP)", "PP",
             "Black, Grey, Ivory"),
            (F21_PVC_FLEXIBLE, "CORRUGATED FLEXIBLE CONDUIT (PVC)", "PVC",
             "White, Red, Green, Blue, Yellow")):
        for sr, code, od, coil, bag, rate in tbl:
            rec, err = _mk(code, lbl, "21", 22, "FLEXIBLE_CONDUIT", rate,
                           "per_metre", HSN_FLEX_PP, bag,
                           f"{coil} Mtr/Coil = {bag} Mtr/Bag", colour, "",
                           dims=(od,), sr=sr, conduit_od_mm=od,
                           conduit_material=mat)
            (bad if err else rows).append(err or rec)
    add(_fitting(F22_CORRUGATED_GLAND,
                 "CORRUGATED FLEXIBLE CONDUIT GLAND", "22", 23,
                 "FLEXIBLE_CONDUIT_GLAND", "Black, Grey",
                 hsn=HSN_PVC_FITTING))
    for sr, code, idmm, coil, bag, rate in F22_STEEL_WIRE_PIPE:
        rec, err = _mk(code,
                       "STEEL WIRE REINFORCED FLEXIBLE PVC CONDUIT PIPE",
                       "22", 23, "FLEXIBLE_CONDUIT", rate, "per_metre",
                       HSN_FLEX_SWR, bag,
                       f"{coil} Mtr/Coil = {bag} Mtr/Bag", _C_GREY,
                       " NOTE: this table is sized by INSIDE diameter (its"
                       " column header reads 'ID (mm)'), unlike every other"
                       " flexible table, which is sized by OD.",
                       dims=(idmm,), sr=sr, conduit_od_mm=idmm,
                       conduit_material="STEEL_WIRE_PVC",
                       variant_tag="SIZED_BY_ID")
        (bad if err else rows).append(err or rec)
    add(_fitting(F22_STEEL_WIRE_GLAND,
                 "STEEL WIRE REINFORCED FLEXIBLE PVC CONDUIT GLAND", "22",
                 23, "FLEXIBLE_CONDUIT_GLAND", _C_GREY,
                 hsn=HSN_PVC_FITTING))
    for tbl, lbl, mat, colour in (
            (F22_GALV_STEEL_FLEXIBLE,
             "GALVANIZED STEEL FLEXIBLE CONDUIT PIPE", "STEEL_GALV",
             "Silver"),
            (F22_GALV_STEEL_PVC_COATED,
             "GALVANIZED STEEL FLEXIBLE CONDUIT WITH PVC COATING",
             "STEEL_GALV_PVC", "Black, Grey")):
        for sr, code, nom, inch, coil, bag, rate in tbl:
            rec, err = _mk(code, lbl, "22", 23, "FLEXIBLE_CONDUIT", rate,
                           "per_metre", HSN_FLEX_STEEL, bag,
                           f"{coil} Mtr/Coil = {bag} Mtr/Bag", colour,
                           f" Nominal size {nom} mm ({inch}).",
                           dims=(nom,), sr=sr, conduit_od_mm=nom,
                           conduit_material=mat, variant_tag="METAL")
            (bad if err else rows).append(err or rec)

    # --- folio 24, PDF page 25: cable ties --------------------------------
    for (sr, code, length, width, pc_bag, bag_carton, total,
         rate) in F24_CABLE_TIE:
        rec, err = _mk(code, "CABLE TIE", "24", 25, "CABLE_TIE", rate,
                       "per_piece", HSN_TIE, pc_bag,
                       f"{pc_bag} Pc/Bag, {bag_carton} Bag/Carton"
                       f" = {total} Pc/Carton", _C_TIE,
                       f" Nylon. Printed size {length} x {width} mm"
                       " (length x width).", dims=(length,), sr=sr,
                       size_w_mm=length, size_h_mm=width,
                       conduit_material="NYLON")
        (bad if err else rows).append(err or rec)

    return rows, bad
