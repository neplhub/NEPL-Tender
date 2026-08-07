"""rates_update.py -- the ONLY sanctioned writer for the `rates` sheet.

    python rates_update.py "<master>" --material COPPER --rate 1500 \
        [--date 2026-07-30] [--source "team, phone"] [--force]
    python rates_update.py "<master>" --list

The rates table is dated and append-only. A new rate never overwrites the old
one, it supersedes it -- so "what were we quoting in June" stays answerable and
an old offer can be reproduced exactly (`calc_earthing.py --as-of`).

--material accepts any spelling the book knows: COPPER, Cu, GI, HDGI, Hot Dip
GI. HDGI resolves to GI, and says so.

Two refusals, on purpose:
  * a rate outside a plain sanity band (a typo like 85 -> 8500 is the likeliest
    real mistake here, and it would quote 100x);
  * a rate more than 5x away from the one in force, unless --force. Metal
    moves, but it does not move like that between two updates.
"""

import os
import shutil
import sys
from datetime import date, datetime

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earthlib as EL  # noqa: E402

ABS_MIN, ABS_MAX = 5, 20000        # Rs/kg; GI sits near 85, copper near 1400
RATIO = 5.0                        # refuse a jump wider than this without --force


def _arg(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def _resolve_material(book, token):
    """-> (code, note) or (None, why). Accepts any alias the book knows."""
    t = EL._fold(token)
    for m in book["materials"]:
        if EL._fold(m.get("material_code")) == t:
            return EL.norm_text(m.get("material_code")), ""
    code, stated, why = EL.resolve_material(token, book["materials"])
    if code:
        note = f"{token} -> {code}" if EL._fold(token) != EL._fold(code) else ""
        return code, note
    known = ", ".join(EL.norm_text(m.get("material_code"))
                      for m in book["materials"])
    return None, f"no material matches {token!r}. The book carries: {known}"


def _recompute_supersede(ws, head):
    """Exactly one live row per material: the newest effective date."""
    ci = {h: i for i, h in enumerate(head)}
    rows = [r for r in ws.iter_rows(min_row=2) if r[ci["material_code"]].value]
    newest = {}
    for r in rows:
        code = EL.norm_text(r[ci["material_code"]].value)
        eff = str(r[ci["effective_date"]].value or "")[:10]
        rid = r[ci["rate_id"]].value
        if code not in newest or eff > newest[code][0]:
            newest[code] = (eff, rid)
    for r in rows:
        code = EL.norm_text(r[ci["material_code"]].value)
        eff = str(r[ci["effective_date"]].value or "")[:10]
        is_live = newest[code][0] == eff
        r[ci["superseded"]].value = "FALSE" if is_live else "TRUE"
        r[ci["superseded_by"]].value = "" if is_live else newest[code][1]
    return {c: v[1] for c, v in newest.items()}


def _next_id(ws, col_idx, prefix):
    n = 0
    for r in ws.iter_rows(min_row=2, values_only=True):
        v = str(r[col_idx] or "")
        if v.startswith(prefix) and v[len(prefix):].isdigit():
            n = max(n, int(v[len(prefix):]))
    return f"{prefix}{n + 1:03d}"


def do_list(book):
    print(f"{'material':10} {'Rs/Kg':>9}  {'w.e.f.':10}  source")
    print("-" * 72)
    for m in book["materials"]:
        code = EL.norm_text(m.get("material_code"))
        mine = sorted((r for r in book["rates"]
                       if EL.norm_text(r.get("material_code")) == code),
                      key=lambda r: str(r.get("effective_date") or ""))
        for r in mine:
            live = not EL._truthy(r.get("superseded"))
            flag = "->" if live else "  "
            print(f"{flag} {code:8} {EL.norm_num(r.get('rate_per_kg')):>8}  "
                  f"{str(r.get('effective_date') or '')[:10]:10}  "
                  f"{r.get('source') or ''}")
        print()
    print("Density factors:")
    for m in book["materials"]:
        print(f"  {EL.norm_text(m.get('material_code')):8} "
              f"{EL.norm_num(m.get('density_factor'))}   "
              f"(prints as {m.get('material_name')})")
    print(f"\n{EL.MATERIAL_ONLY_NOTE}. Ex-GST.")
    return 0


def main(master, argv):
    book = EL.load_book(master)

    if "--list" in argv:
        return do_list(book)

    token = _arg(argv, "--material")
    rate = _arg(argv, "--rate")
    if not (token and rate):
        print("need --material and --rate (or --list)")
        return 2

    code, note = _resolve_material(book, token)
    if code is None:
        print(f"ERROR: {note}")
        return 2

    try:
        rate = float(rate)
    except ValueError:
        print(f"ERROR: --rate {rate!r} is not a number")
        return 2
    if not (ABS_MIN <= rate <= ABS_MAX):
        print(f"ERROR: Rs {EL.norm_num(rate)}/kg is outside {ABS_MIN}-{ABS_MAX} "
              "-- refusing rather than recording a typo")
        return 2

    eff = _arg(argv, "--date") or date.today().isoformat()
    try:
        date.fromisoformat(eff)
    except ValueError:
        print(f"ERROR: bad --date {eff!r}, want YYYY-MM-DD")
        return 2

    cur, _why = EL.live_rate(book["rates"], code)
    old = float(cur["rate_per_kg"]) if cur and cur.get("rate_per_kg") else None
    if old and "--force" not in argv:
        if rate > old * RATIO or rate < old / RATIO:
            print(f"ERROR: Rs {EL.norm_num(rate)}/kg is more than {RATIO:g}x "
                  f"away from the Rs {EL.norm_num(old)}/kg in force.\n"
                  "       If that is really the new rate, add --force.")
            return 2

    source = _arg(argv, "--source", "team update")

    # Back up before touching it.
    bdir = os.path.join(os.path.dirname(os.path.dirname(master)),
                        "earthing", "_backups")
    if not os.path.isdir(os.path.dirname(bdir)):
        bdir = os.path.join(os.path.dirname(master), "_backups")
    os.makedirs(bdir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(master, os.path.join(bdir, f"earthing-master_{stamp}.xlsx"))

    wb = openpyxl.load_workbook(master)
    ws = wb["rates"]
    head = [c.value for c in ws[1]]
    ws.append([_next_id(ws, head.index("rate_id"), "R"), code, rate, "Rs/Kg",
               eff, source, "TRUE", "FALSE", "",
               f"was Rs {EL.norm_num(old)}/kg" if old else "first rate"])
    _recompute_supersede(ws, head)

    log = wb["change_log"]
    lhead = [c.value for c in log[1]]
    log.append([_next_id(log, lhead.index("log_id"), "L"), "RATE_UPDATE", code,
                old if old is not None else "", rate, eff, source,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                (note + "; " if note else "") +
                ("forced past the 5x guard" if "--force" in argv else "")])

    try:
        wb.save(master)
    except PermissionError:
        print(f"\nERROR: cannot write {os.path.basename(master)} -- it is open "
              "in Excel. Close it and re-run. Nothing was changed.")
        return 1

    if note:
        print(f"({note})")
    was = f" (was Rs {EL.norm_num(old)})" if old is not None else ""
    print(f"{code} is now Rs {EL.norm_num(rate)}/kg w.e.f. {eff}{was}")
    print(f"Backed up -> {os.path.join(bdir, f'earthing-master_{stamp}.xlsx')}")
    print("The old rate is kept, marked superseded.")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(a[0], a))
