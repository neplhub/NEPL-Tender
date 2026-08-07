# Reading a point-wiring price list

Read this **before** opening any PDF. Every trap below silently corrupted a read
once, and each is named with the page it was found on.

## Universal rules

1. **Decide the reading strategy before transcribing anything.**
   `python pdf_pages.py "<pdf>" --plan` reports the page count and warns if the
   list looks scanned. A text layer existing does **not** mean the reading order
   is usable — Legrand's is scrambled.
2. **Never use `pdfplumber.find_tables()` on any of these three.** On Havells it
   detects all four tables with correct row and column counts but **drops the
   first column entirely**, so every row comes back with no size. On Legrand it
   fragments on the decorative rules and reports 5–19 "tables" per page. On
   Precision every cell is empty because there is no text.
3. **A price basis is a property of the document, and it is not always printed.**
   Find the footnote. Havells says "List Price … as per Regular Terms &
   Conditions" (ex-GST). Legrand says "MRP … Inclusive of all taxes including
   GST". Precision says nothing, because its terms page is missing.
4. **Two of the three lists print no effective date.** Ask the user, and record
   `date_basis`. Never let an inferred date look like a printed one.
5. **Record as printed; flag, never fix.** Genuine oddities already in the book:
   Legrand's `6890 07` and `6890 08` are both ₹170 at different module sizes, and
   Precision's ANGLE and THROUGH 2-way boxes are both ₹32.00. Neither is an
   error.

---

## HAVELLS — Standard Wire Price List (8 pages, deterministic)

**W.E.F. 08 Jan 2026, printed at the top of every page.** Auto-detected by
`--wef`.

**PRICES INCLUDE GST.** Page 8 carries the "Regular Terms & Conditions" that
the tables merely refer to, and it states outright: *"The List prices are
inclusive of GST."* The book was first loaded from a 2-page extract that
lacked page 8 and recorded `LIST_EX_GST` by inference from the words "List
Price". **Find the terms page before deciding a basis** — on this list it is
five pages after the last table.

Pages 2-3 are single-core, four tables, 32 rows (`havells_extract.py`).
Pages 4-6 are six further cable shapes, 135 rows (`havells_cables.py`):
multicore round sheathed 2-19 core (93), telecom by pairs (14), flat
submersible (8), co-axial (8), Cat-6 LAN (6), CCTV (3), speaker (3).
Page 7 is a product explainer and page 8 the terms.

### Pages 4-6 traps

- **A missing entry is dashes, and the DASH COUNT VARIES**: three (`---`) on
  page 4 and in the telecom packing column, two (`--`) on page 6. Both must
  consume their slot or every later column on that row shifts left by one.
- **The multicore table is THREE core-columns wide**, repeating in four bands
  (2/3/4, 5/6/7, 8/10/12, 14/16/19). 2-core stops at 35 sq.mm while 3- and
  4-core run to 95, so that band's last three rows are dashed in the first
  slot.
- **The core letter is not the digit above 9**: 10 is `C`, 12 `A`, 14 `E`,
  16 `I`, 19 `D`. Read off the printed band heading, then cross-checked.
- **`WSPNDSKG 31X5` prints WITH a space** where every other code has none.
- **19-core 4.00 sq.mm prints `WSMFDSKGD4X5`** — the size field decodes to 4.5
  where its 14- and 16-core siblings are `…4X0`. A typo in Havells' list.
  Recorded as printed and flagged; the cross-check exists to surface exactly
  this rather than let it be normalised away.

### Pages 2-3

Four tables, 32 rows total:

| page | table | sizes | priced |
|---|---|---|---|
| 1 | Standard HTR FR Home Shield PVC Cables | 0.5 – 6.0 | **per 90 m** |
| 1 | Standard FR PVC Cables | 0.75 – 6.0 | **per 180 m** |
| 1 | FR PVC 1100 V (Higher Size) | 10 – 400 | **per 1000 m** |
| 2 | Standard FR LSH PVC Cables | 0.75 – 6.0 | **per 180 m** |

