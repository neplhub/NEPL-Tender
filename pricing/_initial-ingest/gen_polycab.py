"""Generate Polycab rates + loading JSON payloads from encoded price tables.
Source: POLYCAB.pdf (PCC LP 01/2026-27, dtd 4 April 2026), ex-GST.
Run:  python gen_polycab.py
Emits: polycab_rates.json, polycab_loading.json
"""
import json, os

BRAND = "Polycab"
EFF = "2026-04-04"
SRC = "pricing/price-lists/Polycab/Polycab_2026-04-04.pdf"
HERE = os.path.dirname(os.path.abspath(__file__))

rows = []

def emit(table, *, product_type, grade, conductor, insulation, armour, armour_type, ref):
    for size, by_core in table.items():
        for cores, rate in by_core.items():
            if rate in (None, "", "-"):
                continue
            rows.append({
                "product_type": product_type, "voltage_grade": grade,
                "conductor": conductor, "insulation": insulation,
                "armour": armour, "armour_type": armour_type,
                "cores": cores, "size_mm2": size, "base_rate": rate,
                "base_sheath": "PVC_ST2", "source_ref": ref, "notes": "",
            })

# ---- Copper Armoured LT power ----
cu_arm = {
 4:{2:473,3:655,4:851,5:1135,6:1411,7:1547},
 6:{2:670,3:949,4:1231,5:1683,6:2030,7:2366},
 10:{2:1069,3:1523,4:2016,5:2667},
 16:{1:925,2:1512,3:2262,4:2973,5:3974},
 25:{1:1424,2:2355,3:3536,3.5:4290,4:4703,5:7256},
 35:{1:1945,2:3478,3:5101,3.5:5841,4:6749,5:10000},
 50:{1:2723,2:4695,3:6882,3.5:8103,4:9198,5:13750},
 70:{1:3752,2:6975,3:9980,3.5:11653,4:13366,5:21625},
 95:{1:5009,3:13968,3.5:16191,4:18255},
 120:{1:6279,3:17235,3.5:20537,4:22981},
 150:{1:7801,3:21212,3.5:24572,4:28440},
 185:{1:9595,3:26865,3.5:31405,4:35580},
 240:{1:12376,3:35040,3.5:40476,4:46521},
 300:{1:15413,3:44756,3.5:51166,4:59038},
 400:{1:20483,3:57882,3.5:64796,4:80631},
 500:{1:25504},630:{1:32062},800:{1:40603},1000:{1:50619},
}
emit(cu_arm, product_type="LT_POWER", grade="1.1kV", conductor="Cu", insulation="XLPE",
     armour="armoured", armour_type="round_wire", ref="p3/p5 Cu Armoured (2XWY/2XFY)")

# ---- Copper Unarmoured LT power ----
cu_unarm = {
 4:{2:415,3:605,4:799},6:{2:612,3:900,4:1189},10:{2:1013,3:1484,4:1987},
 16:{1:801,2:1485,3:2234,4:2945},
 25:{1:1341,2:2292,3:3454,3.5:4202,4:4607},
 35:{1:1862,2:3402,3:5013,3.5:5739,4:6639},
 50:{1:2644,2:4610,3:6784,3.5:7993,4:9076},
 70:{1:3692,2:6865,3:9858,3.5:11523,4:13221},
 95:{1:4783,3:13826,3.5:16037,4:18095},
 120:{1:6033,3:17078,3.5:20356,4:22803},
 150:{1:7544,3:21051,3.5:24378,4:28242},
 185:{1:9297,3:26656,3.5:31178,4:35353},
 240:{1:12036},300:{1:15032},400:{1:20030},500:{1:25021},
 630:{1:31518},800:{1:39999},1000:{1:49980},
}
emit(cu_unarm, product_type="LT_POWER", grade="1.1kV", conductor="Cu", insulation="XLPE",
     armour="unarmoured", armour_type="NA", ref="p4/p5 Cu Unarmoured (2XY)")

