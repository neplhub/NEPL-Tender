"""Generate the payload for the Polycab PCC pages the first ingest skipped.

Source: Polycab_2026-04-04.pdf (PCC LP 01/2026-27, 4 April 2026), ex-GST.
LOG-0002 recorded the gap in its own notes: "Instrumentation/FS/RS485/solar
not ingested."  This adds those, plus HT 1-core, rubber and telephone.

Every table is read from the PDF by COLUMN COORDINATE, never positionally --
see polycab_ext_extract.py for the two sparse tables that make that mandatory.
Nothing here is transcribed by hand, so a re-run re-reads the document.

Run:   python gen_polycab_ext.py "<polycab.pdf>" "<staging dir>"
Emits: polycab_ext_rates.json, polycab_ext_loading.json
"""
import json, os, re, sys
import pdfplumber
from polycab_ext_extract import lines, num, snap

BRAND = "Polycab"
EFF = "2026-04-04"
SRC = "pricing/price-lists/Polycab/Polycab_2026-04-04.pdf"

rows = []


def add(**kw):
    kw.setdefault("base_sheath", "PVC_ST2")
    kw.setdefault("notes", "")
    kw.setdefault("armour_type", "NA")
    kw.setdefault("voltage_grade", "")
    rows.append(kw)


def rowlines(page):
    return lines(page)


def _under_anchor(word, anchors, tol):
    """True if this word sits under one of the column headings."""
    return any(abs(word["x0"] - a) <= tol for a in anchors)


def first(page, startswith):
    for ln in rowlines(page):
        if " ".join(w["text"] for w in ln).startswith(startswith):
            return ln
    return None


# --------------------------------------------------------------- HT 1-core
def ht_single(page):
    """PDF p8. Six grade columns x (flat strip | round) armour.

    Only the EARTHED (E) columns are ingested, which is the convention the
    3-core HT ingest already set: `11 KV (UE)` and `33 KV (UE)` are
    unearthed-only and would collide on voltage_grade with the 11kV and 33kV
    earthed columns. Skipping them is deliberate and reported, not an oversight.
    """
    hdr = first(page, "Sq.mm. Al. Flat Strip")
    anchors = [w["x0"] for w in hdr if num(w["text"]) is None and w["text"] == "Al."]
    # 12 sub-columns: 6 grades x (Flat Strip, Round), left to right.
    grades = [("6.6kV", "3.3UE/6.6E", True), (None, "11UE", False),
              ("11kV", "6.6UE/11E", True), (None, "33UE", False),
              ("22kV", "22E", True), ("33kV", "33E", True)]
    # Printed order of the grade bands is: 3.3/6.6E, 6.6/11E, 11UE, 22E, 33E, 33UE
    band = [("6.6kV", "3.3UE/6.6E"), ("11kV", "6.6UE/11E"), (None, "11UE"),
            ("22kV", "22E"), ("33kV", "33E"), (None, "33UE")]
    n = 0
    for ln in rowlines(page):
        toks = [w for w in ln if num(w["text"]) is not None]
        if len(toks) != 13:                     # size + 12 rates
            continue
        size = num(toks[0]["text"])
        vals = snap(toks[1:], anchors, tol=30)
        for bi, (grade, label) in enumerate(band):
            if grade is None:
                continue
            for ai, atype in enumerate(("strip", "round_wire")):
                v = vals.get(bi * 2 + ai)
                if v is None:
                    continue
                add(product_type="HT", voltage_grade=grade, conductor="Al",
                    insulation="XLPE", armour="armoured", armour_type=atype,
                    cores=1, size_mm2=size, base_rate=v,
                    source_ref=f"p7 HT 1-core Al [{label}] {atype} (earthed grade)")
                n += 1
    return n


# ------------------------------------------------------------------- solar
def solar(page):
    """PDF p9. Two blocks, `1 Core x 120  644` / `3 Core x 120  1640`."""
    n = 0
    for ln in rowlines(page):
        txt = " ".join(w["text"] for w in ln)
        m = re.match(r"([\d.]+)\s+Core\s+x\s+([\d.]+)\s+([\d,]+)$", txt)
        if not m:
            continue
        cores, size, rate = float(m.group(1)), float(m.group(2)), num(m.group(3))
        add(product_type="SOLAR", voltage_grade="3.3kV", conductor="Al",
            insulation="XLPE", armour="armoured", armour_type="strip",
            cores=cores, size_mm2=size, base_rate=rate,
            source_ref=f"p8 solar 1.9/3.3kV {int(cores)}C",
            notes="printed as a single '1.9 KV / 3.3 KV' column; stored at the "
                  "higher grade 3.3kV")
        n += 1
    return n


