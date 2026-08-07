# Reading a termination price list

Read this **before** opening any PDF in this category. It names the mistakes
that have already been made once.

## The universal rules

1. **Read visually, always.** Even a PDF with a text layer needs eyes: table
   titles are frequently images, so a text-only pass hands you a page of part
   numbers and prices with no idea what *class of part* they are. Use the text
   layer to cross-check figures, never to drive the extraction.
2. **A scanned list must be rasterized first**:
   `python pdf_pages.py "<pdf>" --rasterize "2-6" "<scratch>" --dpi 170`.
   170 dpi has been enough to read every figure so far.
3. **The identity is the printed catalogue number**, not the spec. Two parts can
   share a size and a hole diameter and cost different amounts.
4. **Count the price columns before transcribing a row.** This is the single
   biggest trap in this category — see below.
5. **Transcribe what is printed.** A figure that looks wrong gets ingested as
   printed with a note. You are not the supplier's proof-reader.

## Trap 1 — one product code, several prices

Metal Craft's flameproof tables print **three** price columns for the same
product code: Entry Thread ET (inch/BSP), Entry Thread Metric, Entry Thread NPT.

```
33-37   MCF 07   1 1/2"  1708.00   M40  1759.00   1 1/4" NPT  1831.00   8   58.00
```

That is **three orderable parts**, not one, and the spread is ₹123. Emit one row
per thread standard. The team's own working sheet buys on the **metric** column
(₹1,759 for MCF 07, ₹3,675 for MCW 011S) — but that is *their* commercial
choice, not a rule to bake in. Record all three and let the job decide.

Braco's stainless table does the same thing with material: one line, an SS304
price and an SS316 price. Two rows.

## Trap 2 — the header can lie about the thread

Metal Craft's unarmoured table (p6) is headed "Entry Thread ET" but its cells
mix inch sizes with `M28`, `M40`, `M42`, `M70`. Classify **per row** from the
cell's own text (`termlib.classify_thread`), not from the column header.

## Trap 3 — armour, gas group and IP are different products

These are not attributes to fold together; they are separate tables of separate
parts at separate prices:

| | |
|---|---|
| `MCW 07` | armoured, IP66, OD **33-37**, ₹1,546 (ET) |
| `MCW 07 UN` | **un**armoured, IP66, OD **33-36**, ₹1,364 |
| `MCF 07` | flameproof **IIA/IIB**, OD 33-37, ₹1,708 (ET) |
| `MCF IIC 07` | flameproof **IIC**, OD 33-37, ₹1,794 (ET) |

Note the OD bands differ between armoured and unarmoured. Treating them as one
part silently quotes the wrong gland *and* the wrong band.

## Trap 4 — ranges are per-series, and overlap at the endpoints

`MCW` runs 08-12 / 12-16.5 / 16.5-18.5 …; the medium-duty IP65 table runs
06-09 / 09-12 / 12-16 …. A diameter means nothing until you know which series
you are in. Bands are also printed back-to-back, so 12 mm is in *both*
`08-12` and `12-16.5` — that tie is a deliberate choice for whoever selects,
not something to resolve at ingest.

## Trap 5 — parts printed with no part number

Metal Craft's entire medium-duty page (single- and double-compression, IP55 and
IP65) has **no catalogue number column**. Rows are identified only by size and
thread. Mint an identity with `termlib.synth_code()` — it comes back with a
leading `~` — and say why in `notes`. A `~` code is ours; it must never reach a
purchase order.

## Trap 6 — the suppliers' own typos and oddities

Ingest as printed, flag in `notes`, never "correct":

- **Metal Craft p6**, IP68 metric: `M 50` packing is printed **104** where the
  column otherwise descends 200, 100, 100, 48, 30, 20, …, 4.
- **Metal Craft p4**, `MCF 011S`: the NPT price (₹3,696) is printed *below* the
  metric one (₹3,965), against the trend of every other row in the table.
- **Metal Craft p5**, `MCF IIC 05`: metric ₹1,260 sits above NPT ₹1,235;
  `MCF IIC 010`: ET ₹2,894 sits above metric ₹2,828.
- **Braco p7**: `4--6` on three rows where every other row prints `4-6`.
  `termlib.parse_size_token` tolerates dash runs so this cannot become a
  phantom size.
- **Braco p13**: `ESI 1.5-12` with a space where the rest use a dash.
  `norm_code` folds both to the same part.

## Trap 7 — shrouds ride in the gland's row

Both suppliers print a shroud rate as a column beside the gland rather than as
its own table. Emit it as its **own row** with `fits_code` pointing at the
parent gland: the team counts and discounts a shroud as a separate line.

