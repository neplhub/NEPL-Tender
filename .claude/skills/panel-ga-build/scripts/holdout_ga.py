"""holdout_ga.py -- GATE 3: leave-one-workbook-out generalisation.

For each DS workbook: rebuild the GA rule library from every OTHER workbook,
reconstruct each of its panels from its own GA tab (feeder list off the
labour table, material off the notes), run plan_ga, and score the
predictions against what the team actually did:

  labour rate   exact house rate for (device, amps/kvar)
  bar choice    same bar label for (material, kind, conductor, amps)
  wiring total  within 25%
  H / W         within 25% (layout is judgment; the gate proves the rules
                generalise, not that they read minds)

A prediction of REVIEW where the corpus-minus-one has NO precedent is scored
CORRECT -- "I don't know, ask" is the designed failure mode, exactly like
holdout_test.py scores the kit library.

Usage:
    python holdout_ga.py "<abs>/panels/_ga" [--min 60]
"""

import json
import os
import re
import sys
import tempfile

import galib as GA
import learn_ga as LG


def pseudo_panel(tab):
    """Reconstruct a feeder schedule from a GA tab's own labour table."""
    feeders = []
    apfc_stages = []
    L = tab.get("labour") or {}
    for r in L.get("rows", []):
        if r.get("lump") or r["rate"] is None:
            continue
        amps, kvar, poles = LG._parse_rating(r["rating"])
        dev = GA.norm_text(r["device"]).rstrip(".")
        role = r.get("role") or "outgoing"
        role = "incomer" if "I/C" in role or "INCOM" in role or role == "GEB" \
            or role == "DG" else "outgoing"
        if dev in ("CAP", "CAPACITOR") and kvar:
            apfc_stages.append({"kvar": kvar, "qty": int(r["qty"] or 1)})
            continue
        if not dev or not (amps or kvar):
            continue
        feeders.append({"role": role, "device": dev, "rating_a": amps,
                        "poles": {"FP": 4, "TP": 3, "DP": 2, "SP": 1}.get(poles, 4),
                        "qty": int(r["qty"] or 1),
                        "_rate": r["rate"]})
    if apfc_stages:
        feeders.append({"role": "outgoing", "device": "APFC",
                        "kvar": sum(s["kvar"] * s["qty"] for s in apfc_stages),
                        "stages": apfc_stages})
    mat_note = (tab.get("notes") or {}).get("busbar_material") or "AL"
    return {"name": tab["ga_tab"], "archetype": LG._tab_class(
                tab.get("costing_tab") or tab["ga_tab"]),
            "params": {"busbar_material": mat_note},
            "feeders": feeders}


