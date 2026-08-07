# Point wiring calculation

- BOQ            : `D:\Agentic AI Tools\Demos\NE Electrical\Point Wiring\Inputs\03-08-26\Inputs\Point Wiring Test 1.xlsx`
- rate authority : `approved item list (undated), priced from D:\Agentic AI Tools\Demos\NE Electrical\pricing\point-wiring-master.xlsx`
- written        : `D:\Agentic AI Tools\Demos\NE Electrical\Point Wiring\jobs\TEST1\build-report.md`

Every rate is read by role from the rate source named above -- none is typed. Where
that source is an approved item list, each part is the one signed off, and any part
the picker would choose differently today is reported as drift, never swapped in
silently.

Labour is left blank on purpose: it is a project input, and `AD`/`AV` are wired to
the empty cell so typing a figure completes them.

## Lines

| line | type | length | status | conf | sell w/o sw | sell w/ sw |
|---|---|---|---|---|---|---|
| row 2 | - | | N/A | | | |
| row 3 | - | | N/A | | | |
| E.1 | - | | N/A | | | |
| E.1.1 | PRIMARY | 7.5 m | OK | 60% | 981.97 | 1,294.09 |
| E.1.2 | SECONDARY | 4 m | OK | 80% | 533.89 |  |
| E.1.3 | PRIMARY | 18 m | OK | 80% | 2,332.59 |  |
| E.1.4 | SECONDARY | 10 m | OK | 80% | 1,325.64 |  |
| row 10 | - | | N/A | | | |
| E.2 | - | | N/A | | | |
| E.2.1 | MAIN_LINE | 1 m | OK | 90% | 182.65 |  |
| E.2.2 | MAIN_LINE | 1 m | OK | 90% | 245.23 |  |
| E.2.2 | MAIN_LINE | 1 m | OK | 90% | 311.82 |  |

## Basis, line by line

### E.1.1 - PRIMARY (row 7)

- description says 'primary'
- no wire size in the line; SOP house wire 1 sq.mm assumed -- CONFIRM
- description says 7.5 m
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- 1-way 6A switch (default; 1-way unless the line says otherwise); 1 module(s) -> plate 1m + box 1m
- 1 four-way JB, 6 saddles (len-1), 1 bends (1 per 5 m), 2 couplers (1 per 3 m)
- this line names no pipe; MMS used as stated for this job
- wire WSFFDN...L11X07 @ 31.6111/m x 7.5 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25M @ 37.5/m x 7.5 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 6x PRBS 25 @ 10, 1x PRBL 25 @ 23.25, 2x PCR 25 @ 8
- khilli/patti/tape lumpsum 10 for a point, from the job inputs
- switches: 1x 679200 @ 160, 1x 679501 @ 248, 1x 689007 @ 170

### E.1.2 - SECONDARY (row 8)

- description says 'secondary'
- wire taken from the job's primary point (1 sq.mm plain FR)
- description says 4 m
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- secondary point looped off the primary and the line names no switch -- it is operated from the primary
- 1 four-way JB, 3 saddles (len-1), 0 bends (1 per 5 m), 1 couplers (1 per 3 m)
- this line names no pipe; MMS used as stated for this job
- wire WSFFDN...L11X07 @ 31.6111/m x 4 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25M @ 37.5/m x 4 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 3x PRBS 25 @ 10, 1x PCR 25 @ 8
- khilli/patti/tape lumpsum 10 for a point, from the job inputs

### E.1.3 - PRIMARY (row 9)

- description says 'primary'
- wire taken from the job's primary point (1 sq.mm plain FR)
- description says 18 m
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- the point is controlled by an MCB in the board, not by a switch at the point, so no switch, plate or box is priced; the line excludes the MCB itself
- 1 four-way JB, 17 saddles (len-1), 3 bends (1 per 5 m), 6 couplers (1 per 3 m)
- this line names no pipe; MMS used as stated for this job
- wire WSFFDN...L11X07 @ 31.6111/m x 18 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25M @ 37.5/m x 18 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 17x PRBS 25 @ 10, 3x PRBL 25 @ 23.25, 6x PCR 25 @ 8
- khilli/patti/tape lumpsum 10 for a point, from the job inputs

### E.1.4 - SECONDARY (row 10)

- description says 'secondary'
- wire taken from the job's primary point (1 sq.mm plain FR)
- description says 10 m
- no conduit named on this line -- ASK which pipe to use (size not stated, 25 mm assumed)
- secondary point looped off the primary and the line names no switch -- it is operated from the primary
- 1 four-way JB, 9 saddles (len-1), 2 bends (1 per 5 m), 3 couplers (1 per 3 m)
- this line names no pipe; MMS used as stated for this job
- wire WSFFDN...L11X07 @ 31.6111/m x 10 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25M @ 37.5/m x 10 m (PRECISION)
- fittings: 1x PRCB 254L @ 40.75, 9x PRBS 25 @ 10, 2x PRBL 25 @ 23.25, 3x PCR 25 @ 8
- khilli/patti/tape lumpsum 10 for a point, from the job inputs

### E.2.1 - MAIN_LINE (row 13)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- earth priced at its own 1.5 sq.mm, not the phase size
- description states the runs separately: 2 x 2.5 sq.mm phase/neutral + 1 x 1.5 sq.mm earth
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- no conduit named on this line -- ASK which pipe to use
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- this line names no pipe; MMS used as stated for this job
- earth priced at its own size, WSFFFN…L11X57 @ 48.0556/m
- wire WSFFFN…L12X57 @ 76.0833/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25M @ 37.5/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 5 for a mains run, from the job inputs
- labour left blank for the project -- AD/AV are wired to it

### E.2.2 - MAIN_LINE (row 14)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- earth priced at its own 2.5 sq.mm, not the phase size
- description states the runs separately: 2 x 4 sq.mm phase/neutral + 1 x 2.5 sq.mm earth
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- no conduit named on this line -- ASK which pipe to use
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- this line names no pipe; MMS used as stated for this job
- earth priced at its own size, WSFFFN…L12X57 @ 76.0833/m
- wire WSFFFN…L14X07 @ 117.2500/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25M @ 37.5/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 5 for a mains run, from the job inputs
- labour left blank for the project -- AD/AV are wired to it

### E.2.2 - MAIN_LINE (row 15)

- the line is only a conductor spec (two runs), so it is a sub-mains run priced per metre
- FRLS inherited from the section's scope note, which specifies it for the wire; the line itself does not restate it
- earth priced at its own 2.5 sq.mm, not the phase size
- description states the runs separately: 2 x 6 sq.mm phase/neutral + 1 x 2.5 sq.mm earth
- priced per metre -- the rate is Rs/m and the BOQ carries the quantity, so no run length is needed
- no conduit named on this line -- ASK which pipe to use
- main line carries no switch of its own
- main line is priced per metre: 1 saddle, nothing else
- this line names no pipe; MMS used as stated for this job
- earth priced at its own size, WSFFFN…L12X57 @ 76.0833/m
- wire WSFFFN…L16X07 @ 175.9722/m x 1 m x 3 (HAVELLS, LIST_INCL_GST)
- conduit PRCS 25M @ 37.5/m x 1 m (PRECISION)
- fittings: 1x PRBS 25 @ 10
- khilli/patti/tape lumpsum 5 for a mains run, from the job inputs
- labour left blank for the project -- AD/AV are wired to it
