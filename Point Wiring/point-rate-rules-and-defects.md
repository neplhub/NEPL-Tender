# The point-wiring calculation: the rules, read off the sheet

**Verdict: the calculation can be recreated.** Re-deriving the team's rows from the rules
below reproduced **67 of 83 computed cells exactly**. Every cell that differed traced to a
defect in the workbook, not to a missing rule.

Sources: `SOP for point wiring.xlsx`, `Calculation sheet for point wiring_rev01.xlsx`,
`Calculation sheet for point wiring - BOQ.xlsx` (the newer revision), and the price book
`pricing/point-wiring-master.xlsx`.

**Where the SOP and the sheet disagree, the sheet is the authority** (user, 2026-07-30) — and
in every case the sheet's own internal structure settles the rule without needing the SOP.

---

## 1. The decisive evidence: the sheet's own header vocabulary

The sheet uses two different words, and it uses them **systematically**:

| header | columns | meaning | arithmetic |
|---|---|---|---|
| `Purchase disc.` / `Sell disc.` | J, L (wire) · AP, AR (switches) | a discount **off MRP** | `MRP − MRP×d` |
| `Sell margin` | R (pipe) · W (accessories) | a margin **onto the purchase rate** | `purchase + purchase×m` |

That is the whole commercial model, and it is why **two models coexist in every row and must
never be merged**: MRP-published goods (wire, Legrand switchgear) are sold at *MRP less a
discount*; vendor-quoted goods (conduit, fittings) are sold at *cost plus a margin*.

It also settles the single biggest defect below: column X is headed `Sell margin`, so it must
**add**, exactly as its twin column S does in the pipe block.

## 2. The calculation

| step | columns | rule |
|---|---|---|
| 1-2 | C,E,G → D,F,H → I | three conductors (phase + neutral + earth), each `rate/m × length`; `I = D+F+H` |
| 2.5 | K, M | `K = I − I×purch_disc` · `M = I − I×sell_disc` |
| 3 | N → O → Q → S | `O = pipe_rate × length` · `Q = O − O×disc` · `S = Q + Q×margin` |
| 4 | T → V → X | `T = Σ(accessory × qty)` · `V = T − T×disc` · `X = V + V×margin` |
| 5 | Y | lumpsum sundries — ₹15 on every row |
| 6 | Z, AA | `Z = V+Q+K` · `AA = Y+X+S+M` |
| 7 | AE..AN → AO → AQ, AS | `AO = SUM(AE:AN)` · `AQ = AO − AO×disc` · `AS = AO − AO×disc` |
| 8 | AD, AT, AU, AV | `AD = labour+AA` · `AT = AQ+V+Q+K` · `AU = X+S+M+Y+AS` · `AV = labour+AU` |

### Quantities — all derivable

| quantity | rule | evidence |
|---|---|---|
| point length | **upper bound of the stated range** | 25-30→30 · 12-16→16 · 10-12→12 |
| length, none stated | 2 × primary | L-6: 30×2 = 60 |
| main line | 1 m (priced per metre) | L-1&2 |
| 4-way junction box | 1 per point | every point row |
| saddle | `length − 1` | 30→29 · 16→15 · 12→11 · 60→59 (exact, 4/4) |
| bend | `floor(length / 5)` | 16→3 and 12→2 are both floors |
| coupler | `ceil(length / 3)` | 16→6 is the only non-integer case |
| main line accessories | 1 saddle only | L-1&2 |

### Inputs that are judgment, not derivation

Supplied per job, never derived: **discounts and margins** (wire 58/45, switches 60/40 or
60/45, pipe 0 or 56, pipe margin 35 or 40, accessory 0 or 15), **labour** (column AC:
1500 · 1380 · 850 · 2850 · 250 · 700 · 45 — no stated basis), and **which wire family/size
the house substitutes** when the BOQ names a cable.

---

## 3. Defects found in the workbooks

### D1 — `Sell margin` is subtracted instead of added (both revisions)

Column X should be `V + V×W`. It is written four different ways:

| line | as written | result | should be |
|---|---|---|---|
| L-3 | `=V20+(V20*W20)` | 2,484 | ✓ |
| L-4 | `=T21−(T21*W21)` | **650** | 1,350 |
| L-5 | `=T22−(T22*W22)` | **468** | 972 |
| L-6 | `=T23−(T23*W23)` | **4,000** | 3,128 |
| L-1&2 | `=T31+(T31*W31)` | 54 | ✓ value only (disc is 0) |

L-4 and L-5 **sell the fittings below cost** — bought at ₹1,000, sold at ₹650; bought at ₹720,
sold at ₹468. A 35% loss where a 35% profit was intended. It cascades into AA, AD, AU and AV.

### D2 — `AO` (Total MRP) silently drops components — the worst one

`rev01` had `AO = SUM(AE20:AN20)`. The newer BOQ replaced it with a hand-typed three-term sum,
`=AE+AI+AG`, copied down onto point types that fill *different* columns:

| row | what it fills | what AO adds | dropped |
|---|---|---|---|
| Fan point | 3M box, **3M plate (AH)**, 6A switch, **regulator (AM)** | AE+AI+**AG (empty)** | plate ₹272 + regulator ₹1,340 |
| Bell point | 1M box, 1M plate, **bell push (AN)** | AE+**AI (empty)**+AG | bell push ₹326 |
| Exhaust fan point | *nothing filled* | — | whole switch kit |
| A.C. point | *nothing filled* | — | whole switch kit |

The fan point loses **₹1,612 of MRP** — about 83% of its switch cost — with no error shown.
`AO = SUM(AE:AN)` fixes all four.

### D3 — the main line drops the lumpsum

`AA = X+S+M`, missing `Y` (=15) which is filled and which STEP-5 calls for. ₹15/m short.

### D4 — L-5 has no supply+labour total

`AD22` is empty; every other row carries `AD = AC+AA`. `AC22` = 850 is filled.

### D5 — L-6 bends double-counted

`=(J6*1)+(J3*59)+(J4*20)+(J7*20)` — the coupler count pasted onto bends. The rule
(`floor(60/5)`) gives **12**, not 20. Worth ₹320 at their rate.

### ~~D6~~ — not a defect: the extra point types carry a fixed house kit

Fan / bell / exhaust price **30 m of wire and 30 m of pipe** (`=C25*30`, `=N25*30`) but carry
`1 JB / 9 saddles / 5 bends / 3 couplers` — which fits no length under the rule. The A.C. point
uses the full 30 m set (29/6/10).

Reading the sheet: these four are house standard items marked *"not in boq"*, so their fitting
list is a **fixed recipe, not a length derivation**. Kept exactly as typed. The length rule
applies only to BOQ lines that state a length.

### D7 — the live calculation is priced off the placeholder vendor

`T` references the **AKG** block (`I3..I6`), where every fitting is a flat ₹40. The BEC /
Precision block beside it (`C3..C9`) holds the real prices — bend 68, 4-way JB 67, coupler 25 —
and is **never referenced by any formula**.

### D8 — an unexplained constant

`AA25 = Y+X+S+M+100` — a hardcoded ₹100 on the fan point only. No basis stated.

---

## 4. What changes when it is priced off the price book

| input | sheet | price book | note |
|---|---|---|---|
| 25 mm saddle | 40.00 | **10.00** | |
| 25 mm bend | 40.00 | **15.00** | |
| 25 mm 4-way JB | 40.00 | **40.75** | |
| coupler | 40.00 | **8.00** | |
| 25 mm conduit | 106.00 (MS) | — | metal conduit: **no price list exists**; PVC LMS is 32.75 |

The flat ₹40 placeholder inflates every fitting total: L-3's `T` of ₹1,840 becomes **₹621** at
real rates. This is the single largest number movement in the whole calculation.

Two cautions carried from the price book: the three suppliers print **three different kinds of
price** (Havells ex-GST list, Legrand GST-inclusive MRP, Precision basis unstated) and must not
be discounted with one rule; and the "FRLSH HAVELLS WIRE" block is **not all FR-LSH** — only
2.5 sq.mm is, while 1.0, 1.5 and 4.0 come off the plain FR table.
