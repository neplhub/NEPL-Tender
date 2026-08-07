"""Add any SCHEMA column missing from a live master's header row.

    python migrate_schema.py "<point-wiring-master.xlsx>" [--dry-run]

`ensure_sheet()` is additive for whole SHEETS but leaves an existing sheet
"completely alone, headers and all". That is the right default -- it means a
schema addition can never disturb data -- but it also means a column added to
SCHEMA never reaches a book that already exists, and `append_rows()` writes
cells POSITIONALLY in SCHEMA order. So an unmigrated master would take the new
columns' values and write them into whatever cells happened to follow, silently
shifting nothing (the header is shorter) or corrupting neighbours.

The safe property this relies on: **new columns are appended to the END of the
SCHEMA list, never inserted.** The existing header row stays an exact prefix of
the new one, so every existing cell keeps its column and this migration only
has to write the missing header names to the right of them. `pwlib`'s self-test
asserts the append-at-end rule directly.

Idempotent: a master already carrying every column is left untouched.
"""
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pwlib as PW  # noqa: E402


def main(master, dry_run=False):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1

    wb = openpyxl.load_workbook(master)
    changed = []
    for sheet, cols in PW.SCHEMA.items():
        if sheet not in wb.sheetnames:
            print(f"{sheet}: absent -- ensure_sheet() will create it")
            continue
        ws = wb[sheet]
        header = [c.value for c in ws[1]]
        header = [str(h) if h is not None else "" for h in header]
        # Trim trailing blanks openpyxl may report past the used range.
        while header and header[-1] == "":
            header.pop()

        if header == cols:
            print(f"{sheet}: up to date ({len(cols)} columns)")
            continue

        # The load-bearing check. If the existing header is NOT a prefix of
        # the new SCHEMA, someone inserted a column instead of appending one,
        # and every data cell to its right is now under the wrong name. That
        # is a rebuild, not a migration, and this script must refuse it.
        if header != cols[:len(header)]:
            first = next((i for i in range(min(len(header), len(cols)))
                          if header[i] != cols[i]), len(header))
            print(f"REFUSING on {sheet}: the existing header stops matching "
                  f"SCHEMA at column {first + 1} "
                  f"({header[first] if first < len(header) else '-'!r} on the "
                  f"sheet vs {cols[first]!r} in SCHEMA).")
            print("   New columns must be APPENDED to the end of SCHEMA, "
                  "never inserted -- append_rows() writes positionally.")
            return 1

        missing = cols[len(header):]
        changed.append((sheet, missing))
        if not dry_run:
            for off, name in enumerate(missing):
                ws.cell(row=1, column=len(header) + 1 + off, value=name)
        print(f"{sheet}: +{len(missing)} column(s) -> {', '.join(missing)}")

    if not changed:
        print("nothing to migrate")
        return 0
    if dry_run:
        print("--dry-run: nothing written")
        return 0
    wb.save(master)
    print(f"saved {master}")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(args[0], "--dry-run" in sys.argv))
