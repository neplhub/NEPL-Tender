"""Coordinate-anchored table extraction from the Braco price-list PDF.

    python braco_extract.py "<braco.pdf>" --page 8          # parsed records
    python braco_extract.py "<braco.pdf>" --page 8 --raw    # visual lines
    python braco_extract.py "<braco.pdf>" --headers         # every header found

The Braco list has a good text layer but a hostile layout, so neither a plain
text dump nor a title-driven reader works:

  * Side-by-side tables are **vertically offset** (page 8's right-hand table
    starts higher than the left one), so one visual line carries cells from two
    different tables with two different meanings.
  * Several titles wrap over two lines, and some are images.

So this module does NOT try to attach rows to titles. It recovers the grid, and
each record is classified downstream by its **catalogue-number prefix** -- the
supplier's own identity, and the one thing on the page that cannot be
misattributed. An unknown prefix is reported, never guessed.

How the grid is recovered, per page:
  1. words -> visual lines, clustering on y
  2. header lines are found and MERGED where they stack ("NIPPLE" over "ENTRY",
     "SIZE SQ." over "MM."); a column whose label lives only on the second line
     would otherwise have no x-anchor and its data would glue onto its
     neighbour
  3. each merged header becomes a band set with an x-range
  4. a data line's tokens are split into x-clusters, and each cluster is banded
     by the header whose x-range it overlaps -- which is what keeps the two
     offset tables on page 8 apart
  5. the band labels are read as roles (od / size / bolt / cat / rate ...) and
     split into leading spec columns plus one group per `CAT NO.` column, so a
     line like `8-14 | 3/4" | SSW 001S | 539 | 693 | SSF 001S | 594 | 759`
     yields four products sharing one OD band

Read-only against the PDF. Requires PyMuPDF (fitz).
"""
import re
import sys

import fitz

_NOISE = re.compile(
    r"^(NATIONAL PRICE LIST|w\.e\.f|www|WEATHER PROOF|FLAME PROOF|"
    r"End of Price List|BRACO|Braco|\d{1,2}$|-+ End)", re.I)
_NUM_RE = re.compile(r"^\d+(?:\.\d+)?$")

# Header labels -> the role that column plays in a record.
_ROLES = [
    (r"O\.?D\.?\s*(RANGE)?|SUITABLE\s*OD", "od"),
    (r"NIPPLE", "nipple"),
    (r"THREAD\s*SIZE", "thread_size"),
    (r"\bSELECTION\b", "shroud_sel"),
    (r"GLAND\s*SIZE", "gland_size"),
    (r"CRIMPING\s*RANGE", "crimp_range"),
    (r"E\s*BOLT|BOLT", "bolt"),
    (r"SIZE", "size"),
    # Rate variants, tested before the bare CAT and RATE rules. Matched on the
    # distinguishing word ALONE, for the same reason as \bCAT\b above: merging
    # stacked header lines sorts tokens by x, so page 18's "PVC SHROUDS" over
    # "RATE/UNIT" comes back as "PVC RATE/UNIT SHROUDS" -- a PVC\s*SHROUD
    # pattern misses it and both shroud columns collapse to a plain rate,
    # which silently dropped all 54 shrouds from the payload.
    (r"SS\s*304", "rate:SS304"),
    (r"SS\s*316", "rate:SS316"),
    (r"\bPVC\b", "rate:PVC"),
    (r"\bLSF\b", "rate:LSF"),
    (r"\bET\b.*RATE|RATE.*\bET\b", "rate:ET"),
    (r"EARTH\s*TAG", "cat"),
    # \bCAT\b, not CAT\s*NO: merging stacked header lines sorts their tokens by
    # x, so page 5's two-line "CAT NO." over "PG THREAD" comes back as
    # "PG CAT THREAD NO." with the NO. no longer adjacent to the CAT.
    (r"\bCAT\b|PARTICULARS|HAND CRIMPING|MECHANICAL|HYDRAULIC PUMP|"
     r"SPLIT UNIT", "cat"),
    (r"RATE", "rate"),
]


def role_of(label):
    u = re.sub(r"\s+", " ", label.upper()).strip()
    for pat, role in _ROLES:
        if re.search(pat, u):
            return role
    return None


def lines_of(page, ytol=3.0):
    buckets = {}
    for x0, y0, x1, y1, txt, *_ in page.get_text("words"):
        buckets.setdefault(round(y0 / ytol), []).append((x0, x1, txt))
    out = []
    for key in sorted(buckets):
        toks = sorted(buckets[key])
        out.append({"y": key * ytol, "tokens": toks,
                    "text": " ".join(t[2] for t in toks)})
    return out


def _cluster(tokens, gap):
    groups, cur = [], []
    for tok in tokens:
        if cur and tok[0] - cur[-1][1] > gap:
            groups.append(cur)
            cur = []
        cur.append(tok)
    if cur:
        groups.append(cur)
    return groups


