from typing import TypedDict, Annotated, Optional, Literal
from pydantic import BaseModel, Field

from datetime import datetime, timedelta, timezone

class ApplicationDetails(BaseModel):
    application_method: Literal[
        "email",
        "job_board",
        "company_website",
        "unknown"
    ]= Field(
        default="unknown",
        description=(
            """The primary method candidates are explicitly 
            instructed to use when applying. If they are 
            told to email their CV or resume, return email."""
        )
    )

    application_email: Optional[str] = Field(
        default=None,
        description=(
            "The exact recipient email address specified "
            "for submitting a job application."
        )
    )
    application_url: Optional[str] = Field(
        default=None,
        description="The URL candidates are instructed to use to apply."
    )
    instructions: Optional[str] = Field(
        default=None,
        description="The application instructions from the job description."
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Exact text from the job description supporting the decision."
    )

class JobItem(BaseModel):
    jobTitle: str
    company: Optional[str] = None

    # experience_level: Optional[str] = None
    # required_experience: Optional[int] = None

    # required_skills: list[str] = Field(default_factory=list)

    # job_mode: Optional[str] = None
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
    # Validation information
    # is_duplicate: bool = False
    # preference_match: bool = False
    # rejection_reasons: list[str] = Field(default_factory=list)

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

    tailoring_reason: str = Field(
        description="Brief explanation of why tailoring is or isn't needed"
    )

    tailored_resume_content: Optional[str] = Field(
        default=None,
        description="Revised resume content, only when tailoring is recommended"
    )


class JobSearchState(TypedDict):
    job_title: str
    job_mode: str
    # job_location: str
    city: str
    country: str
    experience: int
    experience_level: str
    skills: list[str]

    jobsList: list[JobItem]
    final_jobsList: list[JobItem]

    resume_variants: dict[str, dict]
    resume_analyses: list[ResumeAnalysis]


