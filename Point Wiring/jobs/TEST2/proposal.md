# Point wiring -- proposed item list

- BOQ        : `D:/Agentic AI Tools/Demos/NE Electrical/Point Wiring/Inputs/03-08-26/Inputs/Point Wiring Test 2.xlsx`
- price book : `d:/Agentic AI Tools/Demos/NE Electrical/pricing/point-wiring-master.xlsx`
- conduit    : 25 mm
- items      : 11 (0 needing a decision)

**Nothing here is priced.** These are the parts the job needs; approve the list and
`build_point_calc.py --approved` attaches the rates and builds the calculation.

| # | item | description | make | code | conf | why this part |
|---|---|---|---|---|---|---|
| 1 | Box 1M | Metal Flush Box - 1/2 Module | LEGRAND | 689007 | 100% | box_metal_flush at 1M (module range covers it) |
| 2 | Plate 1M | Cover Plate - 1 Module - Classic White | LEGRAND | 679501 | 100% | cover_plate at 1M (exact module size) |
| 3 | Switch 6A 2Way | 6A - Switch - 2 Way - 1 Module | LEGRAND | 679201 | 100% | only classic white switch matching \b6A\b, 2\s*WAY at 1M |
| 4 | Pipe Gi | - | - | **REVIEW** | 100% | vendor inquiry -- no price list exists for this item; the rate is supplied per job |
| 5 | Pipe Ms | - | - | **REVIEW** | 100% | vendor inquiry -- no price list exists for this item; the rate is supplied per job |
| 6 | Saddle | - | - | **REVIEW** | 100% | vendor inquiry -- no price list exists for this item; the rate is supplied per job |
| 7 | Jb 4Way | - | - | **REVIEW** | 100% | vendor inquiry -- no price list exists for this item; the rate is supplied per job |
| 8 | Bend | - | - | **REVIEW** | 100% | vendor inquiry -- no price list exists for this item; the rate is supplied per job |
| 9 | Coupler | - | - | **REVIEW** | 100% | vendor inquiry -- no price list exists for this item; the rate is supplied per job |
| 10 | Wire Fr Lsh 2.5 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L12X57 | 100% | 2.5 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |
| 11 | Wire Fr Lsh 4 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L14X07 | 100% | 4 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |
