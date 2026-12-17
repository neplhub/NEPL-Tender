# One workbook per tender - action plan (2026-12-17)

## What the user asked for

1. No more separate files per step. **One workbook per tender** that the team opens.
2. Inside it, **one tab per category** (Cables, Glands & Lugs, Earthing, Point Wiring, Panels, ...).
   Each tab holds **only that category's lines**, laid out exactly like the raw tender (same
   columns, same headings, same order), so it is easy to compare against the original.
3. A **status counter** in the workbook: for every category, what is done and what is pending.
4. The categorization tab must look **designed**, not like a raw data dump.

## The workbook

`Output`-ready file in the job folder, e.g.
`Working/<TENDER> - PRICING WORKBOOK.xlsx`, with these tabs, in this order:

| Tab | What is on it |
|---|---|
| **Status** | One row per category: total lines, exact (green), to check (red), no price, vendor quote, calculation, and DONE / PENDING. Totals at the bottom. Updates every time a step runs. |
| **Categorization** | The full tender in its original layout, plus the sort columns (Category, Sub-category, Price List / Vendor Quote / Calculation, Confidence, Remarks). Colour band per category, frozen header, filters, legend. |
| **Cables** | Only cable lines (with their Part title and block headings above them), original columns A-M, then the cable working columns (brand, base rate, FR rate, match, note). |
| **Glands & Lugs** | Only termination lines (with headings and the scope note), original columns, then the team's own Gland / Lug / Shroud block. |
| **Earthing**, **Point Wiring**, **Panels**, ... | Same pattern, added as each category is built. A tab appears only if the tender has lines for it. |
| **Final** | Original columns A-M plus the supply columns N-T (LP, Disc, Net Rate, Amount, Margin, Net Rate, Amount), filled from every category tab. Light green = exact, red = check / no price. Discount and margin left for the team. |

## Route tag on every line (user, 2026-12-17)

- Every category tab and the Final tab carry a **Route** column: `Price List`, `Vendor Quotation`,
  `Calculation`, or a combination such as `Price List + Calculation`. It comes from the sort.
- The team can ask to move any line to another route ("put 10.48 on vendor quotation"). Claude
  re-tags it, and the line's pricing follows the tag: a Vendor Quotation line carries no auto price.
- A re-tag applies to **this tender only**, unless the user says to make it a rule; then it goes into
  the sorting rulebook (`config/tender-category-master.xlsx`).

## Background files

Step working files live in the job's `Working/_temp/` folder. The team never opens them; only the
one workbook is theirs.

## Rules every tab follows

- Same columns, widths, fonts and row order as the raw tender; hidden columns stay hidden.
- Section titles, block headings and scope notes that belong to a category's lines are copied with
  them, so a line never loses the heading that explains it.
- Prices sit to the right of the original columns, never on top of them.
- Colours: very light green = exact, red = check or no price, nothing else coloured.
- Discount and margin cells are left empty for the team.

## Steps

1. **Design the Categorization and Status tabs** (title band with project, document no. and date;
   header styling; category colour band; frozen panes; filters; legend). Show the user a screenshot
   before moving on.
2. **Build one "assemble" script** that creates the workbook from the sorted tender and fills the
   Status tab. It is generic: it reads the category of each line, so it works for any tender.
3. **Move cables in:** the cable step writes into the Cables tab instead of its own file.
4. **Move glands in:** the gland step writes into the Glands & Lugs tab.
5. **Final tab:** fill N-T from the category tabs with the green/red rule.
6. **Re-run on DOC-EL-57** and check every figure against today's separate files before deleting
   anything.
7. **Write the layout into the project rules** (CLAUDE.md and the client-workspace skill) so every
   future tender gets the same workbook.

Each later category (earthing, point wiring, panels...) then only needs its own tab.
