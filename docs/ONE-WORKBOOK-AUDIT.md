# One workbook - pre-build audit (DOC-EL-57, 2026-12-17)

## Checked and fine

- Row numbers line up across the blank, sorted, cable and gland files (856 rows each), so results
  can be joined row by row. The gland step reuses an empty row for its header band; nothing shifts.
- The raw tender has no formulas in columns A-M. Columns D-L (area quantities) are hidden; they stay
  hidden. Title rows 1-4 are merged cells; they are copied as they are.
- The team's own column N for a termination "Set" line is the whole kit price (gland + lugs +
  shroud), e.g. 3.5C x 300 = 1,910.59. The gland block's "Total Rate" column is that figure, so it
  maps straight into N.
- The cable step gives a base and an FR rate per brand. N takes the FR rate when the tender asks
  for FR (it does), from the cheapest APPROVED brand with a price list. Here that is Polycab only:
  RR Kabel is not on this tender's approved list (RPG / Universal / KEI / Polycab / Avocab).
- Final tab keeps every row of the tender in its original place, so the "End of Part" subtotal
  formulas in Q and T keep working unchanged.

## Loose ends found, and how each is handled

| # | Loose end | Handling |
|---|---|---|
| 1 | 12 green-yellow FLEX earthing cables (10.33-10.44) are priced by the cable step but sorted as **Earthing** | **Question for the user** (which tab) |
| 2 | 3 FLEX FR cables (10.30-10.32) are sorted as **Cable tray** - they copied the group of a paragraph above that mentions cable trays | Sorting error. Fixed in the sorting rulebook once #1 is answered (same keyword fixes both) |
| 3 | The grand-total rows (847-849) and the Summary sheet point at columns V and AB, which the Final tab does not have | Re-point them to column T (supply). Erection column on the Summary left empty: installation is not in the final sheet |
| 4 | The gland step marks ~57 PANEL lines REVIEW because their text mentions glands | Gland results are taken only for lines sorted as Termination |
| 5 | 3 HT termination kits (10.05-10.07, heat-shrink, Raychem) have no price book | Tagged Vendor Quotation; shown on the Glands & Lugs tab, no price |
| 6 | 25 lines matched no sorting rule; 74 are "check" | An **Unsorted** tab lists the 25 so nothing disappears; the 74 stay on their tab, marked "check" |
| 7 | Categories with no pricing step yet (Panel, Fabrication, Light, Busduct, UPS...) | Each still gets its tab; Status shows "Pending - no pricing step yet" |
| 8 | Why a line is red is not visible in the Final tab (only A-M + N-T allowed) | The reason goes in a cell note on column N; the full reason is on the category tab |
| 9 | Vendor-quote and calculation lines | No colour, no auto price, tagged on their tab |
| 10 | `promote.py` sends one file per category, not a workbook | Not needed today; added to the client-workspace skill in step 7 |
| 11 | Excel must be closed when the workbook is rebuilt | Checked before every write; the build stops with a clear message if the file is open |

## Colour rule (Final and category tabs)

- Very light green on N-T: exact price (100%).
- Light red on N-T: rough match, or should have an auto price but has none.
- Nothing else coloured.
