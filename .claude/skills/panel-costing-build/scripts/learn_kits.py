"""Learn the kit library from the team's existing costing workbooks.

Reads the reference costing sheets, walks every feeder block, and derives -- per
(archetype, device, role) -- one ordered master kit with an include-rule on each
row. Writes JSON payloads for review, plus a markdown report.

    python learn_kits.py "<abs>/Documents/Darshna Shah" "<abs>/panels/_kits"

Why an ordered master list with include-flags, rather than one kit per observed
block: a topological sort over every observed row ordering found ZERO cycles
within a panel archetype, so a single canonical order exists and every real
block is a subsequence of it. That is already how the team works -- BOQ-3's 800A
block numbers its rows 1,2,3,8,9,10, skipping 4-7, which is what deleting rows
from a master template looks like.

Two things this deliberately does NOT do:
  - It does not blend RAYZON in. That workbook is a different estimator
    (JP_COSTING, not DS_COSTING) and scores 60% against the rest; it is 5,249
    rows and would swamp the library. It gets its own archetype, later.
  - It does not de-duplicate ALL PANEL REFERENCE against SLD-2 by guessing.
    Their PCC/APFC tabs are byte-identical copies, so only ALLREF's MCC and PDB
    tabs are listed as sources below. Counting them twice would fake a consensus.

LT PANELS corpus (added 2026-07-16, Documents/Darshna Shah/LT PANELS/):
  - Non-DS estimators (DC-, SP_, the design team's 'AS PER DESIGN TEAM') get
    their OWN archetypes ('...-DC', '...-SP', 'IMCC-DT') -- the RAYZON rule.
    DS workbooks (Colourtex, Yash) join the existing DS archetypes.
  - IMCC-F: only FINAL IMCC-MCCB-1 (feeds TOTAL), IMCC-ACB (2) (the ACB-incomer
    variant, kept for the ACB drawout kit) and REFF (9 complete stacked panel
    BOMs -- the design team's own kit source) are learned. IMCC-MCCB-1,
    IMCC-MCCB, IMCC-MCCB (2), IMCC-ACB and BOQ are earlier iterations of the
    same panel; counting them would fake a consensus.
  - PLUG-SOCKET: the 'L&K' tab holds TWO panels stacked in one tab with no
    header between them and is excluded; COMP-SHEET is a 3-vendor price
    comparison, not a costing. BUFURCATION is empty.
  - Colourtex 'Sheet1' is a scratch stub; every GA-*/TOTAL/BIFURCATION/COMMENTS
    tab is layout/commercial, not a BOM.
  - FINAL IMCC-MCCB-1 carries three hand-added rows without SR numbers between
    its 5.5KW DOL and 15KW S/D blocks (ILLUMINATED PUSH BUTTON x2, FUSE TB) --
    they parse as headerless blocks and are skipped-and-reported, not learned.
"""
import collections
import json
import os
import re
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import costinglib as CL  # noqa: E402

