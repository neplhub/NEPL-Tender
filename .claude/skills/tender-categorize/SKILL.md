---
name: tender-categorize
description: >-
  Step 1 of pricing a tender BOQ: classify every line item and decide how its
  price will be obtained, before any pricing. Use whenever the user says
  "categorize this tender", "add the categories", "do step 1 / the triage",
  "add category and actions", "add the 5 columns", or drops a new tender BOQ that
  needs Category / Sub-category / Action-1 (Price List) / Action-2 (Vendor
  Quotation) / Action-3 (Calculation) added. Reads the "Tender Category Master"
  Google Sheet as the rulebook, auto-classifies the obvious bulk by keyword,
  flags ambiguous lines REVIEW (never guesses), writes both tabs autonomously
  via a single Python script. Hands Price List rows to the tender-cable-pricing
  skill.
---

# Tender categorize (Step 1 triage / action routing)

Adds the routing columns to a tender BOQ — **Category, Sub-category, Action-1
(Price List), Action-2 (Vendor Quotation), Action-3 (Calculation)**, plus
**Scope, Remarks, and Confidence** — so every line is bucketed and routed to
the right pricing engine.

The single script `categorize_tender.py` does everything: reads the tender,
loads the master rulebook, classifies, writes both output tabs, applies
formatting. **Claude runs this script; the user only eyeballs the amber rows.**

---

## Where this job lives

Every new client job lives in one folder, and this skill only ever writes inside
it:

```
clients/<CLIENT>/<TENDER OR JOB>/
  Input/             what the client sent, verbatim. Nothing writes here.
  Working/<kind>/    where this skill runs, and re-runs. `_backups/` lands here.
  Output/<kind>/     what we send. Written by promote.py and by nothing else.
```

This skill's folder is **`Categorization`**, and it is step 1 — everything else
starts from what it produces.

No job folder yet? Set it up first (safe to run again):

```bash
# from .claude/skills/client-workspace/scripts/
python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>"
```

Three rules:

1. **Read the BOQ from `Input/`, write the categorized sheet into
   `Working/Categorization/`** — never back into `Input/`, never into `Output/`.
2. **A file in Working carries no version number.** Version numbers exist only in
   Output.
3. **To send it, promote it — never copy by hand:**
   ```bash
   python promote.py "<abs>/clients/<CLIENT>/<JOB>" categorization
   ```

Termination and earthing each take their **own copy** of the categorized sheet
into their own Working folder before adding their columns. So re-running this
step can no longer wipe out their blocks — a trap those skills used to warn about
in terms of running order, now closed by the folder layout.

**This can run entirely on local files — no Google needed.** It takes two
settings, not one: the input and output workbooks, plus the exported rulebook.

```bash
python categorize_tender.py \
    --local "<job>/Input/<boq>.xlsx" \
            "<job>/Working/Categorization/<boq>_CATEGORIZED.xlsx" \
    --master-local "<abs>/config/tender-category-master.xlsx" --append-cols
```

`--append-cols` copies the whole workbook and adds the columns beside each BOQ
tab, which is what the Sheets route does and what the downstream skills expect.
Without it you get a standalone table instead. The Google Sheets route below is
unchanged and still available.

Jobs made before 2026-08-07 stay exactly where they are — `tenders/categorized/`,
`cables/Categorized/`, `panels/jobs/`, `Point Wiring/jobs/`. Do not migrate them;
several are reference files the accuracy checks point straight at.

---

## One-time setup (already done for this deployment)

- Service-account JSON: `config/service-account.json`
- SA email `tender-categorize-sa@ne-electrical.iam.gserviceaccount.com` has:
  - Viewer on **Tender Category Master** sheet
  - Editor on **Tenders Drive folder** (cascades to tender sheets inside it)
- For any tender sheet **not** inside that folder, share it individually with the SA email (Editor) before running.

Full setup instructions: `references/setup-service-account.md`.

---

## Master data (the rulebook)

**Tender Category Master** — Google Sheet id `1gDlUWG0KjpXGXzqMONUMwL_3Q-ia4S3uk0pAuAfvLcw`:

