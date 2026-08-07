"""Generate RR Kabel rates + loading JSON payloads from encoded price tables.
Source: RR_PRICE LIST.pdf (w.e.f. 2nd May 2026), ex-GST.
Run:  python gen_rr.py
Emits: rr_rates.json, rr_loading.json (in this folder)
"""
import json, os

BRAND = "RR Kabel"
EFF = "2026-05-02"
SRC = "pricing/price-lists/RR Kabel/RR Kabel_2026-05-02.pdf"
HERE = os.path.dirname(os.path.abspath(__file__))

rows = []

def emit(table, *, product_type, grade, conductor, insulation, armour, armour_type, ref, size_as_core=False):
    """table = {size: {cores: rate}}. If size_as_core, the dict is {size:{coreN:rate}}."""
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

# ---- Copper Armoured LT power (1.1kV, Cu, XLPE) ----
cu_arm = {
 4.0:{2:487,3:675,4:878,5:1225,6:1455,7:1669},
 6.0:{2:693,3:978,4:1271,5:1820,6:2189,7:2553},
 10.0:{2:1096,3:1561,4:2066,5:2734},
 16.0:{1:953,2:1550,3:2319,4:3047,5:4073},
 25.0:{1:1467,2:2414,3:3624,3.5:4397,4:4821,5:7437},
 35.0:{1:2003,2:3565,3:5229,3.5:5987,4:6918,5:10250},
 50.0:{1:2805,2:4812,3:7054,3.5:8306,4:9428,5:14094},
 70.0:{1:3865,2:7149,3:10230,3.5:11944,4:13700,5:22166},
 95.0:{1:5159,2:10062,3:14325,3.5:16596,4:18926},
 120.0:{1:6467,2:12000,3:17666,3.5:21050,4:23556},
 150.0:{1:8035,2:15023,3:21742,3.5:25186,4:29151},
 185.0:{1:9883,2:18597,3:27537,3.5:32190,4:36470},
 240.0:{1:12747,2:23958,3:35916,3.5:41488,4:47684},
 300.0:{1:15875,2:30344,3:45875,3.5:52462,4:60514},
 400.0:{1:21097,2:41278,3:59329,3.5:66416,4:82647},
 500.0:{1:26269},630.0:{1:33024},800.0:{1:41821},1000.0:{1:52138},
}
emit(cu_arm, product_type="LT_POWER", grade="1.1kV", conductor="Cu", insulation="XLPE",
     armour="armoured", armour_type="round_wire", ref="p1 Cu Armoured (2XWY/2XFY)")

# ---- Copper Unarmoured LT power ----
cu_unarm = {
 4.0:{2:427,3:623,4:824},6.0:{2:633,3:928,4:1228},10.0:{2:1038,3:1521,4:2037},
 16.0:{1:825,2:1522,3:2290,4:3019},
 25.0:{1:1382,2:2349,3:3540,3.5:4307,4:4722},
 35.0:{1:1918,2:3487,3:5138,3.5:5882,4:6805},
 50.0:{1:2724,2:4725,3:6954,3.5:8193,4:9303},
 70.0:{1:3803,2:7037,3:10104,3.5:11811,4:13552},
 95.0:{1:4926,2:9419,3:14179,3.5:16438,4:18760},
 120.0:{1:6214,2:11903,3:17505,3.5:20864,4:23373},
 150.0:{1:7770,2:14946,3:21577,3.5:24987,4:28949},
 185.0:{1:9576,2:17933,3:27322,3.5:31958,4:36238},
 240.0:{1:12397,2:22961,3:35692,3.5:41173,4:47645},
 300.0:{1:15482,2:28610,3:44266,3.5:51406,4:59583},
 400.0:{1:20631,2:38185,3:55181,3.5:62852,4:78390},
 500.0:{1:25771},630.0:{1:32464},800.0:{1:41199},1000.0:{1:51480},
}
emit(cu_unarm, product_type="LT_POWER", grade="1.1kV", conductor="Cu", insulation="XLPE",
     armour="unarmoured", armour_type="NA", ref="p1 Cu Unarmoured (2XY)")

