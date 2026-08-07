# Kit library - learned from the reference costing sheets

Sources: 13 workbooks, 39 tabs. RAYZON excluded (different estimator); ALLREF contributes only MCC + PDB (its PCC/APFC are byte-identical copies of SLD-2).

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

## K-APFC-CAPACITOR_STAGE-OUTGOING-DETUNED-480   (5 blocks, 25.0-125.0A)
   1. MCCB                                  {rating_a}A, TP, {ka} KA, TM BASED, WITH O/L     [125<=rating_a<=125]
   2. FUSE                                  100A - SIZE 000                                  [REVIEW (1/5)]
   3. CAPACITOR DUTY CONTACTOR              60 KVAR, CAP.DUTYCONT.1NO+1NC, 240V              [REVIEW (4/5)]
   4. FUSE BASE                             100A - SIZE 000                                  [REVIEW (1/5)]
   5. POWER CONTACTOR                       70A, 2 NO + 2 NC, 230V AC SIZE:-3                [REVIEW (1/5)]
   6. REACTOR                               50 KVAR, 7% DETUNE AL REACTOR                 
   7. MCB                                   {rating_a}A, TP, 10 KA, D CURVE                  [REVIEW (3/5)]
   8. CAPACITOR                             27.5 KVAR CAPACITOR MPP - HEAVY DUTY CAN 3PH  
   9. ON DELAY TIMER                                                                         [REVIEW (1/5)]
  10. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                          [REVIEW (4/5)]
  11. ILLUMINATED PUSH BUTTON               START - GREEN                                    [REVIEW (1/5)]
  12. ILLUMINATION MODULE                   START - GREEN, 230V AC                           [REVIEW (1/5)]
  13. LED INDICATION - ON                   GREEN, 230V AC                                   [REVIEW (4/5)]
  14. CONTACT BLOCK                         1 NO, FOR START PB, TYPE-3SB                     [REVIEW (1/5)]
  15. LED INDICATION - OFF                  RED, 230V AC                                     [REVIEW (4/5)]
  16. ILLUMINATED PUSH BUTTON               STOP-RED                                         [REVIEW (1/5)]
  17. ILLUMINATION MODULE                   STOP-RED, 230V AC                                [REVIEW (1/5)]
  18. SELECTOR SWITCH WITH OFF              AUTO/MANUAL                                      [REVIEW (3/5)]
  19. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                      [REVIEW (1/5)]
  20. NEUTRAL LINK                                                                        
  21. SELECTOR SWITCH                       6A,1P-2W (AUTO/MANUAL)                           [REVIEW (2/5)]
  22. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  23. POWER WIRE                            {power_wire_sqmm} SQMM.                          [REVIEW (2/5)]
  24. CONTROL FUSE WITH BASE                                                                 [REVIEW (1/5)]
  25. CONTROL WIRE                          1 SQMM                                        
  26. LUGS & FERRULING                                                                    

## K-APFC-CAPACITOR_STAGE-OUTGOING-DETUNED-525   (5 blocks, 16.0-250.0A)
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

## K-APFC-MCCB-INCOMER   (2 blocks, 400.0-800.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, MCCB WI  
   2. SPREADER LINK                         4P                                            
   3. SHUNT RELEASE                         230V AC                                          [400<=rating_a<=400]
   4. EXTENDED ROTARY HANDLE                                                                 [800<=rating_a<=800]
   5. LED INDICATION - R                    RED, 230V AC                                     [400<=rating_a<=400]
   6. LED INDICATION - R PHASE              RED, 230V AC                                     [800<=rating_a<=800]
   7. LED INDICATION - Y                    YELLOW, 230V AC                                  [400<=rating_a<=400]
   8. LED INDICATION - Y PHASE              YELLOW, 230V AC                                  [800<=rating_a<=800]
   9. LED INDICATION - B                    BLUE, 230V AC                                    [400<=rating_a<=400]
  10. LED INDICATION - B PHASE              BLUE, 230V AC                                    [800<=rating_a<=800]
  11. LED INDICATION - ON                   GREEN, 230V AC                                
  12. LED INDICATION - TRIP                 AMBER, 230V AC                                
  13. LED INDICATION - OFF                  RED, 230V AC                                  
  14. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [800<=rating_a<=800]
  15. AUXILIARY CONTACT                     FOR ON, OFF & TRIP                            
  16. AUXILIARY CONTACT                     FOR TRIP                                         [400<=rating_a<=400]
  17. EMERGENCY STOP MASHROOM ACTUACTOR     EMERGENCY STOP WITH INDICATION AND COVER         [400<=rating_a<=400]
  18. SELECTOR SWITCH                       6A, 2P 2W , 2P ON - OFF                       
  19. APFC RELAY                            16 STAGE                                      
  20. CONTROL RELAY WITH BASE               4C/O, 230V AC                                    [800<=rating_a<=800]
  21. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [400<=rating_a<=400]
  22. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  23. MCB                                   6A, SP,10 KA, C CURVE                            [400<=rating_a<=400]
  24. NEUTRAL LINK                                                                        
  25. MCB                                   16A, DP,10 KA, C CURVE                           [400<=rating_a<=400]
  26. CT FOR METER                          {rating_a}/5A, 15 VA, CLASS 1                 
  27. CT WIRE                               2.5 SQMM.                                     
  28. CT TERMINAL                                                                         
  29. CONTROL WIRE                          1.5 SQMM                                      
  30. CONTROL TERMINAL                      2.5 SQMM                                      
  31. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [800<=rating_a<=800]
  32. LUGS & FERRULING                                                                       [800<=rating_a<=800]
  33. MISC(LUGS,FERRULE,ETC.)                                                                [400<=rating_a<=400]

## K-IMCC-CONTROL_TRANSFORMER-INCOMER-2KVA   (1 blocks, ---A)
   1. CONTROL TRANSFORMER                   415/230V, 2 KVA                               
   2. MCCB                                  32A, TP, {ka} KA, TM BASED, WITH O/L & S/C P  
   3. I/C MCB                               6A, DP, 10 KA, C CURVE                        
   4. O/G MCB                               10A, DP, 10 KA, C CURVE                       
   5. LED INDICATION - ON                   GREEN, 230V AC                                
   6. CONTROL WIRE                          1 SQMM                                        
   7. CONTROL TERMINAL                      2.5 SQMM                                      
   8. LUGS & FERRULING                                                                    

## K-IMCC-MCCB-INCOMER   (1 blocks, 400.0-400.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. SPREADER LINK                         FP                                            
   3. EXTENDED ROTARY HANDLE                                                              
   4. PHASE BARRIER                                                                       
   5. LED INDICATION - R PHASE              RED, 230V AC                                  
   6. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   7. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   8. LED INDICATION - ON                   GREEN, 230V AC                                
   9. LED INDICATION - OFF                  RED, 230V AC                                  
  10. LED INDICATION - TRIP                 AMBER, 230V AC                                
  11. AUXILIARY CONTACT                     FOR ON, OFF, TRIP                             
  12. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  13. AMMETER                               1-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  14. ASS                                   6A                                            
  15. VOLTMETER                             1-PHASE VOLT METER, CLASS 1, AUX. SUPPLY: 40  
  16. VSS                                   6A                                            
  17. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                 
  18. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  19. NEUTRAL LINK                                                                        
  20. CT WIRE                               2.5 SQMM.                                     
  21. CT TERMINAL                                                                         
  22. CONTROL WIRE                          1 SQMM                                        
  23. CONTROL TERMINAL                                                                    
  24. LUGS & FERRULING                                                                    

## K-IMCC-STARTER-OUTGOING-11KW-DOL   (1 blocks, ---A)
   1. MPCB                                  25A, 10KA, MAGNETIC PROTECTION WITH ROTARY H  
   2. EXTENDED ROTARY HANDLE                IP54, BLACK FOR GV2L                          
   3. AUXILIARY CONTACT FOR MPCB            FAULT SIGNALLING CONTACT + 1NO CONTACT        
   4. POWER CONTACTOR                       32A, TP, 1 NO + 1 NC, 230 V AC                
   5. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   6. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   7. LTMR                                                                                
   8. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
   9. SELECTOR SWITCH                       2P 2W, 6A , A/M                               
  10. ILLUMINATED PUSH BUTTON               START - GREEN, 24V DC, 1 NO                   
  11. ILLUMINATED PUSH BUTTON               STOP - RED, 24V DC, 1 NC                      
  12. LED INDICATION - TRIP                 AMBER, 24V DC                                 
  13. NEUTRAL LINK                                                                        
  14. CONTROL WIRE                          1 SQMM                                        
  15. CONTROL TERMINAL                                                                    
  16. POWER WIRE                            6 SQMM.                                       
  17. POWER TERMINAL                        10 SQMM.                                      
  18. LUG&FERULING                                                                        

## K-IMCC-STARTER-OUTGOING-15KW-DOL   (1 blocks, ---A)
   1. MPCB                                  32A, 10KA, MAGNETIC PROTECTION WITH ROTARY H  
   2. EXTENDED ROTARY HANDLE                IP54, BLACK FOR GV2L                          
   3. AUXILIARY CONTACT FOR MPCB            FAULT SIGNALLING CONTACT + 1NO CONTACT        
   4. POWER CONTACTOR                       40A, TP, 1 NO + 1 NC, 230 V AC                
   5. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   6. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   7. LTMR                                                                                
   8. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
   9. SELECTOR SWITCH                       2P 2W, 6A , A/M                               
  10. ILLUMINATED PUSH BUTTON               START - GREEN, 24V DC, 1 NO                   
  11. ILLUMINATED PUSH BUTTON               STOP - RED, 24V DC, 1 NC                      
  12. LED INDICATION - TRIP                 AMBER, 24V DC                                 
  13. NEUTRAL LINK                                                                        
  14. CONTROL WIRE                          1 SQMM                                        
  15. CONTROL TERMINAL                                                                    
  16. POWER WIRE                            6 SQMM.                                       
  17. POWER TERMINAL                        10 SQMM.                                      
  18. LUG&FERULING                                                                        

## K-IMCC-STARTER-OUTGOING-2.2KW-DOL   (1 blocks, ---A)
   1. MPCB                                  6.3A, 100KA, MAGNETIC PROTECTION WITH ROTARY  
   2. EXTENDED ROTARY HANDLE                IP54, BLACK FOR GV2L                          
   3. AUXILIARY CONTACT FOR MPCB            FAULT SIGNALLING CONTACT + 1NO CONTACT        
   4. POWER CONTACTOR                       18A, TP, 1 NO + 1 NC, 230 V AC                
   5. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   8. LTMR                                                                                
   9. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  10. SELECTOR SWITCH                       2P 2W, 6A , A/M                               
  11. ILLUMINATED PUSH BUTTON               START - GREEN, 230V AC, 1 NO                  
  12. ILLUMINATED PUSH BUTTON               STOP - RED, 230V AC, 1 NC                     
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. NEUTRAL LINK                                                                        
  15. CONTROL WIRE                          1 SQMM                                        
  16. CONTROL TERMINAL                                                                    
  17. POWER WIRE                            4 SQMM.                                       
  18. POWER TERMINAL                        6 SQMM.                                       
  19. LUG&FERULING                                                                        

## K-IMCC-STARTER-OUTGOING-3.7KW-DOL   (1 blocks, ---A)
   1. MPCB                                  10A, 100KA, MAGNETIC PROTECTION WITH ROTARY   
   2. EXTENDED ROTARY HANDLE                IP54, BLACK FOR GV2L                          
   3. AUXILIARY CONTACT FOR MPCB            FAULT SIGNALLING CONTACT + 1NO CONTACT        
   4. POWER CONTACTOR                       18A, TP, 1 NO + 1 NC, 230 V AC                
   5. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   8. LTMR                                                                                
   9. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  10. SELECTOR SWITCH                       2P 2W, 6A , A/M                               
  11. ILLUMINATED PUSH BUTTON               START - GREEN, 24V DC, 1 NO                   
  12. ILLUMINATED PUSH BUTTON               STOP - RED, 24V DC, 1 NC                      
  13. LED INDICATION - TRIP                 AMBER, 24V DC                                 
  14. NEUTRAL LINK                                                                        
  15. CONTROL WIRE                          1 SQMM                                        
  16. CONTROL TERMINAL                                                                    
  17. POWER WIRE                            4 SQMM.                                       
  18. POWER TERMINAL                        6 SQMM.                                       
  19. LUG&FERULING                                                                        

## K-IMCC-STARTER-OUTGOING-5.5KW-DOL   (1 blocks, ---A)
   1. MPCB                                  14A, 10KA, MAGNETIC PROTECTION WITH ROTARY H  
   2. EXTENDED ROTARY HANDLE                IP54, BLACK FOR GV2L                          
   3. AUXILIARY CONTACT FOR MPCB            FAULT SIGNALLING CONTACT + 1NO CONTACT        
   4. POWER CONTACTOR                       25A, TP, 1 NO + 1 NC, 230 V AC                
   5. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   8. LTMR                                                                                
   9. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  10. SELECTOR SWITCH                       2P 2W, 6A , A/M                               
  11. ILLUMINATED PUSH BUTTON               START - GREEN, 24V DC, 1 NO                   
  12. ILLUMINATED PUSH BUTTON               STOP - RED, 24V DC, 1 NC                      
  13. LED INDICATION - TRIP                 AMBER, 24V DC                                 
  14. NEUTRAL LINK                                                                        
  15. CONTROL WIRE                          1 SQMM                                        
  16. CONTROL TERMINAL                                                                    
  17. POWER WIRE                            4 SQMM.                                       
  18. POWER TERMINAL                        6 SQMM.                                       
  19. LUG&FERULING                                                                        

