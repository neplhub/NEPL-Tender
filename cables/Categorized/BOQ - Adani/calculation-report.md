# Point wiring calculation

- BOQ            : `d:/Agentic AI Tools/Demos/NE Electrical/cables/Categorized/BOQ - Adani/Point Wiring.xlsx`
- rate authority : `approved item list (undated), priced from d:\Agentic AI Tools\Demos\NE Electrical\pricing\point-wiring-master.xlsx`
- written        : `d:/Agentic AI Tools/Demos/NE Electrical/cables/Categorized/BOQ - Adani/calculation-report.md`

Every rate is read by role from the rate source named above -- none is typed. Where
that source is an approved item list, each part is the one signed off, and any part
the picker would choose differently today is reported as drift, never swapped in
silently.

Labour is left blank on purpose: it is a project input, and `AD`/`AV` are wired to
the empty cell so typing a figure completes them.

## Lines

| line | type | length | status | conf | sell w/o sw | sell w/ sw |
|---|---|---|---|---|---|---|
| 4 | - | | N/A | | | |
| 4.1 | - | | N/A | | | |
| row 3 | - | | N/A | | | |
| row 4 | - | | N/A | | | |
| a) | - | | N/A | | | |
| b) | - | | N/A | | | |
| c) | - | | N/A | | | |
| d) | - | | N/A | | | |
| e) | - | | N/A | | | |
| f) | - | | N/A | | | |
| row 11 | - | | N/A | | | |
| 4.1.1 | PRIMARY | 6 m | OK | 60% | 778.40 | 1,090.52 |
| 4.1.2 | SECONDARY | 3 m | OK | 60% | 401.76 |  |
| 4.1.3 | TWO_WAY_LIGHT | 12 m | OK | 90% | 1,500.28 | 2,267.08 |
| 4.1.4 | SOCKET_6A_POINT | 6 m | OK | 90% | 1,110.09 | 1,585.29 |
| 4.1.5 | EXHAUST_FAN | 6 m | OK | 80% | 968.75 | 1,443.95 |
| 4.1.6 | SOCKET_16A_POINT | 6 m | OK | 90% | 1,110.09 | 1,921.17 |
| 4.1.7 | AC | 6 m | OK | 80% | 778.40 | 1,462.04 |
| 4.2 | - | | N/A | | | |
| row 20 | MAIN_LINE | 1 m | OK | 90% | 126.48 |  |
| 4.3 | - | | N/A | | | |
| row 22 | MAIN_LINE | 1 m | OK | 90% | 173.54 |  |
| row 23 | - | | N/A | | | |
| 4.4 | - | | N/A | | | |
| 4.5 | - | | N/A | | | |
| 4.6 | - | | N/A | | | |
| 4.7 | MATERIAL_PIPE | 1 m | OK | 90% |  |  |

## Basis, line by line

### 4.1.1 - PRIMARY (row 15)

- description says 'primary'
- section scope: 1 sq.mm for 'LIGHT / FAN/ EXHAUST FAN ETC.'
- no length stated; SOP house default 6 m
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- 1-way 6A switch (default; 1-way unless the line says otherwise); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 5 saddles (len-1), 1 bends (1 per 5 m), 2 couplers (1 per 3 m)
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- wire WSFFDN...L11X07 @ 31.6111/m x 6 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 6 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 5x PRBS 25 @ 10, 1x PRBL 25 @ 23.25, 2x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679501 @ 248, 1x 689007 @ 170

### 4.1.2 - SECONDARY (row 16)

- description says 'secondary'
- section scope: 1 sq.mm for 'LIGHT / FAN/ EXHAUST FAN ETC.'
- no length stated; SOP house default 3 m
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- secondary point looped off the primary and the line names no switch -- it is operated from the primary
- 1 four-way JB, 2 saddles (len-1), 0 bends (1 per 5 m), 1 couplers (1 per 3 m)
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- wire WSFFDN...L11X07 @ 31.6111/m x 3 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 3 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 2x PRBS 25 @ 10, 1x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### 4.1.3 - TWO_WAY_LIGHT (row 17)

- description says 'two way switch'
- section scope: 1 sq.mm for 'LIGHT / FAN/ EXHAUST FAN ETC.'
- no length stated; 2 x the primary point (6 m)
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- 2-way 6A switch (stated); 1 module(s) -> plate 1m + box 1m; x2 -- a two-way point is switched from both ends
- 1 four-way JB, 11 saddles (len-1), 2 bends (1 per 5 m), 4 couplers (1 per 3 m)
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- wire WSFFDN...L11X07 @ 31.6111/m x 12 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 12 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 11x PRBS 25 @ 10, 2x PRBL 25 @ 23.25, 4x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- switches: 2x 679201 @ 292, 2x 679501 @ 248, 2x 689007 @ 170

