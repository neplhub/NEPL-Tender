"""Compare a generated costing sheet against the team's real one, row by row.

    python validate_costing.py "<feeder-schedule.json>" "<kits dir>" \
        "<reference workbook.xlsx>" --map "COMMON AREA PANEL - 1=COMMON-1,..." \
        [--report PATH]

Reports agreement on the ITEM DESCRIPTION sequence and the block quantities, and
lists EVERY disagreement. A disagreement is only acceptable if it is explained --
so the known-bad rows in the reference sheets are listed as expected differences
rather than quietly passed.
"""
import argparse
import collections
import difflib
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_costing as BC  # noqa: E402
import costinglib as CL  # noqa: E402
import learn_kits as LK  # noqa: E402

# Rows the reference sheets get wrong. We do NOT reproduce these; the validator
# names them so a difference here reads as correct behaviour, not a regression.
KNOWN_BAD = {
    "BOQ-3 APFC!F96": "100 kVAr block priced at qty 4 (=710 kVAr) against a "
                      "stated 510 kVAr bank; should be 2",
    "BOQ-3 PCC:197": "'125A FP MCCN' - typo for MCCB",
    "SLD-3 Utility:20": "SPREADER LINK with qty 0",
    "SLD-1 SUB-1": "block header says '25A DP MCCB' over an RCCB row",
    "BOQ-3 APFC:20": "800A **TP** MCCB fitted with a **4P** spreader link",
    "BOQ-3 PCC:630A": "CT printed as 630/5A; 630 is not a standard CT primary "
                      "(600 is) -- the reference itself uses 600/5A",
}


_UNIT_RE = __import__("re").compile(r"(\d)\s+(A|KA|SQMM|V|KVAR)\b")


def spec_key(desc):
    """Comparison key for a DESCRIPTION.

    Collapses the space before a unit and the trailing period, because the
    source sheets are inconsistent with themselves about both -- BOQ-1 writes
    '16 A' on one capacitor stage and '63A' on the next, and '2.5 SQMM' and
    '2.5 SQMM.' both appear. We emit one canonical form. Counting that as a spec
    defect would bury the differences that actually matter.
    """
    t = CL.norm_text(desc)
    t = _UNIT_RE.sub(r"\1\2", t)
    return t.rstrip(". ")


def key_of(item, block):
    """Comparison key for one row.

    GENERAL rows are folded through canon_general on BOTH sides. The reference
    embeds the GA panel size and busbar cross-section inline ('... PANEL SIZE :-
    2100MM H X 2450MM W ...'); we deliberately leave those out, because they are
    GA-sheet outputs and out of scope. Comparing the raw strings would score that
    intended omission as a mismatch and hide the rows that genuinely differ.
    """
    if "GENERAL" in block:
        return LK.canon_general(item)[:60]
    return CL.canon_item(item)


def ref_blocks(path, tab):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[tab]
    hrow = LK.find_header(ws)
    return LK.walk(ws, hrow)


