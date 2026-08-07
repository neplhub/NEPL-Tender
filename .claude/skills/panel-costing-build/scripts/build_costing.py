"""Build a costing sheet from a feeder schedule + the kit master.

    python build_costing.py "<feeder-schedule.json>" "<kits dir | sheet id>" \
        [--sheet <existing sheet url/id>] [--folder <drive folder>] \
        [--preview] [--out-xlsx PATH] [--report PATH]

Fills ITEM DESCRIPTION, DESCRIPTION, MAKE, UNIT, QTY -- and a Confidence and a
Basis on every row. It never fills MODEL, MRP, discounts or totals: those are
`panel-boq-pricing`'s job, and the columns are left as empty headers so it can
chain straight on.

The two things it refuses to do:
  - guess a fault level (kA). The same 250A feeder appears at 25, 36 and 70 kA
    across the reference sheets, because kA is a property of the PANEL, not the
    feeder. A wrong kA is a wrong breaker.
  - invent a kit for a device it has never seen (the ATS case). It emits the
    block header with REVIEW instead.
"""
import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import costinglib as CL  # noqa: E402
import galib as GA  # noqa: E402  (verbatim copy of panel-ga-build's)
from learn_kits import is_dg  # noqa: E402

HEADERS = ["SR. NO.", "ITEM DESCRIPTION", "DESCRIPTION", "MAKE", "MODEL",
           "QTY.", "TOTAL QTY.", "UNIT", "MRP", "Disc", "Net Price",
           "Total in INR"]
EXTRA = ["Confidence", "Basis"]
HDR_ROW = 16          # the house layout: discounts 1-13, panel name 15, header 16
DISCOUNT_LABELS = [
    "MCCB", "MCCB PARTS", "SP-MCB", "MCB/RCCB/ELCB", "CAPACITOR/REACTOR",
    "CONTACTOR / OLR", "MPCB", "MFM", "METER (AM, VM, KWH, VAF, PFM)",
    "LED  INDICATION/P.B/SEL S/W", "RELAY (APFC)", "ELMEX", "RR/POLYCAB",
]

_PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")


# --------------------------------------------------------------------------
# Kit master
# --------------------------------------------------------------------------
TABS = ("kits", "kit_rules", "sizing", "kvar_stages", "tail_blocks", "archetypes")


def load_kits(src, service_account=None):
    """Load the kit master from a local JSON dir or a Google Sheet."""
    if os.path.isdir(src):
        out = {}
        for tab in TABS:
            p = os.path.join(src, f"{tab}.json")
            with open(p, encoding="utf-8") as fh:
                out[tab] = json.load(fh)
        return out
    import sheetio
    gc = sheetio.get_client(service_account)
    ss = gc.open_by_key(sheetio._SHEET_ID_RE.search(src).group(1)
                        if "/d/" in src else src)
    return {tab: sheetio.read_tab_records(ss, tab) for tab in TABS}


# A capacitor stage's parts scale with the STAGE SIZE and differ by FAMILY. The
# kit only supplies the row list and the house wording; the numbers come from
# kvar_stages. Without this, every stage gets the kit's modal parts -- a 5 kVAr
# stage would be fitted with a 60 kVAr contactor and a 33.1 kVAr can.
_NUM_RE = re.compile(r"\d+(?:\.\d+)?")
_VOLT3_RE = re.compile(r"\b\d{3}\s*V\b")


def restage(item, tmpl, rec):
    """Re-number one stage row from the kvar_stages record.

    ONLY the parts whose rating is a kVAr figure. The switching device and the
    power wire are already handled by the normal {rating_a} / {power_wire_sqmm}
    placeholders -- re-numbering them here as well corrupts them, because the
    template's first *digit* is then the '10' in '10 KA' (the placeholder itself
    has no digits), and a 63A stage MCB comes out as '63A, TP, 63 KA'.
    """
    def first_num(t, val):
        return _NUM_RE.sub(lambda m: CL.norm_num(val), t, count=1) if val else t

    if item == "CAPACITOR":
        t = first_num(tmpl, rec.get("can_kvar"))
        if rec.get("can_voltage"):
            t = _VOLT3_RE.sub(f"{rec['can_voltage']}V", t)
        return t
    if item == "REACTOR":
        return first_num(tmpl, rec.get("reactor_kvar"))
    if item == "CAPACITOR DUTY CONTACTOR":
        return first_num(tmpl, rec.get("contactor_kvar"))
    return tmpl


def stage_qty(item, rec, default):
    return {"CAPACITOR": rec.get("can_qty"),
            "REACTOR": rec.get("reactor_qty"),
            "CAPACITOR DUTY CONTACTOR": rec.get("contactor_qty")}.get(item) \
        or default


def fault_ka(params, role, rating_a):
    """Resolve the breaking capacity for one feeder, or None.

    Accepts a scalar (one kA for the whole panel) or a list of bands, because
    real panels use both: BOQ-1 runs its 320A incomer at 36 kA and its outgoings
    at 25, while BOQ-3's PCC runs 800A at 50 kA and 400-630A at 36.
    Returning None is a valid answer -- it becomes a REVIEW, not a guess.
    """
    fl = (params or {}).get("fault_level_ka")
    if fl is None:
        return None
    if isinstance(fl, (int, float)):
        return fl
    for band in fl:
        if band.get("role") and CL.norm_text(band["role"]) != CL.norm_text(role):
            continue
        lo, hi = band.get("min_a"), band.get("max_a")
        if rating_a is not None:
            if lo is not None and rating_a < lo:
                continue
            if hi is not None and rating_a > hi:
                continue
        return band.get("ka")
    return None


def lookup_size(sizing, arch, device, variant, item, occ, rating_a):
    """Wire / terminal size for a feeder. Returns (value, confidence, note)."""
    prefix = f"{arch}:{device}:{variant}:{item}#{occ}@"
    cands = {}
    for row in sizing:
        k = str(row.get("key", ""))
        if not k.startswith(prefix):
            continue
        try:
            r = float(k[len(prefix):])
        except ValueError:
            continue
        cands[r] = row
    if not cands:
        return (None, "REVIEW", "no size observed for this feeder type")
    field = ("power_wire_sqmm" if "WIRE" in item else "power_terminal_sqmm")
    if rating_a in cands:
        row = cands[rating_a]
        val = row.get(field)
        if str(row.get("notes", "")).startswith("REVIEW"):
            return (val, "REVIEW", row["notes"])
        return (val, "90%", f"sized from the {rating_a:g}A feeder")
    # No exact match: use the nearest rating the team has actually used, and say
    # so. Interpolating a wire size we have never seen would be a silent guess.
    near = min(cands, key=lambda r: abs(r - (rating_a or 0)))
    return (cands[near].get(field), "60%",
            f"no {rating_a:g}A precedent - sized from the nearest observed "
            f"({near:g}A)")


def render(tmpl, ctx):
    """Fill a DESCRIPTION template. Returns (text, missing_placeholders)."""
    if not tmpl:
        return ("", [])
    missing = []

    def sub(m):
        key = m.group(1)
        v = ctx.get(key)
        if v in (None, ""):
            missing.append(key)
            return "?"
        return CL.norm_num(v) if isinstance(v, (int, float)) else str(v)

    return (_PLACEHOLDER_RE.sub(sub, tmpl), missing)


# --------------------------------------------------------------------------
# Expansion
# Schedule-side convenience spellings for the motor devices. The canonical
# key is device=STARTER + starter_type (what parse_feeder and the learned kit
# variants use); a schedule may write the compound form instead.
_DEVICE_SPELLINGS = {
    "DOL": ("STARTER", "DOL"), "DOL_STARTER": ("STARTER", "DOL"),
    "DOL STARTER": ("STARTER", "DOL"),
    "RDOL": ("STARTER", "RDOL"), "RDOL_STARTER": ("STARTER", "RDOL"),
    "RDOL STARTER": ("STARTER", "RDOL"),
    "SD": ("STARTER", "SD"), "S/D": ("STARTER", "SD"),
    "SD_STARTER": ("STARTER", "SD"), "S/D STARTER": ("STARTER", "SD"),
    "STAR DELTA": ("STARTER", "SD"), "STAR DELTA STARTER": ("STARTER", "SD"),
    "PLUG SOCKET": ("PLUG_SOCKET", None), "PLUG+SOCKET": ("PLUG_SOCKET", None),
    "CONTROL X'MER": ("CONTROL_TRANSFORMER", None),
    "CONTROL XMER": ("CONTROL_TRANSFORMER", None),
}


