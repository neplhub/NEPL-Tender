# Point wiring -- proposed item list

- BOQ        : `D:\Agentic AI Tools\Demos\NE Electrical\Point Wiring\Inputs\03-08-26\Inputs\Point Wiring Test 1.xlsx`
- price book : `D:\Agentic AI Tools\Demos\NE Electrical\pricing\point-wiring-master.xlsx`
- conduit    : 25 mm
- items      : 13 (0 needing a decision)

**Nothing here is priced.** These are the parts the job needs; approve the list and
`build_point_calc.py --approved` attaches the rates and builds the calculation.

| # | item | description | make | code | conf | why this part |
|---|---|---|---|---|---|---|
| 1 | Box 1M | Metal Flush Box - 1/2 Module | LEGRAND | 689007 | 100% | box_metal_flush at 1M (module range covers it) |
| 2 | Plate 1M | Cover Plate - 1 Module - Classic White | LEGRAND | 679501 | 100% | cover_plate at 1M (exact module size) |
| 3 | Switch 6A | 6A - Switch - 1 Way - 1 Module | LEGRAND | 679200 | 100% | only classic white switch matching 6A, 1 WAY at 1M |
| 4 | Pipe Mms | Round Conduit Pvc Pipe (Socketed) - Mms, 25 mm | PRECISION | PRCS 25M | 100% | 25 mm MMS PVC conduit, code PRCS25M |
| 5 | Saddle | Space Bar Saddle, 25 mm | PRECISION | PRBS 25 | 100% | 25 mm saddle, code PRBS 25 |
| 6 | Jb 4Way | Circular Box - Intersection 4 Way, 25 mm | PRECISION | PRCB 254L | 100% | 25 mm 4-way junction box, standard depth, code PRCB 254L |
| 7 | Bend | Slip Type Long Bend, 25 mm | PRECISION | PRBL 25 | 100% | 25 mm bend, code PRBL 25 (the LONG bend -- the team's choice on both projects) |
| 8 | Coupler | Coupler, 25 mm | PRECISION | PCR 25 | 100% | 25 mm coupler, code PCR 25 |
| 9 | Wire Fr Lsh 1.5 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L11X57 | 100% | 1.5 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |
| 10 | Wire Fr Lsh 2.5 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L12X57 | 100% | 2.5 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |
| 11 | Wire Fr Lsh 4 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L14X07 | 100% | 4 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |
| 12 | Wire Fr Lsh 6 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L16X07 | 100% | 6 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |
| 13 | Wire Fr 1 | Fr single core PVC insulated copper conductor 1100 V cable,  | HAVELLS | WSFFDN...L11X07 | 100% | 1 sq.mm plain FR, 180 m coil, rate per metre derived from the coil price |