| Tab | Purpose |
|---|---|
| `Keywords` | keyword → (Category, Sub-category, Priority). Optional columns: `Requires Context` (regex — keyword only fires if present), `Suppressed By` (regex — keyword skipped if present) |
| `Subcategories` | (Category, Sub-category) → default Action-1/2/3 |
| `Scopes` | scope/division names + typical action |
| `Categories` | Canonical names + aliases |

To fix a misclassification: **add or edit a row in Keywords or Subcategories**,
then re-run the script.  Never hardcode tender-specific logic into the Python.

---

## Procedure

### Step 1 — Get the tender sheet URL or id

Ask the user for the Google Sheet link if not already provided.
If the workbook has multiple raw data tabs, ask which one is the BOQ
(or pass `--tab "<name>"` to the script).

If the tender sheet is new (not inside the shared tenders folder), share it
with the SA email first:

```python
# Via google-workspace MCP:
manage_drive_access(file_id=<sheet_id>, action="grant",
    share_with="tender-categorize-sa@ne-electrical.iam.gserviceaccount.com",
    role="writer", send_notification=False)
```

### Step 2 — Run the script

```bash
cd "d:\Agentic AI Tools\Demos\NE Electrical\.claude\skills\tender-categorize\scripts"
python categorize_tender.py "<sheet_url_or_id>"
```

The script auto-detects the BOQ layout, loads the master, classifies every
line, writes both output tabs with formatting, and prints a summary + anchor
checks.  Re-running is safe — tabs are recreated from scratch.

**Optional flags:**

| Flag | When to use |
|---|---|
| `--tab "<name>"` | Workbook has multiple raw BOQ tabs |
| `--master "<id>"` | Using a non-default master sheet |
| `--service-account "<path>"` | SA JSON not at default location |

### Step 3 — Report back to the user

Tell the user:
- Total items classified, auto-trusted count, needs-check count, REVIEW count
- Link to the sheet so they can open "Categorization (Step 1)"
- Which amber rows (< 90% Confidence) need their attention
- Anchor check results (PASS/FAIL)

The user's only job is to **eyeball the amber-highlighted rows**:
- **75% CHECK** — section-inherited from a broad heading; confirm it's right
- **60% CHECK** — ambiguous keyword tie; pick the correct routing
- **REVIEW** — no keyword match; assign manually or escalate

To fix a systemic wrong classification: add/edit the master Keywords tab
(`Requires Context` / `Suppressed By` / new keyword row), then re-run.
Never hand-edit individual BOQ cells.

---

## Output columns (13 columns, A–M)

| Col | Header | Notes |
|---|---|---|
| A | Section | Sub-code or S.No of the section |
| B | S.No | Original item serial number |
| C | Description | Trimmed to 90 chars |
| D | Unit | From the BOQ |
| E | Total Qty | From the BOQ |
| F | Category | e.g. Cables & termination |
| G | Sub-category | e.g. Power cables |
| H | Action-1 (Price List) | Set when price list applies |
| I | Action-2 (Vendor Quotation) | Set when vendor quote needed |
| J | Action-3 (Calculation) | Set when calculated |
| K | Scope | Division (Panel / Lighting / Wiring / Service / blank) |
| L | Remarks | CHECK / REVIEW reason; section-inheritance note |
| M | Confidence | 100% / 90% / 75% / 60% / blank; amber if < 90% |

---

## Confidence rubric

| Score | When | Review |
|---|---|---|
| 100% | Priority-1 keyword, one clear group | Auto-trust |
| 90% | Priority-2 keyword | Auto-trust |
| 75% | Priority-3 or section-inherited from specific sub-heading | CHECK |
| 60% | Ambiguous tie or very weak token | CHECK |
| 40% | Category found but no action default | REVIEW |
| blank | No match | REVIEW |

---

## Hand-off

**Price List** rows → run `tender-cable-pricing` skill next on the same BOQ.
**Vendor Quotation** and **Calculation** rows → routed to their engines.

---

## Guardrails

- **Never modify the raw BOQ tab** — the script writes to new tabs only.
- **Never silently guess** — unmatched lines are REVIEW, not a guess.
- **Never hardcode section codes** — fix the master, not the script.
- All rates are ex-GST. Never add GST silently.
