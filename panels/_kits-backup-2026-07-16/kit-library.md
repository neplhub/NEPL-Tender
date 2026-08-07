# Kit library - learned from the reference costing sheets

Sources: 7 workbooks, 19 tabs. RAYZON excluded (different estimator); ALLREF contributes only MCC + PDB (its PCC/APFC are byte-identical copies of SLD-2).

## K-APFC-ACB-INCOMER   (1 blocks, 1250.0-1250.0A)
   1. ACB                                   {rating_a}A, {poles_label}, {ka} KA, EDO TYP  
   2. MOTOR MECHNISM - MCH                  INBUILT                                       
   3. SHUNT RELEASE - MX                    INBUILT                                       
   4. CLOSING COIL - XF                     INBUILT                                       
   5. UV RELEASE                            415V AC                                       
   6. LED INDICATION - R PHASE              RED, 230V AC                                  
   7. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   8. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   9. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  10. APFC RELAY                            12 STAGE                                      
  11. SELECTOR SWITCH                       6A, 2P 2W , 2P ON - OFF                       
  12. AMMETER                               1-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  13. ASS                                   6A                                            
  14. VOLTMETER                             1-PHASE VOLT METER, CLASS 1, AUX. SUPPLY: 40  
  15. VSS                                   6A                                            
  16. CONTROL RELAY WITH BASE               4C/O, 230V AC                                 
  17. CT FOR METER                          {rating_a}/5A, 15 VA, CLASS 1                 
  18. NEUTRAL LINK                                                                        
  19. CT WIRE                               2.5 SQMM.                                     
  20. CT TERMINAL                                                                         
  21. CONTROL WIRE                          1 SQMM                                        
  22. CONTROL TERMINAL                                                                    
  23. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
  24. LUGS & FERRULING                                                                    

## K-APFC-CAPACITOR_STAGE-OUTGOING-DETUNED-480   (4 blocks, 25-250A)
   1. MCB                                   {rating_a}A, TP, 10 KA, D CURVE                  [25<=rating_a<=50]
   2. MCCB                                  {rating_a}A, TP, {ka} KA, TM BASED, WITH O/L     [125<=rating_a<=250]
   3. CAPACITOR DUTY CONTACTOR              60 KVAR, CAP.DUTYCONT.1NO+1NC, 240V           
   4. REACTOR                               50 KVAR, 7% DETUNE AL REACTOR                 
   5. CAPACITOR                             27.5 KVAR CAPACITOR MPP - HEAVY DUTY CAN 3PH  
   6. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                       
   7. LED INDICATION - ON                   GREEN, 230V AC                                
   8. LED INDICATION - OFF                  RED, 230V AC                                  
   9. SELECTOR SWITCH WITH OFF              AUTO/MANUAL                                      [50<=rating_a<=250]
  10. SELECTOR SWITCH                       6A,1P-2W (AUTO/MANUAL)                           [25<=rating_a<=25]
  11. NEUTRAL LINK                                                                        
  12. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  13. POWER WIRE                            {power_wire_sqmm} SQMM.                          [125<=rating_a<=250]
  14. CONTROL WIRE                          1 SQMM                                        
  15. LUGS & FERRULING                                                                    

## K-APFC-CAPACITOR_STAGE-OUTGOING-DETUNED-525   (5 blocks, 16-250A)
   1. MCB                                   {rating_a}A, TP, 10 KA, D CURVE                  [16<=rating_a<=63]
   2. MCCB                                  {rating_a}A, TP, {ka} KA, TM BASED, WITH O/L     [125<=rating_a<=250]
   3. SPREADER LINK                         TP                                               [125<=rating_a<=250]
   4. CAPACITOR DUTY CONTACTOR              60 KVAR, CAP.DUTYCONT.1NO+1NC, 240V           
   5. REACTOR                               50 KVAR, 7% DETUNE AL REACTOR                 
   6. CAPACITOR                             33.1 KVAR CAPACITOR MPP - HEAVY DUTY CAN 3PH  
   7. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                       
   8. ILLUMINATED PUSH BUTTON               START - GREEN, 230V AC, 1 NO                  
   9. ILLUMINATED PUSH BUTTON               STOP - RED, 230V AC, 1 NC                     
  10. SELECTOR SWITCH                       6A,1P-2W (AUTO/MANUAL)                           [16<=rating_a<=25]
  11. SELECTOR SWITCH WITH OFF              AUTO/MANUAL                                      [63<=rating_a<=250]
  12. NEUTRAL LINK                                                                        
  13. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  14. POWER WIRE                            {power_wire_sqmm} SQMM.                          [250<=rating_a<=250]
  15. CONTROL WIRE                          1.5 SQMM                                      
  16. LUGS & FERRULING                                                                    

