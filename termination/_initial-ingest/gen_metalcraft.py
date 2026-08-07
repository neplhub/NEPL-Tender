"""Regenerate the Metal Craft catalog payload from the printed price list.

    python gen_metalcraft.py "<out_dir>"

Source: METAL CRAFT PRICELIST (1-7-2026) - Gland + Shroud.pdf, W.E.F. 01/07/2026.
The PDF is SCANNED (no text layer), so every figure below was read visually off
the rasterized pages. This file is the transcription; keeping it means the
ingest is reproducible and reviewable without re-reading the scan.

Page map (pages 1 and 7 are covers and carry no data):
  p2  single- + double-compression medium duty, long-thread, NPT-thread
  p3  weatherproof for ARMOURED cable (MCW), flange type (FL)
  p4  flameproof IIA/IIB (MCF)
  p5  flameproof IIC (MCF IIC)
  p6  IP68 PG thread, IP68 metric thread, double-compression UNARMOURED (MCW UN)

Two structural facts drive the expansion:

1. ONE product code carries up to THREE prices -- the entry thread standard
   (inch / metric / NPT) is a different orderable part at a different price.
   MCF 07 is 1708 / 1759 / 1831. Each becomes its own row.
2. The medium-duty page prints NO product code at all. Those rows get a
   synthetic identity from what IS printed (family + size + thread), marked
   with a leading '~' and a note.

Shroud rates ride in a column beside the gland. They become their own rows:
the team's working sheet counts and discounts a shroud as a separate line.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", ".claude", "skills", "termination-price-ingest", "scripts"))
import termlib as TL  # noqa: E402

BRAND = "METAL CRAFT"
EFF = "2026-07-01"
SRC = "termination/price-lists/METAL CRAFT/METAL CRAFT_2026-07-01.pdf"

SYNTH_NOTE = ("supplier prints no catalogue number for this range; identity "
              "minted from family + size + thread")
SHROUD_NOTE = ("PVC shroud rate is printed as a column beside its gland, with "
               "no catalogue number of its own")

# --------------------------------------------------------------------------
# p2 -- medium duty. NO product code column on this page.
# (size_mm, size_in, sc_od, sc_et, sc_price, sc_pack,
#           dc_od, dc_et, dc_price, dc_pack, shroud)
# --------------------------------------------------------------------------
P2_MEDIUM = [
    (10, '3/8"', "06-09", '5/8"', 62.00, 150, "06-09", '5/8"', 250.00, 30, 14.00),
    (12, '1/2"', "09-12", '5/8"', 75.00, 150, "09-12", '5/8"', 280.00, 30, 14.00),
    (16, '5/8"', "12-14", '3/4"', 75.00, 150, "12-16", '3/4"', 310.00, 30, 15.00),
    (19, '3/4"', "14-16", '3/4"', 82.00, 100, "16-18", '3/4"', 351.00, 25, 15.00),
    (22, '7/8"', "16-18", '3/4"', 107.00, 96, "18-20", '3/4"', 430.00, 24, 22.00),
    (25, '1"', "18-21.5", '1"', 126.00, 72, "20-23", '1"', 510.00, 18, 25.00),
    (28, '1 1/8"', "21.5-26", '1 1/8"', 193.00, 36, "23-26", '1 1/8"', 625.00, 15, 30.00),
    (32, '1 1/4"', "26-31", '1 1/4"', 217.00, 30, "26-30", '1 1/4"', 835.00, 10, 47.00),
    (35, '1 3/8"', "31-34", '1.3/8"', 290.00, 24, "30-33", '1.3/8"', 940.00, 8, 58.00),
    (38, '1 1/2"', "34-38", '1.1/2"', 354.00, 24, "33-37", '1.1/2"', 1145.00, 6, 70.00),
    (45, '1 3/4"', "38-42", '1.3/4"', 434.00, 16, "37-43", '2"', 1575.00, 4, 70.00),
    (50, '2"', "42-48", '2"', 540.00, 12, "43-48", '2"', 1735.00, 3, 70.00),
    (57, '2 1/4"', "48-54", '2.1/4"', 685.00, 8, "48-54", '2.1/4"', 2080.00, 3, 82.00),
    (63, '2 1/2"', "54-60", '2.1/2"', 784.00, 6, "54-61", '2.1/2"', 2890.00, 2, 119.00),
    (70, '2 3/4"', "60-66", '2.3/4"', 963.00, 6, "61-67", '2.3/4"', 3260.00, 2, 144.00),
    (75, '3"', "66-72", '3"', 1083.00, 4, "67-73", '3"', 3945.00, 2, 151.00),
    (82, '3 1/4"', "72-78", '3.1/4"', 1349.00, 4, "73-78", '3.1/4"', 4570.00, 1, 170.00),
    (88, '3 1/2"', "78-84", '3.1/2"', 1680.00, 2, "78-84", '3.1/2"', 6100.00, 1, 188.00),
    (100, '4"', "84-92", '4"', 2105.00, 2, "84-94", '4"', 8035.00, 1, 212.00),
]

# p2 -- long thread IP55 (ET only). (od, size_mm, size_in, et, price, pack)
P2_LONG = [
    ("12-14", 16, '5/8"', '3/4"', 84.00, 100),
    ("14-16", 19, '3/4"', '3/4"', 104.00, 100),
    ("16-18", 22, '7/8"', '3/4"', 133.00, 96),
    ("18-21.5", 25, '1"', '1"', 171.00, 48),
    ("21.5-26", 28, '1.1/8"', '1 1/8"', 248.00, 36),
]

# p2 -- NPT thread IP65 (NPT only). (od, size_mm, size_in, npt, price, pack)
P2_NPT = [
    ("12-16", 16, '5/8"', '1/2" NPT', 359.00, 30),
    ("16-18", 19, '3/4"', '1/2" NPT', 486.00, 25),
    ("20-23", 25, '1"', '3/4" NPT', 658.00, 18),
    ("26-30", 32, '1.1/4"', '1" NPT', 1382.00, 10),
    ("33-37", 38, '1.1/2"', '1 1/4" NPT', 1705.00, 8),
]

# --------------------------------------------------------------------------
# p3 -- MCW, weatherproof for ARMOURED cable, IP66. ET + metric prices.
# (od, code, et, et_price, metric, metric_price, pack, shroud)
# --------------------------------------------------------------------------
P3_MCW = [
    ("08-12", "MCW 01SS", '3/4"', 330.00, "M20", 346.00, 30, 14.00),
    ("12-16.5", "MCW 01S", '3/4"', 366.00, "M20", 384.00, 25, 14.00),
    ("16.5-18.5", "MCW 01", '3/4"', 438.00, "M20", 441.00, 24, 15.00),
    ("16.5-18.5", "MCW 01A", '1"', 473.00, "M25", 496.00, 18, 15.00),
    ("18.5-20", "MCW 02", '1"', 536.00, "M25", 562.00, 18, 22.00),
    ("18.5-20", "MCW 02A", '3/4"', 550.00, "M20", 575.00, 18, 22.00),
    ("20-23", "MCW 03", '1"', 551.00, "M25", 577.00, 18, 22.00),
    ("23-26", "MCW 04", '1"', 732.00, "M25", 768.00, 14, 25.00),
    ("23-26", "MCW 04A", '1 1/4"', 815.00, "M32", 854.00, 10, 25.00),
    ("26-30", "MCW 05", '1 1/4"', 921.00, "M32", 967.00, 10, 30.00),
    ("26-30", "MCW 05A", '1 1/2"', 963.00, "M40", 1009.00, 8, 30.00),
    ("30-33", "MCW 06", '1 1/2"', 1280.00, "M40", 1343.00, 8, 47.00),
    ("30-33", "MCW 06A", '1 1/4"', 1312.00, "M32", 1377.00, 8, 47.00),
    ("33-37", "MCW 07", '1 1/2"', 1546.00, "M40", 1559.00, 8, 58.00),
    ("37-41", "MCW 08", '2"', 1866.00, "M50", 1960.00, 6, 70.00),
    ("41-46", "MCW 09", '2"', 2184.00, "M50", 2294.00, 4, 70.00),
    ("46-52", "MCW 010", '2"', 2396.00, "M50", 2517.00, 3, 70.00),
    ("46-52", "MCW 010A", '2 1/2"', 2678.00, "M63", 2812.00, 3, 82.00),
    ("52-56", "MCW 011S", '2 1/2"', 3502.00, "M63", 3675.00, 2, 119.00),
    ("56-60", "MCW 011", '2 1/2"', 3530.00, "M63", 3709.00, 2, 119.00),
    ("60-66", "MCW 012", '3"', 4197.00, "M75", 4408.00, 2, 144.00),
    ("66-72", "MCW 013A", '3"', 5389.00, "M75", 5659.00, 2, 188.00),
    ("72-78", "MCW 013", '3 1/4"', 5607.00, "M82", 5891.00, 1, 188.00),
    ("78-84", "MCW 014", '3 1/2"', 6433.00, "M88", 6760.00, 1, 212.00),
    ("84-94", "MCW 015", '4"', 9019.00, "M100", 9475.00, 1, 258.00),
    ("94-104", "MCW 016", '4 1/2"', 10596.00, "M125", 11115.00, 1, None),
]

# p3 -- flange type IP55. No thread column. (od, code, price, pack)
P3_FLANGE = [
    ("13.0-16.5", "FL 5", 189.00, 72),
    ("17.0-19.0", "FL 4", 217.00, 40),
    ("19.5-21.0", "FL 3", 235.00, 48),
    ("21.5-24.0", "FL 2", 295.00, 24),
    ("24.5-29.0", "FL 1", 353.00, 24),
    ("29.5-33.0", "FL 11", 424.00, 18),
    ("33.5-36.0", "FL 0", 516.00, 18),
    ("36.5-39.0", "FL 00", 607.00, 16),
    ("39.5-42.0", "FL 38", 658.00, 12),
    ("42.5-48.0", "FL 001", 777.00, 12),
    ("48.5-52.0", "FL 002", 924.00, 12),
    ("52.5-58.0", "FL 003", 988.00, 12),
    ("58.5-67.0", "FL 0033", 1216.00, 8),
    ("67.5-77.0", "FL 004", 1569.00, 8),
    ("77.5-86.5", "FL 005", 1965.00, 6),
]

# --------------------------------------------------------------------------
# p4 / p5 -- flameproof, ET + metric + NPT.
# (od, code, et, et_price, metric, metric_price, npt, npt_price, pack, shroud)
# --------------------------------------------------------------------------
P4_MCF = [
    ("08-12", "MCF 01SS", '3/4"', 423.00, "M20", 437.00, '1/2" NPT', 449.00, 30, 14.00),
    ("12-16.5", "MCF 01S", '3/4"', 452.00, "M20", 464.00, '1/2" NPT', 479.00, 25, 14.00),
    ("16.5-18.5", "MCF 01", '3/4"', 514.00, "M20", 529.00, '1/2" NPT', 546.00, 24, 15.00),
    ("16.5-18.5", "MCF 01A", '1"', 545.00, "M25", 561.00, '3/4" NPT', 579.00, 18, 15.00),
    ("18.5-20", "MCF 02", '1"', 651.00, "M25", 669.00, '3/4" NPT', 697.00, 18, 22.00),
    ("18.5-20", "MCF 02A", '3/4"', 682.00, "M20", 701.00, '1/2" NPT', 730.00, 18, 22.00),
    ("20-23", "MCF 03", '1"', 732.00, "M25", 755.00, '3/4" NPT', 784.00, 18, 22.00),
    ("23-26", "MCF 04", '1"', 908.00, "M25", 935.00, '3/4" NPT', 974.00, 14, 25.00),
    ("23-26", "MCF 04A", '1 1/4"', 1019.00, "M32", 1048.00, '1" NPT', 1091.00, 10, 25.00),
    ("26-30", "MCF 05", '1 1/4"', 1075.00, "M32", 1107.00, '1" NPT', 1152.00, 10, 30.00),
    ("26-30", "MCF 05A", '1 1/2"', 1137.00, "M40", 1169.00, '1 1/4" NPT', 1217.00, 8, 30.00),
    ("30-33", "MCF 06", '1 1/2"', 1521.00, "M40", 1566.00, '1 1/4" NPT', 1629.00, 8, 47.00),
    ("30-33", "MCF 06A", '1 1/4"', 1589.00, "M32", 1633.00, '1" NPT', 1701.00, 8, 47.00),
    ("33-37", "MCF 07", '1 1/2"', 1708.00, "M40", 1759.00, '1 1/4" NPT', 1831.00, 8, 58.00),
    ("37-41", "MCF 08", '2"', 2145.00, "M50", 2210.00, '1 1/2" NPT', 2299.00, 6, 70.00),
    ("41-46", "MCF 09", '2"', 2445.00, "M50", 2518.00, '1 1/2" NPT', 2619.00, 4, 70.00),
    ("46-52", "MCF 010", '2"', 2755.00, "M50", 2837.00, '1 1/2" NPT', 2952.00, 3, 70.00),
    ("46-52", "MCF 010A", '2 1/2"', 3042.00, "M63", 3133.00, '2" NPT', 3260.00, 3, 82.00),
    # NPT 3696 is printed BELOW the metric 3965 on this one row, against the
    # trend of every other row in the table. Ingested as printed, flagged.
    ("52-56", "MCF 011S", '2 1/2"', 3851.00, "M63", 3965.00, '2" NPT', 3696.00, 2, 119.00),
    ("56-60", "MCF 011", '2 1/2"', 3870.00, "M63", 3987.00, '2" NPT', 4127.00, 2, 119.00),
    ("60-66", "MCF 012", '3"', 4658.00, "M75", 4795.00, '2 1/2" NPT', 4989.00, 2, 144.00),
    ("66-72", "MCF 013A", '3"', 5665.00, "M75", 5833.00, '2 1/2" NPT', 6071.00, 2, 188.00),
    ("72-78", "MCF 013", '3 1/4"', 6113.00, "M82", 6295.00, '3" NPT', 6551.00, 1, 188.00),
    ("78-84", "MCF 014", '3 1/2"', 7132.00, "M88", 7346.00, None, None, 1, 212.00),
    ("84-94", "MCF 015", '4"', 9800.00, "M100", 10093.00, None, None, 1, 258.00),
    ("94-104", "MCF 016", '4 1/2"', 11045.00, "M125", 11376.00, None, None, 1, None),
]

P5_MCF_IIC = [
    ("08-12", "MCF IIC 01SS", '3/4"', 445.00, "M20", 463.00, '1/2" NPT', 481.00, 28, 13.00),
    ("12-16.5", "MCF IIC 01S", '3/4"', 474.00, "M20", 494.00, '1/2" NPT', 513.00, 25, 13.00),
    ("16.5-18.5", "MCF IIC 01", '3/4"', 531.00, "M20", 551.00, '1/2" NPT', 573.00, 24, 14.00),
    ("16.5-18.5", "MCF IIC 01A", '1"', 571.00, "M25", 597.00, '3/4" NPT', 619.00, 18, 14.00),
    ("18.5-20", "MCF IIC 02", '1"', 684.00, "M25", 718.00, '3/4" NPT', 746.00, 18, 21.00),
    ("18.5-20", "MCF IIC 02A", '3/4"', 713.00, "M20", 750.00, '1/2" NPT', 780.00, 18, 21.00),
    ("20-23", "MCF IIC 03", '1"', 769.00, "M25", 807.00, '3/4" NPT', 841.00, 18, 21.00),
    ("23-26", "MCF IIC 04", '1"', 953.00, "M25", 1002.00, '3/4" NPT', 1042.00, 10, 24.00),
    ("23-26", "MCF IIC 04A", '1 1/4"', 1068.00, "M32", 1120.00, '1" NPT', 1165.00, 8, 24.00),
    # metric 1260 sits ABOVE the NPT 1235 here, against the table's trend.
    ("26-30", "MCF IIC 05", '1 1/4"', 1129.00, "M32", 1260.00, '1" NPT', 1235.00, 10, 29.00),
    ("26-30", "MCF IIC 05A", '1 1/2"', 1191.00, "M40", 1252.00, '1 1/4" NPT', 1303.00, 8, 29.00),
    ("30-33", "MCF IIC 06", '1 1/2"', 1596.00, "M40", 1677.00, '1 1/4" NPT', 1744.00, 7, 45.00),
    ("30-33", "MCF IIC 06A", '1 1/4"', 1666.00, "M32", 1751.00, '1" NPT', 1821.00, 7, 45.00),
    ("33-37", "MCF IIC 07", '1 1/2"', 1794.00, "M40", 1885.00, '1 1/4" NPT', 1960.00, 7, 55.00),
    ("37-41", "MCF IIC 08", '2"', 2253.00, "M50", 2368.00, '1 1/2" NPT', 2461.00, 3, 67.00),
    ("41-46", "MCF IIC 09", '2"', 2567.00, "M50", 2696.00, '1 1/2" NPT', 2806.00, 3, 67.00),
    # ET 2894 sits ABOVE the metric 2828 here, against the table's trend.
    ("46-52", "MCF IIC 010", '2"', 2894.00, "M50", 2828.00, '1 1/2" NPT', 3160.00, 3, 67.00),
    ("46-52", "MCF IIC 010A", '2 1/2"', 3194.00, "M63", 3356.00, '2" NPT', 3490.00, 3, 78.00),
    ("52-56", "MCF IIC 011S", '2 1/2"', 3622.00, "M63", 3804.00, '2" NPT', 3957.00, 2, 113.00),
    ("56-60", "MCF IIC 011", '2 1/2"', 4043.00, "M63", 4246.00, '2" NPT', 4416.00, 2, 113.00),
    ("60-66", "MCF IIC 012", '3"', 4889.00, "M75", 5138.00, '2 1/2" NPT', 5339.00, 2, 137.00),
    ("66-72", "MCF IIC 013A", '3"', 5948.00, "M75", 6249.00, '2 1/2" NPT', 6498.00, 2, 179.00),
    ("72-78", "MCF IIC 013", '3 1/4"', 6417.00, "M82", 6743.00, '3" NPT', 7011.00, 1, 179.00),
    ("78-84", "MCF IIC 014", '3 1/2"', 7489.00, "M88", 7869.00, None, None, 1, 202.00),
    ("84-94", "MCF IIC 015", '4"', 10734.00, "M100", 11276.00, None, None, 1, 246.00),
    ("94-104", "MCF IIC 016", '4 1/2"', 12096.00, "M125", 12709.00, None, None, 1, None),
]

# --------------------------------------------------------------------------
# p6 -- IP68 (code IS the thread) and the unarmoured range.
# --------------------------------------------------------------------------
P6_PG = [  # (code, od, price, pack)
    ("PG-7", "2.00-6.00", 74.00, 200),
    ("PG-9", "3.00-8.00", 96.00, 100),
    ("PG-11", "4.00-10.00", 133.00, 100),
    ("PG-13.5", "5.00-12.00", 152.00, 120),
    ("PG-16", "8.00-14.00", 169.00, 100),
    ("PG-21", "11.00-18.00", 260.00, 42),
    ("PG-29", "16.00-25.00", 491.00, 24),
    ("PG-36", "22.00-32.00", 713.00, 16),
    ("PG-42", "28.00-38.00", 1006.00, 8),
    ("PG-48", "34.00-44.00", 1389.00, 8),
]

P6_METRIC = [  # (code, od, price, pack)
    ("M 12", "2.00-6.00", 78.00, 200),
    ("M 16", "3.00-8.00", 130.00, 100),
    ("M 20", "5.00-12.00", 172.00, 100),
    ("M 25", "9.00-16.00", 257.00, 48),
    ("M 32", "12.00-21.00", 387.00, 30),
    ("M 40", "18.00-28.00", 691.00, 20),
    # pack 104 breaks the descending run (…30, 20, ?, 4). Printed as 104;
    # ingested as printed and flagged rather than "corrected" to 10.
    ("M 50", "26.00-36.00", 1184.00, 104),
    ("M 63", "36.00-48.00", 1518.00, 4),
    ("M 75", "48.00-63.00", 2789.00, None),
]

# p6 -- unarmoured. ONE price column, and its "Entry Thread ET" header lies:
# the column mixes inch sizes with M28 / M40 / M42 / M70 metric ones, so the
# standard is read per row, not from the header.
P6_MCW_UN = [  # (od, code, thread, price, pack, shroud)
    ("9-13", "MCW 01SS UN", '3/4"', 285.00, 30, 11.00),
    ("13-14.5", "MCW 01S UN", '3/4"', 340.00, 25, 11.00),
    ("14.5-18", "MCW 01A UN", '1"', 413.00, 18, 11.00),
    ("18-20", "MCW 02 UN", '1"', 492.00, 18, 18.00),
    ("20-23", "MCW 03 UN", "M28", 534.00, 18, 18.00),
    ("23-26", "MCW 04A UN", '1 1/4"', 766.00, 12, 21.00),
    ("26-30", "MCW 05A UN", '1 1/2"', 842.00, 8, 25.00),
    ("30-33", "MCW 06A UN", "M40", 1053.00, 8, 39.00),
    ("33-36", "MCW 07 UN", "M42", 1364.00, 8, 48.00),
    ("36-41", "MCW 08 UN", '2"', 1710.00, 6, 58.00),
    ("41-44", "MCW 09 UN", '2"', 2020.00, 4, 58.00),
    ("44-52", "MCW 010A UN", '2 1/2"', 2540.00, 3, 68.00),
    ("52-60", "MCW 011S UN", "M70", 3279.00, 2, 98.00),
    ("60-66", "MCW 012 UN", '3"', 3801.00, 2, 119.00),
    ("66-72", "MCW 013 UN", '3 1/4"', 4927.00, 2, 156.00),
    ("72-80", "MCW 014 UN", '3 1/2"', 6006.00, 1, 156.00),
    ("80-90", "MCW 015 UN", '4"', 8825.00, 1, 176.00),
]


# --------------------------------------------------------------------------
def gland(code, family, od, thread_text, rate, pack, page,
          ip="", armour="NA", gas="NA", material="BRASS", note=""):
    lo, hi = TL.parse_od_range(od)
    std, size = TL.classify_thread(thread_text)
    return {
        "item_class": "GLAND",
        "product_family": family,
        "product_code": code,
        "description": f"{family} cable gland, cable OD {od} mm"
                       + (f", entry thread {size}" if size else ""),
        "od_min_mm": lo, "od_max_mm": hi,
        "thread_standard": std, "thread_size": size,
        "material": material,
        "armour_applicability": armour,
        "protection_ip": ip,
        "gas_group": gas,
        "rate": rate, "rate_uom": "per_piece", "pack_per_box": pack,
        "source_page": page,
        "notes": note,
    }


def shroud(parent_code, family, rate, page, gland_size=None, note=""):
    """A shroud row derived from the rate column beside its gland."""
    return {
        "item_class": "SHROUD",
        "product_family": family + " - PVC shroud",
        "product_code": TL.synth_code("SHROUD", parent_code),
        "description": f"PVC shroud for {parent_code}",
        "fits_code": parent_code if not TL.is_synthetic(parent_code) else None,
        "gland_size_mm": gland_size,
        "material": "PVC",
        "rate": rate, "rate_uom": "per_piece",
        "source_page": page,
        "notes": (note + "; " if note else "") + SHROUD_NOTE,
    }


def build():
    rows = []

    # ---- p2 medium duty: no catalogue number, so synth an identity --------
    for (smm, sin, sc_od, sc_et, sc_p, sc_pk,
         dc_od, dc_et, dc_p, dc_pk, shr) in P2_MEDIUM:
        for fam, od, et, price, pack, ip in (
                ("SC MEDIUM DUTY IP55", sc_od, sc_et, sc_p, sc_pk, "IP55"),
                ("DC MEDIUM DUTY IP65", dc_od, dc_et, dc_p, dc_pk, "IP65")):
            code = TL.synth_code(fam, f"{smm}MM", et)
            g = gland(code, fam, od, et, price, pack, 2, ip=ip,
                      note=SYNTH_NOTE)
            g["gland_size_mm"] = smm
            g["description"] = (f"{fam} cable gland, size {smm} mm ({sin}), "
                                f"cable OD {od} mm")
            rows.append(g)
        # ONE shroud per size, shared by the single- and double-compression
        # gland of that size -- the page prints a single shroud column.
        rows.append(shroud(
            TL.synth_code("MEDIUM DUTY", f"{smm}MM"), "MEDIUM DUTY", shr, 2,
            gland_size=smm,
            note=f"fits any medium-duty gland of size {smm} mm"))

    for od, smm, sin, et, price, pack in P2_LONG:
        fam = "SC MEDIUM DUTY LONG THREAD IP55"
        code = TL.synth_code(fam, f"{smm}MM", et)
        g = gland(code, fam, od, et, price, pack, 2, ip="IP55",
                  note=SYNTH_NOTE)
        g["gland_size_mm"] = smm
        rows.append(g)

    for od, smm, sin, npt, price, pack in P2_NPT:
        fam = "DC MEDIUM DUTY NPT IP65"
        code = TL.synth_code(fam, f"{smm}MM", npt)
        g = gland(code, fam, od, npt, price, pack, 2, ip="IP65",
                  note=SYNTH_NOTE)
        g["gland_size_mm"] = smm
        rows.append(g)

    # ---- p3 MCW (armoured) : two thread standards, one shroud ------------
    fam = "WEATHERPROOF ARMOURED IP66"
    for od, code, et, etp, met, metp, pack, shr in P3_MCW:
        rows.append(gland(code, fam, od, et, etp, pack, 3, ip="IP66",
                          armour="armoured"))
        rows.append(gland(code, fam, od, met, metp, pack, 3, ip="IP66",
                          armour="armoured"))
        if shr is not None:
            rows.append(shroud(code, fam, shr, 3))

    fam = "FLANGE TYPE IP55"
    for od, code, price, pack in P3_FLANGE:
        rows.append(gland(code, fam, od, "", price, pack, 3, ip="IP55"))

    # ---- p4 / p5 flameproof : three thread standards ---------------------
    for table, fam, gas, page in (
            (P4_MCF, "FLAMEPROOF IIA/IIB IP66", "IIA-IIB", 4),
            (P5_MCF_IIC, "FLAMEPROOF IIC IP66", "IIC", 5)):
        for (od, code, et, etp, met, metp, npt, nptp, pack, shr) in table:
            for thread, price in ((et, etp), (met, metp), (npt, nptp)):
                if thread is None or price is None:
                    continue
                rows.append(gland(code, fam, od, thread, price, pack, page,
                                  ip="IP66", armour="armoured", gas=gas))
            if shr is not None:
                rows.append(shroud(code, fam, shr, page))

    # ---- p6 IP68 : the code IS the thread designation --------------------
    for code, od, price, pack in P6_PG:
        rows.append(gland(code, "IP68 PG THREAD", od, code, price, pack, 6,
                          ip="IP68"))
    for code, od, price, pack in P6_METRIC:
        note = ("packing 104 is printed as such and breaks the table's "
                "descending run") if pack == 104 else ""
        rows.append(gland(code, "IP68 METRIC THREAD", od, code, price, pack, 6,
                          ip="IP68", note=note))

    # ---- p6 unarmoured ---------------------------------------------------
    fam = "DC UNARMOURED WEATHERPROOF IP66"
    for od, code, thread, price, pack, shr in P6_MCW_UN:
        rows.append(gland(code, fam, od, thread, price, pack, 6, ip="IP66",
                          armour="unarmoured"))
        if shr is not None:
            rows.append(shroud(code, fam, shr, 6))

    return rows


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    payload = {
        "brand": BRAND,
        "effective_date": EFF,
        "source_pdf": SRC,
        "ex_gst": True,
        "notes": ("Rates ex-works; taxes and packing charged extra "
                  "(list T&C 1-3). Nickel plated as standard; chrome/tin "
                  "plating extra."),
        "rows": build(),
    }
    dest = os.path.join(out_dir, "metalcraft_catalog.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    n = len(payload["rows"])
    glands = sum(1 for r in payload["rows"] if r["item_class"] == "GLAND")
    print(f"wrote {dest}: {n} rows ({glands} glands, {n - glands} shrouds)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
