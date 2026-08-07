"""Look up which gland fits a cable, and what it and its shroud cost.

    python find_gland.py "<termination-master.xlsx>" --od 34.5
    python find_gland.py "<master>" --od 34.5 --armoured --flameproof IIA-IIB
    python find_gland.py "<master>" --od 34.5 --thread METRIC
    python find_gland.py "<master>" --code "MCF 07"
    python find_gland.py "<master>" --cable "3.5C x 95 Al armoured"
    python find_gland.py "<master>" --od 34.5 --discount 45

READ-ONLY. This is a query helper over the ingested price book, not the pricing
step: it proposes every gland whose OD band contains the cable and shows the
printed list price for each thread standard, plus the matching shroud.

`--cable` looks the diameter up in the `cable_od` sheet instead of being told
it, which closes the loop from a BOQ line to a gland. If the cable is not in
that reference it SAYS SO and stops -- a guessed diameter is the wrong band,
and the wrong band is the wrong gland.

Two things it will not do:
  * it will not pick one answer when the list offers several. A diameter sits in
    more than one series, and the endpoints of neighbouring bands overlap.
  * it applies no discount unless you pass one. Trade terms are NOT stored --
    they move per job and per negotiation, and a stale stored discount would
    quote a wrong net price with full confidence. `--discount 45` shows list
    and net side by side; without it you get list price only.
"""
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termlib as TL  # noqa: E402


def main(master, od=None, code=None, armour=None, gas=None, thread=None,
         family=None, discount=None, cable=None):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1

    rows = [r for r in TL.read_sheet(master, "catalog")
            if not r.get("superseded")]
    glands = [r for r in rows if r.get("item_class") == "GLAND"]
    shrouds = [r for r in rows if r.get("item_class") == "SHROUD"]

    if cable:
        od, why, spec = _od_for_cable(master, cable)
        if od is None:
            print(why)
            return 1
        print(why + "\n")
        # a cable's own armouring decides which gland range applies
        if armour is None and spec.get("armour"):
            armour = spec["armour"]

    if code:
        want = TL.norm_code(code)
        hits = [g for g in glands if TL.norm_code(g["product_code"]) == want]
        if not hits:
            print(f"No gland with code {code!r} in the book.")
            return 1
    else:
        hits = [g for g in glands
                if TL.band_contains(od, g.get("od_min_mm"), g.get("od_max_mm"))]
        if armour:
            hits = [g for g in hits
                    if TL.norm_text(g.get("armour_applicability"))
                    == TL.norm_text(armour)]
        if gas:
            hits = [g for g in hits
                    if TL.norm_text(g.get("gas_group")) == TL.norm_text(gas)]
        if family:
            hits = [g for g in hits
                    if TL.norm_text(family) in TL.norm_text(g.get("product_family"))]
    if thread:
        hits = [g for g in hits
                if TL.norm_text(g.get("thread_standard")) == TL.norm_text(thread)]

    if not hits:
        print(f"No gland in the book fits OD {od} mm with those filters.")
        print("The book currently holds only what has been ingested -- check "
              "report_ingestion_log.py before concluding a part does not exist.")
        return 1

    # Group the thread variants of one code back together for display.
    by_code = defaultdict(list)
    for g in hits:
        by_code[(g["brand"], g["product_code"])].append(g)

    shroud_for = {TL.norm_code(s.get("fits_code")): s
                  for s in shrouds if s.get("fits_code")}

    header = (f"OD {od} mm" if od is not None else f"code {code}")
    print(f"{len(by_code)} gland(s) in the book for {header}"
          + (f", {thread} thread" if thread else "") + ":\n")
    if discount:
        print(f"  list price and net at {discount:g}% off\n")

    for (brand, pcode), variants in sorted(
            by_code.items(), key=lambda kv: kv[0][1]):
        g = variants[0]
        synth = " [our identity - supplier prints no part number]" \
            if TL.is_synthetic(pcode) else ""
        print(f"  {brand}  {pcode}{synth}")
        print(f"     {g.get('product_family')}")
        print(f"     fits cable OD {g.get('od_min_mm')}-{g.get('od_max_mm')} mm"
              f" | {g.get('armour_applicability')}"
              f" | {g.get('protection_ip') or '-'}"
              f" | gas group {g.get('gas_group')}")
        for v in sorted(variants, key=lambda r: str(r.get("thread_standard"))):
            pack = v.get("pack_per_box")
            print(f"       {str(v.get('thread_standard')):<7}"
                  f" {str(v.get('thread_size') or ''):<12}"
                  f" Rs {v.get('rate'):>10,.2f}"
                  + _net(v.get("rate"), discount)
                  + (f"   ({pack}/box)" if pack else ""))
        s = shroud_for.get(TL.norm_code(pcode))
        if s is not None:
            print(f"       shroud  {'':<12} Rs {s.get('rate'):>10,.2f}"
                  + _net(s.get("rate"), discount)
                  + f"   ({s.get('product_code')})")
        else:
            print("       shroud  -- none printed against this gland")
        print()

    if discount:
        print(f"List is ex-works; net is list less {discount:g}%. Taxes and "
              "packing extra. The discount was supplied for this query and is "
              "NOT stored.")
    else:
        print("All figures are PRINTED LIST PRICES, ex-works. Taxes and "
              "packing extra. Pass --discount <pct> to see net.")
    if od is not None and len(by_code) > 1:
        print("More than one gland fits: the bands of neighbouring series "
              "overlap, and armoured / unarmoured / flameproof are different "
              "products. Pick on the cable and the installation, not on price.")
    return 0


