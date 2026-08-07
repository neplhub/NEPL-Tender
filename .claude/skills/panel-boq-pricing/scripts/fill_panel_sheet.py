"""Fill MODEL + MRP (+ Confidence + Remarks) on a panel BOM.

    python fill_panel_sheet.py "<sheet url or id>" "<panel-master.xlsx>" \
        [--tabs PCC,APFC,MCC,PDB] [--dry-run] [--validate] \
        [--service-account PATH] [--report PATH]

Scope: every row is routed by its MAKE cell (via the master's `makes` sheet)
to that brand's slice of the catalog and priced from the master ONLY --
Schneider through its hand-built profile, every other ingested brand (ABB,
...) through the generic ladder in brand_profiles.py. Makes with no ingested
price list (TEKNIC LEDs, ELMEX terminals, BRACO lugs...) and the REPUTED/STD
procurement placeholders are reported N/A rather than guessed at. A row with
no MAKE at all falls back to the item-type taxonomy, exactly as before.

Two things make this more than a lookup:

1. ACCESSORIES HAVE NO SPEC OF THEIR OWN. EXTENDED ROTARY HANDLE, SPREADER LINK,
   PHASE BARRIER and the releases all have an EMPTY description cell. Their model
   is a step function of the PARENT breaker's frame (NSX250 -> LV429338_IN;
   NSX400/630 -> LV432598_IN). So the walker carries the parent feeder's device
   down the block.

2. THE FEEDER HEADER LIES. PCC row 173 is headed '500A FP MCCB' but is fitted
   with a 630A C63H46A630, because 500A is not a standard frame. So the authority
   is the sibling breaker row's ACTUAL spec, and the header text is only a
   fallback.

Never mutates columns A-L. Output columns are appended past the last used column
of each tab (M-U already hold the team's block subtotals).
"""
import argparse
import os
import re
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402
import brand_profiles as BP  # noqa: E402
import sheetbackend  # noqa: E402

OUT_COLS = ["MODEL (auto)", "MRP (auto)", "Confidence", "Remarks"]
VALIDATE_COLS = ["Model match?", "MRP diff (auto - sheet)"]

# The Schneider RULES, family regexes, UNPRICEABLE notes and resolve_acb all
# live in brand_profiles.py now (moved verbatim); the generic ladder for every
# other ingested brand lives below. This module keeps only the brand-neutral
# machinery: header finding, sheet walking, the rule-based resolver, the
# confidence tiers, output placement and styling.

# 'INBUILT' is a real, correct answer: the ACB is supplied with its motor
# mechanism, closing coil and shunt release included, at no extra price.
INBUILT_RE = re.compile(r"^\s*INBUILT\s*$", re.I)

# A voltage range printed on a catalog row: '380-415 V 50 Hz', '380/480 V AC'.
_VRANGE_RE = re.compile(r"(\d{2,3})\s*[-/]\s*(\d{2,3})\s*V", re.I)
_VSINGLE_RE = re.compile(r"(\d{2,3})\s*V", re.I)


def voltage_ok(catalog_desc, want):
    """Does the spec's voltage fall inside the catalog row's stated range?"""
    if want is None:
        return True
    m = _VRANGE_RE.search(catalog_desc or "")
    if m:
        lo, hi = sorted((float(m.group(1)), float(m.group(2))))
        return lo <= want <= hi
    m = _VSINGLE_RE.search(catalog_desc or "")
    if m:
        return abs(float(m.group(1)) - want) < 1
    return False


# --------------------------------------------------------------------------
# Catalog
# --------------------------------------------------------------------------
# The master is MULTI-BRAND: catalogs for ABB, Siemens, Legrand ... live
# alongside Schneider. Pricing partitions it per brand, and every row is
# priced ONLY against the slice its MAKE routed it to. That keeps the old
# fence's safety property -- Schneider's reference-prefix regexes (^A9N,
# ^(LV5|C\d), ^LAE ...) only ever see Schneider rows, so an ABB/Siemens
# 'C...' reference can never spuriously match a ComPact-style rule.


def load_catalogs(master):
    """-> {brand: [catalog rows]}, superseded rows dropped."""
    cats = defaultdict(list)
    for r in PL.read_sheet(master, "catalog"):
        if str(r.get("superseded")) == "True":
            continue
        b = str(r.get("brand") or "").strip().upper()
        if b:
            cats[b].append(r)
    return dict(cats)


def load_adders(master):
    return PL.read_sheet(master, "adders")


# A trailing order code in an ingested description: '... | OC 1SDA066799R1'.
# Ingest stores the printed catalog reference there for brands (like ABB)
# whose human-readable type string is the `model` -- this is the runtime
# bridge from a BOM's printed ref to the master row. The master itself is
# never modified here.
_OC_TAIL_RE = re.compile(r"\|\s*OC\s+([A-Z0-9][A-Z0-9\-\./]*)\s*$", re.I)


def build_brand_indexes(rows):
    """One brand's rows -> (order_code_index, model_norm_index)."""
    oc, models = {}, {}
    for r in rows:
        mn = str(r.get("model_norm") or "")
        if mn:
            models.setdefault(mn, []).append(r)
        m = _OC_TAIL_RE.search(str(r.get("description") or ""))
        if m:
            oc.setdefault(PL.norm_model(m.group(1)), []).append(r)
    return oc, models


def build_context(master):
    """Everything price_row needs, loaded once: catalog slices, per-brand
    indexes, the adders and the makes router. All of it from the master."""
    catalogs = load_catalogs(master)
    indexes = {b: build_brand_indexes(rows) for b, rows in catalogs.items()}
    return {
        "catalogs": catalogs,
        "oc": {b: ix[0] for b, ix in indexes.items()},
        "models": {b: ix[1] for b, ix in indexes.items()},
        "adders": load_adders(master),
        "makes_index": PL.build_makes_index(PL.read_sheet(master, "makes")),
        "ingestion_log": PL.read_sheet(master, "ingestion_log"),
    }


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _frames(row):
    f = row.get("frame")
    return set(str(f).split("|")) if f else set()


