# Price-book check - BOM - Dahej

- Date: 2026-12-04. Sheet: `Dahej` (8 items). Source left untouched; the team's own LP (col J) is NOT overwritten.
- Added columns V-Z: Book LP, Diff vs sheet LP, Price list, Confidence, Remark. All list prices, ex-GST.

## Price lists loaded for this job
- **Braco National Price List w.e.f. 29-09-2026** -> termination master (LOG-00003, 1,133 parts). Rises vs Dec-2025: glands +42% median, lugs +26-45%, earth tags +59%. Crimping tools not re-ingested (Dec-2025 tool rows stay live). Golden anchors re-pinned to Sep-2026, each re-read off the page; 15/15 pass.
- Polycab LDC LP07 (13-Nov-2026) quoted directly for one line, **not ingested** (multi-table coil-priced book; full ingest is a separate job).

## Line by line
| Row | Item | Sheet LP | Book LP | Verdict |
|---|---|---|---|---|
| 2, 4 | L&K MCCB CM90642OOPO (DN1-250C 4P 250A) | 32,700 | 35,600 | Book 8% higher - confirm list used |
| 3, 5 | L&K spreader CM92007OOOO | 3,010 | 3,460 | Book 15% higher |
| 6 | Enclosure CM91003OOOO | 19,380 (Sep-2026 rate) | 7,260 | **REVIEW** - this part is for DU/DY, not DN1; no DN1 enclosure in the book |
| 8, 9 | 4C x 120 Cu **flexible**, Polycab | 29,267 | 20,703 | **Sheet used the XLPE (2XY) table, not flexible.** Correct only if XLPE was meant |
| 10, 11 | Termination: BPT 08 + shroud + 4 lugs | 3,130 | 3,130 | Matches Braco Sep-2026 exactly |
| 12 | Installation | - | - | Labour, not in any book |

## Effect on the offer (team's own discount + margin applied)
- MCCB + spreader at book LP: about +1,675 per feeder, i.e. **+3,350** on the two feeders.
- Cable, if flexible is right: 8,564 lower LP x 0.44 x 1.10 = about 4,145/m less, x 70 m = **about -2.9 lakh**. If XLPE was meant, no change.
- Enclosure: open until the part is confirmed.

## Not covered
- L&K book is dated 01-Jun-2026; if L&K has issued a newer list (the sheet's "Sep-2026 rate" suggests so), the MCCB/spreader figures should be re-checked against it.
- The cable OD check for the BPT 08 gland uses the XLPE OD (37.5 mm); flexible-cable ODs are not in the master.