## K-IMCC-STARTER-OUTGOING-7.5KW-DOL   (1 blocks, ---A)
   1. MPCB                                  18A, 10KA, MAGNETIC PROTECTION WITH ROTARY H  
   2. EXTENDED ROTARY HANDLE                IP54, BLACK FOR GV2L                          
   3. AUXILIARY CONTACT FOR MPCB            FAULT SIGNALLING CONTACT + 1NO CONTACT        
   4. POWER CONTACTOR                       25A, TP, 1 NO + 1 NC, 230 V AC                
   5. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     2 NO + 2 NC                                   
   8. LTMR                                                                                
   9. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  10. SELECTOR SWITCH                       2P 2W, 6A , A/M                               
  11. ILLUMINATED PUSH BUTTON               START - GREEN, 24V DC, 1 NO                   
  12. ILLUMINATED PUSH BUTTON               STOP - RED, 24V DC, 1 NC                      
  13. LED INDICATION - TRIP                 AMBER, 24V DC                                 
  14. NEUTRAL LINK                                                                        
  15. CONTROL WIRE                          1 SQMM                                        
  16. CONTROL TERMINAL                                                                    
  17. POWER WIRE                            4 SQMM.                                       
  18. POWER TERMINAL                        6 SQMM.                                       
  19. LUG&FERULING                                                                        

## K-IMCC-DT-ACB-INCOMER   (5 blocks, 1000.0-1600.0A)
   1. ACB                                   {rating_a}A 4P FRAME SIZE:1 EDO ACB, RELEASE  
   2. MOTOR MECHNISM - MCH                  INBUILT                                          [1250<=rating_a<=1600]
   3. SHUNT OPENING RELEASE                 INBUILT                                          [1250<=rating_a<=1600]
   4. OPENING COIL                          INBUILT                                          [1000<=rating_a<=1000]
   5. SHUNT CLOSING RELEASE                 INBUILT                                          [1250<=rating_a<=1600]
   6. CLOSING COIL - XF                     INBUILT                                       
   7. GEARED MOTOR DEVICE                   INBUILT                                          [1250<=rating_a<=1600]
   8. ACB FIX PART                          E1.2 W {poles_label} IU=2000 4P HR HR         
   9. MOTOR MECHANISM FOR ACB               INBUILT                                          [1000<=rating_a<=1000]
  10. POSITION CONTACT                      AUP 5 CONTACTS 400VAC SX E2.2...E6.2             [1250<=rating_a<=1600]
  11. KEY LOCK                              KLC-S KEY LOCK OPEN N.20005 E1.2                 [1250<=rating_a<=1600]
  12. LED INDICATION - R PHASE              RED, 230V AC                                  
  13. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
  14. LED INDICATION - B PHASE              BLUE, 230V AC                                 
  15. LED INDICATION - ON                   RED, 230V AC                                  
  16. LED INDICATION - OFF                  GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. LED INDICATION - SPRING CHARGED       BLUE, 230V AC                                    [1250<=rating_a<=1600]
  19. LED INDICATION -TEST POSITION         WHITE, 230V AC                                   [1250<=rating_a<=1600]
  20. LED INDICATION                        RED, 230V AC                                     [1250<=rating_a<=1600]
  21. LED INDICATION                        GREEN, 230V AC                                   [1250<=rating_a<=1600]
  22. M1M 20B - 1 MODBUS                                                                     [1000<=rating_a<=1000]
  23. LED INDICATION                        WHITE, 230V AC                                   [1250<=rating_a<=1600]
  24. DIGITAL AMP METER - 3 PHASE                                                            [1000<=rating_a<=1000]
  25. LED INDICATION                        BLUE, 230V AC                                    [1600<=rating_a<=1600]
  26. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  27. TNC SWITCH                            25A, 2TRIP + 2CLOSE                              [1250<=rating_a<=1600]
  28. DIGITAL VOLT METER - 3 PHASE                                                           [1000<=rating_a<=1000]
  29. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  30. FAN AND FILTER-6''                                                                     [1000<=rating_a<=1000]
  31. SELECTOR SWITCH                       6A, 1P 2W - L/R                                  [1250<=rating_a<=1600]
  32. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  33. MFM                                   EM6436H MULTIFUNCTION METER CL 1 , RS485         [1250<=rating_a<=1600]
  34. CT FOR METER                          {rating_a}/5A, 5 VA, CLASS 1                  
  35. CT WIRE                               2.5 SQMM.                                     
  36. CT TERMINAL                                                                            [1000<=rating_a<=1000]
  37. CT TERMINAL                                                                         
  38. CONTROL WIRE                          1.5 SQMM                                      
  39. CONTROL TERMINAL                                                                    
  40. LOTO ARRANGEMENT                                                                       [1250<=rating_a<=1600]
  41. LUGS & FERRULING                                                                    
  42. N-LINK                                                                                 [1000<=rating_a<=1000]

## K-IMCC-DT-ACB-INCOMER-BUSCOUPLER   (4 blocks, 1250.0-1600.0A)
   1. ACB                                   {rating_a}A 4P FRAME SIZE:1 EDO ACB, RELEASE  
   2. MOTOR MECHNISM - MCH                  INBUILT                                       
   3. SHUNT OPENING RELEASE                 INBUILT                                       
   4. SHUNT CLOSING RELEASE                 INBUILT                                       
   5. CLOSING COIL - XF                     INBUILT                                       
   6. GEARED MOTOR DEVICE                   INBUILT                                       
   7. ACB FIX PART                          E1.2 W {poles_label} IU=2000 4P HR HR         
   8. POSITION CONTACT                      AUP 5 CONTACTS 400VAC SX E2.2...E6.2          
   9. KEY LOCK                              KLC-S KEY LOCK OPEN N.20005 E1.2              
  10. LED INDICATION - ON                   RED, 230V AC                                  
  11. LED INDICATION - OFF                  GREEN, 230V AC                                
  12. LED INDICATION - TRIP                 AMBER, 230V AC                                
  13. LED INDICATION - SPRING CHARGED       BLUE, 230V AC                                 
  14. LED INDICATION -TEST POSITION         WHITE, 230V AC                                
  15. LED INDICATION                        GREEN, 230V AC                                
  16. LED INDICATION                        WHITE, 230V AC                                
  17. LED INDICATION                        BLUE, 230V AC                                 
  18. LED INDICATION                        RED, 230V AC                                  
  19. TNC SWITCH                            25A, 2TRIP + 2CLOSE                           
  20. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. CONTROL WIRE                          1.5 SQMM                                      
  23. CONTROL TERMINAL                                                                    
  24. LOTO ARRANGEMENT                                                                    
  25. LUGS & FERRULING                                                                    

## K-IMCC-DT-CONTROL_TRANSFORMER-INCOMER   (9 blocks, ---A)
   1. CONTROL TRANSFORMER                   415/230V, 2.5 KVA                             
   2. I/C MCB                               10A, DP, 10 KA, C CURVE                       
   3. O/G MCB                               16A, DP, 10 KA, C CURVE                       
   4. LED INDICATION - ON                   RED, 230V AC                                  
   5. POWER CONTACTOR                       12A, 1 NO , 230V AC - A09-30-10               
   6. SELECTOR SWITCH WITH OFF              16A, 2P 2W - AUTO/MANUAL & L/R                
   7. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
   8. CONTROL WIRE                          2.5 SQMM                                      
   9. CONTROL WIRE                          1.5 SQMM                                      
  10. CONTROL TERMINAL                      2.5 SQMM                                      
  11. LUGS & FERRULING                                                                    

## K-IMCC-DT-CONTROL_TRANSFORMER-INCOMER-2KVA   (2 blocks, ---A)
   1. CONTROL TRANSFORMER                   415/230V, 2 KVA                               
   2. I/C MCB                               6A, FP, 10 KA, C CURVE                        
   3. O/G MCB                               6A, DP, 10 KA, C CURVE                        
   4. CONTROL WIRE                          1 SQMM                                        
   5. CONTROL TERMINAL                      2.5 SQMM                                      
   6. LUGS & FERRULING                                                                    

## K-IMCC-DT-IMCC_MODULE-OUTGOING   (8 blocks, ---A)
   1. MANAGED ETHERNET SWITCH               24PORT MANAGED INDUSTRIAL ETHERNET SWITCH     
   2. MANAGED ETHERNET SWITCH               16 PORT MANAGED INDUSTRIAL ETHERNET SWITCH       [REVIEW (3/8)]
   3. MANAGED ETHERNET SWITCH               8PORT MANAGED INDUSTRIAL ETHERNET SWITCH         [REVIEW (1/8)]
   4. SMPS                                  10A , I/P:- 220VAC , O/P:- 24VDC              
   5. RS485 TO PROFINET CONVERTER                                                         
   6. REDUNDANCY MODULE                                                                   
   7. RJ45 CONNECTOR                                                                      
   8. LAPTOP (COMMON FOR ALL PANELS)                                                      
   9. LICENSE (COMMON FOR ALL PANELS)       FIM UMC EDITION, SINGLE USER LICENSE          
  10. OPERATING PANEL                       OPERATING PANEL_UMC100-PAN                    
  11. MCB                                   6A, DP, 10 KA, C CURVE                        
  12. CABLE FOR OPERATING PANEL             1.5 M EXT. CABLE WITH DOOR MOUNTING SET_UMCP  
  13. MCB                                   16A, DP, 10 KA, C CURVE                       
  14. CAT 6 CABLE                           PROFINET STANDARD CAT-6 CABLE                 
  15. MODBUS CABLE                          1 SQMM                                        
  16. CONTROL WIRE                          2.5 SQMM                                      
  17. CONTROL TERMINAL                                                                    
  18. LUGS & FERRULING                                                                    
  19. GENERAL:- PROCESS MCC PANEL - 3_VC                                                     [REVIEW (1/8)]
  20. GENERAL:- PROCESS MCC PANEL -4 _FEC                                                    [REVIEW (1/8)]
  21. GENERAL:- PM5_TANK FARM                                                                [REVIEW (1/8)]
  22. GENERAL:- UTILITY PANEL                                                                [REVIEW (1/8)]
  23. GENERAL:- WAREHOUSE PDB                                                                [REVIEW (1/8)]
  24. GENERAL:- PROCESS MCC PANEL-1_CEC                                                      [REVIEW (1/8)]
  25. GENERAL:- MCC PANEL-2_TEA                                                              [REVIEW (1/8)]
  26. GENERAL:- DEHYDRATION PLANT                                                            [REVIEW (1/8)]

## K-IMCC-DT-MCCB-INCOMER   (6 blocks, 250.0-630.0A)
   1. MCCB                                  {rating_a}A 4P {ka} KA MCCB, RELEASE: EKIP T  
   2. SPREADER LINK                         {poles_label} - XT5 630                          [REVIEW (1/6)]
   3. SPREADER LINK WITH PHASE BARRIER      {poles_label} - SET OF 8                         [REVIEW (5/6)]
   4. EXTENDED ROTARY HANDLE                XT5                                           
   5. SHUNT RELEASE                                                                          [REVIEW (5/6)]
   6. LED INDICATION - R PHASE              RED, 230V AC                                  
   7. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   8. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   9. LED INDICATION - ON                   RED, 230V AC                                  
  10. AUXILIARY CONTACT                     FOR ON, OFF & TRIP - XT5                         [REVIEW (1/6)]
  11. LED INDICATION - OFF                  GREEN, 230V AC                                
  12. SELECTOR SWITCH                       6A, 1P 2W - L/R                                  [REVIEW (1/6)]
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. M1M 20B - 1 MODBUS                                                                     [REVIEW (1/6)]
  15. DIGITAL AMP METER - 3 PHASE                                                            [REVIEW (1/6)]
  16. AUXILIARY CONTACT BLOCK FOR MCCB                                                       [REVIEW (5/6)]
  17. DIGITAL VOLT METER - 3 PHASE                                                           [REVIEW (1/6)]
  18. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC                  [REVIEW (5/6)]
  19. SPACE HEATER                                                                           [REVIEW (1/6)]
  20. MFM                                   EM6436H MULTIFUNCTION METER CL 1 , RS485         [REVIEW (5/6)]
  21. THERMOSTAT                                                                             [REVIEW (1/6)]
  22. CT FOR METER                          {rating_a}/5A, 5 VA, CLASS 1                  
  23. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  24. CONTROL MCB                           6A, DP, 10 KA, C CURVE                           [REVIEW (1/6)]
  25. NEUTRAL LINK                                                                           [REVIEW (1/6)]
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. LUGS & FERRULING                                                                    

