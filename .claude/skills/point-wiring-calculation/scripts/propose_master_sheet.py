"""propose_master_sheet.py -- STEP 1: the item list, for your go-ahead.

    python propose_master_sheet.py <boq.xlsx> --book <point-wiring-master.xlsx> \
        --out <Point Wiring/jobs/<JOB>/master-sheet-proposal.json> \
        [--tab NAME] [--conduit-od 25] [--profile <job.json>] \
        [--xlsx <proposal.xlsx>] [--report <proposal.md>]

The default flow (user, 2026-08-03):

    requirement -> ITEM LIST -> **your go-ahead** -> rates -> calculation

so this script stops at the item list. It reads the BOQ, works out every item the
job needs, picks ONE part for each out of the price book, and writes them out
**with no rates**. What you are approving is the parts -- which switch, whose
conduit, which junction box. Putting a price beside them invites the list to be
read as a quote and signed off as one.

`build_point_calc.py --approved <this file>` then attaches the rates and builds the
calculation, and it REFUSES to run without an approved list. That refusal is the
whole point: it is what makes the go-ahead a gate rather than a suggestion.

Anything the picker cannot cut to one part is written out as REVIEW with the
candidates listed -- never guessed, and never quietly dropped.
"""
from __future__ import annotations

import json
import os
import sys

import openpyxl

import detect_point_items as DET
import housevocab as HV
import mastersheet as MS
import partpicker as PP
import pointcalc as PC
import pointfmt as FMT

# Display order and wording both come from `housevocab`, measured off rev02's own
# `M` tab -- so the list reads down the page exactly the way theirs does.
_sort_key = HV.sort_key        # their block order: switches, pipe, fittings, wire


def propose(boq, book, tab=None, od=25, profile=None):
    """[(role, Pick)] -- every item the job needs, one part each."""
    profile = profile or PC.Profile()
    roles = DET.job_roles(boq, tab, profile.base.get("conduit_grade"),
                          profile.base.get("wire_family"))
    vendor = set(profile.vendor_rates or {})
    picks = []
    for role in sorted(roles, key=_sort_key):
        if role in vendor:
            # No price list exists for this one; the rate arrives per job. Still
            # proposed, so the list is the whole item list and not just the part
            # of it a book happens to cover.
            p = PP.Pick(role, None, "vendor inquiry -- no price list exists for "
                                    "this item; the rate is supplied per job", 100)
            p.vendor = True
            picks.append((role, p))
            continue
        p = PP.pick(book, role, od)
        if p.rec is None and role in HV.DEFAULT_MAKE:
            # A KNOWN vendor-only item -- metal conduit is the standing case. The
            # price book will never carry it, so "no PVC grade matches" is a true
            # but useless refusal: the ITEM is certain (25 mm MS conduit), only its
            # RATE is outstanding. Marked Vendor Inquiry so the Action column says
            # what it is and the rate is asked for, rather than the row reading as
            # an unresolved part.
            p = PP.Pick(role, None, "no price list exists for metal conduit -- "
                                    "the rate is supplied per job by vendor "
                                    "inquiry", 100)
            p.vendor = True
        picks.append((role, p))
    return picks


def to_json(boq, bookpath, picks, od=25, tab=None, xlsx=None):
    items = []
    for role, p in picks:
        items.append({
            "role": role,
            "code": p.code,
            "description": p.description,
            "make": p.make,
            # A ROLE WITH NO PART IS NOT A PRICELIST ROW. "Pricelist" beside an
            # empty code and an empty MRP reads as *the list gave us this and it
            # is free*, which is the one thing every blank in this system is
            # supposed to avoid. The price book genuinely has no 25 A socket and
            # no modular MCB, so those rows are a vendor enquiry until someone
            # sources them -- and saying so is what puts them in front of the
            # estimator instead of leaving them looking priced.
            "action": ("Vendor Inquiry"
                       if getattr(p, "vendor", False) or p.rec is None
                       else "Pricelist"),
            "confidence": p.confidence,
            "remark": p.reason,
            "alternates": p.alternates,
        })
    return {
        "boq": os.path.abspath(boq),
        "tab": tab,
        "book": os.path.abspath(bookpath) if bookpath else None,
        # The workbook the user actually approves. Step 2 writes the MRP back
        # into THIS file rather than building a second list of its own -- one
        # file, one list (user, 2026-08-03).
        "xlsx": os.path.abspath(xlsx) if xlsx else None,
        "conduit_od": od,
        # Stamped by the caller, never by this script: the workflow scripts in this
        # repo take dates as inputs so a re-run reproduces byte-identically.
        "proposed_on": None,
        "approved": False,
        "items": items,
    }


