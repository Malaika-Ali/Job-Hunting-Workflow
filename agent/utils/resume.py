from pypdf import PdfReader
from pathlib import Path

def extract_resume_text(pdf_file):
    reader = PdfReader(pdf_file)

    extracted_text = []

    for page in reader.pages:
        text = page.extract_text()
        # print(text)
        # print("\n\n\n\n")

        if text:
            extracted_text.append(text)

    return "\n".join(extracted_text)

# extract_resume_text("./uploaded_resumes/Malaika_Ali-Full_Stack_Developer.pdf")


def load_resume_variants():
    resume_folder = Path("agent/uploaded_resumes")

    resume_variants = {
        "frontend": "Malaika_Ali-Frontend_Developer.pdf",
        "full_stack": "Malaika_Ali-Full_Stack_Developer.pdf",
        "software_engineer": "Malaika_Ali-Software_Engineer.pdf",
        "website_developer": "Malaika_Ali-Website_Developer.pdf"
    }

    extracted_resumes = {}

    for role, filename in resume_variants.items():

        pdf_path = resume_folder / filename

        extracted_resumes[role] = {
            "filename": filename,
            "text": extract_resume_text(str(pdf_path))
        }

    return extracted_resumes


def select_resume_role(job):

    job_information = (
        job.jobTitle + " " + (job.description or "")
    ).lower()

    frontend_keywords = [
        "frontend", "front-end", "react developer",
        "ui developer", "frontend engineer"
    ]

    full_stack_keywords = [
        "full stack", "full-stack", "fullstack",
        "mern stack"
    ]

    software_engineer_keywords = [
        "software engineer", "software developer",
        "backend", "back-end", "back end",
        "python developer", "node.js developer"
    ]

    website_developer_keywords = [
        "website engineer", "web developer",
        "web engineer", "web-dev",
        "web-developer",
    ]

    scores = {
        "frontend": 0,
        "full_stack": 0,
        "software_engineer": 0,
        "website_developer": 0
    }

    for keyword in frontend_keywords:
        if keyword in job_information:
            scores["frontend"] += 1

    for keyword in full_stack_keywords:
        if keyword in job_information:
            scores["full_stack"] += 1

    for keyword in software_engineer_keywords:
        if keyword in job_information:
            scores["software_engineer"] += 1

    for keyword in website_developer_keywords:
        if keyword in job_information:
            scores["website_developer"] += 1

    return max(scores, key=scores.get)