# --------------------------------------------------------------------------
# Sources.  tab -> archetype.  ALLREF contributes only MCC and PDB (see docstring).
# --------------------------------------------------------------------------
SOURCES = [
    ("BOQ1", "REFERENCE WITH BOQ - 1/REFERENCE WITH BOQ - 1/COSTING/"
             "DS-COSTING_DISTRIBUTION PANEL_DHIPL-VASAI SITE IT PANEL._R0_15.05.2026.xlsx",
     {"COMMON-1": "distribution-plain", "COMMON-2": "distribution-plain"}),
    ("BOQ3", "REFERENCE WITH BOQ - 3/COSTING/"
             "DS_COSTING-SCHNEIDER_LT PANELS_SHESH ENVIRO_R0_30.04.2026.xlsx",
     {"PCC PANEL": "PCC-metered", "APFC PANEL": "APFC", "MLDB": "distribution-plain"}),
    ("SLD1", "REFERENCE WITH SLD - 1/COSTING/"
             "DS_COSTING_LT PANEL_VGROWN TECH PVT LTD_R0_18.05.2026.xlsx",
     {"MAIN": "sub-panel", "SUB-1": "sub-panel", "SUB-2": "sub-panel",
      "MAIN UPSDB": "sub-panel"}),
    ("SLD2", "REFERENCE WITH SLD - 2/COSTING/"
             "DS_COSTING_LT PANELS_SACHIN INFRA_R1_15.04.2026.xlsx",
     {"PCC PANEL": "PCC-metered", "APFC PANEL": "APFC", "MLDB": "distribution-plain"}),
    ("SLD3", "REFERENCE WITH SLD - 3/COSTING/"
             "DS-COSTING_LT PANELS_AUTISM CARE CENTER_R0_15.12.2025.xlsx",
     {"MAIN LT PANEL": "sub-panel", "HOSTEL SUB LT PANEL": "sub-panel",
      "ADMIN SUB LT PANEL": "sub-panel", "UTILITY PANEL": "sub-panel"}),
    ("ALLREF", "ALL PANEL REFERENCE - SCHNEIDER_08.07.2026.xlsx",
     {"MCC": "MCC", "PDB": "PDB"}),
    ("BOQ2", "REFERENCE WITH BOQ - 2/REFERENCE WITH BOQ - 2/COSTING/"
             "FINAL COSTING_PLUG SOCKET PANEL_SEPPL-ADANI_R0_30.12.2021.xlsx",
     {"COSTING": "plug-socket"}),
    # ---- LT PANELS corpus (2026-07-16). See docstring for what is excluded
    # and why the non-DS estimators get their own archetypes. ----
    ("LTCHLR", "LT PANELS/CHILLER PDB/COSTING/"
               "DC-COSTING_CHILLER PDB PANEL_CTX LIFESCIENCES PVT.LTD_R1_23.06.2026.xlsx",
     {"PDB PANEL": "PDB-DC", "BOM": "PDB-DC"}),
    ("LTIMCC", "LT PANELS/IMCC PANEL-F/COSTING/"
               "AS PER DESIGN TEAM_COSTING_IMCC PANELS_ACUTAAS CHEMICAL_RF_03.03.2026.xlsx",
     {"FINAL IMCC-MCCB-1": "IMCC-DT", "IMCC-ACB (2)": "IMCC-DT",
      "REFF": "IMCC-DT"}),
    # Colourtex's LIGHTING and Yash's MLDB/MPDB are METERED boards (MFM, CT,
    # R/Y/B + ON/OFF/TRIP LEDs, timer-contactor feeders) -- a different build
    # from the plain MLDBs in BOQ-3/SLD-2. Folded into 'distribution-plain'
    # they put ~20 spurious REVIEW rows on every BOQ-1-style incomer, so they
    # get their own archetypes -- the same split the house itself makes
    # between PCC-metered and distribution-plain.
    ("LTCLRX", "LT PANELS/LT PANEL/COSTING/"
               "DS-COSTING_VIPAN V02-PCC & MCC PANELS_COLOURTEX_R1_26.03.2026.xlsx",
     {"PCC": "PCC-metered", "MCC-1": "MCC", "MCC-2": "MCC", "MCC-3": "MCC",
      "SCREW-MCC": "MCC", "LIGHTING": "lighting", "APFC": "APFC"}),
    ("LTYASH", "LT PANELS/LT PANELS/COSTING/"
               "DS-COSTING_LT PANEL_YASH CHEMICALS_R2_22.06.2026.xlsx",
     {"PCC": "PCC-metered", "MLDB": "distribution-metered",
      "MPDB": "distribution-metered", "IMCC": "IMCC"}),
    ("LTPDB", "LT PANELS/PDB/COSTING/"
              "SP_COSTING_SWINTOO MAVANI_R0_02.04.2026.xlsx",
     {"PDB PANEL": "PDB-SP"}),
    ("LTPLUG", "LT PANELS/PLUG-SOCKET/COSTING/"
               "DC_COSTING_PLUG-SOCKET PANEL_DHIPL_R0_01.07.26.xlsx",
     {"ELEC PANEL": "plug-socket-DC", "BOM-1": "plug-socket-DC",
      "BOM-2": "plug-socket-DC"}),
]

SECTIONS = {
    "INCOMER": "incomer",
    "OUTGOING": "outgoing",
    "OUTGOING FEEDER": "outgoing",
    "OUTGOING FEEDERS": "outgoing",
    # The design-team IMCC sheets (REFF) band by starter type instead of one
    # OUTGOING band. All of them are outgoing sections; without these, every
    # starter kit inherits the stale 'incomer' role from the INCOMER band and
    # the builder can never select it.
    "DOL STARTER": "outgoing",
    "STAR DELTA STARTER": "outgoing",
    "VFD STARTER": "outgoing",
    "POWER FEEDER": "outgoing",
    "IMCC MODULE ACCESS FEEDER": "outgoing",
    # A buscoupler section: its ACB block is distinguished from the incomer by
    # the BUSCOUPLER variant (block_variant), not by role.
    "BUSCOUPLER": "incomer",
}
# Learned as tail blocks (in scope -- the client never mentions any of it).
# 'MISC. ITEM' (singular) and 'GENERAL :' (spaced colon) are LT PANELS
# spellings of the same two blocks.
TAIL_BLOCKS = {"MISC. ITEMS", "MISC ITEMS", "GENERAL:-", "GENERAL",
               "MISC. ITEM", "MISC ITEM", "GENERAL :", "GENERAL:",
               # One per IMCC panel (SMPS, Ethernet switch, CAT-6): panel-level
               # kit the client never itemises -- same nature as MISC. ITEMS.
               "COMMON ACCESSORIES FOR IMCC"}
# Structural rows that end a block and carry no items of their own.
TAIL = {"TOTAL", "OTHER"}
# Sub-headers INSIDE a tail block. They must not close it -- 'GENERAL:-' is
# immediately followed by 'SHEET STEEL ENCLOSURE:', and treating that as a
# terminator drops every GENERAL row on the floor.
PASSTHROUGH = {"SHEET STEEL ENCLOSURE:", "SHEET STEEL ENCLOSURE"}


