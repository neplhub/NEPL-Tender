# Point wiring calculation

- BOQ            : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/Inputs/Calculation sheet for point wiring - BOQ.xlsx`
- rate authority : `pricing/point-wiring-master.xlsx (derived, 25 mm conduit)`
- written        : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/jobs/DEMO/report.md`

Every rate is read from the MasterPricingSheet by role -- none is typed. Labour is
left blank on purpose: it is a project input, and `AD`/`AV` are wired to the empty
cell so typing a figure completes them.

## Lines

| line | type | length | status | conf | sell w/o sw | sell w/ sw |
|---|---|---|---|---|---|---|
| row 19 | - | | N/A | | | |
| L-3 | PRIMARY | 30 m | OK | 75% | 5,966.75 | 6,350.15 |
| L-4 | PRIMARY | 16 m | OK | 75% | 3,209.56 | 3,592.96 |
| L-5 | SECONDARY | 12 m | OK | 75% | 2,408.05 | 2,791.45 |
| L-6 | SWITCHBOARD | 60 m | OK | 70% | 16,078.45 | 16,845.25 |
| not in boq | FAN | 30 m | OK | 75% | 5,589.76 | 6,638.44 |
| row 26 | BELL | 30 m | OK | 75% | 5,589.76 | 5,991.52 |
| row 27 | EXHAUST_FAN | 30 m | OK | 75% | 5,589.76 | 6,064.96 |
| row 28 | AC | 30 m | OK | 75% | 5,966.75 | 6,650.39 |
| row 30 | - | | N/A | | | |
| L-1&2 | MAIN_LINE | 1 m | OK | 60% | 197.13 |  |

## Basis, line by line

### L-3 - PRIMARY (row 20)

- description says 'point wiring'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire
- description says 25-30 m; upper bound taken
- description asks for 25 mm MS conduit; no price list exists for metal conduit, so PVC LMS is quoted
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 29 saddles (len-1), 6 bends (1 per 5 m), 10 couplers (1 per 3 m)
- wire WSFFFN…L12X57 @ 76.0833/m x 30 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 30 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 29x PRBS 25 @ 10, 6x PRBL 25 @ 23.25, 10x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679201 @ 292, 1x 679501 @ 248, 1x 689007 @ 170

### L-4 - PRIMARY (row 21)

- description says 'point wiring'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire
- description says 12-16 m; upper bound taken
- description asks for 25 mm MS conduit; no price list exists for metal conduit, so PVC LMS is quoted
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 15 saddles (len-1), 3 bends (1 per 5 m), 6 couplers (1 per 3 m)
- wire WSFFFN…L12X57 @ 76.0833/m x 16 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 16 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 15x PRBS 25 @ 10, 3x PRBL 25 @ 23.25, 6x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679201 @ 292, 1x 679501 @ 248, 1x 689007 @ 170

### L-5 - SECONDARY (row 22)

- description says 'secondary'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire
- description says 10-12 m; upper bound taken
- description asks for 25 mm MS conduit; no price list exists for metal conduit, so PVC LMS is quoted
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 11 saddles (len-1), 2 bends (1 per 5 m), 4 couplers (1 per 3 m)
- wire WSFFFN…L12X57 @ 76.0833/m x 12 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 12 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 11x PRBS 25 @ 10, 2x PRBL 25 @ 23.25, 4x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679201 @ 292, 1x 679501 @ 248, 1x 689007 @ 170

### L-6 - SWITCHBOARD (row 23)

- description says 'sitc'
- description says 4 sq.mm FRLS; 3 conductors pulled as single-core wire
- no length stated; 2 x the primary point (30 m)
- description asks for 25 mm GI conduit; no price list exists for metal conduit, so PVC LMS is quoted
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m; x2 -- a two-way point is switched from both ends; description says 3 Nos. but the house sheet builds this x2 -- CONFIRM
- 1 four-way JB, 59 saddles (len-1), 12 bends (1 per 5 m), 20 couplers (1 per 3 m)
- wire WSFFFN…L14X07 @ 117.2500/m x 60 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 60 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 59x PRBS 25 @ 10, 12x PRBL 25 @ 23.25, 20x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679201 @ 292, 2x 679501 @ 248, 2x 689007 @ 170

### not in boq - FAN (row 24)

- description says 'fan point'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- house standard item; primary point length (30 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard fan kit; 3 module(s) -> plate 3m + box 3m
- house standard item: fixed fitting kit, as typed on the team's sheet
- wire WSFFFN…L12X57 @ 76.0833/m x 30 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 30 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 9x PRBS 25 @ 10, 5x PRBL 25 @ 23.25, 3x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679240 @ 1340, 1x 679503 @ 272, 1x 689008 @ 170

### row 26 - BELL (row 25)

- description says 'bell'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- house standard item; primary point length (30 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard bell kit; 1 module(s) -> plate 1m + box 1m
- house standard item: fixed fitting kit, as typed on the team's sheet
- wire WSFFFN…L12X57 @ 76.0833/m x 30 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 30 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 9x PRBS 25 @ 10, 5x PRBL 25 @ 23.25, 3x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679220 @ 326, 1x 679501 @ 248, 1x 689007 @ 170

### row 27 - EXHAUST_FAN (row 26)

- description says 'exhaust'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- house standard item; primary point length (30 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard exhaust fan kit; 3 module(s) -> plate 3m + box 3m
- house standard item: fixed fitting kit, as typed on the team's sheet
- wire WSFFFN…L12X57 @ 76.0833/m x 30 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 30 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 9x PRBS 25 @ 10, 5x PRBL 25 @ 23.25, 3x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679235 @ 278, 1x 679503 @ 272, 1x 689008 @ 170

### row 28 - AC (row 27)

- description says 'a.c. point'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- house standard item; primary point length (30 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard ac kit; 2 module(s) -> plate 2m + box 3m
- 1 four-way JB, 29 saddles (len-1), 6 bends (1 per 5 m), 10 couplers (1 per 3 m)
- wire WSFFFN…L12X57 @ 76.0833/m x 30 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 30 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 29x PRBS 25 @ 10, 6x PRBL 25 @ 23.25, 10x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679214 @ 838, 1x 679502 @ 258, 1x 689008 @ 170

### L-1&2 - MAIN_LINE (row 29)

- description says 'cable wiring'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire
- no length stated; SOP house default 1 m
- cable tray stated; conduit priced as the house standard, PVC LMS (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- wire WSFFFN…L12X57 @ 76.0833/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it