## K-APFC-MCCB-INCOMER   (1 blocks, 800.0-800.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, MCCB WI  
   2. SPREADER LINK                         4P                                            
   3. EXTENDED ROTARY HANDLE                                                              
   4. LED INDICATION - R PHASE              RED, 230V AC                                  
   5. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   6. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   7. LED INDICATION - ON                   GREEN, 230V AC                                
   8. LED INDICATION - OFF                  RED, 230V AC                                  
   9. LED INDICATION - TRIP                 AMBER, 230V AC                                
  10. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  11. AUXILIARY CONTACT                     FOR ON, OFF & TRIP                            
  12. APFC RELAY                            16 STAGE                                      
  13. SELECTOR SWITCH                       6A, 2P 2W , 2P ON - OFF                       
  14. CONTROL RELAY WITH BASE               4C/O, 230V AC                                 
  15. NEUTRAL LINK                                                                        
  16. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  17. CT FOR METER                          {rating_a}/5A, 15 VA, CLASS 1                 
  18. CT WIRE                               2.5 SQMM.                                     
  19. CT TERMINAL                                                                         
  20. CONTROL WIRE                          1.5 SQMM                                      
  21. CONTROL TERMINAL                                                                    
  22. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
  23. LUGS & FERRULING                                                                    

## K-MCC-MCCB-INCOMER   (1 blocks, 400.0-400.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. SPREADER LINK                         {poles_label}                                 
   3. EXTENDED ROTARY HANDLE                                                              
   4. PHASE BARRIER                                                                       
   5. LED INDICATION - R PHASE              RED, 230V AC                                  
   6. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   7. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   8. LED INDICATION - ON                   RED, 230V AC                                  
   9. LED INDICATION - OFF                  GREEN, 230V AC                                
  10. LED INDICATION - TRIP                 AMBER, 230V AC                                
  11. AUXILIARY CONTACT                     FOR ON, OFF & TRIP                            
  12. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  13. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  14. NEUTRAL LINK                                                                        
  15. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  16. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                 
  17. CT WIRE                               2.5 SQMM.                                     
  18. CT TERMINAL                                                                         
  19. CONTROL WIRE                          1 SQMM                                        
  20. CONTROL TERMINAL                                                                    
  21. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING   (5 blocks, ---A)
   1. MCB                                   25A, TP, 10 KA, C CURVE                       
   2. MAIN CONTACTOR                        32A, 1 NO, 220V AC                               [REVIEW (1/5)]
   3. POWER CONTACTOR                       25A, 1 NO, 220V AC                               [REVIEW (4/5)]
   4. DELTA CONTACTOR                       32A, 1 NC, 220V AC                               [REVIEW (1/5)]
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR1 NO + 1 NC                                   
   6. STAR CONTACTOR                        18A, 1 NC, 220V AC                               [REVIEW (1/5)]
   7. MPD                                   0.8 - 25A                                     
   8. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                             [REVIEW (1/5)]
   9. LED INDICATION - ON                   RED, 230V AC                                  
  10. LED INDICATION - OFF                  GREEN, 230V AC                                
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. SELECTOR SWITCH-A/M                   2P, 2W WITH OFF                               
  13. PLA RELAY WITH BASE                   230V AC, 2C/O                                 
  14. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  15. NEUTRAL LINK                                                                        
  16. CONTROL WIRE - MPD                    1 SQMM                                        
  17. CONTROL WIRE                          1 SQMM                                        
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  20. POWER WIRE                            {power_wire_sqmm} SQMM.                          [REVIEW (1/5)]
  21. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
  22. LUGS & FERRULING                                                                    

