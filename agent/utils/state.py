from typing import TypedDict, Annotated, Optional, Literal
from pydantic import BaseModel, Field

from datetime import datetime, timedelta, timezone

class JobItem(BaseModel):
    # jobTitle: str
    # company: str | None = None
    # required_experience: int | None = None
    # required_skills: list[str] = Field(default_factory=list)
    # job_mode: str | None = None
    # job_location: str | None = None
    # published_date: str | None = None
    # application_status: str = "unverified"
    # job_url: str
    # description: str | None = None
    jobTitle: str
    company: Optional[str] = None

    experience_level: Optional[str] = None
    required_experience: Optional[int] = None

    required_skills: list[str] = Field(default_factory=list)

    job_mode: Optional[str] = None
    job_location: Optional[str] = None
    country: Optional[str] = None

    published_date: Optional[str] = None
    application_deadline: Optional[str] = None

    application_status: Literal[
        "open",
        "closed",
        "expired",
        "unverified"
    ] = "unverified"

    job_url: str
    description: Optional[str] = None

    # Validation information
    is_duplicate: bool = False
    preference_match: bool = False
    rejection_reasons: list[str] = Field(default_factory=list)

class JobResults(BaseModel):
    jobs: list[JobItem]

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