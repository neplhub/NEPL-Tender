"""The FULL Precision Electrical price list -- the folios the excerpt lacked.

This file IS the transcription. The PDF has no text layer at all (all type was
outlined in Illustrator; both fitz and pdfplumber return 0 characters on every
one of the 26 pages), so it was read visually at 190 dpi and typed here as
module-level tuple tables, one per printed table, in the printed Sr.No. order.

`gen_precision.py` owns folios 02, 05 and 07 -- the three-folio excerpt loaded
on 2026-07-30, whose transcription is already gated by its own OD cross-check
and North-India twin assertion. It imports this module and emits ONE payload
for the whole book, so there is still exactly one generator entry point.

    folios here      Sr.No.        what
    ---------------  ------------  ------------------------------------------
    03               52-97         circular box WITHOUT lid, + deep
    04               98-136        deep 4-way, branch U/Y/H, back outlet,
                                   circular lids, box WITH lid & screw
    06               181-206       branch + back outlet with lid, PP boxes,
                                   extension ring, loop-in box
    08               251-287       end cap, bush adaptors, elbow, tee,
                                   inspection fittings, adaptable box,
                                   surface switch box
    09               288-311       switch box lid, flush box, fan boxes,
                                   solvent cement, insulation tape, springs
    11               312-349       IP67 all-weather boxes, PG glands
    13               350-371       *** G.I. and M.S. CONDUIT *** and boxes
    14               372-383       G.I./M.S. intersection boxes and bends
    16               384-426       PVC mini/maxi trunking + moulded fittings
    17               427-465       trunking fittings moulded + fabricated
    19               466-493       PVC panel trunking, standard/thin slot
    21               494-509       PP and PVC corrugated flexible conduit
    22               510-542       flexible glands, steel-wire-reinforced,
                                   galvanised steel flexible, PVC-coated
    24               543-560       cable ties

WHAT THIS DOCUMENT SETTLES THAT THE EXCERPT COULD NOT
-----------------------------------------------------
1. The DATE. The cover (folio 01, absent from the excerpt) prints
   "PRICE LIST  MAR 05, 2026". That is a PRINTED_WEF fact and it replaces the
   USER_STATED 2026-07-30 the excerpt was dated with.
2. Metal conduit EXISTS here. Folio 13 prices G.I. and M.S. conduit per metre
   and folio 14 their fittings. The standing "metal conduit is out of scope"
   rule was made because no price list existed for it; one does now, from the
   brand already loaded.
3. The price basis is STILL not stated. All 26 folios were read: there is no
   terms page anywhere, and the back cover carries only contact details. So
   RATE_UNSTATED is now a checked fact rather than an assumption about a
   missing folio.

TRAPS CARRIED OVER FROM THE EXCERPT, ALL STILL LIVE HERE
--------------------------------------------------------
- Item numbers do NOT run down the page. On several folios the left column is
  one Sr range and the right column another (folio 03: 52-75 left, 76-97
  right). Transcribed by Sr.No., never by visual position.
- `ways` alone never identifies a box: ANGLE-2-way and THROUGH-2-way are
  different products, and on folio 02 both cost the same, so a price check
  would not catch a swap either.
- Two units in one document: pipe and trunking per METRE, fittings per PIECE.

NEW TRAPS FOUND IN THESE FOLIOS
-------------------------------
- `PRCB 19H` is a BRANCH 4-WAY (H) box; the same trailing H on a PRCS pipe code
  means HEAVY mechanical stress. Same letter, two meanings, different prefix --
  which is why every table here declares its spec explicitly instead of
  decoding the code.
- `PAB` is reused for two unrelated ranges: the rectangular PVC adaptable box
  on folio 08 (PAB 75L, priced in inches) and the IP67 ABS all-weather box on
  folio 11 (PAB 8888OL, priced in mm).
- `PAB 1801OL` (180x130x75) and `PAB 1802OL` (180x130x100) do NOT encode their
  full size in the code -- only the first dimension. That is why the
  transcription cross-check tests the FIRST dimension only.
- The circular LID range is sized by the LID's own diameter (65/80/85/90/93/
  110 mm), not by a conduit OD, and one lid serves several conduit sizes
  (printed footnote: "65 - For 19/20/25mm JB, DJB & 32 DJB"). Filing 110 as a
  conduit OD would both exceed the 19-63 series and be untrue.
- Folio 09's bending springs print THREE gauges at IDENTICAL rates (light,
  medium and heavy are all 265.00 at 20 mm and 351.50 at 25 mm). Recorded as
  printed; the gauge is the variant_tag. Do not "fix" it.
- Cable ties are the cheapest thing in any of the five price books at Rs 0.25,
  which is why pwlib.RATE_MIN had to come down from 1.00.
- `PCT 100 2.5` and `PCT 1002.5 1` are two printed codes for the same size at
  the same rate (different bag/carton packing). Both are kept -- each is
  separately orderable, exactly like the North-India pipe twins.
"""

