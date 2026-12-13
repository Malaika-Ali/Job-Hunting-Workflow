from .state import JobSearchState, ResumeAnalysis,ResumeSuggestion, ApplicationDetails, EmailContent, SelectedResumeDetails, EmailSchema, JobResumeAnalysis, ResumeProjectItem
from .tools import search_jobs
from .llm import llm
from .resume import select_resume_role
import re
from typing import Literal
from pathlib import Path
from langgraph.types import interrupt
# using Send API for dynamic routing to the nodes in the application method method check condition
from langgraph.types import Send
from utils.gmail import send_gmail_message, send_notification_email

import os

from .resume_pdf import (
    generate_resume_pdf,
    format_resume_as_text
)

def job_search(state: JobSearchState) -> dict:

    results = search_jobs.invoke({
        "job_title": state["job_title"],
        "job_mode": state["job_mode"],
        "city": state["city"],
        "country": state["country"],
        "experience": state["experience"],
        "experience_level": state["experience_level"],
        "skills": state["skills"]
    })

    return {
        "jobsList": results
    }


# ***************************** JOBS VALIDATION

def remove_duplicate_jobs(state: JobSearchState) -> dict:

    jobs = state["jobsList"]

    unique_jobs = []
    seen_urls = set()

    for job in jobs:

        normalized_url = job.job_url.rstrip("/").lower()

        if normalized_url in seen_urls:
            continue

        seen_urls.add(normalized_url)
        unique_jobs.append(job)

    return {
        "final_jobsList": unique_jobs
    }

  
# Select the suitable resume out of the resumes stored in uploaded_resumes folder
def select_resume(state: JobSearchState)-> dict:
    resume_variants = state['resume_variants']
    jobs = state["final_jobsList"]

    for job in jobs:

        # Determine which resume variant is suitable
        selected_role = select_resume_role(job)

        # Retrieve the selected resume
        selected_resume = resume_variants[selected_role]

        job.selected_resume_details=SelectedResumeDetails(
         selected_resume = selected_resume["filename"],
         selected_resume_text= selected_resume["text"],
         selected_resume_path= selected_resume["file_path"]
        )

    return {"final_jobsList": jobs}



resume_analyzer = llm.with_structured_output(
    ResumeAnalysis,
    method="json_schema",
    strict=False
)
def resume_analysis(state: JobSearchState) -> dict:
    jobs = state["final_jobsList"]
    analyses = []
    for job in jobs:
        selected_resume = job.selected_resume_details.selected_resume
        
        resume_text = job.selected_resume_details.selected_resume_text

    # Compare the selected resume with the job
        prompt = f"""
        You are an expert resume analyst.
        Compare the candidate's resume with the job description.

        CANDIDATE RESUME:
        {resume_text}

        JOB DESCRIPTION:
        {job.model_dump()}

        Your tasks:

        1. Identify important job requirements that are not
           demonstrated in the candidate's resume.

        2. Decide whether tailoring the resume would meaningfully
           improve its relevance to this job.

        3. If tailoring is recommended, rewrite the resume using
           the candidate's existing information.

        STRICT RULES:

        - Never invent skills, experience, projects, qualifications, achievements, or responsibilities.

        - Do not convert academic or personal projects into
        professional experience.
        
        - You may reorganize sentences, improve wording, and
        emphasize existing relevant experience.

        - If the original resume is already suitable, set
        should_tailor_resume to false and tailored_resume_content
        to null.

        Return only the requested structured output.
"""
        try:
            analysis = resume_analyzer.invoke(prompt)

            analyses.append(
               JobResumeAnalysis(
               job_url=job.job_url,
               job_title=job.jobTitle,
               analysis=analysis ))
        except Exception as e:
            # print(f"Analysis failed for: {job.jobTitle}")
            # print(f"Error: {e}")
            analyses.append(
              JobResumeAnalysis(
              job_url=job.job_url,
              job_title=job.jobTitle,
              analysis=None,
              error=str(e)))
            continue
        
    return {
        "resume_analyses": analyses
    }

