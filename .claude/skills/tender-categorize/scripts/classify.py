"""Deterministic keyword classifier for tender line items (Step 1 triage).

Pure rules engine: given the master rules (Keywords + Subcategories tabs of the
"Tender Category Master" Google Sheet, exported to JSON) and a list of line items,
assign each item a Category / Sub-category and the default Action labels, or flag it
REVIEW when nothing matches confidently.

Mirrors the project split: Python does the deterministic mechanics, Claude reads the
ambiguous text. Same spirit as price_tender.py / pricelib.py.

Input JSON (stdin or path arg):
{
  "keywords": [ {
      "keyword": "...",
      "category": "...",
      "subcategory": "...",
      "priority": 1,
      "requires_context": "",   # optional regex — keyword fires only when matched
      "suppressed_by": ""       # optional regex — keyword skipped when matched
    }, ... ],
  "subcategories": [ {"category": "...", "subcategory": "...",
                      "action1": "Price List"|"", "action2": "Vendor Quotation"|"",
                      "action3": "Calculation"|""}, ... ],
  "items": [ {"row": 12, "sno": "B1.1", "desc": "MAIN PANEL ...",
              "unit": "NOS", "qty": "2",
              "subcode": "LT 1.2"}, ... ]
}

Output JSON: { "results": [ {row, category, subcategory, action1, action2, action3,
                             confidence, flag, matched_keyword, kind,
                             section?} ], "summary": {...} }

Confidence rubric (anchored to base-rate certainty):
  100% exact Priority-1 keyword → auto-trust
  90%  Priority-2               → auto-trust
  75%  Priority-3 or section-inherited from specific sub-heading → CHECK
  60%  very weak / ambiguous tie → CHECK
  40%  category found but no action default → REVIEW
  blank  no keyword match at all → REVIEW

Section inheritance: _inherit_sections() walks rows in order, tracking the nearest
sub-heading and broad lettered section, and for flagged (REVIEW/CHECK) lines adopts
the section's category (sub-heading → up to 90%; broad section → cap 75% CHECK).
Bare-spec lines (size/grade token only, e.g. "4C X 10 Sqmm") have their category
overridden by the authoritative section / sub-heading even if their own keyword
match was not flagged.

Context gating (optional per-keyword fields):
  requires_context  — regex; keyword fires only when desc also matches this
  suppressed_by     — regex; keyword is skipped entirely when desc matches this

These fields are read from the Keywords master tab.  When blank, behaviour is
identical to the pre-gating version so all existing self-tests continue to pass.

Sub-code boundaries: when the caller supplies "subcode" per item, a change in the
leading alphabetic prefix (e.g. "CAB" → "ERT") resets the inherited section context
so items don't leak across major BOQ sections.

Usage:
  python classify.py input.json [output.json]
  python classify.py < input.json            # prints to stdout
"""
import sys
import json
import re
from collections import Counter, defaultdict


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _has_val(v):
    return _norm(v) not in ("", "none")


def _is_section_header(item):
    """Group/heading rows carry a Category context but no item to classify.

    Primary signal: a real line item has a Unit and/or Quantity; a section/heading
    row has neither. Fall back to the S.No heuristic only when unit/qty are absent.
    """
    desc = _norm(item.get("desc"))
    if not desc:
        return True
    if _has_val(item.get("unit")) or _has_val(item.get("qty")):
        return False
    if ("unit" in item) or ("qty" in item):
        return True
    sno = _norm(item.get("sno"))
    if re.fullmatch(r"[a-z]\d{0,2}", sno) and len(desc) < 60:
        return True
    return False


def build_subcat_index(subcategories):
    idx = {}
    for s in subcategories:
        key = (_norm(s.get("category")), _norm(s.get("subcategory")))
        idx[key] = {
            "action1":     (s.get("action1") or "").strip(),
            "action2":     (s.get("action2") or "").strip(),
            "action3":     (s.get("action3") or "").strip(),
            "category":    s.get("category"),
            "subcategory": s.get("subcategory"),
        }
    return idx


# Short alphabetic keywords that need word-boundary matching to avoid false
# positives inside longer words (e.g. "led" in "installed", "ups" in "groups").
_WORD_BOUNDARY_KW = {"led", "ups"}

_PRIO_CONF = {1: 100, 2: 90, 3: 75, 4: 60}
CHECK_BELOW = 90

# Bare-spec pattern: a description that is ONLY a cable size / grade token and
# nothing else meaningful.  These lines should have their category overridden by
# the authoritative section / sub-heading even when the keyword match was not
# otherwise flagged.
_BARE_SPEC_RE = re.compile(
    r"""
    ^ [\d.]+ \s* [cC] \s* [xX×] \s* [\d.]+ |   # "4C x 10" / "3.5C × 300"
    [\d.]+ \s* sq\.?\s*mm                     |   # "10 sqmm" / "16 sq.mm"
    \b \d+(\.\d+)? \s* (kv|kV|KV) \b         |   # "11kV"
    \b (mm|dia|size|gauge) \b
    """,
    re.VERBOSE | re.IGNORECASE,
)


