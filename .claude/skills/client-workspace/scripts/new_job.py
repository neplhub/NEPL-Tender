"""new_job.py -- set up the folders for one client job. Safe to run again.

    python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>" \
        [--slug SHORTNAME] [--kind TENDER|JOB] [--categories cables,panels] \
        [--input "<file or folder>" ...] [--dry-run]

Creates:

    clients/<CLIENT>/<JOB>/
      workspace.json
      Input/  Input/Vendor Quotes/
      Working/<each kind of work>/
      Output/<each kind of work>/   + DO-NOT-EDIT.md

All six kinds of work are created by default. At the start of a job nobody yet
knows which ones the tender needs -- that is what the categorization step says
later -- and an empty folder costs nothing while a missing one gets a file filed
in the wrong place. It also means the report folders exist before anything runs:
three of the pricing scripts write a report with a plain `open()` and would fall
over on a folder that is not there yet.

Running it again only fills in what is missing. It never removes a kind of work,
never overwrites a file in Input/, and never rewrites workspace.json except to
add kinds of work that were not there before (--force-manifest overrides).
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys

import workspacelib as WS


def _say(created, path, dry):
    mark = "would create" if dry else "CREATED"
    print(f"  {mark if created else '     exists'}  {path}")


def _copy_inputs(sources, dest, dry):
    """Copy the client's files in. Never overwrites -- Input/ is verbatim."""
    copied = skipped = 0
    for src in sources:
        if not os.path.exists(src):
            print(f"  !! not found, skipped: {src}")
            continue
        files = []
        if os.path.isdir(src):
            for root, _, names in os.walk(src):
                files += [os.path.join(root, n) for n in names
                          if not n.startswith("~$")]
        else:
            files = [src]
        for f in files:
            target = os.path.join(dest, os.path.basename(f))
            if os.path.exists(target):
                print(f"       exists  Input/{os.path.basename(f)}")
                skipped += 1
                continue
            if not dry:
                shutil.copy2(f, target)
            _say(True, f"Input/{os.path.basename(f)}", dry)
            copied += 1
    return copied, skipped


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("clients_root", help="the clients folder")
    ap.add_argument("client", help="client name, e.g. ADANI")
    ap.add_argument("job", help="tender or job name")
    ap.add_argument("--slug", help="short name used in finished file names")
    ap.add_argument("--kind", default="TENDER", choices=["TENDER", "JOB"])
    ap.add_argument("--categories",
                    help="comma-separated; default is all six")
    ap.add_argument("--input", action="append", default=[],
                    help="a client file or folder to copy into Input/")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force-manifest", action="store_true",
                    help="rewrite workspace.json even if one already exists")
    args = ap.parse_args(argv)

    if len(args.client) > WS.MAX_CLIENT:
        print(f"ERROR: client name is longer than {WS.MAX_CLIENT} characters.")
        return 2
    if len(args.job) > WS.MAX_JOB:
        print(f"ERROR: job name is longer than {WS.MAX_JOB} characters.")
        return 2

    try:
        cats = ([WS.resolve_category(c)
                 for c in args.categories.split(",") if c.strip()]
                if args.categories else list(WS.CATEGORIES.values()))
    except ValueError as e:
        print(f"ERROR: {e}")
        return 2
    if not cats:
        print("ERROR: --categories was given but named nothing.")
        return 2

    root = WS.job_root(args.clients_root, args.client, args.job)
    dry = args.dry_run
    print(f"Job folder: {root}")
    if dry:
        print("(dry run -- nothing will be written)")

    # -- folders ------------------------------------------------------------
    for d in WS.expected_dirs(root, cats):
        existed = os.path.isdir(d)
        if not existed and not dry:
            os.makedirs(d, exist_ok=True)
        _say(not existed, WS.rel_to_job(root, d), dry)

    # -- the note in Output -------------------------------------------------
    note = os.path.join(root, "Output", "DO-NOT-EDIT.md")
    if not os.path.exists(note):
        if not dry:
            with open(note, "w", encoding="utf-8") as fh:
                fh.write(WS.DO_NOT_EDIT)
        _say(True, "Output/DO-NOT-EDIT.md", dry)

    # -- workspace.json -----------------------------------------------------
    man = WS.read_manifest(root)
    if man is None or args.force_manifest:
        man = WS.new_manifest(args.client, args.job, slug=args.slug,
                              kind=args.kind, categories=cats)
        if not dry:
            WS.write_manifest(root, man)
        _say(True, "workspace.json", dry)
    else:
        added = [c for c in cats if c not in man.get("categories", [])]
        if args.slug and args.slug != man.get("slug"):
            print(f"  !! this job is already named {man['slug']!r} in "
                  f"workspace.json. Keeping it -- the short name is fixed once "
                  f"so file names cannot drift between versions. Use "
                  f"--force-manifest if you really mean to change it.")
        if added:
            man.setdefault("categories", []).extend(added)
            if not dry:
                WS.write_manifest(root, man)
            print(f"       added to workspace.json: {', '.join(added)}")
        else:
            _say(False, "workspace.json", dry)

    # -- the client's files -------------------------------------------------
    if args.input:
        copied, skipped = _copy_inputs(args.input, os.path.join(root, "Input"),
                                       dry)
        print(f"  Input: {copied} copied, {skipped} already there")

    for w in WS.path_warnings(root):
        print(f"  !! {w}")

    print(f"\nShort name for finished files: {man['slug']}")
    print(f"Kinds of work set up: {', '.join(man['categories'])}")
    print("\nNext: put the client's files in Input/, then work in "
          "Working/<kind>/. Send with promote.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
