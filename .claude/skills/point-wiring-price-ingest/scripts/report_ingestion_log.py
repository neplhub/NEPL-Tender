"""Which list, which date, which basis -- per brand.

    python report_ingestion_log.py "<point-wiring-master.xlsx>"

Read-only. Answers "what is actually loaded, and how current is it" without
opening the workbook, and names the brands that have no list at all.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def main(master):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1

    log = PW.read_sheet(master, "ingestion_log")
    cat = PW.read_sheet(master, "catalog")
    brands = PW.read_sheet(master, "brands")

    live, unpriced, classes = {}, {}, {}
    for r in cat:
        b = r.get("brand")
        if not b or r.get("superseded"):
            continue
        live[b] = live.get(b, 0) + 1
        if r.get("rate") is None:
            unpriced[b] = unpriced.get(b, 0) + 1
        classes.setdefault(b, set()).add(r.get("item_class"))

    by_brand = {}
    for r in log:
        by_brand.setdefault(r.get("brand"), []).append(r)

    print(f"point-wiring-master: {len(cat)} catalog rows, "
          f"{len(log)} ingest(s) logged\n")

    for b in sorted(by_brand):
        entries = sorted(by_brand[b],
                         key=lambda r: str(r.get("effective_date") or ""))
        # A RETRACTED entry must never be reported as the current list. Its
        # rows are gone from the catalog, and its effective_date can be LATER
        # than the real one -- that is precisely what happened to Precision,
        # whose excerpt was dated as-on-today while the document it came from
        # is dated four months earlier. Picking by date alone showed the
        # withdrawn entry as current and demoted the real book to "history",
        # while attributing the live part count to it.
        def _retracted(r):
            return "RETRACTED" in str(r.get("notes") or "")

        current = [e for e in entries if not _retracted(e)]
        withdrawn = [e for e in entries if _retracted(e)]
        if not current:
            print(f"{b}")
            print("   NO CURRENT LIST: every logged ingest is retracted. "
                  f"{live.get(b, 0)} catalog rows.")
            print()
            continue
        newest = current[-1]
        n = live.get(b, 0)
        up = unpriced.get(b, 0)
        print(f"{b}")
        print(f"   newest list : {newest.get('effective_date')} "
              f"({newest.get('date_basis')})")
        print(f"   from        : {newest.get('original_filename')}")
        print(f"   archived    : {newest.get('archived_path')}")
        print(f"   live parts  : {n} ({n - up} priced, {up} "
              "listed-but-unpriced)")
        print(f"   covers      : "
              f"{'|'.join(sorted(c for c in classes.get(b, set()) if c))}")
        print(f"   price basis : {newest.get('price_basis')} "
              f"[{newest.get('source_kind')}]")
        if newest.get("notes"):
            print(f"   notes       : {newest.get('notes')}")
        older = [e for e in current[:-1]]
        if older:
            print(f"   history     : {len(older)} older list(s): "
                  f"{', '.join(str(e.get('effective_date')) for e in older)}")
        for e in withdrawn:
            reason = str(e.get("notes") or "")
            reason = reason.split("||")[0].strip()
            print(f"   RETRACTED   : {e.get('effective_date')} "
                  f"({e.get('date_basis')}) -- 0 live rows. {reason}")
        print()

    listless = [r.get("canonical_name") for r in brands
                if not r.get("has_price_list")]
    if listless:
        print("registered brands with NO price list loaded "
              "(a query must say so, never return a rate):")
        for b in listless:
            print(f"   {b}")
    print("Metal conduit IS priced here (Precision folio 13, G.I. and M.S., "
          "20-50 mm). What has NO list is the two brands the team's own "
          "workbook names -- BEC and AKG -- so a query for those refuses "
          "rather than answering with a different maker's rates.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