## K-MCC-VFD-OUTGOING   (1 blocks, ---A)
   1. MCB                                   25A, TP, 10 KA, C CURVE                       
   2. VFD                                   5.5KW VFD (ACL SCOPE)                         
   3. PLA RELAY WITH BASE                   230V AC, 2C/O                                 
   4. ILLUMINATED PUSH BUTTON               RESET - AMBER, 230V AC, 1 NO                  
   5. LED INDICATION - ON                   RED, 230V AC                                  
   6. LED INDICATION - OFF                  GREEN, 230V AC                                
   7. PUSH BUTTON                           SPEED INC - YELLOW, 1 NO                      
   8. PUSH BUTTON                           SPEED DEC - BLUE, 1 NO                        
   9. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  10. NEUTRAL LINK                                                                        
  11. CONTROL FUSE TB WITH 2A GLASS FUSE                                                  
  12. SELECTOR SWITCH-A/M                   2P, 2W WITH OFF                               
  13. COOLING FAN                           6 INCH, 230V AC                               
  14. CONTROL WIRE                          1 SQMM                                        
  15. CONTROL TERMINAL                      2.5 SQMM                                      
  16. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  17. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
  18. LUGS & FERRULING                                                                    

## K-PCC-METERED-ACB-INCOMER   (2 blocks, 4000.0-5000.0A)
   1. ACB                                   {rating_a}A 4P {ka} KA FRAME SIZE: 2 EDO ACB  
   2. MOTOR MECHNISM - MCH                  INBUILT                                       
   3. SHUNT RELEASE - MX                    INBUILT                                       
   4. CLOSING COIL - XF                     INBUILT                                       
   5. UV RELEASE                            415V AC                                       
   6. LED INDICATION - R PHASE              RED, 230V AC                                  
   7. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   8. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   9. LED INDICATION - ON                   GREEN, 230V AC                                
  10. LED INDICATION - OFF                  RED, 230V AC                                  
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. PUSH BUTTON FOR START                 GREEN, 230V AC                                
  13. PUSH BUTTON FOR STOP                  RED, 230V AC                                  
  14. TNC SWITCH                            25A, 2TRIP + 2CLOSE                           
  15. EMG. STOP                             RED, LATCHING, DIA-40 MM                      
  16. SELECTOR SWITCH - A/M                 6A, 2P 2W                                     
  17. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 240V AC                     
  18. TIMER                                                                               
  19. VMR                                                                                 
  20. RXM RELAY                                                                              [4000<=rating_a<=4000]
  21. RXM RELAY                                                                              [4000<=rating_a<=4000]
  22. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  23. AMF RELAY                                                                              [4000<=rating_a<=4000]
  24. MCB FOR UV                            10A, DP,10 KA, C CURVE                        
  25. MCB FOR HT PANEL                      16A, DP,10 KA, C CURVE                           [5000<=rating_a<=5000]
  26. MCB FOR DG SENSING                    6A, {poles_label},10 KA, C CURVE              
  27. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [5000<=rating_a<=5000]
  28. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  29. VOLTMETER                             3-PHASE VOLT METER, CLASS 1, AUX. SUPPLY: 40     [5000<=rating_a<=5000]
  30. CT FOR METER                          {rating_a}/5A, 15 VA, CLASS 1                 
  31. CT FOR APFC                           3200-4000-{rating_a}/5A, 15 VA, CLASS 1          [5000<=rating_a<=5000]
  32. NEUTRAL LINK                                                                        
  33. CT WIRE                               2.5 SQMM                                      
  34. CT TERMINAL                                                                         
  35. CONTROL WIRE                          1.5 SQMM                                      
  36. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  37. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  38. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
  39. CONTROL TERMINAL                      2.5 SQMM                                      
  40. LUGS & FERRULING                                                                    

