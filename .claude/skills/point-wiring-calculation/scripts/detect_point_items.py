"""detect_point_items.py -- dry run. Reads descriptions, prices nothing to disk.

    python detect_point_items.py <boq.xlsx> --approved <master-sheet-proposal.json> \
        [--tab NAME] [--profile <job.json>] [--verbose]
    python detect_point_items.py <boq.xlsx> --book <point-wiring-master.xlsx>
    python detect_point_items.py <boq.xlsx> --master <MasterPricingSheet.xlsx>

Finds the description column by its label (never a row number), builds a spec per
line, prices it against whichever rate source was given, and reports what it would
write. Writes nothing -- so an unapproved `--book` preview is fine here; it is the
BUILD that requires an approved item list.
"""
from __future__ import annotations

import json
import re
import sys

import openpyxl

import mastersheet as MS
import partpicker as PP
import pointcalc as PC
import pointlib as PL
import pwlib as PW

_DESC_LABELS = {"DESCRIPTION", "ITEM DESCRIPTION", "BOQ LINE ITEM", "PARTICULARS"}
_LINE_LABELS = {"BOQ LINE NO.", "BOQ LINE NO", "SR NO.", "SR NO", "SRL NO",
                "LINE NO.", "LINE NO", "ITEM NO.", "ITEM", "S NO"}


def _label(v):
    """A header label with its punctuation and spacing removed.

    Test 1 heads its line-number column `Sr. No.`, which normalizes to `SR. NO.`
    -- one dot away from the `SR NO.` in the set above, so it matched nothing and
    every BOQ line number (E.1.1 ... E.2.2) was dropped in silence. The rows still
    priced, so nothing failed; the deliverable just had no way back to the BOQ.
    Comparing on letters alone folds every spelling of the same label together.
    A new label variant belongs HERE, never in a per-job workaround -- the rule
    CLAUDE.md states for the cable engine's `UOM`/`UNIT`.
    """
    return re.sub(r"[^A-Z0-9]", "", PW.norm_text(v or ""))


_DESC_KEYS = {_label(x) for x in _DESC_LABELS}
_LINE_KEYS = {_label(x) for x in _LINE_LABELS}


_UOM_TOKENS = {"NOS", "NO", "MTR", "MTRS", "M", "RM", "SET", "SETS", "PT", "PTS",
               "POINT", "POINTS", "EACH", "LS", "LOT", "PKT", "KG", "SQM"}


def _is_uom(v):
    return _label(v) in _UOM_TOKENS


def _is_texty(v):
    s = str(v or "").strip()
    return len(s) > 12 and " " in s


def infer_columns(ws, max_scan=200):
    """No labelled header at all -- infer (desc_col, line_col) from the shape.

    A BOQ section pasted out of a larger tender arrives with no header row: the
    Adani point-wiring extract opens straight into "4 | INTERNAL WIRING" and then
    lists its items with a bare "Nos." and a number. Every one of those lines is
    readable, and the whole tab came back "0 lines with a description" -- a silent
    zero that reads as *there is no point wiring here*.

    Structural, and it must clear a bar: prose AND a unit-or-quantity column, the
    unit column being a MAJORITY of its own cells (a stray "Nos." in a notes
    column is not a unit column). Below that bar the tab is still skipped --
    guessing a layout prices the wrong cells in silence, which is worse than
    reporting nothing. Mirrors `earthprice._infer_header`, same reasoning.
    """
    width = min(ws.max_column, 40)
    rows = min(ws.max_row, max_scan)
    if width < 2 or rows < 2:
        return None, None, None

    def col(c):
        return [ws.cell(r, c).value for r in range(1, rows + 1)
                if ws.cell(r, c).value not in (None, "")]

    def pick(score, exclude, minimum=2):
        best, best_n = None, 0
        for c in range(1, width + 1):
            if c in exclude:
                continue
            n = sum(1 for v in col(c) if score(v))
            if n > best_n:
                best, best_n = c, n
        return (best, best_n) if best_n >= minimum else (None, 0)

    uom, n_uom = pick(_is_uom, exclude=set())
    if uom is not None and n_uom < 0.6 * len(col(uom)):
        uom, n_uom = None, 0
    desc, _ = pick(_is_texty, exclude={uom})
    if desc is None:
        return None, None, None
    qty, _ = pick(lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
                  exclude={uom, desc})
    if uom is None and qty is None:
        return None, None, None

    line, _ = pick(lambda v: re.fullmatch(r"\d+(\.\d+)*\.?", str(v).strip()) is not None,
                   exclude={uom, desc, qty})
    if line is not None and line > desc:
        line = None          # a line number sits left of the description
    # header_row 0: there is no header, so the walk starts at the first row.
    return desc, line, 0, uom, qty


