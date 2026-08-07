# Rates policy

Three kinds of number live in the GA system, with three different owners:

1. **Physics** (densities, current densities, the ÷2 neutral rule) — in
   `galib.py`, verified by gate 2 against every reference sheet. Nobody
   edits these.
2. **House practice** (labour bands, bar choices, run lengths, module
   heights, the weight model) — learned by `learn_ga.py` /
   `calibrate_weight.py`, refreshed by re-learning when new reference
   workbooks arrive. Never hand-edit the JSONs.
3. **Market rates** (AL, CU, FAB_POWDER ₹/kg) — **the team's**, in
   `panels/_ga/metal_rates.json`, dated, append-only + supersede.
   `rates_update.py` is the only sanctioned writer:

   ```
   python rates_update.py "<abs>/panels/_ga" --material AL --rate 480 \
       [--date 2026-07-16] [--source "dealer quote"]
   python rates_update.py "<abs>/panels/_ga" --list
   ```

Semantics:
- The newest `effective_date` per material is current; older rows stay as
  history (`superseded: true`). Same discipline as the price masters.
- Several same-date observations can coexist (the corpus has 420/400/325 AL
  in one workbook); `load_ga` takes the **highest** current rate
  (conservative for costing) — the spread stays visible in `--list`.
- Every generated GA stamps the rates + dates it used (summary cell R12 and
  the RATES USED note). A rate older than **90 days** raises a build-report
  warning naming the update command.
- Labour rates drift too, but slowly — they refresh via re-learning, and the
  lookup already prefers the newest vintage (`_latest_mode`). If the team
  ever wants direct control of labour rates, promote them to a dated table
  like the metals; until then, don't hand-edit `labour_rates.json`.

Corpus range for sanity (mid-2026): AL ₹325–500/kg, CU ₹895–1,500/kg,
FAB_POWDER ₹140–195/kg. `rates_update.py` refuses anything outside
₹50–5,000/kg.
