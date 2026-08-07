---
name: termination-price-ingest
description: >-
  Ingest a cable-termination accessory price list (glands, shrouds, earth tags,
  lugs, terminals, ferrules, crimping tools) into the termination price master
  (pricing/termination-master.xlsx). Use whenever the user drops a list into
  termination/incoming or says "new termination price list", "new gland price
  list", "new lug price list", "ingest the Metal Craft / Braco price list",
  "update the gland rates", or wants a gland/lug/terminal PDF normalized into
  the termination catalog. Reads any brand's PDF (scanned lists are rasterized
  and read visually), versions by effective date, keeps old lists as history,
  and archives the PDF. Separate from the cable pricing system and from panel
  price ingestion.
---

# Termination price-list ingestion

Turns a manufacturer's termination price list into normalized rows in
`pricing/termination-master.xlsx`, with full version history.

This is the **third pricing category**, alongside cables and panels. It exists
separately because the data has a different shape: a cable is looked up by an
exact description, a **gland is chosen by which OD band the cable falls into**,
and one gland code carries up to three prices (inch / metric / NPT entry
thread). Do not merge it into either of the others.

## Paths (this project)

**The master lives in `pricing/` beside the cable one** (the user's layout, set
2026-07-27: every price book in one folder). Its working folders stay under
`termination/`. Two locations, on purpose — do not "tidy" the master back into
`termination/`.

- Master: **`pricing/termination-master.xlsx`**
  (its neighbour `pricing/cable-price-master.xlsx` is a *different* category —
  never write termination rows into it)
- Drop-box for new PDFs: `termination/incoming/`
- Payload staging: `termination/incoming/_staging/`
- Archive (per brand): `termination/price-lists/<Brand>/`
- Backups: `termination/_backups/`
- Scripts: `.claude/skills/termination-price-ingest/scripts/`
- Run scripts from the `scripts/` dir (so `import termlib` works), passing
  absolute paths. Use the Bash tool with `python`.

## Before you start
1. Read `references/master-schema.md` (columns) and
   `references/payload-schema.md` (the `catalog.json` contract).
2. Read `references/pdf-reading-guide.md` — the per-brand table anatomy and the
   traps. **Read it before reading any PDF**; it names the mistakes that have
   already been made once.
3. If the master does not exist:
   `python init_termination_master.py "<abs>/pricing/termination-master.xlsx"`
4. **Excel must be closed.** Every write fails on a file lock otherwise.

## Procedure
1. **Find the PDF**: newest file in `termination/incoming/`. If several, list
   them and ask which (or do them one at a time).
2. **Plan the read**: `python pdf_pages.py "<pdf>" --plan` gives the page count,
   a batch plan, and tells you whether the list is scanned. `--wef` scans for
   the printed effective date — always confirm it visually, never invent one.
3. **Read the PDF visually.** For a scanned list,
   `python pdf_pages.py "<pdf>" --rasterize "2-6" "<scratch>" --dpi 170` first,
   then Read the PNGs. Read even text-extractable lists by eye: **table titles
   are often images**, so a text-only pass gives you rows with no idea what
   class of part they are. Use the text layer to cross-check figures, not to
   drive the extraction.
4. **Resolve the brand** against the `brands` sheet. New brand → say so and add
   it.
5. **Write the payload** to `termination/incoming/_staging/<brand>_catalog.json`
   per `references/payload-schema.md`. For a first ingest of a large list,
   write a generator under `termination/_initial-ingest/` instead of raw JSON —
   the transcription then stays reviewable and reproducible (see
   `gen_metalcraft.py`).
6. **Gate it**: `python validate_payload.py "<catalog.json>"`. Fix every ERROR
   before going further. Warnings are for a human to eyeball.
7. **Run, in order** (from `scripts/`):
   - `python backup_master.py "<master>" "<abs>/termination/_backups"`
   - `python append_catalog.py "<master>" "<catalog.json>"`
   - `python recompute_supersede.py "<master>"`
   - `python archive_pdf.py "<master>" "<incoming.pdf>" "<abs>/termination/price-lists" "<Brand>" "<YYYY-MM-DD>" <rows> TRUE "notes"`