def leaf_desc(row):
    """The catalog row's OWN label, without the section heading above it.

    'Spreaders & Phase Barriers | Spreaders (Set of 4) 4P' -> 'Spreaders (Set of
    4) 4P'. Without this, the shared heading makes every spreader match the
    phase-barrier rule and vice versa.
    """
    return str(row.get("description") or "").split("|")[-1].strip()


# --------------------------------------------------------------------------
# The rule-based resolver (brand-neutral machinery; the RULES come from the
# routed brand's profile)
# --------------------------------------------------------------------------
def resolve(item_type, spec, parent, catalog, adders, profile):
    """-> dict(model, mrp, conf, remark)."""
    blank = {"model": "", "mrp": None, "conf": 0, "remark": ""}

    # ACBs are compositional and get their own path (Schneider only).
    if item_type == "ACB" and profile.get("acb_resolver"):
        return profile["acb_resolver"](spec, catalog, adders)

    unpriceable = profile.get("unpriceable") or {}
    if item_type in unpriceable:
        return dict(blank, remark=f"{unpriceable[item_type]} - REVIEW")

    rule = (profile.get("rules") or {}).get(item_type)
    if not rule:
        return dict(blank, remark=f"no catalog rule for {item_type} - REVIEW")

    cands = catalog

    if rule.get("model_re"):
        rx = re.compile(rule["model_re"], re.I)
        cands = [c for c in cands if rx.match(str(c.get("model_norm") or ""))]
    # desc_re searches the whole description (the part name usually lives in the
    # section heading: 'Under Voltage Release (MN) | 380/480 V AC').
    if rule.get("desc_re"):
        rx = re.compile(rule["desc_re"], re.I)
        cands = [c for c in cands
                 if rx.search(str(c.get("description") or "")
                              + " " + str(c.get("col_label") or ""))]
    # leaf_re searches only the row's own label -- needed where one heading
    # covers two different parts ('Spreaders & Phase Barriers').
    if rule.get("leaf_re"):
        rx = re.compile(rule["leaf_re"], re.I)
        cands = [c for c in cands if rx.search(leaf_desc(c))]
    if rule.get("exclude_re"):
        rx = re.compile(rule["exclude_re"], re.I)
        cands = [c for c in cands if not rx.search(leaf_desc(c))]

    # ACB accessories and MCCB accessories are different parts entirely.
    if rule.get("parent_family") and parent:
        fam_re = (profile["acb_family_re"] if parent["item_type"] == "ACB"
                  else profile["mccb_family_re"])
        cands = [c for c in cands if fam_re.search(str(c.get("family") or ""))]

    # The accessory's model is a step function of the parent breaker's frame.
    # The frame is computed HERE, per brand -- the walker only records the
    # parent's brand-neutral facts (an anchor-supplied parent may carry a
    # ready-made frame).
    if rule.get("parent_frame"):
        pf = parent and (parent.get("frame") or profile["parent_frame"](parent))
        if not pf:
            return dict(blank, conf=0,
                        remark="accessory with no spec of its own and no parent "
                               "breaker found in this feeder - REVIEW")
        cands = [c for c in cands if pf in _frames(c)]

    for f in rule.get("match", []):
        want = spec.get(f)
        if want is None:
            continue
        cands = [c for c in cands
                 if PL.norm_num(c.get(f)) == PL.norm_num(want)]

    if rule.get("voltage"):
        cands = [c for c in cands
                 if voltage_ok(str(c.get("description") or ""), spec.get("voltage"))]

    if rule.get("contacts") and spec.get("contacts"):
        want = spec["contacts"].replace("+", r"\s*\+\s*")
        want = want.replace("NO", r"\s*NO").replace("NC", r"\s*NC")
        rx = re.compile(want.replace(" ", r"\s*"), re.I)
        narrowed = [c for c in cands
                    if rx.search(str(c.get("description") or "").replace(" ", ""))
                    or rx.search(str(c.get("description") or ""))]
        cands = narrowed or cands

    priced = [c for c in cands if _num(c.get("mrp"))]

    if not cands:
        return dict(blank, conf=0,
                    remark=f"no matching {profile['display']} part in the "
                           "ingested price list - REVIEW")

    if not priced:
        c = cands[0]
        return dict(blank, model=c["model"], mrp=None, conf=40,
                    remark=f"{c['model']} is listed on p{c['source_page']} but "
                           f"this price list does not price it "
                           f"({c.get('notes') or 'On Request'}) - REVIEW")

    if len(priced) == 1:
        c = priced[0]
        return {"model": c["model"], "mrp": _num(c["mrp"]), "conf": 100,
                "remark": f"exact spec match, p{c['source_page']}"}

    # Several real parts fit the stated spec. If they all cost the same, the
    # price is safe even though the reference is not.
    uniq = {PL.norm_num(c["mrp"]) for c in priced}
    if len(uniq) == 1:
        c = priced[0]
        alts = ", ".join(sorted({str(x["model"]) for x in priced}))
        return {"model": c["model"], "mrp": _num(c["mrp"]), "conf": 75,
                "remark": f"{len(priced)} variants fit this spec, all same price: "
                          f"{alts} - confirm the reference"}

    # A documented domain default can break the tie (adjustable vs fixed
    # overload). Applying it is stated in the remark so it can be overruled.
    pref = rule.get("prefer")
    if pref:
        want = spec.get(pref) or rule.get("prefer_default")
        narrowed = [c for c in priced if str(c.get(pref) or "") == str(want)]
        if len(narrowed) == 1:
            c = narrowed[0]
            other = [x for x in priced if x is not c]
            alts = "; ".join(f"{x['model']}={_num(x['mrp']):,.0f}" for x in other[:3])
            assumed = "" if spec.get(pref) else " (assumed - the BOM does not say)"
            return {"model": c["model"], "mrp": _num(c["mrp"]), "conf": 90,
                    "remark": f"p{c['source_page']}, {pref}={want}{assumed}. "
                              f"Other variants of this spec: {alts}"}
        if narrowed:
            priced = narrowed

    # Still ambiguous. Propose the closest candidate anyway -- a proposal with a
    # stated confidence is more useful to a reviewer than a blank cell -- but say
    # plainly that the spec does not pin the part down.
    priced.sort(key=lambda c: _num(c["mrp"]))
    c = priced[0]
    alts = "; ".join(f"{x['model']}={_num(x['mrp']):,.0f}" for x in priced[:4])
    return {"model": c["model"], "mrp": _num(c["mrp"]), "conf": 50,
            "remark": f"spec matches {len(priced)} parts at different prices "
                      f"({alts}) - proposing the first; CONFIRM which is wanted"}