# --------------------------------------------------------------------------
# Folio 03 -- CIRCULAR BOX WITHOUT LID, per PIECE
# (sr, code, od, pc_box, pc_carton, rate)
# Left column Sr 52-75, right column Sr 76-97.
# --------------------------------------------------------------------------
F03_TERMINAL_1W = [
    (52, "PRCB 191", 19, 20, 600, 19.00),
    (53, "PRCB 201", 20, 20, 600, 19.50),
    (54, "PRCB 251", 25, 15, 450, 24.50),
    (55, "PRCB 321", 32, 10, 160, 45.50),
    (56, "PRCB 401", 40, 10, 160, 54.75),
    (57, "PRCB 501", 50, 5, 80, 98.75),
]
F03_ANGLE_2W = [
    (58, "PRCB 192A", 19, 20, 400, 19.50),
    (59, "PRCB 202A", 20, 20, 400, 20.00),
    (60, "PRCB 252A", 25, 15, 300, 24.75),
    (61, "PRCB 322A", 32, 10, 160, 47.75),
    (62, "PRCB 402A", 40, 10, 160, 59.50),
    (63, "PRCB 502A", 50, 5, 80, 107.00),
]
F03_THROUGH_2W = [
    (64, "PRCB 192S", 19, 20, 400, 19.50),
    (65, "PRCB 202S", 20, 20, 400, 20.00),
    (66, "PRCB 252S", 25, 15, 300, 24.75),
    (67, "PRCB 322S", 32, 10, 160, 47.75),
    (68, "PRCB 402S", 40, 10, 160, 59.50),
    (69, "PRCB 502S", 50, 5, 80, 107.00),
]
F03_TEE_3W = [
    (70, "PRCB 193", 19, 20, 400, 21.75),
    (71, "PRCB 203", 20, 20, 400, 23.00),
    (72, "PRCB 253", 25, 15, 300, 29.50),
    (73, "PRCB 323", 32, 10, 160, 49.25),
    (74, "PRCB 403", 40, 10, 160, 62.50),
    (75, "PRCB 503", 50, 5, 80, 114.75),
]
F03_INTERSECTION_4W = [
    (76, "PRCB 194", 19, 20, 400, 23.75),
    (77, "PRCB 204", 20, 20, 400, 24.25),
    (78, "PRCB 254", 25, 15, 240, 33.50),
    (79, "PRCB 324", 32, 10, 160, 51.75),
    (80, "PRCB 404", 40, 10, 160, 71.00),
    (81, "PRCB 504", 50, 5, 80, 125.25),
]
F03_DEEP_TERMINAL_1W = [
    (82, "PRCB 191D", 19, 10, 280, 31.50),
    (83, "PRCB 201D", 20, 10, 280, 32.75),
    (84, "PRCB 251D", 25, 10, 280, 39.25),
    (85, "PRCB 321D", 32, 10, 280, 45.75),
]
F03_DEEP_ANGLE_2W = [
    (86, "PRCB 192AD", 19, 10, 280, 33.25),
    (87, "PRCB 202AD", 20, 10, 280, 33.75),
    (88, "PRCB 252AD", 25, 10, 280, 40.75),
    (89, "PRCB 322AD", 32, 10, 220, 49.50),
]
F03_DEEP_THROUGH_2W = [
    (90, "PRCB 192SD", 19, 10, 200, 33.25),
    (91, "PRCB 202SD", 20, 10, 200, 33.75),
    (92, "PRCB 252SD", 25, 10, 200, 40.75),
    (93, "PRCB 322SD", 32, 10, 200, 49.50),
]
F03_DEEP_TEE_3W = [
    (94, "PRCB 193D", 19, 10, 220, 37.50),
    (95, "PRCB 203D", 20, 10, 220, 38.25),
    (96, "PRCB 253D", 25, 10, 220, 47.75),
    (97, "PRCB 323D", 32, 10, 160, 53.00),
]

# --------------------------------------------------------------------------
# Folio 04 -- Sr 98-136
# --------------------------------------------------------------------------
F04_DEEP_INTERSECTION_4W = [
    (98, "PRCB 194D", 19, 10, 220, 38.00),
    (99, "PRCB 204D", 20, 10, 220, 39.25),
    (100, "PRCB 254D", 25, 10, 220, 50.50),
    (101, "PRCB 324D", 32, 10, 160, 54.75),
]
# BRANCH boxes: the trailing U / Y / H is the branch pattern, NOT a stress
# grade. PRCB 19H is a 4-way branch box; PRCS 19H is a heavy-grade pipe.
F04_BRANCH_2W_U = [
    (102, "PRCB 19U", 19, 20, 400, 33.75),
    (103, "PRCB 20U", 20, 20, 400, 34.25),
    (104, "PRCB 25U", 25, 20, 400, 46.25),
]
F04_BRANCH_3W_Y = [
    (105, "PRCB 19Y", 19, 20, 400, 36.50),
    (106, "PRCB 20Y", 20, 20, 320, 38.25),
    (107, "PRCB 25Y", 25, 15, 300, 50.25),
]
F04_BRANCH_4W_H = [
    (108, "PRCB 19H", 19, 15, 300, 38.50),
    (109, "PRCB 20H", 20, 15, 300, 39.50),
    (110, "PRCB 25H", 25, 15, 300, 53.75),
]
F04_BACK_OUTLET_1W = [
    (111, "PRCB 201 BO", 20, 20, 400, 33.50),
    (112, "PRCB 251 BO", 25, 15, 300, 47.75),
]
F04_BACK_OUTLET_THROUGH_2W = [
    (113, "PRCB 202S BO", 20, 20, 400, 34.00),
    (114, "PRCB 252S BO", 25, 15, 300, 50.25),
]
F04_BACK_OUTLET_ANGLE_2W = [
    (115, "PRCB 202A BO", 20, 20, 400, 34.00),
    (116, "PRCB 252A BO", 25, 15, 300, 50.25),
]
F04_BACK_OUTLET_TEE_3W = [
    (117, "PRCB 203 BO", 20, 20, 400, 38.25),
    (118, "PRCB 253 BO", 25, 15, 300, 54.25),
]
# Circular LIDS. Sized by the lid's OWN diameter, not a conduit OD. Printed
# footnote: "65 - For 19/20/25mm JB, DJB & 32 DJB | 80 - For 32/40mm JB |
# 93 - For 50mm JB".
# (sr, code, lid_dia_mm, pc_box, pc_carton, rate)
F04_LID_WITH_SCREW = [
    (119, "PRCL65", 65, 100, 2000, 6.25),
    (120, "PRCL80", 80, 100, 2000, 11.75),
    (121, "PRCL85", 85, 100, 2000, 11.75),
    (122, "PRCL90", 90, 100, 1800, 13.25),
    (123, "PRCL93", 93, 25, 750, 13.25),
    (124, "PRCL110", 110, 50, 900, 20.75),
]
F04_LID_WITHOUT_SCREW = [
    (125, "PRCL65WS", 65, 100, 2000, 5.00),
    (126, "PRCL80WS", 80, 100, 2000, 11.25),
    (127, "PRCL85WS", 85, 100, 2000, 11.25),
    (128, "PRCL90WS", 90, 100, 1800, 12.75),
    (129, "PRCL93WS", 93, 25, 750, 12.75),
    (130, "PRCL110WS", 110, 50, 900, 20.25),
]
F04_LID_TERMINAL_1W = [
    (131, "PRCB 191L", 19, 20, 600, 26.00),
    (132, "PRCB 201L", 20, 20, 600, 26.50),
    (133, "PRCB 251L", 25, 15, 450, 31.75),
    (134, "PRCB 321L", 32, 10, 160, 58.25),
    (135, "PRCB 401L", 40, 10, 160, 67.50),
    (136, "PRCB 501L", 50, 5, 80, 113.00),
]