def review_tailored_resumes(state: JobSearchState) -> dict:

    jobs = state["final_jobsList"]

    # Connect each analysis with its corresponding job.
    analyses_by_url = {
        item.job_url: item.analysis
        for item in state["resume_analyses"]
        if item.analysis is not None
    }

    candidates = []

    for job in jobs:

        analysis = analyses_by_url.get(job.job_url)

        if not analysis:
            continue

        if not analysis.should_tailor_resume:
            continue

        if not analysis.tailored_resume_content:
            continue

        candidates.append({
            "job": job,
            "analysis": analysis
        })

    # Nothing requires human review.
    if not candidates:
        return {}

    # Prepare one review request containing all eligible jobs.
    review_payload = []

    for candidate in candidates:

        job = candidate["job"]
        analysis = candidate["analysis"]

        review_payload.append({
            "job_url": job.job_url,
            "job_title": job.jobTitle,
            # "company": job.company,
            # "reason": analysis.tailoring_reason,
            "missing_requirements": analysis.missing_requirements,
            "tailored_resume": (
                analysis.tailored_resume_content.model_dump()
            )
        })

    # Pause and collect all decisions in one interrupt.
    response = interrupt({
        "type": "resume_review",
        "question": "Review the tailored resumes and decide which ones to use.",
        "jobs": review_payload
    })

    decisions = response["decisions"]

    # Generate PDFs only for approved resumes.
    for candidate in candidates:

        job = candidate["job"]
        analysis = candidate["analysis"]

        decision = decisions.get(job.job_url, "no")

        if isinstance(decision, bool):
            approved = decision
        else:
            approved = str(decision).strip().lower() == "yes"

        if not approved:
            print(
                f"Keeping original resume for: {job.jobTitle}"
            )
            continue

        details = job.selected_resume_details

        tailored_content = analysis.tailored_resume_content

        PROJECT_LINKS = {
    "Habitrea AI": {
        "github_url": "https://github.com/Malaika-Ali/productivity-web-app-Nextjs.git",
        "live_demo_url": "https://habitreaai.vercel.app/"
    },
    "E-Commerce Platform": {
        "github_url": "https://github.com/Malaika-Ali/MERN-Stack-Ecommerce-Website.git",
        "live_demo_url": "https://mern-stack-ecommerce-website-frontend-flax.vercel.app/"
    },
    "Industrial Motors Health Dashboard": {
        "github_url": "https://github.com/Malaika-Ali/Dashboard.git",
        "live_demo_url": "https://motorshealthmonitoringdashboard.vercel.app/"
    }
}
        for project in tailored_content.projects:
            links = PROJECT_LINKS.get(project.name)

            if links:
               project.github_url = links["github_url"]
               project.live_demo_url = links["live_demo_url"]

        pdf_path = generate_resume_pdf(
            resume=tailored_content,
            job_url=job.job_url,
            job_title=job.jobTitle,
            company=job.company
        )

        # Replace the existing resume details.
        details.selected_resume = Path(pdf_path).name

        details.selected_resume_text = format_resume_as_text(
            tailored_content
        )

        details.selected_resume_path = pdf_path

        print(
            f"Tailored resume generated for: {job.jobTitle}"
        )

    return {
        "final_jobsList": jobs
    }


def generate_tailored_resumes(state: JobSearchState):

    analyses_by_url = {
        item.job_url: item.analysis
        for item in state["resume_analyses"]
    }

    jobs = state["final_jobsList"]

    for job in jobs:

        details = job.selected_resume_details

        if details.use_tailored_resume:

            analysis = analyses_by_url.get(job.job_url)

            pdf_path = generate_resume_pdf(
                analysis.tailored_resume_content,
                details.selected_resume
            )

            details.tailored_resume_path = pdf_path
            details.application_resume_path = pdf_path

        else:
            details.application_resume_path = details.selected_resume_path

    return {"final_jobsList": jobs}


