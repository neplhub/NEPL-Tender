"""Shared library for the point-wiring pricing category.

Single source of truth for:
  - the point-wiring-master schema (sheet -> column order)
  - the item-class taxonomy (wire / conduit + fittings / modular front)
  - supplier-text normalization: wire codes, conduit codes, module sizes
  - small openpyxl read/append helpers

Scope note: this category covers what makes up a WIRING POINT -- the single-core
wire pulled through it, the PVC conduit and the fittings along the run, and the
Legrand modular switch / plate / box at the operating end. It is a SEPARATE
category from cable pricing (pricing/cable-price-master.xlsx), panel pricing
(panels/panel-master.xlsx) and termination pricing
(pricing/termination-master.xlsx). Do not merge them.

Why it cannot live in any of the others:
  - a CABLE is an exact-match lookup on a full description; a POINT is
    ASSEMBLED from a wire rate per metre, a conduit rate per metre, four
    accessories consumed at four different rates, a lumpsum and a labour
    figure. The deliverable is a rate per point, not a rate looked up.
  - multicore / armoured cable belongs in the cable master. Only SINGLE-CORE
    house wire lives here, which is why there is no `cores` column.
  - the three lists print three DIFFERENT KINDS OF PRICE (see PRICE_BASIS).
    The cable `rates` sheet has one `base_rate` and nowhere to record that.

This file is dependency-light (openpyxl only). If a second skill in this
category is ever added, COPY it verbatim and keep the copies identical -- the
same rule the cable, panel and termination categories follow.
"""
import re
import unicodedata

import openpyxl

# --------------------------------------------------------------------------
# Schema (must match init_point_wiring_master.py)
# --------------------------------------------------------------------------
SCHEMA = {
    # One row per ORDERABLE part number, three product shapes in one sheet --
    # the same grain as panel-master's `catalog` and termination's.
    #
    # Unlike termination, NO extra discriminator sits in the identity: no
    # supplier in this category prints one code at two prices. The Havells
    # colour slot is a PLACEHOLDER inside one printed code, not seven parts
    # (see `colours_available` and `resolve_colour_code`), and Precision's
    # North-India twin carries its own printed code, so it separates by itself.
    "catalog": [
        # --- identity ---------------------------------------------------
        "part_id", "brand", "item_class", "product_family",
        "product_code", "product_code_norm", "description",
        # --- WIRE shape (Havells): a conductor size in a family, sold as a
        #     coil. SINGLE CORE ONLY -- multicore and armoured cable are the
        #     cable category's job, never this one's.
        "size_mm2", "wire_family", "colours_available",
        # --- CONDUIT shape (Precision): an outside diameter in a mechanical
        #     grade, plus everything that rides on the run. `conduit_od_mm` is
        #     the OD the part FITS; `conduit_material` is what the PART is made
        #     of (a polypropylene clip on a PVC pipe is PP).
        #     GRADE and MATERIAL are deliberately ORTHOGONAL: FRLS is a
        #     material property and LMS/MMS/HMS is a mechanical stress grade.
        #     Folding them into one "FRLS_MMS" value would make "any 25 mm MMS"
        #     silently miss the FRLS pipe.
        "conduit_od_mm", "conduit_od2_mm",      # od2: reducers, PRR 5040
        "conduit_grade", "conduit_material", "wall_thickness_mm",
        "ways", "box_style", "box_depth", "pack_region",
        # --- MODULAR shape (Legrand Myrius): a cat.no occupying N modules in
        #     a finish. min/max because the list prints RANGES ("1/2 Module",
        #     "12/16 Module") and GRIDS ("2*4 Module") as well as plain counts.
        "module_size", "module_min", "module_max", "finish",
        "current_rating_a", "rating_w", "pole_config",
        # --- shared: the qualifier that separates two otherwise identical
        #     rows. Pipe-separated tokens, e.g.
        #     WITH_INDICATOR | ISI | BLDC | 360 | BIG | ANTI_BACTERIAL |
        #     INTERMEDIATE | SPECIAL_SIZE | LONG
        "variant_tag",
        # --- commercial --------------------------------------------------
        # price_basis is NOT decoration. Three lists, three kinds of price:
        # Havells prints a LIST price before GST, Legrand an MRP that already
        # INCLUDES GST, Precision a bare RATE. Discounting a GST-inclusive MRP
        # as if it were an ex-GST list price is the most expensive mistake
        # available in this category, so the basis travels with every row.
        "price_basis", "rate", "rate_uom",
        "coil_length_m",        # 90 / 180 / 1000 on per_coil wire
        "rate_per_m",           # DERIVED: rate / coil_length_m, and = rate for
                                # per-metre conduit. THIS is what the team's
                                # calculation sheet consumes (it writes
                                # `=8300/180` by hand), not the coil price.
        "pack_qty", "pack_printed", "hsn_code", "stock_status",
        # --- version / audit ---------------------------------------------
        # date_basis exists because TWO OF THE THREE lists print no effective
        # date at all. An inferred date must never be indistinguishable from a
        # printed one.
        "effective_date", "date_basis", "source_kind",
        "source_pdf", "source_page", "ingested_at",
        "superseded", "superseded_by", "notes",
        # --- ADDED 2026-07-30 with the FULL books ------------------------
        # These MUST stay at the END of the list. `append_rows` writes cells
        # positionally in SCHEMA order against a header row that was created
        # from an older SCHEMA, so the old columns have to remain an exact
        # prefix -- append here, never insert. `migrate_schema.py` adds the
        # missing header cells to a live master.
        #
        # CABLE shape (Havells folios 4-6, loaded 2026-07-30): the count that
        # identifies a multicore cable. Deliberately absent while the list was
        # single-core only; the full list prices 2-19 core round sheathed
        # flexible, so "no cores column" stopped being true rather than being
        # wrong. Single-core wire leaves it blank -- it is not `1`.
        "cores",
        "pairs",                 # telecom switchboard cable, 1-20 pair
        # Rectangular geometry, for the things that have no OD at all:
        # trunking profile (W x H), adaptable / all-weather boxes (W x H x D),
        # cable ties (length x width). Which two or three are used is per
        # item_class and stated in the row's description.
        "size_w_mm", "size_h_mm", "size_d_mm",
    ],
    "brands": [
        "canonical_name", "aliases", "has_price_list", "latest_effective",
        "item_classes", "price_basis", "notes",
    ],
    # `ex_gst` from the termination log is deliberately NOT carried over: a
    # boolean cannot express three bases, and writing ex_gst=TRUE against a
    # Legrand MRP would store a falsehood in the audit trail.
    "ingestion_log": [
        "log_id", "brand", "original_filename", "archived_path",
        "effective_date", "date_basis", "catalog_rows", "ingested_at",
        "price_basis", "source_kind", "notes",
    ],
    # NO DISCOUNTS SHEET, on the user's standing instruction (2026-07-27, set
    # for the termination category and carried here): trade terms move per job
    # and per negotiation, so a stored discount goes stale silently and quotes
    # a wrong net at full confidence. Every `rate` here is the PRINTED price; a
    # discount is supplied at query time (`find_*.py --discount`) and never
    # persisted.
    #
    # NO point_kits SHEET either. The SOP's expansion rules (one 4-way junction
    # per point, one saddle per metre, one bend per 5 m, one coupler per 3 m,
    # and the switch kit per point type) belong to the point-rate builder,
    # which is a separate skill and deliberately out of scope. `ensure_sheet()`
    # makes adding a sheet later an append, not a migration, so there is
    # nothing to reserve.
}

# Within one brand a PRINTED product code is unique by construction -- it is
# the supplier's own identity. Nothing in this category prints one code at two
# prices, so no thread/material-style discriminator is needed (contrast
# termlib.CATALOG_KEY, where MCF 07 legitimately carried three rows).
#
# `item_class` is deliberately OUT of the key, a considered deviation from
# termination. Leaving it in makes the row's IDENTITY depend on OUR taxonomy:
# refining JUNCTION_BOX -> JUNCTION_BOX_DEEP on a re-read would then create a
# second LIVE row instead of superseding the first, silently doubling a price.
# The guard is an integrity check in spot_check.py -- no product_code_norm may
# carry two item_class values within one brand.
CATALOG_KEY = ["brand", "product_code_norm", "effective_date"]
VARIANT_KEY = [k for k in CATALOG_KEY if k != "effective_date"]

