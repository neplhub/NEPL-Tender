# Costing validation

**Row agreement (ITEM DESCRIPTION): 228/228 = 100%**
**Spec agreement (DESCRIPTION): 230/231 = 100%**
Block quantities: 22 exact, 0 mismatched.

Known-bad rows in the reference sheets (a difference here is CORRECT behaviour, not a regression):
  - BOQ-3 APFC!F96: 100 kVAr block priced at qty 4 (=710 kVAr) against a stated 510 kVAr bank; should be 2
  - BOQ-3 PCC:197: '125A FP MCCN' - typo for MCCB
  - SLD-3 Utility:20: SPREADER LINK with qty 0
  - SLD-1 SUB-1: block header says '25A DP MCCB' over an RCCB row
  - BOQ-3 APFC:20: 800A **TP** MCCB fitted with a **4P** spreader link
  - BOQ-3 PCC:630A: CT printed as 630/5A; 630 is not a standard CT primary (600 is) -- the reference itself uses 600/5A

## COMMON AREA PANEL - 1  vs  COMMON-1
  generated 11 blocks, reference 11 blocks
  320A FP MCCB               100%  qty 1 OK
  320A FP ATS                100%  qty 1 OK
  125A FP MCCB               100%  qty 5 OK
  63A FP MCB                 100%  qty 14 OK
  200A TP MCCB               100%  qty 1 OK
  5 KVAR                     100%  qty 1 OK
  10 KVAR                    100%  qty 1 OK
  25 KVAR                    100%  qty 2 OK
  50 KVAR                    100%  qty 1 OK
  MISC. ITEMS                100%  qty 1 OK
  GENERAL:-                  100%  qty 1 OK

## COMMON AREA PANEL - 2  vs  COMMON-2
  generated 11 blocks, reference 11 blocks
  250A FP MCCB               100%  qty 1 OK
  250A FP ATS                100%  qty 1 OK
  125A FP MCCB               100%  qty 3 OK
  63A FP MCB                 100%  qty 14 OK
  160A TP MCCB               100%  qty 1 OK
        ~ SPEC CT FOR APFC: got '150/5A, 5 VA, CLASS 1' vs reference '160/5A, 5 VA, CLASS 1'
  5 KVAR                     100%  qty 1 OK
  10 KVAR                    100%  qty 2 OK
  25 KVAR                    100%  qty 1 OK
  50 KVAR                    100%  qty 1 OK
  MISC. ITEMS                100%  qty 1 OK
  GENERAL:-                  100%  qty 1 OK