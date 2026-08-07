# Expansion rules — what holds, and what looks true but is false

Every rule here was tested against all five independent reference workbooks.
The refuted ones matter more than the confirmed ones, because each of them is a
plausible rule that would have produced a *confidently wrong* costing sheet.

The corpus is smaller than it looks: **`ALL PANEL REFERENCE`'s PCC and APFC tabs
are byte-identical copies of SLD-2 (Sachin Infra)**. Only its MCC and PDB tabs
are unique. So "three sheets agree" often means two do.

---

## Confirmed — encoded

| Rule | Evidence |
|---|---|
| `LED INDICATION - TRIP` is **AMBER** | 37/37, no exception |
| **ACB incomer** → `ON` = GREEN, `OFF` = RED | 4/4 |
| **ACB / MCCB outgoing** → `ON` = RED, `OFF` = GREEN | 3/3 and all instances |
| **MCB outgoing kit** is exactly `MCB` / `POWER WIRE` / `POWER TERMINAL` | 53/65 blocks |
| **DOL starter** and **RCCB outgoing** kits | 100% core, one sequence |
| Capacitor-stage switching device = **1.8 × I_stage**, rounded to a standard frame, floored at 16A | 5→16, 10→25, 20→50, 25→63, 50→125, 100→250 — every stage in the corpus |
| APFC incomer = next frame **> 1.1 × I** (the IEC 60831 capacitor overcurrent allowance) | 4/5 (115→200, 100→160, 510→800, 80→125) |
| `SPREADER LINK` qty = **2** | 42/45; the 800A frame takes **1**, described `4P` |
| `PHASE BARRIER` on **400–630A outgoing MCCBs in PCC panels** | 6/6, both independent workbooks |

Note the frame rounding carries a **1% tolerance**: a 20 kVAr stage computes to
50.08 A and the team fits a 50A MCB, not a 63A. Without the tolerance every such
case rounds up a frame. It is kept at 1% because the widest real overshoot in the
corpus is 0.16% — anything looser starts under-sizing genuine loads.

---

## Refuted — do NOT re-add these

### Kits keyed on `(device, role, rating)`
**False.** "MCCB outgoing" then has **ten conflicting definitions and zero rows
common to all of them**. A 125A MCCB outgoing is 3 rows in BOQ-1 and 9 rows in
SLD-3. **Panel archetype is a required fourth key.**

### `PHASE BARRIER` on any MCCB ≥ 400A
**False in both directions.** The **800A** MCCB has **no** phase barrier in all
four of its appearances (it is a different frame, with integral barriers), while
**250A and 315A incomers do** have one. Encode it as the band 400–630 outgoing,
not a threshold.

### APFC incomer = `kvar·1000/(√3·415)`, next frame strictly greater
**False, and the "supporting" data point was a counterexample.** 115 kVAr
computes to **159.99 A**, not 160.0. The rule predicts a 160A breaker; the sheet
uses **200A**. Rounding 159.99 to "160.0" made the rule appear to work by luck.
Use the 1.1× form — and note even that fails the 600 kVAr case (834 A → the team
used **1250A**), which is in the ACB band and returns `REVIEW`.

### ≥50 kVAr stage ⇒ MCCB + spreader link
**False.** BOQ-1's 50 kVAr stage is **two 25 kVAr sub-blocks on 63A MCBs**. And
SLD-2's stage MCCBs carry **no spreader link at all**. Use the 1.8× rule and let
the frame decide the device.

### Two capacitor-stage kits (plain vs detuned)
**Understated — there are five.** Plain-440V in two flavours (`PHASECAP HD` and
`MPP HEAVY DUTY CAN`), detuned-**480V** (over-rating ratio is *not* constant:
1.25 / 1.125 / 1.10), detuned-**525V** (constant ×1.324), and a **fixed,
contactor-less** bank inside a PCC. A generator that knows only two will emit
wrong capacitors for the 480V family.

### `LED - ON` colour is derivable from role
**Partly false.** It holds for ACBs. But **capacitor stages contradict themselves
inside a single tab**: SLD-2's 10 kVAr stage is RED/GREEN while its 20/50/100
kVAr stages are GREEN/RED (they were pasted from a different template — the
tell is `SELECTOR SWITCH` vs `SELECTOR SWITCH WITH OFF`). And BOQ-3's stages have
no LED rows at all. Per-kit field with a default; never a rule.

### Breaking capacity (kA) from the feeder rating
**False.** kA tracks the **panel's prospective fault level**. The same 250A
feeder appears at 25, 36 and 70 kA. It is a panel parameter — ask.

**One sanctioned default (user, 2026-07-16):** when the client states no fault
level at all and the **incomer is ≥400A**, default the incomer/panel bus to
**36 kA**, with "house rule: 400A+ incomer -> 36 kA" in the basis. A
client-stated figure — including one embedded in a breaker reference
(`Ekip M-I-70KA` = XT2H 70 kA) — always overrides it; a sub-400A incomer still
has no default.