## K-PCC-METERED-ACB-INCOMER-DG   (2 blocks, 2500.0-4000.0A)
   1. ACB                                   {rating_a}A 4P {ka} KA FRAME SIZE: 2 EDO ACB  
   2. MOTOR MECHNISM - MCH                  INBUILT                                       
   3. SHUNT RELEASE - MX                    INBUILT                                       
   4. CLOSING COIL - XF                     INBUILT                                       
   5. UV RELEASE                            415V AC                                       
   6. LED INDICATION - R PHASE              RED, 230V AC                                  
   7. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   8. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   9. LED INDICATION - ON                   GREEN, 230V AC                                
  10. LED INDICATION - OFF                  RED, 230V AC                                  
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. PUSH BUTTON FOR START                 GREEN, 230V AC                                
  13. PUSH BUTTON FOR STOP                  RED, 230V AC                                  
  14. TNC SWITCH                            25A, 2TRIP + 2CLOSE                           
  15. EMG. STOP                             RED, LATCHING, DIA-40 MM                      
  16. SELECTOR SWITCH - A/M                 6A, 2P 2W                                     
  17. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 240V AC                     
  18. AUXILIARY CONTACT BLOCK               2 NO + 2 NC                                      [4000<=rating_a<=4000]
  19. TIMER                                                                               
  20. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  21. NEUTRAL LINK                                                                        
  22. MCB FOR UV                            10A, DP,10 KA, C CURVE                        
  23. RXM RELAY                                                                              [2500<=rating_a<=2500]
  24. RXM RELAY                                                                              [2500<=rating_a<=2500]
  25. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  26. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [4000<=rating_a<=4000]
  27. VOLTMETER                             3-PHASE VOLT METER, CLASS 1, AUX. SUPPLY: 40     [4000<=rating_a<=4000]
  28. CT FOR METER                          {rating_a}/5A, 15 VA, CLASS 1                 
  29. CT FOR APFC                           1000-2000-{rating_a}/5A, 15 VA, CLASS 1          [2500<=rating_a<=2500]
  30. CT WIRE                               2.5 SQMM                                      
  31. CT TERMINAL                                                                         
  32. CONTROL WIRE                          1.5 SQMM                                      
  33. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  34. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
  35. CONTROL TERMINAL                      2.5 SQMM                                      
  36. LUGS & FERRULING                                                                    

## K-PCC-METERED-ACB-OUTGOING   (3 blocks, 1000.0-1600.0A)
   1. ACB                                   {rating_a}A, {poles_label}, {ka} KA, EDO TYP  
   2. MOTOR MECHNISM - MCH                  INBUILT                                       
   3. SHUNT RELEASE - MX                    INBUILT                                       
   4. CLOSING COIL - XF                     INBUILT                                       
   5. UV RELEASE                            415V AC                                       
   6. LED INDICATION - ON                   RED, 230V AC                                  
   7. LED INDICATION - OFF                  GREEN, 230V AC                                
   8. LED INDICATION - TRIP                 AMBER, 230V AC                                
   9. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  10. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  11. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  12. NEUTRAL LINK                                                                        
  13. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                 
  14. CT WIRE                               2.5 SQMM                                      
  15. CT TERMINAL                                                                         
  16. CONTROL WIRE                          1 SQMM                                        
  17. CONTROL TERMINAL                                                                    
  18. LUGS & FERRULING                                                                    

## K-PCC-METERED-FIXED_CAPACITOR-INCOMER   (1 blocks, ---A)
   1. MCCB                                  125A, TP, {ka} KA, TM BASED, WITH O/L & S/C   
   2. REACTOR                               25 KVAR, 7% DETUNE AL REACTOR                 
   3. CAPACITOR                             27.5 KVAR CAPACITOR MPP - HEAVY DUTY CAN 3PH  
   4. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                       
   5. LED INDICATION - ON                   GREEN, 230V AC                                
   6. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   7. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   8. CONTROL WIRE                          1 SQMM                                        
   9. LUGS & FERRULING                                                                    

## K-PCC-METERED-MCB-OUTGOING   (1 blocks, 63.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-PCC-METERED-MCCB-OUTGOING   (11 blocks, 125.0-800.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. SPREADER LINK                         {poles_label}                                    [REVIEW (10/11)]
   3. EXTENDED ROTARY HANDLE                                                              
   4. PHASE BARRIER                         SET OF 6                                         [400<=rating_a<=630]
   5. LED INDICATION - ON                   RED, 230V AC                                  
   6. LED INDICATION - OFF                  GREEN, 230V AC                                
   7. LED INDICATION - TRIP                 AMBER, 230V AC                                
   8. AUXILIARY CONTACT                     FOR ON, OFF & TRIP                            
   9. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  10. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  11. NEUTRAL LINK                                                                        
  12. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                 
  13. CT WIRE                               2.5 SQMM                                      
  14. CT TERMINAL                                                                         
  15. CONTROL WIRE                          1.5 SQMM                                      
  16. CONTROL TERMINAL                      2.5 SQMM                                      
  17. LUGS & FERRULING                                                                    

