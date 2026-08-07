"""Snapshot the termination master before any write.

    python backup_master.py "<termination-master.xlsx>" "<backup_dir>"
"""
import os
import shutil
import sys
from datetime import datetime


def main(master, backup_dir):
    if not os.path.exists(master):
        print(f"ERROR: master not found: {master}")
        return 1
    os.makedirs(backup_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(backup_dir, f"termination-master_{stamp}.xlsx")
    shutil.copy2(master, dest)
    print(f"Backed up -> {dest}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
