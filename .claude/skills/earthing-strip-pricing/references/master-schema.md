# `pricing/earthing-master.xlsx` — column by column

Four sheets. The column order here MUST match `earthlib.SCHEMA` and
`init_earthing_master.SCHEMA` — the latter re-declares it standalone so it can
bootstrap a book with nothing else present, and the two must stay identical.

The book sits in `pricing/` beside `cable-price-master.xlsx` and
`termination-master.xlsx`: that folder is the **price-book folder**, not the
cable folder, so every book is in one place. Its working folder is
`earthing/_backups/` — two locations, on purpose.

---

## `materials` — one row per canonical material

| column | meaning |
|---|---|
| `material_id` | `M001`, `M002` |
| `material_code` | `COPPER`, `GI`. The key everything else joins on. |
| `material_name` | how it prints when the line gives no better word |
| `density_factor` | **9** for copper, **8** for GI. The team's rounded figures (true 8.96 / 7.85), used as they use them. |
| `aliases` | pipe-separated, every way the team writes it. Matching folds full stops, so `CU.` and `G.I.` are covered by `CU` and `GI`. |
| `standard_sizes_mm` | pipe-separated `50x6|25x3|…`. Drives the 90% "not a size on hand" flag — a soft note, never a refusal. |
| `added_date`, `source`, `notes` | provenance |

**Hot Dip GI is an alias of GI, not a row of its own** (user, 2026-07-30). If it
ever needs its own rate, promote it to a row here plus a `rates` row; nothing in
the engine assumes there are exactly two materials.

The alias list carries **`COPER`** — a real typo in the team's own BOQ
(`Earth Busbar System (EBS), 50X 6 mm Coper`). Recorded, not corrected.

---

## `rates` — dated, append-only

| column | meaning |
|---|---|
| `rate_id` | `R001`… |
| `material_code` | joins to `materials` |
| `rate_per_kg` | the figure |
| `rate_uom` | always `Rs/Kg` today |
| `effective_date` | `YYYY-MM-DD`. The seeded rows carry **2026-07-27**, the source file's last-saved date — the sheet prints no date, and the note says so. |
| `source` | who said so |
| `ex_gst` | `TRUE`. Never anything else without saying so out loud. |
| `superseded` / `superseded_by` | recomputed on every write; exactly one live row per material |
| `notes` | e.g. `was Rs 1400/kg` |

**`rates_update.py` is the only sanctioned writer.** A new rate never overwrites
the old one — it supersedes it. That is what keeps *"what were we quoting in
June"* answerable and lets `calc_earthing.py --as-of` reproduce an old offer
exactly, at 75% confidence with the reason naming the supersession.

Two refusals, both deliberate:
- outside **5–20000 Rs/kg** — a typo like `85` → `8500` is the likeliest real
  mistake, and it would quote 100×;
- more than **5×** from the rate in force, unless `--force`. Metal moves; it does
  not move like that between two updates.

---

## `methods` — the calculation, carried as data

This is the "master understanding sheet": the book explains itself to whoever
opens it, in the team's own words.

| `method_code` | in → out | what it is |
|---|---|---|
| `STRIP_PER_MTR` | Mtr → Rs/Mtr | the team's formula, verbatim from column G |
| `STRIP_KG_PER_MTR` | Mtr → Kg/Mtr | the middle of it: the weight of one metre |
| `PER_KG_DIRECT` | Kg → Rs/Kg | **no formula.** The per-kg rate is the answer. |

`formula_text` is the team's wording; `expression` is the safe machine form;
`worked_example` is a real line with its real answer.

---

## `change_log` — every change, old → new

| column | meaning |
|---|---|
| `log_id` | `L001`… |
| `action` | `CREATED`, `RATE_UPDATE` |
| `material_code`, `old_rate`, `new_rate` | the move |
| `effective_date`, `source`, `changed_at` | when it applies, who said so, when it was recorded |
| `notes` | alias resolution (`HDGI -> GI`), or `forced past the 5x guard` |

---

## There is deliberately NO discounts sheet

Same standing instruction as the termination book (user, 2026-07-27): trade
terms move per job and per negotiation, so a stored discount goes stale silently
and quotes a wrong net at full confidence. Here it does not even arise — the
rate per kilo *is* the negotiated metal rate. There is no list price to discount.

## And no wastage or allowance column

The team's calculation sheet has none, so none is applied. If they do add a
cutting percentage it belongs here as an explicit column, never folded into the
sum where it would be invisible.
