# Point wiring calculation

- BOQ            : `D:/Agentic AI Tools/Demos/NE Electrical/tenders/categorized/Cables/Point-Wiring-Calculation.xlsx`
- rate authority : `approved item list (undated), priced from D:\Agentic AI Tools\Demos\NE Electrical\pricing\point-wiring-master.xlsx`
- written        : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/jobs/100TPM/report.md`

Every rate is read by role from the rate source named above -- none is typed. Where
that source is an approved item list, each part is the one signed off, and any part
the picker would choose differently today is reported as drift, never swapped in
silently.

Labour is left blank on purpose: it is a project input, and `AD`/`AV` are wired to
the empty cell so typing a figure completes them.

## Lines

| line | type | length | status | conf | sell w/o sw | sell w/ sw |
|---|---|---|---|---|---|---|
| 8 | - | | N/A | | | |
| row 2 | - | | N/A | | | |
| row 3 | - | | N/A | | | |
| 8.1 | - | | N/A | | | |
| row 5 | - | | N/A | | | |
| row 6 | - | | N/A | | | |
| row 7 | - | | N/A | | | |
| 8.1.1 | - | | N/A | | | |
| a | PRIMARY | 25 m | OK | 85% | 10,960.29 |  |
| b | PRIMARY | 10 m | OK | 85% | 4,415.86 |  |
| c | SECONDARY | 5 m | OK | 85% | 2,230.79 |  |
| 8.2 | - | | N/A | | | |
| row 14 | - | | N/A | | | |
| row 15 | - | | N/A | | | |
| row 16 | - | | N/A | | | |
| 8.2.1 | - | | N/A | | | |
| 8.2.1.1 | MULTI_GANG | board only | OK | 80% |  | 386.64 |
| 8.2.1.2 | MULTI_GANG | board only | OK | 80% |  | 644.76 |
| 8.2.1.3 | MULTI_GANG | board only | OK | 80% |  | 905.04 |
| 8.2.1.4 | MULTI_GANG | board only | OK | 80% |  | 1,175.04 |
| 8.2.1.5 | MULTI_GANG | board only | OK | 80% |  | 459.00 |
| 8.2.1.6 | MULTI_GANG | board only | OK | 80% |  | 803.52 |
| 8.2.1.7 | MULTI_GANG | board only | OK | 80% |  | 719.28 |
| 8.2.1.8 | MULTI_GANG | board only | OK | 80% |  | 1,176.12 |
| 8.2.1.9 | MULTI_GANG | board only | OK | 80% |  | 989.28 |
| 8.2.1.10 | MULTI_GANG | board only | OK | 80% |  | 1,428.84 |
| 8.2.1.11 | MULTI_GANG | board only | OK | 80% |  | 1,123.20 |
| 8.2.1.17 | MULTI_GANG | board only | OK | 80% |  | 1,393.20 |
| 8.2.1.18 | MULTI_GANG | board only | OK | 80% |  | 2,516.40 |
| 8.2.2 | - | | N/A | | | |
| 8.2.2.1 | MULTI_GANG | board only | OK | 80% |  | 386.64 |
| 8.2.2.2 | MULTI_GANG | board only | OK | 80% |  | 644.76 |
| 8.2.2.3 | MULTI_GANG | board only | OK | 80% |  | 905.04 |
| 8.2.2.4 | MULTI_GANG | board only | OK | 80% |  | 459.00 |
| 8.2.2.5 | MULTI_GANG | board only | OK | 80% |  | 803.52 |
| 8.2.2.6 | MULTI_GANG | board only | OK | 80% |  | 719.28 |
| 8.2.2.7 | MULTI_GANG | board only | OK | 80% |  | 1,176.12 |
| 8.2.2.8 | MULTI_GANG | board only | OK | 80% |  | 989.28 |
| 8.2.2.9 | MULTI_GANG | board only | OK | 80% |  | 1,428.84 |
| 8.2.2.10 | MULTI_GANG | board only | REVIEW | 80% |  |  |
| 8.2.2.11 | MULTI_GANG | board only | REVIEW | 80% |  |  |
| 8.2.2.12 | MULTI_GANG | board only | REVIEW | 80% |  |  |
| 8.2.2.13 | MULTI_GANG | board only | OK | 80% |  | 629.64 |
| 8.2.3 | - | | N/A | | | |
| row 48 | - | | N/A | | | |
| 8.2.3.1 | MATERIAL_BOX | board only | OK | 90% |  | 91.80 |
| 8.2.3.2 | MATERIAL_BOX | board only | OK | 90% |  | 91.80 |
| 8.2.3.3 | MATERIAL_BOX | board only | OK | 90% |  | 122.04 |
| 8.2.3.4 | MATERIAL_BOX | board only | OK | 90% |  | 193.32 |
| 8.3 | - | | N/A | | | |
| row 55 | - | | N/A | | | |
| row 56 | - | | N/A | | | |
| 8.3.1 | MATERIAL_WIRE | 1 m | OK | 85% | 42.25 |  |
| 8.3.2 | MATERIAL_WIRE | 1 m | OK | 85% | 58.14 |  |
| 8.3.3 | MATERIAL_WIRE | 1 m | OK | 85% | 81.48 |  |
| 8.4 | - | | N/A | | | |
| row 62 | - | | N/A | | | |
| 8.4.1 | MATERIAL_PIPE | 1 m | REVIEW | 90% | 71.36 |  |
| 8.4.2 | MATERIAL_PIPE | 1 m | OK | 90% | 503.36 |  |
| 8.5 | - | | N/A | | | |
| 8.5.1 | MATERIAL_PIPE | 1 m | REVIEW | 90% |  |  |
| 8.5.2 | MATERIAL_PIPE | 1 m | OK | 90% | 159.11 |  |
| 8.6 | - | | N/A | | | |
| row 71 | - | | N/A | | | |
| row 72 | - | | N/A | | | |
| 8.6.1 | MATERIAL_PIPE | 1 m | OK | 90% | 117.60 |  |
| 8.6.2 | MATERIAL_PIPE | 1 m | OK | 90% | 134.14 |  |
| 8.7 | - | | N/A | | | |
| row 77 | - | | N/A | | | |
| 8.7.1 | MATERIAL_PIPE | 1 m | REVIEW | 90% |  |  |
| 8.7.2 | MATERIAL_PIPE | 1 m | OK | 90% | 50.10 |  |

## Basis, line by line

### a - PRIMARY (row 12)

- description says 'circuit point'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire (conductor count not stated, 3 assumed)
- description says 25 m
- this line names no conduit -- ASK which pipe to use (size not stated, 25 mm assumed)
- 1-way 6A switch (default; 1-way unless the line says otherwise); 1 module(s) -> plate 1m + box 1m; the scope states switchboards and their switches are NOT part of the point rate, so no switch, plate or box is priced here -- the boards are their own lines
- 1 four-way JB, 24 saddles (len-1), 5 bends (1 per 5 m), 8 couplers (1 per 3 m)
- this line names no pipe; MS used as stated for this job
- section heading states MS conduit
- wire WSFFFN…L12X57 @ 76.0833/m x 25 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PMSC 25 @ 210/m x 25 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 24x PRBS 25 @ 10, 5x PRBL 25 @ 23.25, 8x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### b - PRIMARY (row 13)

- description says 'primary'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire (conductor count not stated, 3 assumed)
- description says 10 m
- this line names no conduit -- ASK which pipe to use (size not stated, 25 mm assumed)
- 1-way 6A switch (default; 1-way unless the line says otherwise); 1 module(s) -> plate 1m + box 1m; the scope states switchboards and their switches are NOT part of the point rate, so no switch, plate or box is priced here -- the boards are their own lines
- 1 four-way JB, 9 saddles (len-1), 2 bends (1 per 5 m), 3 couplers (1 per 3 m)
- this line names no pipe; MS used as stated for this job
- section heading states MS conduit
- wire WSFFFN…L12X57 @ 76.0833/m x 10 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PMSC 25 @ 210/m x 10 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 9x PRBS 25 @ 10, 2x PRBL 25 @ 23.25, 3x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### c - SECONDARY (row 14)

- description says 'secondary'
- description says 2.5 sq.mm FRLS; 3 conductors pulled as single-core wire (conductor count not stated, 3 assumed)
- description says 5 m
- this line names no conduit -- ASK which pipe to use (size not stated, 25 mm assumed)
- secondary point looped off the primary and the line names no switch -- it is operated from the primary
- 1 four-way JB, 4 saddles (len-1), 1 bends (1 per 5 m), 1 couplers (1 per 3 m)
- this line names no pipe; MS used as stated for this job
- section heading states MS conduit
- wire WSFFFN…L12X57 @ 76.0833/m x 5 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PMSC 25 @ 210/m x 5 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 4x PRBS 25 @ 10, 1x PRBL 25 @ 23.25, 1x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### 8.2.1.1 - MULTI_GANG (row 20)

- description says '1 no. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SWITCH_16A; 1 module(s) -> plate 1m + box 1m; the section states the board is supplied WITHOUT its back box, so no BOX_1M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679501 @ 248
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.2 - MULTI_GANG (row 21)

- description says '2 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SWITCH_16A; 2 module(s) -> plate 2m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679211 @ 468, 1x 679502 @ 258
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.3 - MULTI_GANG (row 22)

- description says '3 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 3x SWITCH_16A; 3 module(s) -> plate 3m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 3x 679211 @ 468, 1x 679503 @ 272
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.4 - MULTI_GANG (row 23)

- description says '4 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 4x SWITCH_16A; 4 module(s) -> plate 4m + box 4m; the section states the board is supplied WITHOUT its back box, so no BOX_4M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 4x 679211 @ 468, 1x 679504 @ 304
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.5 - MULTI_GANG (row 24)

- description says '1 no. 6/16 a, 230 v 6 pin socket with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SOCKET_16A; 2 module(s) -> plate 2m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679230 @ 592, 1x 679502 @ 258
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.6 - MULTI_GANG (row 25)

- description says '2 nos. 6/16 a, 230 v 6 pin socket with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SOCKET_16A; 4 module(s) -> plate 4m + box 4m; the section states the board is supplied WITHOUT its back box, so no BOX_4M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679230 @ 592, 1x 679504 @ 304
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.7 - MULTI_GANG (row 26)

- description says '1 no. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SWITCH_16A, 1x SOCKET_16A; 3 module(s) -> plate 3m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679230 @ 592, 1x 679503 @ 272
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.8 - MULTI_GANG (row 27)

- description says '1 no. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SWITCH_16A, 2x SOCKET_16A; 5 module(s) -> plate 6m + box 6m; the section states the board is supplied WITHOUT its back box, so no BOX_6M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 2x 679230 @ 592, 1x 679506 @ 526
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.9 - MULTI_GANG (row 28)

- description says '2 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SWITCH_16A, 1x SOCKET_16A; 4 module(s) -> plate 4m + box 4m; the section states the board is supplied WITHOUT its back box, so no BOX_4M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679211 @ 468, 1x 679230 @ 592, 1x 679504 @ 304
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.10 - MULTI_GANG (row 29)

- description says '2 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SWITCH_16A, 2x SOCKET_16A; 6 module(s) -> plate 6m + box 6m; the section states the board is supplied WITHOUT its back box, so no BOX_6M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679211 @ 468, 2x 679230 @ 592, 1x 679506 @ 526
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.11 - MULTI_GANG (row 30)

- description says '1 no. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SWITCH_16A, 1x FAN_REGULATOR; 3 module(s) -> plate 3m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679240 @ 1340, 1x 679503 @ 272
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.17 - MULTI_GANG (row 31)

- description says '2 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SWITCH_16A, 1x FAN_REGULATOR; 4 module(s) -> plate 4m + box 4m; the section states the board is supplied WITHOUT its back box, so no BOX_4M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679211 @ 468, 1x 679240 @ 1340, 1x 679504 @ 304
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.1.18 - MULTI_GANG (row 32)

- description says '3 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 3x SWITCH_16A, 2x FAN_REGULATOR; 7 module(s) -> plate 8m + box 8m; the section states the board is supplied WITHOUT its back box, so no BOX_8M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 3x 679211 @ 468, 2x 679240 @ 1340, 1x 679508 @ 576
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.2.1 - MULTI_GANG (row 34)

- description says '1 no. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SWITCH_16A; 1 module(s) -> plate 1m + box 1m; the section states the board is supplied WITHOUT its back box, so no BOX_1M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679501 @ 248
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.2 - MULTI_GANG (row 35)

- description says '2 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SWITCH_16A; 2 module(s) -> plate 2m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679211 @ 468, 1x 679502 @ 258
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.3 - MULTI_GANG (row 36)

- description says '3 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 3x SWITCH_16A; 3 module(s) -> plate 3m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 3x 679211 @ 468, 1x 679503 @ 272
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.4 - MULTI_GANG (row 37)

- description says '1 no. 6/16 a, 230 v 6 pin socket with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SOCKET_16A; 2 module(s) -> plate 2m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679230 @ 592, 1x 679502 @ 258
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.5 - MULTI_GANG (row 38)

- description says '2 nos. 6/16 a, 230 v 6 pin socket with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SOCKET_16A; 4 module(s) -> plate 4m + box 4m; the section states the board is supplied WITHOUT its back box, so no BOX_4M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679230 @ 592, 1x 679504 @ 304
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.6 - MULTI_GANG (row 39)

- description says '1 no. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SWITCH_16A, 1x SOCKET_16A; 3 module(s) -> plate 3m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679230 @ 592, 1x 679503 @ 272
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.7 - MULTI_GANG (row 40)

- description says '1 no. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SWITCH_16A, 2x SOCKET_16A; 5 module(s) -> plate 6m + box 6m; the section states the board is supplied WITHOUT its back box, so no BOX_6M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 2x 679230 @ 592, 1x 679506 @ 526
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.8 - MULTI_GANG (row 41)

- description says '2 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SWITCH_16A, 1x SOCKET_16A; 4 module(s) -> plate 4m + box 4m; the section states the board is supplied WITHOUT its back box, so no BOX_4M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679211 @ 468, 1x 679230 @ 592, 1x 679504 @ 304
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.9 - MULTI_GANG (row 42)

- description says '2 nos. 6/16 a, 230 v single pole modular type switch with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 2x SWITCH_16A, 2x SOCKET_16A; 6 module(s) -> plate 6m + box 6m; the section states the board is supplied WITHOUT its back box, so no BOX_6M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679211 @ 468, 2x 679230 @ 592, 1x 679506 @ 526
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.2.10 - MULTI_GANG (row 43)

- description says '1 no. 25a, 230v dp modular type mcb with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x MCB_DP_25A; 2 module(s) -> plate 2m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price
- **REVIEW:** switch kit: MCB_DP_25A has no price list and no vendor rate was supplied -- raise a vendor inquiry

### 8.2.2.11 - MULTI_GANG (row 44)

- description says '1 no. 25a, 230v dp modular type mcb with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x MCB_DP_25A, 1x SOCKET_25A; 5 module(s) -> plate 6m + box 6m; the section states the board is supplied WITHOUT its back box, so no BOX_6M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price
- **REVIEW:** switch kit: MCB_DP_25A has no price list and no vendor rate was supplied -- raise a vendor inquiry
- **REVIEW:** switch kit: SOCKET_25A has no price list and no vendor rate was supplied -- raise a vendor inquiry

### 8.2.2.12 - MULTI_GANG (row 45)

- description says '1 no 25a 3 pin socket. modular type with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SOCKET_25A; 3 module(s) -> plate 3m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price
- **REVIEW:** switch kit: SOCKET_25A has no price list and no vendor rate was supplied -- raise a vendor inquiry

### 8.2.2.13 - MULTI_GANG (row 46)

- description says '1no. 16a modular 1 way switch & 1no. 16a modular 2 way switch in metal box with press fit type front plate'
- wire taken from the job's primary point (2.5 sq.mm FRLS)
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- devices read from the line: 1x SWITCH_16A, 1x SWITCH_16A_2WAY; 2 module(s) -> plate 2m + box 3m; the section states the board is supplied WITHOUT its back box, so no BOX_3M is priced here -- the boxes are their own lines
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679210 @ 440, 1x 679502 @ 258
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable
- the BOQ asks for a SS front plate and the price book carries only the standard white one; priced on the standard plate -- CONFIRM, a SS plate is a different part at a different price

### 8.2.3.1 - MATERIAL_BOX (row 49)

- the block heading states material box; this line states only the conductors
- back box only -- this line buys a box, not wire
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- 2 module back box; the range has no 2M box, so the 3M one is quoted -- the same snap-up a board's box uses
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 689008 @ 170
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.3.2 - MATERIAL_BOX (row 50)

- the block heading states material box; this line states only the conductors
- back box only -- this line buys a box, not wire
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- 3 module back box
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 689008 @ 170
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.3.3 - MATERIAL_BOX (row 51)

- the block heading states material box; this line states only the conductors
- back box only -- this line buys a box, not wire
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- 4 module back box
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 689009 @ 226
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.2.3.4 - MATERIAL_BOX (row 52)

- the block heading states material box; this line states only the conductors
- back box only -- this line buys a box, not wire
- board only -- the line states no run length
- no conduit on this line -- a board buys no pipe, so none is asked for
- 6 module back box
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- no conduit fittings on this line
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 689010 @ 358
- the BOQ asks for WIPRO NORTH WEST and there is no price list for it; priced on LEGRAND instead -- CONFIRM the make is acceptable

### 8.3.1 - MATERIAL_WIRE (row 56)

- description says '1.5 sqmm wires'
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- description says 1.5 sq.mm plain FR; 3 conductors pulled as single-core wire (conductor count not stated, 3 assumed)
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- no conduit on this line -- a wire line buys no pipe, so none is asked for
- wire by the metre -- no switch, plate or box on this line
- wire only -- the conduit and its fittings are priced on their own lines
- wire by the metre: ONE conductor, not three -- the BOQ's quantity is already the total metres of single-core wire
- wire WSFFFN…L11X57 @ 48.0556/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- no conduit fittings on this line
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- the BOQ asks for POLYCAB / AVOCAB / KEI and there is no price list for it; priced on HAVELLS instead -- CONFIRM the make is acceptable

### 8.3.2 - MATERIAL_WIRE (row 57)

- description says '2.5 sqmm wires'
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- description says 2.5 sq.mm plain FR; 3 conductors pulled as single-core wire (conductor count not stated, 3 assumed)
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- no conduit on this line -- a wire line buys no pipe, so none is asked for
- wire by the metre -- no switch, plate or box on this line
- wire only -- the conduit and its fittings are priced on their own lines
- wire by the metre: ONE conductor, not three -- the BOQ's quantity is already the total metres of single-core wire
- wire WSFFFN…L12X57 @ 76.0833/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- no conduit fittings on this line
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- the BOQ asks for POLYCAB / AVOCAB / KEI and there is no price list for it; priced on HAVELLS instead -- CONFIRM the make is acceptable

### 8.3.3 - MATERIAL_WIRE (row 58)

- description says '4 sqmm wires'
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- description says 4 sq.mm plain FR; 3 conductors pulled as single-core wire (conductor count not stated, 3 assumed)
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- no conduit on this line -- a wire line buys no pipe, so none is asked for
- wire by the metre -- no switch, plate or box on this line
- wire only -- the conduit and its fittings are priced on their own lines
- wire by the metre: ONE conductor, not three -- the BOQ's quantity is already the total metres of single-core wire
- wire WSFFFN…L14X07 @ 117.2500/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- no conduit fittings on this line
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- the BOQ asks for POLYCAB / AVOCAB / KEI and there is no price list for it; priced on HAVELLS instead -- CONFIRM the make is acceptable

### 8.4.1 - MATERIAL_PIPE (row 61)

- the block heading states material pipe; this line states only the conductors
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- this line names no conduit -- ASK which pipe to use
- pipe by the metre -- no switch, plate or box on this line
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- this line names no pipe; GI used as stated for this job
- section heading states GI conduit
- fittings: 1x PRBS 25 @ 10, 1x PRCB 251L @ 31.75
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- **REVIEW:** conduit: PIPE_GI_19 has no price list and no vendor rate was supplied -- raise a vendor inquiry

### 8.4.2 - MATERIAL_PIPE (row 62)

- the block heading states material pipe; this line states only the conductors
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- this line names no conduit -- ASK which pipe to use
- pipe by the metre -- no switch, plate or box on this line
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- this line names no pipe; GI used as stated for this job
- section heading states GI conduit
- conduit PGIC 25 @ 320/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10, 1x PRCB 251L @ 31.75
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### 8.5.1 - MATERIAL_PIPE (row 64)

- the block heading states material pipe; this line states only the conductors
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- this line names no conduit -- ASK which pipe to use
- pipe by the metre -- no switch, plate or box on this line
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- this line names no pipe; FLEX_GI used as stated for this job
- flexible conduit by the metre -- no saddles or junction boxes; the BOQ lists conduit accessories for its rigid sections only
- section heading states GI flexible conduit
- no conduit fittings on this line
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- **REVIEW:** conduit: PIPE_FLEX_GI_19 has no price list and no vendor rate was supplied -- raise a vendor inquiry

### 8.5.2 - MATERIAL_PIPE (row 65)

- the block heading states material pipe; this line states only the conductors
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- this line names no conduit -- ASK which pipe to use
- pipe by the metre -- no switch, plate or box on this line
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- this line names no pipe; FLEX_GI used as stated for this job
- flexible conduit by the metre -- no saddles or junction boxes; the BOQ lists conduit accessories for its rigid sections only
- section heading states GI flexible conduit
- conduit PGIFC 25 @ 106.75/m x 1 m (PRECISION)
- no conduit fittings on this line
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### 8.6.1 - MATERIAL_PIPE (row 69)

- the block heading states material pipe; this line states only the conductors
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- this line names no conduit -- ASK which pipe to use
- pipe by the metre -- no switch, plate or box on this line
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- this line names no pipe; HMS used as stated for this job
- section heading says 'heavy duty', which is the HMS PVC conduit
- conduit PRCS 19H @ 34.25/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10, 1x PRCB 251L @ 31.75
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### 8.6.2 - MATERIAL_PIPE (row 70)

- the block heading states material pipe; this line states only the conductors
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- this line names no conduit -- ASK which pipe to use
- pipe by the metre -- no switch, plate or box on this line
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- this line names no pipe; HMS used as stated for this job
- section heading says 'heavy duty', which is the HMS PVC conduit
- conduit PRCS 25H @ 46.5/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10, 1x PRCB 251L @ 31.75
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### 8.7.1 - MATERIAL_PIPE (row 73)

- the block heading states material pipe; this line states only the conductors
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- this line names no conduit -- ASK which pipe to use
- pipe by the metre -- no switch, plate or box on this line
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- this line names no pipe; FLEX_PVC used as stated for this job
- flexible conduit by the metre -- no saddles or junction boxes; the BOQ lists conduit accessories for its rigid sections only
- section heading states PVC flexible conduit
- no conduit fittings on this line
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- **REVIEW:** conduit: PIPE_FLEX_PVC_19 has no price list and no vendor rate was supplied -- raise a vendor inquiry

### 8.7.2 - MATERIAL_PIPE (row 74)

- the block heading states material pipe; this line states only the conductors
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- this line names no conduit -- ASK which pipe to use
- pipe by the metre -- no switch, plate or box on this line
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- this line names no pipe; FLEX_PVC used as stated for this job
- flexible conduit by the metre -- no saddles or junction boxes; the BOQ lists conduit accessories for its rigid sections only
- section heading states PVC flexible conduit
- conduit PCCL 25 @ 26/m x 1 m (PRECISION)
- no conduit fittings on this line
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

## Rate-table problems

- MCB_DP_25A: MCB_DP_25A has no price list and no vendor rate was supplied -- raise a vendor inquiry
- SOCKET_25A: SOCKET_25A has no price list and no vendor rate was supplied -- raise a vendor inquiry
- PIPE_FLEX_GI_19: PIPE_FLEX_GI_19 has no price list and no vendor rate was supplied -- raise a vendor inquiry
- PIPE_FLEX_PVC_19: PIPE_FLEX_PVC_19 has no price list and no vendor rate was supplied -- raise a vendor inquiry
- PIPE_GI_19: PIPE_GI_19 has no price list and no vendor rate was supplied -- raise a vendor inquiry
