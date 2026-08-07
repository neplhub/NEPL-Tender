# Point wiring calculation

- BOQ            : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/Inputs/Final Inputs/Calculation sheet for point wiring_PPMH.xlsx`
- rate authority : `pricing/point-wiring-master.xlsx (derived, 25 mm conduit)`
- written        : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/jobs/PPMH/report.md`

Every rate is read from the MasterPricingSheet by role -- none is typed. Labour is
left blank on purpose: it is a project input, and `AD`/`AV` are wired to the empty
cell so typing a figure completes them.

## Lines

| line | type | length | status | conf | sell w/o sw | sell w/ sw |
|---|---|---|---|---|---|---|
| row 19 | - | | N/A | | | |
| H.1.1 | PRIMARY | 7.5 m | OK | 75% | 796.78 | 1,108.90 |
| H.1.2 | SECONDARY | 4 m | OK | 75% | 432.97 |  |
| H.1.3 | PRIMARY | 10 m | OK | 75% | 1,062.12 | 1,374.24 |
| H.1.4 | SECONDARY | 5 m | OK | 75% | 554.32 |  |
| H.1.5 | TWO_WAY_LIGHT | 15 m | OK | 75% | 1,554.13 | 2,320.93 |
| H.1.6 | FAN | 7.5 m | OK | 75% | 949.33 | 1,998.01 |
| H.1.7 | SOCKET_6A_POINT | board only | OK | 75% |  |  |
| H.1.8 | SOCKET_6A_POINT | board only | OK | 75% |  |  |
| H.1.9 | SOCKET_16A_POINT | board only | OK | 75% |  |  |
| H.1.11 | DATA_OUTLET | board only | OK | 75% |  |  |
| H.1.12 | DATA_OUTLET | board only | OK | 75% |  |  |
| H.8.1 | MAIN_LINE | 1 m | OK | 60% | 99.96 |  |
| H.8.2 | MAIN_LINE | 1 m | OK | 60% | 113.87 |  |
| H.8.3 | MAIN_LINE | 1 m | OK | 60% | 134.55 |  |
| I.2.1 | COMPUTER_BOARD | board only | OK | 75% |  |  |
| H.9.1 | MATERIAL_PIPE | 1 m | OK | 60% | 142.83 |  |
| H.9.2 | MATERIAL_PIPE | 1 m | OK | 60% | 142.83 |  |
| H.9.3 | MATERIAL_PIPE | 1 m | OK | 60% | 142.83 |  |

## Basis, line by line

### H.1.1 - PRIMARY (row 20)

- description says 'primary'
- description says 1.5 sq.mm plain FR; 3 conductors pulled as single-core wire (conductor count not stated, 3 assumed)
- description says 7.5 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- 1-way 6A switch (default; 1-way unless the line says otherwise); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 7 saddles (len-1), 1 bends (1 per 5 m), 3 couplers (1 per 3 m)
- wire None @ 18.9600/m x 7.5 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 7.5 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 7x PRBS 25 @ 10, 1x PRBL 25 @ 23.25, 3x PCR 25 @ 8
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679501 @ 248, 1x 689007 @ 170

### H.1.2 - SECONDARY (row 21)

- description says 'secondary'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- description says 4 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- secondary point looped off the primary and the line names no switch -- it is operated from the primary
- 1 four-way JB, 3 saddles (len-1), 0 bends (1 per 5 m), 2 couplers (1 per 3 m)
- wire None @ 18.9600/m x 4 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 4 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 3x PRBS 25 @ 10, 2x PCR 25 @ 8
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### H.1.3 - PRIMARY (row 22)

- description says 'primary'
- description says 1.5 sq.mm plain FR; 3 conductors pulled as single-core wire (conductor count not stated, 3 assumed)
- description says 10 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- 1-way 6A switch (default; 1-way unless the line says otherwise); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 9 saddles (len-1), 2 bends (1 per 5 m), 4 couplers (1 per 3 m)
- wire None @ 18.9600/m x 10 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 10 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 9x PRBS 25 @ 10, 2x PRBL 25 @ 23.25, 4x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679501 @ 248, 1x 689007 @ 170

### H.1.4 - SECONDARY (row 23)

- description says 'secondary'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- description says 5 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- secondary point looped off the primary and the line names no switch -- it is operated from the primary
- 1 four-way JB, 4 saddles (len-1), 1 bends (1 per 5 m), 2 couplers (1 per 3 m)
- wire None @ 18.9600/m x 5 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 5 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 4x PRBS 25 @ 10, 1x PRBL 25 @ 23.25, 2x PCR 25 @ 8
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### H.1.5 - TWO_WAY_LIGHT (row 24)

