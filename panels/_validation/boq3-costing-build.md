# Costing validation

**Row agreement (ITEM DESCRIPTION): 312/312 = 100%**
**Spec agreement (DESCRIPTION): 314/322 = 98%**
Block quantities: 19 exact, 1 mismatched.

Known-bad rows in the reference sheets (a difference here is CORRECT behaviour, not a regression):
  - BOQ-3 APFC!F96: 100 kVAr block priced at qty 4 (=710 kVAr) against a stated 510 kVAr bank; should be 2
  - BOQ-3 PCC:197: '125A FP MCCN' - typo for MCCB
  - SLD-3 Utility:20: SPREADER LINK with qty 0
  - SLD-1 SUB-1: block header says '25A DP MCCB' over an RCCB row
  - BOQ-3 APFC:20: 800A **TP** MCCB fitted with a **4P** spreader link
  - BOQ-3 PCC:630A: CT printed as 630/5A; 630 is not a standard CT primary (600 is) -- the reference itself uses 600/5A

## PCC PANEL  vs  PCC PANEL
  generated 12 blocks, reference 12 blocks
  4000A FP ACB               100%  qty 1 OK
  2500A FP ACB               100%  qty 1 OK
  1600A FP ACB               100%  qty 1 OK
        ~ SPEC AUXILIARY CONTACTOR: got '10A, 2 NO + 2 NC, 230V AC' vs reference '10A, 2 NO + 2 NC, 240V AC'
        ~ SPEC MFM: got 'VAF + POWER + PF + ENERGY + THD + P DMD + I DMD ACC CLASS 0.5 + RS 485' vs reference 'VAF + POWER + PF + ENERGY + THD + P DMD + I DMD ACC CLASS 1+ RS 485'
        ~ SPEC CONTROL WIRE: got '1SQMM' vs reference '1.5SQMM'
  800A FP MCCB               100%  qty 3 OK
        ~ SPEC SPREADER LINK: got 'FP' vs reference '4P'
        ~ SPEC LED INDICATION - OFF: got 'GREEN, 230V AC' vs reference 'GREEN (230V AC)'
        ~ SPEC LED INDICATION - TRIP: got 'AMBER, 230V AC' vs reference 'AMBER (230V AC)'
        ~ SPEC MFM: got 'VAF + POWER + PF + ENERGY + THD + P DMD + I DMD ACC CLASS 0.5 + RS 485' vs reference 'DIGITAL VAF+ PF + POWER & ENERGY METER, CLASS ACCURACY 1.0, 01 RS485 PORT'
  630A FP MCCB               100%  qty 1 OK
  500A FP MCCB               100%  qty 2 OK
  400A FP MCCB               100%  qty 1 OK
  250A FP MCCB               100%  qty 3 OK
  125A FP MCCB               100%  qty 2 OK
  63A FP MCB                 100%  qty 3 OK
  MISC. ITEMS                100%  qty 1 OK
  GENERAL:-                  100%  qty 1 OK
        + extra:   I/C - 5000A - AL BUSBAR - CURRENT DENSITY 0.8 A / 1 SQ MM
        + extra:   FIRST JOINT - CU(TINNED) BB FOR 5000A - CURRENT DENSITY - 1.

## APFC PANEL  vs  APFC PANEL
  generated 8 blocks, reference 8 blocks
  800A TP MCCB               100%  qty 1 OK
  5 KVAR                     100%  qty 4 OK
  10 KVAR                    100%  qty 4 OK
  25 KVAR                    100%  qty 4 OK
  50 KVAR                    100%  qty 3 OK
  100 KVAR                   100%  ** QTY 2 vs reference 4 **
        ~ SPEC POWER WIRE: got '35SQMM' vs reference '2 X 35SQMM'
  MISC. ITEMS                100%  qty 1 OK
  GENERAL:-                  100%  qty 1 OK