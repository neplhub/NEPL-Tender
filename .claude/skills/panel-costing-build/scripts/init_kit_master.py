"""Create (or refresh) the `Panel Kit Master` Google Sheet from the learned JSON.

    python init_kit_master.py "<abs>/panels/_kits" "<drive folder url or id>" \
        [--title "Panel Kit Master"] [--service-account PATH]

The kit master is a Google Sheet, not code, on purpose: the team reviews and
edits the kits in Sheets, and the skill only ever reads it. That is what lets
them own their own vocabulary -- including the long-standing misspellings
(MOTOR MECHNISM, AUXILARY CONTACT, SPREDER LINK) -- without anyone silently
"correcting" it in a Python file they cannot see.

Re-running UPDATES the existing sheet in place (found by title in the folder)
rather than creating a second copy.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import costinglib as CL  # noqa: E402
import driveio  # noqa: E402
import sheetio  # noqa: E402

# Tab -> the JSON file that seeds it. panel_params has no JSON: it is a fixed
# questionnaire, because these are the values the client's feeder list can never
# supply and which we refuse to guess.
SEEDS = {
    "kits": "kits.json",
    "kit_rules": "kit_rules.json",
    "archetypes": "archetypes.json",
    "sizing": "sizing.json",
    "kvar_stages": "kvar_stages.json",
    "tail_blocks": "tail_blocks.json",
}

PANEL_PARAMS = [
    ["fault_level_ka", "Prospective short-circuit level of the panel. Sets the "
     "kA in every breaker DESCRIPTION.", "YES - never guessed",
     "25 (sub-panel) / 36 / 50 / 70 (fed by a large transformer)"],
    ["release_type", "TM (thermal-magnetic) or MP (microprocessor).",
     "YES", "TM"],
    ["busbar_material", "AL or CU, and the current density.", "no", "AL (CD-0.8)"],
    ["mounting", "Floor / wall mounting.", "no", "Floor Mounting"],
    ["cable_entry", "TOP or BOTTOM.", "no", "BOTTOM"],
    ["paint_shade", "RAL shade for the enclosure.", "no", "RAL 7035"],
]

# Item type -> default MAKE. Only the types that are unambiguous across the
# whole corpus; anything the sheets disagree about is left to the kit row.
MAKES = [
    ["MCCB / MCB / ACB / CONTACTOR / RELEASE", "SCHNEIDER", "the protection make"],
    ["LED INDICATION / PUSH BUTTON / EMG. STOP", "TEKNIC", ""],
    ["SELECTOR SWITCH / TNC SWITCH", "SALZER", ""],
    ["CT / NEUTRAL LINK / PANEL LIGHT / COOLING FAN", "REPUTED",
     "REPUTED is a procurement placeholder, not a brand"],
    ["CT TERMINAL / POWER TERMINAL / CONTROL TERMINAL / FUSE TB", "ELMEX", ""],
    ["LUGS & FERRULING", "BRACO", ""],
    ["POWER WIRE / CONTROL WIRE / CT WIRE / EARTHING WIRE",
     "RR/FINOLEX/HAVELLS-STANDARD", "MODEL is FRLS"],
    ["MFM / AMMETER / VOLTMETER", "SECURE/ELMEASURE/REPUTED", ""],
    ["TIMER / VMR", "GIC", ""],
    ["ENCLOSURE", "NEPL", "the fabricator"],
    ["BUSBAR / WIRING / DESIGN / LABOUR / TRANSPORT", "STD", ""],
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kits_dir")
    ap.add_argument("folder", help="Drive folder URL or id")
    ap.add_argument("--sheet", help="write into this existing sheet instead of "
                                    "looking one up by title in the folder")
    ap.add_argument("--title", default="Panel Kit Master")
    ap.add_argument("--service-account")
    args = ap.parse_args()

    drive = driveio.get_drive(args.service_account)

    if args.sheet:
        sid = sheetio._SHEET_ID_RE.search(args.sheet)
        sid = sid.group(1) if sid else args.sheet.strip()
    else:
        fid = driveio.folder_id(args.folder)
        sid = driveio.find_in_folder(drive, args.title, fid)
        if sid:
            print(f"  updating existing sheet in place: {args.title}")
        else:
            try:
                sid = driveio.create_sheet_in_folder(drive, args.title, fid)
                print(f"  created: {args.title}")
            except driveio.NeedsHumanCreatedSheet as e:
                print(f"\n{e}\n")
                raise SystemExit(3)

    gc = sheetio.get_client(args.service_account)
    ss = gc.open_by_key(sid)

    for tab, cols in CL.SCHEMA.items():
        if tab == "ingestion_log":
            continue
        rows = []
        if tab in SEEDS:
            p = os.path.join(args.kits_dir, SEEDS[tab])
            if os.path.exists(p):
                with open(p, encoding="utf-8") as fh:
                    rows = json.load(fh)
        elif tab == "panel_params":
            rows = [dict(zip(cols, r)) for r in PANEL_PARAMS]
        elif tab == "makes":
            rows = [dict(zip(cols, r)) for r in MAKES]

        ws = sheetio.recreate_tab(ss, tab,
                                  rows=max(len(rows) + 10, 50),
                                  cols=max(len(cols), 12))
        matrix = [list(cols)]
        for r in rows:
            matrix.append([("" if r.get(c) is None else r.get(c)) for c in cols])
        sheetio.write_matrix(ws, matrix)
        print(f"    {tab:14} {len(rows):4} rows")

    # gspread always leaves a 'Sheet1' behind on a fresh spreadsheet.
    for w in ss.worksheets():
        if w.title not in CL.SCHEMA:
            ss.del_worksheet(w)

    url = f"https://docs.google.com/spreadsheets/d/{sid}"
    print(f"\n  {url}")
    print("  Review the kits here before building any costing sheet. "
          "Rows marked REVIEW in include_when / notes are the ones the "
          "reference sheets genuinely disagree about.")


if __name__ == "__main__":
    main()