def find_header(ws):
    """Locate the header row BY LABEL, never by number.

    The discount table in rows 1-13 must not be mistaken for it, and the label
    spelling drifts between tabs -- so we require ITEM DESCRIPTION and
    DESCRIPTION to co-occur, which only the real header row does.
    """
    for r in range(1, 31):
        vals = [CL.norm_text(ws.cell(r, c).value) for c in range(1, 11)]
        if "ITEM DESCRIPTION" in vals and "DESCRIPTION" in vals:
            return r
    return None


def walk(ws, hrow):
    """Return the feeder blocks. Carries the section header down as `role`.

    Returns a list rather than yielding: a block is only complete once its rows
    have been read, so yielding it at its header row hands the caller an empty
    block.
    """
    blocks = []
    role = "outgoing"
    cur = None
    seen_general = False
    for r in range(hrow + 1, ws.max_row + 1):
        a = ws.cell(r, 1).value
        b = ws.cell(r, 2).value
        # The GENERAL block is terminated by a totals row that puts its label in
        # column J/K, NOT column B. Without this, everything below the total --
        # the scratch rows and rejected alternates the estimators leave lying
        # around (a stray MCCB, a SPREADER LINK, an ONLOAD CHANGEOVER SWITCH) --
        # gets hoovered into the GENERAL kit.
        tail_label = " ".join(CL.norm_text(ws.cell(r, c).value) for c in (10, 11))
        if re.search(r"\b(TOTAL|COSTING|MARGIN|OFFER)\b", tail_label):
            cur = None
            # GENERAL is the last block of a panel, so a totals row after it ends
            # the panel. Everything below is abandoned scratch -- BOQ-3's PCC tab
            # carries a whole STALE SECOND PANEL down there (a 3200A busbar and a
            # 25% margin), and its APFC tab a loose ILLUMINATED PUSH BUTTON. Read
            # past the end and both get learned as if they were real.
            if seen_general:
                break
            continue
        if not isinstance(b, str) or not b.strip():
            continue
        bn = CL.norm_text(b)
        is_item = isinstance(a, (int, float))
        if not is_item:
            # REFF stacks 9 complete panel BOMs in one tab, each restarting
            # with its own header row. Reset at each one rather than filing it
            # as an unrecognised block header.
            if bn == "ITEM DESCRIPTION":
                cur = None
                continue
            if bn in SECTIONS:
                role = SECTIONS[bn]
                cur = None
                continue
            if bn in PASSTHROUGH:
                continue
            if bn in TAIL_BLOCKS:
                # MISC. ITEMS and GENERAL are in scope -- they are a large part
                # of every sheet and the client never mentions any of them.
                # Fold the spelling variants ('MISC. ITEM', 'GENERAL :') to the
                # house canonical form, so one archetype's tabs pool into ONE
                # tail group and the builder finds it under the name it emits.
                if "GENERAL" in bn:
                    seen_general = True
                    bn = "GENERAL:-"
                elif bn.startswith("MISC"):
                    bn = "MISC. ITEMS"
                cur = {"header": bn, "role": "tail", "feeder_qty": 1, "rows": []}
                blocks.append(cur)
                continue
            if bn in TAIL:
                cur = None
                continue
            # Not every sheet writes an 'INCOMER' / 'OUTGOING FEEDERS' section
            # band. BOQ-2 has none -- it tags the block in column A instead
            # ('I/C', 'O1-O4'). Without this its incomer is filed as an outgoing
            # and its kit lands in the wrong bucket.
            tag = CL.norm_text(a)
            if tag in ("I/C", "IC", "INCOMER"):
                role = "incomer"
            elif tag in ("O/G", "OG") or (tag.startswith("O")
                                          and any(c.isdigit() for c in tag)):
                role = "outgoing"

            cur = {
                "header": bn,
                # Column C on a block header is the feeder's purpose, and it is
                # where 'DG RATING UP TO 1000KVA' lives -- the ONLY marker that a
                # block is a DG incomer. Without it the DG and mains incomers
                # merge, and every mains incomer inherits the DG's AMF relay.
                "subtitle": CL.norm_text(ws.cell(r, 3).value),
                "role": role,
                "feeder_qty": ws.cell(r, 6).value,
                "rows": [],
            }
            blocks.append(cur)
        elif cur is not None:
            cur["rows"].append({
                # canon_item, not norm_text: 'AUXILARY CONTACT' and 'AUXILIARY
                # CONTACT' are the same part and must not become two kit rows.
                "item": CL.canon_item(b),
                "desc": ws.cell(r, 3).value,
                "make": ws.cell(r, 4).value,
                "qty": ws.cell(r, 6).value,
                "unit": ws.cell(r, 8).value,
            })
    return blocks