- description says 'two-way light point'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- no length stated; 2 x the primary point (7.5 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m; x2 -- a two-way point is switched from both ends
- 1 four-way JB, 14 saddles (len-1), 3 bends (1 per 5 m), 5 couplers (1 per 3 m)
- wire None @ 18.9600/m x 15 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 15 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 14x PRBS 25 @ 10, 3x PRBL 25 @ 23.25, 5x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 (run of 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679201 @ 292, 2x 679501 @ 248, 2x 689007 @ 170

### H.1.6 - FAN (row 25)

- description says 'fan point'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- house standard item; primary point length (7.5 m)
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard fan kit; 3 module(s) -> plate 3m + box 3m
- house standard item: fixed fitting kit, as typed on the team's sheet
- wire None @ 18.9600/m x 7.5 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 7.5 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 9x PRBS 25 @ 10, 5x PRBL 25 @ 23.25, 3x PCR 25 @ 8
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679240 @ 1340, 1x 679503 @ 272, 1x 689008 @ 170

### H.1.7 - SOCKET_6A_POINT (row 26)

- description says '6a switch socket'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard socket 6a point kit; 3 module(s) -> plate 3m + box 3m
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679235 @ 278, 1x 679503 @ 272, 1x 689008 @ 170

### H.1.8 - SOCKET_6A_POINT (row 27)

- description says '6a switch socket'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- devices mounted on SEPARATE boards -- each sized on its own, not combined into one plate
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679235 @ 278, 1x 679501 @ 248, 1x 689007 @ 170, 1x 679502 @ 258, 1x 689008 @ 170

### H.1.9 - SOCKET_16A_POINT (row 28)

- description says '16a switch socket'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard socket 16a point kit; 3 module(s) -> plate 3m + box 3m
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679230 @ 592, 1x 679503 @ 272, 1x 689008 @ 170

### H.1.11 - DATA_OUTLET (row 29)

- description says 'rj-45'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- RJ45 data outlet, 1 module, in a 1M plate and box
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679264 @ 609, 1x 679501 @ 248, 1x 689007 @ 170

### H.1.12 - DATA_OUTLET (row 30)

- description says 'rj-11'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- RJ11 data outlet, 1 module, in a 1M plate and box
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679262 @ 298, 1x 679501 @ 248, 1x 689007 @ 170

### H.8.1 - MAIN_LINE (row 31)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- description states the runs separately: 2 x 1.5 sq.mm phase/neutral + 1 x 1.5 sq.mm earth
- no length stated; SOP house default 1 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- wire None @ 18.9600/m x 1 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### H.8.2 - MAIN_LINE (row 32)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- earth priced at its own 1.5 sq.mm, not the phase size
- description states the runs separately: 2 x 2.5 sq.mm phase/neutral + 1 x 1.5 sq.mm earth
- no length stated; SOP house default 1 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- wire None @ 31.2200/m x 1 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### H.8.3 - MAIN_LINE (row 33)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- earth priced at its own 2.5 sq.mm, not the phase size
- description states the runs separately: 2 x 4 sq.mm phase/neutral + 1 x 2.5 sq.mm earth
- no length stated; SOP house default 1 m
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- wire None @ 43.3300/m x 1 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### I.2.1 - COMPUTER_BOARD (row 34)

- description says 'computer board'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- board only -- the line states no run length
- conduit type not stated; house standard, PVC LMS (size not stated, 25 mm assumed)
- house standard computer board kit; 8 module(s) -> plate 8m + box 8m
- board only -- the line states no run length, so no wire, conduit or fittings are priced
- fittings: 
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679200 @ 160, 3x 679235 @ 278, 1x 679508 @ 576, 1x 689042 @ 416

### H.9.1 - MATERIAL_PIPE (row 35)

- description says '25mm pipe'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- no length stated; SOP house default 1 m
- conduit type not stated; house standard, PVC LMS
- material pipe carries no switch of its own
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- wire None @ 18.9600/m x 1 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10, 1x PRCB 251L @ 31.75
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### H.9.2 - MATERIAL_PIPE (row 36)

- description says '32mm pipe'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- no length stated; SOP house default 1 m
- conduit type not stated; house standard, PVC LMS
- material pipe carries no switch of its own
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- wire None @ 18.9600/m x 1 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10, 1x PRCB 251L @ 31.75
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

### H.9.3 - MATERIAL_PIPE (row 37)

- description says '40mm pipe'
- wire taken from the job's primary point (1.5 sq.mm plain FR)
- no length stated; SOP house default 1 m
- conduit type not stated; house standard, PVC LMS
- material pipe carries no switch of its own
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- wire None @ 18.9600/m x 1 m x 3 (FINOLEX, VENDOR_QUOTE)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10, 1x PRCB 251L @ 31.75
- khilli/patti/tape lumpsum 10 (run under 10 m)
- labour left blank for the project -- AD/AV are wired to it

## Rate-table problems

- DATA_RJ11: 2 candidates matched; cheapest taken -- CONFIRM
- DATA_RJ45: 2 candidates matched; cheapest taken -- CONFIRM
- WIRE_FR_1.5: vendor inquiry rate 18.96 -- not from a price list
- WIRE_FR_2.5: vendor inquiry rate 31.22 -- not from a price list
- WIRE_FR_4: vendor inquiry rate 43.33 -- not from a price list
