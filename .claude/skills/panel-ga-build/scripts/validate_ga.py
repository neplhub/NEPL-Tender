"""validate_ga.py -- GATE 2: arithmetic replication.

Feed the team's OWN inputs (extracted into ga-observations.json) through our
model of the GA template and require their own outputs back, to +/-1%:

  wiring   sum(feeder labour) * uplift            == their wiring cell
  run      (kg/m /1000) * length                  == their weight cell
           weight * rate                          == their cost cell
           amps / cd                              == their required-mm2 cell
  weight   kg * rate (+ C-channel)                == their enclosure cost
  kg total cost / rate                            == their busbar-kg cell
  labour   amps*rate*count / covered SUM cells    == their BB-labour total

This tier tests TEMPLATE SEMANTICS, not judgment -- any miss is a bug in our
reading of the template (or a genuine error in the reference sheet, which
must then be listed in KNOWN_BAD with a reason, never silently tolerated).

Usage:
    python validate_ga.py "<abs>/panels/_ga" [--verbose]
"""

import json
import os
import sys

TOL = 0.01

# Reference-sheet quirks verified BY HAND -- each entry is a deviation in the
# team's own workbook, not in our model. Keyed (workbook prefix, tab, check).
KNOWN_BAD = {
    # AUTISM GA tabs: the low/high pair sits in merged cells one row off the
    # template; extraction reads them fine, no entries needed so far.
}


def close(a, b, tol=TOL):
    if a is None or b is None:
        return False
    if b == 0:
        return abs(a) < 1e-6
    return abs(a - b) / abs(b) <= tol


def main():
    ga_dir = sys.argv[1]
    verbose = "--verbose" in sys.argv
    obs = json.load(open(os.path.join(ga_dir, "ga-observations.json"),
                         encoding="utf-8"))

    n_pass = n_fail = n_skip = 0
    failures = []
    stale_required = []

    def check(src, name, got, want, tol=TOL):
        nonlocal n_pass, n_fail
        key = (src[0].split("_")[0], src[1], name)
        if close(got, want, tol):
            n_pass += 1
            if verbose:
                print(f"  ok   {src[1]:22} {name:28} {got and round(got,2)}")
        elif key in KNOWN_BAD:
            n_pass += 1
        else:
            n_fail += 1
            failures.append(f"{src[0][:30]:32} {src[1]:22} {name:28} "
                            f"got={got and round(got,3)} want={want and round(want,3)}")

    for e in obs:
        if "error" in e:
            continue
        for t in e.get("tabs", []):
            src = (e["workbook"], t["ga_tab"])

            # --- wiring: sum of rows * uplift
            L = t.get("labour")
            if L and L["uplift"] and L["wiring_total"]:
                s = sum(r["value"] or 0 for r in L["rows"])
                check(src, "wiring = sum(labour)*uplift",
                      s * L["uplift"], L["wiring_total"])
            else:
                n_skip += 1

            # --- each busbar run
            for r in t["runs"]:
                cell = r["cell"]
                if r["kg_per_m"] and r["length_mm"] and r["weight_kg"]:
                    check(src, f"run {cell} weight",
                          r["kg_per_m"] / 1000.0 * r["length_mm"],
                          r["weight_kg"])
                if r["weight_kg"] and r["rate"] and r["cost"]:
                    check(src, f"run {cell} cost",
                          r["weight_kg"] * r["rate"], r["cost"])
                # the required-mm2 cell: replicate ITS OWN arithmetic
                # (numerator / cd, halved for neutral). Title-vs-formula amp
                # mismatches are the TEAM'S stale copy-paste scratch -- the
                # chosen bar and price never read that cell -- so they are
                # counted as corpus warnings, never as our failures.
                ti = r.get("title")
                if r.get("req_amps") and r["cd"] and r["required_mm2"]:
                    want = r["req_amps"] / r["cd"]
                    if r.get("req_half"):
                        want /= 2
                    check(src, f"run {cell} required mm2",
                          want, r["required_mm2"])
                    if ti and ti.get("amps") and ti["amps"] != r["req_amps"]:
                        stale_required.append(
                            f"{src[0][:30]:32} {src[1]:20} {cell}: title "
                            f"{ti['amps']}A but formula divides {r['req_amps']:g}A")

            # --- weight blocks
            for i, w in enumerate(t.get("weight_blocks", [])):
                if w["kg"] and w["rate"] and w["cost"]:
                    check(src, f"weight[{i}] cost = kg*rate",
                          w["kg"] * w["rate"], w["cost"])
                if w["cost"] and w["total"] is not None:
                    check(src, f"weight[{i}] total = cost+channel",
                          w["cost"] + (w["c_channel"] or 0), w["total"])

            # --- kg totals
            for kt in t.get("kg_totals", []):
                if kt["cost"] and kt["rate"] and kt["kg"]:
                    check(src, f"kg total {kt['cell']}",
                          kt["cost"] / kt["rate"], kt["kg"])

            # --- bb labour items
            for i in t["bb_labour"]["items"]:
                if i["kind"] == "per_amp" and i["value"]:
                    check(src, f"bb labour {i['cell']}",
                          i["amps"] * i["rate"] * i["count"], i["value"])

    print(f"\nGATE 2 -- arithmetic replication: "
          f"{n_pass} pass, {n_fail} fail, {n_skip} skipped")
    if stale_required:
        print(f"corpus warnings ({len(stale_required)} stale neutral/copy "
              f"'required' cells in the TEAM's sheets -- non-load-bearing):")
        for s in stale_required[:15]:
            print("  ", s)
        if len(stale_required) > 15:
            print(f"   ... and {len(stale_required) - 15} more")
    if failures:
        print("FAILURES:")
        for f in failures[:60]:
            print(" ", f)
        sys.exit(1)
    print("ALL GREEN")


if __name__ == "__main__":
    main()