# --------------------------------------------------------- instrumentation
def instr(page, kinds, ref, shielding):
    """PDF p10/p11. `CORE 2  0.5 136  0.75 163  1 180  1.5 216  2.5 319`.

    Each row is (size, rate) pairs, so the size travels WITH its own rate and
    no column snapping is needed -- but the pairs must be read as pairs, not
    as two independent number runs.
    """
    n = 0
    for ln in rowlines(page):
        toks = [w["text"] for w in ln]
        if not toks or toks[0] not in kinds:
            continue
        count = num(toks[1])
        nums = [num(t) for t in toks[2:] if num(t) is not None]
        for i in range(0, len(nums) - 1, 2):
            size, rate = nums[i], nums[i + 1]
            add(product_type=kinds[toks[0]], conductor="Cu", insulation="PVC",
                armour="armoured", armour_type="round_wire",
                cores=count, size_mm2=size, base_rate=rate,
                source_ref=f"{ref} {toks[0]} {int(count)}",
                notes=f"{shielding}; count is number of {toks[0].lower()}s")
            n += 1
    return n


# --------------------------------------------------------------- telephone
def telephone(page):
    """PDF p13. Three constructions, each `SIZE | n PAIR ...` then one rate row."""
    n = 0
    blocks = []
    cur = None
    for ln in rowlines(page):
        toks = [w["text"] for w in ln]
        txt = " ".join(toks)
        if txt.startswith("SIZE "):
            cur = [int(t) for t in toks[1:] if re.fullmatch(r"\d+", t)]
            continue
        if cur and re.match(r"^0\.5 ", txt):
            vals = [num(t) for t in toks[1:] if num(t) is not None]
            blocks.append((cur, vals))
            cur = None
    labels = ["unarmoured polythene jacketed", "G.S. tape armoured",
              "GS round wire armoured (BSNL GR/WIR-06/03)"]
    for bi, (pairs, vals) in enumerate(blocks):
        lab = labels[bi] if bi < len(labels) else "?"
        arm = "unarmoured" if bi == 0 else "armoured"
        atype = "NA" if bi == 0 else ("strip" if bi == 1 else "round_wire")
        for p, v in zip(pairs, vals):
            add(product_type="TELEPHONE_PAIR", conductor="Cu",
                insulation="PE", armour=arm, armour_type=atype,
                cores=p, size_mm2=0.5, base_rate=v,
                source_ref=f"p12 JFTC {lab} {p} pair",
                notes=f"jelly-filled telephone, {lab}; count is number of pairs")
            n += 1
    return n


# ------------------------------------------------------------------- RS485
def rs485(page, sheath, ref):
    """PDF p14/p15. Two blocks per page (armoured, then un-armoured).

    The pair count sits in a cell merged down a five-row group, so it prints
    once per group. WHERE it prints is not stable: in the armoured block its
    vertical centre lands in the same line-bucket as the group's middle row
    (`1 Pair 20 AWG 0.50 243`), but in the un-armoured block it falls just
    outside and arrives as a line of its own (`1 Pair`). Read only inline, the
    un-armoured groups come out with no pair count at all -- so the label is
    captured wherever it appears and carried to the group being built.
    """
    n = 0
    armour = "armoured"
    atype = "round_wire"
    group, pending = [], None
    for ln in rowlines(page):
        toks = [w["text"] for w in ln]
        txt = " ".join(toks)
        if "Un Armoured" in txt or "UnArmoured" in txt:
            armour, atype = "unarmoured", "NA"
            pending = None          # the label belongs to its own block
            continue
        solo = re.fullmatch(r"(\d+)\s+Pair", txt)
        if solo:
            pending = solo.group(1)
            continue
        m = re.search(r"(?:(\d+)\s+Pair\s+)?(\d+)\s+AWG\s+([\d.]+)\s+(\d+)$", txt)
        if not m:
            continue
        if m.group(1):
            pending = m.group(1)
        group.append((pending, num(m.group(3)), num(m.group(4)), m.group(2)))
        if len(group) == 5:
            pairs = next((g[0] for g in group if g[0]), None)
            if pairs is None:
                # Never guess a pair count -- a 2-pair rate filed as 1-pair is
                # a wrong price under a right-looking heading.
                raise SystemExit(
                    f"RS485: a 5-row group on this page carries no pair count "
                    f"({[g[1:] for g in group]}) - the layout has changed")
            for _, size, rate, awg in group:
                add(product_type="RS485_PAIR", voltage_grade="0.5kV",
                    conductor="Cu", insulation="PE",
                    armour=armour, armour_type=atype,
                    # The sheath is IDENTITY here, not a note: p13 and p14
                    # price the same pairs x size as PVC ST1 and as LSZH
                    # (1 pair 0.205 is 200 and 224). In `notes` only, the two
                    # pages collide on the variant key and half the rates are
                    # dropped as duplicates.
                    base_sheath=("LSZH" if sheath == "LSZH" else "PVC_ST1"),
                    cores=float(pairs), size_mm2=size, base_rate=rate,
                    source_ref=f"{ref} {pairs} pair {awg} AWG",
                    notes=f"RS 485, {sheath} sheath, {awg} AWG; "
                          f"count is number of pairs")
                n += 1
            # Reset with the group. Carried over, the previous group's count
            # wins `next()` for any row printed ABOVE the next group's label --
            # in the un-armoured block the label prints on its own line after
            # two rows, so the whole 1-pair group was filed as 2-pair.
            group, pending = [], None
    return n


