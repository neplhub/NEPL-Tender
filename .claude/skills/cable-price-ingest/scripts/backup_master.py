"""Timestamped backup of the price master before any write.

Usage: python backup_master.py "<cable-price-master.xlsx>" "<backup_dir>"
"""
import sys, os, shutil
from datetime import datetime


def main(master, backup_dir):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    os.makedirs(backup_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(backup_dir, f"price-master_{stamp}.xlsx")
    shutil.copy2(master, dest)
    print(f"Backed up -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