# ---- Copper Control cables ----
ctrl_arm_15 = {2:242,3:308,4:386,5:491,6:596,7:619,8:704,10:881,12:993,14:1139,16:1302,19:1544,24:1931,27:2189,30:2441,37:3166,44:3698,61:5444}
ctrl_arm_25 = {2:342,3:452,4:585,5:724,6:850,7:989,8:1125,10:1353,12:1605,14:1880,16:2125,19:2499,24:3148,27:3586,30:4313,37:5038,44:5884,61:8530}
ctrl_un_15 = {2:186,3:254,4:333,5:434,6:521,7:554,8:632,10:803,12:918,14:1061,16:1257,19:1494,24:1864,27:2089,30:2480,37:3212,44:3757,61:5496}
ctrl_un_25 = {2:284,3:400,4:534,5:668,6:784,7:928,8:1057,10:1296,12:1551,14:1818,16:2071,19:2452,24:3098,27:3456,30:4097,37:4913,44:5856,61:8060}
emit({1.5:ctrl_arm_15,2.5:ctrl_arm_25}, product_type="CONTROL", grade="1.1kV", conductor="Cu",
     insulation="XLPE", armour="armoured", armour_type="round_wire", ref="p3 Cu Control Armoured")
emit({1.5:ctrl_un_15,2.5:ctrl_un_25}, product_type="CONTROL", grade="1.1kV", conductor="Cu",
     insulation="XLPE", armour="unarmoured", armour_type="NA", ref="p4 Cu Control Unarmoured")

# ---- Aluminium Armoured LT power ----
al_arm = {
 2.5:{2:204,3:221,4:252},4:{2:221,3:256,4:300},6:{2:278,3:321,4:360},10:{2:336,3:400,4:524},
 16:{1:231,2:388,3:444,4:568},
 25:{1:287,2:401,3:534,3.5:626,4:673},
 35:{1:359,2:513,3:731,3.5:809,4:921},
 50:{1:457,2:694,3:945,3.5:1078,4:1214},
 70:{1:581,2:880,3:1268,3.5:1469,4:1646},
 95:{1:710,2:1137,3:1610,3.5:1860,4:2171},
 120:{1:850,2:1401,3:1997,3.5:2332,4:2656},
 150:{1:1013,2:1715,3:2474,3.5:2720,4:3209},
 185:{1:1228,2:2093,3:3060,3.5:3441,4:4043},
 240:{1:1526,2:2648,3:3959,3.5:4386,4:5228},
 300:{1:1855,2:3257,3:4896,3.5:5440,4:6462},
 400:{1:2395,2:4269,3:6214,3.5:6902,4:8309},
 500:{1:2905,2:5928,3:8348,3.5:9832,4:11025},
 630:{1:3585,2:7292,3:10613,3.5:12047,4:14472},
 800:{1:4461},1000:{1:5440},
}
emit(al_arm, product_type="LT_POWER", grade="1.1kV", conductor="Al", insulation="XLPE",
     armour="armoured", armour_type="round_wire", ref="p2 Al Armoured")

# ---- Aluminium Unarmoured LT power ----
al_unarm = {
 4:{2:128,3:171,4:206},6:{2:184,3:231,4:262},10:{2:253,3:303,4:366},
 16:{1:131,2:262,3:352,4:472},
 25:{1:156,2:327,3:465,3.5:596,4:631},
 35:{1:204,2:439,3:663,3.5:717,4:794},
 50:{1:278,2:576,3:813,3.5:954,4:1047},
 70:{1:378,2:785,3:1146,3.5:1318,4:1500},
 95:{1:493,2:1019,3:1522,3.5:1744,4:2012},
 120:{1:615,2:1267,3:1905,3.5:2211,4:2540},
 150:{1:770,2:1585,3:2395,3.5:2674,4:3162},
 185:{1:944,2:1933,3:2923,3.5:3344,4:3891},
 240:{1:1200,2:2470,3:3759,3.5:4263,4:4980},
 300:{1:1489,2:3056,3:4655,3.5:5289,4:6199},
 400:{1:1970,2:4033,3:6131,3.5:6765,4:8169},
 500:{1:2441,2:5809,3:8181,3.5:9635,4:10805},
 630:{1:3063,2:7146,3:10401,3.5:11806,4:14183},
 800:{1:3867},1000:{1:4830},
}
emit(al_unarm, product_type="LT_POWER", grade="1.1kV", conductor="Al", insulation="XLPE",
     armour="unarmoured", armour_type="NA", ref="p3 Al Unarmoured")

