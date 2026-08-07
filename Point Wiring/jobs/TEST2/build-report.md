# Point wiring calculation

- BOQ            : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/Inputs/03-08-26/Inputs/Point Wiring Test 2.xlsx`
- rate authority : `approved item list (undated), priced from d:\Agentic AI Tools\Demos\NE Electrical\pricing\point-wiring-master.xlsx`
- written        : `d:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/jobs/TEST2/build-report.md`

Every rate is read by role from the rate source named above -- none is typed. Where
that source is an approved item list, each part is the one signed off, and any part
the picker would choose differently today is reported as drift, never swapped in
silently.

Labour is left blank on purpose: it is a project input, and `AD`/`AV` are wired to
the empty cell so typing a figure completes them.

## Lines

| line | type | length | status | conf | sell w/o sw | sell w/ sw |
|---|---|---|---|---|---|---|
| row 4 | - | | N/A | | | |
| row 5 | PRIMARY | 30 m | OK | 100% | 10,674.53 | 11,057.93 |
| row 6 | PRIMARY | 16 m | OK | 100% | 5,671.28 | 6,054.68 |
| row 7 | SECONDARY | 12 m | OK | 100% | 4,257.21 | 4,640.61 |
| row 8 | SWITCHBOARD | 60 m | OK | 70% | 39,629.54 | 40,396.34 |
| row 10 | - | | N/A | | | |
| row 11 | MAIN_LINE | 1 m | OK | 100% | 341.52 |  |

## Basis, line by line

### row 5 - PRIMARY (row 5)

- description says 'point wiring'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire
- description says 25-30 m; upper bound taken
- description asks for 25 mm MS conduit, priced as MS from the master price list
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 29 saddles (len-1), 6 bends (1 per 5 m), 10 couplers (1 per 3 m)
- wire WSFFFN…L12X57 @ 76.0833/m x 30 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit None @ 106/m x 30 m (VENDOR)
- fittings: 1x JB_4WAY @ 40, 29x SADDLE @ 40, 6x BEND @ 40, 10x COUPLER @ 40
- khilli/patti/tape lumpsum 15 for a point, from the job inputs
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679201 @ 292, 1x 679501 @ 248, 1x 689007 @ 170

### row 6 - PRIMARY (row 6)

- description says 'point wiring'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire
- description says 12-16 m; upper bound taken
- description asks for 25 mm MS conduit, priced as MS from the master price list
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 15 saddles (len-1), 3 bends (1 per 5 m), 5 couplers (1 per 3 m)
- wire WSFFFN…L12X57 @ 76.0833/m x 16 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit None @ 106/m x 16 m (VENDOR)
- fittings: 1x JB_4WAY @ 40, 15x SADDLE @ 40, 3x BEND @ 40, 5x COUPLER @ 40
- khilli/patti/tape lumpsum 15 for a point, from the job inputs
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679201 @ 292, 1x 679501 @ 248, 1x 689007 @ 170

### row 7 - SECONDARY (row 7)

- description says 'secondary'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire
- description says 10-12 m; upper bound taken
- description asks for 25 mm MS conduit, priced as MS from the master price list
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 11 saddles (len-1), 2 bends (1 per 5 m), 4 couplers (1 per 3 m)
- wire WSFFFN…L12X57 @ 76.0833/m x 12 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit None @ 106/m x 12 m (VENDOR)
- fittings: 1x JB_4WAY @ 40, 11x SADDLE @ 40, 2x BEND @ 40, 4x COUPLER @ 40
- khilli/patti/tape lumpsum 15 for a point, from the job inputs
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679201 @ 292, 1x 679501 @ 248, 1x 689007 @ 170

### row 8 - SWITCHBOARD (row 8)

- description says 'sitc'
- description says 4 sq.mm FRLS; 3 conductors pulled as single-core wire
- no length stated; 2 x the primary point (30 m)
- description asks for 25 mm GI conduit, priced as GI from the master price list
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m; x2 -- a two-way point is switched from both ends; description says 3 Nos. but the house sheet builds this x2 -- CONFIRM
- 1 four-way JB, 59 saddles (len-1), 12 bends (1 per 5 m), 20 couplers (1 per 3 m)
- wire WSFFFN…L14X07 @ 117.2500/m x 60 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit None @ 280/m x 60 m (VENDOR)
- fittings: 1x JB_4WAY @ 40, 59x SADDLE @ 40, 12x BEND @ 40, 20x COUPLER @ 40
- khilli/patti/tape lumpsum 15 for a point, from the job inputs
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679201 @ 292, 2x 679501 @ 248, 2x 689007 @ 170

### row 11 - MAIN_LINE (row 10)

- description says 'cable wiring'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- cable tray stated and no conduit named -- ASK which pipe to use (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- this line names no pipe; MS used as stated for this job
- wire WSFFFN…L12X57 @ 76.0833/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit None @ 106/m x 1 m (VENDOR)
- fittings: 1x SADDLE @ 40
- khilli/patti/tape lumpsum 15 for a mains run, from the job inputs
- labour left blank for the project -- AD/AV are wired to it
