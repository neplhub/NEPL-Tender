"""Dry-run cable detection for a BOQ: prints every detected cable line item,
its normalized spec, and whether it would be priced or marked N/A. Writes
nothing. Use this to sanity-check detection before pricing.

Usage: python detect_cable_items.py "<boq.xlsx>" "<cable-price-master.xlsx>"
"""
import sys
import price_tender as PT

if __name__ == "__main__":
    PT.price_workbook(sys.argv[1], sys.argv[2], out_dir=None, dry_run=True)