# --------------------------------------------------------------------------
# Folio 06 -- Sr 181-206
# --------------------------------------------------------------------------
F06_BRANCH_2W_UL = [
    (181, "PRCB 19UL", 19, 20, 400, 41.00),
    (182, "PRCB 20UL", 20, 20, 400, 41.50),
    (183, "PRCB 25UL", 25, 20, 400, 53.50),
]
F06_BRANCH_3W_YL = [
    (184, "PRCB 19YL", 19, 15, 300, 43.50),
    (185, "PRCB 20YL", 20, 20, 320, 45.50),
    (186, "PRCB 25YL", 25, 15, 300, 57.25),
]
F06_BRANCH_4W_HL = [
    (187, "PRCB 19HL", 19, 15, 300, 45.75),
    (188, "PRCB 20HL", 20, 15, 300, 46.75),
    (189, "PRCB 25HL", 25, 15, 300, 60.75),
]
F06_BACK_OUTLET_1W_L = [
    (190, "PRCB 201 BOL", 20, 20, 400, 40.75),
    (191, "PRCB 251 BOL", 25, 15, 300, 55.00),
]
F06_BACK_OUTLET_THROUGH_2W_L = [
    (192, "PRCB 202S BOL", 20, 15, 300, 41.25),
    (193, "PRCB 252S BOL", 25, 15, 240, 57.25),
]
F06_BACK_OUTLET_ANGLE_2W_L = [
    (194, "PRCB 202A BOL", 20, 15, 300, 41.25),
    (195, "PRCB 252A BOL", 25, 15, 240, 57.25),
]
F06_BACK_OUTLET_TEE_3W_L = [
    (196, "PRCB 203 BOL", 20, 15, 300, 45.50),
    (197, "PRCB 253 BOL", 25, 15, 240, 61.25),
]
# POLYPROPYLENE, not PVC -- printed "(POLYPROPYLENE)" above both tables.
F06_PP_INTERSECTION_4W = [
    (198, "PPCB194L", 19, 20, 320, 25.25),
    (199, "PPCB254L", 25, 15, 240, 30.25),
]
F06_PP_DEEP_INTERSECTION_4W = [
    (200, "PPCB194DL", 19, 10, 220, 36.75),
    (201, "PPCB254DL", 25, 10, 220, 43.00),
]
F06_EXTENSION_RING = [
    (202, "PRER 20", 20, 50, 800, 14.00),
    (203, "PRER 25", 25, 40, 640, 18.00),
]
# The punch count is printed inside the size cell: "19 (4 punch)".
# (sr, code, od, punches, pc_box, pc_carton, rate)
F06_LOOP_IN_BOX = [
    (204, "PRLB 19", 19, 4, 20, 400, 19.75),
    (205, "PRLB 20", 20, 4, 20, 400, 19.75),
    (206, "PRLB 25", 25, 2, 20, 400, 19.75),
]

# --------------------------------------------------------------------------
# Folio 08 -- Sr 251-287
# --------------------------------------------------------------------------
F08_END_CAP = [
    (251, "PREC 20", 20, 150, 3000, 3.25),
    (252, "PREC 25", 25, 100, 2000, 5.50),
    (253, "PREC 32", 32, 70, 1400, 6.50),
    (254, "PREC 40", 40, 32, 640, 12.25),
    (255, "PREC 50", 50, 24, 480, 17.50),
]
F08_MALE_BUSH = [
    (256, "PMBA 19", 19, 100, 2000, 8.00),
    (257, "PMBA 20", 20, 100, 2000, 8.75),
    (258, "PMBA 25", 25, 100, 2000, 10.50),
]
F08_FEMALE_BUSH = [
    (259, "PFBA 19", 19, 100, 2000, 8.00),
    (260, "PFBA 20", 20, 100, 2000, 8.75),
    (261, "PFBA 25", 25, 100, 2000, 11.00),
    (262, "PFBA 32", 32, 75, 1200, 16.75),
    (263, "PFBA 40", 40, 50, 800, 22.75),
    (264, "PFBA 50", 50, 25, 400, 38.00),
]
F08_ROUND_ELBOW = [
    (265, "PRE 20", 20, 125, 2500, 8.00),
    (266, "PRE 25", 25, 75, 1200, 11.00),
    (267, "PRE 32", 32, 20, 400, 15.25),
    (268, "PRE 40", 40, 15, 300, 23.50),
    (269, "PRE 50", 50, 10, 200, 37.75),
]
F08_ROUND_TEE = [
    (270, "PRT 20", 20, 50, 1500, 13.25),
    (271, "PRT 25", 25, 50, 800, 16.50),
    (272, "PRT 32", 32, 15, 300, 18.75),
    (273, "PRT 40", 40, 10, 200, 28.00),
    (274, "PRT 50", 50, 10, 160, 44.00),
]
F08_INSPECTION_ELBOW = [
    (275, "PIE 20", 20, 20, 600, 34.25),
    (276, "PIE 25", 25, 20, 400, 42.75),
]
F08_INSPECTION_TEE = [
    (277, "PIT 20", 20, 20, 600, 33.75),
    (278, "PIT 25", 25, 20, 400, 50.25),
]
F08_INSPECTION_BEND = [
    (279, "PIB 20", 20, 20, 600, 34.00),
    (280, "PIB 25", 25, 20, 400, 50.00),
]
# Adaptable boxes: the size cell prints INCHES on the first line and the mm
# equivalent on a second line beneath it.
# (sr, code, inch_text, w, h, d, pc_box, pc_carton, rate, knockout_note)
F08_ADAPTABLE_BOX = [
    (281, "PAB 75L", '3" x 3" x 2"', 75, 75, 50, 10, 200, 73.25,
     "32/38/40mm Knockout Available"),
    (282, "PAB 110L", '4" x 4" x 3"', 110, 110, 75, None, 100, 143.25,
     "50mm Knockout Available"),
    (283, "PAB 160L", '6" x 4" x 3"', 160, 110, 75, None, 75, 289.50, ""),
    (284, "PAB 160SL", '6" x 6" x 3"', 160, 160, 75, None, 50, 317.00, ""),
    (285, "PAB 225SL", '9" x 9" x 3"', 225, 225, 75, None, 20, 686.00, ""),
]
# (sr, code, inch_text, pc_box, pc_carton, rate, note)
F08_SURFACE_SWITCH_BOX = [
    (286, "PSB1", '3" x 3"', 10, 300, 46.00, "20mm Knockout Available"),
    (287, "PSB2", '6" x 3"', 10, 200, 78.50, "20mm Knockout Available"),
]