def _is_bare_spec(desc):
    """True when the description is essentially only a size/grade token."""
    d = _norm(desc)
    if len(d) > 50:          # longer descs are not bare specs
        return False
    return bool(_BARE_SPEC_RE.search(d))


def _kw_in(kw, d):
    if kw in _WORD_BOUNDARY_KW:
        return re.search(r"\b" + re.escape(kw) + r"\b", d) is not None
    return kw in d


def _matches_pattern(pattern, text):
    """True if pattern (pipe-separated regex) matches anywhere in text."""
    if not pattern or not pattern.strip():
        return False
    try:
        return bool(re.search(pattern.strip(), text, re.IGNORECASE))
    except re.error:
        return False


def _confidence(priority, ambiguous):
    base = _PRIO_CONF.get(priority, 60)
    if ambiguous:
        base = min(base, 60)
    return base


def _match_reason(kw, priority, ambiguous, conf):
    """One-line explanation of why a keyword match got its confidence.

    Returns "" for auto-trusted rows (conf >= 90); only sub-90 rows that the
    user must eyeball get a remark.  The remark names the rule that fired so it
    can later be encoded into the Keywords master (e.g. bump the priority).
    """
    if conf >= CHECK_BELOW:
        return ""
    if ambiguous:
        return f"Ambiguous: '{kw}' ties another category — confirm correct routing"
    if priority == 3:
        return f"Priority-3 keyword '{kw}' — weak match, verify category"
    return f"Low-priority/weak keyword '{kw}' — verify category"


def match_keywords(desc, keywords):
    """Return (category, subcategory, keyword, priority, ambiguous) or None.

    Best = lowest priority number wins; ties broken by longest keyword.
    Context gating is applied per keyword:
      - suppressed_by: if desc matches, the keyword is ignored entirely.
      - requires_context: if set and desc does NOT match, the keyword is skipped.
    `ambiguous` is True when a second keyword ties on both priority and length
    but points at a different (category, subcategory).
    """
    d = _norm(desc)
    hits = []
    for k in keywords:
        kw = _norm(k.get("keyword"))
        if not kw:
            continue

        # Context gating: suppressed_by is a hard block
        if _matches_pattern(k.get("suppressed_by"), d):
            continue
        if not _kw_in(kw, d):
            continue
        # requires_context: keyword fires only when context is present
        if k.get("requires_context") and not _matches_pattern(k.get("requires_context"), d):
            continue

        raw = k.get("priority")
        try:
            prio = int(float(raw)) if str(raw).strip().lower() not in ("", "none") else 9
        except (TypeError, ValueError):
            prio = 9
        hits.append((prio, -len(kw), k.get("category"), k.get("subcategory"), kw))

    if not hits:
        return None
    hits.sort()
    bp, bneg, cat, sub, kw = hits[0]
    ambiguous = False
    for h in hits[1:]:
        if h[0] != bp or h[1] != bneg:
            break
        if (_norm(h[2]), _norm(h[3])) != (_norm(cat), _norm(sub)):
            ambiguous = True
            break
    return cat, sub, kw, bp, ambiguous


# ── section inheritance ──────────────────────────────────────────────────────

# A SECTION serial is a top-level one: "1A", "1B", "A", "B.", and — the case
# that was missing — a plain number, "2" / "9" / "15".  A sub-item serial always
# carries a dotted tail ("1B.1", "2.5.4.2") and must NOT match, or every item
# would reset the section.
#
# The 100TPM BOQ numbers its sections 1A, 1B, then 2..19.  Matching only the
# digit+letter form registered the first two and silently missed the other 17,
# so 'LOW VOLTAGE SWITCHGEAR' stayed the current section for ~900 rows and
# excavation charges, under-floor trunking, light drivers and cable jointing
# kits were all inherited as Panel.  This is only ever consulted for rows
# already identified as headings (no unit and no quantity), so a plain integer
# here cannot be an item serial.
_SECTION_SNO = re.compile(r"(?:\d+[A-Za-z]?|[A-Za-z])\.?")