Columns: `Nominal area of conductor sq.mm | Basic Code | List Price in ₹ per
<90|180|1000> m | No. of Standard packing in master carton`.

### Traps

- **`WSFFDN` is NOT "the FR family".** It covers plain FR *and* HTR FR Home
  Shield. The **coil letter** separates them: `A` = 90 m Home Shield, `L` = 180 m
  FR, `G` = 1000 m FR higher size. `WSFFFN` is FR-LSH. Reading the prefix alone
  labels the whole 90 m table as FR.
- **The colour slot is printed TWO different ways in one PDF.** 26 of the 32
  codes use U+2026 (`WSFFDN…L12X57`); the six rows of the FR 180 m table use
  **three ASCII full stops** (`WSFFDN...L12X57`). Same wire. NFKC folds U+2026
  to `...`, and `pwlib.norm_code` then folds any run of dots to a single `#`.
  Unfolded, one wire becomes two parts.
- **The FR 4.0 sq.mm row is SPLIT across two y-lines.** Its size, code and
  packing sit at y 490; its price `₹ 20300.00` sits **alone** at y 495. Any
  y-clusterer drops the price. `havells_extract.py` merges every price-only line
  into the row above **and re-sorts by x**, because the stray price belongs left
  of the packing column it gets appended after — without the re-sort the row
  reads the packing count of 2 as its price and ₹20,300 as its packing.