# Items whose DESCRIPTION is a function of the feeder rating, not a constant.
# Taking the mode over these is how you end up putting 6 SQMM wire on a 63A
# feeder that needs 16 -- so they are learned into a sizing table instead and
# their template carries a placeholder.
RATING_SIZED = {
    "POWER WIRE": "power_wire_sqmm",
    "POWER TERMINAL": "power_terminal_sqmm",
}
_SQMM_RE = re.compile(r"(\d+(?:\.\d+)?)\s*SQ\.?\s*MM")


# Only these devices' breaking capacity tracks the PANEL's fault level. An MCB
# -- including every CONTROL MCB -- is a 10 kA device by construction, and an
# RCCB has no kA at all. Templating their kA into {ka} makes the generator emit
# '63A, FP, 25 KA, C CURVE' on a feeder the team actually specs as
# '63A, FP, 10 kA' -- a wrong breaker, quietly.
KA_TRACKS_PANEL = {"MCCB", "ACB"}


def templatise(desc, feeder, item=None):
    """Turn a literal DESCRIPTION into a template.

    '320A, FP, 36 KA, TM BASED...' -> '{rating_a}A, {poles_label}, {ka} KA, ...'

    The {ka} placeholder is what forces the panel-parameters gate: for an MCCB
    or an ACB the breaking capacity is a property of the panel's fault level,
    not of the feeder (the same 250A feeder appears at 25, 36 and 70 kA across
    the corpus), so it can never be filled from the client's feeder list alone.
    """
    if not isinstance(desc, str) or not desc.strip():
        return ""
    t = CL.norm_text(desc)
    rating = feeder.get("rating_a")
    if rating:
        f = CL.norm_num(rating)
        # Only substitute where the number is used AS a current -- '63A' or the
        # CT ratio '800/5A'. Substituting bare digits would rewrite '16 SQMM' on
        # a 16A feeder into a rating placeholder.
        t = re.sub(rf"\b{re.escape(f)}\s*/\s*5\s*A\b", "{rating_a}/5A", t)
        t = re.sub(rf"\b{re.escape(f)}\s*A\b", "{rating_a}A", t)
    poles = feeder.get("poles_label")
    if poles:
        t = re.sub(rf"\b{poles}\b", "{poles_label}", t)
    if item in KA_TRACKS_PANEL:
        t = re.sub(r"\b\d+(?:\.\d+)?\s*KA\b", "{ka} KA", t)
    # A socket/plug's phase follows the feeder's poles; it is not a constant.
    # Taken as a mode it comes out 3-PH, and every single-phase 16A socket in
    # the panel is then specified as a three-phase one.
    if item in ("SOCKET", "PLUG"):
        t = re.sub(r"\b[13]\s*-\s*PH\b", "{phase}", t)
    return t


_KVAR_RE = re.compile(r"(\d+(?:\.\d+)?)\s*KVAR")


def _kvar_of(desc):
    m = _KVAR_RE.search(desc or "")
    return m.group(1) if m else ""


def stage_family(rows):
    """Which capacitor-stage family a block belongs to.

    There are several, and they are NOT interchangeable. Blending them produces
    the wrong capacitor: BOQ-3 and SLD-2 are both 'APFC' panels, but BOQ-3 uses
    525V cans over-rated x1.324 while SLD-2 uses 480V cans on a ratio that is not
    even constant. BOQ-1 has no reactor at all and a can rated 1:1 at 440V.
    """
    has_reactor = any(r["item"] == "REACTOR" for r in rows)
    volts = ""
    for r in rows:
        if r["item"] == "CAPACITOR":
            m = re.search(r"(\d{3})\s*V?\s*AC|\b(\d{3})V\b", CL.norm_text(r["desc"]))
            if m:
                volts = m.group(1) or m.group(2)
    if not has_reactor:
        return f"plain-{volts or '440'}"
    return f"detuned-{volts or '?'}"




def is_dg(text):
    """True when DG appears as a whole word (not inside BRIDGE)."""
    return "DG" in re.split("[^A-Z0-9]+", text.upper())


def block_variant(blk, feeder):
    """A 5th kit key, for cases where one (archetype, device, role) covers two
    genuinely different builds.

    Capacitor stages: the FAMILY changes the ROW LIST, not just the numbers --
    BOQ-3's detuned-525 stages use ILLUMINATED PUSH BUTTONs while SLD-2's
    detuned-480 stages use LED INDICATION plus a SELECTOR SWITCH. Folded into
    one kit, every stage is emitted with both.

    DG incomers: a DG incomer carries an AMF relay and a DG-sensing MCB and has
    no VMR. Merged with the mains incomer, every incomer gets all of it.
    """
    if feeder["device"] == "CAPACITOR_STAGE":
        return stage_family(blk["rows"])
    # Motor starters / VFDs / control transformers are per-kW kits, like
    # capacitor stages are per-kVAr. Shared helper -- build_costing must
    # produce the identical string when asking for the kit back.
    fv = CL.feeder_variant(feeder)
    if fv:
        return fv
    txt = " ".join([blk["header"], blk.get("subtitle", "")])
    # A buscoupler is not an incomer: same ACB, but no metering (no MFM, no
    # CT) and half the indications. REFF marks it in the subtitle.
    if "BUSCOUPLER" in txt:
        return "BUSCOUPLER"
    if blk["role"] == "incomer":
        if is_dg(txt):
            return "DG"
    # A plug-and-socket feeder carries a SOCKET and a PLUG; a bare feeder (office
    # lighting, misc) carries a power terminal instead. Merged into one kit, every
    # lighting circuit is issued a socket and every socket feeder a spare
    # terminal.
    if any(r["item"] in ("SOCKET", "PLUG") for r in blk["rows"]):
        return "P+S"
    return ""