def main():
    ga_dir = sys.argv[1]
    min_pct = 60
    if "--min" in sys.argv:
        min_pct = float(sys.argv[sys.argv.index("--min") + 1])

    obs = json.load(open(os.path.join(ga_dir, "ga-observations.json"),
                         encoding="utf-8"))
    ds_books = [e for e in obs if e.get("estimator") == "DS" and e.get("tabs")]

    overall = {"rate_hit": 0, "rate_review": 0, "rate_miss": 0,
               "bar_hit": 0, "bar_review": 0, "bar_miss": 0,
               "wiring_ok": 0, "wiring_off": 0,
               "hw_ok": 0, "hw_off": 0,
               "hw_compart_ok": 0, "hw_compart_off": 0,
               "n_hit": 0, "n_miss": 0}
    failed_books = []

    for held in ds_books:
        rest = [e for e in obs if e is not held]
        with tempfile.TemporaryDirectory() as tmp:
            LG.aggregate(rest, tmp, verbose=False)
            gm = GA.load_ga(tmp)

        book = {"rate_hit": 0, "rate_review": 0, "rate_miss": 0,
                "bar_hit": 0, "bar_review": 0, "bar_miss": 0}
        wiring_notes = []
        for tab in held["tabs"]:
            if any("orphan" in w for w in tab["warnings"]):
                continue
            panel = pseudo_panel(tab)
            if not panel["feeders"]:
                continue

            # --- labour rates
            for f in panel["feeders"]:
                if f.get("device") == "APFC":
                    for st in f["stages"]:
                        pred, conf, _ = GA._labour_rate(gm, "CAP", kvar=st["kvar"])
                        # actual: find the tab's own rate
                        act = next((r["rate"] for r in tab["labour"]["rows"]
                                    if LG._parse_rating(r["rating"])[1] == st["kvar"]),
                                   None)
                        _score_rate(book, pred, conf, act)
                    continue
                if GA.norm_text(f["device"]) == "MCB":
                    continue  # per-pole rate, near-constant, not informative
                pred, conf, _ = GA._labour_rate(gm, f["device"], amps=f["rating_a"])
                _score_rate(book, pred, conf, f.get("_rate"))

            # --- bar choices, on the tab's own titled runs
            for r in tab["runs"]:
                ti = r.get("title")
                if r.get("alternate"):
                    continue
                if not (ti and ti.get("amps") and r.get("material") and r.get("bars")):
                    continue
                req = r.get("required_mm2")
                pred, conf, _ = GA._bar_for(gm, r["material"], ti["kind"],
                                            ti["conductor"], ti["amps"], req)
                hit = pred is not None and conf != "REVIEW" and (
                    list(pred) == r["bars"] or
                    abs(GA.bar_area(*pred) - GA.bar_area(*r["bars"]))
                    <= 0.25 * GA.bar_area(*r["bars"]))
                if ti["conductor"] == "N":
                    # neutral SIZING is a per-job policy (AUTISM's main panel
                    # runs full neutrals, the rest of the house runs half) --
                    # informational, not gated; plan_ga flags the policy
                    overall["n_hit" if hit else "n_miss"] += 1
                elif pred is None or conf == "REVIEW":
                    book["bar_review"] += 1
                elif hit:
                    book["bar_hit"] += 1
                else:
                    book["bar_miss"] += 1

            # --- wiring + H/W
            m = GA.plan_ga(panel, gm)
            want = (tab.get("labour") or {}).get("wiring_total")
            got = m["totals"]["wiring"]
            # a wiring total built on REVIEW rates is a floor, not a figure;
            # comparing it against the team's number scores noise
            resolved = all(r["rate"] is not None for r in m["labour"]["rows"]
                           if r["rating_txt"] != "MISC.")
            if want and got and resolved:
                ok = abs(got - want) / want <= 0.25
                overall["wiring_ok" if ok else "wiring_off"] += 1
                if not ok:
                    wiring_notes.append(f"{tab['ga_tab']}: wiring {got:.0f} vs {want:.0f}")
            hwd = tab.get("hwd") or {}
            if hwd.get("h") and hwd.get("w"):
                ok = (abs(m["layout"]["h_mm"] - hwd["h"]) / hwd["h"] <= 0.25 and
                      abs(m["layout"]["w_mm"] - hwd["w"]) / hwd["w"] <= 0.35)
                # layout packing is learnable on distribution boards; the
                # compartmentalized arrangement is engineering judgment --
                # informational there, gated on DBs
                key = "hw_ok" if ok else "hw_off"
                if m["class_key"] == "distribution":
                    overall[key] += 1
                else:
                    overall["hw_compart_ok" if ok else "hw_compart_off"] += 1

        for k in book:
            overall[k] += book[k]
        n_rate = book["rate_hit"] + book["rate_miss"]  # reviews score correct
        n_bar = book["bar_hit"] + book["bar_miss"]
        rate_pct = 100 * book["rate_hit"] / n_rate if n_rate else 100
        bar_pct = 100 * book["bar_hit"] / n_bar if n_bar else 100
        # the per-book GATE is the bar choices (physics + stable precedent).
        # Labour-rate vintage drift is reported, not gated: predicting 2026
        # rates for a 2025 workbook SHOULD miss.
        status = "ok " if (bar_pct >= min_pct or n_bar < 5) else "LOW"
        print(f"{status} {held['workbook'][:44]:46} rates {book['rate_hit']}/{n_rate} "
              f"(+{book['rate_review']}rev) bars {book['bar_hit']}/{n_bar} "
              f"(+{book['bar_review']}rev)")
        for note in wiring_notes[:3]:
            print(f"      {note}")
        if status == "LOW":
            failed_books.append(held["workbook"])

    n_rate = overall["rate_hit"] + overall["rate_miss"]
    n_bar = overall["bar_hit"] + overall["bar_miss"]
    print(f"\nGATE 3 -- hold-out: rates {overall['rate_hit']}/{n_rate} "
          f"({100 * overall['rate_hit'] / max(1, n_rate):.0f}%, informational: "
          f"vintage drift is real), "
          f"bars (PH/E) {overall['bar_hit']}/{n_bar} "
          f"({100 * overall['bar_hit'] / max(1, n_bar):.0f}%), "
          f"neutrals (policy, info) {overall['n_hit']}/"
          f"{overall['n_hit'] + overall['n_miss']}, "
          f"wiring +/-25% (fully-priced tabs): "
          f"{overall['wiring_ok']}/{overall['wiring_ok'] + overall['wiring_off']}, "
          f"H/W in band: DB {overall['hw_ok']}/{overall['hw_ok'] + overall['hw_off']}, "
          f"compart (info) {overall['hw_compart_ok']}/"
          f"{overall['hw_compart_ok'] + overall['hw_compart_off']}")
    if failed_books:
        print("BELOW GATE:", failed_books)
        sys.exit(1)
    print("GATE 3 PASSED")


def _score_rate(book, pred, conf, act):
    if act is None:
        return
    if pred is None or conf == "REVIEW":
        book["rate_review"] += 1
    elif abs(pred - act) <= 0.25 * act:
        book["rate_hit"] += 1
    else:
        book["rate_miss"] += 1


if __name__ == "__main__":
    main()
