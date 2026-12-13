import re
import hashlib
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape, quoteattr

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
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "agent" / "generated_resumes"

BLUE = colors.HexColor("#2563EB")
DARK = colors.HexColor("#172033")
GREY = colors.HexColor("#64748B")

# Permanent profile links: keep these in Python rather than asking the LLM
# to regenerate them in every tailored resume.
PROFILE_LINKS = {
    "LinkedIn": "https://www.linkedin.com/in/malaika-ali/",
    "GitHub": "https://github.com/Malaika-Ali",
    "Portfolio": "https://malaika-ali-portfolio.vercel.app/",
}

def clean_text(value):
    """
    Normalize common Unicode punctuation before rendering and escape plain
    text for ReportLab's Paragraph XML parser.

    This handles several hyphen variants that can otherwise appear as
    unsupported-glyph boxes when using ReportLab's built-in Helvetica font.
    """
    if value is None:
        return ""

    value = str(value)

    replacements = {
        "\u2010": "-",   # Hyphen
        "\u2011": "-",   # Non-breaking hyphen
        "\u2012": "-",   # Figure dash
        "\u2013": "-",   # En dash
        "\u2014": "-",   # Em dash
        "\u2015": "-",   # Horizontal bar
        "\u2212": "-",   # Minus sign
        "\uff0d": "-",   # Full-width hyphen-minus
        "\u00ad": "",    # Soft hyphen
        "\u25a0": "-",   # Black square, if present in source text
        "\u25aa": "-",   # Small black square
        "\u2022": "-",   # Bullet
        "\u00a0": " ",   # Non-breaking space
        "\u2018": "'",   # Left single quote
        "\u2019": "'",   # Right single quote
        "\u201c": '"',   # Left double quote
        "\u201d": '"',   # Right double quote
        "\u00b7": "|",   # Middle dot
    }

    for old, new in replacements.items():
        value = value.replace(old, new)

    return escape(value)


def clickable_link(label, url):
    """Create safe, clickable HTTP/HTTPS link markup for a ReportLab Paragraph."""
    if not url:
        return clean_text(label)

    url = str(url).strip()
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        # Avoid emitting a broken or unsafe hyperlink.
        return clean_text(label)

    safe_label = escape(str(label))
    safe_url = quoteattr(url)

    return (
        f'<link href={safe_url} color="#2563EB">'
        f"<u>{safe_label}</u></link>"
    )


def _safe_filename_part(value, fallback, max_length=35):
    value = re.sub(r"[^a-zA-Z0-9]+", "_", str(value or ""))
    value = value.strip("_")[:max_length].strip("_")
    return value or fallback


def create_resume_filename(company=None, job_title=None, job_url=None):
    """
    Create a readable filename based on candidate, and role.
    A short URL hash avoids collisions between different job posts.
    """
    # company_name = _safe_filename_part(company, "Company")
    role = _safe_filename_part(job_title, "Position", max_length=30)

    suffix = ""
    if job_url:
        suffix = "_" + hashlib.sha256(
            str(job_url).encode("utf-8")
        ).hexdigest()[:6]

    return f"Malaika_Ali_Resume_{role}.pdf"


def format_resume_as_text(resume):
    """Convert structured resume data into readable plain text."""
    lines = [
        resume.name,
        resume.contact_line or "",
        "",
        "SUMMARY",
        resume.summary or "",
        "",
        "TECHNICAL SKILLS",
    ]

    for group in resume.technical_skills:
        lines.append(
            f"{group.category}: {', '.join(group.skills)}"
        )

    lines.extend(["", "EXPERIENCE"])

    for item in resume.experience:
        lines.extend([
            f"{item.organization} | {item.dates or ''}",
            f"{item.role} | {item.location or ''}",
        ])
        lines.extend([f"- {bullet}" for bullet in item.bullets])
        lines.append("")

    lines.append("PERSONAL PROJECTS")

    for project in resume.projects:
        lines.append(
            f"{project.name} | {', '.join(project.technologies)}"
        )

        github_url = getattr(project, "github_url", None)
        live_demo_url = getattr(project, "live_demo_url", None)

        if github_url:
            lines.append(f"GitHub: {github_url}")
        if live_demo_url:
            lines.append(f"Live Demo: {live_demo_url}")

        # Backward compatibility with the original `links: list[str]` field.
        for url in getattr(project, "links", []) or []:
            lines.append(str(url))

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


def _get_project_links(project):
    """
    Read explicitly typed project URLs when available.
    Also supports the older `links: list[str]` model field.
    """
    links = []

    github_url = getattr(project, "github_url", None)
    live_demo_url = getattr(project, "live_demo_url", None)

    if github_url:
        links.append(("GitHub", github_url))

    if live_demo_url:
        links.append(("Live Demo", live_demo_url))

    # Backward compatibility: old project model used links: list[str].
    # Avoid displaying the same URL twice if it is also in a typed field.
    existing_urls = {url for _, url in links}

    for index, url in enumerate(getattr(project, "links", []) or [], start=1):
        if url and url not in existing_urls:
            links.append((f"Project Link {index}", url))
            existing_urls.add(url)

    return links