_MD = """# Point wiring -- proposed item list

- BOQ        : `{boq}`
- price book : `{book}`
- conduit    : {od} mm
- items      : {n} ({review} needing a decision)

**Nothing here is priced.** These are the parts the job needs; approve the list and
`build_point_calc.py --approved` attaches the rates and builds the calculation.

| # | item | description | make | code | conf | why this part |
|---|---|---|---|---|---|---|
{rows}
{review_block}"""


def write_report(path, boq, bookpath, picks, od):
    rows, needs = [], []
    for i, (role, p) in enumerate(picks, start=1):
        rows.append(f"| {i} | {role.replace('_', ' ').title()} | "
                    f"{(p.description or '-')[:60]} | {p.make or '-'} | "
                    f"{p.code or '**REVIEW**'} | {p.confidence}% | {p.reason} |")
        if p.needs_decision:
            alts = (f" Other candidates: {', '.join(p.alternates)}."
                    if p.alternates else "")
            needs.append(f"- **{role}** -- {p.reason}.{alts}")
    block = ""
    if needs:
        block = ("\n## Needs your decision\n\n" + "\n".join(needs) + "\n")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(_MD.format(boq=boq, book=bookpath, od=od, n=len(picks),
                            review=len(needs), rows="\n".join(rows),
                            review_block=block))


def write_xlsx(path, picks, lines=None):
    """STEP 1's deliverable: the master price list, in the team's own layout,
    with the MRP column left EMPTY for step 2 to fill, and the requirement's own
    descriptions copied in below it."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = FMT.MASTER_LIST_TAB
    FMT.write_master_list_tab(ws, picks, lines=lines)
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    wb.save(path)


def main(argv):
    if len(argv) < 2 or "--book" not in argv or "--out" not in argv:
        print(__doc__)
        return 2

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    boq = argv[1]
    bookpath = opt("--book")
    od = int(opt("--conduit-od", 25))
    tab = opt("--tab")
    profile = None
    if "--profile" in argv:
        import build_point_calc as B
        profile = B.load_profile(opt("--profile"))

    book = MS.load_book(bookpath)
    picks = propose(boq, book, tab=tab, od=od, profile=profile)

    out = opt("--out")
    payload = to_json(boq, bookpath, picks, od=od, tab=tab, xlsx=opt("--xlsx"))
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)

    print(f"{len(picks)} item(s) proposed for {boq}")
    print(f"{'item':22} {'make':10} {'code':13} {'conf':>5}  why")
    print("-" * 100)
    review = 0
    for role, p in picks:
        if p.needs_decision:
            review += 1
        print(f"{role[:22]:22} {(p.make or '-')[:10]:10} "
              f"{(p.code or 'REVIEW'):13} {p.confidence:4}%  {p.reason[:48]}")
        if p.alternates:
            print(f"{'':22} {'':10} also: {', '.join(p.alternates)}")
    print(f"\nwrote {out}")
    if opt("--xlsx"):
        write_xlsx(opt("--xlsx"), picks, lines=DET.read_lines(boq, tab)[1])
        print(f"      {opt('--xlsx')}")
    if opt("--report"):
        write_report(opt("--report"), boq, bookpath, picks, od)
        print(f"      {opt('--report')}")
    if review:
        print(f"\n! {review} item(s) need a decision before this list is approved")
    print("\nNothing is priced yet. Review the list, then build with:")
    print(f"  python build_point_calc.py \"{boq}\" --approved \"{out}\" "
          f"--out \"<calculation.xlsx>\"")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