- **The rupee glyph extracts as a plain backtick** (U+0060), so every price
  arrives as `` ` 1350.00 ``.
- **The higher-size table is two side-by-side 3-column blocks on one visual
  line**, so a single line carries TWO products. Cut before each block's own SIZE
  token — identified by the "sq. mm" that follows it, **never** by being the next
  bare number: `288710.00` is a bare number too, and cutting on it put the
  left-hand block's price into the right-hand block's size.
  The right block's header also reads `Sq. mm` with a capital S.
- **Use y-tolerance 5.** At 3.5 the FR 6.0 row splits as well.

### The free cross-check

The code is self-describing: `WSFF` + `D|F` + `N` + colour slot + `A|L|G` +
`<cores><size>`. In the A/L series the size is a 3-char field with `X` as the
decimal point (`X50` = 0.5, `1X5` = 1.5, `2X5` = 2.5); in the G series it is a
literal zero-padded 3-digit size (`010` = 10, `400` = 400).
`pwlib.parse_wire_code()` decodes it, and both `validate_payload.py` and
`spot_check.py` compare the decode against what was read off the page. A mismatch
is an ERROR, not a warning.

---

## LEGRAND — Myrius (8 pages, deterministic but needs a coordinate parser)

**No effective date is printed anywhere in the document.** Dated 2026-04-01 from
the team's own rev01 workbook heading "LEGRAND MYRIUS WHITE APRIL 2026", whose
figures match this PDF exactly (`6792 00` = 160, where their older April 2025
sheet carried 148).

**Prices are MRP INCLUSIVE of all taxes including GST.** Not a list price.

Folios **234–241**, Myrius range **only** — 4 pages of mechanisms (2 Classic
White, 2 Charcoal Grey), 3 pages of cover plates in 11 finishes, 1 page of boxes.
**No Arteor, no Britzy, no MCBs, no distribution boards, no RCCBs.**

Columns: `Cat.Nos | Description | MRP* ₹ / Unit | Pack`.

### Geometry (stable across all 8 folios)

| | left column | right column |
|---|---|---|
| page split | x < 297.6 | x ≥ 297.6 |
| catalogue number starts | x ≈ **101.45** | x ≈ **367.61** |
| MRP right-aligned to | x1 ≈ **257.4** | x1 ≈ **521.4** |
| pack column starts | x ≈ **261.2** | x ≈ **527.36** |
| section banner starts | x ≈ **96.2** | x ≈ **362.3** |
| **photo-caption noise** | x ≈ **51** | x ≈ **317** |
| footnotes / folio | y > 762 | |

### Traps

- **`get_text("text")` is unusable.** It emits body rows, then every running
  header, then a trailing pile of bare catalogue numbers.
- **Split x BEFORE clustering y.** The two columns have independent baselines — a
  left row at y 600 and a right row at y 597 are different products and their
  wrapped lines interleave. Clustering y first fuses them.
- **The product photos carry catalogue numbers that look exactly like price
  rows.** There are **126** of them in the document, at x ≈ 51 and x ≈ 317.
  Filtering `x0 < 95` / `x0 < 360` removes them — and doing so **finds 7 MORE
  real rows** (327 vs 320), because a caption sharing a y-bucket with a data row
  steals the first-token position and hides it. Both errors at once.
- **MERGE THE WRAPPED LINES OR LOSE THE IDENTITY.** The most important step.
  `6792 13` and `6792 14` print an **identical** first line — "20A - Switch - DP
  - 1 Way -" — and are told apart only by the continuation ("2 Module" vs "with
  Indicator - 2 Module"). They are ₹784 and ₹838. Unmerged they are one
  indistinguishable product, **and** the module size is lost as well, because the
  module count has no column of its own.
- **Tell a banner from a continuation by GEOMETRY, not by words.** A banner
  starts at x ≈ 96.2; a wrapped description never starts left of x ≈ 139. They
  are ~40 pt apart and cannot be confused. A word-based test ("does it look like
  a description?") misfired on every banner ending "230V AC" and swallowed them
  into the row above — so the 10A, 16A, 20A, 25A and 32A section headings all
  vanished and every switch was filed under "Switches 6A".
- **Bound the description by the MRP's token INDEX, not by an x threshold.** A
  blanket threshold clipped the last word: "1 Module" became "Module" and
  "100 Watts" became "100", destroying both the module size and the fan-regulator
  wattage.
- **The catalogue number prints with a space except once.** Folio 239 has
  `679598` unspaced (the 18 M Sonic Silver plate, ₹2,314). Accept both forms;
  `norm_code` resolves them to one part.
- **A code number does NOT tell you what the item is.** Verified across all 8
  folios: 6793 holds cover plates AND touch switches AND remote units; 6797 holds
  cover plates AND USB chargers AND telephone sockets; 6798 holds cover plates
  AND USB chargers. Classify from the printed **description** first, the section
  **banner** second, and the prefix **never**. (Braco's lug list works the
  opposite way — do not copy that pattern here.) The one thing the prefix does
  say is a *mechanism's* finish: 6792/6793 Classic White, 6794 Charcoal Grey. A
  plate's finish comes from its banner.
- **Module size is not always one integer.** `1/2 Module` and `12/16 Module` are
  **ranges**; `2*4 Module` is a **grid** (2 rows of 4 = 8 modules);
  `16 Module (Big)` is distinct from `16 Module`. And the token wraps — `"1 \n
  Module"` occurs 29 times — so `parse_module_size` must run on the reassembled
  description.
- **Two codes are reprinted in both finish sections at the same price** —
  `679255` (Key Fob) and `679303` (Remote Hand Unit) appear on folios 235 and
  237. They are one part, one row. `gen_legrand.py` folds them and **asserts the
  two printed prices match**, because a genuine price difference would mean
  something else entirely.
- **Hard row-count gate: 327 priced rows.** `gen_legrand.py` refuses if the count
  moves. Check with `--raw` before changing that number.

### Debug modes

```bash
python legrand_extract.py "<pdf>" --page 6 --raw   # rebuilt lines with x and y
python legrand_extract.py "<pdf>" --banners        # every section heading found
python legrand_extract.py "<pdf>" --page 1         # parsed rows for one folio
```

---

## PRECISION — conduit, fittings and much more (26 pages, VISION ONLY)