application_detector = llm.with_structured_output(
    ApplicationDetails,
    method="json_schema",
    strict=False
)

def detect_email_application(description):

    if not description:
        return None

    # Find email addresses in the job description
    emails = re.findall(
        r'[\w.+-]+@[\w-]+\.[\w.-]+',
        description
    )

    if not emails:
        return None

    application_keywords = [
        "apply",
        "application",
        "applications",
        "send your resume",
        "send your cv",
        "email",
        "email your",
        "to apply",
        "submit your"
    ]

    for email in emails:

        email_position = description.lower().find(email.lower())

        # Examine the text surrounding the email address
        context = description[
            max(0, email_position - 150):
            email_position + len(email) + 150
        ].lower()

        if any(keyword in context for keyword in application_keywords):

            return ApplicationDetails(
                application_method="email",
                application_email=email,
                instructions=context.strip(),
                evidence=f"Email address found in job description: {email}"
            )

    return None

def application_method_detection(state: JobSearchState):

    jobs = state["final_jobsList"]

    for job in jobs:
        prompt = f"""
Identify how candidates should apply for this job by sending email to the mentioned email in the job decsription, by filling a google form, through a job board or through the company's website.

JOB TITLE:
{job.jobTitle}

COMPANY METADATA:
{job.company}

JOB DESCRIPTION:
{job.description or "Not provided"}

JOB URL:
{job.job_url}

Possible methods:
- email
- job_board
- company_website
- unknown

Rules:

1. Carefully examine the entire job description,
   especially sections titled "How to apply",
   "Application Process", or "How to Apply".

2. If candidates are explicitly instructed to email
   their CV, resume, Github profile, portfolio or application to an email address and the email address is mentioned in the job description
   classify the method as email.

3. Extract the exact email address and application
   instructions from the description.

4. The company name mentioned inside the job description
   takes priority over company metadata, which might
   contain the job author's or publisher's name.

5. A job aggregator can republish genuine employer
   application instructions. Do not reject an explicit
   employer email instruction merely because the job
   was found on an aggregator website.

6. If multiple methods are explicitly offered, prefer
   direct employer email when available.

7. Do not interpret an email address mentioned only
   as general contact information as an application method.

8. Never invent email addresses, URLs, or instructions.

9. Return unknown only when the application method
   cannot be established from the available evidence.

10. Include the exact text supporting your decision.
"""

        try:
            details = application_detector.invoke(prompt)

            job.application_details = details

            # print(
            #     f"Application method before setting the Application Detaisl state: {details.application_method} and {details.application_email}"
            # )

        except Exception as e:
            # print(f"Detection failed: {e}")

            job.application_details = ApplicationDetails(
                application_method="unknown"
            )

    return {"final_jobsList": jobs}

def check_application_condition(state: JobSearchState) -> Literal['generate_email', 'notify_human']:
    sends=[]
    for job in state['final_jobsList']:
        if(job.application_details.application_method=="email"):
               
                sends.append(
                    Send('generate_email', {"job": job})
                )
        else:
            
            sends.append(
                Send('collect_manual_application_jobs', {"job": job})
            )
    return sends

email_generator = llm.with_structured_output(
    EmailContent,
    method="json_schema",
    strict=False
)

