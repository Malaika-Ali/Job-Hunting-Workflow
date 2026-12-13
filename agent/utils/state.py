from typing import TypedDict, Annotated, Optional, Literal
from pydantic import BaseModel, Field
import operator

from datetime import datetime, timedelta, timezone


class ResumeProjectItem(BaseModel):
    name: str
    technologies: list[str] = Field(default_factory=list)
    status: Optional[str] = None
    github_url: Optional[str] = None
    live_demo_url: Optional[str] = None
    links: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)


class ResumeSkillGroup(BaseModel):
    category: str
    skills: list[str] = Field(default_factory=list)


class ResumeExperienceItem(BaseModel):
    organization: str
    dates: Optional[str] = None
    role: str
    location: Optional[str] = None
    bullets: list[str] = Field(default_factory=list)


class ResumeEducationItem(BaseModel):
    institution: str
    dates: Optional[str] = None
    degree: Optional[str] = None
    details: Optional[str] = None

class TailoredResumeContent(BaseModel):
    name: str
    contact_line: Optional[str] = None
    summary: str

    technical_skills: list[ResumeSkillGroup] = Field(default_factory=list)
    experience: list[ResumeExperienceItem] = Field(default_factory=list)
    projects: list[ResumeProjectItem] = Field(default_factory=list)
    education: list[ResumeEducationItem] = Field(default_factory=list)

class ApplicationDetails(BaseModel):
    application_method: Literal["email", "job_board", "company_website","unknown"]= Field(default="unknown", description=("""The primary method candidates are explicitly instructed to use when applying. If they are told to email their CV or resume, return email."""))

    application_email: Optional[str] = Field(default=None, description=("""The exact recipient email address specified for submitting a job application."""))

    application_url: Optional[str] = Field(default=None, description="""The URL candidates are instructed to use to apply.""")

    instructions: Optional[str] = Field(default=None, description="""The application instructions from the job description.""")

    evidence: Optional[str] = Field(default=None, description="""Exact text from the job description supporting the decision.""")

class SelectedResumeDetails(BaseModel):
    selected_resume: Optional[str] =Field(default=None, description="""The resume that has been selected by the user.""")
    selected_resume_text: Optional[str]=Field(default=None, description="""The text extracted from the resume selected for this role""")
    selected_resume_path: Optional[str]=Field(default=None, description="""The path of the selected resume's pdf file fom this folder""")

class EmailSchema(BaseModel):
    recipient: Optional[str] =Field(default=None, description="""The email of the employer to whom we are writing the email to apply for the job as mentioned in the job description""")
    subject: Optional[str] =Field(default=None, description="""The subject of the job application email following the instructions if there are any mentioned in the job description""")
    body: Optional[str] =Field(default=None, description="""The actual content of the job application email.""")
    attachment_path: Optional[str] =Field(default=None, description="""The path of the resume we have to attach with our email""")
    approved: Optional[bool] =Field(default=None, description="""Tracks if the user has approved the generated email or not""")
    email_sent: Optional[bool] =Field(default=None, description="""Tracks if the email has been sent to the user or not""")



class JobItem(BaseModel):
    jobTitle: str
    company: Optional[str] = None

    job_location: Optional[str] = None
    country: Optional[str] = None

    published_date: Optional[str] = None
    application_deadline: Optional[str] = None

    # application_status: Literal[
    #     "open",
    #     "closed",
    #     "expired",
    #     "unverified"
    # ] = "unverified"

    job_url: str
    description: Optional[str] = None
    application_details: ApplicationDetails = Field(
        default_factory=ApplicationDetails
    )

    selected_resume_details: SelectedResumeDetails= Field(
        default_factory=SelectedResumeDetails
    )

    email_draft: EmailSchema=Field(
        default_factory=EmailSchema
    )

class JobResults(BaseModel):
    jobs: list[JobItem]

#*************************** FOR RESUME MATCHING
class ResumeSuggestion(BaseModel):
    requirement: str

    status: Literal[
        "already_demonstrated",
        "partially_demonstrated",
        "not_demonstrated"
    ]

    resume_evidence: Optional[str] = None

    suggestion: str

class ResumeAnalysis(BaseModel):
    missing_requirements: list[str] = Field(
        description="Important job requirements not demonstrated in the resume"
    )

    should_tailor_resume: bool = Field(
        description="Whether meaningful improvements to the resume are possible"
    )

    # tailored_resume_content: Optional[str] = Field(
    #     default=None,
    #     description="Revised resume content, only when tailoring is recommended"
    # )

    tailored_resume_content: Optional[TailoredResumeContent] = None


class JobResumeAnalysis(BaseModel):
    job_url: str
    job_title: str
    analysis: Optional[ResumeAnalysis] = None
    error: Optional[str] = None


class JobSearchState(TypedDict):
    job_title: str
    job_mode: str
    city: str
    country: str
    experience: int
    experience_level: str
    skills: list[str]

    jobsList: list[JobItem]
    final_jobsList: list[JobItem]

    resume_variants: dict[str, dict]

    resume_analyses: list[JobResumeAnalysis]

    manual_application_jobs: Annotated[list[JobItem], operator.add]

    email_jobs: Annotated[list[JobItem], operator.add]
    reviewed_email_jobs: list[JobItem]
    approved_email_jobs: list[JobItem]
    sent_email_jobs: list[JobItem]


class EmailContent(BaseModel):
    subject: str = Field(
        description="A professional and relevant email subject."
    )

    body: str = Field(
        description="The complete,short, clear and concise personalized job application email."
    )








    