def _bands(tokens, gap=14.0):
    groups = _cluster(sorted(tokens), gap)
    labels = [" ".join(t[2] for t in g) for g in groups]
    centres = [(g[0][0] + g[-1][1]) / 2 for g in groups]
    bounds = [(centres[i] + centres[i + 1]) / 2 for i in range(len(centres) - 1)]
    xmin = min(t[0] for t in tokens)
    xmax = max(t[1] for t in tokens)
    return {"labels": labels, "bounds": bounds, "xmin": xmin, "xmax": xmax,
            "y": 0.0}


# A line carrying one of these is the PRIMARY header of a table.
_PRIMARY = re.compile(r"CAT\s*NO|PARTICULARS|CRIMPING RANGE|HAND CRIMPING", re.I)
# Words that only ever appear in a header, used to tell a stacked header
# continuation ("(MM) ENTRY RATE / UNIT") from a wrapped TITLE
# ("TERMINALS - INSULATED", "(DOUBLE GRIP)").
_HDR_WORD = re.compile(
    r"O\.?D\.?|RANGE|NIPPLE|ENTRY|SIZE|BOLT|CAT|RATE|UNIT|THREAD|MM|"
    r"SS\s*30[46]|SS\s*316|PVC|LSF|SHROUD|GLAND|EARTH|CRIMPING|PARTICULARS",
    re.I)
# A price. Its presence means the line is data, never a header.
_PRICE = re.compile(r"\d+\.\d{2}\b")


def _is_header_line(line):
    if _NOISE.match(line["text"].strip()):
        return False
    return bool(_PRIMARY.search(line["text"]))


# Words that only ever appear in a TITLE. A wrapped title line
# ("BRASS CABLE GLANDS FOR UNARMOURED CABLES") also contains header-ish words
# like GLAND, so keyword presence alone is not enough to tell them apart --
# absorbing one shredded page 5's column anchors into nonsense.
_TITLE_WORD = re.compile(
    r"BRACO|CABLES|TERMINALS|COMPRESSION|NICKLE|PLATED|GRIP|CONNECTOR|"
    r"FERRULE|SERIES|TYPE\b|WELDED|TUBULAR|ALLOY|INHABITING|COMPOUND",
    re.I)


def _is_header_frag(line):
    """A stacked-header continuation line, as opposed to a wrapped title."""
    t = line["text"].strip()
    if _NOISE.match(t) or _PRICE.search(t) or _TITLE_WORD.search(t):
        return False
    return bool(_HDR_WORD.search(t))


def headers_on(page, ygap=22.0):
    """Merged header band-sets for one page, in reading order.

    A table's header is anchored on the line carrying `CAT NO.` and then
    absorbs the fragment lines stacked immediately above and below it. Both
    directions matter: page 6 prints `O.D. RANGE / NIPPLE / SS 304 / SS 316`
    ABOVE the `CAT NO.` line and `(MM) ENTRY RATE / UNIT ...` BELOW it, and
    without all three the stainless table has no anchor for six of its eight
    columns.
    """
    ls = lines_of(page)
    out = []
    for i, line in enumerate(ls):
        if not _is_header_line(line):
            continue
        toks = list(line["tokens"])
        for j in range(i - 1, -1, -1):
            if ls[j]["y"] < line["y"] - ygap or not _is_header_frag(ls[j]):
                break
            toks += list(ls[j]["tokens"])
        for j in range(i + 1, len(ls)):
            if ls[j]["y"] > line["y"] + ygap or not _is_header_frag(ls[j]):
                break
            toks += list(ls[j]["tokens"])
        b = _bands(toks)
        b["y"] = line["y"]
        if any(role_of(l) == "cat" for l in b["labels"]):
            out.append(b)
    return out


def _split_record(labels):
    """Leading spec roles + one group per CAT column.

    `[od, nipple, cat, rate, cat, rate]`  -> lead [od,nipple],
    groups [[cat,rate],[cat,rate]] : one OD band, two products.
    `[size, bolt, cat, rate, size, bolt, cat, rate]` -> the SECOND size resets
    the record, so this is two independent records of [size,bolt,cat,rate].
    """
    roles = [role_of(l) for l in labels]
    first_cat = roles.index("cat") if "cat" in roles else None
    if first_cat is None:
        return None
    # A spec role reappearing AFTER a cat column means a fresh record starts.
    records, cur_lead, cur_groups, i = [], [], [], 0
    lead, groups, seen_cat = [], [], False
    while i < len(roles):
        r = roles[i]
        if r is None:
            i += 1
            continue
        if r == "cat":
            groups.append([(i, r)])
            seen_cat = True
        elif r and r.startswith("rate"):
            if groups:
                groups[-1].append((i, r))
        else:  # a spec column
            if seen_cat:
                records.append((lead, groups))
                lead, groups, seen_cat = [], [], False
            lead.append((i, r))
        i += 1
    if groups:
        records.append((lead, groups))
    return records