# --------------------------------------------------------------------------
# The generic ladder -- any ingested brand without a hand-built profile.
# Order-code lookup -> type-string match -> spec-field match, master only.
# --------------------------------------------------------------------------
# A word (or run of joined words) that could be a printed model / reference:
# must contain a digit, and pure numbers / spec fragments are skipped.
_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-\./_]*")
_SPECISH_RE = re.compile(
    r"^\d+(\.\d+)?(A|V|KA|KW|KVA|HZ|MM|SQMM|NOS?|NC|P|AMPS?|VA)?$"
    r"|^\d+[-/]\d+V?$", re.I)


def _model_tokens(*texts):
    """Candidate model strings from the sheet's MODEL/DESCRIPTION cells:
    single words and 2-3 word runs, longest first, digits required."""
    singles, grams = [], []
    for text in texts:
        words = _WORD_RE.findall(str(text or ""))
        for i, w in enumerate(words):
            if any(ch.isdigit() for ch in w) and not _SPECISH_RE.match(w):
                singles.append(w)
                for n in (2, 3):
                    run = words[i:i + n]
                    if len(run) == n:
                        grams.append(" ".join(run))
    # longest first so 'SB201 M-C6' wins over the bare 'SB201' prefix try
    seen, out = set(), []
    for t in sorted(grams, key=len, reverse=True) + singles:
        k = PL.norm_model(t)
        if len(k) >= 4 and k not in seen:
            seen.add(k)
            out.append(t)
    return out


def _tiered_pick(cands, profile, how):
    """The shared confidence tail: one priced row -> 100 (capped by `how`),
    same-price variants -> 75, ambiguous -> 50 cheapest, unpriced -> 40."""
    blank = {"model": "", "mrp": None, "conf": 0, "remark": ""}
    cap, via = how["cap"], how["via"]
    priced = [c for c in cands if _num(c.get("mrp"))]
    if not priced:
        c = cands[0]
        return dict(blank, model=c["model"], mrp=None, conf=40,
                    remark=f"{c['model']} is listed on p{c['source_page']} but "
                           f"this price list does not price it "
                           f"({c.get('notes') or 'On Request'}) - REVIEW")
    if len(priced) == 1 or len({PL.norm_num(c["mrp"]) for c in priced}) == 1:
        c = priced[0]
        conf = min(100 if len(priced) == 1 else 75, cap)
        alts = ("" if len(priced) == 1 else
                " - variants same price: "
                + ", ".join(sorted({str(x["model"]) for x in priced})))
        res = {"model": c["model"], "mrp": _num(c["mrp"]), "conf": conf,
               "remark": f"{via}, p{c['source_page']}{alts}"}
        return _uom_cap(res, c)
    priced.sort(key=lambda c: _num(c["mrp"]))
    c = priced[0]
    alts = "; ".join(f"{x['model']}={_num(x['mrp']):,.0f}" for x in priced[:4])
    res = {"model": c["model"], "mrp": _num(c["mrp"]), "conf": min(50, cap),
           "remark": f"{via}; {len(priced)} parts fit at different prices "
                     f"({alts}) - proposing the first; CONFIRM which is wanted"}
    return _uom_cap(res, c)


def _uom_cap(res, row):
    """A row priced per kVAr (SUBODHAN/EPCOS capacitor lists) is not a
    per-unit MRP -- keep the proposal but cap it and say why."""
    uom = str(row.get("uom") or "").upper()
    if "KVAR" in uom:
        res["conf"] = min(res["conf"], 50)
        res["remark"] += (f" | NOTE: rate is per kVAr ({row.get('uom')}), "
                          "not per unit - quantity basis differs, convert "
                          "before totalling")
    return res


def resolve_generic(item_type, payload, catalog, oc_index, model_index,
                    profile):
    """-> dict(model, mrp, conf, remark). Master-data only, propose-don't-
    assert: spec-only picks are capped, everything states its evidence."""
    blank = {"model": "", "mrp": None, "conf": 0, "remark": ""}
    display = profile["display"]

    unpriceable = profile.get("unpriceable") or {}
    if item_type in unpriceable:
        return dict(blank, remark=f"{unpriceable[item_type]} - REVIEW")

    # Evidence comes from ITEM/DESCRIPTION only. The sheet's own MODEL cell
    # is deliberately NOT used: on a re-run it holds OUR previous fill, and
    # feeding it back would inflate a 50% proposal into a 100% "stated in
    # the BOM" -- a confidence loop. (--validate still compares against it.)
    tokens = _model_tokens(payload.get("desc"), payload.get("item"))

    # 1. An order code printed in the BOM is the strongest evidence there is.
    for t in tokens:
        rows = oc_index.get(PL.norm_model(t))
        if rows:
            return _tiered_pick(rows, profile,
                                {"cap": 100,
                                 "via": f"order code {t} printed in the BOM"})

    # 2. The brand's own type designation ('MS132-32', 'SB201 M-C6', 'XT5 630')
    #    stated in the MODEL/DESCRIPTION cell.
    for t in tokens:
        rows, method = PL.match_model(t, model_index)
        if rows:
            cap = 100 if method == "exact" else 90
            via = (f"type {t} stated in the BOM"
                   + ("" if method == "exact"
                      else f" (unique prefix of {rows[0]['model']})"))
            return _tiered_pick(rows, profile, {"cap": cap, "via": via})

    # 2b. A stated type that prefixes a SMALL family of references (UMC100.3
    #     -> UMC100.3 DC / UC): propose from the family at low confidence
    #     rather than failing silently. Bounded, so a generic fragment can
    #     never fan out over half the catalog.
    for t in tokens:
        key = PL.norm_model(t)
        if len(key) < 6:
            continue
        hits = [k for k in model_index if k.startswith(key)]
        if 1 < len(hits) <= 6:
            rows = [r for k in hits for r in model_index[k]]
            return _tiered_pick(
                rows, profile,
                {"cap": 50,
                 "via": f"type {t} matches {len(hits)} references - variant "
                        "not stated in the BOM"})

    # 3. Spec fields alone, scoped to the right KIND of part. Vision-ingested
    #    spec columns are trusted less than a printed reference: cap 90.
    spec = payload["spec"]
    hint = (profile.get("type_hints") or {}).get(item_type)
    if hint and spec.get("rating_a") is not None:
        rx = re.compile(hint, re.I)
        cands = [c for c in catalog
                 if rx.search(" ".join(str(c.get(k) or "") for k in
                                       ("family", "price_list", "description",
                                        "col_label")))]
        for f in ("rating_a", "poles", "icu_ka", "trip_type", "curve"):
            want = spec.get(f)
            if want is None:
                continue
            cands = [c for c in cands
                     if PL.norm_num(c.get(f)) == PL.norm_num(want)]
        if cands:
            return _tiered_pick(
                cands, profile,
                {"cap": 90,
                 "via": "resolved by spec only - confirm the type"})

    return dict(blank, conf=0,
                remark=f"no matching {display} part in the ingested price "
                       "list - REVIEW")


