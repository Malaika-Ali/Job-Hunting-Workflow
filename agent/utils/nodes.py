from .state import JobSearchState
from .tools import search_jobs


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