# --------------------------------------------------------------------------
# Controlled vocabularies
# --------------------------------------------------------------------------
ITEM_CLASSES = {
    # --- the conductor pulled through the conduit (Havells) -------------
    "WIRE_SINGLE_CORE",
    # --- the OTHER Havells cables (folios 4-6, loaded 2026-07-30) -------
    # The 2-page extract carried only single-core, which is why the schema
    # said "single core only". The full 8-page list prices six more shapes.
    # They are separate classes, not a `cores` flag on WIRE_SINGLE_CORE,
    # because a point-wiring lookup for "2.5 sq.mm wire" must never return a
    # 3-core sheathed cable at 14x the price.
    "WIRE_MULTICORE",       # WSMFDSKG round sheathed flexible, 2-19 core
    "CABLE_SUBMERSIBLE",    # WSPNDSKG flat 3-core submersible
    "CABLE_TELECOM",        # WSTTATE switchboard, priced by PAIRS not sq.mm
    "CABLE_COAXIAL",        # WSOJTT RG 59 / RG 06 / RG 11, and RG 06 CCS
    "CABLE_CCTV",           # WSOJTDW 3+1 and 4+1
    "CABLE_SPEAKER",        # WSPFDNWB twin core
    "CABLE_LAN",            # WSLJT UTP CAT 6, 23 and 24 AWG
    # --- the conduit run (Precision) -----------------------------------
    # One class per thing the SOP counts SEPARATELY, because the point-rate
    # builder consumes them at four different rates: one junction box per
    # point, one saddle per metre, one bend per 5 m, one coupler per 3 m.
    "CONDUIT",          # the pipe itself, per metre. PRCS / PFRL / PGIC / PMSC
    "JUNCTION_BOX",     # PRCB circular boxes: ways 1-4, style, standard/deep
    "COUPLER",          # PCR
    "REDUCER",          # PRR   (conduit_od_mm -> conduit_od2_mm)
    "BEND",             # PRBN slip, PRBL slip long, PIB/PGI/PMS inspection
    "SADDLE",           # PRBS space bar, PRSS strap, PPSC PP clip, PRUC U clip
    "LOOP_IN_BOX",      # PRLB box extension
    # --- the rest of the Precision fittings range (loaded 2026-07-30) ---
    "CIRCULAR_LID",     # PRCL / PRCLWS, sized by LID diameter not conduit OD
    "EXTENSION_RING",   # PRER
    "END_CAP",          # PREC
    "BUSH_ADAPTOR",     # PMBA male / PFBA female
    "ELBOW",            # PRE round, PIE inspection
    "TEE_FITTING",      # PRT round, PIT inspection
    "ADAPTABLE_BOX",    # PAB 75L..225SL, rectangular, no conduit OD
    "SURFACE_SWITCH_BOX",   # PSB1/2, PTSB1/2
    "SWITCH_BOX_FLUSH",     # PFSB1/2
    "SWITCH_BOX_LID",       # PSBL1/2 LID
    "FAN_BOX",          # PRFB PVC, PMFB metal-with-rod
    "JUNCTION_LINKER",  # PTJL7575
    # --- consumables (Precision folios 09, 24) --------------------------
    "SOLVENT_CEMENT",   # PSC, priced per TIN by ml -- no OD, no length
    "INSULATION_TAPE",  # PPIT
    "BENDING_SPRING",   # PBS light / medium / heavy gauge
    "CABLE_TIE",        # PCT, sized length x width in mm
    # --- trunking (Precision folios 16-19) ------------------------------
    "TRUNKING",             # PT mini / maxi profile, per metre, W x H
    "TRUNKING_FITTING",     # PTC/PTB/PTT/PTI/PTE/PTW moulded, PMT* fabricated
    "PANEL_TRUNKING",       # PPT slotted, per metre, H x W
    "PANEL_TRUNKING_COVER",  # PPT..T top cover, per metre
    # --- flexible conduit (Precision folios 21-22) ----------------------
    "FLEXIBLE_CONDUIT",         # PCFC PP, PCCL PVC, PCWR steel-wire-reinforced,
                                # PGIFC galv steel, PGIFCP galv steel PVC-coated
    "FLEXIBLE_CONDUIT_GLAND",   # PFAG corrugated, PFRG steel-wire-reinforced
    # --- IP67 enclosures (Precision folio 11) ---------------------------
    "WEATHERPROOF_BOX",     # PAB ....OL / ....TL, ABS, opaque / transparent lid
    "PG_GLAND",             # PPPG, polypropylene
    # --- Legrand Myrius: the MECHANISM half of a switchboard ------------
    "SWITCH",           # 6-32A, 1way/2way/intermediate, SP/DP, +/- indicator
    "PUSH_BUTTON",      # push button and bell push
    "SOCKET",           # 6A / 6-16A 2M-3M / 16A switched socket, ISI
    "FAN_REGULATOR",    # step, 360, BLDC
    "DIMMER",           # rotary light / LED
    "INDICATOR",        # indicator, bell call indicator, lamp for switches
    "BUZZER",           # its own class: a buzzer sounds, an indicator shows
    "SENSOR",           # IR / motion
    "TIMER_REMOTE",     # remote control hand units and receivers
    "DATA_OUTLET",      # RJ11, RJ45 Cat5E/6/6A, TV coax, telephone
    "AV_OUTLET",        # audio-video, HDMI, VGA, projector, speaker socket
    "USB_CHARGER",
    "MOTOR_STARTER",    # 16A / 25A
    "SHAVER_SOCKET",    # a dual-voltage isolated socket, not a power socket
    "HOSPITALITY",      # keycard, key fob, DND/MMR
    "LIGHT_MODULE",     # emergency light, skirting light, reading light
    "SOUND_MODULE",     # ceiling loudspeaker, volume control, BT diffusion
    "CABLE_OUTLET",
    "BLANKING_PLATE",
    # --- Legrand Myrius: the CARRIER half -------------------------------
    "COVER_PLATE",          # 6795 / 6796 / 6797 / 6798, 1M-18M, 13 finishes
    "BOX_METAL_FLUSH",      # 6890 07/08/09/10/11/42 ...
    "BOX_METAL_SURFACE",    # 6890 21/22
    "BOX_PLASTIC_SURFACE",  # 6733
}

# FIVE shapes, five validation rules -- the same idea as termlib's
# GLAND_SHAPED / LUG_SHAPED split. The self-test asserts they partition
# ITEM_CLASSES exactly, so a new class cannot be added without deciding which
# validation rules apply to it.
#
# NOTE (2026-07-30): MODULAR_SHAPED used to be defined as the REMAINDER
# (ITEM_CLASSES - WIRE - CONDUIT). That silently swallowed every class added
# with the full books and validated cable ties as if they were Legrand
# modules. All five sets are now explicit and the partition assertion is what
# forces a shape decision on the next addition.
WIRE_SHAPED = {"WIRE_SINGLE_CORE"}

# Priced by a coil, identified by cores or pairs rather than by one sq.mm.
CABLE_SHAPED = {"WIRE_MULTICORE", "CABLE_SUBMERSIBLE", "CABLE_TELECOM",
                "CABLE_COAXIAL", "CABLE_CCTV", "CABLE_SPEAKER", "CABLE_LAN"}

# Carries a conduit_od_mm: it either IS a conduit or it fits one.
CONDUIT_SHAPED = {"CONDUIT", "JUNCTION_BOX", "COUPLER", "REDUCER",
                  "BEND", "SADDLE", "LOOP_IN_BOX",
                  "EXTENSION_RING", "END_CAP", "BUSH_ADAPTOR",
                  "ELBOW", "TEE_FITTING", "FAN_BOX", "BENDING_SPRING",
                  "FLEXIBLE_CONDUIT", "FLEXIBLE_CONDUIT_GLAND", "PG_GLAND"}

# Rectangular or free-form: no conduit OD exists for these at all. A circular
# LID belongs here and not above, because its printed size is its OWN diameter
# (65 / 80 / 85 / 90 / 93 / 110 mm) and one lid serves several conduit sizes --
# filing 110 as a "conduit OD" would both exceed the series and be a falsehood.
RECT_SHAPED = {"CIRCULAR_LID", "ADAPTABLE_BOX", "WEATHERPROOF_BOX",
               "SURFACE_SWITCH_BOX", "SWITCH_BOX_FLUSH", "SWITCH_BOX_LID",
               "JUNCTION_LINKER", "CABLE_TIE",
               "TRUNKING", "TRUNKING_FITTING",
               "PANEL_TRUNKING", "PANEL_TRUNKING_COVER",
               "SOLVENT_CEMENT", "INSULATION_TAPE"}

