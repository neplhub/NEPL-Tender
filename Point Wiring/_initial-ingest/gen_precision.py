"""Build the PRECISION conduit payload -- a hand transcription.

    python gen_precision.py "<out_dir>"

This PDF has **ZERO text layer**: all type was converted to outlines in
Illustrator, so both fitz and pdfplumber return 0 characters on all 3 pages. An
extractor would be theatre. The pages were rasterized at 190 dpi
(`pdf_pages.py --rasterize "1-3"`) and read visually, and THIS FILE IS THE
TRANSCRIPTION -- which is what makes it reviewable and re-runnable without going
back to the PDF. Same pattern as termination's gen_metalcraft.py.

Traps this transcription had to respect:

1. **Item numbers do NOT run down the page.** On folio 02 the LMS block (Sr 1-13)
   and the MMS block (Sr 14-25) are the LEFT column and HMS (Sr 26-37) is the
   RIGHT column. Read top-to-bottom and a third of the page lands in the wrong
   grade. The tables below are keyed by Sr.No., in printed order.
2. **Two units in one document.** Folio 02 prices pipe per METRE; folios 05 and
   07 price fittings per PIECE. That is why rate_uom is a per-row field.
3. **Every `NI` code is the North India bundle at an IDENTICAL rate** but its own
   printed catalogue number, so it is its own orderable row. `_check_ni_twins()`
   asserts the rates match -- on a vision-only list that assertion is the only
   transcription check available.
4. **`#` on a Sr.No. means "Special Size"** (folio 02 footnote).
5. **The colour chips are per ROW, not per table.** Only the 19/20/25 mm rows
   carry them; 32/40/50 mm do not.

What this excerpt does NOT cover: Sr.No. runs 1-51, 137-180, 207-250 of a
~250-item book. Folios 01, 03, 04, 06 and everything past 07 are missing --
roughly 100 line items, plus the cover page that would carry the W.E.F. date and
the terms. That is why the price basis is RATE_UNSTATED and the date is the
user's, not the document's.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "point-wiring-price-ingest", "scripts"))
import pwlib as PW  # noqa: E402
import precision_build  # noqa: E402

BRAND = "PRECISION"
# CORRECTED 2026-07-30 (second revision), when the FULL 26-folio book arrived.
#
# The 3-folio excerpt printed no date anywhere, so this was dated as-on-today
# under USER_STATED, with the filename (05.03.2026) and the PDF metadata title
# ("04 MARCH 2026") recorded as rejected clues. The cover that would settle it
# was one of the missing pages.
#
# The full book HAS that cover, and it prints:  PRICE LIST  MAR 05, 2026.
# So the date is a PRINTED fact, it agrees with the filename, and the metadata
# title was the odd one out. The as-on-today date must not survive: it is four
# months later than the real one, and because `recompute_supersede.py` picks
# the live row by newest effective_date, leaving both in would make the
# INVENTED date supersede the printed one. The old rows are retracted rather
# than superseded -- see retract_ingest.py.
EFFECTIVE = "2026-03-05"
DATE_BASIS = "PRINTED_WEF"
# Still unstated, and now that is a CHECKED fact rather than an assumption
# about missing folios: all 26 pages were read and there is no terms page
# anywhere in the document. The back cover carries only contact details.
PRICE_BASIS = "RATE_UNSTATED"

HSN_PIPE = "39172310"       # folio 02, IS:9537 Part 3
HSN_FITTING = "39174000"    # folios 05 and 07, IS:3419 1988

_PIPE_COLOURS = ("Black, Grey, Ivory, White, Red, Green, Blue, Yellow "
                 "(colour swatches printed above the table)")
_FRLS_COLOURS = "Black, Ivory, Grey"
_SPL_COLOURS = "Grey, Ivory"
_FITTING_COLOURS = "Black, Grey, Ivory, White"
_ALSO_P2 = " Also available in Red and Green."
_ALSO_P3 = " Also available in Red, Green, Blue and Yellow."

# --------------------------------------------------------------------------
# Folio 02 -- ROUND CONDUIT PVC PIPES (SOCKETED), priced per METRE
# (sr, code, od_text, std_pack_pc_x_mtr, std_mtr_bdl, ni_mtr_bdl, rate, special)
# --------------------------------------------------------------------------
P1_LMS = [
    (1, "PRCS 19L", "19", "100 x 3m", 300, None, 22.00, True),
    (2, "PRCS 19LNI", "19", "40 x 3m", None, 120, 22.00, True),
    (3, "PRCS 20L", "20", "100 x 3m", 300, None, 23.75, False),
    (4, "PRCS 20LNI", "20", "40 x 3m", None, 120, 23.75, False),
    (5, "PRCS 25L", "25", "100 x 3m", 300, None, 32.75, False),
    (6, "PRCS 25LNI", "25", "25 x 3m", None, 75, 32.75, False),
    (7, "PRCS 32L", "32", "50 x 3m", 150, None, 46.00, False),
    (8, "PRCS 32LNI", "32", "10 x 3m", None, 30, 46.00, False),
    (9, "PRCS 40L", "40", "25 x 3m", 75, None, 73.25, False),
    (10, "PRCS 40LNI", "40", "5 x 3m", None, 15, 73.25, False),
    (11, "PRCS 50L", "50", "20 x 3m", 60, None, 104.50, False),
    (12, "PRCS 50LNI", "50", "5 x 3m", None, 15, 104.50, False),
    (13, "PRCS 63L", "63", "18 x 3m", 54, None, 159.00, False),
]
P1_MMS = [
    (14, "PRCS 19M", "19", "100 x 3m", 300, None, 25.25, True),
    (15, "PRCS 19MNI", "19", "40 x 3m", None, 120, 25.25, True),
    (16, "PRCS 20M", "20", "100 x 3m", 300, None, 26.50, False),
    (17, "PRCS 20MNI", "20", "40 x 3m", None, 120, 26.50, False),
    (18, "PRCS 25M", "25", "100 x 3m", 300, None, 37.50, False),
    (19, "PRCS 25MNI", "25", "25 x 3m", None, 75, 37.50, False),
    (20, "PRCS 32M", "32", "50 x 3m", 150, None, 56.25, False),
    (21, "PRCS 32MNI", "32", "10 x 3m", None, 30, 56.25, False),
    (22, "PRCS 40M", "40", "25 x 3m", 75, None, 80.75, False),
    (23, "PRCS 40MNI", "40", "5 x 3m", None, 15, 80.75, False),
    (24, "PRCS 50M", "50", "20 x 3m", 60, None, 122.00, False),
    (25, "PRCS 50MNI", "50", "5 x 3m", None, 15, 122.00, False),
]
# NOTE: this block is the RIGHT-HAND column of folio 02, not the bottom.
P1_HMS = [
    (26, "PRCS 19H", "19", "100 x 3m", 300, None, 34.25, True),
    (27, "PRCS 19HNI", "19", "40 x 3m", None, 120, 34.25, True),
    (28, "PRCS 20H", "20", "100 x 3m", 300, None, 36.50, False),
    (29, "PRCS 20HNI", "20", "40 x 3m", None, 120, 36.50, False),
    (30, "PRCS 25H", "25", "50 x 3m", 150, None, 46.50, False),
    (31, "PRCS 25HNI", "25", "25 x 3m", None, 75, 46.50, False),
    (32, "PRCS 32H", "32", "50 x 3m", 150, None, 73.25, False),
    (33, "PRCS 32HNI", "32", "10 x 3m", None, 30, 73.25, False),
    (34, "PRCS 40H", "40", "25 x 3m", 75, None, 96.00, False),
    (35, "PRCS 40HNI", "40", "5 x 3m", None, 15, 96.00, False),
    (36, "PRCS 50H", "50", "20 x 3m", 60, None, 145.25, False),
    (37, "PRCS 50HNI", "50", "5 x 3m", None, 15, 145.25, False),
]
# FRLS ROUND CONDUIT PVC PIPES (SOCKETED) -- lower half of folio 02
P1_FRLS_MMS = [
    (38, "PFRL 20MS", "20", "50 X 3m", 150, None, 28.00, False),
    (39, "PFRL 20MSNI", "20", "50 X 3m", None, 150, 28.00, False),
    (40, "PFRL 25MS", "25", "50 X 3m", 150, None, 39.50, False),
    (41, "PFRL 25MSNI", "25", "50 X 3m", None, 150, 39.50, False),
]
P1_FRLS_HMS = [
    (42, "PFRL 20HS", "20", "50 X 3m", 150, None, 38.25, False),
    (43, "PFRL 20HSNI", "20", "50 X 3m", None, 150, 38.25, False),
    (44, "PFRL 25HS", "25", "50 X 3m", 150, None, 49.00, False),
    (45, "PFRL 25HSNI", "25", "50 X 3m", None, 150, 49.00, False),
]
# The SPL rows print a WALL THICKNESS in the size cell ("19x1mm"), not a plain
# OD, and every one of them is flagged # Special Size.
P1_SPL = [
    (46, "PRCS19SPL", "19x1mm", "100 X 3m", 300, None, 17.25, True),
    (47, "PRCS19SPLNI", "19x1mm", "40 X 3m", None, 120, 17.25, True),
    (48, "PRCS20SPL", "20x1mm", "100 X 3m", 300, None, 19.00, True),
    (49, "PRCS20SPLNI", "20x1mm", "40 X 3m", None, 120, 19.00, True),
    (50, "PRCS25SPL", "25x1mm", "100 X 3m", 300, None, 23.50, True),
    (51, "PRCS25SPLNI", "25x1mm", "25 X 3m", None, 75, 23.50, True),
]

# --------------------------------------------------------------------------
# Folios 05 and 07 -- FITTINGS, priced per PIECE
# (sr, code, od_text, pc_per_box, pc_per_carton, rate, also_colours)
# --------------------------------------------------------------------------
P2_ANGLE_2W = [
    (137, "PRCB 192AL", "19", 20, 400, 26.50, True),
    (138, "PRCB 202AL", "20", 20, 400, 27.25, True),
    (139, "PRCB 252AL", "25", 15, 300, 32.00, True),
    (140, "PRCB 322AL", "32", 10, 160, 60.50, False),
    (141, "PRCB 402AL", "40", 10, 160, 72.25, False),
    (142, "PRCB 502AL", "50", 5, 80, 121.25, False),
]
P2_THROUGH_2W = [
    (143, "PRCB 192SL", "19", 20, 400, 26.50, True),
    (144, "PRCB 202SL", "20", 20, 400, 27.25, True),
    (145, "PRCB 252SL", "25", 15, 300, 32.00, True),
    (146, "PRCB 322SL", "32", 10, 160, 60.50, False),
    (147, "PRCB 402SL", "40", 10, 160, 72.25, False),
    (148, "PRCB 502SL", "50", 5, 80, 121.25, False),
]
P2_TEE_3W = [
    (149, "PRCB 193L", "19", 20, 400, 29.00, True),
    (150, "PRCB 203L", "20", 20, 400, 30.00, True),
    (151, "PRCB 253L", "25", 15, 300, 36.75, True),
    (152, "PRCB 323L", "32", 5, 110, 61.75, False),
    (153, "PRCB 403L", "40", 5, 110, 75.00, False),
    (154, "PRCB 503L", "50", 5, 80, 129.25, False),
]
P2_INTERSECTION_4W = [
    (155, "PRCB 194L", "19", 20, 320, 30.75, True),
    (156, "PRCB 204L", "20", 20, 320, 31.50, True),
    (157, "PRCB 254L", "25", 15, 240, 40.75, True),
    (158, "PRCB 324L", "32", 5, 110, 64.50, False),
    (159, "PRCB 404L", "40", 5, 110, 83.50, False),
    (160, "PRCB 504L", "50", 5, 80, 139.50, False),
]
# DEEP CIRCULAR BOX WITH LID & SCREW -- the deep range stops at 32 mm. There is
# no 40 or 50 mm deep box; a search for one must say so, not come back empty.
P2_DEEP_TERMINAL_1W = [
    (161, "PRCB 191DL", "19", 10, 280, 38.50, True),
    (162, "PRCB 201DL", "20", 10, 280, 39.75, True),
    (163, "PRCB 251DL", "25", 10, 280, 46.50, True),
    (164, "PRCB 321DL", "32", 10, 280, 62.50, False),
]
P2_DEEP_ANGLE_2W = [
    (165, "PRCB 192ADL", "19", 10, 280, 40.50, True),
    (166, "PRCB 202ADL", "20", 10, 280, 41.00, True),
    (167, "PRCB 252ADL", "25", 10, 280, 47.75, True),
    (168, "PRCB 322ADL", "32", 10, 220, 64.75, False),
]
P2_DEEP_THROUGH_2W = [
    (169, "PRCB 192SDL", "19", 10, 200, 40.50, True),
    (170, "PRCB 202SDL", "20", 10, 200, 41.00, True),
    (171, "PRCB 252SDL", "25", 10, 200, 47.75, True),
    (172, "PRCB 322SDL", "32", 10, 200, 64.75, False),
]
P2_DEEP_TEE_3W = [
    (173, "PRCB 193DL", "19", 10, 220, 44.75, True),
    (174, "PRCB 203DL", "20", 10, 220, 45.50, True),
    (175, "PRCB 253DL", "25", 10, 220, 55.00, True),
    (176, "PRCB 323DL", "32", 10, 160, 66.00, False),
]
P2_DEEP_INTERSECTION_4W = [
    (177, "PRCB 194DL", "19", 10, 220, 45.25, True),
    (178, "PRCB 204DL", "20", 10, 220, 46.50, True),
    (179, "PRCB 254DL", "25", 10, 220, 57.75, True),
    (180, "PRCB 324DL", "32", 10, 160, 68.75, False),
]

P3_LOOP_IN = [
    (207, "PRLB 20E", "20", 24, 384, 29.75, False),
]
P3_COUPLER = [
    (208, "PCR 19", "19", 100, 2000, 5.50, False),
    (209, "PCR 20", "20", 100, 2000, 6.25, False),
    (210, "PCR 20 L", "20 Long", 150, 2400, 6.50, False),
    (211, "PCR 25", "25", 100, 2000, 8.00, False),
    (212, "PCR 32", "32", 60, 960, 14.25, False),
    (213, "PCR 40", "40", 30, 480, 24.00, False),
    (214, "PCR 50", "50", 20, 320, 41.00, False),
]
# PRR1 is printed WITHOUT the four-digit size pair the other reducers use, so
# pwlib.parse_conduit_code cannot decode it. That is the parser behaving
# correctly -- it refuses rather than guessing -- and the spec is supplied here.
P3_REDUCER_PIPE_TO_FITTING = [
    (215, "PRR1", "25>20", 250, 4000, 8.00, False),
]
P3_REDUCER_PIPE_TO_PIPE = [
    (216, "PRR 2520", "25 > 20", 70, 1400, 8.00, False),
    (217, "PRR 3220", "32 > 20", 60, 1200, 10.50, False),
    (218, "PRR 3225", "32 > 25", 40, 800, 14.25, False),
    (219, "PRR 4020", "40 > 20", 48, 960, 18.00, False),
    (220, "PRR 4032", "40 > 32", 32, 640, 19.75, False),
    (221, "PRR 5032", "50 > 32", 30, 480, 23.75, False),
    (222, "PRR 5040", "50 > 40", 30, 480, 24.00, False),
]
P3_BEND = [
    (223, "PRBN 19", "19", 65, 1040, 8.75, True),
    (224, "PRBN 20", "20", 65, 1040, 9.50, True),
    (225, "PRBN 25", "25", 35, 560, 15.00, True),
    (226, "PRBN 32", "32", 20, 320, 43.25, False),
    (227, "PRBN 40", "40", 10, 160, 111.00, False),
    (228, "PRBN 50", "50", 5, 80, 153.25, False),
]
P3_LONG_BEND = [
    (229, "PRBL 20", "20", 45, 720, 14.25, False),
    (230, "PRBL 25", "25", 20, 320, 23.25, False),
    (231, "PRBL 32", "32", 10, 160, 61.50, False),
    (232, "PRBL 40", "40", None, 80, 141.75, False),
    (233, "PRBL 50", "50", None, 55, 222.00, False),
]
P3_SPACE_BAR_SADDLE = [
    (234, "PRBS 19", "19", 100, 2000, 7.50, False),
    (235, "PRBS 20", "20", 100, 2000, 8.00, False),
    (236, "PRBS 25", "25", 100, 2000, 10.00, False),
    (237, "PRBS 32", "32", 100, 1600, 16.75, False),
    (238, "PRBS 40", "40", 80, 1280, 18.75, False),
    (239, "PRBS 50", "50", 60, 960, 22.50, False),
    (240, "PRBS 63", "63", None, 50, 29.00, False),
]
P3_SADDLE_STRAP = [
    (241, "PRSS 19", "19", 100, 2000, 4.75, False),
    (242, "PRSS 20", "20", 100, 2000, 5.00, False),
    (243, "PRSS 25", "25", 100, 2000, 6.50, False),
    (244, "PRSS 32", "32", 100, 1600, 7.50, False),
    (245, "PRSS 40", "40", 80, 1280, 10.00, False),
    (246, "PRSS 50", "50", 60, 960, 13.00, False),
]
P3_SELF_LOCK_CLIP = [
    (247, "PPSC20SL", "20", 75, 450, 4.25, False),
    (248, "PPSC25SL", "25", 50, 300, 5.50, False),
]
P3_U_CLIP = [
    (249, "PRUC 20", "20", 200, 4000, 8.25, False),
    (250, "PRUC 25", "25", 100, 3000, 13.00, False),
]

# (table, printed family, page, colours-note, extra-note)
PIPE_TABLES = [
    (P1_LMS, "ROUND CONDUIT PVC PIPE (SOCKETED) - LMS", 1, _PIPE_COLOURS, ""),
    (P1_MMS, "ROUND CONDUIT PVC PIPE (SOCKETED) - MMS", 1, _PIPE_COLOURS, ""),
    (P1_HMS, "ROUND CONDUIT PVC PIPE (SOCKETED) - HMS", 1, _PIPE_COLOURS,
     " Printed as the RIGHT-HAND column of folio 02, not below the MMS block."),
    (P1_FRLS_MMS, "FRLS ROUND CONDUIT PVC PIPE (SOCKETED) - MMS", 1,
     _FRLS_COLOURS, ""),
    (P1_FRLS_HMS, "FRLS ROUND CONDUIT PVC PIPE (SOCKETED) - HMS", 1,
     _FRLS_COLOURS, ""),
    (P1_SPL, "ROUND CONDUIT PVC PIPE (SOCKETED) - SPECIAL SIZE", 1,
     _SPL_COLOURS, " Size cell prints a wall thickness, not a plain OD."),
]
FITTING_TABLES = [
    (P2_ANGLE_2W, "CIRCULAR BOX - ANGLE 2 WAY", 2, _ALSO_P2),
    (P2_THROUGH_2W, "CIRCULAR BOX - THROUGH 2 WAY", 2, _ALSO_P2),
    (P2_TEE_3W, "CIRCULAR BOX - TEE 3 WAY", 2, _ALSO_P2),
    (P2_INTERSECTION_4W, "CIRCULAR BOX - INTERSECTION 4 WAY", 2, _ALSO_P2),
    (P2_DEEP_TERMINAL_1W,
     "DEEP CIRCULAR BOX WITH LID & SCREW - TERMINAL 1 WAY", 2, _ALSO_P2),
    (P2_DEEP_ANGLE_2W,
     "DEEP CIRCULAR BOX WITH LID & SCREW - ANGLE 2 WAY", 2, _ALSO_P2),
    (P2_DEEP_THROUGH_2W,
     "DEEP CIRCULAR BOX WITH LID & SCREW - THROUGH 2 WAY", 2, _ALSO_P2),
    (P2_DEEP_TEE_3W,
     "DEEP CIRCULAR BOX WITH LID & SCREW - TEE 3 WAY", 2, _ALSO_P2),
    (P2_DEEP_INTERSECTION_4W,
     "DEEP CIRCULAR BOX WITH LID & SCREW - INTERSECTION 4 WAY", 2, _ALSO_P2),
    (P3_LOOP_IN, "LOOP IN BOX EXTENSION", 3, _ALSO_P3),
    (P3_COUPLER, "COUPLER", 3, _ALSO_P3),
    (P3_REDUCER_PIPE_TO_FITTING, "REDUCER COUPLER (PIPE TO FITTING)", 3,
     _ALSO_P3),
    (P3_REDUCER_PIPE_TO_PIPE, "REDUCER COUPLER (PIPE TO PIPE)", 3, _ALSO_P3),
    (P3_BEND, "SLIP TYPE BEND", 3, _ALSO_P3),
    (P3_LONG_BEND, "SLIP TYPE LONG BEND", 3, _ALSO_P3),
    (P3_SPACE_BAR_SADDLE, "SPACE BAR SADDLE", 3, _ALSO_P3),
    (P3_SADDLE_STRAP, "SADDLE STRAP", 3, _ALSO_P3),
    (P3_SELF_LOCK_CLIP, "SELF LOCKING SADDLE CLIP (POLYPROPYLENE)", 3,
     _ALSO_P3),
    (P3_U_CLIP, "ROUND 'U' CLIP", 3, _ALSO_P3),
]

# Codes pwlib.parse_conduit_code cannot decode, with the spec read off the page.
# Keeping this explicit (rather than loosening the parser) means the parser
# stays strict and every exception is visible here.
_OVERRIDE = {
    "PRR1": {"item_class": "REDUCER", "conduit_od_mm": 25,
             "conduit_od2_mm": 20, "conduit_material": "PVC",
             "variant_tag": "PIPE_TO_FITTING"},
}


def _od_from_text(text):
    """Leading OD out of a printed size cell: '19x1mm' -> 19, '25 > 20' -> 25."""
    digits = ""
    for ch in str(text):
        if ch.isdigit():
            digits += ch
        else:
            break
    return int(digits) if digits else None


def _wall_from_text(text):
    """'19x1mm' -> 1.0; anything without an 'x' -> None."""
    t = str(text).lower().replace(" ", "")
    if "x" not in t:
        return None
    tail = t.split("x", 1)[1].replace("mm", "")
    try:
        return float(tail)
    except ValueError:
        return None


def _spec(code, od_text):
    """Decode a code, cross-checked against the OD printed beside it."""
    dec = PW.parse_conduit_code(code)
    if dec is None:
        ov = _OVERRIDE.get(PW.norm_code(code)) or _OVERRIDE.get(code)
        if ov is None:
            return None, f"{code}: does not decode and has no override"
        base = {"item_class": None, "conduit_od_mm": None,
                "conduit_od2_mm": None, "conduit_grade": "NA",
                "conduit_material": "PVC", "wall_thickness_mm": None,
                "ways": None, "box_style": "NA", "box_depth": "NA",
                "pack_region": "STANDARD", "variant_tag": ""}
        base.update(ov)
        return base, None
    printed_od = _od_from_text(od_text)
    if printed_od is not None and dec["conduit_od_mm"] != printed_od:
        return None, (f"{code}: code decodes to OD {dec['conduit_od_mm']} but "
                      f"the page prints {printed_od}")
    return dec, None


def _row(code, od_text, rate, family, page, uom, hsn, note, pack_qty,
         pack_printed, special=False):
    dec, err = _spec(code, od_text)
    if err:
        return None, err
    rec = dict(dec)
    tags = [t for t in (rec.get("variant_tag") or "").split("|") if t]
    if special and "SPECIAL_SIZE" not in tags:
        tags.append("SPECIAL_SIZE")
    rec["variant_tag"] = "|".join(tags)
    wall = _wall_from_text(od_text)
    if wall is not None:
        rec["wall_thickness_mm"] = wall
    rec.update({
        "product_family": family,
        "product_code": code,
        "description": (f"{family.title()}, {od_text} mm"
                        if uom == "per_metre"
                        else f"{family.title()}, {od_text} mm"),
        "rate": rate,
        "rate_uom": uom,
        "pack_qty": pack_qty,
        "pack_printed": pack_printed,
        "hsn_code": hsn,
        "source_page": page,
        "notes": note,
    })
    return rec, None


def _check_ni_twins(rows):
    """Every ...NI code must have a base twin at the IDENTICAL rate.

    The North India bundle is the same pipe in a different bundle length, at the
    same rate, under its own catalogue number. On a list with no text layer this
    is the only arithmetic check available on the transcription -- if a rate was
    mistyped on one of the pair, this catches it.
    """
    by_code = {PW.norm_code(r["product_code"]): r for r in rows}
    problems = []
    for code, r in by_code.items():
        if not code.endswith("NI"):
            continue
        base = by_code.get(code[:-2])
        if base is None:
            problems.append(f"{r['product_code']}: no base twin")
        elif abs(float(base["rate"]) - float(r["rate"])) > 0.005:
            problems.append(f"{r['product_code']}: rate {r['rate']} != base "
                            f"{base['product_code']} rate {base['rate']}")
    return problems


# The tables above were written against the 3-page EXCERPT, so their `page`
# field is 1/2/3. In the full 26-page book those same folios are PDF pages
# 3, 6 and 8. Translated here rather than by editing 25 table declarations,
# so the transcription itself stays byte-identical to the reviewed original.
_PDF_PAGE = {1: 3, 2: 6, 3: 8}
_FOLIO = {1: "02", 2: "05", 3: "07"}


def build():
    rows, bad = [], []
    seen_sr = {}

    for table, family, page, colours, extra in PIPE_TABLES:
        for (sr, code, od_text, std_pcm, std_bdl, ni_bdl, rate,
             special) in table:
            if sr in seen_sr:
                bad.append(f"Sr {sr} appears twice ({code} and {seen_sr[sr]})")
            seen_sr[sr] = code
            ni = std_bdl is None
            note = (f"Sr.No. {sr} on folio {_FOLIO[page]}. "
                    f"Colours: {colours}.{extra}"
                    f" Standard pack {std_pcm} = "
                    f"{ni_bdl if ni else std_bdl} Mtr/Bdl"
                    f"{' (North India pack)' if ni else ''}.")
            if special:
                note += " Printed with a # marker: Special Size."
            rec, err = _row(code, od_text, rate, family, _PDF_PAGE[page],
                            "per_metre",
                            HSN_PIPE, note,
                            ni_bdl if ni else std_bdl,
                            f"{std_pcm} = {ni_bdl if ni else std_bdl} Mtr/Bdl",
                            special)
            if err:
                bad.append(err)
            else:
                rows.append(rec)

    for table, family, page, also in FITTING_TABLES:
        for (sr, code, od_text, pc_box, pc_carton, rate, chip) in table:
            if sr in seen_sr:
                bad.append(f"Sr {sr} appears twice ({code} and {seen_sr[sr]})")
            seen_sr[sr] = code
            note = (f"Sr.No. {sr} on folio {_FOLIO[page]}. "
                    f"Colours: {_FITTING_COLOURS}."
                    f"{also if chip else ''} Standard pack "
                    f"{pc_box if pc_box is not None else '-'} Pc/Box, "
                    f"{pc_carton} Pc/Carton.")
            if "DEEP" in family:
                note += (" The deep range stops at 32 mm -- there is no 40 or "
                         "50 mm deep box.")
            rec, err = _row(code, od_text, rate, family, _PDF_PAGE[page],
                            "per_piece",
                            HSN_FITTING, note, pc_box,
                            f"{pc_box if pc_box is not None else '-'}/"
                            f"{pc_carton}")
            if err:
                bad.append(err)
            else:
                rows.append(rec)

    # --- the other 14 folios, read 2026-07-30 from the FULL book ---------
    # Folios 03, 04, 06, 08, 09, 11, 13, 14, 16, 17, 19, 21, 22 and 24 --
    # Sr 52-136, 181-206 and 251-560. Their transcription lives in
    # precision_folios.py and its classification in precision_build.py; this
    # generator stays the single entry point that emits ONE payload for the
    # whole document.
    more, more_bad = precision_build.build_rows()
    for r in more:
        sr = None
        note = r.get("notes") or ""
        if note.startswith("Sr.No. "):
            try:
                sr = int(note.split()[1])
            except (ValueError, IndexError):
                sr = None
        if sr is not None:
            if sr in seen_sr:
                bad.append(f"Sr {sr} appears twice ({r['product_code']} and "
                           f"{seen_sr[sr]})")
            seen_sr[sr] = r["product_code"]
    rows.extend(more)
    bad.extend(more_bad)

    # Every Sr.No. from 1 to 560 must be present exactly once. This is the
    # check that a whole table was skipped or read twice -- on a vision-only
    # list with 560 items that is the failure worth guarding hardest.
    missing = [n for n in range(1, 561) if n not in seen_sr]
    if missing:
        bad.append(f"{len(missing)} Sr.No. missing from the transcription: "
                   f"{missing[:20]}{' ...' if len(missing) > 20 else ''}")

    bad.extend(_check_ni_twins(rows))
    if bad:
        print(f"REFUSING: {len(bad)} problem(s) in the transcription:")
        for b in bad:
            print("   ", b)
        return None
    return rows


def main(out_dir="."):
    rows = build()
    if rows is None:
        return 1
    payload = {
        "brand": BRAND,
        "effective_date": EFFECTIVE,
        "date_basis": DATE_BASIS,
        "price_basis": PRICE_BASIS,
        "source_kind": "PRICE_LIST_PDF",
        "source_pdf": ("Point Wiring/price-lists/PRECISION/"
                       f"PRECISION_{EFFECTIVE}.pdf"),
        "notes": (
            "THE COMPLETE 26-page book, Sr.No. 1-560, read 2026-07-30. "
            "Transcribed visually at 190 dpi: this PDF has NO text layer at "
            "all (type outlined in Illustrator), so pdfplumber and fitz both "
            "return 0 characters on every page. The cover PRINTS the date -- "
            "'PRICE LIST MAR 05, 2026' -- which supersedes the as-on-today "
            "date the earlier 3-folio excerpt carried, and agrees with the "
            "filename; the PDF metadata title ('04 MARCH 2026') is the odd "
            "one out and is not used. Whether the RATE is ex-GST is STILL NOT "
            "STATED, and that is now a checked fact: all 26 pages were read "
            "and the document has no terms page at all -- the back cover "
            "carries only contact details. METAL CONDUIT IS IN THIS BOOK: "
            "folio 13 prices G.I. and M.S. conduit per metre (Sr 350-359) and "
            "folio 14 their fittings, which is what ended the standing "
            "'no price list exists for metal conduit' exclusion. Also covers "
            "IP67 all-weather boxes, PG glands, mini/maxi and panel trunking, "
            "corrugated and steel flexible conduit, solvent cement, "
            "insulation tape, bending springs and cable ties."),
        "rows": rows,
    }
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "precision_catalog.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)

    by_cls = {}
    for r in rows:
        by_cls[r["item_class"]] = by_cls.get(r["item_class"], 0) + 1
    ni = sum(1 for r in rows if r.get("pack_region") == "NORTH_INDIA")
    print(f"wrote {dest}: {len(rows)} rows")
    for c in sorted(by_cls):
        print(f"   {c}: {by_cls[c]}")
    print(f"   of which {ni} are North India pack twins at an identical rate")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    raise SystemExit(main(args[0] if args else "."))