def generate_email(state):
    job=state['job']
    
     # Get the recipient from the detected application details
    recipient = job.application_details.application_email

    if not recipient:
        raise ValueError(
            f"No application email found for {job.jobTitle} inside generate email node"
        )


 # JOB DESCRIPTION:
    # {job.description or "Not provided"}

    prompt = f"""
    Write a professional job application email.

    JOB TITLE:
    {job.jobTitle}

   

    APPLICATION INSTRUCTIONS:
    {job.application_details.instructions or "Not provided"}

    IMPORTANT RULES:

    1. Write a concise, natural and professional email.
    2. Express interest in the position.
    3. Mention that the resume is attached.
    4. Follow any subject-line instructions provided by
       the employer.
    5. Do not invent qualifications, skills, experience,
       achievements, or projects.
    6. Do not invent a GitHub or portfolio URL.
    7. Do not include the recipient's email in the body.
    8. Return only the subject and email body.
    9. Add my name as "Malaika Ali" wherever needed.
    """

    email_content = email_generator.invoke(prompt)
  
    job.email_draft = EmailSchema(
          recipient= recipient,
          subject= email_content.subject,
          body= email_content.body,
          attachment_path= str(job.selected_resume_details.selected_resume_path)
    ) 
    return {
          "email_jobs": [job]
      }

def review_email(state: JobSearchState):

    jobs = state["email_jobs"]

    for job in jobs:

        response = interrupt({
            "type": "email_review",
            "job_title": job.jobTitle,
            "subject": job.email_draft.subject,
            "body": job.email_draft.body,
            "question": "Would you like to edit this email?",
            "options": ["yes", "no"]
        })

        edit_requested = response["edit_requested"]

        if isinstance(edit_requested, str):
            edit_requested = edit_requested.strip().lower() == "yes"

        if edit_requested:

            edit_details = interrupt({
                "type": "email_edit",
                "job_title": job.jobTitle,
                "question": "What changes would you like to make?",
                "current_subject": job.email_draft.subject,
                "current_body": job.email_draft.body
            })

            edit_prompt = f"""
            Revise this job application email according to the user's
            instructions.

            Current subject: {job.email_draft.subject}
            Current body: {job.email_draft.body}

            User's requested changes: {edit_details["instructions"]}

            Preserve factual accuracy. Do not invent qualifications,
            skills, or experience.
            """

            new_email_content = email_generator.invoke(edit_prompt)

            job.email_draft.subject = new_email_content.subject
            job.email_draft.body = new_email_content.body

    return {
        "reviewed_email_jobs": jobs
    }


def get_human_approval(state: JobSearchState):
    jobs = state["reviewed_email_jobs"]

    for job in jobs:
        approval=interrupt({
        "type": "approval",
            "job_title": job.jobTitle,
            "recipient": job.email_draft.recipient,
            "subject": job.email_draft.subject,
            "body": job.email_draft.body,
            "attachment": job.email_draft.attachment_path,
            "question": "Do you approve sending this email?",
            "instruction": "Enter yes or no."
    })
        job.email_draft.approved = (
            approval["approved"].strip().lower() == "yes"
        )
    return {
        "approved_email_jobs": jobs
    }

def send_email(state: JobSearchState):
    jobs = state["approved_email_jobs"]
    sent_jobs = []
    for job in jobs:
        if(job.email_draft.approved==True):
            print("Sending email for job :", job.jobTitle)
            result = send_gmail_message(job.email_draft)
            print("Email sent successfully!")
            print("Gmail Message ID:", result["id"])

            job.email_draft.email_sent=True
            sent_jobs.append(job)
    
    return {
         "sent_email_jobs": sent_jobs
    }
    

def collect_manual_application_jobs(state):
    job=state['job']
# here I am just collecting all the non email jobs from the send API so that I can collectively send them a single email in the next node
    return {"manual_application_jobs": [job]}

def notify_human(state: JobSearchState):
    jobs=state["manual_application_jobs"]
    if not jobs:
        return {}

    body = "The job-hunter agent has searched these jobs which have manual application method:\n\n"

    for index, job in enumerate(jobs, start=1):
        body += f"""
        {index}. {job.jobTitle}
        Company: {job.company}
        Job URL: {job.job_url}
        ----------------------------------
        """

    result = send_notification_email(
        recipient=os.getenv("USER_EMAIL"),
        subject=f"{len(jobs)} Jobs Require Your Attention",
        body=body
    )

    print("Manual application notification sent:", result["id"])

    return {}




    

