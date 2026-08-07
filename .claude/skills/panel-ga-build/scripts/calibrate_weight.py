"""calibrate_weight.py -- fit the enclosure-weight model on the team's own
GA sheets and write weight_model.json.

Model: an enclosure is sheet steel; weight is proportional to the sheet area
used --
    kg  =  k_env * envelope_m2  +  k_part * partition_m2
where envelope = 2(HW + HD + WD) and partition = (sections-1) * H * D.

TWO construction classes, fitted separately (a corpus finding, not an
assumption): compartmentalized gear panels (PCC / MCC / IMCC / APFC) carry
far more internal steel per m2 than simple distribution boards. One blended
fit mispredicts the boards by ~30%; split, both classes sit inside ~+/-17%.

Only a tab's FIRST weight block calibrates (block_index 0): a second block
is a second enclosure whose dimensions the tab does not carry.

The residual band becomes the low/high range the generated GA shows, the
way the team's own sheets carry a low/high pair.

Usage:
    python calibrate_weight.py "<abs>/panels/_ga"
"""

import json
import os
import re
import sys

COMPARTMENTALIZED = {"PCC", "MCC", "IMCC", "APFC", "SCREW"}


def klass(cls):
    return "compartmentalized" if cls in COMPARTMENTALIZED else "distribution"


def depth_mm(a):
    """Numeric depth; '1200/1000' split-depth text -> the larger figure."""
    if a.get("d"):
        return float(a["d"])
    t = a.get("d_text") or ""
    nums = [float(x) for x in re.findall(r"\d{3,4}", t)]
    return max(nums) if nums else None


def features(h, w, d, n_sections):
    hm, wm, dm = h / 1000.0, w / 1000.0, d / 1000.0
    env = 2 * (hm * wm + hm * dm + wm * dm)
    part = max(0, (n_sections or 1) - 1) * hm * dm
    return env, part


def fit(points):
    """Least squares for kg = k_env*env + k_part*part (2x2 normal equations)."""
    sxx = sxy = syy = sxk = syk = 0.0
    for env, part, kg in points:
        sxx += env * env
        sxy += env * part
        syy += part * part
        sxk += env * kg
        syk += part * kg
    det = sxx * syy - sxy * sxy
    if abs(det) < 1e-9:
        return sxk / sxx, 0.0
    k_env = (sxk * syy - syk * sxy) / det
    k_part = (syk * sxx - sxk * sxy) / det
    if k_part < 0:  # envelope alone explains it better; say so honestly
        return sxk / sxx, 0.0
    return k_env, k_part


def main():
    ga_dir = sys.argv[1]
    anchors = json.load(open(os.path.join(ga_dir, "weight_anchors.json"),
                             encoding="utf-8"))

    by_class = {}
    seen = set()
    for a in anchors:
        if a["estimator"] == "JP" or a.get("block_index", 0) != 0:
            continue
        d = depth_mm(a)
        if not (a.get("kg") and a.get("h") and a.get("w_mm") and d):
            continue
        key = (a["h"], a["w_mm"], d, a["kg"])  # master-reference copies dupe
        if key in seen:
            continue
        seen.add(key)
        env, part = features(a["h"], a["w_mm"], d, a.get("n_sections"))
        rec = {**a, "d_used": d, "env_m2": round(env, 3),
               "part_m2": round(part, 3)}
        by_class.setdefault(klass(a["cls"]), []).append(rec)

    model = {"formula": "kg = k_env*2(HW+HD+WD)_m2 + k_part*(sections-1)*HD_m2",
             "classes": {}, "compartmentalized_classes": sorted(COMPARTMENTALIZED)}
    for cls, recs in sorted(by_class.items()):
        pts = [(r["env_m2"], r["part_m2"], r["kg"]) for r in recs]
        k_env, k_part = fit(pts)
        resid = []
        for r in recs:
            pred = k_env * r["env_m2"] + k_part * r["part_m2"]
            r["pred_kg"] = round(pred, 1)
            r["resid_pct"] = round(100 * (r["kg"] - pred) / r["kg"], 1)
            resid.append((r["kg"] - pred) / r["kg"])
        rs = sorted(resid)
        band = [round(100 * rs[max(0, int(0.1 * len(rs)))], 1),
                round(100 * rs[int(0.9 * len(rs)) - 1], 1)]
        model["classes"][cls] = {
            "k_env": round(k_env, 3), "k_part": round(k_part, 3),
            "n_anchors": len(recs), "residual_band_pct": band,
            "anchors": [{k: r.get(k) for k in
                         ("workbook", "tab", "cls", "kg", "h", "w_mm",
                          "d_used", "n_sections", "pred_kg", "resid_pct",
                          "c_channel")} for r in recs],
        }
        print(f"{cls}: n={len(recs)} k_env={k_env:.2f} k_part={k_part:.2f} "
              f"band={band}%")
        for r in sorted(recs, key=lambda r: -abs(r["resid_pct"]))[:3]:
            print(f"  worst: {r['tab']:22} kg={r['kg']:>7} "
                  f"pred={r['pred_kg']:>8} ({r['resid_pct']:+.1f}%)")

    out = os.path.join(ga_dir, "weight_model.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(model, fh, indent=1, ensure_ascii=False)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
