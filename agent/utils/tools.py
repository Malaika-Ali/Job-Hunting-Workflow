from dotenv import load_dotenv, find_dotenv
import os
from langchain_core.tools import tool
from exa_py import Exa
from datetime import datetime, timedelta, timezone

from .state import JobItem

load_dotenv()
_=load_dotenv(find_dotenv())
exa_api_key=os.environ["EXA_API_KEY"]

exa=Exa()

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
        num_results=4,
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
            # application_status="unverified",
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