# ---- Copper Control cables (1.1kV) : size 1.5 & 2.5, cores vary ----
# {cores: rate}
ctrl_arm_15 = {2:251,3:319,4:401,5:510,6:616,7:641,8:729,10:913,12:1027,14:1179,16:1348,19:1598,24:1999,27:2266,30:2526,37:3277,44:3827,61:5635}
ctrl_arm_25 = {2:353,3:469,4:605,5:751,6:881,7:1024,8:1181,10:1403,12:1661,14:1947,16:2201,19:2586,24:3258,27:3712,30:4464,37:5214,44:6090,61:8829}
ctrl_un_15 = {2:193,3:263,4:346,5:451,6:538,7:574,8:654,10:832,12:949,14:1098,16:1301,19:1546,24:1930,27:2162,30:2566,37:3325,44:3888,61:5689}
ctrl_un_25 = {2:293,3:415,4:552,5:693,6:813,7:961,8:1110,10:1344,12:1605,14:1883,16:2145,19:2537,24:3206,27:3577,30:4240,37:5085,44:6061,61:8343}
emit({1.5:ctrl_arm_15,2.5:ctrl_arm_25}, product_type="CONTROL", grade="1.1kV", conductor="Cu",
     insulation="XLPE", armour="armoured", armour_type="round_wire", ref="p1 Cu Control Armoured")
emit({1.5:ctrl_un_15,2.5:ctrl_un_25}, product_type="CONTROL", grade="1.1kV", conductor="Cu",
     insulation="XLPE", armour="unarmoured", armour_type="NA", ref="p1 Cu Control Unarmoured")

# ---- Aluminium Armoured LT power ----
al_arm = {
 4.0:{2:237,3:279,4:310},6.0:{2:297,3:347,4:388},10.0:{2:344,3:410,4:537},
 16.0:{1:238,2:398,3:455,4:582},
 25.0:{1:296,2:411,3:547,3.5:642,4:690},
 35.0:{1:370,2:526,3:749,3.5:829,4:944},
 50.0:{1:471,2:711,3:969,3.5:1105,4:1244},
 70.0:{1:598,2:906,3:1300,3.5:1506,4:1687},
 95.0:{1:731,2:1171,3:1673,3.5:1907,4:2225},
 120.0:{1:876,2:1443,3:2047,3.5:2390,4:2722},
 150.0:{1:1043,2:1766,3:2536,3.5:2788,4:3289},
 185.0:{1:1265,2:2156,3:3137,3.5:3527,4:4144},
 240.0:{1:1572,2:2727,3:4058,3.5:4496,4:5359},
 300.0:{1:1911,2:3355,3:5018,3.5:5576,4:6624},
 400.0:{1:2467,2:4397,3:6369,3.5:7075,4:8517},
 500.0:{1:2992,2:6106,3:8557,3.5:10078,4:11301},
 630.0:{1:3693,2:7511,3:10878,3.5:12348,4:14834},
 800.0:{1:4595},1000.0:{1:5603},
}
emit(al_arm, product_type="LT_POWER", grade="1.1kV", conductor="Al", insulation="XLPE",
     armour="armoured", armour_type="round_wire", ref="p2 Al Armoured (A2XWY/A2XFY)")

# ---- Aluminium Unarmoured LT power ----
al_unarm = {
 4.0:{2:137,3:186,4:213},6.0:{2:197,3:250,4:282},10.0:{2:259,3:311,4:375},
 16.0:{1:135,2:269,3:361,4:484},
 25.0:{1:161,2:335,3:477,3.5:611,4:647},
 35.0:{1:210,2:450,3:680,3.5:735,4:814},
 50.0:{1:287,2:590,3:833,3.5:978,4:1073},
 70.0:{1:389,2:808,3:1175,3.5:1351,4:1538},
 95.0:{1:508,2:1049,3:1582,3.5:1788,4:2062},
 120.0:{1:634,2:1305,3:1953,3.5:2266,4:2604},
 150.0:{1:793,2:1632,3:2455,3.5:2741,4:3241},
 185.0:{1:972,2:1991,3:2996,3.5:3428,4:3988},
 240.0:{1:1236,2:2544,3:3853,3.5:4370,4:5105},
 300.0:{1:1534,2:3148,3:4771,3.5:5421,4:6354},
 400.0:{1:2029,2:4154,3:6284,3.5:6934,4:8373},
 500.0:{1:2514,2:5983,3:8386,3.5:9876,4:11075},
 630.0:{1:3155,2:7361,3:10661,3.5:12101,4:14538},
 800.0:{1:3983},1000.0:{1:4975},
}
emit(al_unarm, product_type="LT_POWER", grade="1.1kV", conductor="Al", insulation="XLPE",
     armour="unarmoured", armour_type="NA", ref="p2 Al Unarmoured (A2XY)")

