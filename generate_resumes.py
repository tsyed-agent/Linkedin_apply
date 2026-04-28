#!/usr/bin/env python3
"""
Generate tailored resumes for 3 target jobs:
1. Bayshore HealthCare - Program Coordinator
2. Novocure - Oncology Patient Support Specialist
3. Red Nucleus - Project Coordinator (Medical Communications)
"""

import subprocess, sys, json, os
from pathlib import Path

def install(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "--break-system-packages", "-q"])

try:
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    install("python-docx")
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
except ImportError:
    install("reportlab")
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

OUTPUT_DIR = Path("/sessions/hopeful-practical-darwin/mnt/Linkedin_apply/applications/resume")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DATA_DIR = Path("/sessions/hopeful-practical-darwin/mnt/Linkedin_apply")

RESUMES = [
    {
        "data_file": "resume_data_bayshore.json",
        "filename_base": "Talha_Syed_ProgramCoordinator_BayshoreRx_Resume"
    },
    {
        "data_file": "resume_data_novocure.json",
        "filename_base": "Talha_Syed_OncologyPatientSupport_Novocure_Resume"
    },
    {
        "data_file": "resume_data_rednucleus.json",
        "filename_base": "Talha_Syed_ProjectCoordinator_RedNucleus_Resume"
    }
]

ACCENT = colors.HexColor("#1F4E79")  # Dark navy blue

# ─────────────────────────────────────────────
# PDF GENERATION
# ─────────────────────────────────────────────

def add_horizontal_rule(elements, color=ACCENT, thickness=1.0, space_before=1, space_after=3):
    elements.append(Spacer(1, space_before))
    elements.append(HRFlowable(width="100%", thickness=thickness, color=color, spaceAfter=space_after))