# --------------------------------------------------------------------------
# Folio 09 -- Sr 288-311
# --------------------------------------------------------------------------
F09_SWITCH_BOX_LID = [
    (288, "PSBL1 LID", '3" x 3"', 40, 1200, 20.00, ""),
    (289, "PSBL2 LID", '6" x 3"', 25, 750, 27.25, ""),
]
F09_FLUSH_SWITCH_BOX = [
    (290, "PFSB1", '3"x3"x2"', 10, 200, 51.75, "20/25mm Knockout Available"),
    (291, "PFSB2", '6"x3"x2"', 10, 160, 69.50, "20/25mm Knockout Available"),
]
# (sr, code, od, size_text, pc_box, pc_carton, rate, variant)
F09_FAN_BOX = [
    (292, "PRFB20", 20, "20 Standard", 10, 220, 54.75, "STANDARD"),
    (293, "PRFB25", 25, "25 Standard", 10, 220, 54.75, "STANDARD"),
    (294, "PRFB20SL", 20, "20 Large", 10, 140, 74.25, "LARGE"),
    (295, "PRFB25SL", 25, "25 Large", 10, 140, 74.25, "LARGE"),
    (296, "PRFBRD2025", 20, "20/25 with Rod", 1, 28, 219.00, "WITH_ROD"),
    (297, "PRFBRD25", 25, "25 with Rod", 1, 28, 219.00, "WITH_ROD"),
]
# METAL fan box with rod, brown. HSN 73072900, its own -- not the PVC one.
F09_METAL_FAN_BOX = [
    (298, "PMFB 2025", 20, "20/25", 2, 40, 160.75,
     "25mm Four Sockets & 20mm Three Knockouts"),
    (299, "PMFB 2525", 25, "25/25", 2, 40, 147.50, "25mm Seven Knockouts"),
]
# (sr, code, ml_text, pc_box, pc_carton, rate)  -- HSN 35061000
F09_SOLVENT_CEMENT = [
    (300, "PSC100 ML", "100ml", 24, 144, 79.75),
    (301, "PSC250 ML", "250ml", 24, 96, 143.75),
    (302, "PSC500 ML", "500ml", 12, 48, 243.75),
    (303, "PSC1L", "1L", 6, 24, 419.25),
    (304, "PSC5L", "5L", None, 6, 1740.00),
]
# HSN 85469090. Size is W(mm) x L(Mtr).
F09_INSULATION_TAPE = [
    (305, "PPIT 18", 18, 6, 30, 540, 13.00),
]
# HSN 73201019. NOTE: all three gauges are printed at IDENTICAL rates.
# (sr, code, od, gauge, colour, pc_bag, pc_carton, rate)
F09_BENDING_SPRING = [
    (306, "PBS20L", 20, "LIGHT", "Black", 10, 50, 265.00),
    (307, "PBS25L", 25, "LIGHT", "Black", 5, 30, 351.50),
    (308, "PBS20M", 20, "MEDIUM", "Silver", 10, 50, 265.00),
    (309, "PBS25M", 25, "MEDIUM", "Silver", 5, 30, 351.50),
    (310, "PBS20H", 20, "HEAVY", "Gold", 10, 50, 265.00),
    (311, "PBS25H", 25, "HEAVY", "Gold", 5, 30, 351.50),
]

# --------------------------------------------------------------------------
# Folio 11 -- ALL WEATHER BOXES, IP67, ABS. HSN 85381010. Colour grey.
# (sr, code, w, h, d, pc_carton, rate)
# --------------------------------------------------------------------------
F11_AWB_OPAQUE_KNOCKOUT = [
    (312, "PAB 8888OL", 88, 88, 53, 27, 222.25),
    (313, "PAB 9898OL", 98, 98, 61, 24, 245.25),
    (314, "PAB 139119OL", 139, 119, 70, 10, 239.75),
    (315, "PAB 167125OL", 167, 125, 82, 12, 295.75),
    (316, "PAB 200160OL", 200, 160, 98, 8, 464.25),
]
F11_AWB_OPAQUE_NO_KNOCKOUT = [
    (317, "PAB 8383OL", 83, 83, 65, 21, 212.75),
    (318, "PAB 100100OL", 100, 100, 65, 21, 246.50),
    (319, "PAB 13080OL", 130, 80, 65, 16, 282.75),
    (320, "PAB 130130OL", 130, 130, 80, 16, 415.50),
    (321, "PAB 18080OL", 180, 80, 90, 12, 342.25),
    # 1801OL / 1802OL do not encode their full size -- same 180x130 footprint
    # at two depths, told apart only by the trailing 1 / 2.
    (322, "PAB 1801OL", 180, 130, 75, 16, 462.50),
    (323, "PAB 1802OL", 180, 130, 100, 12, 470.25),
    (324, "PAB 180180OL", 180, 180, 100, 20, 601.75),
    (325, "PAB 210190OL", 210, 190, 100, 6, 693.25),
    (326, "PAB 27080OL", 270, 80, 90, 12, 418.25),
    (327, "PAB 280190OL", 280, 190, 130, 4, 855.50),
    (328, "PAB 280280OL", 280, 280, 130, 2, 1201.25),
    (329, "PAB 380190OL", 380, 190, 130, 3, 1107.25),
    (330, "PAB 380280OL", 380, 280, 130, 2, 1571.00),
    (331, "PAB 560380OL", 560, 380, 180, 2, 3648.75),
]
F11_AWB_TRANSPARENT = [
    (332, "PAB 18080TL", 180, 80, 90, 12, 394.25),
    (333, "PAB 27080TL", 270, 80, 90, 12, 489.25),
    (334, "PAB 180130TL", 180, 130, 100, 12, 479.50),
    (335, "PAB 180180TL", 180, 180, 100, 20, 618.50),
    (336, "PAB 210190TL", 210, 190, 100, 6, 720.75),
    (337, "PAB 280190TL", 280, 190, 130, 4, 930.00),
    (338, "PAB 280280TL", 280, 280, 130, 2, 1257.75),
    (339, "PAB 380190TL", 380, 190, 130, 3, 1262.25),
    (340, "PAB 380280TL", 380, 280, 130, 2, 1827.25),
    (341, "PAB 560380TL", 560, 380, 180, 2, 4153.50),
]
# (sr, code, size_mm, pc_carton, rate)
F11_PG_GLAND = [
    (342, "PPPG 7GL", 7, 600, 4.75),
    (343, "PPPG 9GL", 9, 320, 6.25),
    (344, "PPPG 11GL", 11, 240, 6.75),
    (345, "PPPG 13.5GL", 13.5, 300, 6.00),
    (346, "PPPG 16GL", 16, 240, 7.00),
    (347, "PPPG 19GL", 19, 180, 9.75),
    (348, "PPPG 21GL", 21, 120, 11.25),
    (349, "PPPG 25GL", 25, 120, 14.25),
]