Where a shroud column sits beside a *code-less* gland range (Metal Craft p2),
there is no parent code to point at — carry `gland_size_mm` instead and note
what it fits.

## Trap 8 — the same page holds several tables

Braco p14 alone carries end sealing ferrules, twin-type ferrules **and** copper
reducer terminals. Never assume one page is one table, and never let a table's
rows inherit the previous table's `item_class`.

## Per-brand anatomy

### Metal Craft (scanned, W.E.F. 01/07/2026)

Pages 1 and 7 are covers. Data on 2-6:

| page | tables |
|---|---|
| 2 | single-compression medium duty IP55; double-compression medium duty IP65 (**one shared PVC-shroud column** to the right of both); single-compression long-thread IP55; double-compression NPT-thread IP65. **No product codes anywhere on this page.** |
| 3 | weatherproof for **armoured** cable IP66 (`MCW …`, ET + metric + shroud); flange type IP55 (`FL …`, no thread column) |
| 4 | flameproof **IIA/IIB** IP66 (`MCF …`, ET + metric + NPT + shroud) |
| 5 | flameproof **IIC** IP66 (`MCF IIC …`, same shape) |
| 6 | IP68 PG thread (code *is* the thread); IP68 metric thread; double-compression **unarmoured** weatherproof IP66 (`MCW … UN`) |

**What it does NOT cover:** lugs and terminals. Metal Craft manufactures them —
the back cover shows them — but this document prices glands and shrouds only.
Report that gap; do not read silence as zero.

### Braco (text layer present, W.E.F. 21/12/2025) — ingested 2026-07-27, 1,154 parts

Pages 1-2 are cover and blurb, 20 is a back cover. Data on 3-19: their own
glands (`BPW`/`BPF` double-compression for armoured, `BC` single-compression,
`PPG`/`PPGM` nylon, `SSW`/`SSF` stainless in 304 and 316); ring terminals plain
(`R-`) and insulated (`RI-`); fork (`RF-`, `F-`), snap-on, open-close soldering
(`OC-`); copper tube (`CT-`); end sealing ferrules (`ESI-`) and twin (`ESIT-`);
reducer terminals (`WPC-`); aluminium terminals (`AT-`) and in-line connectors
(`ILA-`); bi-metallic (`BMT-`); PVC and LSF shrouds + earth tags keyed on gland
size; hydraulic crimping tools.

**The big one for Braco:** size + hole does **not** identify a lug. At 1.5 sq.mm
with a 4.2 mm hole the list carries `R-003` (₹2.40), `R-049` (₹2.40),
`R-004` (₹2.85) and more. The catalogue number is the only identity; size and
hole are descriptions of it. Any future automatic lug selection has to treat
this as a genuine choice, not a lookup.

Braco is ingested by `termination/_initial-ingest/braco_extract.py` +
`gen_braco.py` rather than by hand: the grid is recovered from word
**coordinates** and each row is classified by its **catalogue-number prefix**
(40 of them). Four layout traps make position untrustworthy for
classification, and each one corrupted the payload once before being caught:

1. **Side-by-side tables are vertically offset** (p8) — one visual line carries
   an `RI-` insulated ring terminal *and* an `RD-` double-grip one.
2. **Two stacked tables can share an x-range** (p12, long-barrel over
   heavy-duty) — header ownership must resolve by y first, then x.
3. **Two side-by-side tables can share one header** (p15, standard vs
   long-barrel aluminium) — only the row's own cell x separates them. Using the
   header's left edge labelled all 44 long-barrel terminals as the cheaper
   standard part, a 23% error on every one.
4. **Merging stacked header lines sorts tokens by x** — `CAT NO.` over
   `PG THREAD` comes back as `PG CAT THREAD NO.`, so header roles must match on
   the distinguishing word alone (`CAT`, `PVC`), never on adjacency.
   This silently dropped all 54 shrouds until it was caught by a row count.

Other Braco specifics worth knowing:

- **SIBG glands are tabulated by entry thread size, not cable OD** — no OD
  column exists for that range. Both the payload gate and `spot_check.py`
  accept a thread size in its place.
- **In-line connectors are sized `1.5-J-15`** — conductor size, joint marker,
  barrel length.
- **Inch marks are curly quotes** (`BPW 3/8”`, U+201D). Store as printed;
  `norm_code` folds them.
- **Snap-on terminals are numbered with bare digits** (`8351`, `8347`) — the
  only range with no letter prefix.
- **The aluminium reducer table prints `96`** where the standard series would
  read 95. Ingested as printed.
