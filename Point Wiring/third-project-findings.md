# Third project: `Point Wiring & Telecommunication_DETAILS.xlsx`

Analysed 2026-07-30, before Phase 2. **Verdict: Phase 1 does NOT yet cover this sheet** —
the engine classifies **3 of 18** priceable lines. It is a materially different shape, and it
turned up 12 findings.

## The good news: the module rule holds on a third project

Different brands, different prices, different layout — and the plate is still sized by the
module total. Six independent confirmations, all from column K's own formulas:

| line | devices | modules | plate taken |
|---|---|---|---|
| 8.2.1.1 | 1 switch | 1 | 1M (`AG26`) |
| 8.2.1.2 | 2 switches | 2 | 2M (`AG27`) |
| 8.2.1.5 | 1 socket | 2 | 2M (`AG27`) |
| 8.2.1.7 | switch + socket | 3 | 3M (`AG28`) |
| 8.2.1.12 | socket + 2 switches | 4 | 4M (`AG29`) |
| 8.2.1.10 | 2 switches + 2 sockets | 6 | 6M (`AG30`) |

Also confirmed: **3 conductors of one size** (`3 nos. x 1 core x 2.5sqmm`, and `L9 = K9*3`);
**wire per metre off the coil** (`=11118/200`); **discount off MRP** for wire and switchgear;
**margin added onto purchase** for vendor-quoted goods (`=N68+(N68*50%)`,
`=L83+(L83*0.35)`); labour kept separate.

## New: a DUMMY plate fills the gap to the next size

`8.2.1.8`: `=AC25+AC24+AC24+AC28+AG30` — switch (1M) + socket (2M) + socket (2M) = **5
modules**, then a **DUMMY / blanking plate (1M)** to reach **6M**, and a 6M plate.

I only snap up to the next size. The team **fills the gap with a dummy** and charges for it
(₹52). Not universal, though: `8.2.1.18` is 5 modules and snaps to 6M with **no** dummy — so
this is a judgment call to expose, not a rule to hardcode.

## New: the accessory rule is different AGAIN — it is a per-project input

Header `U7`: *"MRP : 1 BAND, 1 JUNCTION , 10 SADDLE"*, formula
`=SUM(23.75+33.5+(9.75*25))` on a 25 m run:

| project | junction | saddle | bend | coupler |
|---|---|---|---|---|
| earlier BOQ | 1 | `len − 1` | `len / 5` | `len / 3` |
| Vadodara | 1 | `len − 1` | `len / 5` | `len / 5` |
| **this one** | 1 | **`len`** (25 for 25 m) | **1 flat** | **none at all** |

Three projects, three rules. **It must become a per-project input with a stated default**, not
a constant in the code.

## New brands and price sources

| make | what | note |
|---|---|---|
| **RR KABEL** | wire, `=11118/200` | new brand, and a **200 m coil** — our book has Havells only, at 90/180/1000 m |
| **ALZY** | modular 25A DP MCB ₹754, 16A/25A socket ₹242 (`6811 26`) | not in our book at all |
| **PRECISION GI conduit** | `PGIC 20` ₹231, `PGIC 25` ₹280 | **contradicts our "no metal conduit price list"** — a Precision GI list exists |
| **HYBEC**, **Wipro North West** | light fittings | out of scope for point wiring |
| **Legrand DLP trunking** | `0104 52` ₹2,424 | new item class |

## The Legrand prices here are an OLDER vintage

| item | this sheet | our book |
|---|---|---|
| 6A switch | 146 | 160 |
| 6A socket | 228 | 278 |
| fan regulator | 1,084 | 1,340 |
| 1M / 2M / 3M plate | 198 / 206 / 220 | 248 / 258 / 272 |
| back boxes 1-2M / 3M / 4M / 6M / 8M | 144 / 144 / 190 / 302 / 352 | 170 / 170 / 226 / 358 / 416 |

So three Legrand vintages are now in play (this one, Vadodara's April 2025, our April 2026).
**The job must state which list it is quoted on.**

## Eight more things to handle

1. **"6/16 A single pole modular switch" → they buy the 16A switch** (`AC25`, ₹330), not the 6A.
2. **Back box and plate discount differently inside one brand** — box 43% purchase / 20% sell,
   plate 65% / 35%. Our profile has one Legrand rate.
3. **"Switch Board" in a description is NOT a switchboard point.** *"From LDB to Switch Board"*
   and *"From Switch Board to First Light Fitting"* are a run's endpoints — my pattern fires on
   the words and mis-priced both lines **×2**. Live bug.
4. **Bare device lines**: *"1 No. 6/16 A … switch with press fit type front plate"* — a board
   with no run at all, and no "point" wording. 18 such lines; none classify today.
5. **Standalone material lines**: wire by the metre (8.3), GI conduit by the metre (8.4), GI
   flexible (8.5), UPVC (8.6), PVC flexible (8.7), trunking (8.8), **GI back box by module**
   (8.2.3). All priced per unit, no point involved.
6. **A clean-room variant** (8.2.2) — SS 304 front plates, same device lists, no prices filled.
7. **`UR` in the quantity column** = unquantified, same as the earthing BOQ's `U/R`.
8. **"Avg Length 25 Mtr."** — my length parser wants "upto"/"length"/a range.

## What Phase 1 needs before it covers this sheet

- a **per-project accessory rule** (junction / saddle / bend / coupler), defaulted and stated
- **plain material lines** as a first-class kind (wire, conduit, box, trunking by the unit)
- **bare device-list lines** classified from their device list, not from "point" wording
- the **"Switch Board" endpoint** trap fixed
- the **dummy-fill** proposal on a short board
- **RR KABEL and ALZY** ingested, and the **Precision GI** list obtained
- the **Legrand vintage** made an explicit job input