8. **Check**: `python spot_check.py "<master>" --brand "<Brand>"`. Anchors must
   pass; integrity checks must be OK.
9. **Report**: brand, effective date, rows by item class, synthetic codes,
   anything you were unsure of, what the list does NOT cover, and the archived
   path.

## Querying what is loaded (read-only)

```bash
python find_gland.py "<master>" --cable "3.5C x 95 Al armoured"   # OD looked up
python find_gland.py "<master>" --od 34.5 --armoured --flameproof IIA-IIB
python find_lug.py   "<master>" --size 95 --class LUG_ALUMINIUM
python find_lug.py   "<master>" --classes
python find_gland.py "<master>" --od 34.5 --discount 45           # list + net
python report_ingestion_log.py "<master>"
```

Both finders **return every candidate and refuse to pick one**. That is
deliberate: OD bands overlap between series, and size + bolt hole does not
identify a lug (Braco lists several parts at one size and hole, at different
prices).

**Discounts are never stored.** Pass `--discount <pct>` per query; without it
every figure is the printed list price. `--cable` resolves the diameter from
`cable_od` and stops with an explanation if the cable is not in the reference —
it never guesses one.

To load or extend the diameter reference:

```bash
# the current authority: the team's End Termination Kit Master Sheet.
# A-F is the cable + its OD; G-J is their own gland assignment per kind.
python "<abs>/termination/_initial-ingest/gen_cable_od.py" \
    "<abs>/cables/Input Files/End Termination Kit Master Sheet.xlsx" \
    "<abs>/termination/incoming/_staging"
python append_cable_od.py  "<master>" "<staging>/cable_od.json"
python append_gland_map.py "<master>" "<staging>/gland_map.json" --dry-run

# the older description+OD layout is still accepted directly
python append_cable_od.py "<master>" "<Cable Outer Dia.xlsx>" --brand POLYCAB --dry-run
```

**Why two sheets.** `cable_od` (A–F) is cable physics and answers for any gland
maker; `gland_map` (G–J) is a commercial decision against **one** maker's range.
Folded together, Metal Craft's product codes become a property of the cable,
which they are not — no second maker could be added without rewriting the
diameters. Split, the diameter stays the pivot and an unmapped maker is still
selected by band-searching the same OD.

`append_gland_map.py` **is a gate**: every row is resolved against the live
catalog before anything is written, and a row that will not resolve stops the
run. A mapping that points at a part the price book does not carry is worse than
no mapping — it quotes a model nobody can order. Where the team's chosen gland
does not contain their own stated diameter, that is *their* judgment: it is
loaded as given, noted on the row, and printed as a warning. Never corrected.

`cable_od` is append-only, so **newest `effective_date` wins** per cable at query
time. 3.5C×95 Al armoured is 34.5 mm in the older reference and **37.2 mm** in
the End Termination Kit master — a different gland. `find_gland.py` and
`glandlib._newest()` both apply this; keep them in step.

## Rules & guardrails
- Always `backup_master.py` before writing.
- **Append-only**: never edit or delete existing rows. A newer list supersedes
  the old one by effective date, handled by `recompute_supersede.py`.
- **Idempotent**: re-ingesting the same list adds 0 rows. Verify this — it is
  the check that the book can never quietly double up.
- **One code, one thread standard, one row.** ET / metric / NPT prices for the
  same code are three different orderable parts. Never collapse them, and never
  guess which one a job wants.
- **Never invent a part number.** Where the supplier prints none, mint one with
  `termlib.synth_code()` (leading `~`) and say so in `notes`. A `~` code must
  never be quoted at a supplier.
- **A blank rate is legal and meaningful** — "listed but this document does not
  price it" is a different answer from "no such part". Keep the row.
- **Record the list as printed.** Where a figure looks wrong (a packing count
  that breaks its own run, an NPT price below the metric one), ingest it as
  printed and flag it in `notes`. Do not silently "fix" a supplier's list.
- **Rates are ex-works; taxes and packing are extra.** Never add tax silently.
- Report what a list does **not** cover. Silence is not zero.