MODULAR_SHAPED = {
    "SWITCH", "PUSH_BUTTON", "SOCKET", "FAN_REGULATOR", "DIMMER", "INDICATOR",
    "BUZZER", "SENSOR", "TIMER_REMOTE", "DATA_OUTLET", "AV_OUTLET",
    "USB_CHARGER", "MOTOR_STARTER", "SHAVER_SOCKET", "HOSPITALITY",
    "LIGHT_MODULE", "SOUND_MODULE", "CABLE_OUTLET", "BLANKING_PLATE",
    "COVER_PLATE", "BOX_METAL_FLUSH", "BOX_METAL_SURFACE",
    "BOX_PLASTIC_SURFACE",
}

# Anything sold by length carries a rate_per_m; everything else is per piece.
LENGTH_PRICED = ({"WIRE_SINGLE_CORE", "CONDUIT", "FLEXIBLE_CONDUIT",
                  "TRUNKING", "PANEL_TRUNKING", "PANEL_TRUNKING_COVER"}
                 | CABLE_SHAPED)

# A CARRIER must state its module size -- that is the whole point of it, and
# the point kits ask for "1M plate", "3M backbox" by name. A MECHANISM should
# but need not: `6792 24 Lamp for Switches - 230V AC` prints no module.
MODULE_REQUIRED = {"COVER_PLATE", "BOX_METAL_FLUSH", "BOX_METAL_SURFACE",
                   "BOX_PLASTIC_SURFACE"}

# Havells prints THREE families, and the code PREFIX alone does not identify
# them: WSFFDN covers plain FR *and* HTR FR Home Shield. The COIL LETTER is
# what separates them -- A = 90 m Home Shield, L = 180 m FR, G = 1000 m FR
# higher size. Getting this wrong labels the whole 90 m table as FR.
WIRE_FAMILIES = {"FR", "FR_LSH", "HTR_FR_HOME_SHIELD"}

# The wire code's colour placeholder, AFTER norm_code. Havells prints that
# placeholder TWO different ways in one PDF: U+2026 HORIZONTAL ELLIPSIS on the
# Home Shield, higher-size and FR-LSH tables, and three ASCII full stops on the
# FR 180 m table. NFKC folds U+2026 to "..." for us; norm_code then folds any
# run of dots to this single sentinel. Left unfolded, one wire becomes two
# parts. '#' is safe because no supplier in this category prints it.
COLOUR_SLOT = "#"

# Page 1 footnote, verbatim: "Fill the colour code i.e. R = Red, B = Blue,
# K = Black, G = Green, E = Grey, Y = Yellow, W = White"
COLOUR_CODES = {
    "R": "Red", "B": "Blue", "K": "Black", "G": "Green",
    "E": "Grey", "Y": "Yellow", "W": "White",
}
# "Colours available - single core PVC - Red, Yellow, Blue, Green, Black,
# Grey & White." (7)  vs FR-LSH's five, printed on page 2.
FR_COLOURS = "R|Y|B|G|K|E|W"
FR_LSH_COLOURS = "R|Y|B|K|G"

CONDUIT_GRADES = {"LMS", "MMS", "HMS", "NA"}
# PRCS...SPL is NOT a grade -- those rows are grade NA with a printed wall
# thickness ("19x1mm") and variant_tag SPECIAL_SIZE.
# METAL IS NO LONGER OUT OF SCOPE (2026-07-30, second revision). The earlier
# rule -- "no MS, no GI" -- rested on a fact that has since evaporated: the
# 3-folio excerpt carried no metal conduit and no price list for BEC or AKG
# existed, so a metal query could only have been answered by substituting a PVC
# rate. The FULL 26-folio Precision book prices GI and MS conduit outright
# (folio 13, Sr 350-359) and their fittings (folio 14, Sr 360-383), so the
# honest answer is now a real rate from a real list, under the brand already
# loaded. `find_conduit.py` no longer refuses these by name.
CONDUIT_MATERIALS = {
    "PVC", "PVC_FRLS", "PP", "NA",
    "GI",               # hot-dip galvanised steel conduit, PGIC / PGIB / PGI
    "MS",               # painted mild steel conduit, PMSC / PMSB / PMS
    "ABS",              # IP67 all-weather enclosures
    "NYLON",            # cable ties
    "STEEL_GALV",       # PGIFC galvanised steel FLEXIBLE conduit
    "STEEL_GALV_PVC",   # PGIFCP the same with a PVC coating
    "STEEL_WIRE_PVC",   # PCWR steel-wire-reinforced flexible PVC
}

# 19/20/25/32/40/50/63 mm is the socketed-conduit series Precision tabulates.
# The flexible and gland ranges run smaller (PP flexible from 10 mm, PG glands
# from 7 mm), which is why OD_MIN is 7 and not 15.
OD_SERIES = [19, 20, 25, 32, 40, 50, 63]

# BRANCH_U / _Y / _H added 2026-07-30 with folios 04 and 06. The trailing
# letter on a PRCB code is the branch PATTERN (U = 2 way, Y = 3 way,
# H = 4 way) -- the same letter on a PRCS *pipe* code means HEAVY mechanical
# stress. Same character, two meanings, told apart by the prefix, which is why
# these rows declare their spec rather than being decoded.
# A BACK OUTLET is not a style: it is the same pattern with an extra rear
# entry, so it keeps its base style and carries BACK_OUTLET as a variant_tag.
BOX_STYLES = {"TERMINAL", "ANGLE", "THROUGH", "TEE", "INTERSECTION",
              "BRANCH_U", "BRANCH_Y", "BRANCH_H", "NA"}
# "DEEP" is the printed "DEEP CIRCULAR BOX WITH LID & SCREW" range. Angle-2-way
# and Through-2-way are both 2 way but different products with different codes,
# which is why `ways` alone can never identify a box.
BOX_DEPTHS = {"STANDARD", "DEEP", "NA"}

PACK_REGIONS = {"STANDARD", "NORTH_INDIA", "NA"}

# Not a closed set in principle -- parse_module_size derives it -- but these
# are the tokens the 2026 Myrius excerpt actually prints. The ranges and the
# 2*4 grid are real: 6890 07 is "1/2 Module", 6890 11 is "12/16 Module",
# 6795 09 is "2*4 Module", 6795 17 is "16 Module (Big)".
MODULE_SIZES = {"1M", "2M", "3M", "4M", "6M", "8M", "9M", "12M", "16M", "18M",
                "16M_BIG", "1-2M", "8-9M", "12-16M", "18-24M", "2X4M", "NA"}

FINISHES = {
    "CLASSIC_WHITE",     # 6792 / 6793 mechanism, 6795 01-18 plates
    "CHARCOAL_GREY",     # 6794 mechanism, 6797 01-18 plates
    "ICE_WHITE", "ICE_BLACK", "PEARL_CHAMPAGNE", "SONIC_SILVER",
    "DARK_FADE",         # 6796
    "ICE_GRAPHITE", "ICE_SILK",
    "WHITE_GLASS", "BLACK_GLASS",
    "NA",
}
# ANTI_BACTERIAL is deliberately NOT a finish: it is printed on MECHANISMS as
# well as on plates, so it is a variant_tag.

RATE_UOMS = {"per_metre", "per_piece", "per_coil"}

# Three documents, three kinds of price. Precision's terms page is one of the
# missing folios, so its basis is genuinely unknown and says so rather than
# being assumed either way.
PRICE_BASIS = {
    "LIST_EX_GST",     # a list price BEFORE tax
    # Havells, corrected 2026-07-30. The 2-page extract stopped at the tables
    # and its per-page note said only "as per Regular Terms & Conditions", so
    # this book recorded LIST_EX_GST by inference. The full 8-page PDF carries
    # the terms page that was missing, and it states outright:
    #   "The List prices are inclusive of GST."
    # A list price that already includes tax is neither of the other two, and
    # collapsing it into MRP_INCL_GST would lose that it is a LIST price with a
    # trade discount behind it. This is the single most expensive field in the
    # category -- discounting a tax-inclusive figure as if it were ex-tax
    # overstates the recoverable discount by the whole GST rate.
    "LIST_INCL_GST",
    "MRP_INCL_GST",    # Legrand "MRP inclusive of all taxes including GST"
    "RATE_UNSTATED",   # Precision "RATE Mtr." / "RATE Pc.", basis not printed
}

# TWO OF THE THREE lists print no effective date. Recording HOW the date was
# arrived at is what stops an inferred date hardening into a fact.
DATE_BASIS = {"PRINTED_WEF", "PDF_METADATA", "FILENAME",
              "TEAM_WORKBOOK", "USER_STATED", "ASSUMED"}