def find_columns(ws, max_scan=40):
    """(desc_col, line_col, header_row) by label. Never hardcode a row.

    Taking the FIRST row carrying a `DESCRIPTION` label is wrong on these
    workbooks: the vendor rate blocks at the top of the WORKING tab each have their
    own ` DESCRIPTION` header, so the first hit is a price block, not the BOQ. Score
    every candidate and prefer the row that also carries a line-number label -- that
    pairing is what makes it the real header.
    """
    best = None
    for r in range(1, min(ws.max_row, max_scan) + 1):
        desc = line = None
        for c in range(1, min(ws.max_column, 40) + 1):
            t = _label(ws.cell(r, c).value)
            if t in _DESC_KEYS and desc is None:
                desc = c
            elif t in _LINE_KEYS and line is None:
                line = c
        if not desc:
            continue
        score = (1 if line is not None else 0, -desc)   # left-most desc breaks ties
        if best is None or score > best[0]:
            best = (score, desc, line, r)
    if best is None:
        return None, None, None
    return best[1], best[2], best[3]


def read_lines(path, tab=None):
    """[(line_no, description)] in sheet order."""
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[tab] if tab else wb[wb.sheetnames[0]]
    ucol = qcol = None
    dcol, lcol, hrow = find_columns(ws)
    if dcol:
        ucol, qcol = _unit_qty_columns(ws, hrow, dcol)
    else:
        dcol, lcol, hrow, ucol, qcol = infer_columns(ws)
    if not dcol:
        raise ValueError(
            f"{path} [{ws.title}]: no BOQ layout found -- no DESCRIPTION header, "
            "and the sheet's shape does not carry a prose column beside a "
            "unit-or-quantity column. Reporting nothing rather than guessing "
            "which columns to price."
        )
    out = []
    for r in range(hrow + 1, ws.max_row + 1):
        d = ws.cell(r, dcol).value
        if d is None or not str(d).strip():
            continue
        ln = ws.cell(r, lcol).value if lcol else None
        ln = str(ln).strip() if ln is not None and str(ln).strip() else f"row {r}"
        # None (not False) when the sheet has neither column: unknown must not
        # refuse anything -- only a sheet that HAS the columns can say a row
        # lacks a quantity.
        if ucol is None and qcol is None:
            quantified = None
        else:
            quantified = bool(
                (ucol and str(ws.cell(r, ucol).value or "").strip())
                or (qcol and str(ws.cell(r, qcol).value or "").strip()))
        out.append((ln, str(d).strip(), r, quantified))
    return ws.title, out


_UNIT_LABELS = {"UNIT", "UOM", "UNITS"}
_QTY_LABELS = {"QTY", "QTY.", "QUANTITY", "QUANTITIES", "TOTALQTY"}


def _unit_qty_columns(ws, hrow, dcol):
    """(unit_col, qty_col) from a labelled header row, right of the description."""
    unit = qty = None
    for c in range(1, min(ws.max_column, 40) + 1):
        t = _label(ws.cell(hrow, c).value)
        if t in {_label(x) for x in _UNIT_LABELS} and unit is None:
            unit = c
        elif t in {_label(x) for x in _QTY_LABELS} and qty is None and c != dcol:
            qty = c
    return unit, qty


