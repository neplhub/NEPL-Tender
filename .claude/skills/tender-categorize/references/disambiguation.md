# Classification Disambiguation — Tender Categorize Skill

This is the human-readable counterpart to `classify.py`'s engine rules.
When a tender produces unexpected classifications, use this doc to decide
which master field to edit — **never edit classify.py to hardcode one tender's data**.

---

## How the engine classifies a line

1. **Keyword scan** — `match_keywords()` finds the best keyword in the
   description (lowest priority number wins; ties broken by keyword length).
2. **Context gating** — two optional fields per keyword control when it fires:
   - `suppressed_by`: if the description matches this regex, the keyword is
     **ignored entirely**.  Use when a token also appears on equipment that isn't
     that item class (e.g. "11kv" on a switchgear panel).
   - `requires_context`: keyword fires only when this regex is also present.
     Use when a bare token is too generic without supporting context (e.g. voltage
     grade only valid when "cable"/"xlpe"/"sqmm" is present).
3. **Sub-category default lookup** — the matched (category, sub-category) is
   looked up in `Subcategories` for the default Action-1/2/3.
4. **Confidence assignment** — Priority 1 → 100%, Priority 2 → 90%, Priority 3 → 75%,
   ambiguous tie → 60%.
5. **Section inheritance pass** — after all lines are scored, flagged lines
   (REVIEW / CHECK) are resolved from their nearest section heading.
6. **Bare-spec override** — lines whose description is _only_ a size/grade token
   (e.g. "4C × 10 Sqmm") have their classification overridden by the section heading
   even if the keyword match was not flagged — because the bare size is too weak a
   signal to trust over an explicit section context.

---

## Known disambiguation rules (in the master Keywords tab)

### Voltage-grade keywords (11kV, 6.6kV, 33kV, etc.)

Problem: "11kV HV Switchgear Panel" was classified as _HT Cable_ because the
`11kv` token at Priority 1 beat `switchgear` at Priority 2.

Fix (in Keywords master, rows for voltage-grade tokens):

| Field | Value |
|---|---|
| `requires_context` | `cable\|xlpe\|sqmm\|conductor\|c\s*x\|core` |
| `suppressed_by` | `panel\|switchgear\|board\|termination kit\|vcb\|acb` |

Effect: a real HT cable ("11kV 3C×185 Sqmm XLPE") still classifies correctly.
A switchgear panel with "11kV" in its description routes to Panel.

---

### MCB / MCCB in DB sections

Problem: "Incomer 32A FP MCB" in a Distribution Board section classified as
_Cables/Termination_ because a "termination" keyword fired on MCB panel items.

Fix: add `suppressed_by = db\|distribution board\|incomer\|sld\|mdb\|eldb` to the
bare `mcb` / `mccb` keyword rows.

Effect: MCB/MCCB rows inside a DB section inherit from the "Distribution Board"
sub-heading → Panel/DB/Vendor Quotation.

---

### Bus-duct bare specs

Problem: "Straight length", "Horizontal bend", "Transformer end spreader box" under
a "Bus Duct" section heading had no keyword match (REVIEW) or matched incorrectly
(Transformer keyword on "spreader box").

Fix: the **section inheritance** pass handles these automatically — any REVIEW or
CHECK line under a "Bus Duct" sub-heading inherits Busduct/Busduct/Vendor Quotation.
For "Transformer end spreader box", add `suppressed_by = spreader\|busduct\|bus duct`
to the Transformer keyword so it doesn't fire on duct accessories.

---

### Cable sub-types (power vs termination vs HT vs control)

Problem: "4C × 10 Sqmm" under a "Cable End Termination" heading should be
_Cables/Termination_, not _Power cables_.

Fix: bare-spec override (built into `classify.py`).  The engine now detects that
"4C × 10 Sqmm" is a bare size token, treats its keyword match as CHECK, and lets
the "Cable End Termination" sub-heading override it → Termination.

For instrumentation (twisted-pair / shielded cable) to route to VQ:
Add a keyword "twisted pair" / "shielded" at Priority 1 pointing to
Cables/Instrumentation Cable, Action-2 = Vendor Quotation.

---

## Sub-code boundary detection

When the BOQ has a "sub-code" column (e.g., "CAB 5.2.1" in column B), the engine
detects changes in the leading alpha prefix (CAB → ERT) and resets the inherited
section context automatically.  Items cannot inherit across major BOQ sections.

---

## Section inheritance caps

| Source heading type | Confidence cap | Flag |
|---|---|---|
| Specific sub-heading (e.g. "HT Cable Terminations") | 90% | auto-trust |
| Broad lettered section (e.g. "EARTHING & LIGHTNING") | 75% | CHECK |

A 75% CHECK line is highlighted amber so it gets a quick manual glance.  If the
broad section is genuinely ambiguous (Earthing vs LPS), the CHECK is the safety net.

---

## When to edit the master vs edit classify.py

| Scenario | Fix |
|---|---|
| A keyword fires on wrong item class | Add `suppressed_by` to that keyword row |
| A keyword misses because context is absent | Add `requires_context` to that keyword row |
| An item class has no keyword match at all | Add a new keyword row |
| A sub-category's default actions are wrong | Edit the Subcategories row |
| A section heading routes to the wrong category | Fix the heading's keyword row |
| A bare-spec line inherits wrong category | Fix the section/sub-heading keyword |

Never hardcode a specific tender's section codes into `classify.py` — the data
belongs in the master so it benefits every future tender.
