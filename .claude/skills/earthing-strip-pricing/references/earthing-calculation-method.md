# How an earthing strip is priced, and why

The reasoning behind `earthlib.py`. Read this before changing a rule.

## The source of the rules

Not invented. `cables/Input Files/Earthing Strip Calculation Method.xlsx` is the
team's own rulebook — one sheet, four rows, one formula. Column G, verbatim:

> `= (Width X Thickness X Density Factor X Rate of Material (Rs/KG))/1000`

and a lone note in J2, which is the whole reason this skill exists:

> `Rate of Material (Rs/Kg) is variable`

| Description | UOM | Material | Density Factor | Rs/Kg | Final Rate (Rs/Mtr) |
|---|---|---|---|---|---|
| `50 X 6mm Cu. Earthing Strip` | Mtr | Copper | 9 | 1400 | 3780 |
| `25 X 3mm HDGI Earthing Strip` | Mtr | Hot Dip GI | 8 | 85 | 51 |
| `40 X 6mm Cu. Earthing Strip` | Mtr | Copper | 9 | 1400 | 3024 |
| `125 X 8mm GI Earthing Strip` | Mtr | GI | 8 | 85 | 680 |

Those four are Gate 2, re-derived from their **descriptions alone**.

## The two bases

The middle of the formula, `Width × Thickness × Density ÷ 1000`, is **the weight
of one metre**. Everything follows from that.

```
Mtr basis:   50 × 6 × 9 ÷ 1000 = 2.7 Kg/Mtr  ×  Rs 1400/Kg  =  Rs 3,780 /Mtr
Kg  basis:   no formula at all.  Rs 85/Kg × 450 Kg = Rs 38,250
```

The kilo basis is not a shortcut or an approximation — it is the *absence* of a
calculation. The rate per kilo is already the answer (user, 2026-07-30). Running
the formula and then dividing back out would introduce rounding for nothing.

**Divide by 1000 last.** The team's Excel formula is `=(50*6*9*1400)/1000`, and
that order matters: computing `kg_per_metre() * rate` instead yields
`3780.0000000000005`, because 2.7 has no exact binary form. Identical maths, a
visibly different number in the cell.

## The density factors are the team's, rounded

Copper is 8.96 g/cm³ and steel 7.85. The team uses **9** and **8**, and every
number they have ever quoted is built on those. They are recorded and used as
printed. Correcting them would silently move every rate by 0.4% and 1.9% and
make our answers disagree with their own sheet.

## Two materials, and Hot Dip GI

Copper and GI (user, 2026-07-30). **Hot Dip GI is an alias of GI**, not a third
material — same density factor, same rate per kilo, exactly as the team's sheet
prices it. But the output prints *Hot Dip GI* as the line wrote it and the
reason says `stated as Hot Dip GI, priced as GI`, so nothing looks quietly
changed.

Adding a third material later is one row in `materials` plus one in `rates`.
Nothing in the engine assumes there are exactly two.

## The material is never guessed

`50 X 6mm Earthing Strip` with no material word is **REVIEW**. Copper is
Rs 1,400/kg and GI is Rs 85/kg — about sixteen times apart. There is no safe
default and no "usually it's…". This is the single rule most worth keeping.

## The classifier, and why it is the whole safety story

The team's BOQ carries lines that have two numbers and the word "earthing" and
are **not strips**. Each rule in `_NOT_STRIP_RULES` was written against a real
line found by reading the workbook.

### The positive gate

A line must **call itself a strip, a flat or a bus**. Having dimensions near the
word "earthing" is not enough. That single rule is what refuses:

> `300 x 100mm Size for TUM Earthing (As per Doc No. DE-MSI1-FAB-B-001-E-127)`
> — `Meter`, qty **270**

which is a **ladder cable tray**. Two dimensions, the word Earthing, sold by the
metre, sitting in the Cable Tray section. At copper rates that line alone would
have been quoted at roughly Rs 65 lakh.

### A section settles exactly two things

Whether the block is a **tray**, or **lightning protection**. Those are container
facts a heading legitimately carries. Everything else must come from the line.

This was learned the hard way. The first version consulted the section for every
rule, and the Earthing section of this BOQ opens with a three-paragraph scope
note mentioning *excavation*, *welding* and *"jumper connections for cable tray
earthing"*. Carried down, it refused every real strip beneath it and hid all
three EBS rows. Hence:

### A heading is short

`MAX_HEADING_LEN = 120`. A scope paragraph mentions everything, and therefore
settles nothing. `walk()` declines to carry long text down as context, and
`classify_earthing_item()` re-checks the length on the library side — the same
guard in both places, because either one alone would be a silent failure.