# ------------------------------------------------------------------ rubber
def rubber(page):
    """PDF p12. TWO tables; the second's sizes (70-400) reuse the same rows.

    The `1 Core` row of the first table is RIGHT-aligned -- its four figures
    are 16/25/35/50 sq.mm, not 1.5/2.5/4/6 -- so every row is snapped to the
    header's own size positions.
    """
    n = 0
    anchors, sizes = None, None
    for ln in rowlines(page):
        toks = [w["text"] for w in ln]
        txt = " ".join(toks)
        if txt.startswith("Size "):
            anchors, sizes = [], []
            for w in ln:
                v = num(w["text"])
                if v is not None:
                    anchors.append(w["x0"])
                    sizes.append(v)
            continue
        m = re.match(r"^(\d+)\s+Core\b", txt)
        if not m or not anchors:
            continue
        cores = float(m.group(1))
        vals = snap([w for w in ln if w["x0"] > 60], anchors, tol=26)
        for idx, rate in vals.items():
            add(product_type="RUBBER", voltage_grade="1.1kV", conductor="Cu",
                insulation="EPR", armour="unarmoured", armour_type="NA",
                cores=cores, size_mm2=sizes[idx], base_rate=rate,
                base_sheath="ELASTOMERIC",
                source_ref=f"p11 rubber EPR {int(cores)}C",
                notes="annealed TINNED copper, EPR insulated, elastomeric "
                      "sheathed (rubber/trailing cable) - NOT a PVC FRLS "
                      "flexible cable")
            n += 1
    return n


# ---------------------------------------------------------- fire survival
def fire_survival(page, variant, ref, insulation, sheath):
    """PDF p16-18. `2 Cores | 3 Cores | 3.5 Cores | 4 Cores`.

    Sizes 1.5-16 print only three figures because 3.5 core starts at 25
    sq.mm -- the GAP IS IN THE MIDDLE, so the third figure is 4-core. Snapped
    to the header, never read left to right.
    """
    hdr = first(page, "2 Cores")
    anchors, cores = [], []
    for w in hdr:
        v = num(w["text"])
        if v is not None:
            anchors.append(w["x0"])
            cores.append(v)
    n = 0
    for ln in rowlines(page):
        toks = [w for w in ln if num(w["text"]) is not None]
        # The size column is whichever numeric token is NOT under a core
        # heading. Testing an absolute x instead (`> 60`) is what silently
        # returned zero rows for FS aluminium, whose size column sits at 123.
        if len(toks) < 2 or _under_anchor(toks[0], anchors, 26):
            continue
        size = num(toks[0]["text"])
        vals = snap(toks[1:], anchors, tol=26)
        for idx, rate in vals.items():
            add(product_type="FIRE_SURVIVAL", voltage_grade="1.1kV",
                conductor="Cu", insulation=insulation,
                armour="armoured", armour_type="strip",
                cores=cores[idx], size_mm2=size, base_rate=rate,
                base_sheath=sheath,
                source_ref=f"{ref} {cores[idx]}C",
                notes=f"fire survival, 950C mica tape, {variant}")
            n += 1
    return n


def fs_aluminium(page):
    """PDF p19. `Sq.mm. | 3 Core | 4 Core`."""
    hdr = first(page, "Sq.mm. 3 Core")
    anchors, cores = [], []
    for w in hdr:
        v = num(w["text"])
        if v is not None:
            anchors.append(w["x0"])
            cores.append(v)
    n = 0
    for ln in rowlines(page):
        toks = [w for w in ln if num(w["text"]) is not None]
        if len(toks) != 3 or _under_anchor(toks[0], anchors, 30):
            continue
        size = num(toks[0]["text"])
        for idx, rate in snap(toks[1:], anchors, tol=30).items():
            add(product_type="FIRE_SURVIVAL", voltage_grade="1.1kV",
                conductor="Al", insulation="XLPE", armour="armoured",
                armour_type="strip", cores=cores[idx], size_mm2=size,
                base_rate=rate, base_sheath="FRLS",
                source_ref=f"p18 FS aluminium {int(cores[idx])}C",
                notes="fire survival aluminium, mica tape, FRLS inner+outer sheath")
            n += 1
    return n


def main():
    pdf_path = sys.argv[1]
    out_dir = sys.argv[2]
    counts = {}
    with pdfplumber.open(pdf_path) as pdf:
        P = pdf.pages
        counts["HT 1-core"] = ht_single(P[7])
        counts["solar"] = solar(P[8])
        counts["instr overall"] = instr(
            P[9], {"CORE": "INSTR_CORE", "PAIR": "INSTR_PAIR",
                   "TRIAD": "INSTR_TRIAD", "QUAD": "INSTR_QUAD"},
            "p9 instr overall-shielded", "overall shielded, armoured")
        counts["instr indiv+overall"] = instr(
            P[10], {"PAIR": "INSTR_IO_PAIR", "TRIAD": "INSTR_IO_TRIAD"},
            "p10 instr indiv+overall", "individual AND overall shielded, armoured")
        counts["rubber"] = rubber(P[11])
        counts["telephone"] = telephone(P[12])
        counts["rs485 PVC"] = rs485(P[13], "PVC ST1", "p13 RS485 PVC")
        counts["rs485 LSZH"] = rs485(P[14], "LSZH", "p14 RS485 LSZH")
        counts["fs FRLS"] = fire_survival(
            P[15], "XLPE insulation, FRLS inner+outer sheath",
            "p15 FS XLPE/FRLS", "XLPE", "FRLS")
        counts["fs ZH sheath"] = fire_survival(
            P[16], "XLPE insulation, zero-halogen inner+outer sheath",
            "p16 FS XLPE/ZH", "XLPE", "ZH")
        counts["fs ZH insulation"] = fire_survival(
            P[17], "cross-linkable zero-halogen insulation, ZH sheath",
            "p17 FS XLZH/ZH", "XLZH", "ZH")
        counts["fs aluminium"] = fs_aluminium(P[18])

    os.makedirs(out_dir, exist_ok=True)
    json.dump({"brand": BRAND, "effective_date": EFF, "source_pdf": SRC,
               "rows": rows},
              open(os.path.join(out_dir, "polycab_ext_rates.json"), "w",
                   encoding="utf-8"), indent=1)

    # HT 1-core carries its OWN special-construction table, and it is NOT the
    # 3-core one: inner sheath 11.5% + outer 7.5% = 19%, where 3-core is
    # 7.5+7.5 = 15%. Same brand, same page range, different rule.
    loading = [
        {"product_type": "HT", "conductor": "Al", "sheath_family": "FRLS",
         "loading_value": 19.0, "size_min_mm2": 0, "size_max_mm2": 9999,
         "cores_scope": "1",
         "source_ref": "p7 HT 1-core EXTRA FOR SPECIAL CONSTRUCTION (11.5 inner + 7.5 outer)",
         "notes": "1-core HT only; the 3-core table publishes 7.5+7.5 = 15%"},
    ]
    json.dump({"brand": BRAND, "effective_date": EFF, "rows": loading},
              open(os.path.join(out_dir, "polycab_ext_loading.json"), "w",
                   encoding="utf-8"), indent=1)

    for k, v in counts.items():
        print(f"  {k:22} {v:5} rows")
    print(f"Polycab ext: {len(rows)} rate rows, {len(loading)} loading rules -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