# ---- HT 3-core Al (GI flat strip armoured). Earthed (E) grade per column. ----
ht3_66 = {70.0:{3:2331},95.0:{3:2768},120.0:{3:3354},150.0:{3:3933},185.0:{3:4638},240.0:{3:5936},300.0:{3:6817},400.0:{3:8803}}
ht3_11 = {35.0:{3:1778},50.0:{3:2141},70.0:{3:2600},95.0:{3:3104},120.0:{3:3643},150.0:{3:4261},185.0:{3:4997},240.0:{3:6355},300.0:{3:7220},400.0:{3:9199}}
ht3_22 = {95.0:{3:4000},120.0:{3:4460},150.0:{3:5351},185.0:{3:5892},240.0:{3:7047},300.0:{3:8390},400.0:{3:10303}}
ht3_33 = {95.0:{3:5112},120.0:{3:5733},150.0:{3:6675},185.0:{3:7352},240.0:{3:8463},300.0:{3:9678},400.0:{3:11592}}
for grade, tbl, col in [("6.6kV",ht3_66,"3.3UE/6.6E"),("11kV",ht3_11,"6.6UE/11E"),("22kV",ht3_22,"22E"),("33kV",ht3_33,"33E")]:
    emit(tbl, product_type="HT", grade=grade, conductor="Al", insulation="XLPE",
         armour="armoured", armour_type="strip", ref=f"p4 HT 3-core Al [{col}] (earthed grade)")

json.dump({"brand":BRAND,"effective_date":EFF,"source_pdf":SRC,"rows":rows},
          open(os.path.join(HERE,"rr_rates.json"),"w",encoding="utf-8"), indent=1)

# ---- Loading rules ----
loading = [
 # Cu power: FR-LSH outer sheath (page1 J)
 {"product_type":"LT_POWER","conductor":"Cu","sheath_family":"FR-LSH","loading_value":11.5,"size_min_mm2":0,"size_max_mm2":6,"cores_scope":"ALL","source_ref":"p1 J) FR-LSH Outer Sheath (Power)","notes":"on base PVC rate"},
 {"product_type":"LT_POWER","conductor":"Cu","sheath_family":"FR-LSH","loading_value":6,"size_min_mm2":10,"size_max_mm2":9999,"cores_scope":"ALL","source_ref":"p1 J) FR-LSH Outer Sheath (Power)"},
 # Cu control: FR-LSH inner+outer (page1 K)
 {"product_type":"CONTROL","conductor":"Cu","sheath_family":"FR-LSH","loading_value":16.5,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"2-4","source_ref":"p1 K) FR-LSH control 2-4C (7.5+9)"},
 {"product_type":"CONTROL","conductor":"Cu","sheath_family":"FR-LSH","loading_value":13.5,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"5-9999","source_ref":"p1 K) FR-LSH control 5C+ (7.5+6)"},
 # Cu control: LSZH inner+outer
 {"product_type":"CONTROL","conductor":"Cu","sheath_family":"LSZH","loading_value":45,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"2-10","source_ref":"p1 K) LSZH control 2-10C (22.5+22.5)"},
 {"product_type":"CONTROL","conductor":"Cu","sheath_family":"LSZH","loading_value":36,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"11-9999","source_ref":"p1 K) LSZH control 12C+ (18+18)"},
 # HT (Al): FRLS inner+outer (page3/4)
 {"product_type":"HT","conductor":"Al","sheath_family":"FR-LSH","loading_value":15,"size_min_mm2":0,"size_max_mm2":9999,"cores_scope":"ALL","source_ref":"p4 FR-LSH inner+outer (7.5+7.5)"},
]
json.dump({"brand":BRAND,"effective_date":EFF,"rows":loading},
          open(os.path.join(HERE,"rr_loading.json"),"w",encoding="utf-8"), indent=1)

print(f"RR: {len(rows)} rate rows, {len(loading)} loading rules ->", HERE)