### Dimensions without earthing wording are N/A, not REVIEW

A tray run at `900 x 50mm Size` or an exit light at `2 x 36 W` is simply another
item that happens to carry a size. Flagging those produced nine false REVIEWs
that buried the three real ones. Only a line that *does* mention earthing and
still has no strip noun is worth a human's eye.

## What is refused, and what it really is

| Refused as | Real lines it catches |
|---|---|
| `CABLE_TRAY` | `300 x 100mm Size for TUM Earthing` (270 m of ladder tray) |
| `LIGHTNING` | `CU Flat 25x4 mm …VDE0185/305(IS-IEC 62305)` ×3, `Base for air copper rod …IEC 62561-1` |
| `FLEX_WIRE` | `1C x {2.5…185}Sq.mm Cu flexible wire (Green) with lugs for Equipment earthing` |
| `ELECTRODE` | `copper bonded maintenance free earth electrode of size 32mm Dia`, `copper plate earth electrode of size 600x600x3.15mm` |
| `CHAMBER` | brick masonry chambers, Bentonite, excavation |
| `JOB_WORK` | `Exothermic welding Straight and cross connection` |
| `ACCESSORY` | `Earthing Junction Box (EJB)`, `CROCODILE CLAMP FOR EARTHING`, `Test link`, conductor holders |
| `PROTECTION_DEVICE` | `EARTH FAULT RELAY`, `EARTH LEAKAGE RELAY WITH CBCT` |
| `STRIP_ASSEMBLY` | `Earth Busbar System (EBS), 50X 6 mm Coper, Length : 600mm with CRCA Box` |
| `STRIP_MULTI_RUN` | `EARTHING - AL - 1 X 50 X 10 MM - AL`, `Earthing Bus: 50mm x 6mm x 1 run` |

## Wording quirks the parser survives

`X` and `x`; a space inside the pair (`50X 6 mm`); `mm` on both numbers
(`50mm x 6mm`) or only the last (`50 X 6mm`); embedded newlines before
`(As per Doc No. …)`; trailing spaces on descriptions and section headings; the
typo **`Coper`**; `Cu.` and `G.I.` with stops; `CU Flat` as one token; and
quantities written `U/R` rather than a number.

A cable spec (`1C x 70Sq.mm`, `3.5C X 300`) deliberately does **not** parse as a
dimension chain — the `C` breaks the run before the separator.

## What the answer does and does not include

**Material only.** The BOQ lines read *"Supply and laying of following size
Copper Flats"* and their scope covers excavation, welding, zinc-rich paint,
supports, chambers and testing. None of that is in this figure, and every line
says so, so Rs 3,780/m can never be picked up and quoted as the finished job.

Ex-GST, freight extra — the same standing rule as every other category.

## No discount is stored, ever

The rate per kilo *is* the negotiated metal rate; there is no list price to
discount. Same standing instruction as the termination book (2026-07-27): trade
terms move per job, and a stored one quotes a wrong net at full confidence.

## Tested and REFUTED — do not re-add

- **"Infer the material from the section."** The Earthing section holds copper
  flats, GI strips and copper electrodes together. It settles nothing.
- **"The larger number is the width, so read it positionally."** The formula
  multiplies them; the order cannot change the rate. Normalising is for display,
  and pretending it is load-bearing invents a precision that is not there.
- **"Use the section context for every rule."** See above — it refused every real
  strip in the section and hid the EBS rows. Container facts only.
- **"Treat a dimensioned line near 'earthing' as a probable strip."** That is
  exactly the ladder-tray line, and exactly the mistake that must not happen.
- **"Price the EBS as 0.6 m of 50x6 copper."** It comes with a CRCA box. The
  strip sum is a floor, not the price.

## Open with the team

- **The EBS assemblies** — 200 + 5 pieces, 50×6 copper, 600 mm, in a CRCA box.
  Do they want the copper portion costed separately, or is the whole thing a
  vendor quote?
- **Two gaps in the tender category master** (that sheet is theirs, untouched):
  `copper flat` does not match `50x6 mm Copper earth flat` because the word
  *earth* sits between the two; `CU Flat` is not a keyword at all; and
  `exothermic` is listed twice at the same priority pointing at both
  `Earthing Strip` and `Job Work`, so those rows always come out flagged.
- **The rates carry no printed date.** Rs 1,400 and Rs 85 are dated from the
  file's last-saved date, 2026-07-27, and the note says the date was inferred.
