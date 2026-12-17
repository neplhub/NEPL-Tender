# Cable pricing report - 20112026updated Electrical Items

- Date priced: 2026-12-04
- Brands with price lists: RR Kabel, Polycab
- Rates are **ex-GST**; loaded rates apply published FRLS/FR-LSH loadings.

## Counts
- Cable items priced: 15
- Items marked N/A: 3

  - RR Kabel: 15 priced, 3 N/A
  - Polycab: 15 priced, 3 N/A

## Sheets scanned
- jyona Material Status: 18 cable line items

## Items needing review (confidence < 100%): 6
- row 47: 1) 2c x 2.5 mm2, armoured copper control cable -> {'RR Kabel': 90, 'Polycab': 90}
- row 49: 3) 4cx2.5 mm2, armoured copper control cable -> {'RR Kabel': 90, 'Polycab': 90}
- row 51: 5) 7c x 2.5 mm2, armoured copper control cable -> {'RR Kabel': 90, 'Polycab': 90}
- row 52: 6) 12c x 2.5 mm2, armoured copper control cable -> {'RR Kabel': 90, 'Polycab': 90}
- row 54: 8) 19c x 2.5 mm2 , armoured copper control cable -> {'RR Kabel': 90, 'Polycab': 90}
- row 55: 9) 27c x 2.5 mm2, armoured copper control cable -> {'RR Kabel': 90, 'Polycab': 90}

## N/A items: 3
- row 53: 7) 12c x 4 mm2, armoured copper control cable - no matching rate in any ingested price list
- row 128: 6.6KV 1CX300SQMM COPPER SHEATH BONDING CABLE - no matching rate in any ingested price list
- row 134: 220kv 1cx1200Sqmm Cu Corrugated Sheath cable - no matching rate in any ingested price list

## Approved makes (MAKE LIST) without a price list yet
- 3M, Comet, Dowells, HAVELLS, Indiana, KEC, KEI, Legrand, Obo bettermann, PUK, nVent
## Manual adjustments after the engine run (2026-12-04)
- **Price basis:** Polycab = PCC LP No. 06/2026-27 dtd 21-Oct-2026 (ingested today, LOG-0005; Cu up 19-30%, Al up 2-9% vs Apr-2026). RR Kabel = list dtd 02-May-2026 (latest held; ask RR for a current list).
- **row 129** (1.1kV 1Cx300 Cu earth continuity cable): confidence cut 100% -> 60%. Armour is not stated; the engine inherited "armoured" from the row-46 header. Unarmoured alternative: RR 15,482 / Polycab 19,385.
- **row 137** (11kV HT 1Cx630, spec in col B only): not auto-detected. Proposed Polycab 11kV(E) 1C x 630 **Al** flat-strip armoured = 4,513 (round-wire 5,025) at 50%. Conductor not stated; no Cu HT list; KEI named, no KEI list.

## Not priceable from any price book (vendor quotation needed)
- 12C x 4 mm2 Cu armoured control (row 53) - not in either list (LT Cu 4 mm2 stops at 7C).
- 6.6kV 1Cx300 Cu bonding cable (row 128), 220kV 1Cx1200 Cu EHV cable (row 134).
- All EHV equipment, structures, clamps/conductors, panels, batteries, SCADA, CCTV, transformers, lighting, AC, etc.
