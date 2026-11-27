from langgraph.graph import StateGraph, START,END
from langgraph.graph.message import add_messages
from typing import TypedDict, Annotated, Optional, Literal
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from dotenv import load_dotenv, find_dotenv
import os
import operator
from langchain_core.tools import tool
from langchain_core.messages import BaseMessage,HumanMessage
# this memory saver stores our state inside the memory/RAM
from langgraph.checkpoint.memory import MemorySaver
from tavily import TavilyClient
from exa_py import Exa
from datetime import datetime, timedelta, timezone

tavily = TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY")
)

load_dotenv()
_=load_dotenv(find_dotenv())
groq_api_key=os.environ["GROQ_API_KEY"]
exa_api_key=os.environ["EXA_API_KEY"]

exa=Exa()

llm=ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=groq_api_key
)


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

# Only search for pages published within the last 30 days
cutoff_date = (
    datetime.now(timezone.utc) - timedelta(days=30)
).strftime("%Y-%m-%d")

@tool
def search_jobs(
    job_title: str,
    job_mode: str,
    city: str,
    country: str,
    experience: int,
    experience_level: str,
    skills: list[str]
):
    """Search the internet for job postings
    matching the candidate's preferences."""

    # query = (
    #     f"{job_title} jobs "
    #     f"{job_mode} "
    #     f"in {job_location} "
    #     f"requiring {experience} years experience "
    #     f"with skills {', '.join(skills)}"
    # )
    query=f"""
       Find distinct, currently available {job_title} job openings.

    Candidate preferences:
    - Location: {city}, {country}
    - Work arrangement: {job_mode}
    - Experience: {experience} years
    - Experience_level: {experience_level} level
    - Skills: {', '.join(skills)}

    Location requirements:
    - For onsite jobs, only return jobs physically located in {city}.
    - For hybrid jobs, only return jobs based in {city}.
    - For remote jobs, only return jobs explicitly accepting applicants
      from {country}.
    - Exclude jobs restricted to applicants residing in other countries.

    Return different job vacancies from different companies.
    Avoid returning multiple country-specific versions of the same vacancy.

    Return actual job postings with their original application URLs,
    not general career pages.
"""


    results = exa.search(
        query,
        type="auto",
        num_results=8,
        start_published_date=cutoff_date,
        contents={"highlights": True},
    )

    jobs = []

    # print("Look at the jobs first \n\n")
    # print(results)
    # print("Now look at the end result\n\n")


    for result in results.results:

        job = JobItem(
            jobTitle=result.title,
            job_url=result.url,
            published_date=result.published_date,
            description=" ".join(result.highlights or []),
            application_status="unverified",
            company=result.author
        )
        # jobs.append({
            
        #     "Title": {result.title},
        #     "URL": {result.url},
        #     "published_date": result.published_date,
        #     "Description": " ".join(result.highlights or []),
        #     "Company": {result.author}
           
        # })
        jobs.append(job)
        # print(jobs)

    return jobs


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

  

# def recent_job_checker(
#     published_date: str,
#     days: int = 20
# ) -> bool:

#     if not published_date:
#         return False

#     try:
#         published = datetime.fromisoformat(
#             published_date.replace("Z", "+00:00")
#         )

#         cutoff = datetime.now(timezone.utc) - timedelta(days=days)

#         return cutoff <= published <= datetime.now(timezone.utc)

#     except (ValueError, TypeError):
#         return False


# job_extractor = llm.with_structured_output(JobResults)


















graph=StateGraph(JobSearchState)
graph.add_node('job_search', job_search)
graph.add_node('remove_duplicate_jobs', remove_duplicate_jobs)
# graph.add_node('recent_job_checker', recent_job_checker)

graph.add_edge(START, 'job_search')
graph.add_edge('job_search', 'remove_duplicate_jobs')
graph.add_edge('remove_duplicate_jobs', END)

workflow=graph.compile()
# print(workflow)



initial_state={
    'job_title': 'Agentic AI Engineer',
    'job_mode': 'onsite',
    'city': 'karachi',
    'country': 'pakistan',
    'experience': 0,
    'experience_level': 'internship',
    # 'skills': ['Python','LangC', 'Nodejs', 'MongoDB', 'Expressjs', 'PostgreSQL', 'AI Integration', 'Authentication']
    'skills': ['Python','LangChain', 'LangGraph', 'n8n']
}

result=workflow.invoke(initial_state)
print(result)