def walk_specs(lines, conduit_grade=None, wire_family=None):
    """[(sheet_row, Spec)] -- descriptions in, specs out. Prices nothing.

    THE walk. Every phase reads the BOQ through this one function -- the proposal
    (which items does the job need), the dry run, and the build. They used to keep
    two copies, and a copy that drifts collects roles for a family the pricing pass
    never prices: a `WIRE_FR_LSH_6` proposed, approved, and then never asked for.

    Walk in order, carrying THE FIRST primary point forward. "the primary point" is
    the job's canonical full point, not whichever primary was seen most recently:
    the SOP doubles it for a switchboard line (30 -> 60) and the house standard
    items inherit it. Carrying the LAST primary makes L-6 2 x 16 = 32 instead of 60,
    and puts the fan point on 16 m instead of 30.
    """
    primary_len = primary_wire = None
    # The wire family the CURRENT section's scope note settles, reset at each new
    # scope so section E.2's "FRLS ... wires" cannot leak back up to E.1's points.
    section_family = None
    # The item type the CURRENT block's heading states, for lines that state none.
    section_type = None
    # The pipe THIS section's heading names, and why. Per-section on purpose.
    section_pipe = section_pipe_basis = None
    # The make THIS section asks for, cleared when the BOQ's own numbering says
    # the section changed -- see `PL.section_key`.
    section_make = None
    section_no = None
    section_plate = None
    scope = PL.ScopeRules()
    out = []
    for rec in lines:
        # 4-tuples carry the "is this row quantified" flag; 3-tuples (an older
        # caller) leave it unknown, and unknown must not refuse anything.
        if len(rec) == 4:
            ln, desc, r, quantified = rec
        else:
            (ln, desc, r), quantified = rec, None
        # A NEW SECTION clears the make the previous one asked for; a line inside
        # it, at any depth, does not. Read off the BOQ's own numbering.
        key = PL.section_key(ln)
        if key and key != section_no:
            section_no, section_make = key, None
        made = PL.stated_make(desc)
        if made:
            section_make = made
        # A line that prices nothing but names a family is this section's scope.
        # (E.2's heading is only 235 characters and names one device family, so
        # `looks_like_scope` does not claim it -- "prices nothing" is the test.)
        # A scope note that settles no family CLEARS the inheritance, so E.2's
        # FRLS can never leak back up to E.1's light points.
        if PL.classify_point_type(desc)[0] is None:
            fam = PL.scope_wire_family(desc)
            if fam:
                section_family = fam
            elif PL.looks_like_scope(desc):
                section_family = None
        # A BOQ states the run length and the wire size ONCE at the top of the
        # section and then lists points that repeat neither, so the note has to
        # be read for the lines beneath it to be readable at all -- Adani's seven
        # point lines carry no size and no length between them. Absorbing from
        # every line is safe: the patterns want "<n> mtr for a Primary Point" or
        # "for <devices> - n nos. <size> sq.mm", shapes only a scope note has.
        scope.absorb(desc)

        # A line with no unit AND no quantity is a note, whatever it says. Three
        # of Adani's scope notes classify as point types on their wording alone
        # ("...for a Primary Point and 3mtr. for Secondary Point" reads as a
        # secondary point) and were priced as real points. The structural test is
        # the reliable one -- `looks_like_scope` wants three device families and
        # these notes name two.
        if quantified is False:
            # A block is a heading followed by its lines, and the heading may be
            # the only place the ITEM TYPE is written: Adani heads 2,850 m of
            # sub-mains "WIRING FOR CIRCUIT MAINS" and then writes only the
            # conductors ("Phase & Neutral : - 2.5 mm2 Cu. FR WIRE (2 Nos.)").
            # Carry that type down -- and CLEAR it on a heading that names none,
            # so an earlier note cannot reach an unrelated block further down.
            # (Without the clear, note (a)'s stray "Secondary Point" would land
            # on the RG-6 and Cat-6 lines eleven rows later.)
            # An "Earth : - 1.0 mm2 Cu. FR WIRE (1 No.)" row carries no unit and
            # no quantity of its own -- it is the CONTINUATION of the priced line
            # above it, naming that run's earth conductor at its own smaller
            # size. Adani's 4.3 is 2 x 2.5 phase/neutral + 1 x 1.0 earth over
            # 2,350 m; unattached, the earth priced at 2.5 like the phases.
            # The engine already prices an earth at its own size when the
            # compact "2.5X2C + 1.5X1C" form states it -- this is the same fact
            # written across two rows.
            em = PL._EARTH_ROW_RE.match(PL.PW.norm_text(desc))
            if em and out and out[-1][1].point_type is not None:
                prev = out[-1][1]
                esize = float(em.group(1))
                if prev.earth_size is None and prev.wire_size is not None:
                    prev.earth_size = esize
                    prev.conductors += 1
                    prev.note(f"earth stated on the next row: {esize:g} sq.mm, "
                              f"priced at its own size")
            # A HEADING resets the type; a CONTINUATION only refines it.
            #
            # The clear is load-bearing (an earlier note's stray "Secondary Point"
            # must not reach an unrelated block further down), but applied to every
            # unquantified row it also wiped the heading a block had just set. A
            # section is written as a heading and THEN its method paragraph --
            # 100TPM's "8.4 GI conduit" is followed by an unnumbered note listing
            # check nuts, couplings, bends and junction boxes, which `looks_like_
            # scope` correctly refuses to classify. Resetting on that note threw
            # away the only row that said what the section sells, and the size-only
            # lines under it ("19mm - 16 SWG thick") went back to being unreadable.
            #
            # A heading carries its own line number; a continuation paragraph does
            # not. That is the structural difference, and it is the BOQ's own.
            heading = not str(ln).startswith("row ")
            this_type = PL.classify_point_type(desc)[0]
            if heading or this_type is not None:
                section_type = this_type
            # A conduit section names its pipe in the heading and then lists only
            # sizes. Tracked per section rather than on `scope`, which is job-wide
            # and first-wins -- see `heading_pipe`.
            # SET WHEN NAMED, NEVER CLEARED. Each conduit section names its own
            # pipe in its heading and so overrides the one before it, which is
            # what stops section 8.3's "through MS Conduits" reaching the GI and
            # U-PVC sections. Clearing on a heading that names none looked safer
            # and was worse: "8.1 Lighting Point" states the pipe in the
            # paragraph BELOW it and "8.1.1 Point Wiring for LDB & ELDB" is a
            # sub-heading naming none, so the clear threw away the MS the BOQ had
            # just stated and put the question back on all three point lines.
            # The plate material resets at EVERY heading, unlike the make: 8.2.1
            # ("Non Clean Room Type") and 8.2.2 ("Clean Room Type With SS (304)
            # Front Plate") are two blocks of the same section, so the section
            # number cannot separate them and only the heading can.
            if heading:
                section_plate = PL.plate_spec(desc)
            hp, hp_basis = PL.heading_pipe(desc)
            if hp:
                section_pipe, section_pipe_basis = hp, hp_basis
            spec = PL.build_spec(ln, desc, scope=scope)
            spec.point_type = None
            spec.status = "N/A"
            spec.confidence = 0
            spec.notes = ["scope note, not a line item (no unit and no quantity)"]
            out.append((r, spec))
            continue

        spec = PL.build_spec(ln, desc, primary_length=primary_len,
                             primary_wire=primary_wire,
                             section_family=section_family, scope=scope,
                             section_type=section_type)
        spec.stated_make = section_make
        spec.plate_spec = section_plate
        if spec.pipe_unanswered and section_pipe:
            # THIS section's heading named the pipe. Preferred over the job-wide
            # scope and over the job profile's answer, because it is the most
            # specific thing the BOQ itself says about this line -- a schedule
            # BOQ has four conduit sections and one answer cannot serve them all.
            spec.answer_pipe(section_pipe)
            spec.note(section_pipe_basis)
        if spec.pipe_unanswered and not conduit_grade and scope.pipe_grade:
            # The SECTION named the pipe, so the question is answered by the BOQ
            # itself rather than by the user. Applied here, like the job-profile
            # answer, so the spec still records that the LINE named none.
            spec.answer_pipe(scope.pipe_grade)
            spec.note(f"section scope states {scope.pipe_grade} conduit"
                      + (f", {scope.pipe_od} mm" if scope.pipe_od else ""))
        if spec.pipe_unanswered and conduit_grade:
            # The user answered "which pipe?" for this job. Applied here rather
            # than inside build_spec so the SPEC still records that the line
            # itself named none -- the answer is an input, not a reading.
            spec.answer_pipe(conduit_grade)
        if wire_family:
            # The user answered "which wire?" for this job. Same reason it lives
            # here and not in build_spec: the spec still records that the line
            # itself named none. Applied BEFORE the primary is captured, so the
            # secondary points inherit the answered family, not the default.
            spec.answer_wire_family(wire_family)
        if spec.point_type == PL.PRIMARY and spec.length_m and primary_len is None:
            primary_len = spec.length_m
            if spec.wire_size:
                primary_wire = (spec.wire_size, spec.wire_family)
        out.append((r, spec))
    return out


