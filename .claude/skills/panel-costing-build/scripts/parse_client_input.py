"""Stage the client's files and digest whatever a script can read.

    python parse_client_input.py "<drive folder url|id  OR  local dir>" \
        "<out dir>" [--service-account PATH]

Downloads the client's files, then writes:
  <out>/files/...              the raw files
  <out>/client-digest.md       everything a script could extract
  <out>/feeder-schedule.template.json

It deliberately does NOT try to parse the feeder schedule itself. Across the
reference set the client input has been a photo of a screen, a handwritten
notebook page, a 12-page PDF BOM and an Excel sheet -- and the photo and the
notebook page are only readable by looking at them. So the division of labour is
the same one `cable-price-ingest` uses for price lists: **Claude reads the
images and drawings visually** and writes `feeder-schedule.json`; scripts do the
mechanical extraction and all the arithmetic downstream.

That JSON is the review point. It is small enough to check against the client's
document in under a minute, and everything after it is deterministic.
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}

TEMPLATE = {
    "project": "<name>",
    "source": "<which client file this came from>",
    "panels": [{
        "name": "<panel name, becomes the tab name>",
        "archetype": ("<PCC-metered | distribution-plain | sub-panel | APFC | "
                      "MCC | PDB | IMCC | IMCC-DT | PDB-DC | PDB-SP | "
                      "plug-socket | plug-socket-DC>"),
        "params": {
            "fault_level_ka": [
                {"role": "incomer", "ka": None},
                {"role": "outgoing", "ka": None},
            ],
            "release_type": "TM",
            "busbar_material": "AL (CD-0.8)",
            "mounting": "Floor Mounting",
            "cable_entry": "BOTTOM",
        },
        "feeders": [
            {"role": "incomer", "device": "MCCB", "rating_a": 0, "poles": 4,
             "qty": 1, "names": []},
            {"role": "outgoing", "device": "MCB", "rating_a": 0, "poles": 4,
             "qty": 0, "names": ["<identical feeders are ONE block with a qty>"]},
            {"role": "outgoing", "device": "APFC", "kvar": 0,
             "stages": [{"kvar": 0, "qty": 0}]},
            # Motor feeders are keyed by kW + starter type, not amps. kw may be
            # omitted when the client states a STANDARD HP (5 HP -> 3.7 kW);
            # a non-standard HP must stay unresolved -> the block goes REVIEW.
            {"role": "outgoing", "device": "STARTER",
             "starter_type": "<DOL | SD | RDOL>", "kw": 0, "qty": 0,
             "names": []},
            {"role": "outgoing", "device": "VFD", "kw": 0, "qty": 0,
             "names": []},
            # Plug-socket feeders are keyed by the socket: pins (3/5) or
            # phase (1/3), exactly as the client words it.
            {"role": "outgoing", "device": "PLUG_SOCKET", "pins": 0,
             "phase": 0, "qty": 0, "names": []},
            {"role": "outgoing", "device": "CONTROL_TRANSFORMER", "kva": 0,
             "qty": 0},
        ],
    }],
}


def digest_xlsx(path, out):
    import openpyxl
    try:
        wb = openpyxl.load_workbook(path, data_only=True)
    except Exception as e:
        out.append(f"  (could not read: {e})")
        return
    for ws in wb.worksheets:
        out.append(f"\n### sheet: {ws.title}  ({ws.max_row} x {ws.max_column})")
        for r in range(1, min(ws.max_row, 200) + 1):
            cells = []
            for c in range(1, min(ws.max_column, 15) + 1):
                v = ws.cell(r, c).value
                if v is not None and str(v).strip():
                    cells.append(f"{openpyxl.utils.get_column_letter(c)}={v}")
            if cells:
                out.append("  " + " | ".join(str(x)[:60] for x in cells))


def digest_pdf(path, out):
    try:
        import pdfplumber
    except ImportError:
        out.append("  (pdfplumber not installed)")
        return
    with pdfplumber.open(path) as pdf:
        out.append(f"  {len(pdf.pages)} pages")
        for i, page in enumerate(pdf.pages[:20], 1):
            txt = (page.extract_text() or "").strip()
            if not txt:
                out.append(f"\n### page {i}: (no text layer - a DRAWING. "
                           f"Claude must READ THIS PAGE VISUALLY.)")
                continue
            out.append(f"\n### page {i}")
            for line in txt.splitlines()[:80]:
                out.append("  " + line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="Drive folder url/id, or a local directory")
    ap.add_argument("out")
    ap.add_argument("--service-account")
    args = ap.parse_args()

    files_dir = os.path.join(args.out, "files")
    os.makedirs(files_dir, exist_ok=True)

    local = []
    if os.path.isdir(args.source):
        for root, _, names in os.walk(args.source):
            for n in names:
                src = os.path.join(root, n)
                dst = os.path.join(files_dir, n)
                shutil.copy2(src, dst)
                local.append(dst)
    else:
        import driveio
        drive = driveio.get_drive(args.service_account)
        fid = driveio.folder_id(args.source)
        for meta in driveio.list_folder(drive, fid):
            if meta["mimeType"].endswith(".folder"):
                continue
            local.append(driveio.download(drive, meta, files_dir))

    lines = ["# Client input digest", "",
             f"Source: `{args.source}`", f"{len(local)} file(s).", ""]
    needs_eyes = []

    for p in sorted(local):
        ext = os.path.splitext(p)[1].lower()
        lines.append(f"\n## {os.path.basename(p)}")
        if ext in IMAGE_EXT:
            lines.append("  **IMAGE - no script can read this. "
                         "Claude must open it with the Read tool.**")
            needs_eyes.append(p)
        elif ext in (".xlsx", ".xlsm", ".xls"):
            digest_xlsx(p, lines)
        elif ext == ".pdf":
            digest_pdf(p, lines)
            needs_eyes.append(p)
        else:
            lines.append(f"  (not digested: {ext})")

    dg = os.path.join(args.out, "client-digest.md")
    with open(dg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    tp = os.path.join(args.out, "feeder-schedule.template.json")
    if not os.path.exists(tp):
        with open(tp, "w", encoding="utf-8") as fh:
            json.dump(TEMPLATE, fh, indent=2)

    print(f"  {len(local)} file(s) -> {files_dir}")
    print(f"  digest  -> {dg}")
    print(f"  template-> {tp}")
    if needs_eyes:
        print(f"\n  {len(needs_eyes)} file(s) MUST be read visually "
              f"(images / drawings):")
        for p in needs_eyes:
            print(f"    {p}")
    print("\n  Next: read those, then write feeder-schedule.json. "
          "Group identical feeders into ONE block with a qty (spares included), "
          "and do not guess the fault level - ask.")


if __name__ == "__main__":
    main()