# --------------------------------------------------------------------------
# Sheet walking
# --------------------------------------------------------------------------
HEADER_LABELS = {
    "item": re.compile(r"^ITEM\s*DESCRIPTION$", re.I),
    "desc": re.compile(r"^DESCRIPTION$", re.I),
    "make": re.compile(r"^MAKE$", re.I),
    "model": re.compile(r"^MODEL$", re.I),
    "mrp": re.compile(r"^MRP$", re.I),
    "sr": re.compile(r"^SR\.?\s*NO\.?$", re.I),
}


def find_header(grid, scan=25):
    """Locate the header row by LABEL, never by row number.

    Requires ITEM DESCRIPTION *and* DESCRIPTION together, which is what stops the
    discount table in rows 1-13 from matching.
    """
    for r in range(min(scan, len(grid))):
        cols = {}
        for c, cell in enumerate(grid[r]):
            t = PL.norm_text(cell)
            for key, rx in HEADER_LABELS.items():
                if key not in cols and rx.match(t):
                    cols[key] = c
        if "item" in cols and "desc" in cols:
            return r, cols
    return None, None


SECTION_RE = re.compile(r"^(INCOMER|OUTGOING FEEDER|MISC\.?\s*ITEMS?)", re.I)
# A feeder header names its device: '5000A FP ACB', '630A FP MCCB'.
FEEDER_RE = re.compile(r"\b(ACB|MCCB|MCB)\b", re.I)


def walk(grid, hrow, cols):
    """Yield (row_index, kind, payload) maintaining section / feeder / parent."""
    section = feeder = None
    parent = None
    for r in range(hrow + 1, len(grid)):
        row = grid[r]

        def cell(key):
            c = cols.get(key)
            return (row[c].strip() if c is not None and c < len(row) else "")

        item, desc, make = cell("item"), cell("desc"), cell("make")
        mrp_txt = cell("mrp")

        if not item and not desc:
            continue

        # A row with an item name but no make and no price is a header, not a part.
        is_header = not make and not mrp_txt

        if is_header:
            if SECTION_RE.match(PL.norm_text(item)):
                section = PL.norm_text(item)
                continue
            if FEEDER_RE.search(item):
                feeder = item.strip()
                # New feeder block -> the previous block's breaker no longer
                # applies. Reset, then let the block's own breaker row set it.
                parent = None
                yield r, "feeder", {"feeder": feeder, "section": section}
                continue
            continue

        itype, excl = PL.classify_item(item)
        spec = PL.parse_spec(desc)

        # The breaker row of this feeder block becomes the parent for every
        # accessory below it. Its OWN spec wins over the feeder header text --
        # PCC:173 is headed '500A FP MCCB' but carries a 630A device.
        # Only the brand-neutral facts are recorded; the frame band is a
        # BRAND-specific step function, computed by the routed profile at
        # price time.
        if itype in ("ACB", "MCCB"):
            parent = {
                "item_type": itype,
                "spec": spec,
                "row": r,
            }
        elif parent is None and feeder:
            # Accessory seen before its breaker (or the breaker row is missing):
            # fall back to the feeder header text.
            fspec = PL.parse_spec(feeder)
            ftype = "ACB" if re.search(r"\bACB\b", feeder, re.I) else "MCCB"
            if fspec.get("rating_a"):
                parent = {
                    "item_type": ftype,
                    "spec": fspec,
                    "row": r,
                    "from_header": True,
                }

        yield r, "item", {
            "item": item, "desc": desc, "make": make, "mrp_txt": mrp_txt,
            "item_type": itype, "exclusion": excl, "spec": spec,
            "parent": parent, "feeder": feeder, "section": section,
            "sheet_model": cell("model"),
        }


def route_make(payload, ctx):
    """MAKE cell -> (brand or None, n/a-remark or None).

    The brand is the first candidate that actually has catalog rows. A named
    make with no ingested list, an unmapped make, and the REPUTED/STD
    placeholders each get their own honest N/A. An EMPTY make falls back to
    the item-type taxonomy -- the behaviour a sheet with no MAKE column
    always had (and what the golden anchors exercise).
    """
    make_txt = payload["make"].strip()
    r = PL.resolve_make(make_txt, ctx["makes_index"])
    real = [c for c in r["candidates"] if c not in r["placeholders"]]

    if real:
        for c in real:
            if ctx["catalogs"].get(c):
                return c, None
        return None, (f"{make_txt} - no price list ingested for this make")
    if r["placeholders"]:
        return None, (f"{make_txt} is a procurement placeholder - no model "
                      "may be emitted; make to be finalised at purchase")
    if make_txt:
        return None, (f"{make_txt} - no price list ingested for this make")

    # Empty MAKE cell: the item-type taxonomy decides, exactly as before.
    if PL.is_schneider_item(payload["item_type"]):
        return "SCHNEIDER", None
    return None, ("non-Schneider item - no price list ingested for this make")


