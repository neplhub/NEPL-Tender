# Costing build - assumptions & open questions

Schedule: `d:/Agentic AI Tools/Demos/NE Electrical/panels/jobs/IMCC PANEL/CLIENT DETAIL/feeder-schedule.json`

- IMCC-ACB: some feeder labour rates have no precedent -- wiring total is a floor, not a figure
- IMCC-ACB: 2700mm wide -> 2 shipping sections (transport limit ~2500mm); joint busbars + labour added
- IMCC-MCCB: some feeder labour rates have no precedent -- wiring total is a floor, not a figure
- IMCC-MCCB: 2700mm wide -> 2 shipping sections (transport limit ~2500mm); joint busbars + labour added

## Reviewer notes (from reading the client detail)

- **Two variants costed, one panel to be chosen.** The client's BOM is headed
  "INCOMER : ACB - 400 A" but every catalog ref is an **E2.2N 1000** frame
  (with an Iu=2000 fix part). `IMCC-ACB` honours the client's refs (1000A TP
  ACB); `IMCC-MCCB` is the house 400A TP MCCB alternative — the same two
  variants the team's own workbook carried, where the team's FINAL was the
  MCCB. Pick one before pricing.
- **Fault level:** incomer/bus **36 kA** by house rule (400A+ incomer, no
  client-stated figure — rule given by user 2026-07-16); outgoing **70 kA**
  is client-stated (C.1 `Ekip M-I-70KA` = XT2H).
- **The 2x 63A MCCB outgoing feeders come from the LAYOUT tab only** (modules
  2F3/2F4 + the module summary). The BOM has no section itemising them —
  confirm they are wanted and their duty.
- **Client-stated busbar vs GA proposal:** client F.7 states 800A bus,
  50x10x2/phase AL. The GA sizes off the incomer instead: ACB variant
  1000A -> 2x75x10; MCCB variant 400A -> 2x25x10. Neither reproduces the
  client's stated bar — a 400A incomer on an 800A bus (or a 1000A ACB on it)
  is a mismatch in the client's own document. Confirm which governs.
- **Client fabrication honoured:** 2250H x 2700W x 800D (GA dims at 100%),
  floor mounted, double front, compartmentalised, **cable entry TOP**
  (detachable gland plate 3.0mm), 14/16 SWG CRCA IP42, powder coat 7032/7035.
- **Section H "CO2 flooding system" is NOT costed** — the BOM gives no
  itemisation and no kit exists for it in the corpus. Needs a vendor
  quotation or client detail.
- Confidence/Basis sit in columns M/N outside the priced A:L box. MODEL/MRP
  are deliberately blank — run `panel-boq-pricing` on this file next.
