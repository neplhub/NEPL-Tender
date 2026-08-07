"""Quick CLI to normalize one or more cable descriptions (diagnostic/testing).

Usage: python normalize_desc.py "3C x 6 Sqmm Cu. Ar. Cable" ["..."]
"""
import sys, json
import pricelib as PL

for s in sys.argv[1:]:
    print(s, "->", json.dumps(PL.parse_description(s)))