SOURCE_KINDS = {"PRICE_LIST_PDF", "TEAM_WORKBOOK", "VENDOR_QUOTE"}

STOCK_STATUS = {"STOCKED", "MADE_TO_ORDER", "NA"}

POLE_CONFIGS = {"SP", "DP", "TP", "NA"}

# Havells' 400 sq.mm / 1000 m coil is Rs 13,159,990. termlib's ceiling of
# 500,000 would REFUSE that whole higher-size table, so this one is raised
# deliberately rather than by accident.
# Precision's cable ties start at Rs 0.25 a piece, so the floor cannot be 1.0
# any more -- at 1.0 the whole 18-row tie table would have been REFUSED.
RATE_MIN, RATE_MAX = 0.20, 20_000_000.0
# 7 mm is the smallest PG gland, 63 mm the largest flexible conduit.
OD_MIN, OD_MAX = 7.0, 70.0
MODULE_LO, MODULE_HI = 1, 24


# --------------------------------------------------------------------------
# Normalization
# --------------------------------------------------------------------------
def norm_num(v):
    """Canonical string for a number so 4, 4.0, '4' all compare equal.

    Carried over from pricelib / panellib / termlib -- the cable system hit a
    real idempotency bug when 4 and 4.0 hashed differently.
    """
    if v is None or v == "":
        return ""
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except (TypeError, ValueError):
        return str(v)


_DASHES = "‐‑‒–—―−­"
_DASH_RE = re.compile("[" + _DASHES + "]")
_WS_RE = re.compile(r"\s+")
_PUA_RE = re.compile(r"[-]")
# Havells' rupee glyph extracts as a plain BACKTICK (U+0060), so every price
# cell arrives as "` 1350.00". U+FFFD turns up wherever a glyph was already
# lost when a workbook was saved.
_JUNK = {"`": "", "�": "", "°": " DEG "}
_QUOTES = {"‘": "'", "’": "'", "“": '"', "”": '"', "′": "'", "″": '"'}


def norm_text(s):
    """Fold a free-text cell to a stable comparison key.

    NFKC -> strip PDF private-use glyphs -> drop the backtick rupee glyph ->
    fold every Unicode dash to '-' -> normalize quote marks -> collapse
    whitespace -> strip -> upper.

    NFKC matters more here than in the other categories: it is what turns
    Havells' U+2026 colour placeholder into three full stops, so that
    `norm_code` sees one shape instead of two.
    """
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    s = _PUA_RE.sub("", s)
    for bad, good in _JUNK.items():
        s = s.replace(bad, good)
    for bad, good in _QUOTES.items():
        s = s.replace(bad, good)
    s = _DASH_RE.sub("-", s)
    s = _WS_RE.sub(" ", s)
    return s.strip().upper()


_CODE_STRIP_RE = re.compile(r"[^A-Z0-9./" + re.escape(COLOUR_SLOT) + r"]")
_DOTRUN_RE = re.compile(r"\.{2,}")


def norm_code(s):
    """Canonical form of a supplier part code.

    Three jobs, each of which a naive version gets wrong:

    1. **Fold the Havells colour slot.** One PDF prints the placeholder as
       U+2026 on three tables and as three ASCII full stops on the fourth.
       NFKC (in norm_text) makes both "...", and any run of dots then folds to
       COLOUR_SLOT. Unfolded, `WSFFDN...L11X57` and `WSFFDN…L11X57` are two
       different parts for one wire.
    2. **Fold the Legrand space.** Cat.nos print as `6792 00` but the list has
       one typo (`679598`, page 6) with the space missing. Stripping spaces
       makes both resolve to the same part.
    3. **Keep the slot itself.** '#' stays in the charset so the placeholder
       survives; a single '.' also stays, because Precision's special sizes are
       printed with a decimal wall thickness.

    Note the ORDER: fold dot-runs BEFORE stripping, or '...' becomes '' and
    every wire code collapses onto its neighbours.
    """
    t = _DOTRUN_RE.sub(COLOUR_SLOT, norm_text(s))
    return _CODE_STRIP_RE.sub("", t)


def variant_sig(rec, key=None):
    """Stable signature tuple for a catalog row's identity."""
    return tuple(norm_code(rec.get(k)) if k == "product_code_norm"
                 else norm_text(rec.get(k))
                 for k in (key or CATALOG_KEY))


# --------------------------------------------------------------------------
# Havells wire codes
# --------------------------------------------------------------------------
# The code is self-describing, which makes it a free cross-check on the
# transcription: WSFF + D|F + N + <colour slot> + A|L|G + <cores><size>[pack].
#   D = the FR insulation family, F = the FR-LSH family
#   A = 90 m Home Shield, L = 180 m coil, G = 1000 m higher-size coil
# In the A/L series the size is a 3-char field with 'X' as the decimal point
# ('X50' = 0.5, '11X5' -> '1X5' = 1.5); in the G series it is a literal
# zero-padded 3-digit size ('010' = 10, '400' = 400).
_WIRE_RE = re.compile(
    r"^WSFF([DF])N" + re.escape(COLOUR_SLOT) + r"([ALG])(\d[0-9X]+)$")

_COIL_M = {"A": 90.0, "L": 180.0, "G": 1000.0}


def parse_wire_code(code):
    """'WSFFDN#L12X57' -> {'wire_family','coil_length_m','size_mm2'}.

    Returns None when the code is not a Havells wire code, so the caller
    reports it instead of guessing.

    The family needs BOTH halves: WSFFDN is FR *and* Home Shield, separated
    only by the coil letter. Reading the prefix alone labels the entire 90 m
    Home Shield table as plain FR.
    """
    m = _WIRE_RE.match(norm_code(code))
    if not m:
        return None
    fam_char, coil_char, body = m.groups()
    if fam_char == "F":
        family = "FR_LSH"
    else:
        family = "HTR_FR_HOME_SHIELD" if coil_char == "A" else "FR"

    if coil_char == "G":
        # <cores><3-digit size>, e.g. '1400' -> 1 core, 400 sq.mm
        if len(body) < 2:
            return None
        try:
            size = float(body[1:])
        except ValueError:
            return None
    else:
        # <cores><3-char size with X as the point><trailing pack digit>
        if len(body) < 4:
            return None
        try:
            size = float(body[1:4].replace("X", "."))
        except ValueError:
            return None
    return {"wire_family": family,
            "coil_length_m": _COIL_M[coil_char],
            "size_mm2": snap_size(size)}


def resolve_colour_code(code, letter):
    """Mint the orderable SKU from a slotted basic code: (…,'R') -> WSFFDNR….

    This is what makes "one row per basic code" a record rather than a loss:
    the seven colours are the same price, so they are one row, and the literal
    a purchase order needs is derived here at quote time.
    """
    letter = norm_text(letter)
    if letter not in COLOUR_CODES:
        return None
    c = norm_code(code)
    return c.replace(COLOUR_SLOT, letter) if COLOUR_SLOT in c else None


# --------------------------------------------------------------------------
# Precision conduit codes
# --------------------------------------------------------------------------
_PRCS_RE = re.compile(r"^PRCS(\d{2})(L|M|H)(NI)?$")
_PRCS_SPL_RE = re.compile(r"^PRCS(\d{2})SPL(NI)?$")
_PFRL_RE = re.compile(r"^PFRL(\d{2})(MS|HS)(NI)?$")
_PRCB_RE = re.compile(r"^PRCB(\d{2})([1-4])(A|S)?(D)?L$")
_PRR_RE = re.compile(r"^PRR(\d{2})(\d{2})$")
_PLAIN_RE = re.compile(r"^(PCR|PRBN|PRBL|PRBS|PRSS|PPSC|PRUC|PRLB)"
                       r"(\d{2})([A-Z]*)$")

_PRCS_GRADE = {"L": "LMS", "M": "MMS", "H": "HMS"}
_PFRL_GRADE = {"MS": "MMS", "HS": "HMS"}
# The printed range headings on folio 05, keyed by the code's style letter and
# way count. TERMINAL exists only in the deep range.
_BOX_STYLE = {(1, None): "TERMINAL", (2, "A"): "ANGLE", (2, "S"): "THROUGH",
              (3, None): "TEE", (4, None): "INTERSECTION"}
_PLAIN_CLASS = {"PCR": "COUPLER", "PRBN": "BEND", "PRBL": "BEND",
                "PRBS": "SADDLE", "PRSS": "SADDLE", "PPSC": "SADDLE",
                "PRUC": "SADDLE", "PRLB": "LOOP_IN_BOX"}


def parse_conduit_code(code):
    """Decode a Precision catalogue number into its spec.

    Returns a dict (item_class, conduit_od_mm, grade, material, ...) or None
    for anything unrecognized -- the generator then REPORTS it rather than
    filing it under a guess, the same discipline gen_braco.py uses for an
    unknown prefix.

        PRCS 25M     -> CONDUIT, od 25, MMS, PVC, STANDARD
        PRCS 25MNI   -> the same pipe as the NORTH_INDIA bundle
        PFRL 25HS    -> CONDUIT, od 25, HMS, PVC_FRLS
        PRCS 19SPL   -> CONDUIT, od 19, grade NA, SPECIAL_SIZE
        PRCB 252AL   -> JUNCTION_BOX, od 25, 2 ways, ANGLE, STANDARD
        PRCB 252SDL  -> JUNCTION_BOX, od 25, 2 ways, THROUGH, DEEP
        PRR 5040     -> REDUCER, od 50 -> od2 40
        PRBS 25      -> SADDLE, od 25
    """
    c = norm_code(code)
    base = {"item_class": None, "conduit_od_mm": None, "conduit_od2_mm": None,
            "conduit_grade": "NA", "conduit_material": "PVC",
            "wall_thickness_mm": None, "ways": None, "box_style": "NA",
            "box_depth": "NA", "pack_region": "STANDARD", "variant_tag": ""}

    m = _PRCS_RE.match(c)
    if m:
        od, grade, ni = m.groups()
        base.update(item_class="CONDUIT", conduit_od_mm=int(od),
                    conduit_grade=_PRCS_GRADE[grade],
                    pack_region="NORTH_INDIA" if ni else "STANDARD")
        return base

    m = _PRCS_SPL_RE.match(c)
    if m:
        od, ni = m.groups()
        base.update(item_class="CONDUIT", conduit_od_mm=int(od),
                    conduit_grade="NA", variant_tag="SPECIAL_SIZE",
                    pack_region="NORTH_INDIA" if ni else "STANDARD")
        return base

    m = _PFRL_RE.match(c)
    if m:
        od, grade, ni = m.groups()
        base.update(item_class="CONDUIT", conduit_od_mm=int(od),
                    conduit_grade=_PFRL_GRADE[grade],
                    conduit_material="PVC_FRLS",
                    pack_region="NORTH_INDIA" if ni else "STANDARD")
        return base

    m = _PRCB_RE.match(c)
    if m:
        od, ways, style, deep = m.groups()
        ways = int(ways)
        st = _BOX_STYLE.get((ways, style))
        if st is None:
            return None
        base.update(item_class="JUNCTION_BOX", conduit_od_mm=int(od),
                    ways=ways, box_style=st,
                    box_depth="DEEP" if deep else "STANDARD")
        if deep:
            base["variant_tag"] = "DEEP_LID"
        return base

    m = _PRR_RE.match(c)
    if m:
        od, od2 = m.groups()
        base.update(item_class="REDUCER", conduit_od_mm=int(od),
                    conduit_od2_mm=int(od2))
        return base

    m = _PLAIN_RE.match(c)
    if m:
        pfx, od, tail = m.groups()
        base.update(item_class=_PLAIN_CLASS[pfx], conduit_od_mm=int(od))
        if pfx == "PPSC":
            base["conduit_material"] = "PP"
        if pfx == "PRBL":
            base["variant_tag"] = "LONG"
        if tail == "L" and pfx == "PCR":
            base["variant_tag"] = "LONG"
        return base

    return None


# --------------------------------------------------------------------------
# Legrand module sizes
# --------------------------------------------------------------------------
# The module count has NO column of its own -- it is printed inside the
# description, and the description WRAPS, so the token is routinely split
# across two extracted lines ("1 \nModule" occurs 29 times in the 2026
# excerpt). Always run this on the REASSEMBLED description.
_MODULE_RE = re.compile(r"(\d+)\s*(?:([/*])\s*(\d+))?\s*MODULES?"
                        r"\s*(?:\(?\s*(BIG)\s*\)?)?")

# Anchor prints the SAME range Legrand writes '1/2 Module' as '1 or 2 Module'
# (Roma, concealed GI boxes). Folded to the slash form before matching, because
# it means exactly that -- one box that serves either count. Left unfolded the
# range regex never fires and the plain branch takes the LAST number, recording
# a box that also fits a 1M plate as 2-module-only.
_OR_RANGE_RE = re.compile(r"(\d+)\s+OR\s+(\d+)(\s*MODULES?)")


def parse_module_size(text):
    """Pull the module size out of a modular description.

    Returns (label, lo, hi) or (None, None, None).

        '6A - Switch - 1 Way - 1 Module'      -> ('1M', 1, 1)
        'Metal Flush Box - 1/2 Module'        -> ('1-2M', 1, 2)
        'Metal Flush Box - 12/16 Module'      -> ('12-16M', 12, 16)
        '1 or 2 Module'                       -> ('1-2M', 1, 2)
        'Cover Plate - 2*4 Module'            -> ('2X4M', 8, 8)
        'Cover Plate - 16 Module (Big)'       -> ('16M_BIG', 16, 16)

    A '/' (or Anchor's 'or') is a RANGE (one box serves 1 or 2 modules); a '*'
    is a GRID (2 rows of 4 = 8 modules). Treating them alike puts a 12-module
    box where a 2x4 plate belongs.
    """
    m = _MODULE_RE.search(_OR_RANGE_RE.sub(r"\1/\2\3", norm_text(text)))
    if not m:
        return (None, None, None)
    a, sep, b, big = m.group(1), m.group(2), m.group(3), m.group(4)
    a = int(a)
    if sep == "*" and b:
        n = a * int(b)
        return (f"{a}X{b}M", n, n)
    if sep == "/" and b:
        return (f"{a}-{b}M", a, int(b))
    if big:
        return (f"{a}M_BIG", a, a)
    return (f"{a}M", a, a)


_RATING_A_RE = re.compile(r"(\d+(?:\.\d+)?)\s*A\b")
_RATING_W_RE = re.compile(r"(\d+)\s*WATTS?\b")
_WAYS_RE = re.compile(r"\b([12])\s*WAY\b")


def parse_electrical_spec(text):
    """Pull current rating, wattage, ways and pole config out of a description.

    Deliberately four small regexes rather than a general parser: everything
    else stays in `description` verbatim, where it can be read by a human.
    """
    t = norm_text(text)
    out = {"current_rating_a": None, "rating_w": None, "ways": None,
           "pole_config": "NA"}
    m = _RATING_A_RE.search(t)
    if m:
        out["current_rating_a"] = float(m.group(1))
    m = _RATING_W_RE.search(t)
    if m:
        out["rating_w"] = int(m.group(1))
    m = _WAYS_RE.search(t)
    if m:
        out["ways"] = int(m.group(1))
    if re.search(r"\bDP\b", t):
        out["pole_config"] = "DP"
    elif re.search(r"\bTP\b", t):
        out["pole_config"] = "TP"
    elif re.search(r"\bSP\b", t):
        out["pole_config"] = "SP"
    return out


_PACK_RE = re.compile(r"^(\d+)")


def parse_pack(text):
    """'1/20/200' -> (1, '1/20/200'); '40' -> (40, '40').

    Legrand's pack cell is a nested inner/outer/master string and its own
    footnote makes the BOLD element the mandatory order multiple, which is
    always the first. The printed string is kept verbatim alongside.
    """
    t = norm_text(text).replace(" ", "")
    if not t:
        return (None, None)
    m = _PACK_RE.match(t)
    return (int(m.group(1)) if m else None, t)


_FINISH_WORDS = [
    ("PEARL CHAMPAGNE", "PEARL_CHAMPAGNE"), ("SONIC SILVER", "SONIC_SILVER"),
    ("ICE GRAPHITE", "ICE_GRAPHITE"), ("CHARCOAL GREY", "CHARCOAL_GREY"),
    ("CLASSIC WHITE", "CLASSIC_WHITE"), ("WHITE GLASS", "WHITE_GLASS"),
    ("BLACK GLASS", "BLACK_GLASS"), ("PEARL CHAMPAIGNE", "PEARL_CHAMPAGNE"),
    ("DARK FADE", "DARK_FADE"), ("ICE WHITE", "ICE_WHITE"),
    ("ICE BLACK", "ICE_BLACK"), ("ICE SILK", "ICE_SILK"),
]


