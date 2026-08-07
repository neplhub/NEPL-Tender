# Panel sheet structure

The four item tabs — **PCC, APFC, MCC, PDB** — share a layout, but not exactly.
Detect, never hardcode.

## Anatomy of a tab

| Rows | Content |
|---|---|
| 1-13 | **Discount table** (col A = discount fraction, col B = component category). Values differ per tab: MCCB is 0.63 in PCC, 0.62 in MCC, 0.61 in PDB. **Captured for reference, never applied** — we output MRP only. |
| 14 | Brand ("SCHNEIDER") |
| 15 | Panel name ("PCC PANEL") |
| 16 | Header row |
| 17+ | Body |

Header row: `SR. NO. | ITEM DESCRIPTION | DESCRIPTION | MAKE | MODEL | QTY. |
TOTAL QTY. | UNIT | MRP | Disc | Net Price | Total in INR`.

It is found by **label**, requiring `ITEM DESCRIPTION` *and* `DESCRIPTION`
together — which is what stops the discount table from matching. PDB writes
`SR.NO.` and the others `SR. NO.`, so exact-string matching on one tab breaks the
others.

## Body structure

- **Section rows** — `A="A", B="INCOMER"` / `A="B", B="OUTGOING FEEDER"` /
  `A="O/G", B="MISC. ITEMS"`. MCC has no section letters at all.
- **Feeder rows** — `B` names the device ("5000A FP ACB", "630A FP MCCB"),
  `C` gives the load context ("TR - 3000KVA"). No MAKE, no MRP.
- **Item rows** — everything else. A row with an item name but no MAKE and no MRP
  is a header, not a part.

## Columns M-U are NOT free

They hold the team's block subtotals and scratch comparisons, scattered down the
sheet. The header row stops at L, so anything that computes "last column" from the
header row alone will happily overwrite them. Compute the last used column across
**all** rows and write past that.

## Traps found in the real sheet

- `LED INDICATION - ON` appears with a **U+002D** hyphen (15 rows) *and* a
  **U+2010** hyphen (7 rows). Without dash-folding these are two different keys.
- One MODEL cell has a leading **TAB**.
- `MOTOR MECHNISM`, `THERMOSTATE`, `COMISSIONING` are misspelled in the source.
- `POWER  TERMINAL` has a double space.
- The feeder header **lies**: PCC:173 says "500A FP MCCB" but the fitted device is
  a 630A `C63H46A630`. 500A is not a standard frame. Trust the breaker row.
- Fabrication and labour rows (`WIRING`, `BB LABOUR`, `DESIGN`, `GASKETING`,
  `TRANSPORTATION`, `ENCLOSURE…`, busbar rows) live **inside** the item tabs, not
  only in the `-GA` tabs. They must be excluded there too.