# ---- HT 3-core Al (GI flat strip armoured). Earthed (E) grade per column. ----
ht3_66 = {70:{3:2274},95:{3:2700},120:{3:3272},150:{3:3837},185:{3:4525},240:{3:5791},300:{3:6651},400:{3:8588}}
ht3_11 = {35:{3:1735},50:{3:2089},70:{3:2537},95:{3:3028},120:{3:3554},150:{3:4157},185:{3:4875},240:{3:6200},300:{3:7044},400:{3:8975}}
ht3_22 = {95:{3:3902},120:{3:4351},150:{3:5220},185:{3:5748},240:{3:6875},300:{3:8185},400:{3:10052}}
ht3_33 = {95:{3:4946},120:{3:5538},150:{3:6512},185:{3:7098},240:{3:8257},300:{3:9442},400:{3:11309}}
for grade, tbl, col in [("6.6kV",ht3_66,"3.3UE/6.6E"),("11kV",ht3_11,"6.6UE/11E"),("22kV",ht3_22,"22E"),("33kV",ht3_33,"33E")]:
    emit(tbl, product_type="HT", grade=grade, conductor="Al", insulation="XLPE",
         armour="armoured", armour_type="strip", ref=f"p7 HT 3-core Al [{col}] (earthed grade)")

json.dump({"brand":BRAND,"effective_date":EFF,"source_pdf":SRC,"rows":rows},
          open(os.path.join(HERE,"polycab_rates.json"),"w",encoding="utf-8"), indent=1)

# ---- Loading rules ----
loading = [
 {"product_type":"LT_POWER","conductor":"Cu","sheath_family":"FRLS","loading_value":11.5,"size_min_mm2":0,"size_max_mm2":6,"cores_scope":"ALL","source_ref":"p3 G) FRLS Power upto 6"},
 {"product_type":"LT_POWER","conductor":"Cu","sheath_family":"FRLS","loading_value":6,"size_min_mm2":10,"size_max_mm2":9999,"cores_scope":"ALL","source_ref":"p3 G) FRLS Power 10 & above"},
 {"product_type":"CONTROL","conductor":"Cu","sheath_family":"FRLS","loading_value":16.5,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"2-4","source_ref":"p3 FRLS control 2-4C (7.5+9)"},
 {"product_type":"CONTROL","conductor":"Cu","sheath_family":"FRLS","loading_value":13.5,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"5-9999","source_ref":"p3 FRLS control 5C+ (7.5+6)"},
 {"product_type":"CONTROL","conductor":"Cu","sheath_family":"LSZH","loading_value":45,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"2-10","source_ref":"p3 LSZH control 2-10C"},
 {"product_type":"CONTROL","conductor":"Cu","sheath_family":"LSZH","loading_value":36,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"11-9999","source_ref":"p3 LSZH control 12C+"},
 {"product_type":"HT","conductor":"Al","sheath_family":"FRLS","loading_value":15,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"ALL","source_ref":"p7 FRLS inner+outer (7.5+7.5)"},
]
json.dump({"brand":BRAND,"effective_date":EFF,"rows":loading},
          open(os.path.join(HERE,"polycab_loading.json"),"w",encoding="utf-8"), indent=1)

print(f"Polycab: {len(rows)} rate rows, {len(loading)} loading rules ->", HERE)
