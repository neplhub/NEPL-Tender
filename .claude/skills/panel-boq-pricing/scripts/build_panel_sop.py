"""Generate the panel-pricing process SOP as a .docx (uploads to Google Docs cleanly).

This documents the CURRENT, MANUAL process the estimation team follows to reach a
panel price. It is deliberately non-technical: no tooling, no automation, no file
paths. It describes what people do, so the team can confirm it is accurate.

Usage: python build_panel_sop.py "<output .docx path>"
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
    title = d.add_heading("Panel Pricing", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = d.add_paragraph("Standard Operating Procedure (SOP) — Current Process")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in sub.runs:
        r.bold = True
        r.font.size = Pt(14)
        r.font.color.rgb = GREY
    meta = d.add_paragraph("Version 1.0   •   For: Estimation Team   •   Status: For review — please confirm")
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in meta.runs:
        r.font.size = Pt(9)
        r.font.color.rgb = GREY
    spacer()

    # ---------------------------------------------------------------- purpose
    heading("1. Purpose of this document", 1)
    d.add_paragraph(
        "This note sets out, in plain language, the process the estimation team follows "
        "today to arrive at the price of an LT panel — from the moment the client shares "
        "their requirement, to the moment the price is agreed.")
    d.add_paragraph(
        "It is written down for two reasons. First, so that everyone prices a panel the "
        "same way. Second, so that we can all confirm the process is captured correctly "
        "before any part of it is changed or improved.")
    p = d.add_paragraph()
    p.add_run("Please read it as a draft. ").bold = True
    p.add_run(
        "If a step is described wrongly, or a step is missing, say so — that is exactly "
        "what this document is for.")
    d.add_paragraph(
        "The process below ends when the price is agreed with the client. What happens "
        "after that — the formal offer, the order, execution — is out of scope here.")
    spacer()

    # ---------------------------------------------------------------- at a glance
    heading("2. The process at a glance", 1)
    d.add_paragraph("Five steps take us from the client’s requirement to an agreed price:")
    table(
        ["Step", "What happens", "What we have at the end of it"],
        [["1. Understand the requirement",
          "The client shares what they need, in whatever form suits them.",
          "A clear picture of the panel — what comes in, what goes out."],
         ["2. Prepare the costing sheet",
          "We list every item in the panel and quantify it.",
          "A complete, fully quantified item list. No prices yet."],
         ["3. Decide the make",
          "For each item we settle which manufacturer it will be.",
          "A make against every item."],
         ["4. Get the model and the MRP",
          "For each item we find the exact model and its list price.",
          "A model number and an MRP against every item."],
         ["5. Apply the discount and agree it",
          "We apply our make-wise and category-wise discount, and agree the basis with the client.",
          "An agreed price."]],
        widths=[1.7, 2.5, 2.3])
    spacer()

    # ---------------------------------------------------------------- step 1
    heading("3. Step 1 — Understand what the client has asked for", 1)
    d.add_paragraph(
        "The client tells us what they need in whatever form is convenient to them. All of "
        "the following are normal, and we work with any of them:")
    table(
        ["The client sends…", "What it looks like in practice"],
        [["A written requirement",
          "A proper specification or requirement note, setting out what the panel must do."],
         ["An Excel sheet",
          "Their own sheet listing what they want — very often sent to us as a photograph of the sheet rather than the file itself."],
         ["An SLD",
          "A single-line diagram of the panel."],
         ["A hand-drawn sketch",
          "The diagram drawn out on paper and photographed."],
         ["A mix of the above",
          "A drawing plus a few lines of explanation, or a sheet plus a call. This is common."]],
        widths=[1.9, 4.6])
    spacer()
    p = d.add_paragraph()
    p.add_run("Whatever the form, the goal of this step is the same: ").bold = True
    p.add_run(
        "understand the panel well enough to say what comes into it and what goes out of it. "
        "Everything downstream is built on that understanding, so it is worth going back to "
        "the client here rather than guessing.")
    spacer()

    # ---------------------------------------------------------------- step 2
    heading("4. Step 2 — Prepare the costing sheet", 1)
    d.add_paragraph(
        "The team reads the client’s input and builds the costing sheet. This step produces "
        "two things, and both matter equally:")
    bullet("The item list. We finalise the incoming components and the outgoing feeders. This is the backbone of the panel — every other item follows from it.")
    bullet("The quantities. Every item is quantified. Quantity and total quantity are both filled in here, not later.")
    spacer()
    d.add_paragraph("Concretely, four columns of the costing sheet are filled at this stage:")
    table(
        ["Column", "What goes in it"],
        [["Item description", "What the item is, in our standard wording."],
         ["Description", "The detail that pins the item down — rating, poles, breaking capacity, and so on."],
         ["Quantity", "How many, per unit / per feeder."],
         ["Total quantity", "How many in the panel altogether."]],
        widths=[2.0, 4.5])
    spacer()
    p = d.add_paragraph()
    p.add_run("At the end of Step 2 ").bold = True
    p.add_run(
        "we have a complete, fully quantified item list — and no prices at all. Pricing does "
        "not begin until the list is settled.")
    spacer()

    # ---------------------------------------------------------------- step 3
    heading("5. Step 3 — Decide the make for each item", 1)
    d.add_paragraph("Before anything can be priced, every item needs a manufacturer against it. There are two routes:")
    table(
        ["Route", "When it applies"],
        [["The client has specified the make",
          "The client has asked for a particular manufacturer, or has given us an approved make list. We follow it."],
         ["We decide the make",
          "The client has left it open. The team decides, based on the application, on what is standard for that kind of panel, and on experience."]],
        widths=[2.4, 4.1])
    spacer()
    p = d.add_paragraph()
    p.add_run("Good to know: ").bold = True
    p.add_run(
        "the make is filled in for every item before pricing starts. The make decides which "
        "price list we open in the next step, so it cannot be left blank.")
    spacer()

    # ---------------------------------------------------------------- step 4
    heading("6. Step 4 — Get the model and the MRP", 1)
    d.add_paragraph(
        "Now each item needs a price. The first decision, taken item by item, is where that "
        "price is going to come from:")
    table(
        ["Route", "When we use it", "What we get"],
        [["From the price list",
          "The make publishes a price list that covers this item.",
          "The model number and the MRP, read straight from the list."],
         ["From the vendor",
          "There is no price list for that make, or the item is not in the list.",
          "A quotation from the vendor for that item."]],
        widths=[1.6, 2.5, 2.4])
    spacer()
    d.add_paragraph("Where we are pricing from a price list, the sub-steps are:")
    numbered("Open the price list of that make.")
    numbered("Check whether it is the current one, or an old copy.")
    numbered("If it is old — or we do not have one at all — request the latest price list from the vendor before pricing.")
    numbered("Confirm which version of the list we are pricing from.")
    numbered("Find the item in the list, and read off its model number and its MRP.")
    spacer()
    p = d.add_paragraph()
    p.add_run("Good to know: ").bold = True
    p.add_run(
        "manufacturers revise their price lists often, and an old list will quietly give the "
        "wrong number. It is worth recording which price list — and which effective date — a "
        "costing was built on, so the figures can be explained later.")
    spacer()

    # ---------------------------------------------------------------- step 5
    heading("7. Step 5 — Apply the discount and agree it with the client", 1)
    d.add_paragraph(
        "The MRP is a list price, not our price. We hold a discount structure that is "
        "make-wise and product-category-wise — a given manufacturer’s MCCBs carry one "
        "discount, their MCBs another, and so on.")
    d.add_paragraph(
        "Because we already know which product category each item belongs to, the discount "
        "follows from the item itself. Applied to the MRP, it gives the net price.")
    d.add_paragraph(
        "The discount basis is then shared with the client and approved by them. That approval "
        "matters: it means both sides are working from the same numbers, and the price is not "
        "reopened later.")
    spacer()
    p = d.add_paragraph()
    p.add_run("At the end of Step 5 the price is agreed ").bold = True
    p.add_run("— and that is where this process ends.")
    spacer()

    # ---------------------------------------------------------------- confirm
    heading("8. Points to confirm", 1)
    d.add_paragraph(
        "The following are our assumptions rather than things we have seen written down. "
        "Please correct them — once they are answered, this section can be deleted.")
    bullet("If the client’s input is unclear or incomplete, do we always go back to them before starting the costing sheet — or does the team fill the gap from experience and flag it later?")
    bullet("Where we choose the make ourselves, does that choice need anyone’s approval before it is priced?")
    bullet("Is the costing sheet checked by a second person before the price goes to the client?")
    bullet("How is the client’s approval of the discount recorded — by email, or on the costing sheet itself?")
    bullet("If the client changes the requirement after Step 5, do we re-run the whole process, or only the affected items?")
    spacer()

    # ---------------------------------------------------------------- glossary
    heading("9. Glossary", 1)
    table(
        ["Term", "Meaning"],
        [["SLD", "Single-line diagram — a simplified drawing showing how the panel is wired up."],
         ["Incomer", "The supply coming into the panel."],
         ["Outgoing feeder", "A circuit going out of the panel to a load."],
         ["Costing sheet", "The working sheet where the panel is listed out, quantified and priced."],
         ["Make", "The manufacturer of an item."],
         ["Model", "The manufacturer’s exact catalogue reference for that item."],
         ["MRP", "The manufacturer’s published list price, before any discount."],
         ["Discount structure", "Our agreed discount, held make-wise and product-category-wise, and applied to the MRP."]],
        widths=[2.0, 4.5])
    spacer()

    foot = d.add_paragraph("To convert to a Google Doc: upload this .docx to Google Drive, "
                           "right-click → Open with → Google Docs.")
    for r in foot.runs:
        r.italic = True
        r.font.size = Pt(9)
        r.font.color.rgb = GREY

    d.save(path)
    print("Saved", path)


if __name__ == "__main__":
    build(sys.argv[1])
