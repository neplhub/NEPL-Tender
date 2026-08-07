"""Generate the team-facing SOP as a .docx (uploads to Google Docs cleanly).
Usage: python build_sop.py "<output .docx path>"
"""
import sys
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

NAVY = RGBColor(0x1F, 0x4E, 0x78)
GREY = RGBColor(0x59, 0x59, 0x59)


def build(path):
    d = Document()

    # base styles
    normal = d.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    def heading(text, level=1):
        h = d.add_heading(text, level=level)
        for run in h.runs:
            run.font.color.rgb = NAVY
        return h

    def bullet(text, level=0):
        p = d.add_paragraph(text, style="List Bullet" if level == 0 else "List Bullet 2")
        return p

    def numbered(text):
        return d.add_paragraph(text, style="List Number")

    def spacer():
        d.add_paragraph()

    def table(headers, rows, widths=None):
        t = d.add_table(rows=1, cols=len(headers))
        t.style = "Light Grid Accent 1"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(headers):
            c = t.rows[0].cells[i]
            c.text = ""
            r = c.paragraphs[0].add_run(h)
            r.bold = True
            r.font.size = Pt(10)
        for row in rows:
            cells = t.add_row().cells
            for i, val in enumerate(row):
                cells[i].text = ""
                run = cells[i].paragraphs[0].add_run(str(val))
                run.font.size = Pt(10)
        if widths:
            for i, w in enumerate(widths):
                for row in t.rows:
                    row.cells[i].width = Inches(w)
        return t

    # ---------------------------------------------------------------- title
    title = d.add_heading("Cable Pricing System", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = d.add_paragraph("Standard Operating Procedure (SOP) & Workflow Guide")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in sub.runs:
        r.bold = True
        r.font.size = Pt(14)
        r.font.color.rgb = GREY
    meta = d.add_paragraph("Version 1.0   •   For: Estimation / Tendering Team   •   Tool: Claude Code")
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in meta.runs:
        r.font.size = Pt(9)
        r.font.color.rgb = GREY
    spacer()

    # ---------------------------------------------------------------- purpose
    heading("1. What this system does", 1)
    d.add_paragraph(
        "This system prices the cable line items in a tender BOQ (Bill of Quantity) "
        "automatically, by looking up manufacturer price lists that we have loaded "
        "into a single Excel “price master”. It replaces the slow, error-prone "
        "manual job of reading each cable, finding its rate in each brand’s PDF, and "
        "typing it into the sheet.")
    d.add_paragraph("Two simple actions cover the whole workflow:")
    table(
        ["You say…", "And the system…"],
        [["“new price uploaded”",
          "Reads a manufacturer price-list PDF and loads its rates into the price master (with version history)."],
         ["“get the cable pricing for this tender”",
          "Fills the BOQ’s cables with Base + Loaded rate + Confidence for every brand we have, and writes a report."]],
        widths=[2.3, 4.2])
    spacer()

    heading("2. Key principles (read once)", 1)
    bullet("Deterministic, not AI-guessed. Every price is an exact lookup from a real price list — traceable to brand, page and effective date. The tool never invents a rate.")
    bullet("One source of truth. All rates live in pricing/cable-price-master.xlsx. We do not price from the PDFs each time.")
    bullet("Versioned. Price lists change often. Each list is stamped with an effective date; newer rates automatically supersede older ones, and old tenders stay reproducible.")
    bullet("Rates are ex-GST. Freight is extra. GST is never added silently.")
    bullet("Non-destructive. Tender pricing writes a new _PRICED copy — your original BOQ is never changed. The master is backed up before every write.")
    spacer()

    # ---------------------------------------------------------------- folders
    heading("3. Folder structure", 1)
    d.add_paragraph("When you receive this folder, this is what each part is for:")
    table(
        ["Folder / File", "Purpose"],
        [["pricing/incoming/", "DROP new price-list PDFs here, then say “new price uploaded”."],
         ["pricing/price-lists/<Brand>/", "Archive of processed PDFs (auto-renamed with brand + date). Do not edit."],
         ["pricing/cable-price-master.xlsx", "The database. 4 sheets: rates, loading_rules, brands, ingestion_log. Viewable, but do not hand-edit."],
         ["pricing/_backups/", "Automatic timestamped backups of the master."],
         ["tenders/incoming/", "DROP a tender BOQ (.xlsx) here, then say “get the cable pricing for this tender”."],
         ["tenders/priced/", "Output: the priced BOQ copy + a pricing report."],
         ["config/make-list.xlsx", "Approved-manufacturer list (KEI, Polycab, KEC, HAVELLS, RR Kabel)."],
         [".claude/skills/", "The two automation skills. Do not modify unless you know what you’re doing."],
         ["CABLE-PRICING-README.md", "Short overview (this SOP is the full version)."]],
        widths=[2.6, 3.9])
    spacer()

    heading("4. Prerequisites (one-time setup)", 1)
    numbered("Install Claude Code (desktop or CLI) and open it in this folder: “NE Electrical”.")
    numbered("Python must be installed with the openpyxl and python-docx packages (already used by the skills).")
    numbered("That’s it — the skills, scripts and price master are already inside the folder.")
    spacer()

    # ---------------------------------------------------------------- WORKFLOW A
    heading("5. Workflow A — Add or update a price list", 1)
    p = d.add_paragraph()
    p.add_run("When to use: ").bold = True
    p.add_run("a manufacturer sends a new or revised price list, or you want to add a new brand (e.g. KEI, KEC, HAVELLS).")
    numbered("Save the manufacturer’s price list PDF into pricing/incoming/.")
    numbered("In Claude Code, type: new price uploaded")
    numbered("Claude reads the PDF, identifies the brand and effective date, and loads the rates + loading rules into the price master.")
    numbered("Claude renames the PDF and moves it into pricing/price-lists/<Brand>/, and reports what it added.")
    numbered("Check the summary: brand, effective date, number of rates added, and any cells it flagged as unclear.")
    spacer()
    p = d.add_paragraph()
    p.add_run("Good to know:").bold = True
    bullet("If you re-drop the same list, the system adds 0 rows (it detects duplicates). That is normal.")
    bullet("To update a rate, the new PDF must have a newer effective date than the one on file.")
    bullet("If the PDF has no clear effective date, Claude will ask you for it.")
    spacer()

    # ---------------------------------------------------------------- WORKFLOW B
    heading("6. Workflow B — Price a tender BOQ", 1)
    p = d.add_paragraph()
    p.add_run("When to use: ").bold = True
    p.add_run("you have a new tender and need the cable rates filled in.")
    numbered("Save the tender BOQ (.xlsx) into tenders/incoming/.")
    numbered("In Claude Code, type: get the cable pricing for this tender")
    numbered("Claude shows a dry-run list of every cable it found (and what it will skip). Review it.")
    numbered("Claude prices it and writes two files into tenders/priced/:")
    bullet("<name>_PRICED.xlsx — your BOQ with rate columns added.", 1)
    bullet("<name>_pricing_report.md — a summary report.", 1)
    numbered("Open the _PRICED file in Excel / Google Sheets and review (especially items marked for review).")
    spacer()
    p = d.add_paragraph()
    p.add_run("Important:").bold = True
    bullet("Your original BOQ in tenders/incoming/ is never modified.")
    bullet("Columns are added only for brands that have a price list loaded. Missing approved brands are listed in the report.")
    spacer()

    # ---------------------------------------------------------------- output
    heading("7. Understanding the output", 1)
    d.add_paragraph("For each brand, three columns are added to the BOQ, plus one shared note column:")
    table(
        ["Column", "Meaning"],
        [["<Brand> Base Rate (Rs./m)", "The list rate per metre, ex-GST (straight from the price list)."],
         ["<Brand> Loaded Rate (Rs./m)", "Base rate + the FRLS/FR-LSH loading the BOQ spec requires."],
         ["<Brand> Confidence", "How sure we are of the figure (see rubric below), or N/A."],
         ["Cable Pricing Note", "The loading applied, or the reason an item is N/A."]],
        widths=[2.6, 3.9])
    spacer()
    d.add_paragraph("Confidence rubric:")
    table(
        ["Score", "Meaning"],
        [["100%", "Exact LT power cable match — rate read directly from the table."],
         ["90%", "Control cable — minor grade / LSHF loading interpretation."],
         ["60%", "HT / MV cable — voltage grade (earthed vs unearthed) interpreted; confirm with vendor."],
         ["N/A", "Not a power/control cable (building wire, FO, earthing wire, termination, tray) or no rate exists. Reason is in the note."]],
        widths=[1.2, 5.3])
    spacer()

    # ---------------------------------------------------------------- cautions
    heading("8. Rules & cautions", 1)
    bullet("Do NOT hand-edit pricing/cable-price-master.xlsx. Always add prices through Workflow A so versioning and backups stay correct.")
    bullet("All rates are ex-GST and exclude freight — add those in your commercial offer.")
    bullet("FRLS-ZH / LSHF are priced as the standard FR low-smoke loading. If a tender genuinely requires full LSZH (zero-halogen), tell Claude — that loading is much higher. Do not assume.")
    bullet("Always sanity-check the 60% (HT/MV) and 90% (control) items before submitting — these involve an interpretation.")
    bullet("Keep one BOQ per pricing run in tenders/incoming/ to avoid confusion.")
    spacer()

    # ---------------------------------------------------------------- FAQ
    heading("9. Troubleshooting & FAQ", 1)
    table(
        ["Question / Issue", "Answer"],
        [["I added a price list but nothing changed.",
          "It was probably identical to one already loaded (0 rows added). To update, the PDF needs a newer effective date."],
         ["A cable shows N/A.",
          "It is either not a power/control cable (e.g. building wire, FO, earthing, termination) or that size isn’t in any loaded list. See the note column."],
         ["A brand has no columns.",
          "Its price list hasn’t been loaded yet. Use Workflow A to add it."],
         ["The file is open / locked error.",
          "Close the workbook in Excel and run again."],
         ["I need a different brand (KEI/KEC/HAVELLS).",
          "Drop its PDF in pricing/incoming/ and say “new price uploaded”, then re-price the tender."]],
        widths=[2.6, 3.9])
    spacer()

    # ---------------------------------------------------------------- status + glossary
    heading("10. What is loaded today", 1)
    bullet("RR Kabel — effective 02 May 2026")
    bullet("Polycab — effective 04 April 2026")
    bullet("Covers: Cu & Al power cables (armoured + unarmoured), Cu control cables, and HT 3-core Al (6.6/11/22/33 kV).")
    bullet("Pending (not yet loaded): KEI, KEC, HAVELLS; HT single-core; Polycab instrumentation / fire-survival / solar / RS-485.")
    spacer()

    heading("11. Glossary", 1)
    table(
        ["Term", "Meaning"],
        [["3C / 3.5C / 1C", "Number of cores (conductors) in the cable."],
         ["Sqmm (mm²)", "Conductor cross-section size."],
         ["Cu / Al", "Copper / Aluminium conductor."],
         ["Ar. / Armoured", "Has steel wire/strip armour for protection."],
         ["LT / HT", "Low Tension (≤1.1kV) / High Tension (e.g. 6.6/11/33kV)."],
         ["FRLS / FR-LSH / LSZH", "Flame-retardant low-smoke sheath types (priced as loadings on the base rate)."],
         ["BOQ", "Bill of Quantity — the tender pricing sheet."],
         ["Loaded rate", "Base rate plus the special-construction loading the spec requires."]],
        widths=[2.0, 4.5])
    spacer()

    # ---------------------------------------------------------------- quick ref
    heading("12. Quick reference card", 1)
    qp = d.add_paragraph()
    qp.add_run("To add / update a price list:  ").bold = True
    qp.add_run("drop PDF in pricing/incoming/  →  say  “new price uploaded”")
    qp2 = d.add_paragraph()
    qp2.add_run("To price a tender:  ").bold = True
    qp2.add_run("drop BOQ in tenders/incoming/  →  say  “get the cable pricing for this tender”")
    spacer()
    foot = d.add_paragraph("Built with Claude Code. To convert to a Google Doc: upload this .docx to Google Drive, "
                           "right-click → Open with → Google Docs.")
    for r in foot.runs:
        r.italic = True
        r.font.size = Pt(9)
        r.font.color.rgb = GREY

    d.save(path)
    print("Saved", path)


if __name__ == "__main__":
    build(sys.argv[1])