## K-IMCC-DT-MCCB-OUTGOING   (31 blocks, 32.0-400.0A)
   1. MCCB                                  {rating_a}A 3P {ka} KA MCCB, RELEASE: TMD (A  
   2. SPREADER LINK WITH PHASE BARRIER      {poles_label} - SET OF 6                         [REVIEW (22/31)]
   3. EXTENDED ROTARY HANDLE                                                                 [REVIEW (29/31)]
   4. LED INDICATION - R PHASE              RED, 230V AC                                     [400<=rating_a<=400]
   5. LED INDICATION - ON                   RED, 230V AC                                     [REVIEW (29/31)]
   6. LED INDICATION - Y PHASE              YELLOW, 230V AC                                  [400<=rating_a<=400]
   7. LED INDICATION - OFF                  GREEN, 230V AC                                   [REVIEW (29/31)]
   8. LED INDICATION - B PHASE              BLUE, 230V AC                                    [400<=rating_a<=400]
   9. LED INDICATION - TRIP                 AMBER, 230V AC                                   [REVIEW (29/31)]
  10. EXTENDED ROTERY HANDLE                XT1 160                                          [REVIEW (1/31)]
  11. ROTERY HANDLE                                                                          [REVIEW (1/31)]
  12. AUXILIARY CONTACT BLOCK FOR MCCB      CABLED AUX-C 1Q+1SY 250V AC/DC, MCCB FRAME:      [REVIEW (29/31)]
  13. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [REVIEW (18/31)]
  14. MFM                                   EM6436H MULTIFUNCTION METER CL 1 , RS485         [160<=rating_a<=400]
  15. CT FOR METER                          {rating_a}/5A, 5 VA, CLASS 1                     [REVIEW (29/31)]
  16. CONTROL MCB                           6A, DP, 10 KA, C CURVE                           [REVIEW (29/31)]
  17. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [160<=rating_a<=400]
  18. NEUTRAL LINK                                                                           [250<=rating_a<=400]
  19. CT WIRE                               2.5 SQMM.                                        [REVIEW (29/31)]
  20. CT TERMINAL                                                                            [REVIEW (29/31)]
  21. POWER WIRE                            {power_wire_sqmm} SQMM.                          [REVIEW (9/31)]
  22. CONTROL WIRE                          1.5 SQMM                                         [REVIEW (29/31)]
  23. CONTROL TERMINAL                                                                       [REVIEW (29/31)]
  24. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [REVIEW (9/31)]
  25. LUGS & FERRULING                                                                       [REVIEW (29/31)]
  26. GENERAL:- AIR COMPRESSOR PDB                                                           [REVIEW (1/31)]

## K-IMCC-DT-STARTER-OUTGOING-0.37KW-DOL   (2 blocks, ---A)
   1. MPCB                                  2.5A 100KA MPCB, RELEASE: SHORT CIRCUIT PROT  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MPCB    1 NO + 1 NC , SIGNALLING CONTACT              
   4. POWER CONTACTOR                       9A, 1 NO , 230V AC - A09-30-10                
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   6. SURGE SUPPRESSOR                      250...440V AC/DC                              
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
   9. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  10. RJ45 CONNECTOR                                                                      
  11. LED INDICATION - ON                   RED, 230V AC                                  
  12. LED INDICATION - OFF                  GREEN, 230V AC                                
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  15. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  16. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  17. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  18. CONTROL WIRE                          1.5 SQMM                                      
  19. CONTROL TERMINAL                                                                    
  20. POWER WIRE                            2.5 SQMM.                                     
  21. POWER TERMINAL                        6 SQMM.                                       
  22. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-1.5KW-DOL   (3 blocks, ---A)
   1. MPCB                                  10A 100KA MPCB, RELEASE: SHORT CIRCUIT PROTE  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MPCB    1 NO + 1 NC , SIGNALLING CONTACT              
   4. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   6. SURGE SUPPRESSOR                      250...440V AC/DC                              
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
   9. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  10. RJ45 CONNECTOR                                                                      
  11. LED INDICATION - ON                   RED, 230V AC                                  
  12. LED INDICATION - OFF                  GREEN, 230V AC                                
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  15. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  16. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  17. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  18. CONTROL WIRE                          1.5 SQMM                                      
  19. CONTROL TERMINAL                                                                    
  20. POWER WIRE                            2.5 SQMM.                                     
  21. POWER TERMINAL                        6 SQMM.                                       
  22. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-11KW-SD   (5 blocks, ---A)
   1. MCCB                                  80A 3P {ka} KA MCCB, RELEASE: MA (MAGNETIC O  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. POWER CONTACTOR                       32A, 1 NO , 230V AC - A30-30-10               
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   6. SURGE SUPPRESSOR                      250...440V AC/DC                              
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
   9. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  10. RJ45 CONNECTOR                                                                      
  11. LED INDICATION - ON                   RED, 230V AC                                  
  12. LED INDICATION - OFF                  GREEN, 230V AC                                
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  15. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  16. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  17. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                          
  18. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  19. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  20. CT FOR METER                          60/5A, 5 VA, CLASS 1                          
  21. CT WIRE                               2.5 SQMM.                                     
  22. CT TERMINAL                                                                         
  23. CONTROL WIRE                          1.5 SQMM                                      
  24. CONTROL TERMINAL                                                                    
  25. POWER WIRE                            10 SQMM                                       
  26. POWER WIRE                            4 SQMM                                        
  27. POWER TERMINAL                        6 SQMM.                                       
  28. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-15KW-SD   (6 blocks, ---A)
   1. MPCB                                  25 - 32A, MANUAL MOTOR STARTERS WITH SHORT C     [REVIEW (2/6)]
   2. MCCB                                  80A 3P {ka} KA MCCB, RELEASE: MA (MAGNETIC O     [REVIEW (4/6)]
   3. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR      [REVIEW (5/6)]
   4. EXTENDED ROTARY HANDLE                MSHD - HANDLE                                    [REVIEW (1/6)]
   5. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                              [REVIEW (4/6)]
   6. TRIP ALARM CONTACT FOR MPCB           2 NO + 2NC                                       [REVIEW (1/6)]
   7. ROM- FOR MPCB                                                                          [REVIEW (1/6)]
   8. POWER CONTACTOR                       50A , 230V AC - A50-30-00                        [REVIEW (5/6)]
   9. CONTACTOR                             40A AMP 1 NO                                     [REVIEW (1/6)]
  10. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                      [REVIEW (4/6)]
  11. AUXILIARY CONTACT                     2 NO + 2 NC                                      [REVIEW (1/6)]
  12. ADD ON BLOCK OF CONTACTOR             2 NO + 2 NC                                      [REVIEW (1/6)]
  13. SURGE SUPPRESSOR                      250...440V AC/DC                                 [REVIEW (4/6)]
  14. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
  15. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  16. PROTOCOL CONVERTER ETHERNET                                                            [REVIEW (2/6)]
  17. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                       [REVIEW (4/6)]
  18. RJ45 CONNECTOR                                                                         [REVIEW (4/6)]
  19. AUXILIARY CONTACT                     2 NO + 2 NC                                      [REVIEW (1/6)]
  20. SELECTOR SWITCH- LOCAL/REMOTE         2P 2W, 6A , L/R                                  [REVIEW (1/6)]
  21. LED INDICATION - TRIP                 AMBER, 230V AC                                   [REVIEW (4/6)]
  22. LED INDICATION - ON                   RED, 230V AC                                  
  23. LED INDICATION - OFF                  GREEN, 230V AC                                
  24. SELECTOR SWITCH- FW/RW                2P 2W, 6A , F/R                                  [REVIEW (2/6)]
  25. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC                  [REVIEW (5/6)]
  26. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                          
  27. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                     [REVIEW (5/6)]
  28. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                             [REVIEW (5/6)]
  29. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  30. ILLUMINATED PUSH BUTTON-STOP          RED, 230V AC                                     [REVIEW (1/6)]
  31. ILLUMINATED PUSH BUTTON-START         GREEN, 230V AC                                   [REVIEW (1/6)]
  32. LED INDICATION - TRIP/MOTOR           AMBER, 230V AC                                   [REVIEW (1/6)]
  33. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [REVIEW (4/6)]
  34. 2 TRIP                                AMBER, 230V AC                                   [REVIEW (1/6)]
  35. CT FOR METER                          60/5A, 5 VA, CLASS 1                             [REVIEW (4/6)]
  36. LED INDICATION - MOTOR-1 TRIP / MOTOR-2 TRIPAMBER, 230V AC                                   [REVIEW (1/6)]
  37. CT WIRE                               2.5 SQMM.                                        [REVIEW (4/6)]
  38. CT TERMINAL                                                                            [REVIEW (4/6)]
  39. NEUTRAL LINK                                                                           [REVIEW (2/6)]
  40. CONTROL WIRE                          1.5 SQMM                                      
  41. CONTROL TERMINAL                                                                    
  42. POWER WIRE                            16 SQMM                                       
  43. POWER WIRE                            10 SQMM                                          [REVIEW (4/6)]
  44. POWER TERMINAL                        16 SQMM.                                      
  45. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-18.5KW-SD   (1 blocks, ---A)
   1. MCCB                                  80A 3P {ka} KA MCCB, RELEASE: MA (MAGNETIC O  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. POWER CONTACTOR                       50A , 230V AC - A50-30-00                     
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   6. SURGE SUPPRESSOR                      250...440V AC/DC                              
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
   9. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  10. RJ45 CONNECTOR                                                                      
  11. LED INDICATION - ON                   RED, 230V AC                                  
  12. LED INDICATION - OFF                  GREEN, 230V AC                                
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  15. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  16. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  17. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                          
  18. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  19. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  20. CT FOR METER                          60/5A, 5 VA, CLASS 1                          
  21. CT WIRE                               2.5 SQMM.                                     
  22. CT TERMINAL                                                                         
  23. CONTROL WIRE                          1.5 SQMM                                      
  24. CONTROL TERMINAL                                                                    
  25. POWER WIRE                            16 SQMM                                       
  26. POWER WIRE                            10 SQMM                                       
  27. POWER TERMINAL                        16 SQMM.                                      
  28. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-2.2KW-DOL   (8 blocks, ---A)
   1. MPCB                                  10A 100KA MPCB, RELEASE: SHORT CIRCUIT PROTE  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MPCB    1 NO + 1 NC , SIGNALLING CONTACT              
   4. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   6. SURGE SUPPRESSOR                      250...440V AC/DC                              
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
   9. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  10. RJ45 CONNECTOR                                                                      
  11. LED INDICATION - ON                   RED, 230V AC                                  
  12. LED INDICATION - OFF                  GREEN, 230V AC                                
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  15. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  16. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  17. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  18. CONTROL WIRE                          1.5 SQMM                                      
  19. CONTROL TERMINAL                                                                    
  20. POWER WIRE                            2.5 SQMM.                                     
  21. POWER TERMINAL                        6 SQMM.                                       
  22. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-3.7KW-DOL   (6 blocks, ---A)
   1. MPCB                                  20A 100KA MPCB, RELEASE: SHORT CIRCUIT PROTE  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MPCB    1 NO + 1 NC , SIGNALLING CONTACT              
   4. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   6. SURGE SUPPRESSOR                      250...440V AC/DC                              
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
   9. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  10. RJ45 CONNECTOR                                                                      
  11. LED INDICATION - ON                   RED, 230V AC                                  
  12. LED INDICATION - OFF                  GREEN, 230V AC                                
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  15. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  16. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  17. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  18. CONTROL WIRE                          1.5 SQMM                                      
  19. CONTROL TERMINAL                                                                    
  20. POWER WIRE                            4 SQMM.                                       
  21. POWER TERMINAL                        6 SQMM.                                       
  22. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-30KW-SD   (2 blocks, ---A)
   1. MCCB                                  100A 3P {ka} KA MCCB, RELEASE: MA (MAGNETIC   
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. EARTH FAULT RELAY                     EARTH FAULT MONITORING RELAY, AUXILIARY VOLT  
   5. CBCT                                                                                
   6. POWER CONTACTOR                       65A , 230V AC - A63-30-00                     
   7. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   8. SURGE SUPPRESSOR                      250...440V AC/DC                              
   9. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  10. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
  11. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  12. CURRENT TRANSFORMER FOR IMCC          60...185 A AC                                 
  13. RJ45 CONNECTOR                                                                      
  14. LED INDICATION - ON                   RED, 230V AC                                  
  15. LED INDICATION - OFF                  GREEN, 230V AC                                
  16. LED INDICATION - TRIP                 AMBER, 230V AC                                
  17. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  18. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  19. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  20. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  23. CT FOR METER                          100/5A, 5 VA, CLASS 1                         
  24. CT WIRE                               2.5 SQMM.                                     
  25. CT TERMINAL                                                                         
  26. CONTROL WIRE                          1.5 SQMM                                      
  27. CONTROL TERMINAL                                                                    
  28. POWER WIRE                            35 SQMM                                       
  29. POWER WIRE                            16 SQMM                                       
  30. POWER TERMINAL                        25 SQMM.                                      
  31. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-45KW-SD   (2 blocks, ---A)
   1. MCCB                                  100A 3P {ka} KA MCCB, RELEASE: MA (MAGNETIC   
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. EARTH FAULT RELAY                     EARTH FAULT MONITORING RELAY, AUXILIARY VOLT  
   5. CBCT                                                                                
   6. POWER CONTACTOR                       75A , 230V AC - A75-30-00                     
   7. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   8. SURGE SUPPRESSOR                      250...440V AC/DC                              
   9. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  10. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
  11. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  12. CURRENT TRANSFORMER FOR IMCC          60...185 A AC                                 
  13. RJ45 CONNECTOR                                                                      
  14. LED INDICATION - ON                   RED, 230V AC                                  
  15. LED INDICATION - OFF                  GREEN, 230V AC                                
  16. LED INDICATION - TRIP                 AMBER, 230V AC                                
  17. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  18. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  19. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  20. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  23. CT FOR METER                          100/5A, 5 VA, CLASS 1                         
  24. CT WIRE                               2.5 SQMM.                                     
  25. CT TERMINAL                                                                         
  26. CONTROL WIRE                          1.5 SQMM                                      
  27. CONTROL TERMINAL                                                                    
  28. POWER WIRE                            50 SQMM                                       
  29. POWER WIRE                            35 SQMM                                       
  30. POWER TERMINAL                        50 SQMM.                                      
  31. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-5.5KW-DOL   (9 blocks, ---A)
   1. MPCB                                  20A 100KA MPCB, RELEASE: SHORT CIRCUIT PROTE  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR      [REVIEW (8/9)]
   3. EXTENDED ROTARY HANDLE                MSHD - HANDLE                                    [REVIEW (1/9)]
   4. ROM- FOR MPCB                                                                          [REVIEW (1/9)]
   5. AUXILIARY CONTACT OF TRIP FOR MPCB    1 NO + 1 NC , SIGNALLING CONTACT                 [REVIEW (7/9)]
   6. TRIP ALARM CONTACT FOR MPCB           2 NO + 2NC                                       [REVIEW (2/9)]
   7. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                      [REVIEW (8/9)]
   9. SURGE SUPPRESSOR                      250...440V AC/DC                                 [REVIEW (7/9)]
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
  12. AUXILIARY CONTACT                     2 NO + 2 NC                                      [REVIEW (1/9)]
  13. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                       [REVIEW (7/9)]
  14. RJ45 CONNECTOR                                                                         [REVIEW (7/9)]
  15. PROTOCOL CONVERTER ETHERNET           EIU32.0                                          [REVIEW (2/9)]
  16. LED INDICATION - ON                   RED, 230V AC                                     [REVIEW (8/9)]
  17. LED INDICATION - OFF                  GREEN, 230V AC                                   [REVIEW (7/9)]
  18. PUSH BUTTON -START                    START - GREEN, 230V AC, 1 NO                     [REVIEW (1/9)]
  19. LED INDICATION - TRIP                 AMBER, 230V AC                                   [REVIEW (8/9)]
  20. PUSH BUTTON -STOP                     RED- GREEN, 230V AC, 1 NO                        [REVIEW (1/9)]
  21. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                     [REVIEW (7/9)]
  22. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC                  [REVIEW (7/9)]
  23. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  24. AUXILIARY CONTACT                     2 NO + 2 NC                                      [REVIEW (1/9)]
  25. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  26. ILLUMINATED PUSH BUTTON-RUN           RED, 230V AC                                     [REVIEW (2/9)]
  27. NEUTRAL LINK                                                                           [REVIEW (1/9)]
  28. CONTROL WIRE                          1.5 SQMM                                         [REVIEW (8/9)]
  29. CONTROL TERMINAL                                                                       [REVIEW (8/9)]
  30. POWER WIRE                            4 SQMM.                                          [REVIEW (8/9)]
  31. POWER TERMINAL                        6 SQMM.                                          [REVIEW (8/9)]
  32. LUG&FERULING                                                                           [REVIEW (1/9)]
  33. LUGS & FERRULING                                                                       [REVIEW (7/9)]

## K-IMCC-DT-STARTER-OUTGOING-55KW-SD   (1 blocks, ---A)
   1. MCCB                                  160A 3P {ka} KA MCCB, RELEASE: MA (MAGNETIC   
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. EARTH FAULT RELAY                     EARTH FAULT MONITORING RELAY, AUXILIARY VOLT  
   5. CBCT                                                                                
   6. POWER CONTACTOR                       75A , 230V AC - A75-30-00                     
   7. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   8. SURGE SUPPRESSOR                      250...440V AC/DC                              
   9. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  10. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
  11. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  12. CURRENT TRANSFORMER FOR IMCC          60...185 A AC                                 
  13. RJ45 CONNECTOR                                                                      
  14. LED INDICATION - ON                   RED, 230V AC                                  
  15. LED INDICATION - OFF                  GREEN, 230V AC                                
  16. LED INDICATION - TRIP                 AMBER, 230V AC                                
  17. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  18. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  19. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  20. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  23. CT FOR METER                          160/5A, 5 VA, CLASS 1                         
  24. CT WIRE                               2.5 SQMM.                                     
  25. CT TERMINAL                                                                         
  26. CONTROL WIRE                          1.5 SQMM                                      
  27. CONTROL TERMINAL                                                                    
  28. POWER WIRE                            70 SQMM                                       
  29. POWER WIRE                            35 SQMM                                       
  30. POWER TERMINAL                        50 SQMM.                                      
  31. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-7.5KW-DOL   (6 blocks, ---A)
   1. MPCB                                  32A 50KA MPCB, RELEASE: SHORT CIRCUIT PROTEC  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MPCB    1 NO + 1 NC , SIGNALLING CONTACT              
   4. POWER CONTACTOR                       32A, 1 NO , 230V AC - A30-30-10               
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   6. SURGE SUPPRESSOR                      250...440V AC/DC                              
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
   9. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  10. RJ45 CONNECTOR                                                                      
  11. LED INDICATION - ON                   RED, 230V AC                                  
  12. LED INDICATION - OFF                  GREEN, 230V AC                                
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  15. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  16. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  17. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  18. CONTROL WIRE                          1.5 SQMM                                      
  19. CONTROL TERMINAL                                                                    
  20. POWER WIRE                            10 SQMM                                       
  21. POWER TERMINAL                        16 SQMM.                                      
  22. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-75KW-SD   (1 blocks, ---A)
   1. MCCB                                  160A 3P {ka} KA MCCB, RELEASE: MA (MAGNETIC   
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. EARTH FAULT RELAY                     EARTH FAULT MONITORING RELAY, AUXILIARY VOLT  
   5. CBCT                                                                                
   6. POWER CONTACTOR                       96A , 230V AC - A95-30-11                     
   7. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   8. SURGE SUPPRESSOR                      250...440V AC/DC                              
   9. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  10. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
  11. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  12. CURRENT TRANSFORMER FOR IMCC          60...185 A AC                                 
  13. RJ45 CONNECTOR                                                                      
  14. LED INDICATION - ON                   RED, 230V AC                                  
  15. LED INDICATION - OFF                  GREEN, 230V AC                                
  16. LED INDICATION - TRIP                 AMBER, 230V AC                                
  17. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  18. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  19. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  20. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  23. CT FOR METER                          160/5A, 5 VA, CLASS 1                         
  24. CT WIRE                               2.5 SQMM.                                     
  25. CT TERMINAL                                                                         
  26. CONTROL WIRE                          1.5 SQMM                                      
  27. CONTROL TERMINAL                                                                    
  28. POWER WIRE                            70 SQMM                                       
  29. POWER WIRE                            35 SQMM                                       
  30. POWER TERMINAL                        50 SQMM.                                      
  31. LUGS & FERRULING                                                                    

## K-IMCC-DT-STARTER-OUTGOING-9.3KW-SD   (2 blocks, ---A)
   1. MCCB                                  80A 3P {ka} KA MCCB, RELEASE: MA (MAGNETIC O  
   2. EXTENDED HANDLE FOR MPCB              MSHD HANDLE, TYPE: MSHD-LB1 BLACK IN COLOUR   
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. POWER CONTACTOR                       32A, 1 NO , 230V AC - A30-30-10               
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   6. SURGE SUPPRESSOR                      250...440V AC/DC                              
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. IMCC MODULE                           UNIVERSAL MOTOR CONTROLLER 110-240 V AC/DC W  
   9. IO INTERFACE                          PNU32.0 PROFINET INTERFACE                    
  10. RJ45 CONNECTOR                                                                      
  11. LED INDICATION - ON                   RED, 230V AC                                  
  12. LED INDICATION - OFF                  GREEN, 230V AC                                
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  15. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  16. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  17. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                          
  18. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  19. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  20. CT FOR METER                          60/5A, 5 VA, CLASS 1                          
  21. CT WIRE                               2.5 SQMM.                                     
  22. CT TERMINAL                                                                         
  23. CONTROL WIRE                          1.5 SQMM                                      
  24. CONTROL TERMINAL                                                                    
  25. POWER WIRE                            10 SQMM                                       
  26. POWER WIRE                            4 SQMM                                        
  27. POWER TERMINAL                        6 SQMM.                                       
  28. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-1.1KW   (1 blocks, ---A)
   1. MCCB                                  32A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  1.1KW HEAVY DUTY                              
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   6" INCH                                       
  23. FILTER                                6" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          32/5A, 5 VA, CLASS 1                          
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            2.5 SQMM                                      
  31. POWER TERMINAL                        6 SQMM.                                       
  32. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-11KW   (2 blocks, ---A)
   1. MCCB                                  63A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  11KW HEAVY DUTY                               
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       32A, 1 NO , 230V AC - A30-30-10               
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   8" INCH                                       
  23. FILTER                                8" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          60/5A, 5 VA, CLASS 1                          
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            10 SQMM                                       
  31. POWER WIRE                            4 SQMM                                        
  32. POWER TERMINAL                        6 SQMM.                                       
  33. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-15KW   (6 blocks, ---A)
   1. MCCB                                  63A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X     [REVIEW (4/6)]
   3. SPREADER LINK                         TP - XT2 160                                     [REVIEW (1/6)]
   4. ROTERY HANDLE                                                                          [REVIEW (1/6)]
   5. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                              [REVIEW (4/6)]
   6. EXTENDED ROTARY HANDLE                XT2                                              [REVIEW (1/6)]
   7. INPUT CHOKE                                                                            [REVIEW (4/6)]
   8. SPREADER LINK - XT2                   KIT ES XT2 6PCS                                  [REVIEW (1/6)]
   9. VFD WITH DISPLAY & DOOR MOUNTING KIT  15KW HEAVY DUTY                                  [REVIEW (4/6)]
  10. VFD                                   15KW HEAVY DUTY                                  [REVIEW (2/6)]
  11. OUTPUT CHOKE                                                                           [REVIEW (4/6)]
  12. POWER CONTACTOR                       50A , 230V AC - A50-30-00                        [REVIEW (4/6)]
  13. AUXILIARY CONTACT                     2 NO + 2 NC                                      [REVIEW (2/6)]
  14. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                      [REVIEW (4/6)]
  15. SURGE SUPPRESSOR                      250...440V AC/DC                                 [REVIEW (4/6)]
  16. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [REVIEW (5/6)]
  17. MULTITURN POT WITH DIAL                                                                [REVIEW (2/6)]
  18. RJ45 CONNECTOR                                                                         [REVIEW (4/6)]
  19. LED INDICATION - OFF                  GREEN, 230V AC                                   [REVIEW (4/6)]
  20. SELECTOR SWITCH-LOCAL/REMOTE          2P 2W, 6A , L/R                                  [REVIEW (1/6)]
  21. ILLUMINATED PUSH BUTTON-STOP          RED, 230V AC                                     [REVIEW (1/6)]
  22. LED INDICATION - ON                   RED, 230V AC                                  
  23. ILLUMINATED PUSH BUTTON-START         GREEN, 230V AC                                   [REVIEW (1/6)]
  24. LED INDICATION                        RED, 230V AC                                     [REVIEW (4/6)]
  25. LED INDICATION - TRIP                 AMBER, 230V AC                                
  26. ILLUMINATED PUSH BUTTON-RESET         AMBER, 230V AC                                   [REVIEW (1/6)]
  27. LED INDICATION                        GREEN, 230V AC                                   [REVIEW (4/6)]
  28. LED INDICATION - TRIP                 AMBER, 230V AC                                   [REVIEW (4/6)]
  29. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  30. PUSH BUTTON-SPEED DN                  SPEED INC - YELLOW, 1 NO                         [REVIEW (1/6)]
  31. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  32. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                     [REVIEW (4/6)]
  33. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                             [REVIEW (5/6)]
  34. PUSH BUTTON-SPEED UP                  SPEED DEC - BLUE, 1 NO                           [REVIEW (1/6)]
  35. NEUTRAL LINK                                                                           [REVIEW (2/6)]
  36. FAN                                   8" INCH                                       
  37. FUSE TB WITH FUSE GLASS                                                                [REVIEW (1/6)]
  38. FILTER                                8" INCH                                       
  39. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [REVIEW (4/6)]
  40. CT FOR METER                          60/5A, 5 VA, CLASS 1                             [REVIEW (4/6)]
  41. CT WIRE                               2.5 SQMM.                                        [REVIEW (4/6)]
  42. CT TERMINAL                                                                            [REVIEW (4/6)]
  43. CONTROL WIRE                          1.5 SQMM                                      
  44. CONTROL TERMINAL                                                                    
  45. POWER WIRE                            16 SQMM                                       
  46. POWER TERMINAL                        25 SQMM.                                      
  47. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-18.5KW   (2 blocks, ---A)
   1. MCCB                                  63A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  18.5KW HEAVY DUTY                             
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       50A , 230V AC - A50-30-00                     
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   8" INCH                                       
  23. FILTER                                8" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          60/5A, 5 VA, CLASS 1                          
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            16 SQMM                                       
  31. POWER TERMINAL                        25 SQMM.                                      
  32. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-2.2KW   (1 blocks, ---A)
   1. MCCB                                  32A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  2.2KW HEAVY DUTY                              
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   6" INCH                                       
  23. FILTER                                6" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          32/5A, 5 VA, CLASS 1                          
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            2.5 SQMM                                      
  31. POWER TERMINAL                        6 SQMM.                                       
  32. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-22KW   (1 blocks, ---A)
   1. MCCB                                  63A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  22KW HEAVY DUTY                               
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       50A , 230V AC - A50-30-00                     
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   8" INCH                                       
  23. FILTER                                8" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          60/5A, 5 VA, CLASS 1                          
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            16 SQMM                                       
  31. POWER TERMINAL                        25 SQMM.                                      
  32. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-3.7KW   (4 blocks, ---A)
   1. MCCB                                  32A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  3.7KW HEAVY DUTY                              
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   6" INCH                                       
  23. FILTER                                6" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          32/5A, 5 VA, CLASS 1                          
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            4 SQMM                                        
  31. POWER TERMINAL                        6 SQMM.                                       
  32. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-37.5KW   (1 blocks, ---A)
   1. MCCB                                  100A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTAB  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  37.5KW HEAVY DUTY                             
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       75A , 230V AC - A75-30-00                     
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   8" INCH                                       
  23. FILTER                                8" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          100/5A, 5 VA, CLASS 1                         
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            35 SQMM                                       
  31. POWER WIRE                            16 SQMM                                       
  32. POWER TERMINAL                        25 SQMM.                                      
  33. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-45KW   (1 blocks, ---A)
   1. MCCB                                  100A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTAB  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  45KW HEAVY DUTY                               
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       75A , 230V AC - A75-30-00                     
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   8" INCH                                       
  23. FILTER                                8" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          100/5A, 5 VA, CLASS 1                         
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            50 SQMM                                       
  31. POWER WIRE                            25 SQMM                                       
  32. POWER TERMINAL                        50 SQMM.                                      
  33. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-5.5KW   (1 blocks, ---A)
   1. MCCB                                  32A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  5.5KW HEAVY DUTY                              
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  23. CT FOR METER                          32/5A, 5 VA, CLASS 1                          
  24. CT WIRE                               2.5 SQMM.                                     
  25. CT TERMINAL                                                                         
  26. CONTROL WIRE                          1.5 SQMM                                      
  27. CONTROL TERMINAL                                                                    
  28. POWER WIRE                            4 SQMM                                        
  29. POWER TERMINAL                        6 SQMM.                                       
  30. LUGS & FERRULING                                                                    

## K-IMCC-DT-VFD-OUTGOING-7.5KW   (3 blocks, ---A)
   1. MCCB                                  63A 3P {ka} KA MCCB, RELEASE: TMD (ADJUSTABL  
   2. EXTENDED HANDLE FOR MPCB              EXTENDED F/P STANDARD RETURNED (250MM) FOR X  
   3. AUXILIARY CONTACT OF TRIP FOR MCCB    FOR ON , OFF & TRIP                           
   4. INPUT CHOKE                                                                         
   5. VFD WITH DISPLAY & DOOR MOUNTING KIT  7.5KW HEAVY DUTY                              
   6. OUTPUT CHOKE                                                                        
   7. POWER CONTACTOR                       26A, 1 NO , 230V AC - A26-30-10               
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR2 NO + 2 NC                                   
   9. SURGE SUPPRESSOR                      250...440V AC/DC                              
  10. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  11. RJ45 CONNECTOR                                                                      
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. LED INDICATION - OFF                  GREEN, 230V AC                                
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION                        RED, 230V AC                                  
  16. LED INDICATION                        GREEN, 230V AC                                
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON                           START - GREEN, 230V AC, 1 NO                  
  19. EMG. STOP PUSH BUTTON                 RED, LATCHING, DIA-40 MM , 1 NC               
  20. SELECTOR SWITCH                       2P 2W, 6A, A/M , L/R                          
  21. CONTROL MCB                           6A, DP, 10 KA, C CURVE                        
  22. FAN                                   6" INCH                                       
  23. FILTER                                6" INCH                                       
  24. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-  
  25. CT FOR METER                          63/5A, 5 VA, CLASS 1                          
  26. CT WIRE                               2.5 SQMM.                                     
  27. CT TERMINAL                                                                         
  28. CONTROL WIRE                          1.5 SQMM                                      
  29. CONTROL TERMINAL                                                                    
  30. POWER WIRE                            10 SQMM                                       
  31. POWER TERMINAL                        16 SQMM.                                      
  32. LUGS & FERRULING                                                                    

## K-MCC-MCB-OUTGOING   (2 blocks, 63.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, C-CURVE, 10KA     
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-MCC-MCCB-INCOMER   (5 blocks, 250.0-630.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, MICROPR  
   2. SPREADER LINK WITH PHASE BARRIER      4P - 3VA24                                       [REVIEW (4/5)]
   3. SPREADER LINK                         {poles_label}                                    [400<=rating_a<=400]
   4. SHUNT RELEASE                         230V AC                                          [REVIEW (4/5)]
   5. EXTENDED ROTARY HANDLE                                                                 [400<=rating_a<=400]
   6. LED INDICATION - R                    RED, 230V AC                                     [REVIEW (4/5)]
   7. PHASE BARRIER                                                                          [400<=rating_a<=400]
   8. LED INDICATION - Y                    YELLOW, 230V AC                                  [REVIEW (4/5)]
   9. LED INDICATION - R PHASE              RED, 230V AC                                     [400<=rating_a<=400]
  10. LED INDICATION - B                    BLUE, 230V AC                                    [REVIEW (4/5)]
  11. LED INDICATION - Y PHASE              YELLOW, 230V AC                                  [400<=rating_a<=400]
  12. LED INDICATION - B PHASE              BLUE, 230V AC                                    [400<=rating_a<=400]
  13. LED INDICATION - TRIP                 AMBER, 230V AC                                
  14. LED INDICATION - ON                   RED, 230V AC                                  
  15. LED INDICATION - OFF                  GREEN, 230V AC                                
  16. AUXILIARY CONTACT                     FOR ON & OFF                                  
  17. AUXILIARY CONTACT                     FOR TRIP                                         [REVIEW (4/5)]
  18. EMERGENCY STOP MASHROOM ACTUACTOR     EMERGENCY STOP WITH INDICATION AND COVER         [REVIEW (4/5)]
  19. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [400<=rating_a<=400]
  20. MFM                                   HIGH PROFILE MFM (LED), CL 0.5S, DM, RS485,   
  21. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [REVIEW (4/5)]
  22. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [400<=rating_a<=400]
  23. MCB                                   6A, SP,10 KA, C CURVE                            [REVIEW (4/5)]
  24. MCB                                   16A, DP,10 KA, C CURVE                           [REVIEW (4/5)]
  25. NEUTRAL LINK                                                                        
  26. CT FOR METER                          600/5A, 10 VA, CLASS 0.5, RESIN CAST          
  27. CT WIRE                               2.5 SQMM                                      
  28. CT TERMINAL                                                                         
  29. CONTROL WIRE                          1.5 SQMM                                      
  30. CONTROL TERMINAL                      2.5 SQMM                                      
  31. LUGS & FERRULING                                                                       [400<=rating_a<=400]
  32. MISC(LUGS,FERRULE,ETC.)                                                                [REVIEW (4/5)]

## K-MCC-RCCB-OUTGOING   (1 blocks, 63.0-63.0A)
   1. RCCB                                  {rating_a}A, {poles_label}, 30MA              
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-MCC-STARTER-OUTGOING-11KW-DOL   (2 blocks, ---A)
   1. MCB                                   63A, TP, C-CURVE, 10KA                        
   2. FUSE                                  32A - SIZE 000                                
   3. FUSE BASE                             63A - SIZE 000                                
   4. POWER CONTACTOR                       40A, TP, 1 NO + 1 NC, 230V AC - S0            
   5. MPD                                   2 - 62.5A                                     
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  13. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  14. NEUTRAL LINK                                                                        
  15. CT WIRE FOR MPD                       1.5 SQMM                                      
  16. CONTROL WIRE                          1.5 SQMM                                      
  17. CONTROL TERMINAL                      2.5 SQMM                                      
  18. POWER WIRE                            6 SQ. MM                                      
  19. POWER TERMINAL                        10 SQ. MM                                     
  20. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-15KW-DOL   (2 blocks, ---A)
   1. MCB                                   63A, TP, C-CURVE, 10KA                        
   2. FUSE                                  40A - SIZE 000                                
   3. FUSE BASE                             63A - SIZE 000                                
   4. POWER CONTACTOR                       40A, TP, 1 NO + 1 NC, 230V AC - S0            
   5. MPD                                   2 - 62.5A                                     
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  13. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  14. NEUTRAL LINK                                                                        
  15. CT WIRE FOR MPD                       1.5 SQMM                                      
  16. CONTROL WIRE                          1.5 SQMM                                      
  17. CONTROL TERMINAL                      2.5 SQMM                                      
  18. POWER WIRE                            10 SQ. MM                                     
  19. POWER TERMINAL                        16 SQ. MM                                     
  20. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-15KW-SD   (2 blocks, ---A)
   1. MCB                                   50A, TP, 10 KA, C CURVE                       
   2. FUSE                                  40A - SIZE 000                                   [REVIEW (1/2)]
   3. MAIN CONTACTOR                        32A, 1 NO, 220V AC                               [REVIEW (1/2)]
   4. FUSE BASE                             63A - SIZE 000                                   [REVIEW (1/2)]
   5. DELTA CONTACTOR                       32A, 1 NC, 220V AC                               [REVIEW (1/2)]
   6. POWER CONTACTOR                       32A, TP, 1 NO + 1 NC, 230V AC - S0               [REVIEW (1/2)]
   7. STAR CONTACTOR                        18A, 1 NC, 220V AC                               [REVIEW (1/2)]
   8. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR1 NO + 1 NC                                      [REVIEW (1/2)]
   9. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [REVIEW (1/2)]
  10. MPD                                   2 - 62.5A                                     
  11. STAR-DELTA TIMER                      3 - 120 SEC, 240V AC                             [REVIEW (1/2)]
  12. AUXILIARY CONTACT                     1 NO + 1 NC                                      [REVIEW (1/2)]
  13. ILLUMINATED PUSH BUTTON               STOP - RED                                       [REVIEW (1/2)]
  14. LED INDICATION - ON                   RED, 230V AC                                     [REVIEW (1/2)]
  15. ILLUMINATION MODULE                   STOP - RED                                       [REVIEW (1/2)]
  16. LED INDICATION - OFF                  GREEN, 230V AC                                   [REVIEW (1/2)]
  17. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                      [REVIEW (1/2)]
  18. LED INDICATION - TRIP                 AMBER, 230V AC                                
  19. SELECTOR SWITCH-A/M                   2P, 2W WITH OFF                                  [REVIEW (1/2)]
  20. STAR DELTA TIMER                      230-400V AC                                      [REVIEW (1/2)]
  21. PLA RELAY WITH BASE                   230V AC, 2C/O                                    [REVIEW (1/2)]
  22. SELECTOR SWITCH                       6A, 2P 2W, A/M                                   [REVIEW (1/2)]
  23. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  24. NEUTRAL LINK                                                                        
  25. CONTROL WIRE - MPD                    1 SQMM                                           [REVIEW (1/2)]
  26. CT WIRE FOR MPD                       1.5 SQMM                                         [REVIEW (1/2)]
  27. CONTROL WIRE                          1 SQMM                                        
  28. CONTROL TERMINAL                      2.5 SQMM                                      
  29. POWER WIRE                            10 SQMM                                       
  30. POWER WIRE                            6 SQMM                                        
  31. POWER TERMINAL                        10 SQMM                                       
  32. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-18.5KW-DOL   (3 blocks, ---A)
   1. MCB                                   63A, TP, C-CURVE, 10KA                        
   2. FUSE                                  50A - SIZE 000                                
   3. FUSE BASE                             63A - SIZE 000                                
   4. POWER CONTACTOR                       50A, TP, 1 NO + 1 NC, 230V AC - S2            
   5. MPD                                   2 - 62.5A                                     
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  13. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  14. NEUTRAL LINK                                                                        
  15. CT WIRE FOR MPD                       1.5 SQMM                                      
  16. CONTROL WIRE                          1.5 SQMM                                      
  17. CONTROL TERMINAL                      2.5 SQMM                                      
  18. POWER WIRE                            10 SQ. MM                                     
  19. POWER TERMINAL                        16 SQ. MM                                     
  20. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-2.2KW-DOL   (1 blocks, ---A)
   1. MCB                                   16A, TP, 10 KA, C CURVE                       
   2. POWER CONTACTOR                       12A, 1 NO, 220V AC                            
   3. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR1 NO + 1 NC                                   
   4. MPD                                   0.8 - 25A                                     
   5. LED INDICATION - ON                   RED, 230V AC                                  
   6. LED INDICATION - OFF                  GREEN, 230V AC                                
   7. LED INDICATION - TRIP                 AMBER, 230V AC                                
   8. SELECTOR SWITCH-A/M                   2P, 2W WITH OFF                               
   9. PLA RELAY WITH BASE                   230V AC, 2C/O                                 
  10. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  11. NEUTRAL LINK                                                                        
  12. CONTROL WIRE - MPD                    1 SQMM                                        
  13. CONTROL WIRE                          1 SQMM                                        
  14. CONTROL TERMINAL                      2.5 SQMM                                      
  15. POWER WIRE                            4 SQMM.                                       
  16. POWER TERMINAL                        6 SQMM                                        
  17. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-22KW-SD   (3 blocks, ---A)
   1. MCCB                                  100A, TP, {ka} KA, MOTOR STARTER PROTECTION,  
   2. FUSE                                  63A - SIZE 000                                
   3. FUSE BASE                             100A - SIZE 000                               
   4. POWER CONTACTOR                       50A, TP, 1 NO + 1 NC, 230V AC - S2            
   5. MPD                                   2 - 62.5A                                     
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. STAR DELTA TIMER                      230-400V AC                                   
  13. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  14. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  15. NEUTRAL LINK                                                                        
  16. CT WIRE FOR MPD                       1.5 SQMM                                      
  17. CONTROL WIRE                          1.5 SQMM                                      
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            25 SQ. MM                                     
  20. POWER WIRE                            16 SQ. MM                                     
  21. POWER TERMINAL                        50 SQ. MM                                     
  22. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-3.7KW-DOL   (1 blocks, ---A)
   1. MCB                                   20A, TP, 10 KA, C CURVE                       
   2. POWER CONTACTOR                       18A, 1 NO, 220V AC                            
   3. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR1 NO + 1 NC                                   
   4. MPD                                   0.8 - 25A                                     
   5. LED INDICATION - ON                   RED, 230V AC                                  
   6. LED INDICATION - OFF                  GREEN, 230V AC                                
   7. LED INDICATION - TRIP                 AMBER, 230V AC                                
   8. SELECTOR SWITCH-A/M                   2P, 2W WITH OFF                               
   9. PLA RELAY WITH BASE                   230V AC, 2C/O                                 
  10. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  11. NEUTRAL LINK                                                                        
  12. CONTROL WIRE - MPD                    1 SQMM                                        
  13. CONTROL WIRE                          1 SQMM                                        
  14. CONTROL TERMINAL                      2.5 SQMM                                      
  15. POWER WIRE                            4 SQMM.                                       
  16. POWER TERMINAL                        6 SQMM                                        
  17. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-30KW-SD   (2 blocks, ---A)
   1. MCCB                                  125A, TP, {ka} KA, MOTOR STARTER PROTECTION,  
   2. FUSE                                  100A - SIZE 000                               
   3. FUSE BASE                             160A - SIZE 000                               
   4. POWER CONTACTOR                       65A, TP, 1 NO + 1 NC, 230V AC - S2            
   5. MPD                                   4 - 125A                                      
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. STAR DELTA TIMER                      230-400V AC                                   
  13. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  14. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  15. NEUTRAL LINK                                                                        
  16. CT WIRE FOR MPD                       1.5 SQMM                                      
  17. CONTROL WIRE                          1.5 SQMM                                      
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            25 SQ. MM                                     
  20. POWER WIRE                            16 SQ. MM                                     
  21. POWER TERMINAL                        50 SQ. MM                                     
  22. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-37KW-SD   (3 blocks, ---A)
   1. MCCB                                  125A, TP, {ka} KA, MOTOR STARTER PROTECTION,  
   2. FUSE                                  100A - SIZE 000                               
   3. FUSE BASE                             160A - SIZE 000                               
   4. POWER CONTACTOR                       65A, TP, 1 NO + 1 NC, 230V AC - S2            
   5. MPD                                   4 - 125A                                      
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. STAR DELTA TIMER                      230-400V AC                                   
  13. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  14. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  15. NEUTRAL LINK                                                                        
  16. CT WIRE FOR MPD                       1.5 SQMM                                      
  17. CONTROL WIRE                          1.5 SQMM                                      
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            35 SQ. MM                                     
  20. POWER WIRE                            25 SQ. MM                                     
  21. POWER TERMINAL                        50 SQ. MM                                     
  22. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-45KW-SD   (1 blocks, ---A)
   1. MCCB                                  160A, TP, {ka} KA, MOTOR STARTER PROTECTION,  
   2. SPREADER LINK WITH PHASE BARRIER      TP - 3VM12                                    
   3. FUSE                                  125A - SIZE 00                                
   4. FUSE BASE                             160A - SIZE 00                                
   5. POWER CONTACTOR                       80A, TP, 1 NO + 1 NC, 230V AC - S2            
   6. MPD                                   4 - 125A                                      
   7. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   8. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   9. ILLUMINATED PUSH BUTTON               STOP - RED                                    
  10. ILLUMINATION MODULE                   STOP - RED                                    
  11. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  12. LED INDICATION - TRIP                 AMBER, 230V AC                                
  13. STAR DELTA TIMER                      230-400V AC                                   
  14. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  15. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  16. NEUTRAL LINK                                                                        
  17. CT WIRE FOR MPD                       1.5 SQMM                                      
  18. CONTROL WIRE                          1.5 SQMM                                      
  19. CONTROL TERMINAL                      2.5 SQMM                                      
  20. POWER WIRE                            50 SQ. MM                                     
  21. POWER WIRE                            35 SQ. MM                                     
  22. POWER TERMINAL                        50 SQ. MM                                     
  23. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-5.5KW-DOL   (4 blocks, ---A)
   1. MCB                                   63A, TP, C-CURVE, 10KA                        
   2. FUSE                                  32A - SIZE F1                                    [REVIEW (3/4)]
   3. FUSE BASE                             63A - SIZE F1                                    [REVIEW (3/4)]
   4. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR1 NO + 1 NC                                      [REVIEW (1/4)]
   5. POWER CONTACTOR                       25A, TP, 1 NO + 1 NC, 230V AC - S0            
   6. MPD                                   1 - 20A                                       
   7. LED INDICATION - ON                   RED, 230V AC                                     [REVIEW (1/4)]
   8. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [REVIEW (3/4)]
   9. LED INDICATION - OFF                  GREEN, 230V AC                                   [REVIEW (1/4)]
  10. AUXILIARY CONTACT                     1 NO + 1 NC                                      [REVIEW (3/4)]
  11. ILLUMINATED PUSH BUTTON               STOP - RED                                       [REVIEW (3/4)]
  12. ILLUMINATION MODULE                   STOP - RED                                       [REVIEW (3/4)]
  13. SELECTOR SWITCH-A/M                   2P, 2W WITH OFF                                  [REVIEW (1/4)]
  14. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                      [REVIEW (3/4)]
  15. LED INDICATION - TRIP                 AMBER, 230V AC                                
  16. PLA RELAY WITH BASE                   230V AC, 2C/O                                    [REVIEW (1/4)]
  17. SELECTOR SWITCH                       6A, 2P 2W, A/M                                   [REVIEW (3/4)]
  18. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  19. NEUTRAL LINK                                                                        
  20. CONTROL WIRE - MPD                    1 SQMM                                           [REVIEW (1/4)]
  21. CT WIRE FOR MPD                       1.5 SQMM                                         [REVIEW (3/4)]
  22. CONTROL WIRE                          1.5 SQMM                                      
  23. CONTROL TERMINAL                      2.5 SQMM                                      
  24. POWER WIRE                            6 SQ. MM                                      
  25. POWER TERMINAL                        10 SQ. MM                                     
  26. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-7.5KW-DOL   (2 blocks, ---A)
   1. MCB                                   25A, TP, 10 KA, C CURVE                       
   2. FUSE                                  32A - SIZE 000                                   [REVIEW (1/2)]
   3. FUSE BASE                             63A - SIZE 000                                   [REVIEW (1/2)]
   4. POWER CONTACTOR                       25A, 1 NO, 220V AC                            
   5. AUXILIARY CONTACT BLOCK FOR POWER CONTACTOR1 NO + 1 NC                                      [REVIEW (1/2)]
   6. MPD                                   0.8 - 25A                                     
   7. LED INDICATION - ON                                                                    [REVIEW (1/2)]
   8. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [REVIEW (1/2)]
   9. LED INDICATION - OFF                                                                   [REVIEW (1/2)]
  10. AUXILIARY CONTACT                     1 NO + 1 NC                                      [REVIEW (1/2)]
  11. ILLUMINATED PUSH BUTTON               STOP - RED                                       [REVIEW (1/2)]
  12. ILLUMINATION MODULE                   STOP - RED                                       [REVIEW (1/2)]
  13. SELECTOR SWITCH-A/M                   2P, 2W WITH OFF                                  [REVIEW (1/2)]
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                      [REVIEW (1/2)]
  16. PLA RELAY WITH BASE                   230V AC, 2C/O                                    [REVIEW (1/2)]
  17. SELECTOR SWITCH                       6A, 2P 2W, A/M                                   [REVIEW (1/2)]
  18. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  19. NEUTRAL LINK                                                                        
  20. CONTROL WIRE - MPD                    1 SQMM                                           [REVIEW (1/2)]
  21. CT WIRE FOR MPD                       1.5 SQMM                                         [REVIEW (1/2)]
  22. CONTROL WIRE                          1 SQMM                                        
  23. CONTROL TERMINAL                      2.5 SQMM                                      
  24. POWER WIRE                            4 SQMM.                                       
  25. POWER TERMINAL                        6 SQMM                                        
  26. LUGS & FERRULING                                                                    

## K-MCC-STARTER-OUTGOING-9.3KW-RDOL   (1 blocks, ---A)
   1. MCB                                   63A, TP, C-CURVE, 10KA                        
   2. FUSE                                  32A - SIZE 000                                
   3. FUSE BASE                             63A - SIZE 000                                
   4. POWER CONTACTOR                       32A, TP, 1 NO + 1 NC, 230V AC - S0            
   5. MPD                                   2 - 62.5A                                     
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. LED INDICATION - FWD/REV              RED, 230V AC                                  
  13. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  14. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  15. NEUTRAL LINK                                                                        
  16. CT WIRE FOR MPD                       1.5 SQMM                                      
  17. CONTROL WIRE                          1.5 SQMM                                      
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            6 SQ. MM                                      
  20. POWER TERMINAL                        10 SQ. MM                                     
  21. LUGS & FERRULING                                                                    

## K-MCC-VFD-OUTGOING-5.5KW   (1 blocks, ---A)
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
  16. POWER WIRE                            4 SQMM.                                       
  17. POWER TERMINAL                        6 SQMM                                        
  18. LUGS & FERRULING                                                                    

## K-PCC-METERED-ACB-INCOMER   (4 blocks, 1250.0-5000.0A)
   1. ACB                                   {rating_a}A 4P {ka} KA FRAME SIZE: 2 EDO ACB  
   2. MOTOR MECHNISM - MCH                  INBUILT                                          [REVIEW (3/4)]
   3. REVERESE POWER RELAY                  UNDER / OVER POWER PROTECTION IN FORWARD DIR     [3200<=rating_a<=3200]
   4. SHUNT RELEASE - MX                    INBUILT                                          [REVIEW (3/4)]
   5. CLOSING COIL - XF                     INBUILT                                          [REVIEW (3/4)]
   6. SELECTOR SWITCH                       6A, 2P 2W, L/R                                   [3200<=rating_a<=3200]
   7. UV RELEASE                            415V AC                                          [REVIEW (3/4)]
   8. LED INDICATION - R PHASE              RED, 230V AC                                     [REVIEW (3/4)]
   9. LED INDICATION - R                    RED, 230V AC                                     [3200<=rating_a<=3200]
  10. LED INDICATION - Y PHASE              YELLOW, 230V AC                                  [REVIEW (3/4)]
  11. LED INDICATION - Y                    YELLOW, 230V AC                                  [3200<=rating_a<=3200]
  12. LED INDICATION - B PHASE              BLUE, 230V AC                                    [REVIEW (3/4)]
  13. LED INDICATION - B                    BLUE, 230V AC                                    [3200<=rating_a<=3200]
  14. LED INDICATION - ON                   GREEN, 230V AC                                
  15. LED INDICATION - OFF                  RED, 230V AC                                  
  16. TNC SWITCH                            25A, 2TRIP + 2CLOSE                           
  17. PUSH BUTTON FOR START                 GREEN, 230V AC                                   [4000<=rating_a<=5000]
  18. LED INDICATION - TRIP                 AMBER, 230V AC                                
  19. PUSH BUTTON FOR STOP                  RED, 230V AC                                     [4000<=rating_a<=5000]
  20. LED INDICATION - SPRING CHARGE        BLUE, 230V AC                                    [3200<=rating_a<=3200]
  21. EMG. STOP                             RED, LATCHING, DIA-40 MM                         [REVIEW (3/4)]
  22. SELECTOR SWITCH - A/M                 6A, 2P 2W                                        [4000<=rating_a<=5000]
  23. LED INDICATION - TRIP CKT HEALTHY     BLUE, 230V AC                                    [3200<=rating_a<=3200]
  24. SELECTOR SWITCH WITH OFF              10A, 2POLE, 2WAY WITHOUT OFF                     [1250<=rating_a<=1250]
  25. PUSH BUTTON - TRIP CKT HEALTHY TEST   YELLOW, 230V AC                                  [3200<=rating_a<=3200]
  26. TIMER                                                                                  [REVIEW (3/4)]
  27. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  28. EMERGENCY STOP MASHROOM ACTUACTOR     EMERGENCY STOP WITH INDICATION AND COVER         [3200<=rating_a<=3200]
  29. VMR                                   PHASE LOSS+ PHASE SEQUENCE+ UNDER VOLTAGE +      [REVIEW (3/4)]
  30. RXM RELAY                                                                              [4000<=rating_a<=4000]
  31. RXM RELAY                                                                              [4000<=rating_a<=4000]
  32. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [REVIEW (3/4)]
  33. AMF RELAY                                                                              [4000<=rating_a<=4000]
  34. MCB FOR UV                            10A, DP,10 KA, C CURVE                           [REVIEW (3/4)]
  35. MCB FOR HT PANEL                      16A, DP,10 KA, C CURVE                           [5000<=rating_a<=5000]
  36. MCB                                   6A, SP,10 KA, C CURVE                            [3200<=rating_a<=3200]
  37. MCB FOR DG SENSING                    6A, {poles_label},10 KA, C CURVE                 [4000<=rating_a<=5000]
  38. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  39. MCB                                   10A, DP,10 KA, C CURVE                           [3200<=rating_a<=3200]
  40. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [REVIEW (2/4)]
  41. NEUTRAL LINK                                                                        
  42. VOLTMETER                             3-PHASE VOLT METER, CLASS 1, AUX. SUPPLY: 40     [REVIEW (2/4)]
  43. ASS                                   6A                                               [1250<=rating_a<=1250]
  44. CT FOR METER                          {rating_a}/5A, 15 VA, CLASS 1                 
  45. CT FOR APFC                           3200-4000-{rating_a}/5A, 15 VA, CLASS 1          [REVIEW (2/4)]
  46. VSS                                   6A                                               [1250<=rating_a<=1250]
  47. CT WIRE                               2.5 SQMM                                      
  48. CT TERMINAL                                                                         
  49. CONTROL WIRE                          1.5 SQMM                                      
  50. POWER WIRE                            {power_wire_sqmm} SQMM.                          [4000<=rating_a<=5000]
  51. POWER WIRE                            {power_wire_sqmm} SQMM.                          [4000<=rating_a<=5000]
  52. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [3200<=rating_a<=5000]
  53. CONTROL TERMINAL                      2.5 SQMM                                      
  54. LUGS & FERRULING                                                                       [REVIEW (3/4)]
  55. MISC(LUGS,FERRULE,ETC.)                                                                [3200<=rating_a<=3200]

## K-PCC-METERED-ACB-INCOMER-DG   (4 blocks, 1250.0-4000.0A)
   1. ACB                                   {rating_a}A 4P {ka} KA FRAME SIZE: 2 EDO ACB  
   2. MOTOR MECHNISM - MCH                  INBUILT                                          [REVIEW (3/4)]
   3. REVERESE POWER RELAY                  UNDER / OVER POWER PROTECTION IN FORWARD DIR     [REVIEW (1/4)]
   4. SHUNT RELEASE - MX                    INBUILT                                          [REVIEW (3/4)]
   5. CLOSING COIL - XF                     INBUILT                                          [REVIEW (3/4)]
   6. SELECTOR SWITCH                       6A, 2P 2W, L/R                                   [REVIEW (1/4)]
   7. UV RELEASE                            415V AC                                          [REVIEW (3/4)]
   8. LED INDICATION - R                    RED, 230V AC                                     [REVIEW (1/4)]
   9. LED INDICATION - R PHASE              RED, 230V AC                                     [REVIEW (3/4)]
  10. LED INDICATION - Y                    YELLOW, 230V AC                                  [REVIEW (1/4)]
  11. LED INDICATION - Y PHASE              YELLOW, 230V AC                                  [REVIEW (3/4)]
  12. LED INDICATION - B PHASE              BLUE, 230V AC                                    [REVIEW (3/4)]
  13. LED INDICATION - B                    BLUE, 230V AC                                    [REVIEW (1/4)]
  14. LED INDICATION - ON                   GREEN, 230V AC                                
  15. LED INDICATION - OFF                  RED, 230V AC                                  
  16. TNC SWITCH                            25A, 2TRIP + 2CLOSE                           
  17. LED INDICATION - TRIP                 AMBER, 230V AC                                
  18. PUSH BUTTON FOR START                 GREEN, 230V AC                                   [REVIEW (2/4)]
  19. PUSH BUTTON FOR STOP                  RED, 230V AC                                     [REVIEW (2/4)]
  20. LED INDICATION - SPREING CHARGE       BLUE, 230V AC                                    [REVIEW (1/4)]
  21. LED INDICATION - TRIP CKT HEALTHY     BLUE, 230V AC                                    [REVIEW (1/4)]
  22. EMG. STOP                             RED, LATCHING, DIA-40 MM                         [REVIEW (3/4)]
  23. SELECTOR SWITCH - A/M                 6A, 2P 2W                                        [REVIEW (2/4)]
  24. PUSH BUTTON - TRIP CKT HEALTHY TEST   YELLOW, 230V AC                                  [REVIEW (1/4)]
  25. SELECTOR SWITCH WITH OFF              10A, 2POLE, 2WAY WITHOUT OFF                     [1250<=rating_a<=1250]
  26. EMERGENCY STOP MASHROOM ACTUACTOR     EMERGENCY STOP WITH INDICATION AND COVER         [REVIEW (1/4)]
  27. AUXILIARY CONTACT BLOCK               2 NO + 2 NC                                      [4000<=rating_a<=4000]
  28. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  29. TIMER                                                                                  [REVIEW (3/4)]
  30. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [REVIEW (3/4)]
  31. VMR                                   PHASE LOSS+ PHASE SEQUENCE+ UNDER VOLTAGE +      [1250<=rating_a<=1250]
  32. MCB                                   6A, SP,10 KA, C CURVE                            [REVIEW (1/4)]
  33. RXM RELAY                                                                              [REVIEW (1/4)]
  34. MCB FOR UV                            10A, DP,10 KA, C CURVE                           [REVIEW (3/4)]
  35. NEUTRAL LINK                                                                        
  36. MCB                                   10A, DP,10 KA, C CURVE                           [REVIEW (1/4)]
  37. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  38. RXM RELAY                                                                              [REVIEW (1/4)]
  39. AMMETER                               3-PHASE AMP METER, CLASS 1, AUX. SUPPLY: 40-     [4000<=rating_a<=4000]
  40. VOLTMETER                             3-PHASE VOLT METER, CLASS 1, AUX. SUPPLY: 40     [4000<=rating_a<=4000]
  41. CT FOR METER                          {rating_a}/5A, 15 VA, CLASS 1                 
  42. CT FOR APFC                           1000-2000-{rating_a}/5A, 15 VA, CLASS 1          [REVIEW (1/4)]
  43. CT WIRE                               2.5 SQMM                                      
  44. CT TERMINAL                                                                         
  45. CONTROL WIRE                          1.5 SQMM                                      
  46. POWER WIRE                            {power_wire_sqmm} SQMM.                          [REVIEW (2/4)]
  47. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [2500<=rating_a<=4000]
  48. CONTROL TERMINAL                      2.5 SQMM                                      
  49. LUGS & FERRULING                                                                       [REVIEW (3/4)]
  50. MISC(LUGS,FERRULE,ETC.)                                                                [REVIEW (1/4)]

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
   6. POWER WIRE                            35 SQMM.                                      
   7. POWER WIRE                            16 SQMM.                                      
   8. CONTROL WIRE                          1 SQMM                                        
   9. LUGS & FERRULING                                                                    

## K-PCC-METERED-MCB-OUTGOING   (1 blocks, 63.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-PCC-METERED-MCCB-OUTGOING   (16 blocks, 125.0-800.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. SPREADER LINK WITH PHASE BARRIER      4P - 3VA24                                       [REVIEW (1/16)]
   3. SPREADER LINK                         {poles_label}                                    [REVIEW (14/16)]
   4. SHUNT RELEASE                         230V AC                                          [REVIEW (1/16)]
   5. EXTENDED ROTARY HANDLE                DN3 630C                                         [REVIEW (15/16)]
   6. LED INDICATION - R                    RED, 230V AC                                     [REVIEW (1/16)]
   7. LED INDICATION - Y                    YELLOW, 230V AC                                  [REVIEW (1/16)]
   8. PHASE BARRIER                         SET OF 6                                         [REVIEW (6/16)]
   9. LED INDICATION - ON                   RED, 230V AC                                  
  10. LED INDICATION - B                    BLUE, 230V AC                                    [REVIEW (1/16)]
  11. LED INDICATION - OFF                  GREEN, 230V AC                                
  12. LED INDICATION - TRIP                 AMBER, 230V AC                                
  13. AUXILIARY CONTACT                     FOR ON, OFF & TRIP                            
  14. AUXILIARY CONTACT                     FOR TRIP                                         [REVIEW (1/16)]
  15. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  16. EMERGENCY STOP MASHROOM ACTUACTOR     MUSHROOM ACTUATOR (40 MM Ø) PUSH TO TRIP, TU     [REVIEW (1/16)]
  17. CONTROL MCB                           6A, SP, 10 KA, C CURVE                           [REVIEW (15/16)]
  18. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [REVIEW (1/16)]
  19. NEUTRAL LINK                                                                        
  20. MCB                                   6A, SP,10 KA, C CURVE                            [REVIEW (1/16)]
  21. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                 
  22. MCB                                   10A, DP,10 KA, C CURVE                           [REVIEW (1/16)]
  23. CT WIRE                               2.5 SQMM                                      
  24. CT TERMINAL                                                                         
  25. CONTROL WIRE                          1 SQMM                                        
  26. CONTROL TERMINAL                      2.5 SQMM                                      
  27. LUGS & FERRULING                                                                       [REVIEW (15/16)]
  28. MISC(LUGS,FERRULE,ETC.)                                                                [REVIEW (1/16)]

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

## K-PDB-DC-MCCB-INCOMER   (2 blocks, 400.0-400.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, MICROPR  
   2. SPREADER LINK WITH PHASE BARRIER      4P - 3VA24                                    
   3. EXTENDED ROTARY HANDLE                                                                 [REVIEW (1/2)]
   4. SHUNT RELEASE                         230V AC                                       
   5. LED INDICATION - R                    RED, 230V AC                                  
   6. LED INDICATION - Y                    YELLOW, 230V AC                               
   7. LED INDICATION - B                    BLUE, 230V AC                                 
   8. LED INDICATION - ON                   RED, 230V AC                                  
   9. LED INDICATION - TRIP                 AMBER, 230V AC                                
  10. LED INDICATION - OFF                  GREEN, 230V AC                                
  11. AUXILIARY CONTACT                     FOR ON & OFF                                  
  12. AUXILIARY CONTACT                     FOR TRIP                                      
  13. EMERGENCY STOP MASHROOM ACTUACTOR     EMERGENCY STOP WITH INDICATION AND COVER      
  14. MFM                                   MFM, CL 1.0, RS485, 2DO                       
  15. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  16. MCB                                   6A, SP,10 KA, C CURVE                         
  17. MCB                                   16A, DP,10 KA, C CURVE                           [REVIEW (1/2)]
  18. NEUTRAL LINK                                                                        
  19. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1, RESIN CAST     
  20. CT WIRE                               2.5 SQMM                                      
  21. CT TERMINAL                                                                         
  22. CONTROL WIRE                          1.5 SQMM                                      
  23. CONTROL TERMINAL                      2.5 SQMM                                      
  24. MISC(LUGS,FERRULE,ETC.)                                                             

## K-PDB-DC-MCCB-OUTGOING   (2 blocks, 125.0-250.0A)
   1. MCCB                                  {rating_a}A, TPN 3VA,, {ka} KA, ADJ. THERMAL  
   2. SPREADER LINK WITH PHASE BARRIER      3P, 3VA12                                        [250<=rating_a<=250]
   3. EXTENDED ROTARY HANDLE                                                                 [250<=rating_a<=250]
   4. SHUNT RELEASE                         230V AC                                          [250<=rating_a<=250]
   5. LED INDICATION - R                    RED, 230V AC                                     [250<=rating_a<=250]
   6. LED INDICATION - Y                    YELLOW, 230V AC                                  [250<=rating_a<=250]
   7. LED INDICATION - B                    BLUE, 230V AC                                    [250<=rating_a<=250]
   8. LED INDICATION - TRIP                 AMBER, 230V AC                                   [250<=rating_a<=250]
   9. LED INDICATION - ON                   RED, 230V AC                                     [250<=rating_a<=250]
  10. LED INDICATION - OFF                  GREEN, 230V AC                                   [250<=rating_a<=250]
  11. AUXILIARY CONTACT                     FOR ON & OFF                                     [250<=rating_a<=250]
  12. AUXILIARY CONTACT                     FOR TRIP                                         [250<=rating_a<=250]
  13. POWER WIRE                            {power_wire_sqmm} SQMM.                          [125<=rating_a<=125]
  14. EMERGENCY STOP MASHROOM ACTUACTOR     EMERGENCY STOP WITH INDICATION AND COVER         [250<=rating_a<=250]
  15. MFM                                   MFM, CL 1.0, RS485, 2DO                          [250<=rating_a<=250]
  16. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                        [250<=rating_a<=250]
  17. MCB                                   6A, SP,10 KA, C CURVE                            [250<=rating_a<=250]
  18. NEUTRAL LINK                                                                           [250<=rating_a<=250]
  19. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1, RESIN CAST        [250<=rating_a<=250]
  20. CT WIRE                               2.5 SQMM                                         [250<=rating_a<=250]
  21. CT TERMINAL                                                                            [250<=rating_a<=250]
  22. CONTROL WIRE                          1.5 SQMM                                         [250<=rating_a<=250]
  23. CONTROL TERMINAL                      2.5 SQMM                                         [250<=rating_a<=250]
  24. MISC(LUGS,FERRULE,ETC.)                                                                [250<=rating_a<=250]
  25. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [125<=rating_a<=125]

## K-PDB-DC-STARTER-OUTGOING-11KW-DOL   (1 blocks, ---A)
   1. MCB                                   63A, TP, C-CURVE, 10KA                        
   2. FUSE                                  32A - SIZE 000                                
   3. FUSE BASE                             63A - SIZE 000                                
   4. POWER CONTACTOR                       40A, TP, 1 NO + 1 NC, 230V AC - S0            
   5. MPD                                   2 - 62.5A                                     
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  14. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  15. NEUTRAL LINK                                                                        
  16. CT WIRE FOR MPD                       1.5 SQMM                                      
  17. CONTROL WIRE                          1.5 SQMM                                      
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            10 SQ. MM                                     
  20. POWER TERMINAL                        16 SQ. MM                                     
  21. LUGS & FERRULING                                                                    

## K-PDB-DC-STARTER-OUTGOING-15KW-DOL   (1 blocks, ---A)
   1. MCB                                   63A, TP, C-CURVE, 10KA                        
   2. FUSE                                  40A - SIZE 000                                
   3. FUSE BASE                             63A - SIZE 000                                
   4. POWER CONTACTOR                       40A, TP, 1 NO + 1 NC, 230V AC - S0            
   5. MPD                                   2 - 62.5A                                     
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  14. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  15. NEUTRAL LINK                                                                        
  16. CT WIRE FOR MPD                       1.5 SQMM                                      
  17. CONTROL WIRE                          1.5 SQMM                                      
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            10 SQ. MM                                     
  20. POWER TERMINAL                        16 SQ. MM                                     
  21. LUGS & FERRULING                                                                    

## K-PDB-DC-STARTER-OUTGOING-7.5KW-DOL   (1 blocks, ---A)
   1. MCB                                   63A, TP, C-CURVE, 10KA                        
   2. FUSE                                  32A - SIZE 000                                
   3. FUSE BASE                             63A - SIZE 000                                
   4. POWER CONTACTOR                       32A, TP, 1 NO + 1 NC, 230V AC - S0            
   5. MPD                                   2 - 62.5A                                     
   6. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
   7. AUXILIARY CONTACT                     1 NO + 1 NC                                   
   8. ILLUMINATED PUSH BUTTON               STOP - RED                                    
   9. ILLUMINATION MODULE                   STOP - RED                                    
  10. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  11. LED INDICATION - TRIP                 AMBER, 230V AC                                
  12. LED INDICATION - ON                   RED, 230V AC                                  
  13. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
  14. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
  15. NEUTRAL LINK                                                                        
  16. CT WIRE FOR MPD                       1.5 SQMM                                      
  17. CONTROL WIRE                          1.5 SQMM                                      
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            10 SQ. MM                                     
  20. POWER TERMINAL                        16 SQ. MM                                     
  21. LUGS & FERRULING                                                                    

## K-PDB-DC-VFD-OUTGOING-3KW   (1 blocks, ---A)
   1. MCB                                   16A, TP, C-CURVE, 10KA                        
   2. FUSE                                  32A - SIZE 000                                
   3. FUSE BASE                             63A - SIZE 000                                
   4. SELECTOR SWITCH                       6A, 2P 2W, A/M                                
   5. CONTROL MCB                           2A, SP, C-CURVE, 10KA                         
   6. GLASS RELAY                           8 PIN                                         
   7. GLASS RELAY                           14 PIN                                        
   8. GLASS TERMINAL                                                                      
   9. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  10. AUXILIARY CONTACT                     1 NO + 1 NC                                   
  11. ILLUMINATED PUSH BUTTON               STOP - RED                                    
  12. ILLUMINATION MODULE                   STOP - RED                                    
  13. CONTACT BLOCK                         1 NC, FOR STOP PB, TYPE-3SB                   
  14. LED INDICATION - TRIP                 AMBER, 230V AC                                
  15. LED INDICATION - ON                   RED, 230V AC                                  
  16. FAN & FILTER 4"INCH                                                                 
  17. CONTROL WIRE                          1.5 SQMM                                      
  18. CONTROL TERMINAL                      2.5 SQMM                                      
  19. POWER WIRE                            6 SQ. MM                                      
  20. POWER TERMINAL                        10 SQ. MM                                     
  21. LUGS & FERRULING                                                                    

## K-PDB-SP-MCB-OUTGOING   (4 blocks, 32.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   
   4. EARTHING WIRE                         2.5 SQMM.                                        [32<=rating_a<=32]

## K-PDB-SP-MCCB-INCOMER   (1 blocks, 400.0-400.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, TM BASE  
   2. SPREADER LINK                         {poles_label}                                 
   3. EXTENDED ROTARY HANDLE                                                              
   4. LED INDICATION - R PHASE              RED, 230V AC                                  
   5. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   6. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   7. LED INDICATION - ON                   RED, 230V AC                                  
   8. LED INDICATION - OFF                  GREEN, 230V AC                                
   9. LED INDICATION - TRIP                 AMBER, 230V AC                                
  10. AUXILIARY CONTACT                     FOR ON, OFF& TRIP                             
  11. MFM                                   VAF+ PF + POWER & ENERGY METER, CLASS ACCURA  
  12. CONTROL MCB                           6 A, SP, 10 KA, C CURVE                       
  13. NEUTRAL LINK                                                                        
  14. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1                 
  15. CT WIRE                               2.5 SQMM.                                     
  16. CT TERMINAL                                                                         
  17. CONTROL WIRE                          1 SQMM                                        
  18. CONTROL TERMINAL                      2.5 SQMM.                                     
  19. LUGS & FERRULING                                                                    

## K-DISTRIBUTION-METERED-MCB-OUTGOING   (1 blocks, 63.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10KA, C-CURVE     
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-DISTRIBUTION-METERED-MCCB-INCOMER   (2 blocks, 250.0-400.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, MP BASE  
   2. SPREADER LINK                         DN1, DN2 - 250 - 3 POLE                       
   3. EXTENDED ROTARY HANDLE                DN2 250N                                      
   4. LED INDICATION - R PHASE              RED, 230V AC                                  
   5. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   6. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   7. LED INDICATION - ON                   GREEN, 230V AC                                
   8. LED INDICATION - OFF                  RED, 230V AC                                  
   9. LED INDICATION - TRIP                 AMBER, 230V AC                                
  10. AUXILIARY CONTACT                     FOR ON, OFF, TRIP                             
  11. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  12. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 1.0               
  13. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  14. NEUTRAL LINK                                                                        
  15. CT WIRE                               2.5 SQMM                                      
  16. CT TERMINAL                                                                         
  17. CONTROL WIRE                          1 SQMM                                        
  18. CONTROL TERMINAL                                                                    
  19. MISC.                                                                               

## K-DISTRIBUTION-METERED-MCCB-OUTGOING   (3 blocks, 63.0-100.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, MP BASE  
   2. SPREADER LINK                         DN1, DN2 - 250 - 4 POLE                       
   3. EXTENDED ROTARY HANDLE                DN2 250N                                      
   4. POWER CONTACTOR                       {rating_a}A, {poles_label}, 220V AC - MCX 12     [REVIEW (1/3)]
   5. AUXILIARY CONTACT BLOCK               2 NO + 2 NC                                      [REVIEW (1/3)]
   6. SELECTOR SWITCH                       AUTO/MANUAL, 6A 2P 2W                            [REVIEW (1/3)]
   7. LED INDICATION - ON                   GREEN, 230V AC                                
   8. DIGITAL TIMER                         110 - 240 VAC 1 C/O BASE/DIN 25 ON/OFF EACH      [REVIEW (1/3)]
   9. LED INDICATION - OFF                  RED, 230V AC                                  
  10. LED INDICATION - TRIP                 AMBER, 230V AC                                
  11. AUXILIARY CONTACT                     FOR ON, OFF, TRIP                             
  12. MFM                                   VAF + POWER + PF + ENERGY + THD + P DMD + I   
  13. CT FOR METER                          {rating_a}/5A, 5 VA, CLASS 1.0                
  14. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
  15. NEUTRAL LINK                                                                        
  16. TIMER                                                                                  [REVIEW (1/3)]
  17. SELECTORM S/W                         6A, AUTO/MANUAL                                  [REVIEW (1/3)]
  18. CT WIRE                               2.5 SQMM                                      
  19. CT TERMINAL                                                                         
  20. POWER WIRE                            {power_wire_sqmm} SQMM.                          [63<=rating_a<=63]
  21. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                      [63<=rating_a<=63]
  22. CONTROL WIRE                          1 SQMM                                        
  23. CONTROL TERMINAL                                                                    
  24. BB / WIRE                                                                              [63<=rating_a<=63]
  25. MISC.                                                                                  [100<=rating_a<=100]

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

## K-DISTRIBUTION-PLAIN-CAPACITOR_STAGE-OUTGOING-PLAIN-440   (8 blocks, 16.0-63.0A)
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

## K-LIGHTING-MCB-OUTGOING   (4 blocks, 16.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, C-CURVE, 10KA     
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-LIGHTING-MCCB-INCOMER   (1 blocks, 250.0-250.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, MICROPR  
   2. SPREADER LINK WITH PHASE BARRIER      4P - 3VA22                                    
   3. SHUNT RELEASE                         230V AC                                       
   4. LED INDICATION - R                    RED, 230V AC                                  
   5. LED INDICATION - Y                    YELLOW, 230V AC                               
   6. LED INDICATION - B                    BLUE, 230V AC                                 
   7. LED INDICATION - TRIP                 AMBER, 230V AC                                
   8. LED INDICATION - ON                   RED, 230V AC                                  
   9. LED INDICATION - OFF                  GREEN, 230V AC                                
  10. AUXILIARY CONTACT                     FOR ON & OFF                                  
  11. AUXILIARY CONTACT                     FOR TRIP                                      
  12. EMERGENCY STOP MASHROOM ACTUACTOR     EMERGENCY STOP WITH INDICATION AND COVER      
  13. MFM                                   HIGH PROFILE MFM (LED), CL 0.5S, DM, RS485,   
  14. AUXILIARY CONTACTOR                   10A, 2 NO + 2 NC, 230V AC                     
  15. MCB                                   6A, SP,10 KA, C CURVE                         
  16. MCB                                   16A, DP,10 KA, C CURVE                        
  17. NEUTRAL LINK                                                                        
  18. CT FOR METER                          {rating_a}/5A, 10 VA, CLASS 0.5, RESIN CAST   
  19. CT WIRE                               2.5 SQMM                                      
  20. CT TERMINAL                                                                         
  21. CONTROL WIRE                          1.5 SQMM                                      
  22. CONTROL TERMINAL                      2.5 SQMM                                      
  23. MISC(LUGS,FERRULE,ETC.)                                                             

## K-LIGHTING-RCCB-OUTGOING   (2 blocks, 25.0-63.0A)
   1. RCCB                                  {rating_a}A, {poles_label}, 30MA              
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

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

## K-PLUG-SOCKET-DC-MCB-INCOMER   (1 blocks, 63.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. LED INDICATION - R PHASE              RED, 230V AC                                  
   3. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   4. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   5. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
   6. NEUTRAL LINK                                                                        
   7. CONTROL WIRE                          1 SQMM                                        
   8. LUGS & FERRULING                                                                    

## K-PLUG-SOCKET-DC-MCB-OUTGOING   (1 blocks, 63.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label},10 KA, C CURVE     
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       
   3. POWER TERMINAL                        {power_terminal_sqmm} SQMM.                   

## K-PLUG-SOCKET-DC-MCCB-INCOMER   (1 blocks, 125.0-125.0A)
   1. MCCB                                  {rating_a}A, {poles_label}, {ka} KA, WITH O/  
   2. SPREADER LINK                         DU125D - 4 POLE                               
   3. EXTENDED ROTARY HANDLE                DU125D EXTENDED ROM                           
   4. LED INDICATION - R PHASE              RED, 230V AC                                  
   5. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   6. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   7. CONTROL MCB                           6A, SP, 10 KA, C CURVE                        
   8. NEUTRAL LINK                                                                        
   9. CONTROL WIRE                          1 SQMM                                        
  10. LUGS & FERRULING                                                                    

## K-PLUG-SOCKET-DC-PLUG_SOCKET-OUTGOING-1PH   (6 blocks, ---A)
   1. MCB                                   20A, DP, 10 KA, C CURVE                       
   2. PLUG                                  16A, 2P + E, IP 67                            
   3. SOCKET                                16A, 2P + E, IP 67                            
   4. POWER WIRE                            4 SQMM                                        

## K-PLUG-SOCKET-DC-PLUG_SOCKET-OUTGOING-3PH   (2 blocks, ---A)
   1. MCB                                   25A, FP, 10 KA, C CURVE                       
   2. PLUG                                  32A, 3P + N + E, IP 67                        
   3. SOCKET                                32A, 3P + N + E, IP 67                        
   4. POWER WIRE                            6 SQMM                                        

## K-PLUG-SOCKET-DC-PLUG_SOCKET-OUTGOING-3PIN   (1 blocks, ---A)
   1. MCB                                   20A, DP, 10 KA, C CURVE                       
   2. PLUG                                  16A, 2P + E, IP 67                            
   3. SOCKET                                16A, 2P + E, IP 67                            
   4. POWER WIRE                            4 SQMM                                        

## K-PLUG-SOCKET-DC-PLUG_SOCKET-OUTGOING-5PIN   (1 blocks, ---A)
   1. MCB                                   32A, FP, 10 KA, C CURVE                       
   2. PLUG                                  32A, 3P + N + E, IP 67                        
   3. SOCKET                                32A, 3P + N + E, IP 67                        
   4. POWER WIRE                            6 SQMM                                        

## K-PLUG-SOCKET-DC-RCCB-INCOMER   (1 blocks, 63.0-63.0A)
   1. MCB                                   {rating_a}A, {poles_label}, 10 KA, C CURVE    
   2. RCCB                                  {rating_a}A, {poles_label}, 30MA              
   3. LED INDICATION - R PHASE              RED, 230V AC                                  
   4. LED INDICATION - Y PHASE              YELLOW, 230V AC                               
   5. LED INDICATION - B PHASE              BLUE, 230V AC                                 
   6. CONTROL FUSE                                                                        
   7. NEUTRAL LINK                                                                        
   8. CONTROL WIRE                          1 SQMM                                        
   9. POWER WIRE                            {power_wire_sqmm} SQMM.                       
  10. LUGS & FERRULING                                                                    

## K-PLUG-SOCKET-DC-RCCB-OUTGOING   (8 blocks, 63.0-63.0A)
   1. RCCB                                  {rating_a}A, {poles_label}, 30MA              
   2. POWER WIRE                            {power_wire_sqmm} SQMM.                       

## K-SUB-PANEL-CAPACITOR_STAGE-OUTGOING-PLAIN-440   (2 blocks, 25.0-50.0A)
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
   5. POWER WIRE                            4 SQMM                                        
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