def build_pdf(data, filepath):
    doc = SimpleDocTemplate(
        str(filepath),
        pagesize=letter,
        rightMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        topMargin=0.42 * inch,
        bottomMargin=0.42 * inch
    )

    normal_font = "Helvetica"
    bold_font = "Helvetica-Bold"
    BODY = 9.2
    SMALL = 8.5

    styles = {
        "name": ParagraphStyle("name", fontName=bold_font, fontSize=17, textColor=ACCENT,
                               spaceAfter=1, alignment=TA_CENTER),
        "headline": ParagraphStyle("headline", fontName=normal_font, fontSize=9.5, textColor=colors.HexColor("#444444"),
                                   spaceAfter=2, alignment=TA_CENTER),
        "contact": ParagraphStyle("contact", fontName=normal_font, fontSize=SMALL, textColor=colors.HexColor("#333333"),
                                  spaceAfter=4, alignment=TA_CENTER),
        "section_header": ParagraphStyle("section_header", fontName=bold_font, fontSize=10,
                                          textColor=ACCENT, spaceBefore=4, spaceAfter=1),
        "summary": ParagraphStyle("summary", fontName=normal_font, fontSize=BODY, leading=12,
                                   spaceAfter=2, alignment=TA_JUSTIFY),
        "competency_block": ParagraphStyle("competency_block", fontName=normal_font, fontSize=SMALL,
                                            leading=12, spaceAfter=1),
        "job_title": ParagraphStyle("job_title", fontName=bold_font, fontSize=BODY,
                                     textColor=colors.black, spaceBefore=4, spaceAfter=1),
        "job_meta": ParagraphStyle("job_meta", fontName=normal_font, fontSize=SMALL,
                                    textColor=colors.HexColor("#555555"), spaceAfter=1),
        "bullet": ParagraphStyle("bullet", fontName=normal_font, fontSize=BODY, leading=12,
                                  leftIndent=12, firstLineIndent=-10, spaceAfter=1, alignment=TA_JUSTIFY),
        "edu_title": ParagraphStyle("edu_title", fontName=bold_font, fontSize=BODY, spaceBefore=3, spaceAfter=0),
        "edu_meta": ParagraphStyle("edu_meta", fontName=normal_font, fontSize=SMALL,
                                    textColor=colors.HexColor("#555555"), spaceAfter=0),
        "cert_item": ParagraphStyle("cert_item", fontName=normal_font, fontSize=BODY, leading=11,
                                     leftIndent=12, firstLineIndent=-10, spaceAfter=0),
    }

    elements = []

    # Header
    elements.append(Paragraph(data["name"], styles["name"]))
    if data.get("headline"):
        elements.append(Paragraph(data["headline"], styles["headline"]))
    contact_parts = []
    if data.get("location"): contact_parts.append(data["location"])
    if data.get("phone"):    contact_parts.append(data["phone"])
    if data.get("email"):    contact_parts.append(data["email"])
    elements.append(Paragraph(" | ".join(contact_parts), styles["contact"]))
    add_horizontal_rule(elements)

    # Summary
    elements.append(Paragraph("PROFESSIONAL SUMMARY", styles["section_header"]))
    elements.append(Paragraph(data["summary"], styles["summary"]))
    add_horizontal_rule(elements)

    # Core Competencies - 3 column display
    elements.append(Paragraph("CORE COMPETENCIES", styles["section_header"]))
    comps = data["core_competencies"]
    cols = 3
    rows = (len(comps) + cols - 1) // cols
    comp_lines = []
    for r in range(rows):
        row_items = []
        for c in range(cols):
            idx = r + c * rows
            if idx < len(comps):
                row_items.append(comps[idx])
        comp_lines.append("  •  ".join(row_items))
    for line in comp_lines:
        elements.append(Paragraph(f"•  {line}", styles["competency_block"]))
    add_horizontal_rule(elements)

    # Experience
    elements.append(Paragraph("PROFESSIONAL EXPERIENCE", styles["section_header"]))
    for exp in data["experience"]:
        date_range = f"{exp['start_date']} – {exp['end_date']}"
        elements.append(Paragraph(
            f"{exp['title']}  <font color='#888888'>|</font>  {exp['company']}  <font color='#888888'>|</font>  {exp['location']}  <font color='#888888'>|</font>  {date_range}",
            styles["job_title"]
        ))
        for bullet in exp["bullets"]:
            elements.append(Paragraph(f"•  {bullet}", styles["bullet"]))
    add_horizontal_rule(elements)

    # Education
    elements.append(Paragraph("EDUCATION", styles["section_header"]))
    for edu in data["education"]:
        elements.append(Paragraph(edu["degree"], styles["edu_title"]))
        meta = f"{edu['school']}  |  {edu['location']}  |  {edu['start_date']} – {edu['end_date']}"
        elements.append(Paragraph(meta, styles["edu_meta"]))
        if edu.get("notes"):
            elements.append(Paragraph(edu["notes"], styles["edu_meta"]))
    add_horizontal_rule(elements)

    # Certifications
    elements.append(Paragraph("CERTIFICATIONS", styles["section_header"]))
    for cert in data["certifications"]:
        label = cert["name"]
        if cert.get("issuer"): label += f"  –  {cert['issuer']}"
        elements.append(Paragraph(f"•  {label}", styles["cert_item"]))

    doc.build(elements)
    print(f"  PDF: {filepath}")


# ─────────────────────────────────────────────
# DOCX GENERATION
# ─────────────────────────────────────────────

def set_paragraph_borders(paragraph, bottom=True):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    if bottom:
        bottom_el = OxmlElement('w:bottom')
        bottom_el.set(qn('w:val'), 'single')
        bottom_el.set(qn('w:sz'), '6')
        bottom_el.set(qn('w:space'), '1')
        bottom_el.set(qn('w:color'), '1F4E79')
        pBdr.append(bottom_el)
    pPr.append(pBdr)

def add_run(para, text, bold=False, size_pt=10, color_hex=None, italic=False):
    run = para.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size_pt)
    run.font.name = "Calibri"
    if color_hex:
        r, g, b = int(color_hex[0:2], 16), int(color_hex[2:4], 16), int(color_hex[4:6], 16)
        run.font.color.rgb = RGBColor(r, g, b)
    return run