def _net(rate, discount):
    """The net figure printed beside a list price, or nothing without one."""
    if not discount or rate is None:
        return ""
    return f"   net {float(rate) * (1 - discount / 100.0):>9,.2f}"


_CORES_RE = re.compile(r"(\d+(?:\.\d+)?)\s*C\b", re.I)
_SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:SQ\.?\s*MM|SQMM|MM2)", re.I)
_SIZE_AFTER_X_RE = re.compile(r"C\s*[X*]\s*(\d+(?:\.\d+)?)", re.I)


def _parse_cable(text):
    """'3.5C x 95 Al armoured' -> cores / size / conductor / armour."""
    t = TL.norm_text(text)
    cores = _CORES_RE.search(t)
    size = _SIZE_RE.search(t) or _SIZE_AFTER_X_RE.search(t)
    return {
        "cores": float(cores.group(1)) if cores else None,
        "size": float(size.group(1)) if size else None,
        "conductor": ("Al" if re.search(r"\bAL\b|\bALU", t)
                      else "Cu" if re.search(r"\bCU\b|\bCOPPER\b", t)
                      else None),
        "armour": ("unarmoured" if re.search(r"\bUNARMOUR|\bFLEX", t)
                   else "armoured" if re.search(r"\bARMOUR", t) else None),
    }


def _od_for_cable(master, text):
    """Resolve a cable description to its recorded outside diameter.

    Returns (od, message, spec). od is None when it cannot be resolved -- and
    then the message says why. NEVER falls back to a guess: an invented
    diameter lands in the wrong OD band, and the wrong band is the wrong gland.
    """
    spec = _parse_cable(text)
    if spec["cores"] is None or spec["size"] is None:
        return None, (f"Could not read cores and size from {text!r}. Try "
                      "something like '3.5C x 95 Al armoured'."), spec

    hits = []
    for r in TL.read_sheet(master, "cable_od"):
        if TL.norm_num(r.get("cores")) != TL.norm_num(spec["cores"]):
            continue
        if TL.norm_num(r.get("size_mm2")) != TL.norm_num(spec["size"]):
            continue
        if spec["conductor"] and TL.norm_text(r.get("conductor")) \
                != TL.norm_text(spec["conductor"]):
            continue
        if spec["armour"] and TL.norm_text(r.get("armour")) \
                != TL.norm_text(spec["armour"]):
            continue
        hits.append(r)

    if not hits:
        return None, (
            f"No diameter recorded for {text!r}.\n"
            "Measure it and add it to the reference, or pass --od directly. "
            "Do not guess: the wrong band is the wrong gland."), spec

    # `cable_od` is append-only, so one cable can carry a diameter from more
    # than one reference document. Newest reference wins, exactly as a re-issued
    # price list supersedes the one before it -- the End Termination Kit master
    # (2026-07-30) puts 3.5C x 95 Al armoured at 37.2 mm where the older sheet
    # said 34.5, and that is a different gland. Without this the answer would
    # depend on which row happened to be loaded first.
    latest = max(TL.norm_text(h.get("effective_date")) for h in hits)
    hits = [h for h in hits if TL.norm_text(h.get("effective_date")) == latest]

    if len(hits) > 1:
        return None, (f"{len(hits)} diameters match {text!r}. Narrow it with "
                      "the conductor (Al / Cu) and the armouring."), spec

    r = hits[0]
    tol = f" +/- {float(r['od_tol_mm']):g}" if r.get("od_tol_mm") else ""
    return float(r["od_mm"]), (
        f"{text}  ->  OD {float(r['od_mm']):g}{tol} mm"
        f"   ({r.get('cable_brand')}, per {r.get('source')})"), spec


def _arg(args, name, cast=str):
    if name in args:
        return cast(args[args.index(name) + 1])
    return None


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or not any(a in args for a in ("--od", "--code", "--cable")):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(
        args[0],
        od=_arg(args, "--od", float),
        code=_arg(args, "--code"),
        armour=("armoured" if "--armoured" in args else
                "unarmoured" if "--unarmoured" in args else None),
        gas=_arg(args, "--flameproof"),
        thread=_arg(args, "--thread"),
        family=_arg(args, "--family"),
        discount=_arg(args, "--discount", float),
        cable=_arg(args, "--cable"),
    ))
