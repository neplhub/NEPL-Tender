"""Metal Craft National Price List W.E.F. 01/09/2026 -- PAGE 2 ONLY.

    python gen_metalcraft_2026_09.py "<out_dir>"

The PDF is scanned (no text layer); every figure below was read visually off
the rasterized p2 (2026-12-04). Reuses gen_metalcraft.py's builder so the
synthetic codes and row shapes are identical to the July rows they supersede.

Pages 3-6 (MCW, flange, flameproof, IP68, MCW UN) are NOT transcribed yet --
their 01-07-2026 rows stay live. Cross-check vs July: every p2 gland price is
+9.7..12% (median +10%); shrouds, ODs, threads and pack sizes unchanged.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_metalcraft as G  # noqa: E402

G.EFF = "2026-09-01"
G.SRC = "termination/price-lists/METAL CRAFT/METAL CRAFT_2026-09-01.pdf"

# (size_mm, size_in, sc_od, sc_et, sc_price, sc_pack,
#           dc_od, dc_et, dc_price, dc_pack, shroud)
G.P2_MEDIUM = [
    (10, '3/8"', "06-09", '5/8"', 68.00, 150, "06-09", '5/8"', 275.00, 30, 14.00),
    (12, '1/2"', "09-12", '5/8"', 83.00, 150, "09-12", '5/8"', 310.00, 30, 14.00),
    (16, '5/8"', "12-14", '3/4"', 83.00, 150, "12-16", '3/4"', 345.00, 30, 15.00),
    (19, '3/4"', "14-16", '3/4"', 90.00, 100, "16-18", '3/4"', 390.00, 25, 15.00),
    (22, '7/8"', "16-18", '3/4"', 120.00, 96, "18-20", '3/4"', 475.00, 24, 22.00),
    (25, '1"', "18-21.5", '1"', 140.00, 72, "20-23", '1"', 565.00, 18, 25.00),
    (28, '1 1/8"', "21.5-26", '1 1/8"', 215.00, 36, "23-26", '1 1/8"', 695.00, 15, 30.00),
    (32, '1 1/4"', "26-31", '1 1/4"', 240.00, 30, "26-30", '1 1/4"', 920.00, 10, 47.00),
    (35, '1 3/8"', "31-34", '1.3/8"', 320.00, 24, "30-33", '1.3/8"', 1045.00, 8, 58.00),
    (38, '1 1/2"', "34-38", '1.1/2"', 390.00, 24, "33-37", '1.1/2"', 1260.00, 6, 70.00),
    (45, '1 3/4"', "38-42", '1.3/4"', 480.00, 16, "37-43", '2"', 1735.00, 4, 70.00),
    (50, '2"', "42-48", '2"', 595.00, 12, "43-48", '2"', 1910.00, 3, 70.00),
    (57, '2 1/4"', "48-54", '2.1/4"', 755.00, 8, "48-54", '2.1/4"', 2290.00, 3, 82.00),
    (63, '2 1/2"', "54-60", '2.1/2"', 865.00, 6, "54-61", '2.1/2"', 3180.00, 2, 119.00),
    (70, '2 3/4"', "60-66", '2.3/4"', 1060.00, 6, "61-67", '2.3/4"', 3590.00, 2, 144.00),
    (75, '3"', "66-72", '3"', 1195.00, 4, "67-73", '3"', 4340.00, 2, 151.00),
    (82, '3 1/4"', "72-78", '3.1/4"', 1490.00, 4, "73-78", '3.1/4"', 5030.00, 1, 170.00),
    (88, '3 1/2"', "78-84", '3.1/2"', 1855.00, 2, "78-84", '3.1/2"', 6715.00, 1, 188.00),
    (100, '4"', "84-92", '4"', 2320.00, 2, "84-94", '4"', 8845.00, 1, 212.00),
]
G.P2_LONG = [
    ("12-14", 16, '5/8"', '3/4"', 95.00, 100),
    ("14-16", 19, '3/4"', '3/4"', 115.00, 100),
    ("16-18", 22, '7/8"', '3/4"', 150.00, 96),
    ("18-21.5", 25, '1"', '1"', 190.00, 48),
    ("21.5-26", 28, '1.1/8"', '1 1/8"', 275.00, 36),
]
G.P2_NPT = [
    ("12-16", 16, '5/8"', '1/2" NPT', 395.00, 30),
    ("16-18", 19, '3/4"', '1/2" NPT', 535.00, 25),
    ("20-23", 25, '1"', '3/4" NPT', 725.00, 18),
    ("26-30", 32, '1.1/4"', '1" NPT', 1520.00, 10),
    ("33-37", 38, '1.1/2"', '1 1/4" NPT', 1880.00, 8),
]
# pages 3-6 not transcribed for this issue
G.P3_MCW = G.P3_FLANGE = G.P4_MCF = G.P5_MCF_IIC = []
G.P6_PG = G.P6_METRIC = G.P6_MCW_UN = []


def main(out_dir):
    # G.main writes a fixed name; build in a temp dir so the July payload
    # (metalcraft_catalog.json) in staging is never overwritten
    import shutil
    import tempfile
    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp()
    G.main(tmp)
    dst = os.path.join(out_dir, "metalcraft_catalog_2026-09-01.json")
    shutil.move(os.path.join(tmp, "metalcraft_catalog.json"), dst)
    print(f"-> {dst}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
