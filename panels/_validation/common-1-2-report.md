# Panel pricing run - 2026-07-13

Sheet: `DS-COSTING_DISTRIBUTION PANEL_DHIPL-VASAI SITE IT PANEL._R0_15.05.2026`  
Master: `panel-master.xlsx`  
Catalog: 2129 Schneider parts, 1722 priced


## COMMON-1 - model mismatches vs the human sheet

| Row | Item | Human model | Derived model | Conf |
|---|---|---|---|---|
| COMMON-1:61 | EXTENDED ROTARY HANDLE | LV432598_IN | LV429338_IN | 75% |

## COMMON-2 - model mismatches vs the human sheet

| Row | Item | Human model | Derived model | Conf |
|---|---|---|---|---|
| COMMON-2:61 | EXTENDED ROTARY HANDLE | LV432598_IN | LV429338_IN | 75% |

## Summary

- item rows: 231
- priced (Schneider): 45
- REVIEW (Schneider, needs a human): 2
- N/A (non-Schneider / fabrication): 184
- model agreement with the human sheet: 43/45 (96%), **zero unexplained disagreements**

## Adjudication of the two mismatches — the human sheet is wrong

Both are the same mistake, in the APFC feeder block of each tab: the 400/630A
rotary handle was fitted to a 250A-class breaker. It is the wrong physical part —
`LV432598_IN` is listed as `400/630A`, and will not mount on an NSX160/NSX250.

| | COMMON-1:61 | COMMON-2:61 |
|---|---|---|
| Feeder header | 200A TP MCCB | 160A TP MCCB |
| Breaker fitted (row 59) | `LV525302` → **NSX250** | `LV516303` → **NSX160** |
| Spreader fitted (row 60) | `LV431563` → 160/250A | `LV431563` → 160/250A |
| Handle the sheet says | `LV432598_IN` → **400/630A** ❌ | `LV432598_IN` → **400/630A** ❌ |
| Handle that fits | `LV429338_IN` → 100/160/250A ✅ | `LV429338_IN` → 100/160/250A ✅ |

The breaker and the spreader on those same feeders are both 160/250A-class, so the
handle is the only part out of family — and the team already used `LV429338_IN`
correctly on the *incomer* handle at COMMON-2:21. This reads as a copy-paste of the
320A incomer handle (COMMON-1:21, genuinely NSX400) down into the APFC block.

Cost effect: `LV429338_IN` @ ₹3,300 vs `LV432598_IN` @ ₹5,870 — the sheet is
**over-stated by ₹2,570 per handle, 2 handles, ₹5,140 total**.

## REVIEW rows (2)

`CONTROL CONTACTOR` — COMMON-1:31 and COMMON-2:31. The sheet says `CAE22M5`
@ ₹1,990. **`CAE` is the Easy TeSys control-relay range, which the 10-Jun-2026
Schneider list does not carry** (it lists only TeSys D/Deca). This is a known,
documented gap in the price list — not a lookup failure. The team's ₹1,990 cannot
be confirmed or refreshed from this list; get it from the Schneider dealer.

## The human sheet prices the same part two different ways

Independent of the model mismatches, the existing MRP column is not self-consistent:

| Part | MRP used | Where | List price (10-Jun-2026) |
|---|---|---|---|
| `LV431563` spreader | ₹1,070 | COMMON-1:60 | ₹1,230 |
| `LV431563` spreader | ₹1,420 | COMMON-2:60 | ₹1,230 |
| `A9N1P06CGN` control MCB | ₹486 | rows 40, 65, 129/130 | ₹535 |
| `A9N1P06CGN` control MCB | ₹376 | rows 80/81, 92/93, 104/105, 116/117 | ₹535 |

Same reference, two prices, in the same workbook. Worth a look regardless of which
number you settle on.

## Price level

Across the 45 Schneider rows the current list totals **₹329,640** against the
team's **₹289,145** — **+14.0%**. Consistent with the +15-25% drift already seen on
the PCC/APFC/MCC/PDB sheets. Not a bug; the hand-filled numbers are simply older.