# --------------------------------------------------------------------------
# Folio 13 -- G.I. AND M.S. CONDUIT. HSN 73069090 (pipe), 73269099 (fittings).
# THIS IS THE TABLE THAT PUTS METAL CONDUIT BACK IN SCOPE.
# G.I. is hot-dip galvanised (silver); M.S. is painted mild steel (black).
# Pipes are per METRE. (sr, code, od, pc_x_mtr, mtr_bdl, rate)
# --------------------------------------------------------------------------
F13_GI_PIPE = [
    (350, "PGIC 20", 20, "26 x 3m", 78, 265.00),
    (351, "PGIC 25", 25, "21 x 3m", 63, 320.00),
    (352, "PGIC 32", 32, "16 x 3m", 48, 490.00),
    (353, "PGIC 40", 40, "10 x 3m", 30, 760.00),
    (354, "PGIC 50", 50, "5 x 3m", 15, 860.00),
]
F13_MS_PIPE = [
    (355, "PMSC 20", 20, "26 x 3m", 78, 170.00),
    (356, "PMSC 25", 25, "21 x 3m", 63, 210.00),
    (357, "PMSC 32", 32, "16 x 3m", 48, 300.00),
    (358, "PMSC 40", 40, "10 x 3m", 30, 500.00),
    (359, "PMSC 50", 50, "5 x 3m", 15, 650.00),
]
# Metal circular boxes, screw type, WITH lid and screw. Per piece.
F13_GI_BOX_TERMINAL_1W = [
    (360, "PGIB 201", 20, 20, 200, 71.00),
    (361, "PGIB 251", 25, 20, 200, 72.50),
]
F13_MS_BOX_TERMINAL_1W = [
    (362, "PMSB 201", 20, 20, 200, 64.25),
    (363, "PMSB 251", 25, 20, 200, 67.00),
]
F13_GI_BOX_THROUGH_2W = [
    (364, "PGIB 202S", 20, 20, 200, 71.00),
    (365, "PGIB 252S", 25, 20, 200, 72.50),
]
F13_MS_BOX_THROUGH_2W = [
    (366, "PMSB 202S", 20, 20, 200, 64.25),
    (367, "PMSB 252S", 25, 20, 200, 67.00),
]
F13_GI_BOX_TEE_3W = [
    (368, "PGIB 203", 20, 20, 200, 71.00),
    (369, "PGIB 253", 25, 20, 200, 72.50),
]
F13_MS_BOX_TEE_3W = [
    (370, "PMSB 203", 20, 20, 200, 64.25),
    (371, "PMSB 253", 25, 20, 200, 67.00),
]

# --------------------------------------------------------------------------
# Folio 14 -- Sr 372-383
# --------------------------------------------------------------------------
F14_GI_BOX_INTERSECTION_4W = [
    (372, "PGIB 204", 20, 20, 200, 71.00),
    (373, "PGIB 254", 25, 20, 200, 72.50),
]
F14_MS_BOX_INTERSECTION_4W = [
    (374, "PMSB 204", 20, 20, 200, 64.25),
    (375, "PMSB 254", 25, 20, 200, 67.00),
]
F14_GI_INSPECTION_BEND = [
    (376, "PGI 20IBS", 20, 20, 200, 67.75),
    (377, "PGI 25IBS", 25, 20, 200, 68.75),
]
F14_MS_INSPECTION_BEND = [
    (378, "PMS 20IBS", 20, 20, 200, 61.50),
    (379, "PMS 25IBS", 25, 20, 200, 64.50),
]
F14_MS_NORMAL_BEND = [
    (380, "PMS 20NBS", 20, 12, 144, 61.25),
    (381, "PMS 25NBS", 25, 12, 144, 69.00),
]
F14_GI_NORMAL_BEND = [
    (382, "PGI 20NBS", 20, 12, 144, 69.50),
    (383, "PGI 25NBS", 25, 12, 144, 72.75),
]

# --------------------------------------------------------------------------
# Folio 16 -- PVC MINI / MAXI TRUNKING PROFILE. HSN 39162019, per METRE.
# Size is W x H. (sr, code, w, h, pc_x_mtr, mtr_bdl, rate)
# --------------------------------------------------------------------------
F16_MINI_TRUNKING = [
    (384, "PT2012", 20, 12, "100 x 2m", 200, 23.00),
    (385, "PT2512", 25, 12, "100 x 2m", 200, 27.25),
    (386, "PT3015", 30, 15, "100 x 2m", 200, 29.00),
    (387, "PT3212", 32, 12, "100 x 2m", 200, 34.00),
    (388, "PT 3212SPL", 32, 12, "100 x 2m", 200, 28.25),
    (389, "PT1616", 16, 16, "100 x 2m", 200, 22.00),
    (390, "PT2516", 25, 16, "100 x 2m", 200, 32.75),
    (391, "PT 2516SPL", 25, 16, "100 x 2m", 200, 27.25),
    (392, "PT3216", 32, 16, "100 x 2m", 200, 30.25),
    (393, "PT3816", 38, 16, "50 x 2m", 100, 53.00),
    (394, "PT3825", 38, 25, "50 x 2m", 100, 60.00),
    (395, "PT3838", 38, 38, "25 x 2m", 50, 79.50),
    (396, "PT5016", 50, 16, "50 x 2m", 100, 91.75),
]
F16_MAXI_TRUNKING = [
    (397, "PT5050", 50, 50, "20 x 2m", 40, 155.00),
    (398, "PT7550", 75, 50, "12 x 2m", 24, 374.75),
    (399, "PT7575", 75, 75, "9 x 2m", 18, 490.25),
    (400, "PT10050", 100, 50, "10 x 2m", 20, 610.75),
    (401, "PT100100", 100, 100, "6 x 2m", 12, 783.00),
    (402, "PT15050", 150, 50, "5 x 2m", 10, 929.25),
    (403, "PT150100", 150, 100, "4 x 2m", 8, 1130.50),
]
# Moulded fittings, per PIECE, HSN 39174000. (sr, code, w, h, pc_box, rate)
F16_TRUNK_COUPLER = [
    (404, "PTC 2012", 20, 12, 100, 3.25),
    (405, "PTC 2512", 25, 12, 100, 3.00),
    (406, "PTC 3212", 32, 12, 100, 3.00),
    (407, "PTC 1616", 16, 16, 100, 3.25),
    (408, "PTC 3816", 38, 16, 50, 5.50),
    (409, "PTC 3825", 38, 25, 50, 6.50),
]
F16_TRUNK_ELBOW = [
    (410, "PTB 2012", 20, 12, 100, 5.00),
    (411, "PTB 2512", 25, 12, 100, 3.25),
    (412, "PTB 3212", 32, 12, 100, 5.50),
    (413, "PTB 1616", 16, 16, 100, 3.25),
    (414, "PTB 3816", 38, 16, 100, 6.50),
    (415, "PTB 3825", 38, 25, 100, 8.00),
]
F16_TRUNK_TEE = [
    (416, "PTT 2012", 20, 12, 100, 5.50),
    (417, "PTT 2512", 25, 12, 50, 5.00),
    (418, "PTT 3212", 32, 12, 50, 6.50),
    (419, "PTT 1616", 16, 16, 100, 5.50),
    (420, "PTT 3816", 38, 16, 50, 7.75),
    (421, "PTT 3825", 38, 25, 50, 9.50),
]
F16_TRUNK_INTERNAL_BEND = [
    (422, "PTI 2512", 25, 12, 100, 2.25),
    (423, "PTI 3212", 32, 12, 100, 3.25),
    (424, "PTI 1616", 16, 16, 100, 3.25),
    (425, "PTI 3816", 38, 16, 100, 5.50),
    (426, "PTI 3825", 38, 25, 50, 7.00),
]

