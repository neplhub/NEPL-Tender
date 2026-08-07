"""report_rates.py -- what the book says, in full: rates in force, the history
behind them, the method, and every change ever made.

    python report_rates.py "<master>"

Read-only. For "which rates are we on?" alone, `rates_update.py --list` is the
shorter answer.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earthlib as EL  # noqa: E402


def main(master):
    book = EL.load_book(master)

    print("=" * 74)
    print("EARTHING PRICE BOOK")
    print("=" * 74)

    print("\nIN FORCE NOW")
    print("-" * 74)
    for m in book["materials"]:
        code = EL.norm_text(m.get("material_code"))
        row, why = EL.live_rate(book["rates"], code)
        rate = f"Rs {EL.norm_num(row.get('rate_per_kg'))}/Kg" if row else "-"
        eff = str(row.get("effective_date") or "")[:10] if row else ""
        print(f"  {m.get('material_name'):12} density factor "
              f"{EL.norm_num(m.get('density_factor'))}   {rate:16} "
              f"w.e.f. {eff}   {why}")
        print(f"      also written as: {m.get('aliases')}")
        print(f"      sizes on hand:   {m.get('standard_sizes_mm')}")

    print("\nRATE HISTORY")
    print("-" * 74)
    for r in sorted(book["rates"],
                    key=lambda r: (EL.norm_text(r.get("material_code")),
                                   str(r.get("effective_date") or ""))):
        live = not EL._truthy(r.get("superseded"))
        print(f"  {'->' if live else '  '} "
              f"{EL.norm_text(r.get('material_code')):8} "
              f"{EL.norm_num(r.get('rate_per_kg')):>7} Rs/Kg  "
              f"{str(r.get('effective_date') or '')[:10]}  "
              f"{'' if live else 'superseded  '}{r.get('source') or ''}")

    print("\nTHE METHOD")
    print("-" * 74)
    for m in book["methods"]:
        print(f"  {m.get('method_code')}  ({m.get('uom_in')} -> "
              f"{m.get('uom_out')})")
        print(f"      {m.get('formula_text')}")
        print(f"      e.g. {m.get('worked_example')}")

    print("\nEVERY CHANGE")
    print("-" * 74)
    for c in book["change_log"]:
        old, new = EL.norm_num(c.get("old_rate")), EL.norm_num(c.get("new_rate"))
        move = f"{old} -> {new}" if old or new else ""
        print(f"  {str(c.get('changed_at') or '')[:19]}  "
              f"{c.get('action'):12} {EL.norm_text(c.get('material_code')):8} "
              f"{move:16} {c.get('source') or ''}")

    print()
    print(EL.MATERIAL_ONLY_NOTE.capitalize() + ".")
    print("All rates ex-GST. A discount is never stored -- pass it per job.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