**There is no text layer at all.** All type was converted to outlines in
Illustrator 25.0; both `fitz` and `pdfplumber` return **0 characters on every
page**. An extractor would be theatre. Rasterize and read:

```bash
python pdf_pages.py "<pdf>" --rasterize "1-3" "<scratch>" --dpi 190
```

190 dpi is proven crisp and fully legible. Then transcribe into
`gen_precision.py` as module-level tuple tables, one per printed table.

**THE DATE IS PRINTED ON THE COVER**: *"PRICE LIST  MAR 05, 2026"* (folio 01).
The book was first loaded from a 3-folio excerpt that lacked the cover and was
dated as-on-today on the user's instruction, with the filename (05.03.2026) and
the metadata title ("04 MARCH 2026") recorded as rejected clues. The cover
agrees with the filename; the metadata was the odd one out. **Look for a cover
before concluding a list is undated.**

**Whether the RATE is ex-GST is STILL NOT STATED, and that is now a checked
fact**: all 26 pages were read and the document has no terms page anywhere —
the back cover carries only contact details. `price_basis` stays
`RATE_UNSTATED`; do not assume either way.

**METAL CONDUIT IS IN THIS BOOK** (folio 13, Sr 350-359, per metre; folio 14
its fittings). That ended the standing "metal conduit is out of scope" rule,
which rested entirely on no price list existing for it.

**560 items, Sr 1-560, complete.** Folios 01, 10, 12, 15, 18, 20, 23 and 26 are
covers, dividers or the back page and carry no priced rows.

| folio | contents | priced |
|---|---|---|
| 02 | Round conduit PVC pipes (socketed): LMS, MMS, HMS, then FRLS MMS/HMS and the special sizes | **per metre** |
| 03 | Circular box WITHOUT lid: terminal / angle / through / tee / intersection, standard and deep | **per piece** |
| 04 | Deep 4-way, branch U/Y/H, back outlets, circular lids, box with lid & screw | **per piece** |
| 05 | Circular boxes: angle / through / tee / intersection, standard and deep-with-lid | **per piece** |
| 06 | Branch and back outlet with lid, PP boxes, extension ring, loop-in box | **per piece** |
| 07 | Loop-in box, couplers, reducers, bends, long bends, space bar saddles, saddle straps, PP clips, U clips | **per piece** |
| 08 | End cap, bush adaptors, elbow, tee, inspection fittings, adaptable box, surface switch box | **per piece** |
| 09 | Switch box lid, flush box, fan boxes, solvent cement, insulation tape, bending springs | **per piece** |
| 11 | IP67 all-weather boxes (ABS), PG glands | **per piece** |
| 13 | **G.I. and M.S. conduit pipes** and circular boxes | pipe **per metre** |
| 14 | G.I./M.S. intersection boxes, inspection and normal bends | **per piece** |
| 16 | PVC mini/maxi trunking profile + moulded fittings | profile **per metre** |
| 17 | Trunking fittings, moulded and fabricated; junction linker; trunking switch box | **per piece** |
| 19 | PVC panel trunking, standard and thin slot, top cover | **per metre** |
| 21 | PP and PVC corrugated flexible conduit | **per metre** |
| 22 | Flexible glands, steel-wire-reinforced, galvanised steel flexible, PVC-coated | mixed |
| 24 | Cable ties | **per piece** |

### Traps found in the folios beyond the excerpt

- **`PRCB 19H` is a BRANCH 4-WAY box**; the same trailing H on a `PRCS` *pipe*
  code means HEAVY mechanical stress. Same letter, two meanings, told apart
  only by the prefix — which is why every table in `precision_folios.py`
  declares its spec explicitly instead of being decoded.
- **`PAB` is reused for two unrelated ranges**: the rectangular PVC adaptable
  box on folio 08 (priced in inches) and the IP67 ABS all-weather box on folio
  11 (priced in mm).
- **`PAB 1801OL` and `PAB 1802OL`** share a 180x130 footprint at two depths and
  encode only the FIRST dimension plus a serial. That is why the transcription
  cross-check tests the first dimension only.
