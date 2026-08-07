"""promote.py -- send a finished sheet: copy it from Working into Output.

    python promote.py "<abs>/clients/<CLIENT>/<JOB>" <kind of work> \
        [--file "<the sheet>"] [--report "<the report>"] [--note "..."] \
        [--rev N] [--dry-run]

    kind of work: categorization | cables | termination | earthing | panels |
                  point-wiring

This is the ONLY thing that writes into Output/. It works out the next R number
from what is already there, copies the sheet AND its report under one name so
they can never be mismatched, and records it in workspace.json.

It refuses rather than guessing when:
  * the sheet is open in Excel -- copying an open workbook quietly freezes the
    last SAVED state into a quote while the real edits sit unsaved in memory;
  * the file you pointed at is inside a `_backups` folder;
  * the kind of work is not one of the six;
  * Working/<kind>/ holds more than one sheet and you did not say which.

If nothing has changed since the last version it says so and writes nothing.
"""
from __future__ import annotations

import argparse
import filecmp
import os
import shutil
from datetime import datetime

import workspacelib as WS


def _sheets_in(d):
    return sorted(n for n in WS._listdir(d)
                  if n.lower().endswith((".xlsx", ".xlsm"))
                  and not n.startswith("~$"))


def _newest_report(d):
    mds = [os.path.join(d, n) for n in WS._listdir(d)
           if n.lower().endswith(".md")]
    return max(mds, key=os.path.getmtime) if mds else None


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("job_root", help="clients/<CLIENT>/<JOB>")
    ap.add_argument("category", help="which kind of work")
    ap.add_argument("--file", help="the sheet to send (default: the only one "
                                   "in Working/<kind>/)")
    ap.add_argument("--report", help="its report (default: the newest .md "
                                     "beside it)")
    ap.add_argument("--note", help="one line recorded against this version")
    ap.add_argument("--rev", type=int, help="force an R number")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.job_root)
    dry = args.dry_run
    if not os.path.isdir(root):
        print(f"ERROR: no such job folder: {root}")
        return 2

    try:
        cat = WS.resolve_category(args.category)
    except ValueError as e:
        print(f"ERROR: {e}")
        return 2
    artefact = WS.artefact_for(cat)

    work_dir = WS.category_dir(root, "Working", cat)
    out_dir = WS.category_dir(root, "Output", cat)

    # -- the manifest -------------------------------------------------------
    man = WS.read_manifest(root)
    if man is None:
        print("  !! no workspace.json here -- this folder was made by hand. "
              "Writing one now so the versions get recorded.")
        man = WS.new_manifest(os.path.basename(os.path.dirname(root)),
                              os.path.basename(root))
        if not dry:
            WS.write_manifest(root, man)
    slug = man["slug"]

    # -- which sheet --------------------------------------------------------
    if args.file:
        src = os.path.abspath(args.file)
    else:
        found = _sheets_in(work_dir)
        if not found:
            print(f"ERROR: nothing to send -- no sheet in {work_dir}")
            return 2
        if len(found) > 1:
            print(f"ERROR: {len(found)} sheets in Working/{cat}/. Say which "
                  f"one with --file:")
            for n in found:
                print(f"         {n}")
            return 2
        src = os.path.join(work_dir, found[0])

    if not os.path.exists(src):
        print(f"ERROR: no such sheet: {src}")
        return 2
    if WS.is_backup_path(src):
        print(f"ERROR: that file is inside a {WS.BACKUP_DIR} folder. Backups "
              f"are history, not something to send.")
        return 2
    lock = WS.excel_lock_for(src)
    if lock:
        print(f"ERROR: that sheet is open in Excel ({os.path.basename(lock)} "
              f"is beside it). Close it and run again -- copying it now would "
              f"send the last saved version, not what is on your screen.")
        return 2

    # -- its report ---------------------------------------------------------
    report = os.path.abspath(args.report) if args.report else \
        _newest_report(os.path.dirname(src))
    if report and not os.path.exists(report):
        print(f"ERROR: no such report: {report}")
        return 2
    if not report:
        print("  !! no report found beside that sheet. Sending the numbers "
              "without the reasoning behind them -- carry on only if you meant "
              "to.")

    # -- which version ------------------------------------------------------
    rev = args.rev if args.rev is not None else \
        WS.next_revision(out_dir, artefact, slug)

    # nothing changed since last time?
    if args.rev is None and rev > 0:
        prev = os.path.join(out_dir, WS.revision_name(artefact, slug, rev - 1))
        if os.path.exists(prev) and filecmp.cmp(src, prev, shallow=False):
            print(f"Identical to R{rev - 1}, nothing sent.")
            return 0

    dest = os.path.join(out_dir, WS.revision_name(artefact, slug, rev))
    dest_report = os.path.join(
        out_dir, WS.revision_name(artefact, slug, rev, ".md")) if report else None

    if os.path.exists(dest) and args.rev is not None:
        print(f"ERROR: R{rev} already exists. Leave --rev off and it will use "
              f"the next free number.")
        return 2

    print(f"Sending {cat}  ->  R{rev}")
    print(f"  from  {WS.rel_to_job(root, src)}")
    print(f"  saved {datetime.fromtimestamp(os.path.getmtime(src)):%Y-%m-%d %H:%M}")
    if not dry:
        os.makedirs(out_dir, exist_ok=True)
        shutil.copy2(src, dest)
        if report:
            shutil.copy2(report, dest_report)
    print(f"  {'would write' if dry else 'wrote'}  "
          f"{WS.rel_to_job(root, dest)}")
    if report:
        print(f"  {'would write' if dry else 'wrote'}  "
              f"{WS.rel_to_job(root, dest_report)}")

    if not dry:
        WS.add_revision(man, cat, artefact, rev,
                        WS.rel_to_job(root, src),
                        WS.rel_to_job(root, dest),
                        WS.rel_to_job(root, dest_report) if report else None,
                        args.note)
        WS.write_manifest(root, man)
        print(f"  recorded in workspace.json "
              f"({len(man['revisions'])} version(s) sent on this job)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