def _canon_device(dev):
    """(canonical device, implied starter_type) for a schedule's device field."""
    return _DEVICE_SPELLINGS.get(CL.norm_text(dev), (dev, None))


def _feeder_title(dev, feeder, rating, plabel):
    """The block-header text, written the way the house sheets write it.

    Motor feeders have two house spellings: '50HP/37KW - S/D FEEDER' when the
    client talks in HP (Colourtex, Chiller), '15KW S/D STARTER' when in kW
    (the IMCC sheets). Follow whichever the schedule carries.
    """
    kw = feeder.get("kw")
    hp = feeder.get("hp")
    if dev == "STARTER" and kw is not None:
        st = {"SD": "S/D", "RDOL": "RDOL"}.get(feeder.get("starter_type"),
                                               "DOL")
        if hp is not None:
            return f"{hp:g}HP/{kw:g}KW - {st} FEEDER"
        return f"{kw:g}KW {st} STARTER"
    if dev == "VFD" and kw is not None:
        if hp is not None:
            return f"{hp:g}HP/{kw:g}KW - VFD FEEDER"
        return f"{kw:g}KW VFD FEEDER"
    if dev == "PLUG_SOCKET":
        if feeder.get("pins"):
            return f"{feeder['pins']}-PIN PLUG+SOCKET"
        if feeder.get("phase"):
            return f"{feeder['phase']}-PH PLUG+SOCKET"
    if dev == "CONTROL_TRANSFORMER" and feeder.get("kva"):
        return f"CONTROL X'MER : {feeder['kva']:g} KVA"
    return " ".join(
        x for x in [f"{rating:g}A" if rating else "", plabel, dev] if x)