def canon_general(text):
    """Fold a GENERAL-block item to a reusable template.

    The enclosure and busbar rows carry project-specific detail inline (the
    panel's H x W x D, the busbar cross-section, the incomer rating). Left
    as-is, the library grows a fresh near-duplicate row for every project. Those
    numbers are GA-sheet outputs and out of scope, so they become placeholders
    the engineer fills -- not values we invent.
    """
    t = CL.norm_text(text)
    t = t.replace("GUAGE", "GAUGE")               # sic, in one sheet
    t = re.sub(r"\b\d+(?:\.\d+)?\s*A?\s*AMP\b", "{incomer_a} AMP", t)
    # Cut the size clauses; keep the lead text that identifies the item.
    t = re.split(r"\bPANEL SIZE\b|\bSIZE\s*:", t)[0].strip(" .,:-")
    # The enclosure row states the cable entry and the mounting inline. Left
    # literal, the library keeps one enclosure row per combination and the
    # builder then emits a BOTTOM-entry AND a TOP-entry enclosure on the same
    # panel. They are panel parameters, so they become placeholders.
    t = re.sub(r"CABLE ENTRY\s*:\s*(TOP|BOTTOM)", "CABLE ENTRY : {cable_entry}", t)
    t = re.sub(r"\b(FLOOR|WALL)\s+MOUNTED\b", "{mounting}", t)
    t = re.sub(r"\s+", " ", t)
    return t