### 4.1.4 - SOCKET_6A_POINT (row 18)

- description says '6 a, 250 volt socket outlet'
- section scope: 2.5 sq.mm + 1.5 sq.mm earth for 'APPLIANCES 5/15A PLUG' -- this line's 'socket' read as that family
- section scope states 6 m for a primary point; this is a full point, so the same run is taken
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- house standard socket 6a point kit; 3 module(s) -> plate 3m + box 3m
- 1 four-way JB, 5 saddles (len-1), 1 bends (1 per 5 m), 2 couplers (1 per 3 m)
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- earth priced at its own size, WSFFDN...L11X57 @ 46.1111/m
- wire WSFFDN...L12X57 @ 73.1111/m x 6 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 6 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 5x PRBS 25 @ 10, 1x PRBL 25 @ 23.25, 2x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679235 @ 278, 1x 679503 @ 272, 1x 689008 @ 170

### 4.1.5 - EXHAUST_FAN (row 19)

- description says 'exhaust'
- section scope: 1 sq.mm for 'LIGHT / FAN/ EXHAUST FAN ETC.'
- house standard item; primary point length (6 m)
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- house standard exhaust fan kit; 3 module(s) -> plate 3m + box 3m
- house standard item: fixed fitting kit, as typed on the team's sheet
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- wire WSFFDN...L11X07 @ 31.6111/m x 6 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 6 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 9x PRBS 25 @ 10, 5x PRBL 25 @ 23.25, 3x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679200 @ 160, 1x 679235 @ 278, 1x 679503 @ 272, 1x 689008 @ 170

### 4.1.6 - SOCKET_16A_POINT (row 20)

- description says '6/16 a x 5 pin 250 volt socket outlet'
- section scope: 2.5 sq.mm + 1.5 sq.mm earth for 'APPLIANCES 5/15A PLUG' -- this line's 'socket' read as that family
- section scope states 6 m for a primary point; this is a full point, so the same run is taken
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- house standard socket 16a point kit; 3 module(s) -> plate 3m + box 3m
- 1 four-way JB, 5 saddles (len-1), 1 bends (1 per 5 m), 2 couplers (1 per 3 m)
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- earth priced at its own size, WSFFDN...L11X57 @ 46.1111/m
- wire WSFFDN...L12X57 @ 73.1111/m x 6 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 6 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 5x PRBS 25 @ 10, 1x PRBL 25 @ 23.25, 2x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679211 @ 468, 1x 679230 @ 592, 1x 679503 @ 272, 1x 689008 @ 170

### 4.1.7 - AC (row 21)

- description says 'ac point'
- wire taken from the job's primary point (1 sq.mm plain FR)
- house standard item; primary point length (6 m)
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- house standard ac kit; 2 module(s) -> plate 2m + box 3m
- 1 four-way JB, 5 saddles (len-1), 1 bends (1 per 5 m), 2 couplers (1 per 3 m)
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- wire WSFFDN...L11X07 @ 31.6111/m x 6 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 6 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 5x PRBS 25 @ 10, 1x PRBL 25 @ 23.25, 2x PCR 25 @ 8
- khilli/patti/tape lumpsum 15 for a point -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it
- switches: 1x 679214 @ 838, 1x 679502 @ 258, 1x 689008 @ 170

### row 20 - MAIN_LINE (row 23)

- the block heading states main line; this line states only the conductors
- description says 1 sq.mm plain FR; 2 conductors pulled as single-core wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- description states 2 conductors; the grid has three conductor columns, so it is priced as three
- wire WSFFDN...L11X07 @ 31.6111/m x 1 m x 2 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### row 22 - MAIN_LINE (row 25)

- the block heading states main line; this line states only the conductors
- description says 2.5 sq.mm plain FR; 2 conductors pulled as single-core wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- this line names no pipe; LMS used as stated for this job
- section scope states LMS conduit
- earth stated on the next row: 1 sq.mm, priced at its own size
- earth priced at its own size, WSFFDN...L11X07 @ 31.6111/m
- wire WSFFDN...L12X57 @ 73.1111/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- labour left blank for the project -- AD/AV are wired to it

### 4.7 - MATERIAL_PIPE (row 30)

- description says 'supply & laying of 20/25 mm diameter pvc conduit'
- conduit only -- this line buys pipe, not wire
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- description says PVC, PVC LMS
- material pipe carries no switch of its own
- conduit by the metre: 1 saddle + 1 one-way junction box per metre
- conduit PRCS 25L @ 32.75/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10, 1x PRCB 251L @ 31.75
- khilli/patti/tape lumpsum 15 for a mains run -- house default, not stated for this job; CONFIRM
- the sundries lumpsum was not stated for this job
- labour left blank for the project -- AD/AV are wired to it