# --------------------------------------------------------------------------
# Folio 17 -- Sr 427-465
# --------------------------------------------------------------------------
F17_TRUNK_EXTERNAL_BEND = [
    (427, "PTE 2512", 25, 12, 100, 3.00),
    (428, "PTE 3212", 32, 12, 100, 5.00),
    (429, "PTE 1616", 16, 16, 100, 5.50),
    (430, "PTE 3816", 38, 16, 100, 6.50),
    (431, "PTE 3825", 38, 25, 50, 9.75),
]
F17_TRUNK_4WAY = [
    (432, "PTW3212", 32, 12, 50, 10.50),
]
# Polypropylene. Size cell prints "Standard", no mm.
# (sr, code, pc_box, pc_carton, rate)
F17_JUNCTION_LINKER = [
    (433, "PTJL7575", 35, 560, 11.75),
]
# Trunking-knockout surface switch box, white. Size in inches.
F17_TRUNK_SWITCH_BOX = [
    (434, "PTSB1", '3"x3"', 10, 300, 45.50, "16 x 16, 25 x 16 Knockout"),
    (435, "PTSB2", '6"x3"', 10, 200, 75.50, "16 x 16, 25 x 16 Knockout"),
]
# FABRICATED fittings, white, per PIECE, packed per BAG. (sr, code, w, h,
# pc_bag, rate)
F17_FAB_ELBOW = [
    (436, "PMTL50", 50, 50, 5, 89.25),
    (437, "PMTL751", 75, 50, 5, 213.25),
    (438, "PMTL752", 75, 75, 5, 254.50),
    (439, "PMTL1001", 100, 50, 5, 343.25),
    (440, "PMTL1002", 100, 100, 5, 364.75),
    (441, "PMTL1501", 150, 50, 5, 344.50),
]
F17_FAB_TEE = [
    (442, "PMTT50", 50, 50, 5, 125.25),
    (443, "PMTT751", 75, 50, 5, 213.25),
    (444, "PMTT752", 75, 75, 5, 254.50),
    (445, "PMTT1001", 100, 50, 5, 264.00),
    (446, "PMTT1002", 100, 100, 5, 364.75),
    (447, "PMTT1501", 150, 50, 5, 344.50),
]
F17_FAB_INTERNAL_ANGLE = [
    (448, "PMTI50", 50, 50, 5, 89.25),
    (449, "PMTI751", 75, 50, 5, 213.25),
    (450, "PMTI752", 75, 75, 5, 254.50),
    (451, "PMTI1001", 100, 50, 5, 338.75),
    (452, "PMTI1002", 100, 100, 5, 364.75),
    (453, "PMTI1501", 150, 50, 5, 344.50),
]
F17_FAB_EXTERNAL_ANGLE = [
    (454, "PMTE50", 50, 50, 5, 89.25),
    (455, "PMTE751", 75, 50, 5, 213.25),
    (456, "PMTE752", 75, 75, 5, 254.50),
    (457, "PMTE1001", 100, 50, 5, 338.75),
    (458, "PMTE1002", 100, 100, 5, 364.75),
    (459, "PMTE1501", 150, 50, 5, 344.50),
]
F17_FAB_END_CAP = [
    (460, "PFTC50", 50, 50, 5, 25.25),
    (461, "PFTC751", 75, 50, 5, 34.75),
    (462, "PFTC752", 75, 75, 5, 40.25),
    (463, "PFTC1001", 100, 50, 5, 51.50),
    (464, "PFTC1002", 100, 100, 5, 84.50),
    (465, "PFTC1501", 150, 50, 5, 93.00),
]

# --------------------------------------------------------------------------
# Folio 19 -- PVC PANEL TRUNKING. HSN 85381010, FRLS, grey, per METRE.
# Size is printed H x W here (not W x H like the mini/maxi profile).
# (sr, code, h, w, pc_x_mtr, mtr_carton, rate)
# --------------------------------------------------------------------------
F19_PANEL_TRUNK_STD_SLOT = [
    (466, "PPT1515", 15, 15, "200 x 1m", 200, 50.75),
    (467, "PPT2525", 25, 25, "130 x 1m", 130, 77.00),
    (468, "PPT3025", 30, 25, "125 x 1m", 125, 82.00),
    (469, "PPT4525", 45, 25, "90 x 1m", 90, 101.00),
    (470, "PPT4545", 45, 45, "50 x 1m", 50, 139.25),
    (471, "PPT4560", 45, 60, "50 x 1m", 50, 180.25),
    (472, "PPT6025", 60, 25, "70 x 1m", 70, 129.00),
    (473, "PPT6040", 60, 40, "60 x 1m", 60, 161.50),
    (474, "PPT6045", 60, 45, "50 x 1m", 50, 162.75),
    (475, "PPT6060", 60, 60, "40 x 1m", 40, 203.75),
    (476, "PPT7525", 75, 25, "60 x 1m", 60, 164.00),
    (477, "PPT7575", 75, 75, "30 x 1m", 30, 299.50),
    (478, "PPT10075", 100, 75, "24 x 1m", 24, 492.50),
    (479, "PPT100100", 100, 100, "16 x 1m", 16, 582.25),
]
F19_PANEL_TRUNK_THIN_SLOT = [
    (480, "PPT3025TS", 30, 25, "125 x 1m", 125, 85.75),
    (481, "PPT4525TS", 45, 25, "90 x 1m", 90, 105.25),
    (482, "PPT4545TS", 45, 45, "50 x 1m", 50, 147.75),
    (483, "PPT4560TS", 45, 60, "50 x 1m", 50, 182.75),
    (484, "PPT6025TS", 60, 25, "70 x 1m", 70, 138.25),
    (485, "PPT6040TS", 60, 40, "60 x 1m", 60, 169.75),
    (486, "PPT6045TS", 60, 45, "50 x 1m", 50, 171.00),
    (487, "PPT6060TS", 60, 60, "40 x 1m", 40, 215.25),
]
# Top cover: ONE dimension only (the width it covers). (sr, code, w, pc_x_mtr,
# mtr_carton, rate)
F19_PANEL_TRUNK_COVER = [
    (488, "PPT25T", 25, "100 x 1m", 100, 32.00),
    (489, "PPT40T", 40, "50 x 1m", 50, 51.75),
    (490, "PPT45T", 45, "50 x 1m", 50, 55.25),
    (491, "PPT60T", 60, "50 x 1m", 50, 84.75),
    (492, "PPT75T", 75, "25 x 1m", 25, 85.75),
    (493, "PPT100T", 100, "25 x 1m", 25, 137.25),
]

