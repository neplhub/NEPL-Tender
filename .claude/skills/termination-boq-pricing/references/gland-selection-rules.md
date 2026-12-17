# How a gland is chosen, and why

The reasoning behind `glandlib.py`. Read this before changing a rule.

## The source of the rules

Not invented. `cables/Input Files/End Termination Kit/End Termination Kit
working - Calculation Sheet.xlsx` is the team's own rulebook:

> - "Glands are selected based on Cable's Outer Dia (OD)."
> - "1 nos of End Termination Kit = 1 Nos of Gland, 1 Nos of Shroud, (N) Nos of Cable Core"
> - "If the Cable is 25Sqmm X 3Core, there will be 1 Gland which fits the Cable,
>   shroud selected based on the Gland and 3 nos of Lug"
> - "The material of Lugs vary according to the material of cable."
> - "Each cable have 2 nos of End Termination Kit"
> - "If the cable is armoured, the gland can be chosen from DC, SC, WP or FP."
> - "If the Cable is unarmoured/Flexible, the Gland selected shall be PVC Gland
>   or Unarmoured Gland."

And the offer sheet's own remark column, against the two aluminium lines:
*"ok — cable gland has been selected based on Cable OD"*.

The last three lines of the rulebook are **not implemented here** — they belong
to the lug and kit steps. They are recorded so they are not lost.

## The four steps

### 1. What cable is it

`parse_cable_spec` pulls cores × size × conductor from the description. Both
word orders occur: `3.5C X 95 SQ.MM AL` on the BOQ, `95Sqmm X 3.5C Al.` on the
diameter sheet.

The **conductor is often unstated** — `3C X 2.5 SQ.MM CABLE GLAND DC FLP GLAND`
names no metal. It is left `None`, not guessed. Whether that matters is decided
later, in `resolve_od`.

### 2. What kind of gland

Matched on the description, first rule wins:

| Reads | Kind |
|---|---|
| `IIC` | flameproof IIC |
| `FLP`, `FP`, `FLAME PROOF` | flameproof IIA/IIB |
| `WP`, `WEATHER PROOF` | weatherproof |
| `DC`, `DOUBLE COMP` | double-compression medium duty |
| `SC`, `SINGLE COMP` | single-compression medium duty |

**Order is load-bearing.** Every line in this corpus reads `DC FLP GLAND` or
`DC WP GLAND`. `DC` there means double-compression, and the flameproof and
weatherproof series *already are* double-compression. If `DC` matched first the
whole job would be priced from the medium-duty range — a different product at
about a third of the price. `FLP`/`WP` outrank `DC`/`SC`.

**The gas group is an assumption and says so.** `FLP` alone does not state a
gas group. IIC is a different certification at ~5% more (`MCF 07` ₹1,759 vs
`MCF IIC 07` ₹1,794 at the same band). We default to IIA/IIB — what the team
picked on every line of this job — and put it in the basis.

**Armour changes the product, not just an attribute.** An unarmoured or
flexible cable has no armour for the clamp to grip, so it routes to the
unarmoured range. Neither book carries an unarmoured *flameproof* gland; that
combination is REVIEW, never a substitution.

### 3. Which diameter

