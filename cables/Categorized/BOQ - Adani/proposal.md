# Point wiring -- proposed item list

- BOQ        : `d:/Agentic AI Tools/Demos/NE Electrical/cables/Categorized/BOQ - Adani/Point Wiring.xlsx`
- price book : `d:/Agentic AI Tools/Demos/NE Electrical/pricing/point-wiring-master.xlsx`
- conduit    : 25 mm
- items      : 21 (0 needing a decision)

**Nothing here is priced.** These are the parts the job needs; approve the list and
`build_point_calc.py --approved` attaches the rates and builds the calculation.

| # | item | description | make | code | conf | why this part |
|---|---|---|---|---|---|---|
| 1 | Box 1M | Metal Flush Box - 1/2 Module | LEGRAND | 689007 | 100% | box_metal_flush at 1M (module range covers it) |
| 2 | Plate 1M | Cover Plate - 1 Module - Classic White | LEGRAND | 679501 | 100% | cover_plate at 1M (exact module size) |
| 3 | Plate 2M | Cover Plate - 2 Module - Classic White | LEGRAND | 679502 | 100% | cover_plate at 2M (exact module size) |
| 4 | Plate 3M | Cover Plate - 3 Module - Classic White | LEGRAND | 679503 | 100% | cover_plate at 3M (exact module size) |
| 5 | Box 3M | Metal Flush Box - 3 Module | LEGRAND | 689008 | 100% | box_metal_flush at 3M (exact module size) |
| 6 | Switch 6A | 6A - Switch - 1 Way - 1 Module | LEGRAND | 679200 | 100% | only classic white switch matching 6A, 1 WAY at 1M |
| 7 | Switch 6A 2Way | 6A - Switch - 2 Way - 1 Module | LEGRAND | 679201 | 100% | only classic white switch matching 6A, 2 WAY at 1M |
| 8 | Fan Regulator | Fan Regulator - 100 Watts - 360° - ISI - 2 Module | LEGRAND | 679240 | 100% | only classic white fan_regulator matching 100 WATT, ISI at 2M |
| 9 | Socket 16A | 6/16A - Socket - with Shutter - ISI - 2 Module | LEGRAND | 679230 | 100% | only classic white socket matching 6/16A, SHUTTER, ISI at 2M |
| 10 | Socket 6A | 6A - Socket - with Shutter - 3 Pin - ISI - 2 Module | LEGRAND | 679235 | 100% | only classic white socket matching 6A, SHUTTER, 3 PIN, ISI at 2M |
| 11 | Switch 16A | 16A - Switch - 1 Way - with Indicator - 1 Module | LEGRAND | 679211 | 100% | only classic white switch matching 16A, 1 WAY, INDICATOR at 1M |
| 12 | Switch Dp | 20A - Switch - DP - 1 Way - with Indicator - 2 Module | LEGRAND | 679214 | 100% | only classic white switch matching 20A, DP, INDICATOR at 2M |
| 13 | Pipe Lms | Round Conduit Pvc Pipe (Socketed) - Lms, 25 mm | PRECISION | PRCS 25L | 100% | 25 mm LMS PVC conduit, code PRCS25L |
| 14 | Saddle | Space Bar Saddle, 25 mm | PRECISION | PRBS 25 | 100% | 25 mm saddle, code PRBS 25 |
| 15 | Jb 1Way | Circular Box With Lid & Screw - Terminal 1 Way, 25 mm | PRECISION | PRCB 251L | 100% | 25 mm 1-way junction box, standard depth, code PRCB 251L |
| 16 | Jb 4Way | Circular Box - Intersection 4 Way, 25 mm | PRECISION | PRCB 254L | 100% | 25 mm 4-way junction box, standard depth, code PRCB 254L |
| 17 | Bend | Slip Type Long Bend, 25 mm | PRECISION | PRBL 25 | 100% | 25 mm bend, code PRBL 25 (the LONG bend -- the team's choice on both projects) |
| 18 | Coupler | Coupler, 25 mm | PRECISION | PCR 25 | 100% | 25 mm coupler, code PCR 25 |
| 19 | Wire Fr 1 | Fr single core PVC insulated copper conductor 1100 V cable,  | HAVELLS | WSFFDN...L11X07 | 100% | 1 sq.mm plain FR, 180 m coil, rate per metre derived from the coil price |
| 20 | Wire Fr 1.5 | Fr single core PVC insulated copper conductor 1100 V cable,  | HAVELLS | WSFFDN...L11X57 | 100% | 1.5 sq.mm plain FR, 180 m coil, rate per metre derived from the coil price |
| 21 | Wire Fr 2.5 | Fr single core PVC insulated copper conductor 1100 V cable,  | HAVELLS | WSFFDN...L12X57 | 100% | 2.5 sq.mm plain FR, 180 m coil, rate per metre derived from the coil price |