def mode(vals):
    vals = [v for v in vals if v not in (None, "")]
    if not vals:
        return ""
    return collections.Counter(vals).most_common(1)[0][0]


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    root, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)

    # group_key -> list of blocks
    groups = collections.defaultdict(list)
    tails = collections.defaultdict(list)
    archetypes = collections.defaultdict(set)
    skipped = []

    for wbkey, rel, tabmap in SOURCES:
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            print(f"  !! missing: {path}")
            continue
        wb = openpyxl.load_workbook(path, data_only=True)
        for tab, arch in tabmap.items():
            if tab not in wb.sheetnames:
                print(f"  !! {wbkey}: no tab {tab!r}")
                continue
            ws = wb[tab]
            hrow = find_header(ws)
            if not hrow:
                print(f"  !! {wbkey}/{tab}: no header row found")
                continue
            archetypes[arch].add(f"{wbkey}/{tab}")
            for blk in walk(ws, hrow):
                if not blk["rows"]:
                    continue
                blk["src"] = f"{wbkey}/{tab}"
                if blk["role"] == "tail":
                    tails[(arch, blk["header"])].append(blk)
                    continue
                f = CL.parse_feeder(blk["header"])
                if not f["device"]:
                    skipped.append(f"{wbkey}/{tab}: {blk['header']}")
                    continue
                # A motor starter or VFD is an outgoing feeder by construction
                # -- it can inherit a stale 'incomer' role from a sheet whose
                # section bands don't cover it (Yash's IMCC tab).
                if f["device"] in ("STARTER", "VFD"):
                    blk["role"] = "outgoing"
                # A capacitor-stage header ('5 KVAR') carries no amp rating, so
                # rating_a comes back None and every include-rule collapses to
                # REVIEW -- which then emits a SPREADER LINK on a 5 kVAr stage.
                # The stage's rating IS its switching device's rating, which is
                # also what the builder passes down. Read it off the block's
                # OWN switch row (first MCB/MCCB) -- Colourtex fits a 125A MCCB
                # on a 25 kVAr stage where the 1.8x rule says 63, and the
                # builder passes the observed 125; banding the kit rows on the
                # rule's 63 makes them unreachable. Rule only as fallback.
                if f["device"] == "CAPACITOR_STAGE" and f["kvar"]:
                    sw = None
                    for r_ in blk["rows"]:
                        if r_["item"] in ("MCB", "MCCB"):
                            m_ = re.search(r"(\d+(?:\.\d+)?)\s*A\b",
                                           CL.norm_text(r_["desc"]))
                            sw = float(m_.group(1)) if m_ else None
                            break
                    f["rating_a"] = sw if sw else CL.stage_device(f["kvar"])[1]
                blk["feeder"] = f
                blk["variant"] = block_variant(blk, f)
                groups[(arch, f["device"], blk["role"],
                        blk["variant"])].append(blk)

    # Rating-dependent sizes, collected as (device, rating) -> sqmm so they can
    # be emitted as a real lookup table rather than averaged into one wrong value.
    sizing_obs = collections.defaultdict(lambda: collections.defaultdict(list))

    # A capacitor stage's parts are a function of the STAGE SIZE, not constants:
    # a 5 kVAr stage takes a 7 kVAr contactor and a 6.6 kVAr can, a 100 kVAr
    # stage takes 2x60 kVAr contactors and 4x33.1 kVAr cans. Folded into one kit
    # with a modal description, every stage comes out with the same (wrong)
    # parts. And there are several incompatible FAMILIES -- plain-440,
    # detuned-480, detuned-525 -- which must not be blended: BOQ-3 and SLD-2 are
    # both 'APFC' panels but use 525V and 480V cans respectively.
    stage_obs = collections.defaultdict(dict)

    kits, rules = [], []
    report = ["# Kit library - learned from the reference costing sheets", ""]
    report.append(f"Sources: {len(SOURCES)} workbooks, "
                  f"{sum(len(v) for v in archetypes.values())} tabs. "
                  "RAYZON excluded (different estimator); ALLREF contributes only "
                  "MCC + PDB (its PCC/APFC are byte-identical copies of SLD-2).")
    report.append("")

    # ---- capacitor stages: one row per (family, stage kVAr) ---------------
    for (arch, device, role, variant), blocks in sorted(groups.items()):
        if device != "CAPACITOR_STAGE":
            continue
        for b in blocks:
            kvar = b["feeder"]["kvar"]
            if not kvar:
                continue
            fam = stage_family(b["rows"])
            rec = {"family": fam, "stage_kvar": CL.norm_num(kvar),
                   "has_reactor": "", "reactor_kvar": "", "reactor_qty": "",
                   "can_kvar": "", "can_qty": "", "can_voltage": "",
                   "contactor_kvar": "", "contactor_qty": "",
                   "switch_device": "", "switch_rating_a": "",
                   "power_wire_sqmm": "", "source": b["src"], "notes": ""}
            for r in b["rows"]:
                it, d = r["item"], CL.norm_text(r["desc"])
                if it == "REACTOR":
                    rec["has_reactor"] = "TRUE"
                    rec["reactor_kvar"] = _kvar_of(d)
                    rec["reactor_qty"] = CL.norm_num(r["qty"])
                elif it == "CAPACITOR":
                    rec["can_kvar"] = _kvar_of(d)
                    rec["can_qty"] = CL.norm_num(r["qty"])
                    v = re.search(r"(\d{3})\s*V?\s*AC|\b(\d{3})V\b", d)
                    rec["can_voltage"] = (v.group(1) or v.group(2)) if v else ""
                elif it == "CAPACITOR DUTY CONTACTOR":
                    rec["contactor_kvar"] = _kvar_of(d)
                    rec["contactor_qty"] = CL.norm_num(r["qty"])
                elif it in ("MCB", "MCCB") and not rec["switch_device"]:
                    # FIRST wins: the stage's switching device heads the block.
                    # Colourtex's stage also carries a 6A control 'MCB' row
                    # further down -- last-wins recorded THAT as the switch,
                    # and the builder then asked for a 6A stage kit (none).
                    rec["switch_device"] = it
                    m = re.search(r"(\d+(?:\.\d+)?)\s*A\b", d)
                    rec["switch_rating_a"] = m.group(1) if m else ""
                elif it == "POWER WIRE":
                    m = _SQMM_RE.search(d)
                    rec["power_wire_sqmm"] = m.group(1) if m else ""
            rec["has_reactor"] = rec["has_reactor"] or "FALSE"
            key = (fam, CL.norm_num(kvar))
            if key in stage_obs and stage_obs[key] != rec:
                stage_obs[key].setdefault("notes", "")
            stage_obs[key] = rec

    for (arch, device, role, variant), blocks in sorted(groups.items()):
        kit_id = "-".join(x for x in ["K", arch, device, role, variant]
                          if x).upper().replace(" ", "")
        n = len(blocks)

        # A kit SLOT is (item, its occurrence index within the block) -- not the
        # item alone. Real blocks repeat an item with different specs: an ACB
        # carries POWER WIRE twice (2.5 SQMM and 16 SQMM), and BOQ-1's ATS
        # carries CONTROL MCB twice (SP x3 and FP x1). Keyed on the item alone,
        # the second one is silently swallowed and the BOM comes out short.
        for b in blocks:
            seen = collections.Counter()
            for row in b["rows"]:
                seen[row["item"]] += 1
                row["slot"] = (row["item"], seen[row["item"]])

        # Canonical order: mean relative position across every block holding the
        # slot. Safe because the audit proved there are no ordering cycles
        # within an archetype.
        pos = collections.defaultdict(list)
        for b in blocks:
            for i, row in enumerate(b["rows"]):
                pos[row["slot"]].append(i / max(1, len(b["rows"]) - 1))
        order = sorted(pos, key=lambda s: sum(pos[s]) / len(pos[s]))

        ratings = [b["feeder"]["rating_a"] for b in blocks
                   if b["feeder"]["rating_a"] is not None]
        for seq, slot in enumerate(order, 1):
            item = slot[0]
            holders = [b for b in blocks if any(r["slot"] == slot for r in b["rows"])]
            freq = len(holders) / n
            cells = [r for b in blocks for r in b["rows"] if r["slot"] == slot]

            # An item that is not always present: if its presence lines up
            # exactly with a rating range, that IS the rule (this is how the
            # 400-630A phase-barrier band falls out on its own). If it does not
            # line up, say REVIEW rather than invent a condition.
            if freq == 1.0:
                include = "always"
            else:
                hr = [b["feeder"]["rating_a"] for b in holders
                      if b["feeder"]["rating_a"] is not None]
                nr = [b["feeder"]["rating_a"] for b in blocks
                      if b not in holders and b["feeder"]["rating_a"] is not None]
                if hr and not any(min(hr) <= x <= max(hr) for x in nr):
                    include = f"{min(hr):g}<=rating_a<={max(hr):g}"
                else:
                    include = f"REVIEW ({len(holders)}/{n})"

            # Rating-sized rows: record the observed size against the feeder
            # rating, and give the kit row a placeholder instead of a mode.
            # Taking the mode here is how you put 6 SQMM wire on a 63A feeder
            # that needs 16.  Keyed per (archetype, device, slot) so a 16A MCB
            # in a sub-panel and a 16A MCB in an MCC can legitimately differ.
            # A kW/pin-keyed kit (starter, VFD, plug-socket) has NO amp rating:
            # its wire size belongs to the VARIANT, and every holder block IS
            # that variant -- so the literal mode is exact, and the rating
            # placeholder would render '? SQMM' forever.
            rated = [b for b in holders
                     if b["feeder"]["rating_a"] is not None]
            if item in RATING_SIZED and rated:
                field = RATING_SIZED[item]
                skey = f"{arch}:{device}:{variant}:{item}#{slot[1]}"
                for b in rated:
                    rt = b["feeder"]["rating_a"]
                    for r in b["rows"]:
                        if r["slot"] != slot or not isinstance(r["desc"], str):
                            continue
                        m = _SQMM_RE.search(CL.norm_text(r["desc"]))
                        if m:
                            sizing_obs[skey][rt].append((field, float(m.group(1))))
                desc_tmpl = "{%s} SQMM." % field
            else:
                desc_tmpl = mode([templatise(r["desc"], b["feeder"], item)
                                  for b in holders
                                  for r in b["rows"] if r["slot"] == slot])

            kits.append({
                "kit_id": kit_id,
                "seq": seq,
                "item_description": item,
                "description_tmpl": desc_tmpl,
                "make": mode([CL.norm_text(c["make"]) for c in cells]),
                "qty_expr": CL.norm_num(mode([c["qty"] for c in cells])),
                "unit": mode([CL.norm_text(c["unit"]) for c in cells]),
                # The first row of a block is the main item the client names;
                # everything after it hangs off that main item. Preserving this
                # matters downstream: panel-boq-pricing prices SPREADER LINK /
                # EXTENDED ROTARY HANDLE / PHASE BARRIER from the PARENT
                # breaker's frame, because they have no spec of their own.
                # order[0] is a SLOT -- (item, occurrence). The parent is the
                # item name, not the tuple.
                "parent_item": "" if seq == 1 else order[0][0],
                "include_when": include,
                "basis_tmpl": ("client stated: {feeder}" if seq == 1
                               else f"auto: standard accessory of the {{feeder}}"),
                "source": f"{n} blocks: " + ", ".join(sorted({b['src'] for b in holders})),
                "notes": "",
            })

        rules.append({
            "rule_id": f"R-{len(rules)+1:03d}",
            "panel_archetype": arch,
            "device": device,
            "role": role,
            "variant": variant,
            "rating_min": min(ratings) if ratings else "",
            "rating_max": max(ratings) if ratings else "",
            "kit_id": kit_id,
            "priority": 1,
            "notes": f"learned from {n} block(s)",
        })
        report.append(f"## {kit_id}   ({n} blocks, "
                      f"{min(ratings) if ratings else '-'}-{max(ratings) if ratings else '-'}A)")
        for k in [x for x in kits if x["kit_id"] == kit_id]:
            flag = "" if k["include_when"] == "always" else f"   [{k['include_when']}]"
            report.append(f"  {k['seq']:2}. {k['item_description']:<38}"
                          f"{(k['description_tmpl'] or '')[:44]:<46}{flag}")
        report.append("")

    # ---- sizing table: (archetype, device, slot) x rating -> sqmm --------
    sizing, conflicts = [], []
    for skey in sorted(sizing_obs):
        for rating in sorted(sizing_obs[skey]):
            byfield = collections.defaultdict(list)
            for field, val in sizing_obs[skey][rating]:
                byfield[field].append(val)
            row = {"table": "wire_by_rating", "key": f"{skey}@{rating:g}",
                   "mcb_a": "", "contactor_a": "", "mpd_range": "",
                   "power_wire_sqmm": "", "power_terminal_sqmm": "",
                   "source": "", "notes": ""}
            for field, vals in byfield.items():
                uniq = sorted(set(vals))
                row[field] = CL.norm_num(collections.Counter(vals).most_common(1)[0][0])
                if len(uniq) > 1:
                    # Say so rather than silently pick one -- a wire size the
                    # team disagrees with themselves about is a REVIEW, not a fact.
                    conflicts.append(f"{skey} @{rating:g}A {field}: saw {uniq}")
                    row["notes"] = f"REVIEW - conflicting sizes {uniq}"
            sizing.append(row)

    # ---- tail blocks: MISC. ITEMS and GENERAL ----------------------------
    # Both ITEM DESCRIPTION and DESCRIPTION are emitted. Quantities are NOT:
    # the GENERAL block's numbers (enclosure kg, busbar kg) come off the GA
    # sheets, which are out of scope -- so they are left blank and flagged
    # rather than invented, because those numbers feed the price directly.
    tail_rows = []
    for (arch, header), blocks in sorted(tails.items()):
        n = len(blocks)
        pos = collections.defaultdict(list)
        # Fold BEFORE slotting, or 'AL BUSBAR FOR 1250 AMP' and '... FOR 800 AMP'
        # become two rows and the library grows one near-duplicate per project.
        for b in blocks:
            for row in b["rows"]:
                row["item"] = canon_general(row["item"])
        # Even folded, the long enclosure text still comes in variants (one sheet
        # omits the mounting clause). They are the same line item, so collapse
        # anything sharing a lead prefix onto its longest form -- otherwise the
        # builder emits two enclosures on one panel.
        rep = {}
        for b in blocks:
            for row in b["rows"]:
                k = row["item"][:60]
                if len(row["item"]) > len(rep.get(k, "")):
                    rep[k] = row["item"]
        for b in blocks:
            seen = collections.Counter()
            for i, row in enumerate(b["rows"]):
                row["item"] = rep[row["item"][:60]]
                seen[row["item"]] += 1
                row["slot"] = (row["item"], seen[row["item"]])
                pos[row["slot"]].append(i / max(1, len(b["rows"]) - 1))
        order = sorted(pos, key=lambda s: sum(pos[s]) / len(pos[s]))
        is_general = "GENERAL" in header
        for seq, slot in enumerate(order, 1):
            cells = [r for b in blocks for r in b["rows"] if r["slot"] == slot]
            holders = sum(1 for b in blocks if any(r["slot"] == slot for r in b["rows"]))
            tail_rows.append({
                "archetype": arch,
                "block": header,
                "seq": seq,
                "item_description": slot[0],
                "description_tmpl": mode([CL.norm_text(c["desc"]) for c in cells]),
                "make": mode([CL.norm_text(c["make"]) for c in cells]),
                # GENERAL quantities are a GA-sheet output -- never guessed here.
                "qty_expr": "" if is_general else CL.norm_num(
                    mode([c["qty"] for c in cells])),
                "unit": mode([CL.norm_text(c["unit"]) for c in cells]),
                "basis_tmpl": ("standard fabrication/overhead line - QTY is a "
                               "lump-sum judgment unless the GA tab supplies it"
                               if is_general else
                               "auto: standard panel accessory (not client-specified)"),
                "source": f"{holders}/{n} blocks",
                "notes": ("enclosure kg / busbar kg / WIRING / BB LABOUR are "
                          "live-linked to the generated GA tab at build time "
                          "(panel-ga-build); the rest stay REVIEW"
                          if is_general else ""),
            })

    kvar_stages = [stage_obs[k] for k in
                   sorted(stage_obs, key=lambda k: (k[0], float(k[1])))]

    for name, payload in [("kits", kits), ("kit_rules", rules), ("sizing", sizing),
                          ("kvar_stages", kvar_stages), ("tail_blocks", tail_rows)]:
        p = os.path.join(out_dir, f"{name}.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
        print(f"  wrote {p}  ({len(payload)} rows)")

    arch_rows = [{"archetype": a, "description": "",
                  "source_tabs": ", ".join(sorted(t)), "notes": ""}
                 for a, t in sorted(archetypes.items())]
    with open(os.path.join(out_dir, "archetypes.json"), "w", encoding="utf-8") as fh:
        json.dump(arch_rows, fh, indent=2, ensure_ascii=False)

    rp = os.path.join(out_dir, "kit-library.md")
    with open(rp, "w", encoding="utf-8") as fh:
        fh.write("\n".join(report))
    print(f"  wrote {rp}")

    print(f"\n  archetypes: {len(arch_rows)}   kits: {len(rules)}   "
          f"rows: {len(kits)}   sizing: {len(sizing)}")
    if conflicts:
        print(f"  {len(conflicts)} sizing conflict(s) - flagged REVIEW, not resolved:")
        for c in conflicts[:10]:
            print(f"      {c}")
    if skipped:
        print(f"  {len(skipped)} block header(s) with no recognised device "
              f"(reported, not dropped silently):")
        for s in skipped[:12]:
            print(f"      {s}")


if __name__ == "__main__":
    main()