def gen_blocks(schedule, kits, panel_name, ga_dir=None):
    with open(schedule, encoding="utf-8") as fh:
        sched = __import__("json").load(fh)
    panel = next(p for p in sched["panels"] if p["name"] == panel_name)
    b = BC.Builder(BC.load_kits(kits))
    ga_model = None
    if ga_dir:
        # --ga: generate the way the real build now does, with the GENERAL
        # rows live-linked and the size/bar text inline. canon_general folds
        # that text on both sides, so agreement must not move -- if it does,
        # the GA fill broke the row identity, which is exactly what this
        # mode exists to catch.
        import galib as GA
        ga_model = GA.plan_ga(panel, GA.load_ga(ga_dir))
    rows = b.panel_rows(panel, ga=ga_model)
    blocks, cur = [], None
    for r in rows:
        if r["kind"] == "feeder":
            cur = {"header": CL.norm_text(r["item"]), "qty": r["qty"],
                   "rows": [], "specs": []}
            blocks.append(cur)
        # MISC. ITEMS bands as a block, GENERAL as a section -- match on the
        # name, so neither one falls out of the comparison if that changes.
        # Any OTHER named tail (COMMON ACCESSORIES FOR IMCC) is a block too;
        # only the structural INCOMER/OUTGOING/TOTAL bands are not.
        elif r["kind"] in ("section", "block") and r["item"] not in (
                "INCOMER", "OUTGOING FEEDERS", "TOTAL"):
            cur = {"header": CL.norm_text(r["item"]), "qty": 1,
                   "rows": [], "specs": []}
            blocks.append(cur)
        elif r["kind"] == "item" and cur is not None:
            cur["rows"].append(key_of(r["item"], cur["header"]))
            cur["specs"].append((key_of(r["item"], cur["header"]),
                                 spec_key(r["desc"])))
    return blocks, b.issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("schedule")
    ap.add_argument("kits")
    ap.add_argument("reference")
    ap.add_argument("--map", required=True,
                    help="'<panel name>=<reference tab>,...'")
    ap.add_argument("--ga", help="GA master dir: generate WITH the GA fill "
                                 "(live links + inline size text) and prove "
                                 "agreement does not move")
    ap.add_argument("--report")
    args = ap.parse_args()

    pairs = [p.split("=", 1) for p in args.map.split(",")]
    lines, tot_match, tot_rows = [], 0, 0
    qty_ok = qty_bad = 0
    spec_ok = spec_bad = 0

    for panel_name, tab in pairs:
        gen, issues = gen_blocks(args.schedule, args.kits, panel_name.strip(),
                                 ga_dir=args.ga)
        ref = ref_blocks(args.reference, tab.strip())
        ref = [{"header": b["header"], "qty": b["feeder_qty"],
                "rows": [key_of(r["item"], b["header"]) for r in b["rows"]],
                "specs": [(key_of(r["item"], b["header"]), spec_key(r["desc"]))
                          for r in b["rows"]]}
               for b in ref if b["rows"]]

        lines.append(f"\n## {panel_name.strip()}  vs  {tab.strip()}")
        lines.append(f"  generated {len(gen)} blocks, reference {len(ref)} blocks")

        used = set()
        for g in gen:
            # Match on the block header; fall back to the closest one.
            cands = [i for i, r in enumerate(ref)
                     if i not in used and r["header"] == g["header"]]
            if not cands:
                close = difflib.get_close_matches(
                    g["header"], [r["header"] for i, r in enumerate(ref)
                                  if i not in used], n=1, cutoff=0.75)
                cands = [i for i, r in enumerate(ref)
                         if i not in used and close and r["header"] == close[0]]
            if not cands:
                lines.append(f"  [+] {g['header']}  ({len(g['rows'])} rows) "
                             f"- NOT IN REFERENCE")
                tot_rows += len(g["rows"])
                continue
            # Two blocks can share a header -- Yash's PCC has TWO '1250A FP
            # ACB' incomers (mains + DG). Pairing on the header alone crosses
            # them and reports the DG kit's rows as the mains block's misses.
            # Among same-header candidates, take the best row overlap.
            i = max(cands, key=lambda i_: len(set(g["rows"])
                                              & set(ref[i_]["rows"])))
            used.add(i)
            r = ref[i]

            inter = len(set(g["rows"]) & set(r["rows"]))
            recall = inter / max(1, len(set(r["rows"])))
            tot_match += inter
            tot_rows += len(set(r["rows"]))

            if CL.norm_num(g["qty"]) == CL.norm_num(r["qty"]):
                qty_ok += 1
                q = f"qty {CL.norm_num(g['qty'])} OK"
            else:
                qty_bad += 1
                q = (f"** QTY {CL.norm_num(g['qty'])} vs reference "
                     f"{CL.norm_num(r['qty'])} **")
            lines.append(f"  {g['header']:<26} {recall*100:3.0f}%  {q}")

            missing = [x for x in r["rows"] if x not in set(g["rows"])]
            extra = [x for x in g["rows"] if x not in set(r["rows"])]
            for x in missing:
                lines.append(f"        - missing: {x}")
            for x in extra:
                lines.append(f"        + extra:   {x}")

            # DESCRIPTION is a compulsory output column, so it must be compared
            # too. Checking only the item names and the quantities hid a real
            # bug: every capacitor stage was emitted with the SAME parts (a
            # 60 kVAr contactor on a 5 kVAr stage) and still scored 100%.
            # Compare as a MULTISET per item, not a dict. A block legitimately
            # repeats an item with different specs -- the ATS carries CONTROL MCB
            # twice (SP x3 and FP x1) -- and collapsing those into one key scores
            # a correct row as a mismatch.
            refspec = collections.defaultdict(list)
            for item, desc in r["specs"]:
                refspec[item].append(desc)
            for item, desc in g["specs"]:
                if item not in refspec or not refspec[item]:
                    continue
                d = spec_key(desc)
                if d in refspec[item]:
                    refspec[item].remove(d)
                    spec_ok += 1
                    continue
                want = refspec[item].pop(0)
                if not want:
                    # The reference left DESCRIPTION empty and we filled it.
                    # DESCRIPTION is a compulsory output column, so supplying it
                    # is the point -- not a defect to be scored against us.
                    spec_ok += 1
                    continue
                if not d:
                    spec_bad += 1
                    lines.append(f"        ~ SPEC {item}: BLANK, reference has "
                                 f"{want!r}")
                    continue
                spec_bad += 1
                lines.append(f"        ~ SPEC {item}: "
                             f"got {desc!r} vs reference {want!r}")

        for i, r in enumerate(ref):
            if i not in used:
                lines.append(f"  [-] {r['header']} ({len(r['rows'])} rows) "
                             f"- IN REFERENCE, NOT GENERATED")
                tot_rows += len(set(r["rows"]))

        if issues:
            lines.append("  open questions:")
            for x in issues:
                lines.append(f"    - {x}")

    pct = tot_match / max(1, tot_rows) * 100
    spec_pct = spec_ok / max(1, spec_ok + spec_bad) * 100
    head = [f"# Costing validation", "",
            f"**Row agreement (ITEM DESCRIPTION): {tot_match}/{tot_rows} = {pct:.0f}%**",
            f"**Spec agreement (DESCRIPTION): {spec_ok}/{spec_ok + spec_bad} "
            f"= {spec_pct:.0f}%**",
            f"Block quantities: {qty_ok} exact, {qty_bad} mismatched.", "",
            "Known-bad rows in the reference sheets (a difference here is "
            "CORRECT behaviour, not a regression):"]
    for k, v in KNOWN_BAD.items():
        head.append(f"  - {k}: {v}")

    out = "\n".join(head + lines)
    print(out)
    if args.report:
        os.makedirs(os.path.dirname(args.report), exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as fh:
            fh.write(out)
        print(f"\n  wrote {args.report}")


if __name__ == "__main__":
    main()