# --------------------------------------------------------------------------
class Builder:
    # A kit row the reference blocks DISAGREE about ("REVIEW (n/m)" = present
    # in n of m observed blocks). In lean mode (the CLI default, user request
    # 2026-07-16) a minority row (<50%) is dropped -- it is noise on most
    # sheets, not a proposal -- and a majority row is emitted at 60% ("confirm
    # it") instead of REVIEW. validate/holdout construct Builder(km) without
    # lean, keeping the gates byte-compatible with the learned corpus.
    _REVIEW_FRAC_RE = re.compile(r"REVIEW\s*\((\d+)\s*/\s*(\d+)\)")

    def __init__(self, km, lean=False, client_only=False):
        self.lean = lean
        # Strict client-only mode (user rule, 2026-07-16): phase 1 mirrors the
        # client input and NOTHING else. Each feeder emits its header + exactly
        # the components the client named (its `client_items`), plus the
        # sanctioned meter-selector house rule (ASS/VSS). No kit expansion, no
        # MISC. ITEMS, no GENERAL section. The kit-expanded "complete" sheet is
        # a later phase.
        self.client_only = client_only
        self.kits = collections.defaultdict(list)
        for r in km["kits"]:
            self.kits[r["kit_id"]].append(r)
        for k in self.kits:
            self.kits[k].sort(key=lambda r: int(r["seq"]))
        self.rules = km["kit_rules"]
        self.sizing = km["sizing"]
        self.stages = km.get("kvar_stages", [])
        self.tails = km["tail_blocks"]
        self.issues = []

    def kit_for(self, arch, device, role, rating_a, variant=""):
        return CL.select_kit(self.rules, arch, device, role, rating_a, variant)

    def stage_rating(self, panel, kvar):
        """The stage's switching-device rating.

        Prefer the FAMILY table over the generic 1.8x rule. They disagree, and
        the table is right: the 1.8x rule puts a 50 kVAr stage on a 125A MCCB,
        but a plain-440 bank builds it as TWO 25 kVAr sub-blocks on 63A MCBs.
        Falling back to the rule is only for a stage size the team has never
        built before.
        """
        fam = (panel.get("params") or {}).get("capacitor_family")
        rec = self.stage_rec(fam, kvar)
        if rec and rec.get("switch_rating_a"):
            return float(rec["switch_rating_a"])
        return CL.stage_device(kvar)[1]

    def stage_rec(self, family, stage_kvar):
        if not family or stage_kvar is None:
            return None
        for r in self.stages:
            if (CL.norm_text(r.get("family")) == CL.norm_text(family)
                    and CL.norm_num(r.get("stage_kvar")) == CL.norm_num(stage_kvar)):
                return r
        return None

    def expand(self, panel, feeder, out):
        """Emit one feeder block: its header row, then its kit rows."""
        arch = panel["archetype"]
        role = feeder.get("role", "outgoing")
        dev, st = _canon_device(feeder["device"])
        if st and not feeder.get("starter_type"):
            feeder["starter_type"] = st
        # A schedule may state the motor in HP only (the client usually does).
        # Standard pairs only -- a non-standard HP leaves kw None, no kit
        # matches, and the block comes back REVIEW instead of interpolated.
        if feeder.get("kw") is None and feeder.get("hp") is not None:
            feeder["kw"] = CL.HP_TO_KW.get(float(feeder["hp"]))
        # A motor starter / VFD is an outgoing feeder by construction --
        # mirror of the same normalisation in learn_kits.
        if dev in ("STARTER", "VFD"):
            role = "outgoing"
        rating = feeder.get("rating_a")
        poles = feeder.get("poles")
        plabel = {4: "FP", 3: "TP", 2: "DP", 1: "SP"}.get(poles, "")
        # The spreader link and extended rotary handle attach to the breaker's
        # SWITCHED poles, so they must match the MCCB, not the conductor count
        # (user rule, 2026-07-21). A TPN MCCB is a 3-pole breaker with a neutral
        # link -> its spreader is TP, even though the 4-core feeder below still
        # terminates a neutral (so `poles`/the power terminals keep counting it).
        breaker_plabel = self._breaker_pole_label(feeder, plabel)
        qty = feeder.get("qty", 1)

        title = feeder.get("title") or _feeder_title(dev, feeder, rating, plabel)
        names = feeder.get("names") or []
        subtitle = feeder.get("subtitle") or (", ".join(names) if names else "")

        # The 5th kit key. A capacitor stage's FAMILY changes the row list, not
        # just the numbers (detuned-525 uses illuminated push buttons where
        # detuned-480 uses LEDs + a selector switch), and a DG incomer carries an
        # AMF relay and a DG-sensing MCB that a mains incomer does not.
        variant = feeder.get("variant") or ""
        if dev == "CAPACITOR_STAGE":
            variant = (panel.get("params") or {}).get("capacitor_family") or ""
        elif not variant:
            # kW / kVA / pin-keyed kits (motor starters, VFDs, control
            # transformers, plug-sockets): the SAME helper that keyed them at
            # learn time. An unseen kW produces a variant with no kit -> the
            # block comes back REVIEW, never an interpolated contactor.
            variant = CL.feeder_variant({
                "device": dev, "kw": feeder.get("kw"),
                "starter_type": feeder.get("starter_type"),
                "kva": feeder.get("kva"), "pins": feeder.get("pins"),
                "phase": feeder.get("phase"),
            })
            if not variant:
                if feeder.get("has_socket") or (feeder.get("subtitle") and
                                                "P+S" in feeder["subtitle"].upper()):
                    variant = "P+S"
                elif role == "incomer" and is_dg(
                        f"{feeder.get('subtitle','')} "
                        f"{' '.join(feeder.get('names') or [])}"):
                    variant = "DG"

        kit_id = self.kit_for(arch, dev, role, rating, variant)
        # An explicit kit_id on the feeder applies a kit outside its learned
        # rating band. It lives in the schedule -- the human review point --
        # and never in the kit library, so it cannot leak into another job.
        # The block is flagged REVIEW: no reference sheet has this rating.
        forced = feeder.get("kit_id")
        if forced and forced in self.kits:
            band_kit, kit_id = kit_id, forced
            if band_kit != forced:
                self.issues.append(
                    f"{panel['name']}: {title} uses kit {forced} outside its "
                    f"learned rating band (no reference sheet has a {rating}A "
                    f"{dev}). Rows are rating-templated; confirm the block.")
        # CLIENT DETAILS ARE THE FIRST PRIORITY (user rule, 2026-07-16).
        # Every component the client's document names for this feeder is
        # listed in the schedule's `client_items`; each one is GUARANTEED to
        # land on the sheet. A kit row that matches a client item is kept
        # (immune to the lean drop) and marked with the client's confidence;
        # an item no kit row covers is appended to the block verbatim. Kit
        # logic runs second, never instead.
        citems = [dict(ci) for ci in (feeder.get("client_items") or [])]
        if self.client_only:
            self._inject_house_accessories(citems, dev, role, rating, plabel,
                                           breaker_plabel)
        matched = [False] * len(citems)

        # Block header row. Column F carries the feeder count; the component
        # rows below multiply through it.
        header_basis = (
            (f"client stated: {qty} x {title}"
             + (f" ({subtitle})" if subtitle else "")
             + (f"; kit {forced} applied outside its learned "
                f"{dev} band - confirm" if forced else "")) if kit_id
            else f"NO KIT for device {dev!r} in archetype {arch!r} - "
                 f"nothing in the reference sheets to expand it from")
        out.append({
            "kind": "feeder", "sr": "I/C" if role == "incomer" else "",
            "item": title, "desc": subtitle, "make": "", "qty": qty,
            "unit": "",
            "conf": "100%" if self.client_only else
                    ("REVIEW" if (not kit_id or forced) else "100%"),
            "basis": (f"client stated: {qty} x {title}"
                      + (f" ({subtitle})" if subtitle else "")) if self.client_only
                     else header_basis,
        })
        # Phase-1 strict client-only: emit ONLY what the client named -- the
        # breaker itself as a priceable row, then its stated sub-components and
        # the ASS/VSS meter-selector house rule. No kit accessories.
        if self.client_only:
            ka = fault_ka(panel.get("params"), role, rating)
            br = self._breaker_row(feeder, kit_id, dev, rating, plabel, ka,
                                   title, citems, matched)
            sr0 = 0
            if br is not None:
                sr0 = 1
                br["sr"] = 1
                out.append(br)
            sr_end = self._append_client_items(out, citems, matched, sr0)
            # Every outgoing feeder lands its cable -> power wire + terminal.
            # The incomer terminates on the busbar (its 240 sqmm cable is a
            # client-stated GA concern), so it is not auto-wired here.
            if role != "incomer" and dev not in (None, "CAPACITOR_STAGE"):
                self._emit_power_rows(out, dev, rating, poles, sr_end)
            return
        if not kit_id:
            # No kit is still no reason to drop the client's own words: emit
            # every client-stated component as a row before returning.
            self._append_client_items(out, citems, matched, 0)
            self.issues.append(
                f"{panel['name']}: no kit for {dev} ({title}). "
                + (f"{sum(matched)} client-stated component(s) emitted; the "
                   f"rest of the block must be added by hand."
                   if any(matched) else
                   "Block header emitted with REVIEW; the components must be "
                   "added by hand."))
            return

        ka = fault_ka(panel.get("params"), role, rating)
        # Only a template that actually carries {ka} needs one. An RCCB has no
        # breaking capacity at all, so warning about it on every RCCB feeder is
        # noise that buries the warnings that matter.
        needs_ka = any("{ka}" in (r.get("description_tmpl") or "")
                       for r in self.kits[kit_id])
        if ka is None and needs_ka and not feeder.get("spec"):
            self.issues.append(
                f"{panel['name']}: no fault level (kA) for {title} - "
                f"every breaker DESCRIPTION in this block is incomplete.")

        # A capacitor stage is re-numbered from kvar_stages, per family.
        srec = None
        if dev == "CAPACITOR_STAGE":
            fam = (panel.get("params") or {}).get("capacitor_family")
            skv = feeder.get("stage_kvar")
            srec = self.stage_rec(fam, skv)
            if srec is None:
                self.issues.append(
                    f"{panel['name']}: no capacitor-stage data for "
                    f"family={fam!r} at {skv} kVAr. The families are NOT "
                    f"interchangeable (plain-440 has no reactor; 480V and 525V "
                    f"cans differ) - every part in this stage is unverified.")

        occ = collections.Counter()
        sr = 0
        for row in self.kits[kit_id]:
            item = row["item_description"]
            occ[item] += 1
            inc = str(row.get("include_when") or "always")
            if not self._include(inc, rating):
                continue
            ci = self._take_client_item(citems, matched, item)
            # Lean mode: a row only a minority of the reference blocks carry
            # does not belong on the sheet at all -- unless the client asked
            # for it by name, which outranks everything.
            frac_m = self._REVIEW_FRAC_RE.search(inc)
            frac = (int(frac_m.group(1)) / int(frac_m.group(2))) if frac_m \
                else None
            if self.lean and frac is not None and frac < 0.5 and ci is None:
                continue
            # Drop the rows this stage family does not have: a plain bank has no
            # REACTOR at all, and a stage is switched by an MCB *or* an MCCB,
            # never both (the merged kit offers both).
            if srec is not None:
                if item == "REACTOR" and srec.get("has_reactor") != "TRUE":
                    continue
                # A stage is switched by an MCB *or* an MCCB, never both -- the
                # merged kit offers both AT THE HEAD of the block (each was row
                # 1 of its own blocks). Only that head alternative is dropped:
                # Colourtex's stage legitimately carries a 6A control MCB
                # mid-kit alongside its 125A MCCB switch.
                if (item in ("MCB", "MCCB") and int(row["seq"]) <= 2
                        and item != srec.get("switch_device")):
                    continue
            sr += 1

            ctx = {"rating_a": rating, "poles_label": plabel, "ka": ka,
                   "phase": ("3-PH" if (poles or 0) >= 3 else "1-PH")}
            # A CT is stocked in standard primaries: a 630A feeder is metered by
            # a 600/5A CT. '{rating_a}/5A' would ask for a part that is not made.
            if item.startswith("CT FOR"):
                ctx["rating_a"] = CL.ct_primary(rating)
            conf, basis = "90%", (row.get("basis_tmpl") or "").replace(
                "{feeder}", title)

            tmpl = row.get("description_tmpl") or ""
            if "{power_wire_sqmm}" in tmpl or "{power_terminal_sqmm}" in tmpl:
                val, sconf, note = lookup_size(
                    self.sizing, arch, dev, variant, item, occ[item], rating)
                ctx["power_wire_sqmm"] = val
                ctx["power_terminal_sqmm"] = val
                conf, basis = sconf, note

            if srec is not None:
                # A stage's wire is sized by the STAGE, not by a feeder-rating
                # lookup -- there is no 'CAPACITOR_STAGE @ 63A' precedent table.
                # Without this the row renders as '? SQMM'.
                if srec.get("power_wire_sqmm"):
                    ctx["power_wire_sqmm"] = srec["power_wire_sqmm"]
                    conf = "90%"
                tmpl = restage(item, tmpl, srec)
                row = dict(row, qty_expr=stage_qty(item, srec,
                                                   row.get("qty_expr") or 1))
                if item in ("CAPACITOR", "REACTOR", "CAPACITOR DUTY CONTACTOR",
                            "MCB", "MCCB", "POWER WIRE"):
                    basis = (f"sized for a {srec['stage_kvar']} kVAr "
                             f"{srec['family']} stage")

            # If the client wrote the spec, use the client's words. The
            # reference sheets routinely overwrite them with the house template
            # (BOQ-3's client specified a microprocessor 800A MCCB and the sheet
            # re-describes it as TM-based) -- that is a commercial decision, not
            # ours to make.
            if sr == 1 and feeder.get("spec"):
                out.append({
                    "kind": "item", "sr": sr, "item": item,
                    "desc": feeder["spec"], "make": row.get("make", ""),
                    "qty": row.get("qty_expr") or 1, "unit": row.get("unit", ""),
                    "conf": "100%",
                    "basis": "client stated this spec verbatim",
                })
                continue

            desc, missing = render(tmpl, ctx)
            if "ka" in missing:
                conf = "REVIEW"
                basis = ("fault level (kA) not supplied - cannot complete this "
                         "spec; " + basis)
            elif missing:
                conf = "REVIEW"
                basis = f"missing {', '.join(missing)}; " + basis
            if inc != "always" and not inc.startswith("REVIEW"):
                basis += f" [applies when {inc}]"
            if inc.startswith("REVIEW"):
                if self.lean and frac is not None:  # majority row survives lean
                    conf = "60%"
                    basis = (f"in {frac_m.group(1)} of {frac_m.group(2)} "
                             f"reference blocks - confirm it belongs here")
                else:
                    conf = "REVIEW"
                    basis = (f"the reference sheets disagree about this row "
                             f"({inc[7:].strip('()')}) - confirm it belongs here")
            if ci is not None:
                # The client named this part. Their words set the confidence
                # (default 100%), and their description wins over the template.
                conf = ci.get("conf") or "100%"
                basis = ci.get("basis") or f"client stated: {item}"
                if ci.get("desc"):
                    desc = ci["desc"]

            out.append({
                "kind": "item", "sr": sr, "item": item, "desc": desc,
                "make": row.get("make", ""), "qty": row.get("qty_expr") or 1,
                "unit": row.get("unit", ""), "conf": conf, "basis": basis,
            })

        # Anything the client named that no kit row covered is appended to the
        # block -- a client-stated part must never fall off the sheet.
        self._append_client_items(out, citems, matched, sr)

    @staticmethod
    def _include(rule, rating_a):
        if rule == "always" or rule.startswith("REVIEW"):
            return True
        m = re.match(r"([\d.]+)<=rating_a<=([\d.]+)", rule)
        if m and rating_a is not None:
            return float(m.group(1)) <= rating_a <= float(m.group(2))
        return True

    @staticmethod
    def _inject_meter_selectors(citems):
        """House rule (user, 2026-07-16): an ammeter is always read through an
        ammeter selector switch (ASS) and a voltmeter through a voltmeter
        selector switch (VSS). So whenever a feeder carries an ammeter and a
        voltmeter, ASS and VSS belong with them -- even when the client did not
        write them out. This is a sanctioned assumption, so it lands at 100%.

        Mutates citems in place, adding each selector only if absent."""
        names = [CL.norm_text(ci.get("item") or "") for ci in citems]
        has = lambda *keys: any(any(k in n for k in keys) for n in names)
        has_am = has("AMMETER", "AMP METER", "A METER")
        has_vm = has("VOLTMETER", "VOLT METER", "V METER")
        if not (has_am and has_vm):
            return
        if has_am and not has("ASS", "AMMETER SELECTOR"):
            citems.append({
                "item": "ASS", "desc": "AMMETER SELECTOR SWITCH, 4 POSITION",
                "make": "SALZER", "qty": 1, "unit": "NOS.", "conf": "100%",
                "basis": "house rule: an ammeter is read through an ammeter "
                         "selector switch (ASS)"})
        if has_vm and not has("VSS", "VOLTMETER SELECTOR"):
            citems.append({
                "item": "VSS", "desc": "VOLTMETER SELECTOR SWITCH, 7 POSITION",
                "make": "SALZER", "qty": 1, "unit": "NOS.", "conf": "100%",
                "basis": "house rule: a voltmeter is read through a voltmeter "
                         "selector switch (VSS)"})

    def _breaker_row(self, feeder, kit_id, dev, rating, plabel, ka, title,
                     citems, matched):
        """The feeder's own breaker as a priceable row, for client-only mode.

        The breaker IS a client item (the client named it). Wording comes from
        the client's verbatim `spec` if given, else the house kit template, else
        a sane default. An explicit device entry in `client_items` overrides."""
        if not dev:
            return None
        ci = self._take_client_item(citems, matched, dev) or {}
        desc = ci.get("desc") or feeder.get("spec")
        make = ci.get("make") or "SCHNEIDER"
        conf = ci.get("conf") or feeder.get("device_conf") or "100%"
        basis = ci.get("basis") or feeder.get("device_basis") \
            or f"client stated: {title}"
        if not desc and kit_id:
            for r in self.kits[kit_id]:
                if CL.norm_text(r["item_description"]) == CL.norm_text(dev):
                    ctx = {"rating_a": rating, "poles_label": plabel, "ka": ka,
                           "phase": ("3-PH" if (feeder.get("poles") or 0) >= 3
                                     else "1-PH")}
                    d, missing = render(r.get("description_tmpl") or "", ctx)
                    if "ka" not in missing:
                        desc, make = d, (r.get("make") or make)
                    break
        if not desc:
            desc = self._default_breaker_desc(dev, rating, plabel, ka)
        return {"kind": "item", "item": dev, "desc": desc, "make": make,
                "qty": 1, "unit": "NOS.", "conf": conf, "basis": basis}

    @staticmethod
    def _default_breaker_desc(dev, rating, plabel, ka):
        r = CL.norm_num(rating) if rating is not None else "?"
        if dev == "MCB":                       # 10 kA by construction, never {ka}
            return f"{r}A, {plabel}, 10 KA, C CURVE"
        if dev == "RCCB":
            return f"{r}A, {plabel}, 30 MA"
        if dev == "MCCB":
            kk = f"{CL.norm_num(ka)} KA, " if ka else ""
            return f"{r}A, {plabel}, {kk}TM BASED, WITH O/C & S/C PROTECTION"
        if dev == "ACB":
            kk = f"{CL.norm_num(ka)} KA, " if ka else ""
            return f"{r}A, {plabel}, {kk}EDO, MICROPROCESSOR RELEASE"
        return f"{r}A, {plabel}"

    @staticmethod
    def _breaker_pole_label(feeder, plabel):
        """The pole label of the breaker's SWITCHED poles, for the spreader
        link / rotary handle (user rule, 2026-07-21: they must match the MCCB).

        A TPN MCCB (3 poles + a neutral link) is a 3-pole breaker -> its
        spreader link is TP, not FP, even though the feeder's `poles` counts
        the neutral conductor for the power terminals. Detected from the
        client's own wording (the `spec`/`title` says 'TPN'/'TP+N'/'3P+N') or
        an explicit `breaker_poles` on the feeder. Everything else keeps the
        conductor-count label."""
        if feeder.get("breaker_poles"):
            return {4: "FP", 3: "TP", 2: "DP", 1: "SP"}.get(
                feeder["breaker_poles"], plabel)
        txt = f"{feeder.get('spec','')} {feeder.get('title','')}".upper()
        if re.search(r"\bTPN\b|\bTP\s*\+?\s*N\b|\b3\s*P\s*\+?\s*N\b", txt):
            return "TP"
        return plabel

    def _inject_house_accessories(self, citems, dev, role, rating, plabel,
                                  breaker_plabel=None):
        """Apply every sanctioned house rule to a feeder's client_items, in
        order (user rules, 2026-07-16). All rules hold for BOTH incomer and
        outgoing feeders unless a rule says otherwise (only LUGS & FERRULING
        is incomer-only). Everything added lands at 100% -- these are firm
        practice, not guesses. Each injector no-ops if its part is already
        present, so nothing is ever duplicated.

        Order matters: the metering bundle sets CONTROL MCB qty 3 and NEUTRAL
        LINK before the indication bundle, so a feeder that has both metering
        and ON/OFF indication keeps the metering quantities. `breaker_plabel`
        (the switched-pole label, TP for a TPN MCCB) drives the spreader link;
        it falls back to `plabel` when not given."""
        self._inject_mccb_accessories(citems, dev, breaker_plabel or plabel)
        self._inject_meter_selectors(citems)
        self._inject_meter_accessories(citems, rating)
        self._inject_indication_accessories(citems)
        self._inject_phase_indication_accessories(citems)
        self._inject_control_wire(citems)
        self._inject_incomer_lugs(citems, role)

    @classmethod
    def _inject_control_wire(cls, citems):
        """House rule (user, 2026-07-16): control wire (1 SQMM) is added ONLY
        when the feeder has a controlling element -- an ON/OFF/TRIP indication
        or a meter (MFM/ammeter/voltmeter). A plain breaker feeder with no
        indication and no metering carries NO control wire. In or out."""
        if cls._has(citems, "CONTROL WIRE"):
            return
        has_control = cls._has(citems, "INDICATION", "MFM", "AMMETER",
                               "AMP METER", "A METER", "VOLTMETER", "VOLT METER")
        if not has_control:
            return
        citems.append({
            "item": "CONTROL WIRE", "desc": "1 SQMM",
            "make": "RR/FINOLEX/ HAVELLS-STANDARD", "qty": 10, "unit": "RMT",
            "conf": "100%",
            "basis": "house rule: control wire (1 sqmm) for the feeder's "
                     "control circuit (indication / metering present)"})

    @staticmethod
    def _has(citems, *keys):
        names = [CL.norm_text(ci.get("item") or "") for ci in citems]
        return any(any(k in n for k in keys) for n in names)

    @classmethod
    def _inject_mccb_accessories(cls, citems, dev, plabel):
        """House rule: an MCCB is always fitted with a spreader link and an
        extended rotary handle -- add both whenever the device is an MCCB."""
        if dev != "MCCB":
            return
        if not cls._has(citems, "SPREADER LINK"):
            citems.append({
                "item": "SPREADER LINK", "desc": plabel or "", "qty": 2,
                "make": "SCHNEIDER", "unit": "NOS.", "conf": "100%",
                "basis": "house rule: an MCCB is fitted with a spreader link "
                         "(qty 2)"})
        if not cls._has(citems, "EXTENDED ROTARY HANDLE"):
            citems.append({
                "item": "EXTENDED ROTARY HANDLE", "desc": "", "qty": 1,
                "make": "SCHNEIDER", "unit": "NOS.", "conf": "100%",
                "basis": "house rule: an MCCB is fitted with an extended "
                         "rotary handle"})

    @classmethod
    def _inject_meter_accessories(cls, citems, rating):
        """House rule: a feeder that carries an MFM or an ammeter is metered
        through CTs, so it needs a control-supply MCB (qty 3) + neutral link +
        CT-for-meter (qty 3, standard primary) + CT wire + CT terminal +
        control wire + control terminal. Holds for incomer AND outgoing."""
        if not cls._has(citems, "MFM", "AMMETER", "AMP METER", "A METER"):
            return
        ctp = CL.ct_primary(rating) if rating else None
        ct_desc = (f"{CL.norm_num(ctp)}/5A, 10 VA, CLASS 1" if ctp
                   else ".../5A, 10 VA, CLASS 1")
        add = [
            ("CONTROL MCB", "6A, SP, 10 KA, C CURVE", "SCHNEIDER", 3, "NOS.",
             "house rule: control-supply MCB for the metering circuit (qty 3)"),
            ("NEUTRAL LINK", "", "REPUTED", 1, "NOS.",
             "house rule: neutral link for the metering circuit"),
            ("CT FOR METER", ct_desc, "REPUTED", 3, "NOS.",
             "house rule: metering CTs (one per phase), standard primary"),
            ("CT WIRE", "2.5 SQMM", "RR/FINOLEX/ HAVELLS-STANDARD", 15, "RMT",
             "house rule: CT wiring for the metering circuit"),
            ("CT TERMINAL", "", "ELMEX", 3, "NOS.",
             "house rule: CT terminals for the metering circuit"),
            ("CONTROL TERMINAL", "2.5 SQMM", "ELMEX", 2, "NOS.",
             "house rule: control terminals for the metering circuit"),
        ]
        for item, desc, make, qty, unit, basis in add:
            if not cls._has(citems, item):
                citems.append({"item": item, "desc": desc, "make": make,
                               "qty": qty, "unit": unit, "conf": "100%",
                               "basis": basis})

    @classmethod
    def _inject_incomer_lugs(cls, citems, role):
        """House rule: LUGS & FERRULING is included on the INCOMER by default,
        even when the client does not spell it out. Incomer-only."""
        if role != "incomer" or cls._has(citems, "LUGS"):
            return
        citems.append({
            "item": "LUGS & FERRULING", "desc": "", "make": "BRACO",
            "qty": 1, "unit": "SET", "conf": "100%",
            "basis": "house rule: lugs & ferruling included on the incomer "
                     "by default"})

    @staticmethod
    def _inject_indication_accessories(citems):
        """House rule (user, 2026-07-16): a feeder that carries ON *and* OFF LED
        indications is wired with an auxiliary contact, a control MCB and a
        neutral link -- the parts that drive and supply the indication circuit.
        Auxiliary-contact qty is 2 when a TRIP indication is also present
        (ON+OFF+TRIP), else 1. Sanctioned assumption -> 100%.

        Mutates citems in place, adding each part only if absent."""
        names = [CL.norm_text(ci.get("item") or "") for ci in citems]
        has_on = any("INDICATION" in n and re.search(r"\bON\b$", n)
                     for n in names)
        has_off = any("INDICATION" in n and re.search(r"\bOFF\b$", n)
                      for n in names)
        has_trip = any("INDICATION" in n and "TRIP" in n for n in names)
        if not (has_on and has_off):
            return
        has = lambda *keys: any(any(k in n for k in keys) for n in names)
        combo = "ON, OFF" + (", TRIP" if has_trip else "")
        if not has("AUXILIARY CONTACT"):
            citems.append({
                "item": "AUXILIARY CONTACT", "desc": f"FOR {combo}",
                "make": "SCHNEIDER", "qty": 2 if has_trip else 1,
                "unit": "NOS.", "conf": "100%",
                "basis": f"house rule: {combo} indication needs an auxiliary "
                         f"contact (qty 2 for ON/OFF/TRIP, else 1)"})
        if not has("CONTROL MCB"):
            citems.append({
                "item": "CONTROL MCB", "desc": "6A, SP, 10 KA, C CURVE",
                "make": "SCHNEIDER", "qty": 1, "unit": "NOS.", "conf": "100%",
                "basis": "house rule: control-supply MCB for the ON/OFF "
                         "indication circuit"})
        if not has("NEUTRAL LINK"):
            citems.append({
                "item": "NEUTRAL LINK", "desc": "", "make": "REPUTED",
                "qty": 1, "unit": "NOS.", "conf": "100%",
                "basis": "house rule: neutral link for the ON/OFF indication "
                         "circuit"})

    @classmethod
    def _inject_phase_indication_accessories(cls, citems):
        """House rule (user, 2026-07-21): R/Y/B phase indication is sensed one
        control MCB per phase, so it adds THREE control MCBs and ONE neutral
        link on top of whatever the ON/OFF indication bundle already put down.
        A feeder with both R/Y/B phase LEDs and ON/OFF/TRIP therefore carries
        CONTROL MCB qty 4 (1 + 3) and NEUTRAL LINK qty 2 (1 + 1). Runs after
        `_inject_indication_accessories` so it augments those rows; if the
        feeder has R/Y/B but no ON/OFF bundle, the rows are created at the
        R/Y/B quantity. Sanctioned assumption -> 100%.

        Mutates citems in place."""
        names = [CL.norm_text(ci.get("item") or "") for ci in citems]
        has_ph = lambda p: any("INDICATION" in n and f"{p} PHASE" in n
                               for n in names)
        if not (has_ph("R") and has_ph("Y") and has_ph("B")):
            return
        cls._bump_or_add(
            citems, "CONTROL MCB", 3,
            {"desc": "6A, SP, 10 KA, C CURVE", "make": "SCHNEIDER",
             "unit": "NOS."},
            "R/Y/B phase indication is sensed one control MCB per phase (qty 3)")
        cls._bump_or_add(
            citems, "NEUTRAL LINK", 1,
            {"desc": "", "make": "REPUTED", "unit": "NOS."},
            "neutral link for the R/Y/B phase indication circuit")

    @staticmethod
    def _bump_or_add(citems, item, add_qty, defaults, why):
        """Add `add_qty` to the first client_item named `item`, appending
        `why` to its basis; if no such row exists yet, create it at `add_qty`
        with `defaults`. Used by the R/Y/B augmentation so the control MCB /
        neutral link quantities accumulate instead of no-opping."""
        key = CL.norm_text(item)
        for ci in citems:
            if CL.norm_text(ci.get("item") or "") == key:
                ci["qty"] = (ci.get("qty") or 0) + add_qty
                b = ci.get("basis") or ""
                if "phase indication" not in b:
                    ci["basis"] = (b + "; " if b else "") + "house rule: " + why
                return
        row = {"item": item, "qty": add_qty, "conf": "100%",
               "basis": "house rule: " + why}
        row.update(defaults)
        citems.append(row)

    @staticmethod
    def _take_client_item(citems, matched, item_name):
        """Match one kit row against the feeder's client_items, at most once
        each. Exact (normalized) name equality first, then containment either
        way ('MFM' <-> 'MFM METER'). The schedule author maps the client's
        wording to the kit vocabulary, so this stays deliberately simple."""
        ni = CL.norm_text(item_name)
        for i, ci in enumerate(citems):
            if not matched[i] and CL.norm_text(ci.get("item") or "") == ni:
                matched[i] = True
                return ci
        for i, ci in enumerate(citems):
            if matched[i]:
                continue
            nc = CL.norm_text(ci.get("item") or "")
            if nc and (nc in ni or ni in nc):
                matched[i] = True
                return ci
        return None

    @staticmethod
    def _append_client_items(out, citems, matched, sr):
        """Emit every still-unmatched client item as its own row. The client's
        document outranks the kit: a part it names must never fall off the
        sheet, even when no reference workbook has ever carried it."""
        for i, ci in enumerate(citems):
            if matched[i]:
                continue
            matched[i] = True
            sr += 1
            out.append({
                "kind": "item", "sr": sr,
                "item": (ci.get("item") or "").upper(),
                "desc": ci.get("desc", ""), "make": ci.get("make", ""),
                "qty": ci.get("qty", 1), "unit": ci.get("unit", "NOS."),
                "conf": ci.get("conf") or "100%",
                "basis": ci.get("basis") or ("client stated - not in the "
                                             "house kit; added from the "
                                             "client details"),
            })
        return sr

    # Standard panel wire/terminal sizing, anchored to the sizes the reference
    # sheets actually use (16A->4/6, 40A->6/10, 63A->16/35 ...). Every outgoing
    # feeder lands its cable, so it always carries a power wire + power terminal
    # even in strict client-only mode -- the client never spells these out, but
    # a feeder without them cannot be wired (user rule, 2026-07-16).
    _STD_SIZE = [(16, (4, 6)), (25, (4, 6)), (40, (6, 10)), (63, (16, 35)),
                 (100, (35, 50)), (125, (50, 70)), (160, (70, 95)),
                 (200, (95, 120)), (250, (120, 150))]

    @classmethod
    def _std_size(cls, rating):
        for cap, wt in cls._STD_SIZE:
            if rating is not None and rating <= cap:
                return wt
        return (None, None)

    def _emit_power_rows(self, out, dev, rating, poles, sr):
        """POWER WIRE + POWER TERMINAL sized to the feeder, for client-only
        mode. Above 250A the connection is a busbar link, not a wire -- those
        land REVIEW rather than a guessed size."""
        wv, tv = self._std_size(rating)
        plab = {1: "SP", 2: "DP", 3: "TP", 4: "FP"}.get(poles, "")
        rtxt = f"{rating:g}A" if rating is not None else "this"
        if wv is None:
            sr += 1
            out.append({"kind": "item", "sr": sr, "item": "POWER WIRE",
                        "desc": "", "make": "RR/FINOLEX/ HAVELLS-STANDARD",
                        "qty": 1, "unit": "RMT", "conf": "REVIEW",
                        "basis": f"{rtxt} feeder is above the standard-wire "
                                 f"range - size as a busbar link by hand"})
            return sr
        sr += 1
        out.append({"kind": "item", "sr": sr, "item": "POWER WIRE",
                    "desc": f"{CL.norm_num(wv)} SQMM.",
                    "make": "RR/FINOLEX/ HAVELLS-STANDARD",
                    "qty": 3, "unit": "RMT", "conf": "90%",
                    "basis": f"house standard: power wire for a {rtxt} feeder"})
        sr += 1
        out.append({"kind": "item", "sr": sr, "item": "POWER TERMINAL",
                    "desc": f"{CL.norm_num(tv)} SQMM.", "make": "ELMEX",
                    "qty": poles or 4, "unit": "NOS.", "conf": "90%",
                    "basis": f"house standard: {plab or 'FP'} power terminal for "
                             f"a {rtxt} feeder"})
        return sr

    def apfc(self, panel, feeder, out):
        """The APFC feeder, then one block per capacitor stage."""
        bank = feeder["kvar"]
        stages = feeder.get("stages") or []
        total = sum(s["kvar"] * s.get("qty", 1) for s in stages)
        if stages and abs(total - bank) > 0.01:
            # This single assertion is what catches BOQ-3's real error: its APFC
            # tab prices the 100 kVAr block at qty 4 (710 kVAr) while its title,
            # its GA tab and the client BOM all say 510.
            raise SystemExit(
                f"REFUSING TO BUILD {panel['name']}: the capacitor stages sum to "
                f"{total:g} kVAr but the bank is stated as {bank:g} kVAr. "
                f"Fix the schedule (this is exactly the error in BOQ-3's APFC tab).")

        # In an APFC panel the incomer already IS the bank's feeder; deriving
        # one produces a duplicate block. Only a bank hanging off a DISTRIBUTION
        # panel needs its own feeder (BOQ-1's 200A TP MCCB / 115 kVAr).
        if CL.norm_text(panel.get("archetype")) == "APFC":
            for s_ in stages:
                srate = self.stage_rating(panel, s_["kvar"])
                self.expand(panel, {
                    "role": "outgoing", "device": "CAPACITOR_STAGE",
                    "rating_a": srate, "poles": 3, "stage_kvar": s_["kvar"],
                    "title": s_.get("title") or f"{s_['kvar']:g} KVAR",
                    "subtitle": f"{s_.get('qty',1)} x {s_['kvar']:g} = "
                                f"{s_['kvar']*s_.get('qty',1):g} KVAR",
                    "qty": s_.get("qty", 1),
                }, out)
            return

        dev, rating, conf = CL.apfc_incomer(bank)
        self.expand(panel, {
            "role": "outgoing", "device": dev, "rating_a": rating, "poles": 3,
            "title": f"{rating:g}A TP {dev}",
            "subtitle": f"{bank:g} KVAR - APFC FEEDER",
            "qty": 1,
        }, out)
        out[-1] if False else None
        # Annotate the header we just emitted with how the rating was derived.
        for r in reversed(out):
            if r["kind"] == "feeder":
                r["conf"] = conf
                r["basis"] = (
                    f"derived: {bank:g} kVAr draws {CL.line_current(bank):.0f}A; "
                    f"1.1x -> next frame = {rating:g}A"
                    + ("  [ACB band - the 1.1x rule is NOT validated here, "
                       "confirm]" if conf == "REVIEW" else ""))
                break

        for s in stages:
            srate = self.stage_rating(panel, s["kvar"])
            self.expand(panel, {
                "role": "outgoing", "device": "CAPACITOR_STAGE",
                "rating_a": srate, "poles": 3,
                "stage_kvar": s["kvar"],
                "title": f"{s['kvar']:g} KVAR",
                "subtitle": f"{s.get('qty',1)} x {s['kvar']:g} = "
                            f"{s['kvar']*s.get('qty',1):g} KVAR",
                "qty": s.get("qty", 1),
            }, out)

    def tail(self, panel, block, out, ga=None):
        arch = panel["archetype"]
        rows = [r for r in self.tails
                if CL.norm_text(r.get("archetype")) == CL.norm_text(arch)
                and CL.norm_text(r.get("block")) == CL.norm_text(block)]
        if not rows:
            self.issues.append(f"{panel['name']}: no {block} rows learned for "
                               f"archetype {arch!r}")
            return
        rows.sort(key=lambda r: int(r["seq"]))
        p = panel.get("params") or {}
        ctx = {
            "incomer_a": panel.get("incomer_a"),
            "cable_entry": p.get("cable_entry"),
            # The sheets write it as 'FLOOR MOUNTED'; the param reads
            # 'Floor Mounting'. Normalise so the rendered row matches the house
            # wording rather than the parameter's wording.
            "mounting": (CL.norm_text(p.get("mounting", ""))
                         .replace("MOUNTING", "MOUNTED").strip() or None),
        }
        # MISC. ITEMS is a feeder-style block header (its rows hang off its own
        # QTY); GENERAL is a lettered section band, like INCOMER and OUTGOING.
        general = block.rstrip(":-").strip() == "GENERAL"
        out.append({"kind": "section" if general else "block",
                    "sr": "C" if general else "",
                    "item": block, "desc": "", "make": "",
                    "qty": "" if general else 1,
                    "unit": "", "conf": "", "basis": ""})
        for i, r in enumerate(rows, 1):
            item, miss = render(r["item_description"], ctx)
            row = {
                "kind": "item", "sr": i, "item": item,
                "desc": r.get("description_tmpl", ""),
                "make": r.get("make", ""), "qty": r.get("qty_expr") or "",
                "unit": r.get("unit", ""),
                "conf": "REVIEW" if (not r.get("qty_expr") or miss) else "90%",
                "basis": r.get("basis_tmpl", ""),
            }
            if general and ga is not None:
                self._ga_fill(panel, ga, row)
            out.append(row)

    @staticmethod
    def _ga_fill(panel, ga, row):
        """Live-link a GENERAL row to the generated GA tab.

        The GA tab is generated in the same workbook, so the links use the
        GA_CELLS contract -- edit the GA body and the costing reflows,
        exactly like the team's own workbooks. Only the four GA-derived
        rows change; DESIGN and the sundries stay REVIEW.
        """
        # link targets are COMPUTED per sheet (the team layout has no fixed
        # summary block); ga_cellmap is pure over the model, so this and
        # ga_matrix can never disagree. ("const", v) -> write the value.
        cmap = GA.ga_cellmap(ga)

        def cell(key):
            tgt = cmap[key]
            if isinstance(tgt, tuple):
                return tgt[1]
            return GA.ga_ref(panel["name"][:31], tgt)

        kind = GA.classify_general_item(row["item"])
        tag = f"linked to '{GA.ga_tab_name(panel['name'][:31])}'"
        # the size/bar text goes INSIDE the item text, exactly where the
        # team's sheets put it -- housefmt merges B:C on GENERAL rows, so a
        # DESCRIPTION written there would be swallowed by the merge
        if kind == "enclosure":
            row["qty"] = cell("enclosure_kg")
            row["net"] = cell("fab_rate")
            row["item"] = row["item"].rstrip(" .,") + ", " + ga["size_text"]
            row["conf"] = ga["ga_conf"]
            row["basis"] = (f"{tag} -- weight {ga['weight'].get('low')}-"
                            f"{ga['weight'].get('high')} kg band; "
                            f"confirm proposed dimensions")
        elif kind and kind.startswith("busbar"):
            mat = ("CU" if kind == "busbar_CU"
                   else "AL" if kind == "busbar_AL" else ga["material"])
            row["qty"] = cell("al_kg" if mat == "AL" else "cu_kg")
            row["net"] = cell("al_rate" if mat == "AL" else "cu_rate")
            if ga["bar_text"]:
                row["item"] = row["item"].rstrip(" .,") + ", " + ga["bar_text"]
            row["conf"] = ga["ga_conf"]
            row["basis"] = f"{tag} -- sized at CD {ga['cd']:g}, confirm bars"
            if ga["busbar_omitted"]:
                row["qty"], row["net"] = "", ""
                row["conf"] = "90%"
                row["basis"] = ("MCB-only board: no busbar "
                                "(house precedent: UPSDB/UTILITY panels)")
        elif kind == "wiring":
            row["qty"] = 1
            row["net"] = cell("wiring_total")
            row["conf"] = "90%"
            row["basis"] = f"{tag} -- feeder labour x{ga['labour']['uplift']:g}"
        elif kind == "bb_labour":
            row["qty"] = 1
            row["net"] = cell("bb_labour")
            row["conf"] = "90%" if not ga["busbar_omitted"] else "REVIEW"
            row["basis"] = f"{tag} -- joints @Rs.2.5/A + runs @Rs.60/kg"

    def panel_rows(self, panel, ga=None):
        out = []
        feeders = panel["feeders"]
        inc = [f for f in feeders if f.get("role") == "incomer"]
        og = [f for f in feeders if f.get("role") != "incomer"]
        if inc:
            # same helper plan_ga uses -- the two must never disagree
            panel.setdefault("incomer_a", GA.incomer_amps(panel) or None)
            out.append({"kind": "section", "sr": "A", "item": "INCOMER",
                        "desc": "", "make": "", "qty": "", "unit": "",
                        "conf": "", "basis": ""})
            for f in inc:
                self.expand(panel, f, out)
        # An IMCC panel carries a COMMON ACCESSORIES block (SMPS, Ethernet
        # switch, CAT-6) once, after the incomer -- where the reference sheets
        # put it. Emitted only for archetypes it was learned from.
        arch_n = CL.norm_text(panel["archetype"])
        if not self.client_only and any(
                CL.norm_text(r.get("archetype")) == arch_n
                and CL.norm_text(r.get("block")) == "COMMON ACCESSORIES FOR IMCC"
                for r in self.tails):
            self.tail(panel, "COMMON ACCESSORIES FOR IMCC", out)
        if og:
            out.append({"kind": "section", "sr": "B", "item": "OUTGOING FEEDERS",
                        "desc": "", "make": "", "qty": "", "unit": "",
                        "conf": "", "basis": ""})
            for f in og:
                # In client-only mode every feeder mirrors the client input --
                # even an APFC bank emits its header + client_items, never the
                # per-stage kit expansion.
                if not self.client_only and (f.get("device") == "APFC"
                                             or f.get("kvar")):
                    self.apfc(panel, f, out)
                else:
                    self.expand(panel, f, out)
        # MISC. ITEMS and the GENERAL fabrication section are house additions,
        # not client input -- omitted in strict client-only mode.
        if not self.client_only:
            self.tail(panel, "MISC. ITEMS", out)
        out.append({"kind": "total", "sr": "", "item": "TOTAL", "desc": "",
                    "make": "", "qty": "", "unit": "", "conf": "", "basis": ""})
        if not self.client_only:
            self.tail(panel, "GENERAL:-", out, ga=ga)
        return out