Precedence, and **the OD reference master comes first** (user, 2026-07-27:
*"I always want you to use the details as per our outer diameter reference
master sheet"*):

1. **The master's `cable_od` table** → 100%
2. **The client's own note**, only where the master does not carry that cable → 90%
3. **Neither → REVIEW**, no gland, no rate. A diameter is never interpolated.

Where both have a diameter and they **disagree**, the master is used, the
client's figure is printed in the reason, and the row drops to 75%. Never
silently dropped.

Note this is the **opposite** of the client-first rule that governs panel
costing. There, the client names components we are obliged to quote. Here they
are quoting a physical measurement the team already holds authoritatively in a
controlled document, checked once and reused across every job — where a client's
free-text note is written per enquiry by someone with no stake in the gland.

On the U1-PP job the two sources **agree on every cable where both have a
value**, so the switch moved no price: 13 rows resolve from the master, 3 fall
back to the client's note (`4C × 4`, `6C × 1.5` twice — blank in the master),
and 1 has neither.

`Gland Hole - 63MM` is **not** a diameter. It is carried as a flag, drops the
row to 60%, and is named in the basis. (User decision, 2026-07-27.)

Conductor unstated: one matching diameter is used and the row says so; two that
disagree is REVIEW.

**The tolerance trap.** The reference workbook holds its `±` as a literal
U+FFFD replacement character — the glyph was lost when that file was saved.
`termlib.norm_text` maps U+FFFD to a double quote (added for the inch marks in
the gland tables), so `25.5 <U+FFFD> 2` would normalize to `25.5 " 2`. Tolerance
parsing runs on the **raw** cell, before normalization. Do not "tidy" it.

### 4. Which gland

Filter to **one brand's rows, in that brand's families for this kind**, whose
band contains the selection diameter. Then:

- **Tolerance**: select on nominal + tolerance (user, 2026-07-27). The
  plain-diameter gland becomes the **alternate**, so the cost of the tolerance
  is visible rather than silently spent.
- **Band join → lower band.** Bands abut (`12-16.5`, then `16.5-18.5`), so a
  diameter can sit in two. A band printed `37-41` means "fits up to 41".
- **Plain code beats its `A` variant.** `MCF 01` ₹529 over `MCF 01A` ₹561; the
  `A` row is the same band with a larger entry thread.
- **Thread is a rank, not a filter.** Prefer metric where a part offers a
  choice; otherwise take the one price printed and name its thread.

## Brand slices never cross

The master holds two gland makers. Their family names have nothing in common:

| Metal Craft | Braco |
|---|---|
| `FLAMEPROOF IIA/IIB IP66` | `DC NICKEL-PLATED BRASS, ARMOURED, FLAMEPROOF` |
| `WEATHERPROOF ARMOURED IP66` | `DC NICKEL-PLATED BRASS, ARMOURED, WEATHERPROOF` |
| `DC UNARMOURED WEATHERPROOF IP66` | `DC NICKEL-PLATED BRASS, UNARMOURED` |
| `FLAMEPROOF IIC IP66` | *(no IIC range)* |

`BRAND_FAMILIES` maps kind → family **per brand**, and `_candidates` filters on
brand **and** family. Matching on band alone would let a Braco gland answer a
Metal Craft question — and it would usually be cheaper, so it would look like a
win. A brand with no range for a kind says so and stops.

## The entry thread: ET by default, metric only when told

One gland code carries up to **three prices** — inch (ET), metric and NPT.
`MCF 07` is ₹1,708 / ₹1,759 / ₹1,831. They are three different orderable parts,
not a discount ladder: the thread is physically cut into the gland body.

**Which one is correct is a property of the tapped hole in the equipment the
cable enters.** Nothing in a cable description can tell you that. So it is read,
never inferred (user, 2026-07-27):

1. **What the row says** — `resolve_thread()` scans the row's whole text (make,
   remarks, cable details, description) for `METRIC` / `M40` / `NPT` / `BSP`.
   A stated metric *size* counts as a statement of the standard.
2. **What the job says** — the `--thread` flag, for a thread the client stated
   somewhere the sheet does not carry.
3. **ET** — the house default.

Every row prints the thread it was priced at *and why*: `ET 3/4" -- ET thread
(house default)` or `METRIC M40 -- METRIC thread (row says 'METRIC')`.

**Never read the thread out of our own columns.** `row_inputs()` excludes every
column this skill wrote. Our Reason cell contains the word "METRIC"; without the
exclusion a re-run reads that back as the client stating metric and confirms its
own previous answer forever. Verified on the written sheet: the raw row contains
"METRIC", the filtered row does not.

### Why U1-PP-Gland-Lot-1 is priced metric

All eight glands the team priced on that job match the **metric** column exactly
— none matches ET or NPT:

| code | they paid | ET | METRIC | NPT |
|---|---|---|---|---|
| MCF 07 | 1,759 | 1,708 | **1,759** | 1,831 |
| MCW 07 | 1,559 | 1,546 | **1,559** | — |
| MCF 01S | 464 | 452 | **464** | 479 |
| MCF 01 | 529 | 514 | **529** | 546 |
| MCF 02 | 669 | 651 | **669** | 697 |
| MCF 03 | 755 | 732 | **755** | 784 |
| MCW 011S | 3,675 | 3,502 | **3,675** | — |
| MCW 011 | 3,709 | 3,530 | **3,709** | — |

The reason is that **this client specified metric by email** — the email is not
in the job folder, so it is supplied as `--thread METRIC`. That is a fact about
this job, not a house rule; do not generalise it into one. The golden anchors
below carry metric rates for the same reason and say so when a run's thread
differs.

## Why the thread is a preference and not a filter

Only five of the eleven gland ranges print a metric price:

| Range | Threads priced |
|---|---|
| Flameproof IIA/IIB, IIC | ET, METRIC, NPT |
| Weatherproof armoured | ET, METRIC |
| DC / SC medium duty, long thread | **ET only** |
| DC medium duty NPT | **NPT only** |
| Flange type | **no thread** |
| IP68 PG | **PG only** |
| DC unarmoured weatherproof | 13 ET **and** 4 METRIC — varying row to row |