# --------------------------------------------------------------------------
# Folios 21-22 -- CORRUGATED FLEXIBLE CONDUIT. HSN 39173100 / 39172190 /
# 83071000. Priced per METRE. (sr, code, od, mtr_coil, mtr_bag, rate)
# --------------------------------------------------------------------------
F21_PP_FLEXIBLE = [
    (494, "PCFC 10", 10, 100, 1000, 8.50),
    (495, "PCFC 16", 16, 50, 500, 8.50),
    (496, "PCFC 20", 20, 50, 500, 11.75),
    (497, "PCFC 25", 25, 25, 250, 17.00),
    (498, "PCFC 32", 32, 25, 250, 28.75),
    (499, "PCFC 40", 40, 20, 100, 40.00),
    (500, "PCFC 50", 50, 15, 75, 59.50),
    (501, "PCFC 63", 63, 10, 50, 92.25),
]
F21_PVC_FLEXIBLE = [
    (502, "PCCL 10", 10, 100, 1000, 12.75),
    (503, "PCCL 16", 16, 50, 500, 14.00),
    (504, "PCCL 20", 20, 50, 500, 19.25),
    (505, "PCCL 25", 25, 25, 250, 26.00),
    (506, "PCCL 32", 32, 25, 250, 42.50),
    (507, "PCCL 40", 40, 20, 100, 50.50),
    (508, "PCCL 50", 50, 15, 75, 69.50),
    (509, "PCCL 63", 63, 10, 50, 108.25),
]
# Glands, per PIECE. (sr, code, od, pc_box, pc_carton, rate)
F22_CORRUGATED_GLAND = [
    (510, "PFAG 16", 16, 125, 2250, 5.75),
    (511, "PFAG 20", 20, 75, 1350, 7.75),
    (512, "PFAG 25", 25, 50, 900, 10.25),
    (513, "PFAG 32", 32, 30, 540, 12.25),
    (514, "PFAG 40", 40, 20, 360, 18.00),
    (515, "PFAG 50", 50, 5, 150, 24.25),
]
# Steel wire reinforced flexible PVC. NOTE: this table is sized by INSIDE
# diameter (the column header reads "ID (mm)"), unlike every other flexible
# table, which is sized by OD.
F22_STEEL_WIRE_PIPE = [
    (516, "PCWR 10", 10, 30, 300, 50.00),
    (517, "PCWR 16", 16, 30, 300, 65.50),
    (518, "PCWR 20", 20, 30, 240, 84.75),
    (519, "PCWR 25", 25, 30, 210, 104.00),
    (520, "PCWR 30", 30, 30, 150, 134.75),
    (521, "PCWR 40", 40, 30, 120, 155.75),
    (522, "PCWR 50", 50, 30, 90, 186.50),
    (523, "PCWR 60", 60, 15, 75, 261.50),
]
F22_STEEL_WIRE_GLAND = [
    (524, "PFRG 10", 10, 75, 1350, 10.25),
    (525, "PFRG 16", 16, 60, 1080, 11.50),
    (526, "PFRG 20", 20, 45, 810, 14.50),
    (527, "PFRG 25", 25, 30, 540, 19.00),
    (528, "PFRG 30", 30, 20, 360, 23.75),
    (529, "PFRG 40", 40, 15, 270, 31.50),
    (530, "PFRG 50", 50, 5, 150, 45.25),
]
# Galvanised steel flexible. Sized by NOMINAL size in mm, with the inch
# equivalent printed alongside. (sr, code, nominal_mm, inch, mtr_coil,
# mtr_bag, rate)
F22_GALV_STEEL_FLEXIBLE = [
    (531, "PGIFC 16", 16, '1/2"', 15, 210, 52.25),
    (532, "PGIFC 20", 20, '3/4"', 15, 150, 69.75),
    (533, "PGIFC 25", 25, '1"', 15, 105, 106.75),
    (534, "PGIFC 32", 32, '1 1/4"', 15, 75, 127.25),
    (535, "PGIFC 40", 40, '1 1/2"', 15, 75, 142.75),
    (536, "PGIFC 50", 50, '2"', 10, 50, 212.25),
]
# NOTE: Sr 538's code is printed UNSPACED ("PGIFCP20") where the rest of the
# table spaces it. Recorded as printed; norm_code folds the space anyway.
F22_GALV_STEEL_PVC_COATED = [
    (537, "PGIFCP 16", 16, '1/2"', 50, 250, 80.00),
    (538, "PGIFCP20", 20, '3/4"', 25, 150, 107.00),
    (539, "PGIFCP 25", 25, '1"', 25, 125, 162.50),
    (540, "PGIFCP 32", 32, '1 1/4"', 15, 75, 193.50),
    (541, "PGIFCP 40", 40, '1 1/2"', 15, 75, 228.00),
    (542, "PGIFCP 50", 50, '2"', 15, 60, 324.25),
]

# --------------------------------------------------------------------------
# Folio 24 -- CABLE TIES. HSN 39173100, nylon, black/white.
# Size is LENGTH x WIDTH in mm. (sr, code, length, width, pc_bag, bag_carton,
# total_pc_carton, rate)
# --------------------------------------------------------------------------
F24_CABLE_TIE = [
    (543, "PCT 100 2.5", 100, 2.5, 1000, 100, 100000, 0.25),
    (544, "PCT 1002.5 1", 100, 2.5, 100, 600, 60000, 0.25),
    (545, "PCT 150 3.0", 150, 3.0, 100, 420, 42000, 0.50),
    (546, "PCT 150 3.6", 150, 3.6, 100, 300, 30000, 0.75),
    (547, "PCT 200 3.6", 200, 3.6, 100, 250, 25000, 0.75),
    (548, "PCT 200 4.8", 200, 4.8, 100, 200, 20000, 1.25),
    (549, "PCT 250 3.6", 250, 3.6, 100, 200, 20000, 1.00),
    (550, "PCT 250 4.8", 250, 4.8, 100, 140, 14000, 1.50),
    (551, "PCT 300 3.6", 300, 3.6, 100, 190, 19000, 1.25),
    (552, "PCT 350 3.6", 350, 3.6, 100, 150, 15000, 1.50),
    (553, "PCT 350 4.8", 350, 4.8, 100, 100, 10000, 2.00),
    (554, "PCT 400 4.8", 400, 4.8, 100, 100, 10000, 2.25),
    (555, "PCT 400 7.6", 400, 7.6, 100, 50, 5000, 4.50),
    (556, "PCT 450 4.8", 450, 4.8, 100, 90, 9000, 2.75),
    (557, "PCT 500 4.8", 500, 4.8, 100, 60, 6000, 3.25),
    (558, "PCT 100 1.8", 100, 1.8, 1000, 120, 120000, 0.25),
    (559, "PCT 1001.8 1", 100, 1.8, 100, 800, 80000, 0.25),
    (560, "PCT 300 4.8", 300, 4.8, 100, 120, 12000, 1.75),
]


