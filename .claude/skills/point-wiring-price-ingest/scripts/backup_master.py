"""Snapshot pricing/point-wiring-master.xlsx before any write.

    python backup_master.py "<point-wiring-master.xlsx>" "<abs>/Point Wiring/_backups"

Always run this first. Every other writer in the chain is append-only, but a
bad payload is far cheaper to undo from a snapshot than to unpick row by row.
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
    dest = os.path.join(backup_dir, f"point-wiring-master_{stamp}.xlsx")
    shutil.copy2(master, dest)
    print(f"backed up -> {dest}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(*sys.argv[1:]))