**And it only applies to MCCBs and ACBs.** An MCB — including every CONTROL MCB —
is a 10 kA device by construction; an RCCB has no kA. Templating the panel's
fault level into an MCB emits `63A, FP, 25 KA, C CURVE` where the team specs
`63A, FP, 10 kA`. This was a live bug, caught by the BOQ-1 validation.

### The capacitor-duty contactor is always over-rated
**A good default, not an invariant.** 5→7, 10→12.5, 25→33, 50→60 all confirmed —
but SLD-3 has a 20 kVAr stage on a **20 kVAr** contactor (1:1), and the fixed
bank has **no contactor at all**.

### The kVAr ladder is {5, 10, 25, 50, 100} and the split is derivable
**False on both counts.** The ladder must include **20**, and 20 and 25 never
co-occur — each estimator picks a sub-ladder. And the split is a **judgment
call**: 115 = 5+10+25+25+50 while 100 = 5+10+10+25+50; a greedy largest-first
rule gives neither. The estimator is matching the APFC relay's stage count
(8-stage → 5 stages; 16-stage → more) and keeping fine granularity at the bottom
so the relay can trim in small steps.

So the split is an **input**, and the build asserts `Σ(stage × qty) == bank
total`. That assertion catches the one real error in the corpus: BOQ-3's
`APFC PANEL!F96` prices the 100 kVAr block at qty **4** (710 kVAr) against a
stated **510** — its own title, its GA tab and the client's BOM all say 510.

---

## The `variant` key — a 5th dimension, learned the hard way

One `(archetype, device, role, rating)` can still cover two genuinely different
builds. Each of these was found by generating a sheet and diffing it:

| variant | Why it exists |
|---|---|
| `detuned-525` / `detuned-480` / `plain-440` | The capacitor FAMILY changes the **row list**, not just the numbers. BOQ-3's 525V stages use `ILLUMINATED PUSH BUTTON`; SLD-2's 480V stages use `LED INDICATION` + a `SELECTOR SWITCH`. Merged, every stage got both. |
| `DG` | A DG incomer carries an `AMF RELAY` and an `MCB FOR DG SENSING` and has no `VMR`. Merged with the mains incomer, **every** incomer inherited the DG's AMF relay, plus SLD-2's ammeter and voltmeter. |
| `P+S` | A plug-and-socket feeder carries a `SOCKET` and a `PLUG`; a bare feeder (office lighting) carries a `POWER TERMINAL`. Merged, every lighting circuit was issued a socket. |

The DG marker lives **only** in the block's subtitle (column C: `DG RATING UP TO
1000KVA`), so the walker must capture column C on a block header or the split
never fires.

## Two more that only a generated sheet reveals

- **A capacitor stage's rating comes from the family table, not the 1.8x rule.**
  They disagree, and the table wins: the rule puts a 50 kVAr stage on a 125A
  MCCB, but a `plain-440` bank builds it as TWO 25 kVAr sub-blocks on **63A
  MCBs**. The rule is the fallback for a stage size never built before.
- **A CT is stocked in standard primaries.** A 630A feeder is metered by a
  **600/5A** CT; `630/5A` is not a part you can buy. `ct_primary()` snaps it.

## Data landmines

These will silently corrupt anything keyed on exact strings:

- **Two dash codepoints.** ALLREF's MCC tab uses **U+2010** in
  `LED INDICATION ‐ ON`; everywhere else is ASCII `-`. `norm_text` folds them.
- **Misspellings that are house vocabulary**, not errors to fix:
  `MOTOR MECHNISM - MCH`, `AUXILARY CONTACT`, `SPREDER LINK`, `THERMOSTATE`,
  `COMISSIONING`, `POWRE WIRE`, `125A FP MCCN`. `costinglib.ITEM_ALIASES` folds
  them to one key so the library does not grow a duplicate row per typo — but
  the canonical string lives in the kit master, where the team owns it.
- **Double spaces**: `POWER  WIRE`, `WITH O/L, S/C  PROTECTION`.
- **Column A sequence numbers are not identity.** They repeat, run out of order,
  and contain deletion gaps. Use row order.
- **A block can repeat an item.** An ACB carries `POWER WIRE` twice (2.5 SQMM and
  16 SQMM); BOQ-1's ATS carries `CONTROL MCB` twice (SP ×3 and FP ×1). A kit slot
  is therefore `(item, occurrence)` — keyed on the item alone, the second one is
  silently swallowed and the BOM comes out short.
- **Zero is a real quantity**, not a missing one (SLD-3's `SPREADER LINK` qty 0).
- **The GENERAL block ends with a total in column J/K, not B.** Miss that and
  every scratch row the estimators leave below the total — a stray MCCB, a
  rejected alternate — gets hoovered into the kit.