# ==========================================================================
# Building rows
# ==========================================================================
# Every table above declares its spec EXPLICITLY rather than going through
# pwlib.parse_conduit_code. That is deliberate: these folios use at least a
# dozen different code grammars (PT2012 is 20x12 mm of trunking, PGIC 20 is
# 20 mm of galvanised pipe, PAB 139119OL is a 139x119 mm enclosure, PCT 150
# 3.6 is a 150x3.6 mm tie), and the same trailing letter means different things
# in different ranges -- PRCB 19H is a 4-way BRANCH box while PRCS 19H is a
# HEAVY-grade pipe. Widening the conduit decoder to swallow all of that would
# make it guess where it currently refuses, and the folio-02 cross-check that
# depends on it would go soft.
#
# The transcription is instead cross-checked by `_dims_in_code`: the FIRST
# printed dimension must appear in the code's own digit stream. That is the
# check that catches a transposed digit, which on a vision-only read is the
# likeliest single slip. Tables priced in inches, or whose size cell prints a
# word, opt out by passing dims=None.
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "point-wiring-price-ingest", "scripts"))
import pwlib as PW  # noqa: E402

HSN_PVC_FITTING = "39174000"
HSN_SOLVENT = "35061000"
HSN_TAPE = "85469090"
HSN_SPRING = "73201019"
HSN_AWB = "85381010"
HSN_METAL_PIPE = "73069090"
HSN_METAL_FITTING = "73269099"
HSN_METAL_FAN_BOX = "73072900"
HSN_TRUNK_PROFILE = "39162019"
HSN_PANEL_TRUNK = "85381010"
HSN_FLEX_PP = "39173100"
HSN_FLEX_SWR = "39172190"
HSN_FLEX_STEEL = "83071000"
HSN_TIE = "39173100"

_C_FITTING = "Black, Grey, Ivory, White"
_C_PP = "Ivory, Black, Grey"
_C_GREY = "Grey"
_C_TRUNK = "Ivory, White"
_C_WHITE = "White"
_C_TIE = "Black, White"
_ALSO_RG = " Also available in Red and Green."


def _dims_in_code(code, dims):
    """The first printed dimension must appear in the code's digit stream.

    `PAB 1801OL` (180x130x75) and `PAB 1802OL` (180x130x100) share a footprint
    and encode only the first dimension plus a serial, which is exactly why
    this tests the first dimension and not all of them.
    """
    if not dims:
        return None
    digits = "".join(ch for ch in str(code) if ch.isdigit() or ch == ".")
    first = str(dims[0])
    if first.endswith(".0"):
        first = first[:-2]
    if first not in digits:
        return (f"{code}: printed first dimension {dims[0]} does not appear in "
                f"the code (digits {digits!r}) -- transposed?")
    return None


def _mk(code, family, folio, page, item_class, rate, uom, hsn, pack_qty,
        pack_printed, colours, note_extra="", dims=None, sr=None, **spec):
    """One catalog row, spec supplied by the caller rather than decoded."""
    err = _dims_in_code(code, dims)
    rec = {
        "item_class": item_class,
        "product_family": family,
        "product_code": code,
        "rate": rate,
        "rate_uom": uom,
        "pack_qty": pack_qty,
        "pack_printed": pack_printed,
        "hsn_code": hsn,
        "source_page": page,
        "conduit_grade": "NA",
        "conduit_material": "PVC",
        "box_style": "NA",
        "box_depth": "NA",
        "pack_region": "STANDARD",
        "variant_tag": "",
    }
    rec.update(spec)
    size_bits = []
    for k, lbl in (("conduit_od_mm", "mm"), ("size_w_mm", "mm")):
        if rec.get(k) is not None:
            size_bits.append(f"{rec[k]} {lbl}")
            break
    if rec.get("size_h_mm") is not None:
        size_bits.append(f"x {rec['size_h_mm']}")
    if rec.get("size_d_mm") is not None:
        size_bits.append(f"x {rec['size_d_mm']}")
    rec["description"] = f"{family.title()}" + (
        ", " + " ".join(size_bits) if size_bits else "")
    rec["notes"] = (f"Sr.No. {sr} on folio {folio}. Colours: {colours}."
                    f"{note_extra}")
    return rec, err


def _box(table, family, folio, page, ways, style, depth, colours,
         material="PVC", item_class="JUNCTION_BOX", hsn=HSN_PVC_FITTING,
         chip_upto=25, extra=""):
    out, bad = [], []
    for sr, code, od, pc_box, pc_carton, rate in table:
        note = extra + (_ALSO_RG if chip_upto and od <= chip_upto else "")
        if depth == "DEEP":
            note += (" The deep range stops at 32 mm -- there is no 40 or "
                     "50 mm deep box.")
        rec, err = _mk(code, family, folio, page, item_class, rate,
                       "per_piece", hsn, pc_box,
                       f"{pc_box if pc_box is not None else '-'}/{pc_carton}",
                       colours, note, dims=(od,), sr=sr,
                       conduit_od_mm=od, ways=ways, box_style=style,
                       box_depth=depth, conduit_material=material)
        (bad if err else out).append(err or rec)
    return out, bad


def _fitting(table, family, folio, page, item_class, colours,
             material="PVC", hsn=HSN_PVC_FITTING, extra=""):
    """A plain OD-sized fitting: (sr, code, od, pc_box, pc_carton, rate)."""
    out, bad = [], []
    for sr, code, od, pc_box, pc_carton, rate in table:
        rec, err = _mk(code, family, folio, page, item_class, rate,
                       "per_piece", hsn, pc_box,
                       f"{pc_box if pc_box is not None else '-'}/{pc_carton}",
                       colours, extra, dims=(od,), sr=sr,
                       conduit_od_mm=od, conduit_material=material)
        (bad if err else out).append(err or rec)
    return out, bad


def _wh(table, family, folio, page, item_class, colours, uom, hsn,
        material="PVC", swap=False, extra=""):
    """A W x H table: (sr, code, a, b, pack_a, pack_b, rate) for per_metre,
    or (sr, code, a, b, pc_box, rate) for per_piece."""
    out, bad = [], []
    for row in table:
        if uom == "per_metre":
            sr, code, a, b, pcm, bdl, rate = row
            pack_qty, pack_printed = bdl, f"{pcm} = {bdl} Mtr"
        else:
            sr, code, a, b, pc_box, rate = row
            pack_qty, pack_printed = pc_box, f"{pc_box} Pc/Box"
        w, h = (b, a) if swap else (a, b)
        rec, err = _mk(code, family, folio, page, item_class, rate, uom, hsn,
                       pack_qty, pack_printed, colours, extra, dims=(a,), sr=sr,
                       size_w_mm=w, size_h_mm=h, conduit_material=material)
        (bad if err else out).append(err or rec)
    return out, bad
