# Test 1 — our sheet vs `Point Wiring Test 1_REV_02.xlsx` [Sheet2]

Compared by BOQ line number, never by row position. Their rows 22-30, ours 7-15.

## Matches — the structure is the same sheet

| checked | result |
|---|---|
| Lines read | same 7 priceable lines, same order |
| Sundries lumpsum | 10 a point, 5 a mains run — identical |
| Conduit | 25 mm MMS, MRP 37.50 — identical (their band label still reads "25 MM LMS", their data reads MMS) |
| Fittings, E.1.1 | 1 JB + 6 saddle + 1 bend + 2 coupler — identical |
| Fittings, E.1.3 | 1 JB + 17 saddle + 3 bend + 6 coupler — identical |
| Fittings, E.1.4 | 1 JB + 9 saddle + 2 bend + 3 coupler — identical |
| Fittings, mains | 1 saddle each — identical |
| Wire conductors | 3 on every light point; mains priced per metre — identical |
| Mains earth size | E.2.1 at 1.5, E.2.2 at 2.5 — identical |
| Switch kit, E.1.1 | 1/2m metalbox 170 + 1m plate 248 + 6A switch 160, total MRP 578 — identical |
| Wire purchase discount | 58% — identical |
| Switch purchase discount | 60% — identical |
| Labour, light points | 250 / 200 / 250 / 200 — identical |

## Differences

### 1. Commercial terms — this drives every total

| term | ours | theirs |
|---|---|---|
| pipe purchase discount | 0% | **50%** |
| accessories purchase discount | 0% | **50%** |
| switch sell | purchase **+35%** | MRP **−40%** |
| wire / pipe / accessory sell | purchase **+35%** | purchase or MRP **−35%** |

The margin-vs-discount difference is our standing rule (MARGIN ALWAYS, user 2026-07-30) —
their own sheet is not internally consistent about it either: wire sell is taken off the
**purchase** rate on the light points (`=K22-(K22*L22)`) and off the **MRP** on the mains
(`=I28-(I28*L28)`), and the accessory sell switches base the same way between row 22 and
row 28. On the light points their model sells the wire leg *below* what it was bought at.

The two purchase discounts are simply an input I did not have: I offered 0% for pipe and
accessories from past sheets and that was approved, but this sheet says 50% on both.

### 2. Wire rates — a different Havells list

Their block is headed "FR PVC HAVELLS WIRE 18TH MAY"; our book holds the 08-01-2026 list.

| sq.mm | ours | theirs | diff |
|---|---|---|---|
| 1.0 | 31.61 | 34.39 | +8.8% |
| 1.5 | 48.06 | 50.14 | +4.3% |
| 2.5 | 76.08 | 79.89 | +5.0% |
| 4.0 | 117.25 | 123.22 | +5.1% |
| 6.0 | 175.97 | 184.78 | +5.0% |

Not a logic difference — a newer price list we have not ingested. Also worth noting their
one wire block serves both the light points and the mains, while the mains BOQ line asks
for FRLS; ours prices the mains from the FRLS rows and the light points from FR.

### 3. Four line-level differences

| line | ours | theirs | reading |
|---|---|---|---|
| E.1.2 | pipe × **4 m** | pipe × **7.5 m** (`=N23*7.5`) | the BOQ says 4 m; 7.5 is the primary's length |
| E.1.2 | 1 four-way JB | **no JB** | their own E.1.4, also a secondary, does carry one |
| E.1.3 | **no switch** | **10A MCB, 449** in the switch block | the BOQ line says "Excluding MCB" |
| E.2.2 (6.0) | neutral at **6.0** | neutral at **4.0** (`=Q6`) | the line reads "2 Wire x 6.0 sqmm" |

### 4. Labour on the mains

They carry 45 / 55 / 65 on E.2.1 / E.2.2 / E.2.2. Ours is blank — those three were not in
the figures given, so the cells wait for them and the totals stay blank rather than reading
as free.

## Totals, side by side (sell without switches)

| line | ours | theirs |
|---|---|---|
| E.1.1 | 981.97 | 449.55 |
| E.1.2 | 533.89 | 317.82 |
| E.1.3 | 2,332.59 | 1,062.47 |
| E.1.4 | 1,325.64 | 600.80 |
| E.2.1 | 182.65 | 172.32 |
| E.2.2 | 245.23 | 247.99 |
| E.2.2 | 311.82 | 288.00 |

The light points sit ~2× apart almost entirely on §1; the three mains lines are within a
few percent because there the two models happen to land close.
