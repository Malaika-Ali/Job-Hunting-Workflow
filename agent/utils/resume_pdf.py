import re
import html
import hashlib

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = PROJECT_ROOT / "agent" / "generated_resumes"

BLUE = colors.HexColor("#2563EB")
DARK = colors.HexColor("#172033")
GREY = colors.HexColor("#64748B")


# def clean_text(value):
#     """Escape text before putting it inside a ReportLab Paragraph."""
#     return html.escape(str(value or ""))


def clean_text(value):
    if not value:
        return ""

    replacements = {
        "\u2013": "-",   # en dash
        "\u2014": "-",   # em dash
        "\u2212": "-",   # minus sign
        "\u2022": "-",   # bullet
        "\u2018": "'",   # left single quote
        "\u2019": "'",   # right single quote
        "\u201c": '"',   # left double quote
        "\u201d": '"',   # right double quote
    }

    for old, new in replacements.items():
        value = value.replace(old, new)

    return value

def format_resume_as_text(resume):
    """Convert structured resume data into readable plain text."""

    lines = [
        resume.name,
        resume.contact_line or "",
        "",
        "SUMMARY",
        resume.summary,
        "",
        "TECHNICAL SKILLS"
    ]

    for group in resume.technical_skills:
        lines.append(
            f"{group.category}: {', '.join(group.skills)}"
        )

    lines.extend(["", "EXPERIENCE"])

    for item in resume.experience:
        lines.extend([
            f"{item.organization} | {item.dates or ''}",
            f"{item.role} | {item.location or ''}"
        ])

        lines.extend([f"- {bullet}" for bullet in item.bullets])
        lines.append("")

    lines.append("PERSONAL PROJECTS")

    for project in resume.projects:
        lines.append(
            f"{project.name} | {', '.join(project.technologies)}"
        )

        lines.extend([f"- {bullet}" for bullet in project.bullets])
        lines.append("")

    lines.append("EDUCATION")

    for item in resume.education:
        lines.append(
            f"{item.institution} | {item.dates or ''}"
        )

        lines.append(item.degree or "")

        if item.details:
            lines.append(item.details)

    return "\n".join(lines)


def generate_resume_pdf(resume, job_url, job_title):

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Stable filename: regenerating the same job overwrites its PDF
    # instead of creating multiple copies.
    job_hash = hashlib.sha256(
        job_url.encode("utf-8")
    ).hexdigest()[:12]

    safe_title = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        job_title
    ).strip("_")[:40]

    filename = f"Tailored_{safe_title}_{job_hash}.pdf"

    pdf_path = OUTPUT_DIR / filename

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.40 * inch,
        bottomMargin=0.45 * inch,
        title=f"Tailored Resume - {resume.name}",
        author=resume.name
    )

    styles = getSampleStyleSheet()

    name_style = ParagraphStyle(
        "ResumeName",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=22,
        alignment=TA_CENTER,
        textColor=DARK,
        spaceAfter=4
    )

    contact_style = ParagraphStyle(
        "ResumeContact",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        alignment=TA_CENTER,
        textColor=BLUE,
        spaceAfter=12
    )

    section_style = ParagraphStyle(
        "ResumeSection",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        textColor=BLUE
    )

    normal_style = ParagraphStyle(
        "ResumeNormal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=10.5,
        textColor=colors.black,
        spaceAfter=2
    )

    bold_style = ParagraphStyle(
        "ResumeBold",
        parent=normal_style,
        fontName="Helvetica-Bold",
        textColor=DARK
    )

    italic_style = ParagraphStyle(
        "ResumeItalic",
        parent=normal_style,
        fontName="Helvetica-Oblique"
    )

    date_style = ParagraphStyle(
        "ResumeDate",
        parent=normal_style,
        fontName="Helvetica-Oblique",
        textColor=GREY,
        alignment=TA_RIGHT
    )

    bullet_style = ParagraphStyle(
        "ResumeBullet",
        parent=normal_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2
    )

    story = []

    def add_section(title):
        heading = Table(
            [[Paragraph(clean_text(title.upper()), section_style)]],
            colWidths=[doc.width]
        )

        heading.setStyle(
            TableStyle([
                ("LINEBELOW", (0, 0), (-1, -1), 0.8, BLUE),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0)
            ])
        )

        story.append(heading)
        story.append(Spacer(1, 5))

    def add_bullets(bullets):
        for bullet in bullets:
            story.append(
                Paragraph(
                    f"&bull;&nbsp;&nbsp;{clean_text(bullet)}",
                    bullet_style
                )
            )

    # Header
    story.append(
        Paragraph(clean_text(resume.name), name_style)
    )

    if resume.contact_line:
        story.append(
            Paragraph(
                clean_text(resume.contact_line),
                contact_style
            )
        )

    # Summary
    add_section("Summary")

    story.append(
        Paragraph(
            clean_text(resume.summary),
            normal_style
        )
    )

    story.append(Spacer(1, 6))

    # Technical skills
    add_section("Technical Skills")

    for group in resume.technical_skills:

        skill_text = (
            f"<b>{clean_text(group.category)}:</b> "
            f"{clean_text(', '.join(group.skills))}"
        )

        story.append(
            Paragraph(skill_text, normal_style)
        )

    story.append(Spacer(1, 6))

    # Experience
    if resume.experience:

        add_section("Experience")

        for item in resume.experience:

            header = Table(
                [[
                    Paragraph(
                        clean_text(item.organization),
                        bold_style
                    ),
                    Paragraph(
                        clean_text(item.dates),
                        date_style
                    )
                ]],
                colWidths=[doc.width * 0.72, doc.width * 0.28]
            )

            header.setStyle(
                TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1)
                ])
            )

            story.append(header)

            role_location = item.role

            if item.location:
                role_location += f" | {item.location}"

            story.append(
                Paragraph(
                    clean_text(role_location),
                    italic_style
                )
            )

            add_bullets(item.bullets)
            story.append(Spacer(1, 4))

    # Projects
    if resume.projects:

        add_section("Personal Projects")

        for project in resume.projects:

            project_title = Table(
                [[
                    Paragraph(
                        clean_text(project.name),
                        bold_style
                    ),
                    Paragraph(
                        clean_text(" | ".join(project.links)),
                        date_style
                    )
                ]],
                colWidths=[doc.width * 0.72, doc.width * 0.28]
            )

            project_title.setStyle(
                TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1)
                ])
            )

            story.append(project_title)

            technologies = " · ".join(project.technologies)

            if project.status:
                technologies += f" ({project.status})"

            if technologies:
                story.append(
                    Paragraph(
                        clean_text(technologies),
                        italic_style
                    )
                )

            add_bullets(project.bullets)
            story.append(Spacer(1, 4))

    # Education
    if resume.education:

        add_section("Education")

        for item in resume.education:

            education_header = Table(
                [[
                    Paragraph(
                        clean_text(item.institution),
                        bold_style
                    ),
                    Paragraph(
                        clean_text(item.dates),
                        date_style
                    )
                ]],
                colWidths=[doc.width * 0.72, doc.width * 0.28]
            )

            education_header.setStyle(
                TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1)
                ])
            )

            story.append(education_header)

            if item.degree:
                story.append(
                    Paragraph(
                        clean_text(item.degree),
                        italic_style
                    )
                )

            if item.details:
                story.append(
                    Paragraph(
                        clean_text(item.details),
                        normal_style
                    )
                )

    doc.build(story)

    return str(pdf_path.resolve())