- **Circular LIDS are sized by the lid's own diameter** (65/80/85/90/93/110 mm),
  not a conduit OD, and one lid serves several conduit sizes. Filing 110 as a
  conduit OD would both exceed the 19-63 series and be untrue.
- **Bending springs print THREE gauges at IDENTICAL rates** (265.00 at 20 mm,
  351.50 at 25 mm). Recorded as printed; the gauge is the variant_tag.
- **Cable ties start at Rs 0.25**, the cheapest thing in any of the five price
  books — `pwlib.RATE_MIN` had to come down from 1.00 to admit them.
- **Metal conduit has NO LMS/MMS/HMS grade.** That is an IS 9537 Part 3 concept
  for PVC; metal is Part 2 and is specified by wall thickness. The payload gate
  is material-aware rather than the data being bent to fit it.
- **Some sizes are printed in INCHES only** (surface and flush switch boxes,
  their lids). The folio-08 adaptable boxes print inches AND mm. Never convert:
  a mm figure the supplier did not print is fabricated precision.

### Traps

- **Item numbers do NOT run down the page.** On folio 02 the LMS block (Sr 1–13)
  and the MMS block (Sr 14–25) are the **left** column and HMS (Sr 26–37) is the
  **right**. Read top-to-bottom and a third of the page lands in the wrong grade.
  Transcribe by Sr.No.
- **Two units in one document** — pipe per metre on folio 02, fittings per piece
  on folios 05 and 07.
- **Every `NI` code is the North India bundle at an IDENTICAL rate** but its own
  printed catalogue number, so it is its own orderable row. `gen_precision.py`
  asserts the rates match: on a list with no text layer that is the **only**
  arithmetic check available on the transcription.
- **`#` on a Sr.No. means "Special Size"** (folio 02 footnote). It appears on
  Sr 1, 2, 14, 15, 26, 27 and all six SPL rows.
- **The colour chips are per ROW, not per table.** Only the 19 / 20 / 25 mm rows
  carry them; 32 / 40 / 50 mm do not.
- **Grade and material are orthogonal.** `PFRL 25MS` is FRLS *material* at MMS
  *grade*. Folding them into one value makes "any 25 mm MMS" miss the FRLS pipe.
- **`ways` alone never identifies a box.** `PRCB 252AL` (angle 2-way) and
  `PRCB 252SL` (through 2-way) are different products — and **both cost ₹32.00**,
  so a price check would not catch a mix-up either.
- **The DEEP range stops at 32 mm.** There is no 40 or 50 mm deep box. A query
  must say so rather than come back empty and look like a fault.
- **The SPL rows print a wall thickness in the size cell** (`19x1mm`), not a
  plain OD.
- **`PRR1` does not follow the reducer code pattern.** Every other reducer is
  `PRR <larger><smaller>` (`PRR 5040` = 50 → 40); `PRR1` is the pipe-to-fitting
  reducer, 25 → 20. `pwlib.parse_conduit_code` returns `None` for it — correct
  behaviour, refusing rather than guessing — and `gen_precision._OVERRIDE`
  supplies the spec read off the page.

### The cross-check

`pwlib.parse_conduit_code()` decodes the code and `gen_precision.py` compares its
OD against the OD printed beside it in the table. That catches a transposed digit
in a code, which on a hand transcription is the likeliest slip.

---

## What no list covers

- **MS and GI metal conduit.** The team's workbook prices them at ₹106 and ₹280
  per metre against brands BEC and AKG, and **no price list exists for either**.
  Metal conduit is out of scope (user's instruction, 2026-07-30); neither brand
  is registered in `brands`, and `find_conduit.py` refuses a query for them by
  name rather than substituting a PVC rate.
- **Havells' 200 m coil.** Mentioned in the packing footnote, not priced.
- **Cat-6, CCTV and speaker cable.** In the team's workbook with the price left
  blank; not in the Havells wire list at all.