def price_row(payload, ctx):
    """-> (model, mrp, confidence, remark)."""
    itype = payload["item_type"]

    if payload["exclusion"]:
        return "", None, "N/A", f"not a priced item: {payload['exclusion']}"

    brand, na_remark = route_make(payload, ctx)
    if brand is None:
        return "", None, "N/A", na_remark

    if INBUILT_RE.match(payload["desc"]):
        return "", 0, "100%", "supplied inbuilt with the breaker - no extra cost"

    profile = BP.get_profile(brand)
    catalog = ctx["catalogs"][brand]
    if profile["kind"] == "schneider":
        # The Schneider list carries switchgear only (breakers, contactors,
        # their accessories). A SCHNEIDER-marked meter/CT/LED is out of the
        # ingested list's scope -- the same N/A the type gate always gave it.
        if not PL.is_schneider_item(itype):
            who = payload["make"].strip() or "non-Schneider"
            return "", None, "N/A", (
                f"{who} item - no price list ingested covers this item type "
                f"for Schneider")
        res = resolve(itype, payload["spec"], payload["parent"], catalog,
                      ctx["adders"], profile)
    else:
        res = resolve_generic(itype, payload, catalog,
                              ctx["oc"].get(brand, {}),
                              ctx["models"].get(brand, {}), profile)

    conf = res["conf"]
    remark = res["remark"]

    # The BOM contradicted itself about the trip unit. We resolved it toward the
    # electronic unit (only that can do LSIG), but the reviewer must be told --
    # this is the kind of thing that quietly buys the wrong breaker.
    if payload["spec"].get("trip_conflict"):
        conf = min(conf, 75)
        remark += (" | NOTE: the description says both 'TM BASED' and 'LSIG', "
                   "which are contradictory - LSIG needs an electronic trip "
                   "unit, so the electronic variant was chosen. Confirm.")

    if payload["parent"] and payload["parent"].get("from_header") and \
            (profile.get("rules") or {}).get(itype, {}).get("parent_frame"):
        conf = min(conf, 60)
        remark += (" | parent breaker inferred from the feeder header text, "
                   "not from a breaker row")

    # Always hand back the proposal we actually derived. A reviewer can act on
    # "here is my best candidate, I am 40% sure, here is exactly why" -- they can
    # do nothing with an empty cell. The confidence and the remark carry the
    # doubt; blanking would just hide the work. Nothing found still means blank.
    return (res["model"], res["mrp"],
            f"{conf}%" if conf else "REVIEW", remark)


