"""Insert or update a row in the master's `makes` sheet (idempotent).

    python upsert_makes.py "<panel-master.xlsx>" --set "ABB" \
        --has-price-list TRUE --is-schneider FALSE \
        --aliases "ABB LTD|ABB INDIA" --notes "switchgear" [--reconcile]

Hand-editing the master is forbidden (versioning/backups rely on the scripts), so
this is the only sanctioned way to flip a make to has_price_list=TRUE when its
price list is ingested. Keyed on canonical_name (case-insensitive): an existing
make is UPDATED in place (only the flags you pass change); a new one is appended.

--reconcile fixes a real trap in the seed: EXCEL, ELMEASURE and EPCOS are buried
as ALIASES of the procurement placeholders REPUTED / SECURE / SUBODHAN, whose
rule is 'no model may be emitted'. Once such a brand has its own real price list
it must stop being a placeholder alias, or its models would be suppressed.
--reconcile removes the just-set canonical name from every OTHER make's alias
list. Run it when promoting EXCEL / ELMEASURE / EPCOS (and print the before/after).
"""
import argparse
import os
import re
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panellib as PL  # noqa: E402

_SEP_RE = re.compile(r"[|/]")


def _tokens(aliases):
    """Split a messy alias string ('STD|EXCEL / REPUTED') into clean tokens."""
    if not aliases:
        return []
    parts = []
    for chunk in _SEP_RE.split(str(aliases)):
        t = chunk.strip()
        if t:
            parts.append(t)
    return parts


def _bool(v):
    return str(v).strip().upper() == "TRUE"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("master")
    ap.add_argument("--set", dest="name", required=True,
                    help="canonical make name (case-insensitive key)")
    ap.add_argument("--has-price-list")
    ap.add_argument("--is-schneider")
    ap.add_argument("--aliases")
    ap.add_argument("--notes")
    ap.add_argument("--reconcile", action="store_true",
                    help="strip this name from every OTHER make's alias list")
    args = ap.parse_args()

    if not os.path.exists(args.master):
        print(f"ERROR: master not found: {args.master}")
        return 1

    name = args.name.strip().upper()
    wb = openpyxl.load_workbook(args.master)
    ws = wb["makes"]
    cols = PL.SCHEMA["makes"]
    ix = {c: i + 1 for i, c in enumerate(cols)}

    # Locate an existing row by canonical_name (case-insensitive).
    target = None
    for r in range(2, ws.max_row + 1):
        cn = ws.cell(r, ix["canonical_name"]).value
        if cn is not None and str(cn).strip().upper() == name:
            target = r
            break

    if target is None:
        ws.append([
            args.name.strip(),
            args.aliases or "",
            _bool(args.is_schneider) if args.is_schneider is not None else False,
            _bool(args.has_price_list) if args.has_price_list is not None else False,
            args.notes or "",
        ])
        print(f"makes: inserted '{args.name.strip()}' "
              f"(has_price_list={_bool(args.has_price_list)})")
    else:
        if args.aliases is not None:
            ws.cell(target, ix["aliases"]).value = args.aliases
        if args.is_schneider is not None:
            ws.cell(target, ix["is_schneider"]).value = _bool(args.is_schneider)
        if args.has_price_list is not None:
            ws.cell(target, ix["has_price_list"]).value = _bool(args.has_price_list)
        if args.notes is not None:
            ws.cell(target, ix["notes"]).value = args.notes
        print(f"makes: updated '{args.name.strip()}' "
              f"(has_price_list={ws.cell(target, ix['has_price_list']).value})")

    if args.reconcile:
        for r in range(2, ws.max_row + 1):
            cn = ws.cell(r, ix["canonical_name"]).value
            if cn is None or str(cn).strip().upper() == name:
                continue
            aliases = ws.cell(r, ix["aliases"]).value
            toks = _tokens(aliases)
            kept = [t for t in toks if t.strip().upper() != name]
            if len(kept) != len(toks):
                new = "|".join(kept)
                print(f"  reconcile: '{cn}' aliases {aliases!r} -> {new!r} "
                      f"(removed '{name}')")
                ws.cell(r, ix["aliases"]).value = new

    wb.save(args.master)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
