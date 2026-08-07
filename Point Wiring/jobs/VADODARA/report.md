# Point wiring calculation

- BOQ            : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/Inputs/Final Inputs/Vadodara Project Point wiring.xlsx`
- rate authority : `pricing/point-wiring-master.xlsx (derived, 20 mm conduit)`
- written        : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/jobs/VADODARA/report.md`

Every rate is read from the MasterPricingSheet by role -- none is typed. Labour is
left blank on purpose: it is a project input, and `AD`/`AV` are wired to the empty
cell so typing a figure completes them.

## Lines

| line | type | length | status | conf | sell w/o sw | sell w/ sw |
|---|---|---|---|---|---|---|
| row 19 | - | | N/A | | | |
| row 20 | - | | N/A | | | |
| 22-a) | PRIMARY | 6 m | OK | 60% | 658.31 | 970.43 |
| 22-b) | SECONDARY | 3 m | OK | 75% | 340.40 |  |
| 22-c) | TWO_WAY_LIGHT | 12 m | OK | 75% | 1,279.90 | 2,046.70 |
| 22-d) | FAN | 6 m | OK | 75% | 787.24 | 1,835.92 |
| 22-e) | SOCKET_6A_POINT | board only | OK | 75% |  |  |
| 22-f) | SOCKET_16A_POINT | board only | OK | 75% |  |  |
| 22-g) | BELL | 6 m | OK | 75% | 787.24 | 1,189.00 |
| 27 | MULTI_GANG | board only | OK | 75% |  |  |
| 33 | - | | N/A | | | |
| 33-a) | MAIN_LINE | 1 m | OK | 60% | 123.08 |  |
| 33-b) | MAIN_LINE | 1 m | OK | 60% | 153.69 |  |
| 33-c) | MAIN_LINE | 1 m | OK | 60% | 222.21 |  |
| 33-d) | MAIN_LINE | 1 m | OK | 60% | 222.21 |  |
| 36 | MATERIAL_PIPE | 1 m | OK | 60% | 142.41 |  |
| 41 | - | | N/A | | | |
| 43 | - | | N/A | | | |

## Basis, line by line

### 22-a) - PRIMARY (row 21)

- description says 'primary'
- no wire size in the line; SOP house wire 1 sq.mm assumed -- CONFIRM
- description says 6 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- 1-way 6A switch (default; 1-way unless the line says otherwise); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 5 saddles (len-1), 1 bends (1 per 5 m), 2 couplers (1 per 3 m)
- wire WSFFDN...L11X07 @ 31.6111/m x 6 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 6 m (PRECISION)
- fittings: 1x PRCB 204L @ 31.5, 5x PRBS 20 @ 8, 1x PRBL 20 @ 14.25, 2x PCR 20 L @ 6.5
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679501 @ 248, 1x 689007 @ 170

### 22-b) - SECONDARY (row 22)

- description says 'secondary'
- wire taken from the job's primary point (1 sq.mm plain FR)
- description says 3 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- secondary point looped off the primary and the line names no switch -- it is operated from the primary
- 1 four-way JB, 2 saddles (len-1), 0 bends (1 per 5 m), 1 couplers (1 per 3 m)
- wire WSFFDN...L11X07 @ 31.6111/m x 3 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 3 m (PRECISION)
- fittings: 1x PRCB 204L @ 31.5, 2x PRBS 20 @ 8, 1x PCR 20 L @ 6.5
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### 22-c) - TWO_WAY_LIGHT (row 23)

