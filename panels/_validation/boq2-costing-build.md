# Costing validation

**Row agreement (ITEM DESCRIPTION): 35/35 = 100%**
**Spec agreement (DESCRIPTION): 34/36 = 94%**
Block quantities: 5 exact, 1 mismatched.

Known-bad rows in the reference sheets (a difference here is CORRECT behaviour, not a regression):
  - BOQ-3 APFC!F96: 100 kVAr block priced at qty 4 (=710 kVAr) against a stated 510 kVAr bank; should be 2
  - BOQ-3 PCC:197: '125A FP MCCN' - typo for MCCB
  - SLD-3 Utility:20: SPREADER LINK with qty 0
  - SLD-1 SUB-1: block header says '25A DP MCCB' over an RCCB row
  - BOQ-3 APFC:20: 800A **TP** MCCB fitted with a **4P** spreader link
  - BOQ-3 PCC:630A: CT printed as 630/5A; 630 is not a standard CT primary (600 is) -- the reference itself uses 600/5A

## PLUG SOCKET PANEL  vs  COSTING
  generated 6 blocks, reference 6 blocks
  160A FP MCCB               100%  qty 1 OK
        ~ SPEC MCCB: got '160A, FP, 36KA, MCCB THERMAL MAGNETIC' vs reference '160A, FP, 36KA, THERMAL BASED, WITH O/C & S/C PROTECTION'
  40A FP RCCB                100%  ** QTY 3 vs reference 4 **
  25A DP RCCB                100%  qty 4 OK
        ~ SPEC PLUG: got '1-PH' vs reference '16A, 2P + E, IP 44'
  25A DP RCCB                100%  qty 1 OK
  63A FP RCCB                100%  qty 1 OK
  GENERAL:-                  100%  qty 1 OK
  open questions:
    - PLUG SOCKET PANEL: no MISC. ITEMS rows learned for archetype 'plug-socket'