def records_on(page):
    """Every product record on a page, as dicts of role -> cell text."""
    heads = headers_on(page)
    if not heads:
        return []
    out = []
    for line in lines_of(page):
        if _is_header_line(line) or _NOISE.match(line["text"].strip()):
            continue
        # Assign each token to the header whose x-range owns it. No gap
        # threshold: the space BETWEEN two side-by-side tables is not reliably
        # wider than the space between columns within one of them, so any
        # single cutoff either splits a row or merges two tables.
        owned = {}
        for tok in line["tokens"]:
            c = (tok[0] + tok[1]) / 2
            # Only headers ABOVE this line can own it, and among those the
            # NEAREST one wins. Page 12 stacks two tables whose x-ranges are
            # all but identical (long-barrel over heavy-duty), so x alone
            # assigns half its rows to the wrong grid; page 8 stacks two
            # tables at the same y, so y alone cannot separate them either.
            best, score = None, None
            for hi, h in enumerate(heads):
                if h["y"] >= line["y"]:
                    continue
                inside = h["xmin"] - 20 <= c <= h["xmax"] + 20
                gap = 0.0 if inside else min(abs(c - h["xmin"]),
                                             abs(c - h["xmax"]))
                if gap >= 60:
                    continue
                # prefer an x-hit, then the nearest header above
                s0 = (0 if inside else 1, line["y"] - h["y"])
                if score is None or s0 < score:
                    best, score = hi, s0
            if best is not None:
                owned.setdefault(best, []).append(tok)
        for hi, cluster in sorted(owned.items()):
            best = heads[hi]
            cells = [[] for _ in range(len(best["bounds"]) + 1)]
            cell_x = [None] * (len(best["bounds"]) + 1)
            for x0, x1, txt in sorted(cluster):
                c = (x0 + x1) / 2
                idx = 0
                while idx < len(best["bounds"]) and c > best["bounds"][idx]:
                    idx += 1
                cells[idx].append(txt)
                if cell_x[idx] is None:
                    cell_x[idx] = x0
            cells = [" ".join(c).strip() for c in cells]
            specs = _split_record(best["labels"])
            if not specs:
                continue
            carry = {}
            for lead, groups in specs:
                rec_lead = {}
                for i, role in lead:
                    if i < len(cells) and cells[i]:
                        rec_lead[role] = cells[i]
                # a blank spec cell inherits from the record to its left on the
                # same line (the list leaves repeated OD bands blank)
                for k, v in rec_lead.items():
                    carry[k] = v
                for grp in groups:
                    ci, _ = grp[0]
                    code = cells[ci] if ci < len(cells) else ""
                    if not code:
                        continue
                    for ri, rrole in grp[1:]:
                        rate = cells[ri] if ri < len(cells) else ""
                        rec = dict(rec_lead or carry)
                        rec["cat"] = code
                        rec["rate"] = rate
                        rec["rate_kind"] = (rrole.split(":", 1)[1]
                                            if ":" in rrole else "")
                        rec["page"] = page.number + 1
                        # the x of the CODE cell itself, not of the header.
                        # Two tables printed side by side can share one header
                        # band-set (page 15's standard and long-barrel
                        # aluminium terminals do), and the header's xmin then
                        # labels every row as the left-hand table.
                        rec["x"] = cell_x[ci] if cell_x[ci] is not None                             else best["xmin"]
                        rec["y"] = line["y"]
                        out.append(rec)
    return out


def raw_rows_on(page):
    """Banded cells + their header labels, for callers that must do their own
    record shaping.

    Page 18 needs this: its PVC and LSF shroud rates sit BEFORE the only
    CAT NO. column on the line (the earth tag's), so the generic
    "one product per CAT column" split drops them. Those shrouds have no
    catalogue number at all -- they are identified by the gland they fit.
    """
    heads = headers_on(page)
    if not heads:
        return []
    out = []
    for line in lines_of(page):
        if _is_header_line(line) or _NOISE.match(line["text"].strip()):
            continue
        for h in heads:
            toks = [t for t in line["tokens"]
                    if h["xmin"] - 20 <= (t[0] + t[1]) / 2 <= h["xmax"] + 20]
            if not toks:
                continue
            cells = [[] for _ in range(len(h["bounds"]) + 1)]
            for x0, x1, txt in sorted(toks):
                c = (x0 + x1) / 2
                idx = 0
                while idx < len(h["bounds"]) and c > h["bounds"][idx]:
                    idx += 1
                cells[idx].append(txt)
            out.append({"labels": h["labels"],
                        "roles": [role_of(l) for l in h["labels"]],
                        "cells": [" ".join(c).strip() for c in cells],
                        "y": line["y"], "page": page.number + 1})
    return out


def main(pdf, page_no=None, raw=False, show_headers=False):
    d = fitz.open(pdf)
    if show_headers:
        for pno in range(3, d.page_count + 1):
            for h in headers_on(d[pno - 1]):
                print(f"p{pno:<3} x{h['xmin']:6.0f}-{h['xmax']:<6.0f} "
                      f"{[role_of(l) for l in h['labels']]}")
        return 0
    pg = d[page_no - 1]
    if raw:
        for line in lines_of(pg):
            print(f"{line['y']:7.1f}  {line['text']}")
        return 0
    recs = records_on(pg)
    for r in recs:
        print({k: v for k, v in r.items() if k not in ("x",)})
    print("records:", len(recs))
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    p = int(args[args.index("--page") + 1]) if "--page" in args else None
    raise SystemExit(main(args[0], p, "--raw" in args, "--headers" in args))
