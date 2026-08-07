# Point wiring -- proposed item list

- BOQ        : `D:/Agentic AI Tools/Demos/NE Electrical/tenders/categorized/Cables/Point-Wiring-Calculation.xlsx`
- price book : `D:/Agentic AI Tools/Demos/NE Electrical/pricing/point-wiring-master.xlsx`
- conduit    : 25 mm
- items      : 32 (6 needing a decision)

**Nothing here is priced.** These are the parts the job needs; approve the list and
`build_point_calc.py --approved` attaches the rates and builds the calculation.

| # | item | description | make | code | conf | why this part |
|---|---|---|---|---|---|---|
| 1 | Plate 1M | Cover Plate - 1 Module - Classic White | LEGRAND | 679501 | 100% | cover_plate at 1M (exact module size) |
| 2 | Plate 2M | Cover Plate - 2 Module - Classic White | LEGRAND | 679502 | 100% | cover_plate at 2M (exact module size) |
| 3 | Plate 3M | Cover Plate - 3 Module - Classic White | LEGRAND | 679503 | 100% | cover_plate at 3M (exact module size) |
| 4 | Box 3M | Metal Flush Box - 3 Module | LEGRAND | 689008 | 100% | box_metal_flush at 3M (exact module size) |
| 5 | Box 4M | Metal Flush Box - 4 Module | LEGRAND | 689009 | 100% | box_metal_flush at 4M (exact module size) |
| 6 | Plate 4M | Cover Plate - 4 Module - Classic White | LEGRAND | 679504 | 100% | cover_plate at 4M (exact module size) |
| 7 | Box 6M | Metal Flush Box - 6 Module | LEGRAND | 689010 | 100% | box_metal_flush at 6M (exact module size) |
| 8 | Plate 6M | Cover Plate - 6 Module - Classic White | LEGRAND | 679506 | 100% | cover_plate at 6M (exact module size) |
| 9 | Plate 8M | Cover Plate - 8 Module - Classic White | LEGRAND | 679508 | 100% | cover_plate at 8M (exact module size) |
| 10 | Fan Regulator | Fan Regulator - 100 Watts - 360° - ISI - 2 Module | LEGRAND | 679240 | 100% | only classic white fan_regulator matching 100 WATT, ISI at 2M |
| 11 | Mcb Dp 25A | - | - | **REVIEW** | 0% | the price book prices no a 25 A DP modular MCB -- the loaded Legrand folios (Myrius 234-241) carry no MCBs at all. Raise a vendor inquiry or ingest the MCB folio |
| 12 | Socket 16A | 6/16A - Socket - with Shutter - ISI - 2 Module | LEGRAND | 679230 | 100% | only classic white socket matching 6/16A, SHUTTER, ISI at 2M |
| 13 | Socket 25A | - | - | **REVIEW** | 0% | the price book prices no a 25 A socket -- Legrand's Myrius range prints 6 A, 6/16 A and 16 A sockets only, so there is no 25 A part to quote. The nearest is the 16 A 3-pin (679226); it is NOT the same rating and is not substituted |
| 14 | Switch 16A | 16A - Switch - 1 Way - with Indicator - 1 Module | LEGRAND | 679211 | 100% | only classic white switch matching 16A, 1 WAY, INDICATOR at 1M |
| 15 | Switch 16A 2Way | 16A - Switch - 2 Way - 1 Module | LEGRAND | 679210 | 100% | only classic white switch matching 16A, 2 WAY at 1M |
| 16 | Pipe Flex Gi 19 | - | - | **REVIEW** | 0% | no 19 mm galvanized steel flexible conduit in the book (tried PGIFC 19, PGIFC19) |
| 17 | Pipe Flex Pvc 19 | - | - | **REVIEW** | 0% | no 19 mm corrugated PVC flexible conduit in the book (tried PCCL 19) |
| 18 | Pipe Gi 19 | - | - | **REVIEW** | 0% | no 19 mm G.I. conduit pipe in the book (tried PGIC 19) |
| 19 | Pipe Hms 19 | Round Conduit Pvc Pipe (Socketed) - Hms, 19 mm | PRECISION | PRCS 19H | 100% | 19 mm HMS PVC conduit, code PRCS19H |
| 20 | Pipe Flex Gi 25 | Galvanized Steel Flexible Conduit Pipe, 25 mm | PRECISION | PGIFC 25 | 100% | 25 mm galvanized steel flexible conduit, code PGIFC 25 |
| 21 | Pipe Flex Pvc 25 | Corrugated Flexible Conduit (Pvc), 25 mm | PRECISION | PCCL 25 | 90% | 25 mm corrugated PVC flexible conduit, code PCCL 25; the book also prints PCFC 25, PCWR 25 at this size -- a different flexible range, CONFIRM |
| 22 | Pipe Gi 25 | G.I. Conduit Pipe, 25 mm | PRECISION | PGIC 25 | 100% | 25 mm G.I. conduit pipe, code PGIC 25 |
| 23 | Pipe Hms 25 | Round Conduit Pvc Pipe (Socketed) - Hms, 25 mm | PRECISION | PRCS 25H | 100% | 25 mm HMS PVC conduit, code PRCS25H |
| 24 | Pipe Ms | M.S. Conduit Pipe, 25 mm | PRECISION | PMSC 25 | 100% | 25 mm M.S. conduit pipe, code PMSC 25 |
| 25 | Saddle | Space Bar Saddle, 25 mm | PRECISION | PRBS 25 | 100% | 25 mm saddle, code PRBS 25 |
| 26 | Jb 1Way | Circular Box With Lid & Screw - Terminal 1 Way, 25 mm | PRECISION | PRCB 251L | 100% | 25 mm 1-way junction box, standard depth, code PRCB 251L |
| 27 | Jb 4Way | Circular Box - Intersection 4 Way, 25 mm | PRECISION | PRCB 254L | 100% | 25 mm 4-way junction box, standard depth, code PRCB 254L |
| 28 | Bend | Slip Type Long Bend, 25 mm | PRECISION | PRBL 25 | 100% | 25 mm bend, code PRBL 25 (the LONG bend -- the team's choice on both projects) |
| 29 | Coupler | Coupler, 25 mm | PRECISION | PCR 25 | 100% | 25 mm coupler, code PCR 25 |
| 30 | Wire Fr Lsh 1.5 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L11X57 | 100% | 1.5 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |
| 31 | Wire Fr Lsh 2.5 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L12X57 | 100% | 2.5 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |
| 32 | Wire Fr Lsh 4 | Fr Lsh single core PVC insulated copper conductor 1100 V cab | HAVELLS | WSFFFN…L14X07 | 100% | 4 sq.mm FR-LSH, 180 m coil, rate per metre derived from the coil price |

## Needs your decision

- **MCB_DP_25A** -- the price book prices no a 25 A DP modular MCB -- the loaded Legrand folios (Myrius 234-241) carry no MCBs at all. Raise a vendor inquiry or ingest the MCB folio.
- **SOCKET_25A** -- the price book prices no a 25 A socket -- Legrand's Myrius range prints 6 A, 6/16 A and 16 A sockets only, so there is no 25 A part to quote. The nearest is the 16 A 3-pin (679226); it is NOT the same rating and is not substituted.
- **PIPE_FLEX_GI_19** -- no 19 mm galvanized steel flexible conduit in the book (tried PGIFC 19, PGIFC19).
- **PIPE_FLEX_PVC_19** -- no 19 mm corrugated PVC flexible conduit in the book (tried PCCL 19).
- **PIPE_GI_19** -- no 19 mm G.I. conduit pipe in the book (tried PGIC 19).
- **PIPE_FLEX_PVC_25** -- 25 mm corrugated PVC flexible conduit, code PCCL 25; the book also prints PCFC 25, PCWR 25 at this size -- a different flexible range, CONFIRM. Other candidates: PCFC 25, PCWR 25.