# --------------------------------------------------------------------------
# Anchor checks (Gate 2)
# --------------------------------------------------------------------------
def run_anchor_checks(ctx):
    """Golden (input -> expected) assertions, printed PASS/FAIL every run.
    Grouped per brand; every brand's set must pass."""
    def P(item, desc, parent=None, make=""):
        itype, excl = PL.classify_item(item)
        pay = {"item": item, "desc": desc, "make": make, "mrp_txt": "",
               "item_type": itype, "exclusion": excl,
               "spec": PL.parse_spec(desc), "parent": parent,
               "feeder": None, "section": None, "sheet_model": ""}
        return price_row(pay, ctx)

    def mccb(rating):
        return {"item_type": "MCCB", "spec": PL.parse_spec(f"{rating}A"),
                "frame": PL.frame_band(rating), "row": 0}

    schneider_checks = [
        ("CONTROL MCB 6A SP 10kA C -> A9N1P06CGN",
         P("CONTROL MCB", "6A, SP, 10 kA, C CURVE"),
         lambda m, p, c, r: m == "A9N1P06CGN" and c == "100%"),
        ("MCB FOR UV 10A DP 10kA C -> A9N2P10CGN (the 'FOR X' suffix is context)",
         P("MCB FOR UV", "10A, DP,10 kA, C CURVE"),
         lambda m, p, c, r: m == "A9N2P10CGN"),
        # The adjustable-overload variant, not the cheaper LV525343FT 'fixed
        # thermal' one. Same rating/poles/kA/trip - only the Ir setting differs.
        ("MCCB 250A FP 36kA TM -> LV525343 (adjustable, not the ...FT fixed)",
         P("MCCB", "250A, FP, 36 KA, TM BASED, WITH O/L & S/C"),
         lambda m, p, c, r: m == "LV525343" and p == 53380),
        ("MCCB 125A TP 25kA TM -> LV516302 (not LV516302FT)",
         P("MCCB", "125A, TP, 25 KA, TM BASED"),
         lambda m, p, c, r: m == "LV516302"),
        ("MCCB explicitly 'FIXED THERMAL' -> the ...FT variant instead",
         P("MCCB", "250A, FP, 36 KA, TM BASED, FIXED THERMAL"),
         lambda m, p, c, r: m == "LV525343FT"),
        ("ROTARY HANDLE, blank desc, parent 250A MCCB -> LV429338_IN",
         P("EXTENDED ROTARY HANDLE", "", mccb(250)),
         lambda m, p, c, r: m == "LV429338_IN" and p == 3300),
        ("ROTARY HANDLE, blank desc, parent 630A MCCB -> LV432598_IN "
         "(different frame, different part)",
         P("EXTENDED ROTARY HANDLE", "", mccb(630)),
         lambda m, p, c, r: m == "LV432598_IN" and p == 5870),
        ("SPREADER LINK FP, parent 250A MCCB -> LV431564 (not 32493)",
         P("SPREADER LINK", "FP", mccb(250)),
         lambda m, p, c, r: m == "LV431564"),
        ("SPREADER LINK FP, parent 630A MCCB -> 32493 (not LV431564)",
         P("SPREADER LINK", "FP", mccb(630)),
         lambda m, p, c, r: m == "32493"),
        ("500A feeder rounds UP to the 630A frame (PCC:173 fitted a 630A device)",
         P("EXTENDED ROTARY HANDLE", "", mccb(500)),
         lambda m, p, c, r: m == "LV432598_IN"),
        # MCC:185 says 'TM BASED, WITH LSIG PROTECTION' -- contradictory. LSIG
        # requires an electronic trip unit, so LV540630 (electronic) is right and
        # LV540309 (thermal-magnetic) is wrong, but the row must be flagged.
        ("MCCB 400A FP 36kA 'TM BASED, WITH LSIG' -> LV540630 (electronic wins), "
         "capped at 75% with the contradiction called out",
         P("MCCB", "400A, FP, 36 KA, TM BASED, WITH LSIG PROTECTION"),
         lambda m, p, c, r: m == "LV540630" and c == "75%" and "contradictory" in r),
        ("PHASE BARRIER, parent 630A MCCB -> LV432570 (not a spreader: the two "
         "share one section heading)",
         P("PHASE BARRIER", "SET OF 6", mccb(630)),
         lambda m, p, c, r: m == "LV432570" and p == 1550),
        ("AUXILIARY CONTACT, parent 630A MCCB -> 29450 (not the LV429451 "
         "SDE adapter, not the 29452 low-level variant)",
         P("AUXILIARY CONTACT", "FOR ON, OFF & TRIP", mccb(630)),
         lambda m, p, c, r: m == "29450" and p == 1640),
        ("POWER CONTACTOR -> no price invented; remark names the missing range",
         P("POWER CONTACTOR", "32A, 230V AC"),
         lambda m, p, c, r: m == "" and p is None and "LC1E" in r),
        ("UV RELEASE 415V under an ACB -> 33673 @ 14,430 (the PDF price)",
         P("UV RELEASE", "415V AC",
           {"item_type": "ACB", "spec": {}, "frame": "ENW2", "row": 0}),
         lambda m, p, c, r: m == "33673" and p == 14430),
        ("MOTOR MECHNISM (sic) / INBUILT -> no model, zero cost, 100%",
         P("MOTOR MECHNISM - MCH", "INBUILT"),
         lambda m, p, c, r: m == "" and p == 0 and c == "100%"),
        ("LED INDICATION (U+2010 dash) -> N/A, non-Schneider",
         P("LED INDICATION ‐ ON", "GREEN, 230V AC"),
         lambda m, p, c, r: c == "N/A" and "no price list" in r),
        ("BB LABOUR -> N/A, not a priced item",
         P("BB LABOUR", ""),
         lambda m, p, c, r: c == "N/A" and "labour" in r),
        # 1250A 4P draw-out electrical = ENW212N4NW6S @ 739,570, plus the
        # published 13,930 adder for the 6A metering trip unit the BOM implies.
        ("ACB 1250A FP EDO -> ENW212N4NW6A composed from base + 6A adder",
         P("ACB", "1250A, FP, 66 KA, EDO TYPE, WITH O/C, S/C & E/F"),
         lambda m, p, c, r: (m == "ENW212N4NW6A" and p == 739570 + 13930
                             and c == "40%" and "WARNING" in r)),
    ]

    # ABB goes through the generic ladder. Anchors pinned against the master
    # (ABB EP book W.E.F. 10-Feb-2026) and the IMCC client BOM's printed refs.
    abb_checks = [
        ("MPCB via printed order code 1SAM350000R1010 -> MS132-10 @ 9,780",
         P("MPCB", "8-12A, 100 KA, MS132 - 1SAM350000R1010", make="ABB"),
         lambda m, p, c, r: m == "MS132-10" and p == 9780 and c == "100%"
         and "order code" in r),
        ("CONTROL MCB via order code 1SYS271012R0064 -> SB201 M-C6 @ 440",
         P("CONTROL MCB", "6A, SP, C CURVE - 1SYS271012R0064", make="ABB"),
         lambda m, p, c, r: m == "SB201 M-C6" and p == 440 and c == "100%"),
        ("AUX CONTACTOR type NX22E stated -> exact @ 1,830",
         P("AUXILIARY CONTACTOR", "2 NO + 2 NC, 230V AC - NX22E", make="ABB"),
         lambda m, p, c, r: m == "NX22E" and p == 1830 and c == "100%"),
        ("POWER CONTACTOR type A26-30-10 stated -> exact @ 3,680",
         P("POWER CONTACTOR", "26A, 1 NO , 230V AC - A26-30-10", make="ABB"),
         lambda m, p, c, r: m == "A26-30-10" and p == 3680 and c == "100%"),
        ("MPCB type MS132-32 stated -> exact @ 22,340",
         P("MPCB", "25-32A, 100 KA , MS132-32", make="ABB"),
         lambda m, p, c, r: m == "MS132-32" and p == 22340 and c == "100%"),
        ("CONTROL MCB by spec alone -> an SB20x proposal, capped, CONFIRM",
         P("CONTROL MCB", "6A, DP, 10 KA, C CURVE", make="ABB"),
         lambda m, p, c, r: m.startswith("SB20") and c in ("50%", "90%")),
        ("EIU32.0 is listed but 'Upon Request' -> model, no price, 40%",
         P("PROTOCOL CONVERTER ETHERNET", "EIU32.0", make="ABB"),
         lambda m, p, c, r: m == "EIU32.0" and p is None and c == "40%"),
        ("UMC100.3 DC is listed but unpriced -> model, no price, 40%",
         P("IMCC", "UMC100.3 DC", make="ABB"),
         lambda m, p, c, r: m == "UMC100.3 DC" and p is None and c == "40%"),
        ("ABB ACB -> REVIEW naming the Emax gap (not a silent no-match)",
         P("ACB", "1000A, TP, EDO TYPE", make="ABB"),
         lambda m, p, c, r: m == "" and c == "REVIEW" and "Emax" in r),
        ("MCCB 400A 4P XT5 stated -> an XT5 proposal (variant needs CONFIRM)",
         P("MCCB", "400A, 4P, 36 KA, EKIP TOUCH LSIG, TYPE: XT5 630",
           make="ABB"),
         lambda m, p, c, r: m.startswith("XT5") and c in ("50%", "75%", "90%")),
    ]

    # MAKE routing itself, brand-neutral.
    routing_checks = [
        ("TEKNIC -> N/A, no price list ingested",
         P("LED INDICATION - ON", "RED, 230V AC", make="TEKNIC"),
         lambda m, p, c, r: c == "N/A" and "no price list" in r),
        ("REPUTED -> placeholder, no model may be emitted",
         P("CONTROL TRANSFORMER", "415/230V, 2 KVA", make="REPUTED"),
         lambda m, p, c, r: m == "" and c == "N/A" and "placeholder" in r),
        ("REPUTE (sic, house typo) -> the same placeholder",
         P("CONTROL TRANSFORMER", "2 KVA", make="REPUTE"),
         lambda m, p, c, r: c == "N/A" and "placeholder" in r),
        ("compound 'SCHNEIDER/ SECURE/REPUTED' routes to SCHNEIDER",
         P("MCB", "6A, SP, 10 kA, C CURVE", make="SCHNEIDER/ SECURE/REPUTED"),
         lambda m, p, c, r: m == "A9N1P06CGN" and c == "100%"),
        ("unmapped make named verbatim, never guessed",
         P("INPUT CHOKE", "", make="CHOKE"),
         lambda m, p, c, r: c == "N/A" and "CHOKE" in r),
        ("SECURE/ELMEASURE -> N/A until its list is ingested",
         P("DIGITAL AMP METER - 3 PHASE", "", make="SECURE/ELMEASURE"),
         lambda m, p, c, r: c == "N/A" and "no price list" in r),
    ]

    groups = [("SCHNEIDER", schneider_checks), ("ABB", abb_checks),
              ("ROUTING", routing_checks)]

    print("\n=== GATE 2: anchor checks ===")
    all_ok = True
    for brand, checks in groups:
        passed = 0
        print(f"  -- {brand} --")
        for label, val, fn in checks:
            m, p, c, r = val
            ok = False
            try:
                ok = bool(fn(m, p, c, r))
            except Exception:
                ok = False
            passed += ok
            got = f"model={m!r} mrp={p} conf={c}"
            print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
            if not ok:
                print(f"          got {got}\n          remark: {r[:110]}")
        print(f"  {passed}/{len(checks)} {brand} anchors pass")
        all_ok = all_ok and passed == len(checks)
    return all_ok


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def col_letter(n):
    s = ""
    while n >= 0:
        s = chr(n % 26 + 65) + s
        n = n // 26 - 1
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet", help="Google Sheet url/id, or a path to an .xlsx")
    ap.add_argument("master")
    ap.add_argument("--tabs", default="auto",
                    help="comma-separated tab names, or 'auto' to take every "
                         "tab that has an ITEM DESCRIPTION header")
    ap.add_argument("--no-fill-native", action="store_true",
                    help="never write into the sheet's own MODEL/MRP columns, "
                         "even when they are empty")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--validate", action="store_true",
                    help="also write Model match? / MRP diff vs the human values")
    ap.add_argument("--service-account")
    ap.add_argument("--report")
    ap.add_argument("--anchors-only", action="store_true")
    ap.add_argument("--no-format", action="store_true",
                    help="write the values but skip the styling pass")
    args = ap.parse_args()

    ctx = build_context(args.master)
    for b in sorted(ctx["catalogs"]):
        rows = ctx["catalogs"][b]
        priced_n = sum(1 for c in rows if _num(c.get("mrp")))
        print(f"catalog: {len(rows)} {b} parts ({priced_n} priced)")
    print(f"adders: {len(ctx['adders'])} rules; "
          f"makes routed: {len(ctx['makes_index'])} tokens")

    anchors_ok = run_anchor_checks(ctx)
    if args.anchors_only:
        return 0 if anchors_ok else 1

    book = sheetbackend.open_book(args.sheet, args.service_account)
    if args.tabs.strip().lower() == "auto":
        # Every tab that has an ITEM DESCRIPTION header is a BOM tab. The -GA
        # drawings and TOTAL summaries have none, so they exclude themselves --
        # no name list to keep in step with the customer's tab naming.
        tabs = [t for t in book.tab_names()
                if find_header(book.read_grid(t))[0] is not None]
        print(f"tabs (auto): {', '.join(tabs) or '(none found)'}")
    else:
        tabs = [t.strip() for t in args.tabs.split(",") if t.strip()]

    stats = defaultdict(int)
    make_stats = defaultdict(lambda: defaultdict(int))
    written = []
    cat_line = ", ".join(f"{b} {len(rows)}"
                         for b, rows in sorted(ctx["catalogs"].items()))
    lists_used = "; ".join(
        f"{r.get('brand')} W.E.F. {r.get('effective_date')}"
        for r in ctx["ingestion_log"] if r.get("brand"))
    report = [f"# Panel pricing run - {date.today()}", ""]
    report.append(f"Sheet: `{book.title}`  \nMaster: `{os.path.basename(args.master)}`"
                  f"  \nCatalog rows by brand: {cat_line}"
                  f"  \nPrice lists: {lists_used}\n")

    for tab in tabs:
        grid = book.read_grid(tab)
        hrow, cols = find_header(grid)
        if hrow is None:
            print(f"  {tab}: no header row found, skipped")
            continue

        headers = OUT_COLS + (VALIDATE_COLS if args.validate else [])

        # Where do our columns go?
        #
        # If a previous run already put them here, OVERWRITE THEM IN PLACE. The
        # naive "append after the last used column" appends after our OWN last
        # run too, so every re-run would bolt on another copy of the block.
        hdr = grid[hrow]
        if OUT_COLS[0] in hdr:
            start = hdr.index(OUT_COLS[0])
        else:
            # First run: go past everything in use. Not past the HEADER row's
            # width -- cols M-U carry the team's block subtotals further down the
            # sheet, and the header row stops at L, so measuring the header alone
            # would overwrite them.
            start = max((len(r) for r in grid), default=0) + 1

        # Does the sheet have its own MODEL / MRP columns, and are they empty?
        #
        # A sheet the team filled by hand must never be overwritten -- that is
        # why the derived block lives out past the last used column. But a sheet
        # that `panel-costing-build` produced has MODEL and MRP deliberately
        # blank, waiting for exactly this step, and leaving them blank while the
        # answer sits in a column at the far right is not "safe", it is useless.
        # So: fill them when they are empty, never when they are not.
        def col_is_empty(key):
            c = cols.get(key)
            if c is None:
                return False
            return not any(len(r) > c and str(r[c]).strip()
                           for r in grid[hrow + 1:])

        fill_native = (not args.no_fill_native
                       and col_is_empty("model") and col_is_empty("mrp"))
        if fill_native:
            print(f"  {tab}: MODEL and MRP are empty -> filling them in place")
        elif not args.no_fill_native and cols.get("model") is not None:
            print(f"  {tab}: MODEL/MRP already carry values -> left untouched")

        width = len(headers)
        out = [[""] * width for _ in range(len(grid))]
        out[hrow] = headers
        native = []

        n_items = 0
        rows_report = []
        for r, kind, pay in walk(grid, hrow, cols):
            if kind != "item":
                continue
            n_items += 1
            model, mrp, conf, remark = price_row(pay, ctx)
            row = [model, "" if mrp is None else mrp, conf, remark]

            # Per-make coverage: keyed on the ROUTED brand where one exists,
            # else the make text as written (trimmed), else the exclusion.
            if pay["exclusion"]:
                mk, outcome = "(excluded)", "excluded"
            else:
                brand, _ = route_make(pay, ctx)
                mk = brand or (pay["make"].strip()[:24] or "(blank)")
                if conf == "N/A":
                    outcome = ("placeholder" if "placeholder" in remark
                               else "no-price-list")
                elif conf == "REVIEW":
                    outcome = "REVIEW"
                elif conf == "40%":
                    outcome = "listed-unpriced"
                else:
                    outcome = "priced"
            make_stats[mk][outcome] += 1

            if args.validate:
                sheet_model = pay["sheet_model"].strip()
                sheet_mrp = PL.parse_money(pay["mrp_txt"])
                if conf == "N/A":
                    row += ["", ""]
                else:
                    same = (PL.norm_model(model) == PL.norm_model(sheet_model)
                            if model and sheet_model else "")
                    if not model or not sheet_model:
                        match = ""
                    else:
                        match = "YES" if same else "NO"
                    diff = ("" if mrp is None or sheet_mrp is None
                            else round(mrp - sheet_mrp, 2))
                    row += [match, diff]
                    if match == "YES":
                        stats["model_match"] += 1
                    elif match == "NO":
                        stats["model_mismatch"] += 1
                        rows_report.append(
                            f"| {tab}:{r + 1} | {pay['item'][:26]} | "
                            f"{sheet_model} | {model} | {conf} |")

            out[r] = row
            if fill_native:
                if model:
                    native.append((r + 1, cols["model"], model))
                if mrp is not None:
                    native.append((r + 1, cols["mrp"], mrp))
            stats[conf if conf in ("N/A", "REVIEW") else "priced"] += 1
            stats["total"] += 1

        print(f"  {tab}: header row {hrow + 1}, {n_items} item rows, "
              f"writing {width} cols at {col_letter(start)}"
              + (f" + {len(native)} cells into MODEL/MRP" if native else ""))

        if not args.dry_run:
            book.write_matrix_at(tab, out, start)
            book.write_cells(tab, native)
            written.append(tab)

        if rows_report:
            report.append(f"\n## {tab} - model mismatches vs the human sheet\n")
            report.append("| Row | Item | Human model | Derived model | Conf |")
            report.append("|---|---|---|---|---|")
            report += rows_report

    # Style the block we just wrote. This is part of writing, not a separate
    # chore: bare text in six unstyled columns is not a usable deliverable, and
    # leaving it to a follow-up script means it gets forgotten on the next sheet.
    if written and not args.no_format:
        print("\n=== styling the derived columns "
              "(cloned from each tab's own header/body format) ===")
        book.format(written)
    if written:
        book.save()             # a Google Sheet has already saved itself
        print(f"\n  -> {book.location()}")

    def make_table():
        lines = []
        order = sorted(make_stats,
                       key=lambda k: -sum(make_stats[k].values()))
        for mk in order:
            o = make_stats[mk]
            total = sum(o.values())
            bits = ", ".join(f"{v} {k}" for k, v in
                             sorted(o.items(), key=lambda kv: -kv[1]))
            lines.append(f"{mk}: {bits} (of {total})")
        return lines

    print("\n=== GATE 3: coverage ===")
    print(f"  total item rows : {stats['total']}")
    print(f"  priced          : {stats['priced']}")
    print(f"  REVIEW          : {stats['REVIEW']}")
    print(f"  N/A             : {stats['N/A']}")
    print("  per make:")
    for line in make_table():
        print(f"    {line}")
    if args.validate:
        tot = stats["model_match"] + stats["model_mismatch"]
        pct = 100 * stats["model_match"] / tot if tot else 0
        print(f"  model agrees with the human sheet: "
              f"{stats['model_match']}/{tot} ({pct:.0f}%)")

    report.append("\n## Summary\n")
    report.append(f"- item rows: {stats['total']}")
    report.append(f"- priced: {stats['priced']}")
    report.append(f"- REVIEW (needs a human): {stats['REVIEW']}")
    report.append(f"- N/A (no list / placeholder / fabrication): {stats['N/A']}")
    report.append("\n### Coverage by make\n")
    report.append("| Make | Outcomes |")
    report.append("|---|---|")
    for line in make_table():
        mk, _, rest = line.partition(": ")
        report.append(f"| {mk} | {rest} |")
    if args.report:
        os.makedirs(os.path.dirname(args.report), exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as f:
            f.write("\n".join(report) + "\n")
        print(f"  report -> {args.report}")

    return 0 if anchors_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