# The same serial means different things in different BOQs, so the sheet decides.
#
#   BOQ-of-electrical : sections are PURE LETTERS -- "J  Cable Trays & Its
#                       Accessories" -- and 1 / 2 / 3 are tray TYPES nested
#                       under it ("Ladder", "Perforated without cover").
#   100TPM            : sections are "1A", "1B", then plain 2 .. 19
#                       (CABLE SYSTEM, POINT WIRING, EARTHING ...).
#
# Treating a plain number as a section in the first BOQ throws away the letter
# section and strands its items; refusing to in the second leaves one section
# current for ~900 rows.  A sheet that numbers sections with letters does not
# also number them with bare integers, so: bare integers are sections only when
# the sheet has no pure-letter section serial.
_ALPHA_SECTION_SNO = re.compile(r"[A-Za-z]\.?")


def _sheet_uses_alpha_sections(results, items):
    for res, item in zip(results, items):
        if res.get("kind") != "header":
            continue
        if _ALPHA_SECTION_SNO.fullmatch(str(item.get("sno") or "").strip()):
            return True
    return False


def _is_numeric_sno(sno):
    return bool(re.fullmatch(r"\d+\.?", str(sno or "").strip()))
SECTION_CAP_SUB = 90
SECTION_CAP_SEC = 75

# Leading alpha prefix in a sub-code ("CAB" from "CAB 5.2.1") — used for
# boundary detection: a prefix change resets the inherited section context.
_SUBCODE_PREFIX_RE = re.compile(r"^([A-Za-z]+)")


def _is_section_sno(sno):
    return bool(_SECTION_SNO.fullmatch(str(sno or "").strip()))


def _subcode_prefix(subcode):
    """Return the leading alpha prefix of a sub-code, or '' if none."""
    if not subcode:
        return ""
    m = _SUBCODE_PREFIX_RE.match(subcode.strip())
    return m.group(1).upper() if m else ""


def _section_match(text, keywords, subidx):
    if not text or not text.strip():
        return None
    m = match_keywords(text, keywords)
    if not m:
        return None
    cat, sub, kw, prio, amb = m
    d = subidx.get((_norm(cat), _norm(sub)))
    if d is None:
        return None
    return d, _confidence(prio, amb)


def _inherit_sections(results, items, keywords, subidx):
    """Resolve / raise flagged lines from their section context (in-place).

    Also applies authoritative inheritance for bare-spec lines: when a line's
    own keyword match identified only a generic size/grade token, the section /
    sub-heading category overrides it (same confidence caps).

    Sub-code boundary detection: when a sub-code prefix changes (e.g. CAB→ERT),
    the broad-section context is reset so items don't inherit across major sections.
    """
    cur_sec = cur_sub = cur_banner = ""
    prev_prefix = ""
    alpha_sections = _sheet_uses_alpha_sections(results, items)

    for res, item in zip(results, items):
        # ── sub-code boundary reset ──
        prefix = _subcode_prefix(item.get("subcode"))
        if prefix and prefix != prev_prefix:
            cur_sec = cur_sub = ""
        if prefix:
            prev_prefix = prefix

        if res.get("kind") == "header":
            desc = (item.get("desc") or "").strip()
            sno_raw = item.get("sno")
            is_sec = _is_section_sno(sno_raw)
            if is_sec and alpha_sections and _is_numeric_sno(sno_raw):
                is_sec = False          # a number nests under the letter section
            if is_sec:
                # A numbered heading with no section above it yet is itself the
                # banner for what follows (BOQ-of-electrical numbers tray TYPES
                # 1/2/3 beneath an unnumbered "SITC of ... cable tray" line).
                # Keep that unnumbered banner as a last-resort context so a
                # numbered sub-heading that names no category of its own does
                # not strand its items -- while a genuinely new top-level
                # section (100TPM's 2..19) still replaces cur_sec/cur_sub.
                cur_sec, cur_sub = desc, ""
            elif desc:
                if not cur_sec:
                    cur_banner = desc
                cur_sub = desc
            continue

        bare = _is_bare_spec(item.get("desc", ""))

        # For bare-spec lines that already have a match, treat as CHECK so the
        # section heading can override (the generic size token is a weak signal)
        bare_flagged = False
        if bare and res.get("flag") == "" and res.get("confidence", 0) < 100:
            res["flag"] = "CHECK"
            bare_flagged = True

        if res.get("flag") not in ("REVIEW", "CHECK"):
            continue

        hit = _section_match(cur_sub, keywords, subidx)
        cap, ctx = SECTION_CAP_SUB, cur_sub
        if not hit:
            hit = _section_match(cur_sec, keywords, subidx)
            cap, ctx = SECTION_CAP_SEC, cur_sec
        if not hit and cur_banner:
            hit = _section_match(cur_banner, keywords, subidx)
            cap, ctx = SECTION_CAP_SEC, cur_banner
        if not hit:
            # The CHECK above only exists to invite a section override.  With no
            # section to override from it is a flag the user cannot act on, so a
            # row that was otherwise auto-trusted keeps its own verdict.
            if bare_flagged:
                res["flag"] = ""
            continue

        d, c0 = hit
        conf = min(c0, cap)
        cur_conf = res.get("confidence")
        src = "sub-heading" if cap == SECTION_CAP_SUB else "section"
        inh_reason = (f"Category inherited from {src} '{ctx[:60]}' — line had no own "
                      f"keyword; confirm") if conf < CHECK_BELOW else ""

        if res["flag"] == "REVIEW" or cur_conf == 60 or bare:
            res.update(
                category=d["category"], subcategory=d["subcategory"],
                action1=d["action1"], action2=d["action2"], action3=d["action3"],
                confidence=conf,
                flag="" if conf >= CHECK_BELOW else "CHECK",
                section=ctx[:80], reason=inh_reason,
            )
        elif (cur_conf == 75 and cap == SECTION_CAP_SUB
              and _norm(d["category"]) == _norm(res.get("category")) and conf > 75):
            res.update(confidence=conf, flag="" if conf >= CHECK_BELOW else "CHECK",
                       section=ctx[:80], reason=inh_reason)