def build_docx(data, filepath):
    doc = Document()

    # Margins
    for section in doc.sections:
        section.top_margin = Inches(0.42)
        section.bottom_margin = Inches(0.42)
        section.left_margin = Inches(0.5)
        section.right_margin = Inches(0.5)

    def add_para(text="", align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=2):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        return p

    def section_header(title):
        p = add_para(space_before=6, space_after=2)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        add_run(p, title, bold=True, size_pt=11, color_hex="1F4E79")
        set_paragraph_borders(p)
        return p

    # Name
    name_p = add_para(space_before=0, space_after=1)
    name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(name_p, data["name"], bold=True, size_pt=17, color_hex="1F4E79")

    # Headline
    if data.get("headline"):
        hl_p = add_para(space_before=0, space_after=1)
        hl_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_run(hl_p, data["headline"], size_pt=9.5, color_hex="444444")

    # Contact
    contact_parts = []
    if data.get("location"): contact_parts.append(data["location"])
    if data.get("phone"):    contact_parts.append(data["phone"])
    if data.get("email"):    contact_parts.append(data["email"])
    c_p = add_para(space_before=0, space_after=3)
    c_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(c_p, "  |  ".join(contact_parts), size_pt=8.5, color_hex="333333")

    # Summary
    section_header("PROFESSIONAL SUMMARY")
    s_p = add_para(space_before=1, space_after=2)
    s_p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    add_run(s_p, data["summary"], size_pt=9.2)

    # Competencies
    section_header("CORE COMPETENCIES")
    comps = data["core_competencies"]
    cols = 3
    rows = (len(comps) + cols - 1) // cols
    for r in range(rows):
        row_items = []
        for c in range(cols):
            idx = r + c * rows
            if idx < len(comps):
                row_items.append(comps[idx])
        cp = add_para(space_before=0, space_after=1)
        add_run(cp, "•  " + "   •  ".join(row_items), size_pt=8.5)

    # Experience
    section_header("PROFESSIONAL EXPERIENCE")
    for exp in data["experience"]:
        ep = add_para(space_before=3, space_after=1)
        add_run(ep, exp["title"], bold=True, size_pt=9.2)
        add_run(ep, f"  |  {exp['company']}  |  {exp['location']}  |  {exp['start_date']} – {exp['end_date']}",
                size_pt=8.5, color_hex="555555")
        for bullet in exp["bullets"]:
            bp = add_para(space_before=0, space_after=1)
            bp.paragraph_format.left_indent = Pt(14)
            bp.paragraph_format.first_line_indent = Pt(-10)
            bp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_run(bp, "•  " + bullet, size_pt=9.2)

    # Education
    section_header("EDUCATION")
    for edu in data["education"]:
        edp = add_para(space_before=2, space_after=0)
        add_run(edp, edu["degree"], bold=True, size_pt=9.2)
        emp = add_para(space_before=0, space_after=0)
        add_run(emp, f"{edu['school']}  |  {edu['location']}  |  {edu['start_date']} – {edu['end_date']}",
                size_pt=8.5, color_hex="555555")
        if edu.get("notes"):
            enp = add_para(space_before=0, space_after=1)
            add_run(enp, edu["notes"], size_pt=8.5, color_hex="555555")

    # Certifications
    section_header("CERTIFICATIONS")
    for cert in data["certifications"]:
        label = cert["name"]
        if cert.get("issuer"): label += f"  –  {cert['issuer']}"
        certp = add_para(space_before=0, space_after=1)
        certp.paragraph_format.left_indent = Pt(14)
        certp.paragraph_format.first_line_indent = Pt(-10)
        add_run(certp, "•  " + label, size_pt=9.2)

    doc.save(str(filepath))
    print(f"  DOCX: {filepath}")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

for resume in RESUMES:
    data_path = DATA_DIR / resume["data_file"]
    with open(data_path) as f:
        data = json.load(f)

    base = resume["filename_base"]
    pdf_path  = OUTPUT_DIR / f"{base}.pdf"
    docx_path = OUTPUT_DIR / f"{base}.docx"

    print(f"\nGenerating: {base}")
    build_pdf(data, pdf_path)
    build_docx(data, docx_path)

print("\nAll resumes generated successfully!")