def generate_resume_pdf(resume, job_url, job_title, company=None):
    """
    Generate a tailored resume PDF.

    Pass company=job.company from the calling node to include the company
    name in the PDF filename. `company` remains optional for compatibility.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    filename = create_resume_filename(
        company=company,
        job_title=job_title,
        job_url=job_url,
    )
    pdf_path = OUTPUT_DIR / filename

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.40 * inch,
        bottomMargin=0.45 * inch,
        title=f"Tailored Resume - {resume.name}",
        author=resume.name,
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
        spaceAfter=4,
    )

    contact_style = ParagraphStyle(
        "ResumeContact",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        alignment=TA_CENTER,
        textColor=BLUE,
        spaceAfter=12,
    )

    section_style = ParagraphStyle(
        "ResumeSection",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        textColor=BLUE,
    )

    normal_style = ParagraphStyle(
        "ResumeNormal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=10.5,
        textColor=colors.black,
        spaceAfter=2,
    )

    bold_style = ParagraphStyle(
        "ResumeBold",
        parent=normal_style,
        fontName="Helvetica-Bold",
        textColor=DARK,
    )

    italic_style = ParagraphStyle(
        "ResumeItalic",
        parent=normal_style,
        fontName="Helvetica-Oblique",
    )

    date_style = ParagraphStyle(
        "ResumeDate",
        parent=normal_style,
        fontName="Helvetica-Oblique",
        textColor=GREY,
        alignment=TA_RIGHT,
    )

    bullet_style = ParagraphStyle(
        "ResumeBullet",
        parent=normal_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2,
    )

    story = []

    def add_section(title):
        heading = Table(
            [[Paragraph(clean_text(title.upper()), section_style)]],
            colWidths=[doc.width],
        )

        heading.setStyle(
            TableStyle([
                ("LINEBELOW", (0, 0), (-1, -1), 0.8, BLUE),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ])
        )

        story.append(heading)
        story.append(Spacer(1, 5))

    def add_bullets(bullets):
        for bullet in bullets or []:
            # ASCII hyphen avoids missing-glyph boxes from Unicode bullets.
            story.append(
                Paragraph(
                    f"-&nbsp;&nbsp;{clean_text(bullet)}",
                    bullet_style,
                )
            )

    # ------------------------------------------------------------------
    # Header and contact information
    # ------------------------------------------------------------------
    story.append(
        Paragraph(clean_text(resume.name), name_style)
    )

    contact_parts = []

    # The LLM's contact_line may already contain LinkedIn/GitHub/Portfolio
    # labels. Remove those labels here because clickable versions are added
    # separately below. Preserve phone, email and location.
    if resume.contact_line:
        existing_parts = [
            part.strip()
            for part in str(resume.contact_line).split("|")
            if part.strip()
        ]

        profile_labels = {"linkedin", "github", "portfolio"}

        contact_parts.extend(
            clean_text(part)
            for part in existing_parts
            if part.lower() not in profile_labels
        )

    # Add the stable profile links exactly once.
    for label, url in PROFILE_LINKS.items():
        contact_parts.append(clickable_link(label, url))

    if contact_parts:
        story.append(
            Paragraph(" | ".join(contact_parts), contact_style)
        )

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    add_section("Summary")

    story.append(
        Paragraph(
            clean_text(resume.summary),
            normal_style,
        )
    )

    story.append(Spacer(1, 6))

    # ------------------------------------------------------------------
    # Technical skills
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # Experience
    # ------------------------------------------------------------------
    if resume.experience:
        add_section("Experience")

        for item in resume.experience:
            header = Table(
                [[
                    Paragraph(
                        clean_text(item.organization),
                        bold_style,
                    ),
                    Paragraph(
                        clean_text(item.dates),
                        date_style,
                    ),
                ]],
                colWidths=[doc.width * 0.72, doc.width * 0.28],
            )

            header.setStyle(
                TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ])
            )

            story.append(header)

            role_location = item.role or ""
            if item.location:
                role_location += f" | {item.location}"

            story.append(
                Paragraph(
                    clean_text(role_location),
                    italic_style,
                )
            )

            add_bullets(item.bullets)
            story.append(Spacer(1, 4))

    # ------------------------------------------------------------------
    # Personal projects, including optional GitHub and live demo links
    # ------------------------------------------------------------------
    if resume.projects:
        add_section("Personal Projects")

        for project in resume.projects:
            project_links = [
                clickable_link(label, url)
                for label, url in _get_project_links(project)
            ]
            project_link_markup = " | ".join(project_links)

            project_title = Table(
                [[
                    Paragraph(
                        clean_text(project.name),
                        bold_style,
                    ),
                    Paragraph(
                        project_link_markup,
                        date_style,
                    ),
                ]],
                colWidths=[doc.width * 0.65, doc.width * 0.35],
            )

            project_title.setStyle(
                TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ])
            )

            story.append(project_title)

            technologies = " | ".join(project.technologies or [])

            if project.status:
                technologies += f" ({project.status})"

            if technologies:
                story.append(
                    Paragraph(
                        clean_text(technologies),
                        italic_style,
                    )
                )

            add_bullets(project.bullets)
            story.append(Spacer(1, 4))

    # ------------------------------------------------------------------
    # Education
    # ------------------------------------------------------------------
    if resume.education:
        add_section("Education")

        for item in resume.education:
            education_header = Table(
                [[
                    Paragraph(
                        clean_text(item.institution),
                        bold_style,
                    ),
                    Paragraph(
                        clean_text(item.dates),
                        date_style,
                    ),
                ]],
                colWidths=[doc.width * 0.72, doc.width * 0.28],
            )

            education_header.setStyle(
                TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ])
            )

            story.append(education_header)

            if item.degree:
                story.append(
                    Paragraph(
                        clean_text(item.degree),
                        italic_style,
                    )
                )

            if item.details:
                story.append(
                    Paragraph(
                        clean_text(item.details),
                        normal_style,
                    )
                )

    doc.build(story)

    return str(pdf_path.resolve())