def classify(data):
    keywords  = data.get("keywords", [])
    subidx    = build_subcat_index(data.get("subcategories", []))
    items     = data.get("items", [])
    results   = []

    for item in items:
        row = item.get("row")
        if _is_section_header(item):
            results.append({"row": row, "category": "", "subcategory": "",
                            "action1": "", "action2": "", "action3": "",
                            "confidence": "", "flag": "", "matched_keyword": "",
                            "reason": "", "kind": "header"})
            continue
        m = match_keywords(item.get("desc"), keywords)
        if not m:
            results.append({"row": row, "category": "", "subcategory": "",
                            "action1": "", "action2": "", "action3": "",
                            "confidence": "", "flag": "REVIEW", "matched_keyword": "",
                            "reason": "No keyword matched — assign a category manually "
                                      "or add a keyword to the master",
                            "kind": "item"})
            continue
        cat, sub, kw, prio, ambiguous = m
        defaults = subidx.get((_norm(cat), _norm(sub)))
        if defaults is None:
            results.append({"row": row, "category": cat, "subcategory": sub,
                            "action1": "", "action2": "", "action3": "",
                            "confidence": 40, "flag": "REVIEW", "matched_keyword": kw,
                            "reason": f"'{kw}' matched {cat}/{sub}, but that pair has no "
                                      f"action default in the Subcategories master",
                            "kind": "item"})
            continue
        conf = _confidence(prio, ambiguous)
        results.append({"row": row,
                        "category":       defaults["category"],
                        "subcategory":    defaults["subcategory"],
                        "action1":        defaults["action1"],
                        "action2":        defaults["action2"],
                        "action3":        defaults["action3"],
                        "confidence":     conf,
                        "flag":           "" if conf >= CHECK_BELOW else "CHECK",
                        "matched_keyword": kw,
                        "reason":         _match_reason(kw, prio, ambiguous, conf),
                        "kind":           "item"})

    _inherit_sections(results, items, keywords, subidx)
    return {"results": results, "summary": summarize(results)}


def summarize(results):
    items       = [r for r in results if r.get("kind") == "item"]
    by_cat      = Counter()
    by_subcat   = defaultdict(Counter)
    by_action   = Counter()
    by_conf     = Counter()
    review      = 0
    needs_check = 0

    for r in items:
        if r["flag"] == "REVIEW":
            review += 1
        if r["flag"]:
            needs_check += 1
        c = r.get("confidence")
        if isinstance(c, (int, float)) and c:
            by_conf[f"{int(c)}%"] += 1
        elif r["flag"] == "REVIEW":
            by_conf["REVIEW (no match)"] += 1
        cat = r["category"] or "(unassigned)"
        sub = r["subcategory"] or "(none)"
        by_cat[cat] += 1
        by_subcat[cat][sub] += 1
        for col, label in (("action1", "Price List"),
                           ("action2", "Vendor Quotation"),
                           ("action3", "Calculation")):
            if r[col]:
                by_action[label] += 1

    return {
        "total_items":    len(items),
        "review":         review,
        "needs_check":    needs_check,
        "by_category":    dict(by_cat),
        "by_subcategory": {c: dict(v) for c, v in by_subcat.items()},
        "by_action":      dict(by_action),
        "by_confidence":  dict(by_conf),
    }


def main():
    if len(sys.argv) > 1 and sys.argv[1] not in ("-", ""):
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)
    out  = classify(data)
    text = json.dumps(out, indent=2, ensure_ascii=False)
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Wrote {sys.argv[2]} ({out['summary']['total_items']} items, "
              f"{out['summary']['needs_check']} to check incl. "
              f"{out['summary']['review']} REVIEW)")
    else:
        print(text)


if __name__ == "__main__":
    main()
