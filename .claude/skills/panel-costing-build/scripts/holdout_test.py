"""Leave-one-workbook-out regression gate.

    python holdout_test.py "<abs>/Documents/Darshna Shah" [--min 70]

Learns the kits from every workbook EXCEPT one, then scores how much of the
held-out workbook the library could reconstruct. Reports the MATCH rate (higher
is better) per workbook.

This is the honest measure. Validating against a sheet that is itself in the
library proves only that we can copy. This measures what happens on a panel the
library has never seen -- which is every real job.

What it is really guarding is the FAILURE MODE. The gaps must stay of the form
"this device is not in the library yet" (the ATS exists only in BOQ-1 in the
whole corpus; DP RCCBs only in SLD-1), never "here is a confident wrong kit".
If a workbook's score collapses after a change to the kit model, the library has
started generalising where it should be saying REVIEW.
"""
import argparse
import collections
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import costinglib as CL  # noqa: E402
import learn_kits as LK  # noqa: E402


def blocks_of(root, source):
    """Every feeder block of one source workbook, tagged with its archetype."""
    wbkey, rel, tabmap = source
    path = os.path.join(root, rel)
    if not os.path.exists(path):
        return []
    wb = openpyxl.load_workbook(path, data_only=True)
    out = []
    for tab, arch in tabmap.items():
        if tab not in wb.sheetnames:
            continue
        ws = wb[tab]
        hrow = LK.find_header(ws)
        if not hrow:
            continue
        for blk in LK.walk(ws, hrow):
            if not blk["rows"] or blk["role"] == "tail":
                continue
            f = CL.parse_feeder(blk["header"])
            if not f["device"]:
                continue
            out.append({
                "wb": wbkey, "tab": tab, "arch": arch, "device": f["device"],
                "role": blk["role"], "header": blk["header"],
                "rows": {CL.canon_item(r["item"]) for r in blk["rows"]},
            })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--min", type=float, default=70.0,
                    help="fail if any DS-house workbook drops below this")
    args = ap.parse_args()

    all_blocks = {s[0]: blocks_of(args.root, s) for s in LK.SOURCES}

    print(f"{'HELD-OUT':10} {'blocks':>6} {'rows':>5} {'RAW':>5} {'COVERED':>8}   "
          f"device seen nowhere else (a gap, not a regression)")
    print("-" * 100)
    worst = 100.0
    for hold in all_blocks:
        target = all_blocks[hold]
        if not target:
            continue
        donors = [b for k, v in all_blocks.items() if k != hold for b in v]
        donor_devices = {(d["device"], d["role"]) for d in donors}
        donor_archs = {d["arch"] for d in donors}

        tot = got = 0            # raw: everything
        c_tot = c_got = 0        # covered: only devices that exist elsewhere
        orphan = collections.Counter()
        bad = []
        for t in target:
            n = len(t["rows"])
            tot += n
            best = 0.0
            for d in donors:
                # Same device + role. Archetype is deliberately NOT required
                # here: a brand-new job may well be an archetype we have no
                # example of, and this measures exactly that case.
                if d["device"] != t["device"] or d["role"] != t["role"]:
                    continue
                best = max(best, len(t["rows"] & d["rows"]) / max(1, n))
            got += best * n

            if (t["device"], t["role"]) not in donor_devices:
                # No example of this device anywhere else in the corpus. The
                # library CANNOT know it, and the build says REVIEW rather than
                # inventing a kit -- which is the behaviour we want. Scoring it
                # as a failure would punish exactly the right answer.
                orphan[t["device"]] += n
                continue
            if t["arch"] not in donor_archs:
                # Same reasoning, one level up: this workbook is the ONLY
                # source of its archetype (a different estimator's style --
                # IMCC-DT, PDB-DC, plug-socket-DC...). Kit selection is
                # archetype-strict precisely so estimators never blend, so a
                # library built without this workbook cannot know its style.
                # Cross-scoring it against another estimator's kits punishes
                # the separation the RAYZON rule demands.
                orphan[f"{t['arch']} (archetype)"] += n
                continue
            c_tot += n
            c_got += best * n
            if best <= 0.5:
                bad.append(f"{t['header'][:20]}({n}r,{best*100:.0f}%)")

        raw = got / max(1, tot) * 100
        cov = c_got / max(1, c_tot) * 100 if c_tot else 100.0
        worst = min(worst, cov)
        note = ", ".join(f"{d} ({n}r)" for d, n in orphan.most_common(3)) or "--"
        print(f"{hold:10} {len(target):6} {tot:5} {raw:4.0f}% {cov:7.0f}%   {note}")
        for x in bad[:2]:
            print(f"{'':34}   POORLY COVERED: {x}")

    print()
    print("  RAW     = every block, including devices no other sheet contains.")
    print("  COVERED = only devices the library could possibly know. This is the")
    print("            gate: a drop here means the kit model itself regressed.")
    print()
    if worst < args.min:
        print(f"FAIL: a held-out workbook scored {worst:.0f}% COVERED, below the "
              f"{args.min:.0f}% floor. The kit library has regressed.")
        return 1
    print(f"PASS: every held-out workbook >= {args.min:.0f}% COVERED "
          f"(worst {worst:.0f}%).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