## K-PDB-MCB-OUTGOING   (2 blocks, 40.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-PDB-MCCB-INCOMER   (1 blocks, 250.0-250.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. SPREADER LINK                         {poles_label}                                 
   3. EXTENDED ROTARY HANDLE                                                              
   4. PHASE BARRIER                                                                       
   5. LED INDICATION - R PHASE              RED, 230V AC                                  
   6. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   7. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   8. LED INDICATION - ON                   RED, 230V AC                                  
   9. LED INDICATION - OFF                  GREEN, 230V AC                                
  10. LED INDICATION - TRIP                 AMBER, 230V AC                                
  11. AUXILIARY CONTACT                     FOR ON, OFF & TRIP                            
  12. MCB                                   6A, SP,10 KA, C CURVE                         
  13. NEUTRAL LINK                                                                        
  14. AMMETER                               1-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  15. ASS                                   6A                                            
  16. VOLTMETER                             1-PHASE VOLT METER, CLASS 1, AUX. SUPPLY: 40  
  17. VSS                                   6A                                            
  18. CT FOR METER                          400/5A, 10 VA, CLASS 1.0                      
  19. CT WIRE                               2.5 SQMM.                                     
  20. CT TERMINAL                                                                         
  21. CONTROL WIRE                          1 SQMM                                        
  22. CONTROL TERMINAL                                                                    
  23. LUGS & FERRULING                                                                    