Filtering to any one standard would silently return "no gland found" for six
ranges of parts that are in the book and priced — including every part of the
unarmoured range whose single price happens to be an inch one. So the asked-for
thread is a **ranking**: take it where it exists, otherwise take what is printed
and **say so** ("no METRIC price printed for this gland; used ET").

## Against the team's own sheet

Re-deriving all 18 gland lines of `U1-PP-Gland-Lot-1 - Working.xlsx`:

- **11 exact** — same catalogue code, same printed rate.
- **3** where the team sized on the plain diameter (Sr 1, 2, 13). Their answer
  appears in the Alternate Size column.
- **3** where the team's own gland does not cover the cable at all (Sr 3, 4, 5).
  `MCW 011S` covers 52–56 mm and was quoted for a 38 mm and a 46 mm cable;
  `MCW 011` covers 56–60 mm and was quoted for 50.5 mm. Two of the three carry
  the client's `Gland Hole - 63MM` note, and all three glands happen to be M63.
  **Open with the user — about ₹47,000 of quoted value on this job.**
- **1** with no diameter in either source (Sr 18, 5C × 6 sq.mm Cu). REVIEW.

## Tested and REFUTED — do not re-add

- **"Use the plain diameter and ignore the tolerance."** Reproduces 8 of the
  team's 17 lines. Sizing on diameter + tolerance reproduces 11. The user chose
  the larger number on 2026-07-27.
- **"Use the tolerance only when it is ±2, not ±3."** Fits Sr 10/12/15/17 but
  breaks Sr 1/2. There is no consistent tolerance rule in the team's sheet —
  they were inconsistent, which is exactly why it had to be a decision.
- **"A stated gland hole picks the gland."** For Sr 3 (38 mm cable, 63 mm hole)
  the M63 candidates are `MCW 010A`, `MCW 011S` and `MCW 011` — three answers,
  and none of their bands contains 38 mm. It is a flag, not a selector.
- **"Pick the cheapest gland whose band fits."** Agrees with "plain beats A" on
  every row of this book, so it is used only as the last tie-break — never as
  the rule, because a cheaper *neighbouring* range is not the same product.

## Gland body: metal or plastic (user rules, 2026-12-17)

1. **Nothing said about plastic or metal → metal gland.** No question.
2. **The line asks for a PG / PVC / nylon gland on an unarmoured, flexible or PVC cable → VENDOR
   QUOTATION.** Plastic glands are never auto-priced (user, 2026-12-17: Braco is not used for them).
   The row carries no gland price, is REVIEW, and names the PG size to ask the vendor for. Lugs on
   the row are still priced.
3. **The line asks for a PG / PVC gland but the cable is ARMOURED → ASK the user** (row is REVIEW,
   no gland price on it).
   A plastic gland cannot clamp armour.
4. **The tender sets a condition the line cannot settle**, e.g. "PG gland for FRP/PVC enclosure, metallic
   gland for CRCA/metallic enclosure" with no enclosure named on the line → **ASK the user.** The rows
   are priced metal but stay 60% "ASK USER" until answered. The answer is for that tender only:
   run with `--gland-body METAL` (or `PG`) and record it in the job's `workspace.json` under
   `profiles.termination.gland_body`. DOC-EL-57 (SAMPLE PARTY) was answered METAL.

Words that describe the BOX ("PVC enclosure", "PVC box", "PVC panel") or the SHROUD ("PVC shroud",
"PVC hood") never ask for a plastic gland.

## Headings carry the cable's details (2026-12-17)

A cable heading with no unit ("1.1kV, CU, XLPE, UNARMOURED, FR, CABLE (2XY-FR) - LT CABLE TERMINATION
- EXPLOSION PROOF") states the metal, the armour, FLEX and EXPLOSION PROOF once for the bare
"4CX10 Sq.mm" lines below it. Each line is read together with its heading. "EXPLOSION PROOF" =
flameproof. "HEAVY DUTY double compression" = weatherproof range (user decision). A flameproof
request on an unarmoured or flex cable has no range in either book and stays REVIEW; it never falls
back to an armoured weatherproof gland.

## Cable a little thinner than the smallest gland (user, 2026-12-17, all tenders)

When the team's own End Termination Kit master already maps a cable to the SMALLEST gland of its
kind, and the cable's outer diameter is a little below that gland's band (e.g. 1C x 6 at 8.5 mm,
1C x 4 at 8 mm, smallest weatherproof gland 9-13 mm), use that smallest gland and count the price
as exact (100%, green). The reason column says so in one line.

It does NOT apply when:
- the mapped gland is not the smallest of its kind (e.g. a 36 mm cable put in a 38-42 mm gland -
  there may be a closer size): still 60%, please confirm;
- the cable is THICKER than the band: still asks;
- there is no team mapping at all and the cable is below every band: still REVIEW, because how far
  below is "a little" has not been decided.
