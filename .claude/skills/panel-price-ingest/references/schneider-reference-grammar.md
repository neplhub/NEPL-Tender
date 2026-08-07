# Schneider reference grammar

Why this file exists: a naive string search for the models a panel BOM names will
tell you they are "not in the price list". Usually they are — the reference is
**composed**, and the list prints only the base variant.

## EasyPact NW — ACBs (pages 60-65)

```
ENW   2      12      N          4       NW          6S
      ^      ^       ^          ^       ^           ^
      frame  rating  breaking   poles   operation   trip unit
```

| Field | Values |
|---|---|
| frame | `1` = 630-1600A (C series), `2` = 800-4000A (N series) |
| rating | 2-digit code on the **standard series**, not amps/100: `12` is **1250A**, not 1200. `06`=630 `08`=800 `10`=1000 `12`=1250 `16`=1600 `20`=2000 `25`=2500 `32`=3200 `40`=4000 |
| breaking | `N` or `C` **only in this list**. The reference workbook's `H` variants are *not in the document at all*. |
| poles | `3` or `4` |
| operation | `MW` draw-out manual · `NW` draw-out electrical · `MF` fixed manual · `NF` fixed electrical. `EW`/`EF` are printed as aliases of `NW`/`NF`. "EDO TYPE" in a BOM means **NW**. |
| trip unit | `6S` `6A` `6E` (TS6 series) · `2S` `2A` `2E` (TS2) · `0D` switch-disconnector |

### The adders — this is the crux

The tables print **only the `…6S` and `…2S` base variants**. Every other trip unit
is published as arithmetic, in prose next to the table:

| From | To | Change | Page |
|---|---|---|---|
| 6S | 6A (LCD + current metering) | **+ ₹13,930** | 60 |
| 6S | 6E (+ voltage metering, 10-trip history) | **+ ₹32,120** | 60 |
| 6S | 0D (switch disconnector, no trip unit) | **− ₹27,290** | 60 |
| 2S | 2A | + ₹6,440 | 61 |
| 2S | 2E | + ₹20,090 | 61 |

A real BOM asks for a metering trip unit, so **every ACB price is a base price
plus an adder**. `ENW212N4NW6A` = `ENW212N4NW6S` (₹739,570) + ₹13,930 = **₹753,500**.
These rules live in the master's `adders` sheet.

## Acti 9 — MCBs (pages 94-95)

```
A9N   1P     06      C       GN
      ^      ^       ^       ^
      poles  amps    curve   range
```

The range suffix is **not decoration — it is the breaking capacity**, and the two
ranges are priced differently:

| Suffix | Page | Standard | Breaking | Example |
|---|---|---|---|---|
| `GN` | 94 | IEC 60898 (xC60) | **Icn 10 kA** | `A9N1P06CGN` = ₹535 |
| `IN` | 95 | IEC 60947-2 | **Icu 15 kA** (≤40A) | `A9N1P06CIN` = ₹601 |

So a BOM that writes a bare `A9N1P06C` is **ambiguous on the string alone**. It is
resolved by the stated kA: "6A, SP, **10 kA**, C CURVE" → the GN range.
(The reference workbook writes the bare form in 15 rows and the full `…GN` form
elsewhere for the same part at the same price — the bare form is a shorthand.)

## ComPact NSX — MCCBs (page 38)

```
C   25     H          4     6    A250
    ^      ^          ^          ^
    frame  breaking   poles     rating
```
`F`=36kA · `N`=50kA · `H`=70kA · `S`=100kA.

**Every price in this range is printed "On Request."** The parts are real and the
references resolve, but this list does not price them.

## EasyPact CVS — MCCBs (pages 17-22)

Not decodable from the reference; the spec comes from the table geometry. The
trap:

| Page | Table identity | Refs | 250A/4P/36kA |
|---|---|---|---|
| 17 | "Fixed Thermal Fixed Magnetic" | `…FT` | `LV525343FT` = **₹45,240** |
| 18 | "Overload Setting (Ir) 0.7-1 × In" | bare | `LV525343` = **₹53,380** |
| 21 | "built-in LSIG Electronic trip unit ETS 6" | bare | `LV540630` (electronic) |

Same rating, same poles, same kA, same "TM" — **the only difference is whether the
overload is adjustable.** LT panels specify the adjustable variant so the breaker
can be coordinated, which is what the reference workbook's humans picked every
time. The engine defaults to `ADJ` and says so in the remark.

## Accessories — selected by the PARENT breaker's frame

The accessory tables split their reference columns by the frame range they fit,
and print that range as the column header:

| Accessory | Upto 100A | 160/250A | 400/630A |
|---|---|---|---|
| Extended rotary handle | — | `LV429338_IN` ₹3,300 | `LV432598_IN` ₹5,870 |
| Spreader, 4P | `LV431564_IN` ₹1,270 | `LV431564` ₹1,630 | `32493` ₹4,130 |
| Spreader, 3P | `LV431563_IN` ₹940 | `LV431563` ₹1,230 | `32492` ₹3,300 |
| Phase barrier | — | — | `LV432570` ₹1,550 |

Note `LV431564_IN` and `LV431564` are **different parts at different prices**. The
`_IN` suffix is meaningful; folding it away merges two products.

Voltage releases exist in two ranges — pick by the parent device:
- **ACB** (`EasyPact NW Accessories`, p64): UV release 415V = `33673` ₹14,430
- **MCCB** (`Accessories for EasyPact CVS`, p23): UV release 380-415V = `LV429408` ₹5,880