## K-DISTRIBUTION-PLAIN-ATS-INCOMER   (2 blocks, 250.0-320.0A)
   1. ATS                                   {rating_a}A/4 POLE ATS - UNIVERSAL (LED CONT  
   2. CONTROL CONTACTOR                     10A, 2 NO + 2 NC, 230V AC                     
   3. TIMER                                 0.1-10HR, 240V AC, 2 C/O                      
   4. VMR                                                                                 
   5. LED INDICATION - R PHASE              RED, 230V AC                                  
   6. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   7. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   8. LED INDICATION - GEB ON               RED, 230V AC                                  
   9. LED INDICATION - DG ON                RED, 230V AC                                  
  10. MFM                                   VAF+ PF + POWER & ENERGY METER, CLASS ACCURA  
  11. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                       
  12. CONTROL MCB                           6 A, {poles_label}, 10 KA, C CURVE            
  13. NEUTRAL LINK                                                                        
  14. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                 
  15. CT WIRE                               2.5 SQMM.                                     
  16. CT TERMINAL                                                                         
  17. CONTROL WIRE                          1 SQMM                                        
  18. CONTROL TERMINAL                      2.5 SQMM.                                     
  19. LUGS & FERRULING                                                                    

## K-DISTRIBUTION-PLAIN-CAPACITOR_STAGE-OUTGOING-PLAIN-440   (8 blocks, 16-125A)
   1. MCB                                   {rating_a}A, TP, 10 KA, D CURVE               
   2. CAPACITOR DUTY CONTACTOR              33 KVAR, 1 NO + 1 NC, 240V AC                 
   3. CAPACITOR                             25 KVAR CAPACITOR MPP-H TYPE - 440 AC - PHAS  
   4. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                       
   5. LED INDICATION - ON                   RED, 230V AC                                  
   6. LED INDICATION - OFF                  GREEN, 230V AC                                
   7. SELECTOR SWITCH                       AUTO/MANUAL                                   
   8. NEUTRAL LINK                                                                        
   9. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  10. CONTROL WIRE                          1 SQMM                                        
  11. LUGS & FERRULING                                                                    

## K-DISTRIBUTION-PLAIN-CHANGEOVER-INCOMER   (2 blocks, 200.0-200.0A)
   1. ONLOAD CHANGEOVER SWITCH              {rating_a}A , {poles_label}, MTS {rating_a}A  
   2. LED INDICATION - ON                   RED, 230V AC                                  
   3. CONTROL FUSE                                                                        
   4. NEUTRAL LINK                                                                        
   5. CONTROL WIRE                          1 SQMM                                        
   6. LUGS & FERRULING                                                                    

## K-DISTRIBUTION-PLAIN-MCB-OUTGOING   (12 blocks, 10.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-DISTRIBUTION-PLAIN-MCCB-INCOMER   (4 blocks, 200.0-320.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. SPREADER LINK                         {poles_label}                                 
   3. EXTENDED ROTARY HANDLE                                                              
   4. LED INDICATION - R PHASE              RED, 230V AC                                  
   5. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   6. AMMETER                               1-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [200<=rating_a<=200]
   7. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   8. ASS                                   6A                                               [200<=rating_a<=200]
   9. VOLTMETER                             1-PHASE VOLT METER, CLASS 1, AUX. SUPPLY: 40     [200<=rating_a<=200]
  10. VSS                                   6A                                               [200<=rating_a<=200]
  11. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                          [200<=rating_a<=200]
  12. CONTROL FUSE                                                                           [250<=rating_a<=320]
  13. NEUTRAL LINK                                                                        
  14. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                    [200<=rating_a<=200]
  15. CT WIRE                               2.5 SQMM.                                        [200<=rating_a<=200]
  16. CT TERMINAL                                                                            [200<=rating_a<=200]
  17. CONTROL WIRE                          1 SQMM                                        
  18. LUGS & FERRULING                                                                    

## K-DISTRIBUTION-PLAIN-MCCB-OUTGOING   (6 blocks, 100.0-200.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. LED INDICATION - R PHASE              RED, 230V AC                                     [160<=rating_a<=200]
   3. LED INDICATION - Y PHASE              YELLOW, 230V AC                                  [160<=rating_a<=200]
   4. LED INDICATION - B PHASE              BLUE, 230V AC                                    [160<=rating_a<=200]
   5. SPREADER LINK                         {poles_label}                                 
   6. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                          [160<=rating_a<=200]
   7. CONTROL MCB                           6 A, FP, 10 KA, C CURVE                          [160<=rating_a<=160]
   8. APFC RELAY                            8 STAGE , 3 PHASE                                [160<=rating_a<=200]
   9. SELECTOR SWITCH                       6A, 2P 2W , 2P ON - OFF                          [160<=rating_a<=200]
  10. AMMETER                                                                                [160<=rating_a<=200]
  11. ASS                                                                                    [160<=rating_a<=200]
  12. CT FOR APFC                           {rating_a}/5A, 5 VA, CLASS 1                     [160<=rating_a<=200]
  13. EXTENDED ROTARY HANDLE                                                              
  14. NEUTRAL LINK                                                                           [160<=rating_a<=200]
  15. CT WIRE                               2.5 SQMM.                                        [160<=rating_a<=200]
  16. CT TERMINAL                                                                            [160<=rating_a<=200]
  17. CONTROL WIRE                          1 SQMM                                           [160<=rating_a<=200]
  18. CONTROL TERMINAL                                                                       [160<=rating_a<=200]

## K-PLUG-SOCKET-MCCB-INCOMER   (1 blocks, 160.0-160.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, THERMAL  
   2. SPREADER LINK                         {poles_label}                                 
   3. EXTENDED ROTARY HANDLE                                                              
   4. EARTH FAULT PROTECTION                4P                                            
   5. SHUNT RELEASE                         230 AC                                        
   6. LED INDICATION - R PHASE              RED, 230V AC                                  
   7. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   8. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   9. CONTROL MCB                           6 A, SP,10 KA, C CURVE                        
  10. VOLTMETER                             SINGLE PHASE VOLTMETER CI1.0                  
  11. VSS                                                                                 
  12. NEUTRAL LINK                                                                        
  13. CONTROL WIRE                          1 SQMM                                        
  14. LUGS & FERRULING                                                                    

## K-PLUG-SOCKET-RCCB-OUTGOING   (2 blocks, 25.0-63.0A)
   1. RCCB                                  {rating_a}A, {poles_label}, 30MA              
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-PLUG-SOCKET-RCCB-OUTGOING-P+S   (2 blocks, 25.0-40.0A)
   1. RCCB                                  {rating_a}A, {poles_label}, 30MA              
   2. SOCKET                                {phase}                                       
   3. PLUG                                  {phase}                                       
   4. PLUG                                  32A, 3P + N + E, IP 44                           [40<=rating_a<=40]
   5. POWER WIRE                            {power_wire_sqmm} SQMM.                       

## K-SUB-PANEL-CAPACITOR_STAGE-OUTGOING-PLAIN-440   (2 blocks, 25-50A)
   1. MCB                                   {rating_a}A, TP, 10 KA, D CURVE               
   2. CAPACITOR DUTY CONTACTOR              12.5 KVAR, CAP.DUTYCONT.1NO+1NC, 240V         
   3. CAPACITOR                             10 KVAR, MPP HEAVY DUTY CAN TYPE - 440V AC    
   4. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                       
   5. LED INDICATION - ON                   RED, 230V AC                                  
   6. LED INDICATION - OFF                  GREEN, 230V AC                                
   7. PUSH BUTTON - START                   GREEN, 230V AC                                
   8. PUSH BUTTON - STOP                    RED, 230V AC                                  
   9. SELECTOR SWITCH WITH OFF              AUTO/MANUAL                                   
  10. NEUTRAL LINK                                                                        
  11. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  12. CONTROL WIRE                          1.5 SQMM                                      
  13. LUGS & FERRULING                                                                    

## K-SUB-PANEL-CONTROL_TRANSFORMER-INCOMER   (1 blocks, ---A)
   1. CONTROL TRANSFORMER                   415/230V AC, 1KVA                             
   2. O/G MCB                               6A, DP, 10 KA, C CURVE                        
   3. O/G MCB                               10A, DP, 10 KA, C CURVE                       
   4. LED INDICATION - ON                   RED, 230V AC                                  
   5. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   6. CONTROL WIRE                          1.5 SQMM                                      
   7. CONTROL TERMINAL                      2.5 SQMM                                      
   8. LUGS & FERRULING                                                                    

## K-SUB-PANEL-MCB-INCOMER   (1 blocks, 40.0-40.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-SUB-PANEL-MCB-OUTGOING   (52 blocks, 16.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. 25A DP RCCB                                                                            [REVIEW (8/52)]
   4. 32A DP RCCB                                                                            [REVIEW (2/52)]
   5. 25A DP MCCB                                                                            [REVIEW (1/52)]
   6. RCCB                                  25A, DP, 30 MA                                   [REVIEW (11/52)]
   7. POWER WIRE                            {power_wire_sqmm} SQMM.                          [REVIEW (11/52)]
   8. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
   9. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [REVIEW (11/52)]

## K-SUB-PANEL-MCCB-INCOMER   (7 blocks, 80.0-315.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. SPREADER LINK                         {poles_label}                                 
   3. PHASE BARRIER                         SET OF 6                                         [315<=rating_a<=315]
   4. EXTENDED ROTARY HANDLE                                                              
   5. SHUNT RELEASE                         220-240 V 50/60 HZ                               [315<=rating_a<=315]
   6. LED INDICATION - R PHASE              RED, 230V AC                                  
   7. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   8. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   9. LED INDICATION - OFF                  GREEN, 230V AC                                   [315<=rating_a<=315]
  10. AUXILIARY CONTACT BLOCK               FOR ON                                           [REVIEW (4/7)]
  11. LED INDICATION - ON                   RED, 230V AC                                     [REVIEW (4/7)]
  12. LED INDICATION - TRIP                 AMBER, 230V AC                                   [315<=rating_a<=315]
  13. POWER CONTACTOR                       305A, {poles_label} AC-1 DUTY, 220V AC           [315<=rating_a<=315]
  14. ADD ON CONTACT BLOCK                  1 NO +1 NC, 230V AC                              [315<=rating_a<=315]
  15. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  16. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [315<=rating_a<=315]
  17. TIMER                                 ON DELAY 24 - 240 VAC/DC, 2 C/O                  [315<=rating_a<=315]
  18. VMR                                   LINE MONITORING RELAY, SINGLE PHASING PREVEN     [315<=rating_a<=315]
  19. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  20. SPD                                   3P+N, 40KA, TYPE 1 + 2                           [REVIEW (5/7)]
  21. NEUTRAL PROTECTION RELAY                                                               [100<=rating_a<=100]
  22. MCB FOR SPD                           63A, {poles_label}, 10 KA, C CURVE               [REVIEW (5/7)]
  23. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                 
  24. NEUTRAL LINK                                                                        
  25. CT FOR APFC                           125-250-320-400/5A, 15 VA, CLASS 1.0             [315<=rating_a<=315]
  26. CT WIRE                               2.5 SQMM                                      
  27. CT TERMINAL                                                                         
  28. POWER WIRE                            {power_wire_sqmm} SQMM.                          [REVIEW (5/7)]
  29. CONTROL WIRE                          1.5 SQMM                                      
  30. POWER WIRE                            {power_wire_sqmm} SQMM.                          [REVIEW (2/7)]
  31. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [REVIEW (4/7)]
  32. CONTROL TERMINAL                      2.5 SQMM                                      
  33. LUGS & FERRULING                                                                    

## K-SUB-PANEL-MCCB-INCOMER-DG   (1 blocks, 315.0-315.0A)
   1. MCCB                                  400A, {poles_label}, {ka} KA, MP BASED, WITH  
   2. SPREADER LINK                         {poles_label}                                 
   3. EXTENDED ROTARY HANDLE                                                              
   4. PHASE BARRIER                         SET OF 6                                      
   5. SHUNT RELEASE                         220-240 V 50/60 HZ                            
   6. AUXILIARY CONTACT BLOCK               FOR ON, OFF & TRIP                            
   7. LED INDICATION - R PHASE              RED, 230V AC                                  
   8. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   9. LED INDICATION - B PHASE              BLUE, 230V AC                                 
  10. LED INDICATION - ON                   RED, 230V AC                                  
  11. LED INDICATION - OFF                  GREEN, 230V AC                                
  12. LED INDICATION - TRIP                 AMBER, 230V AC                                
  13. POWER CONTACTOR                       305A, {poles_label} AC-1 DUTY, 220V AC        
  14. ADD ON CONTACT BLOCK                  1 NO +1 NC, 230V AC                           
  15. TIMER                                 ON DELAY 24 - 240 VAC/DC, 2 C/O               
  16. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  17. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  18. CT FOR METER                          {rating_a}/5A, 15 VA, CLASS 1.0               
  19. SPD                                   3P+N, 40KA, TYPE 2                            
  20. MCB FOR SPD                           63A, {poles_label}, 10 KA, C CURVE            
  21. NEUTRAL LINK                                                                        
  22. CT WIRE                               2.5 SQMM                                      
  23. CT TERMINAL                                                                         
  24. CONTROL WIRE                          1.5 SQMM                                      
  25. CONTROL TERMINAL                      2.5 SQMM                                      
  26. LUGS & FERRULING                                                                    

## K-SUB-PANEL-MCCB-OUTGOING   (9 blocks, 25.0-200.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE     [80<=rating_a<=200]
   2. RCCB                                  40A, {poles_label}, 30 MA                        [25<=rating_a<=25]
   3. SPREADER LINK                         {poles_label}                                    [80<=rating_a<=200]
   4. LED INDICATION - R PHASE              RED, 230V AC                                     [REVIEW (3/9)]
   5. LED INDICATION - Y PHASE              YELLOW, 230V AC                                  [REVIEW (3/9)]
   6. EXTENDED ROTARY HANDLE                                                                 [80<=rating_a<=200]
   7. LED INDICATION - B PHASE              BLUE, 230V AC                                    [REVIEW (3/9)]
   8. LED INDICATION - ON                   RED, 230V AC                                     [REVIEW (5/9)]
   9. AMMETER                               1-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [REVIEW (1/9)]
  10. POWER CONTACTOR                       {rating_a}A, TP, 1 NO + 1 NC, 230V AC            [REVIEW (2/9)]
  11. ASS                                   6A                                               [REVIEW (1/9)]
  12. AUXILIARY CONTACT                     FOR ON                                           [REVIEW (5/9)]
  13. POWER WIRE                            {power_wire_sqmm} SQMM.                          [25<=rating_a<=25]
  14. APFC RELAY                            6 STAGE, 3 PH                                    [REVIEW (1/9)]
  15. SELECTOR SWITCH                       2P 2W                                            [REVIEW (3/9)]
  16. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [REVIEW (7/9)]
  17. PUSH BUTTON FOR START                 GREEN, 230V AC                                   [REVIEW (2/9)]
  18. PUSH BUTTON FOR STOP                  RED, 230V AC                                     [REVIEW (2/9)]
  19. NEUTRAL LINK                                                                           [REVIEW (7/9)]
  20. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [REVIEW (1/9)]
  21. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I      [REVIEW (2/9)]
  22. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                    [REVIEW (3/9)]
  23. CT WIRE                               2.5 SQMM.                                        [REVIEW (3/9)]
  24. CT TERMINAL                                                                            [REVIEW (3/9)]
  25. CONTROL WIRE                          1.5 SQMM                                         [REVIEW (7/9)]
  26. CONTROL TERMINAL                                                                       [REVIEW (3/9)]
  27. LUGS & FERRULING                                                                       [80<=rating_a<=200]
  28. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [25<=rating_a<=25]

## K-SUB-PANEL-RCBO-OUTGOING   (1 blocks, 40.0-40.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. RCCB                                  {rating_a}A, {poles_label}, 10 KA, 30MA       
   3. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   4. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-SUB-PANEL-RCCB-OUTGOING   (8 blocks, 25.0-63.0A)
   1. RCCB                                  40A, {poles_label}, 30 MA                     
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