def classify_finish(text):
    """Map a Legrand banner or description tail onto a FINISHES value.

    The finish arrives from TWO places -- the section banner above a block of
    plates, and sometimes the description tail of a single row -- so both
    callers go through one function. Longest names are tested first so
    'ICE WHITE' never matches inside 'WHITE GLASS'.
    """
    t = norm_text(text)
    for needle, value in _FINISH_WORDS:
        if needle in t:
            return value
    return "NA"


# --------------------------------------------------------------------------
# Commercial arithmetic
# --------------------------------------------------------------------------
def rate_per_metre(rate, rate_uom, coil_length_m=None):
    """The derived per-metre figure, computed in exactly one place.

    This is the number the team's calculation sheet actually consumes -- today
    it is typed as a formula (`=8300/180`) in the sheet. Centralizing it means
    append_catalog, validate_payload and spot_check cannot disagree about it.

    Left UNROUNDED on purpose: 8300/180 must compare equal to the sheet's own
    arithmetic. The finders round for display, the book does not.
    """
    if rate is None or rate == "":
        return None
    r = float(rate)
    if rate_uom == "per_metre":
        return r
    if rate_uom == "per_coil":
        if not coil_length_m:
            return None
        return r / float(coil_length_m)
    return None


def apply_discount(rate, pct):
    """Net figure for a query-time discount. NEVER persisted -- see SCHEMA."""
    if rate is None or pct is None:
        return None
    return float(rate) * (1.0 - float(pct) / 100.0)


def snap_size(v):
    """Snap a conductor size onto the standard series when within rounding.

    Guards against a scanned '2,5' misread. Returns the value UNCHANGED when it
    is not close to a standard size -- this never invents a size, it only makes
    1.0 and 1 one thing.
    """
    if v is None:
        return None
    for s in STD_SIZES:
        if abs(float(v) - s) < 1e-9:
            return s
    return v


# The single-core sizes Havells tabulates, small coils then higher sizes.
STD_SIZES = [0.5, 0.75, 1.0, 1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95,
             120, 150, 185, 240, 300, 400]


def snap_od(v):
    """Canonicalize a conduit OD onto the printed series, or return unchanged."""
    if v is None:
        return None
    for o in OD_SERIES:
        if abs(float(v) - o) < 1e-9:
            return o
    return v


def synth_code(family, *bits):
    """Build an identity for a part the supplier printed with NO part number.

    Every part in the three lists loaded so far IS printed with a code, so this
    is a guard for the next list rather than something in use. The '~' prefix
    marks the identity as ours so it can never be mistaken for something to
    quote at a supplier.
    """
    parts = [norm_text(family)] + [norm_text(b) for b in bits
                                   if b not in (None, "")]
    body = "-".join(p.replace(" ", "").lstrip("~") for p in parts if p)
    return "~" + body


def is_synthetic(code):
    return str(code or "").startswith("~")


# --------------------------------------------------------------------------
# openpyxl helpers
# --------------------------------------------------------------------------
def ensure_sheet(path, sheet):
    """Create `sheet` with its SCHEMA header row if the master predates it.

    Additive only: an existing sheet is left completely alone, headers and all.
    This is how a schema addition reaches a live price book without a rebuild.
    Returns True if it had to create the sheet.
    """
    wb = openpyxl.load_workbook(path)
    if sheet in wb.sheetnames:
        return False
    ws = wb.create_sheet(sheet)
    ws.append(SCHEMA[sheet])
    ws.freeze_panes = "A2"
    wb.save(path)
    return True


def read_sheet(path, sheet):
    """Return list[dict] of rows in `sheet`, keyed by header names."""
    wb = openpyxl.load_workbook(path, data_only=True)
    if sheet not in wb.sheetnames:
        return []
    ws = wb[sheet]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h) if h is not None else "" for h in rows[0]]
    out = []
    for r in rows[1:]:
        if all(v is None for v in r):
            continue
        out.append({headers[i]: r[i] for i in range(len(headers))})
    return out


def append_rows(path, sheet, records):
    """Append list[dict] to `sheet`, aligning to that sheet's header order."""
    wb = openpyxl.load_workbook(path)
    ws = wb[sheet]
    cols = SCHEMA[sheet]
    for rec in records:
        ws.append([rec.get(c, None) for c in cols])
    wb.save(path)
    return len(records)