# --------------------------------------------------------------------------
# Sheet rendering
# --------------------------------------------------------------------------
def to_matrix(panel, rows):
    """Lay the rows out in the house format.

    Returns (matrix, kinds) -- one kind per matrix row, so `housefmt` can band
    each row without having to re-derive it from the text.
    """
    m = [[""] * (len(HEADERS) + len(EXTRA)) for _ in range(HDR_ROW - 1)]
    kinds = [""] * (HDR_ROW - 1)
    for i, label in enumerate(DISCOUNT_LABELS):
        m[i][0] = ""        # discount VALUES are out of scope, deliberately
        m[i][1] = label
    m[13][0] = "SCHNEIDER"
    m[14][0] = panel["name"]
    m.append(HEADERS + EXTRA)
    kinds.append("header")

    hdr_row_no = HDR_ROW
    cur_feeder_row = None
    for r in rows:
        row_no = len(m) + 1
        line = [""] * (len(HEADERS) + len(EXTRA))
        line[0] = r["sr"]
        line[1] = r["item"]
        line[2] = r["desc"]
        line[3] = r["make"]
        line[5] = r["qty"]
        line[7] = r["unit"]
        if r["kind"] in ("feeder", "block"):
            cur_feeder_row = row_no
        elif r["kind"] == "section":
            # A new lettered band ends the previous block's reach. GENERAL's
            # rows are counted once each, not multiplied by anything.
            cur_feeder_row = None
        elif r["kind"] == "item":
            # TOTAL QTY is a formula, exactly as the source sheets do it:
            # per-feeder qty x the feeder count on the block header.
            line[6] = (f"=F{row_no}*F${cur_feeder_row}" if cur_feeder_row
                       else f"=F{row_no}")
        if r.get("net"):
            # GA-linked GENERAL rows carry a live Net Price -- these rows are
            # in panel-boq-pricing's EXCLUSIONS, so nothing else writes here
            line[10] = r["net"]
        line[12] = r["conf"]
        line[13] = r["basis"]
        m.append(line)
        kinds.append("block" if r["kind"] == "feeder" else r["kind"])
    assert m[hdr_row_no - 1][1] == "ITEM DESCRIPTION"
    return m, kinds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("schedule")
    ap.add_argument("kits")
    ap.add_argument("--sheet")
    ap.add_argument("--folder")
    ap.add_argument("--title")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--out-xlsx")
    ap.add_argument("--no-format", action="store_true",
                    help="write bare values, skip the house styling")
    ap.add_argument("--with-ga", action="store_true",
                    help="opt in to generating GA tabs and live-linking the "
                         "GENERAL rows (requires --expand). OFF by default: "
                         "costing and GA are now SEPARATE steps -- run the "
                         "panel-ga-build skill / build_ga.py for GA on its own.")
    ap.add_argument("--no-ga", action="store_true",
                    help="(deprecated -- GA is off by default now) no-op kept "
                         "for backward compatibility")
    ap.add_argument("--ga", help="GA master dir (default: _ga beside the "
                                 "kits dir). Only used with --with-ga.")
    ap.add_argument("--report")
    ap.add_argument("--service-account")
    ap.add_argument("--all-rows", action="store_true",
                    help="emit minority disagree-rows as REVIEW (the pre-lean "
                         "behaviour; validate/holdout use this path)")
    ap.add_argument("--client-only", action="store_true",
                    help="PHASE 1 (default deliverable): the sheet mirrors the "
                         "client input only -- client-named components + the "
                         "ASS/VSS meter-selector house rule, no kit expansion, "
                         "no MISC/GENERAL. Excludes the GA tabs.")
    ap.add_argument("--expand", action="store_true",
                    help="PHASE 2: the full kit-expanded sheet (accessories, "
                         "MISC. ITEMS, GENERAL). Opt in explicitly. GA tabs are "
                         "NOT bundled -- add --with-ga if you want them too.")
    args = ap.parse_args()

    # Client-only is the default first-phase deliverable; --expand opts into the
    # complete kit-expanded sheet.
    client_only = not args.expand

    with open(args.schedule, encoding="utf-8") as fh:
        sched = json.load(fh)
    km = load_kits(args.kits, args.service_account)
    b = Builder(km, lean=not args.all_rows, client_only=client_only)

    # GA (the fabrication side) is DECOUPLED from costing (user, 2026-07-21):
    # it is never auto-generated here -- opt in with --with-ga (which also needs
    # --expand, since client-only phase-1 has no GENERAL rows to link). GA on its
    # own is the panel-ga-build skill / build_ga.py. The GA master's absence
    # still degrades gracefully (GENERAL rows blank + REVIEW).
    gm = None
    if args.with_ga and client_only:
        print("  (--with-ga ignored: client-only phase-1 has no GENERAL rows; "
              "add --expand to build the full sheet with GA)")
    if args.no_ga:
        print("  (--no-ga is deprecated -- GA is off by default now)")
    if args.with_ga and not client_only:
        ga_dir = args.ga or (os.path.join(os.path.dirname(
            os.path.abspath(args.kits)), "_ga") if os.path.isdir(args.kits)
            else None)
        if ga_dir and os.path.isdir(ga_dir):
            gm = GA.load_ga(ga_dir)
        else:
            print("  (no GA master found -- GA tabs skipped, GENERAL rows "
                  "stay REVIEW; pass --ga or run learn_ga.py)")

    tabs, kinds = {}, {}
    ga_tabs = {}
    for panel in sched["panels"]:
        ga_model = GA.plan_ga(panel, gm) if gm else None
        rows = b.panel_rows(panel, ga=ga_model)
        tabs[panel["name"]], kinds[panel["name"]] = to_matrix(panel, rows)
        if ga_model:
            ga_tabs[panel["name"]] = GA.ga_matrix(ga_model)
            b.issues.extend(ga_model["issues"])
        n_item = sum(1 for r in rows if r["kind"] == "item")
        n_rev = sum(1 for r in rows if r["conf"] == "REVIEW")
        ga_note = ""
        if ga_model:
            ga_note = (f"  + GA ({ga_model['layout']['h_mm']:.0f}x"
                       f"{ga_model['layout']['w_mm']:.0f}x"
                       f"{ga_model['layout']['d_mm']:.0f})")
        print(f"  {panel['name']:<28} {n_item:4} item rows   {n_rev:3} REVIEW"
              f"{ga_note}")

    if args.preview:
        for name, m in tabs.items():
            print(f"\n=== {name} ===")
            for i, line in enumerate(m[HDR_ROW - 1:], HDR_ROW):
                if any(str(x).strip() for x in line):
                    print(f"  {i:3} | {str(line[0])[:5]:5} | {str(line[1])[:34]:36}"
                          f"| {str(line[2])[:34]:36}| {str(line[3])[:10]:12}"
                          f"| {str(line[5]):4}| {str(line[12]):7}| "
                          f"{str(line[13])[:44]}")

    if args.out_xlsx:
        import openpyxl

        import gafmt
        import housefmt
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        for name, m in tabs.items():
            ws = wb.create_sheet(name[:31])
            for line in m:
                ws.append(line)
            if not args.no_format:
                housefmt.apply(ws, kinds[name], hdr_row=HDR_ROW)
            # the GA tab sits immediately after its costing tab, the way
            # every reference workbook orders them
            if name in ga_tabs:
                gmx, gspec = ga_tabs[name]
                gws = wb.create_sheet(GA.ga_tab_name(name))
                for line in gmx:
                    gws.append(line)
                if not args.no_format:
                    gafmt.apply(gws, gspec)
        wb.save(args.out_xlsx)
        print(f"\n  wrote {args.out_xlsx}")

    if args.sheet or args.folder:
        import driveio
        import sheetio
        gc = sheetio.get_client(args.service_account)
        if args.sheet:
            sid = (sheetio._SHEET_ID_RE.search(args.sheet).group(1)
                   if "/d/" in args.sheet else args.sheet.strip())
        else:
            drive = driveio.get_drive(args.service_account)
            fid = driveio.folder_id(args.folder)
            title = args.title or f"COSTING - {sched.get('project','panel')}"
            sid = driveio.find_in_folder(drive, title, fid)
            if not sid:
                try:
                    sid = driveio.create_sheet_in_folder(drive, title, fid)
                except driveio.NeedsHumanCreatedSheet as e:
                    print(f"\n{e}\n")
                    raise SystemExit(3)
        import gafmt
        import housefmt
        ss = gc.open_by_key(sid)
        keep = set()
        for name, m in tabs.items():
            ws = sheetio.recreate_tab(ss, name[:31], rows=len(m) + 20,
                                      cols=len(HEADERS) + len(EXTRA) + 2)
            sheetio.write_matrix(ws, m)
            keep.add(name[:31])
            if not args.no_format:
                sheetio.batch_format(
                    ss, housefmt.sheets_requests(ws.id, kinds[name],
                                                 hdr_row=HDR_ROW))
            if name in ga_tabs:
                gmx, gspec = ga_tabs[name]
                gname = GA.ga_tab_name(name)
                gws = sheetio.recreate_tab(ss, gname, rows=len(gmx) + 10,
                                           cols=gspec["ncols"] + 2)
                sheetio.write_matrix(gws, gmx)
                keep.add(gname)
                if not args.no_format:
                    sheetio.batch_format(ss, gafmt.sheets_requests(gws.id,
                                                                   gspec))
        for w in ss.worksheets():
            if w.title not in keep:
                ss.del_worksheet(w)
        print(f"\n  https://docs.google.com/spreadsheets/d/{sid}")

    if b.issues:
        print(f"\n  {len(b.issues)} open question(s):")
        for i in b.issues:
            print(f"    - {i}")
    if args.report:
        os.makedirs(os.path.dirname(args.report), exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as fh:
            fh.write("# Costing build - assumptions & open questions\n\n")
            fh.write(f"Schedule: `{args.schedule}`\n\n")
            for i in b.issues:
                fh.write(f"- {i}\n")
        print(f"  wrote {args.report}")


if __name__ == "__main__":
    main()