- description says 'two way light point'
- wire taken from the job's primary point (1 sq.mm plain FR)
- no length stated; 2 x the primary point (6 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m; x2 -- a two-way point is switched from both ends
- 1 four-way JB, 11 saddles (len-1), 2 bends (1 per 5 m), 4 couplers (1 per 3 m)
- wire WSFFDN...L11X07 @ 31.6111/m x 12 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 12 m (PRECISION)
- fittings: 1x PRCB 204L @ 31.5, 11x PRBS 20 @ 8, 2x PRBL 20 @ 14.25, 4x PCR 20 L @ 6.5
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679201 @ 292, 2x 679501 @ 248, 2x 689007 @ 170

### 22-d) - FAN (row 24)

- description says 'fan point'
- wire taken from the job's primary point (1 sq.mm plain FR)
- house standard item; primary point length (6 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard fan kit; 3 module(s) -> plate 3m + box 3m
- house standard item: fixed fitting kit, as typed on the team's sheet
- wire WSFFDN...L11X07 @ 31.6111/m x 6 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 6 m (PRECISION)
- fittings: 1x PRCB 204L @ 31.5, 9x PRBS 20 @ 8, 5x PRBL 20 @ 14.25, 3x PCR 20 L @ 6.5
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679240 @ 1340, 1x 679503 @ 272, 1x 689008 @ 170

### 22-e) - SOCKET_6A_POINT (row 25)

- description says '6a switch socket'
- wire taken from the job's primary point (1 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard socket 6a point kit; 3 module(s) -> plate 3m + box 3m
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679235 @ 278, 1x 679503 @ 272, 1x 689008 @ 170

### 22-f) - SOCKET_16A_POINT (row 26)

- description says '16a switch socket'
- wire taken from the job's primary point (1 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard socket 16a point kit; 3 module(s) -> plate 3m + box 3m
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679230 @ 592, 1x 679503 @ 272, 1x 689008 @ 170

### 22-g) - BELL (row 27)

- description says 'bell'
- wire taken from the job's primary point (1 sq.mm plain FR)
- house standard item; primary point length (6 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard bell kit; 1 module(s) -> plate 1m + box 1m
- house standard item: fixed fitting kit, as typed on the team's sheet
- wire WSFFDN...L11X07 @ 31.6111/m x 6 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 6 m (PRECISION)
- fittings: 1x PRCB 204L @ 31.5, 9x PRBS 20 @ 8, 5x PRBL 20 @ 14.25, 3x PCR 20 L @ 6.5
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679220 @ 326, 1x 679501 @ 248, 1x 689007 @ 170

### 27 - MULTI_GANG (row 28)

- description says '2 nos. of 5a, 6 pin sockets and 1 no. of 5/15 a socket with 1 no. of'
- wire taken from the job's primary point (1 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- devices read from the line: 2x SOCKET_6A, 1x SOCKET_16A, 1x SWITCH_16A; 7 module(s) -> plate 8m + box 8m
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679235 @ 278, 1x 679230 @ 592, 1x 679211 @ 468, 1x 679508 @ 576, 1x 689042 @ 416

### 33-a) - MAIN_LINE (row 30)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- earth priced at its own 1 sq.mm, not the phase size
- description states the runs separately: 2 x 1.5 sq.mm phase/neutral + 1 x 1 sq.mm earth
- no length stated; SOP house default 1 m
- description says PVC, PVC LMS (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- wire WSFFDN...L11X57 @ 46.1111/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 20 @ 8
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### 33-b) - MAIN_LINE (row 31)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- earth priced at its own 1 sq.mm, not the phase size
- description states the runs separately: 2 x 2.5 sq.mm phase/neutral + 1 x 1 sq.mm earth
- no length stated; SOP house default 1 m
- description says PVC, PVC LMS (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- wire WSFFDN...L12X57 @ 73.1111/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 20 @ 8
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### 33-c) - MAIN_LINE (row 32)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- earth priced at its own 2.5 sq.mm, not the phase size
- description states the runs separately: 2 x 4 sq.mm phase/neutral + 1 x 2.5 sq.mm earth
- no length stated; SOP house default 1 m
- description says PVC, PVC LMS (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- wire WSFFDN...L14X07 @ 112.7778/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 20 @ 8
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### 33-d) - MAIN_LINE (row 33)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- earth priced at its own 2.5 sq.mm, not the phase size
- description states the runs separately: 4 x 4 sq.mm phase/neutral + 1 x 2.5 sq.mm earth
- no length stated; SOP house default 1 m
- description says PVC, PVC LMS (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- description states 5 conductors; the grid has three conductor columns, so it is priced as three
- wire WSFFDN...L14X07 @ 112.7778/m x 1 m x 5 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 20 @ 8
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### 36 - MATERIAL_PIPE (row 34)

- description says '20mm pipe'
- wire taken from the job's primary point (1 sq.mm plain FR)
- no length stated; SOP house default 1 m
- conduit type not stated; house standard, PVC LMS
- material pipe carries no switch of its own
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- wire WSFFDN...L11X07 @ 31.6111/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 20L @ 23.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 20 @ 8, 1x PRCB 201L @ 26.5
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it