def next_seq(existing_ids, prefix):
    """Next zero-padded sequence id like HAV-00001 given existing ids."""
    mx = 0
    for i in existing_ids:
        if i and str(i).startswith(prefix + "-"):
            try:
                mx = max(mx, int(str(i).split("-")[-1]))
            except ValueError:
                pass
    return f"{prefix}-{mx + 1:05d}"


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------
def _selftest():
    checks, failed = 0, []

    def eq(got, want, label):
        nonlocal checks
        checks += 1
        if got != want:
            failed.append(f"{label}: got {got!r}, want {want!r}")

    def ok(cond, label):
        nonlocal checks
        checks += 1
        if not cond:
            failed.append(label)

    # --- norm_code: the Havells colour slot, printed two ways ------------
    # 26 codes in the PDF use U+2026, 6 use three ASCII dots. Same wire.
    eq(norm_code("WSFFDN…L11X57"), "WSFFDN#L11X57", "slot ellipsis")
    eq(norm_code("WSFFDN...L11X57"), "WSFFDN#L11X57", "slot three dots")
    ok(norm_code("WSFFDN…L11X57") == norm_code("WSFFDN...L11X57"),
       "the two printings of the colour slot must fold to one identity")
    eq(norm_code("WSFFFN…L12X57"), "WSFFFN#L12X57", "slot FR-LSH")
    ok(norm_code("WSFFDN…L12X57") != norm_code("WSFFFN…L12X57"),
       "FR and FR-LSH 2.5 sq.mm must stay different parts")

    # --- norm_code: the Legrand space and its one source typo -----------
    eq(norm_code("6792 00"), "679200", "legrand spaced")
    eq(norm_code("679598"), "679598", "legrand unspaced typo p6")
    ok(norm_code("6795 98") == norm_code("679598"),
       "the unspaced 679598 typo must resolve to the same part")
    eq(norm_code("6890 07"), "689007", "legrand box code")

    # --- norm_text: the backtick rupee glyph ----------------------------
    eq(norm_text("` 1350.00"), "1350.00", "backtick rupee stripped")
    eq(norm_text("`13260.00"), "13260.00", "backtick no space")

    # --- norm_num idempotency (a real bug in the cable system) ----------
    eq(norm_num(4), "4", "num int")
    eq(norm_num(4.0), "4", "num float")
    eq(norm_num("4"), "4", "num str")
    eq(norm_num(2.5), "2.5", "num decimal")
    ok(norm_num(25) == norm_num(25.0), "25 and 25.0 are one OD")

    # --- Havells wire codes, all four tables ----------------------------
    # The family needs the prefix AND the coil letter: WSFFDN is FR *and*
    # Home Shield.
    eq(parse_wire_code("WSFFDN…A1X507"),
       {"wire_family": "HTR_FR_HOME_SHIELD", "coil_length_m": 90.0,
        "size_mm2": 0.5}, "wire HTR 0.5 / 90 m")
    eq(parse_wire_code("WSFFDN…A12X57"),
       {"wire_family": "HTR_FR_HOME_SHIELD", "coil_length_m": 90.0,
        "size_mm2": 2.5}, "wire HTR 2.5 / 90 m")
    eq(parse_wire_code("WSFFDN...L1X757"),
       {"wire_family": "FR", "coil_length_m": 180.0, "size_mm2": 0.75},
       "wire FR 0.75 / 180 m")
    eq(parse_wire_code("WSFFDN...L11X57"),
       {"wire_family": "FR", "coil_length_m": 180.0, "size_mm2": 1.5},
       "wire FR 1.5 / 180 m")
    eq(parse_wire_code("WSFFDN...L12X57"),
       {"wire_family": "FR", "coil_length_m": 180.0, "size_mm2": 2.5},
       "wire FR 2.5 / 180 m")
    eq(parse_wire_code("WSFFDN...L14X07"),
       {"wire_family": "FR", "coil_length_m": 180.0, "size_mm2": 4},
       "wire FR 4.0 / 180 m -- the split-row trap")
    eq(parse_wire_code("WSFFFN…L12X57"),
       {"wire_family": "FR_LSH", "coil_length_m": 180.0, "size_mm2": 2.5},
       "wire FR-LSH 2.5 / 180 m")
    eq(parse_wire_code("WSFFDN…G1010"),
       {"wire_family": "FR", "coil_length_m": 1000.0, "size_mm2": 10},
       "wire FR 10 / 1000 m")
    eq(parse_wire_code("WSFFDN…G1095"),
       {"wire_family": "FR", "coil_length_m": 1000.0, "size_mm2": 95},
       "wire FR 95 / 1000 m")
    eq(parse_wire_code("WSFFDN…G1400"),
       {"wire_family": "FR", "coil_length_m": 1000.0, "size_mm2": 400},
       "wire FR 400 / 1000 m")
    eq(parse_wire_code("PRCS 25L"), None, "wire parser rejects a conduit code")
    eq(parse_wire_code("6792 00"), None, "wire parser rejects a Legrand code")

    # --- the colour slot resolves to an orderable literal ---------------
    eq(resolve_colour_code("WSFFDN…L12X57", "R"), "WSFFDNRL12X57",
       "colour resolved red")
    eq(resolve_colour_code("WSFFDN...L12X57", "K"), "WSFFDNKL12X57",
       "colour resolved black from the dotted printing")
    eq(resolve_colour_code("WSFFDN…L12X57", "Z"), None,
       "colour rejects a letter Havells does not print")

    # --- Precision pipes ------------------------------------------------
    c = parse_conduit_code("PRCS 25L")
    eq((c["item_class"], c["conduit_od_mm"], c["conduit_grade"],
        c["conduit_material"], c["pack_region"]),
       ("CONDUIT", 25, "LMS", "PVC", "STANDARD"), "PRCS 25L")
    c = parse_conduit_code("PRCS 25M")
    eq((c["conduit_od_mm"], c["conduit_grade"]), (25, "MMS"), "PRCS 25M")
    c = parse_conduit_code("PRCS 25H")
    eq((c["conduit_od_mm"], c["conduit_grade"]), (25, "HMS"), "PRCS 25H")
    c = parse_conduit_code("PRCS 25LNI")
    eq(c["pack_region"], "NORTH_INDIA", "PRCS 25LNI is the north india twin")
    c = parse_conduit_code("PRCS 63L")
    eq(c["conduit_od_mm"], 63, "PRCS 63L largest pipe")
    # FRLS is a MATERIAL, MMS is a GRADE -- orthogonal, never folded.
    c = parse_conduit_code("PFRL 25MS")
    eq((c["conduit_od_mm"], c["conduit_grade"], c["conduit_material"]),
       (25, "MMS", "PVC_FRLS"), "PFRL 25MS")
    c = parse_conduit_code("PFRL 20HS")
    eq((c["conduit_grade"], c["conduit_material"]), ("HMS", "PVC_FRLS"),
       "PFRL 20HS")
    c = parse_conduit_code("PRCS19SPL")
    eq((c["conduit_od_mm"], c["conduit_grade"], c["variant_tag"]),
       (19, "NA", "SPECIAL_SIZE"), "PRCS19SPL is a special size, not a grade")

    # --- Precision circular boxes: ways alone never identifies one ------
    c = parse_conduit_code("PRCB 252AL")
    eq((c["item_class"], c["conduit_od_mm"], c["ways"], c["box_style"],
        c["box_depth"]),
       ("JUNCTION_BOX", 25, 2, "ANGLE", "STANDARD"), "PRCB 252AL angle 2 way")
    c = parse_conduit_code("PRCB 252SL")
    eq((c["ways"], c["box_style"]), (2, "THROUGH"), "PRCB 252SL through 2 way")
    ok(parse_conduit_code("PRCB 252AL")["box_style"]
       != parse_conduit_code("PRCB 252SL")["box_style"],
       "angle and through are both 2 way but different products")
    c = parse_conduit_code("PRCB 253L")
    eq((c["ways"], c["box_style"]), (3, "TEE"), "PRCB 253L tee 3 way")
    c = parse_conduit_code("PRCB 254L")
    eq((c["ways"], c["box_style"]), (4, "INTERSECTION"),
       "PRCB 254L intersection 4 way -- the SOP's one-per-point box")
    c = parse_conduit_code("PRCB 251DL")
    eq((c["ways"], c["box_style"], c["box_depth"]),
       (1, "TERMINAL", "DEEP"), "PRCB 251DL deep terminal 1 way")
    c = parse_conduit_code("PRCB 252ADL")
    eq((c["ways"], c["box_style"], c["box_depth"]),
       (2, "ANGLE", "DEEP"), "PRCB 252ADL deep angle")
    c = parse_conduit_code("PRCB 252SDL")
    eq((c["box_style"], c["box_depth"]), ("THROUGH", "DEEP"),
       "PRCB 252SDL deep through")
    c = parse_conduit_code("PRCB 254DL")
    eq((c["ways"], c["box_depth"]), (4, "DEEP"), "PRCB 254DL deep 4 way")

    # --- Precision fittings ---------------------------------------------
    c = parse_conduit_code("PRR 5040")
    eq((c["item_class"], c["conduit_od_mm"], c["conduit_od2_mm"]),
       ("REDUCER", 50, 40), "PRR 5040 reduces 50 to 40")
    c = parse_conduit_code("PCR 25")
    eq((c["item_class"], c["conduit_od_mm"]), ("COUPLER", 25), "PCR 25")
    c = parse_conduit_code("PRBN 25")
    eq(c["item_class"], "BEND", "PRBN 25 slip bend")
    c = parse_conduit_code("PRBL 25")
    eq((c["item_class"], c["variant_tag"]), ("BEND", "LONG"),
       "PRBL 25 slip long bend")
    c = parse_conduit_code("PRBS 25")
    eq((c["item_class"], c["conduit_od_mm"]), ("SADDLE", 25),
       "PRBS 25 space bar saddle -- the SOP's one-per-metre item")
    c = parse_conduit_code("PPSC25SL")
    eq((c["item_class"], c["conduit_material"]), ("SADDLE", "PP"),
       "PPSC is polypropylene, not PVC")
    c = parse_conduit_code("PRLB 20E")
    eq(c["item_class"], "LOOP_IN_BOX", "PRLB 20E loop in box")
    eq(parse_conduit_code("WSFFDN…L12X57"), None,
       "conduit parser rejects a wire code")
    eq(parse_conduit_code("PRCB 255L"), None,
       "conduit parser refuses an impossible 5-way box rather than guessing")

    # --- Legrand module sizes, including the wrapped and range forms ----
    eq(parse_module_size("6A - Switch - 1 Way - 1 Module"), ("1M", 1, 1),
       "module plain 1M")
    eq(parse_module_size("6A - Socket - with Shutter - 2 Module"),
       ("2M", 2, 2), "module 2M")
    eq(parse_module_size("Cover Plate - 3 Module - Classic White"),
       ("3M", 3, 3), "module 3M")
    # The description wraps, so the token arrives split across two lines.
    eq(parse_module_size("6A - Switch - 1 Way - 1 \nModule"), ("1M", 1, 1),
       "module split across a wrapped line")
    eq(parse_module_size("Metal Flush Box - 1/2 Module"), ("1-2M", 1, 2),
       "module range 1/2")
    eq(parse_module_size("Metal Flush Box - 12/16 Module"),
       ("12-16M", 12, 16), "module range 12/16")
    eq(parse_module_size("Metal Surface Box - 18/24 Module"),
       ("18-24M", 18, 24), "module range 18/24")
    # Anchor writes the same range with the word 'or'. Unfolded, the range
    # branch never fires and the plain branch takes the LAST number -- a box
    # that also fits a 1M plate would be recorded as 2-module-only.
    eq(parse_module_size("1 or 2 Module"), ("1-2M", 1, 2),
       "module range written 'or' means the same as '/'")
    eq(parse_module_size("8 or 9 Module Horizontal"), ("8-9M", 8, 9),
       "module range 'or' keeps the LOW end, not just the high one")
    ok("8-9M" in MODULE_SIZES, "Anchor's 8/9 module box has a size token")
    # 'or' outside a module phrase must not be eaten.
    eq(parse_module_size("3 Module"), ("3M", 3, 3),
       "a plain count still reads plain after the 'or' fold")
    # A '*' is a GRID (2 rows of 4 = 8), a '/' is a RANGE. Never alike.
    eq(parse_module_size("Cover Plate - 2*4 Module"), ("2X4M", 8, 8),
       "module grid 2*4 is eight modules")
    eq(parse_module_size("Cover Plate - 16 Module (Big)"),
       ("16M_BIG", 16, 16), "module 16 big")
    eq(parse_module_size("Cover Plate - 16 Module"), ("16M", 16, 16),
       "module 16 plain -- distinct from 16 Big")
    ok(parse_module_size("Cover Plate - 16 Module (Big)")[0]
       != parse_module_size("Cover Plate - 16 Module")[0],
       "16 Module and 16 Module Big are different plates")
    eq(parse_module_size("Lamp for Switches - 230V AC"),
       (None, None, None), "no module printed is a legal answer")

    # --- Legrand electrical spec -----------------------------------------
    s = parse_electrical_spec("6A - Switch - 1 Way - 1 Module")
    eq((s["current_rating_a"], s["ways"]), (6.0, 1), "spec 6A 1 way")
    s = parse_electrical_spec("6A - Switch - 2 Way - 1 Module")
    eq(s["ways"], 2, "spec 2 way")
    s = parse_electrical_spec("20A - Switch - DP - 1 Way - 2 Module")
    eq((s["current_rating_a"], s["pole_config"]), (20.0, "DP"),
       "spec 20A DP")
    s = parse_electrical_spec("Fan Regulator - 100 Watts - 2 Module")
    eq(s["rating_w"], 100, "spec 100 watt fan regulator")
    s = parse_electrical_spec("6/16A - Socket - with Shutter - 2 Module")
    eq(s["current_rating_a"], 16.0, "spec 6/16A socket takes the rating")

    # --- pack strings ----------------------------------------------------
    eq(parse_pack("1/20/200"), (1, "1/20/200"), "pack nested")
    eq(parse_pack("20/200"), (20, "20/200"), "pack two level")
    eq(parse_pack("40"), (40, "40"), "pack single")
    eq(parse_pack(""), (None, None), "pack blank")

    # --- finishes: longest name first ------------------------------------
    eq(classify_finish("Ice White Cover Plates with Support Frame"),
       "ICE_WHITE", "finish ice white")
    eq(classify_finish("White Glass Cover Plates"), "WHITE_GLASS",
       "finish white glass must not match ICE WHITE")
    eq(classify_finish("Charcoal Grey Mechanism"), "CHARCOAL_GREY",
       "finish charcoal grey")
    eq(classify_finish("Pearl Champagne"), "PEARL_CHAMPAGNE",
       "finish pearl champagne")
    eq(classify_finish("Myrius Mounting Boxes"), "NA",
       "no finish stated is NA, not a guess")

    # --- the derived per-metre rate, against the team's own formulas -----
    # The calculation sheet writes these by hand as `=8300/180` etc.
    eq(rate_per_metre(8300.0, "per_coil", 180.0), 8300.0 / 180.0,
       "per metre from the 180 m coil")
    eq(rate_per_metre(20300.0, "per_coil", 180.0), 20300.0 / 180.0,
       "per metre FR 4.0")
    eq(rate_per_metre(13695.0, "per_coil", 180.0), 13695.0 / 180.0,
       "per metre FR-LSH 2.5 -- the sheet's hardcoded 76.0833")
    eq(round(rate_per_metre(13695.0, "per_coil", 180.0), 4), 76.0833,
       "FR-LSH 2.5 rounds to the sheet's own figure")
    eq(rate_per_metre(1350.0, "per_coil", 90.0), 15.0,
       "per metre from the 90 m coil")
    eq(rate_per_metre(32.75, "per_metre"), 32.75,
       "a per-metre conduit rate is already per metre")
    eq(rate_per_metre(40.75, "per_piece"), None,
       "a per-piece fitting has no per-metre rate")
    eq(rate_per_metre(8300.0, "per_coil", None), None,
       "a coil with no length cannot be divided")
    eq(rate_per_metre(None, "per_metre"), None, "a blank rate stays blank")

    # --- query-time discount, never stored -------------------------------
    # Rounded on comparison: 100*(1-0.45) is 55.00000000000001 in binary
    # floating point. The function keeps full precision on purpose; only the
    # display rounds.
    eq(round(apply_discount(100.0, 45.0), 6), 55.0, "discount 45pct")
    eq(round(apply_discount(1759.0, 45.0), 2), 967.45, "discount on a real rate")
    eq(apply_discount(None, 45.0), None, "discount of a blank rate")

    # --- snapping never invents ------------------------------------------
    eq(snap_size(2.5), 2.5, "snap 2.5")
    eq(snap_size(4.0), 4, "snap 4.0 to 4")
    eq(snap_size(3.3), 3.3, "snap leaves an unknown size alone")
    eq(snap_od(25.0), 25, "snap od 25")
    eq(snap_od(22.0), 22.0, "snap od leaves an unknown od alone")

    # --- synthetic identities --------------------------------------------
    eq(synth_code("MS CONDUIT", 25), "~MSCONDUIT-25", "synth code")
    ok(is_synthetic("~MSCONDUIT-25"), "synth codes are recognizable")
    ok(not is_synthetic("PRCS 25L"), "a printed code is not synthetic")

    # --- taxonomy sanity: the FIVE shapes must partition exactly ---------
    _shapes = {"WIRE": WIRE_SHAPED, "CABLE": CABLE_SHAPED,
               "CONDUIT": CONDUIT_SHAPED, "RECT": RECT_SHAPED,
               "MODULAR": MODULAR_SHAPED}
    _names = sorted(_shapes)
    for _i, _a in enumerate(_names):
        for _b in _names[_i + 1:]:
            ok(not (_shapes[_a] & _shapes[_b]),
               f"{_a} and {_b} shapes disjoint")
    # Covering AND not over-covering. MODULAR_SHAPED is no longer the
    # remainder, so a class added without a shape now fails here loudly
    # instead of being silently validated as a Legrand module.
    eq(WIRE_SHAPED | CABLE_SHAPED | CONDUIT_SHAPED | RECT_SHAPED
       | MODULAR_SHAPED, ITEM_CLASSES,
       "the five shapes must cover every item class, and nothing else")
    ok(MODULE_REQUIRED <= MODULAR_SHAPED,
       "only a modular class can require a module size")
    ok(LENGTH_PRICED <= (WIRE_SHAPED | CABLE_SHAPED | CONDUIT_SHAPED
                         | RECT_SHAPED),
       "a modular accessory is never sold by the metre")
    ok("CONDUIT" in LENGTH_PRICED and "JUNCTION_BOX" not in LENGTH_PRICED,
       "the pipe is priced per metre, its boxes per piece")
    # Metal conduit came INTO scope on 2026-07-30 when the full Precision book
    # turned up prices for it (folio 13). The old assertion said the opposite;
    # this one pins the reversal so it cannot drift back by accident.
    ok("MS" in CONDUIT_MATERIALS and "GI" in CONDUIT_MATERIALS,
       "metal conduit is in scope -- Precision folio 13 prices it")
    ok("QUOTED_NO_LIST" not in PRICE_BASIS,
       "there is no basis for a figure no document backs")
    # Havells' terms page states its list prices INCLUDE GST. Losing that
    # distinction is the most expensive available mistake in this category.
    ok("LIST_INCL_GST" in PRICE_BASIS,
       "a list price can include tax -- Havells' terms page says its does")
    ok(RATE_MIN <= 0.25,
       "the rate floor must admit a Rs 0.25 cable tie")
    ok(OD_MIN <= 7.0, "the OD floor must admit a 7 mm PG gland")
    ok("cores" in SCHEMA["catalog"] and "pairs" in SCHEMA["catalog"],
       "multicore and telecom cable need a count to be identified by")
    ok(SCHEMA["catalog"].index("cores") > SCHEMA["catalog"].index("notes"),
       "columns added later must sit AFTER the original ones -- append_rows "
       "writes positionally against a header row built from the old SCHEMA")
    # The 400 sq.mm coil is Rs 13,159,990 -- termlib's ceiling would refuse it.
    ok(RATE_MAX > 13_159_990.0,
       "the rate ceiling must admit the 400 sq.mm 1000 m coil")

    # --- schema integrity -------------------------------------------------
    for sheet, cols in SCHEMA.items():
        ok(len(cols) == len(set(cols)), f"{sheet} has no duplicate columns")
    ok(all(k in SCHEMA["catalog"] for k in CATALOG_KEY),
       "every identity column exists in the catalog")
    ok("item_class" not in CATALOG_KEY,
       "item_class stays out of the identity -- our taxonomy must not be able "
       "to mint a second live row for one printed code")
    ok("price_basis" in SCHEMA["catalog"] and "ex_gst" not in SCHEMA["catalog"],
       "a three-valued basis replaces the ex_gst boolean")
    ok("date_basis" in SCHEMA["catalog"],
       "two of three lists print no date, so the basis must travel with it")

    print(f"pwlib self-test: {checks - len(failed)}/{checks} passed")
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_selftest())