def price_lines(lines, table, profile):
    """[(sheet_row, PricedRow)] -- the walk above, priced against `table`."""
    grade = (profile.base.get("conduit_grade") if profile else None)
    fam = (profile.base.get("wire_family") if profile else None)
    return [(r, PC.price_row(spec, table, profile))
            for r, spec in walk_specs(lines, conduit_grade=grade, wire_family=fam)]


def job_roles(boq, tab=None, conduit_grade=None, wire_family=None):
    """Every role this BOQ's lines will ask for -- the proposal's item list."""
    _title, lines = read_lines(boq, tab)
    return PP.collect_roles(
        [s for _r, s in walk_specs(lines, conduit_grade=conduit_grade,
                                   wire_family=wire_family)])


def rate_table(master=None, approved=None, book=None, boq=None, tab=None, od=25,
               profile=None):
    """The ONE place a rate source is chosen. Three, in precedence order:

      --approved <proposal.json>   the default flow: the items you signed off,
                                   priced from the book at the codes you approved
      --master   <sheet.xlsx>      the team's own MasterPricingSheet, where one exists
      --book     alone             derived unapproved -- a preview, never a deliverable

    Kept here so the dry run and the build cannot resolve rates differently: a dry
    run that reads a different table from the build it is previewing is worse than
    no dry run.
    """
    profile = profile or PC.Profile()
    if approved:
        with open(approved, encoding="utf-8") as fh:
            appr = json.load(fh)
        if book is None:
            book = MS.load_book(appr["book"])
        return PP.build_table_from_approval(book, appr,
                                            vendor_rates=profile.vendor_rates,
                                            vendor_make=profile.vendor_make)
    if master:
        return MS.load(master, book=book)
    if book is None or not boq:
        raise ValueError("need one of --approved, --master, or --book with a BOQ")
    return PP.build_table(book, job_roles(boq, tab,
                                          profile.base.get("conduit_grade"),
                                          profile.base.get("wire_family")), od=od,
                          source="pricing/point-wiring-master.xlsx",
                          vendor_rates=profile.vendor_rates,
                          vendor_make=profile.vendor_make)


def main(argv):
    if len(argv) < 2 or not ({"--master", "--approved", "--book"} & set(argv)):
        print(__doc__)
        return 2

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    boq = argv[1]
    book = MS.load_book(opt("--book")) if "--book" in argv else None
    tab = opt("--tab")
    verbose = "--verbose" in argv

    # The job's answers -- which pipe, which wire, the lumpsum. The dry run reads
    # them for the same reason it shares `rate_table`: a preview built without
    # the job's inputs is a preview of a sheet the build will not produce. The
    # import is local because build_point_calc imports this module.
    profile = PC.Profile()
    if "--profile" in argv:
        import build_point_calc as B
        profile = B.load_profile(opt("--profile"))

    # Same three rate sources the build offers, so the dry run can never be run
    # against a table the build would not use.
    table = rate_table(master=opt("--master"), approved=opt("--approved"), book=book,
                       boq=boq, tab=tab, od=int(opt("--conduit-od", 25)),
                       profile=profile)
    print(f"rate table : {table.source}")
    print(f"             {len(table)} roles resolved from {len(table.rows)} rows")
    if table.problems:
        for p in table.problems:
            print(f"             ! {p}")

    title, lines = read_lines(boq, tab)
    print(f"BOQ        : {boq} [{title}] -- {len(lines)} line(s) with a description\n")

    rows = price_lines(lines, table, profile)
    counts = {}
    for _, row in rows:
        counts[row.status] = counts.get(row.status, 0) + 1

    print(f"{'line':8} {'type':13} {'len':>5} {'status':7} {'conf':>5} "
          f"{'sell w/o sw':>12} {'sell w/ sw':>11}")
    print("-" * 72)
    for _, row in rows:
        s = row.spec
        if row.status == "N/A":
            print(f"{str(s.line_no)[:8]:8} {'-':13} {'':>5} {'N/A':7} {'':>5} "
                  f"{'':>12} {'':>11}  {s.notes[0][:30] if s.notes else ''}")
            continue
        aa = "" if row["AA"] is None else f"{row['AA']:12,.2f}"
        au = "" if row["AU"] is None else f"{row['AU']:11,.2f}"
        print(f"{str(s.line_no)[:8]:8} {str(s.point_type)[:13]:13} "
              f"{(s.length_m or 0):5g} {row.status:7} {row.confidence:4}% {aa} {au}")
        for p in row.problems:
            print(f"{'':8}   ! {p}")
        if verbose:
            for nte in row.notes:
                print(f"{'':8}   - {nte}")

    print("\n" + "  ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    print("(dry run -- nothing was written)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
