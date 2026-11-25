from langgraph.graph import StateGraph, START,END
from langgraph.graph.message import add_messages
from typing import TypedDict, Annotated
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
    jobTitle: str
    company: str | None = None
    required_experience: int | None = None
    required_skills: list[str] = Field(default_factory=list)
    job_mode: str | None = None
    job_location: str | None = None
    job_url: str
    description: str | None = None

class JobResults(BaseModel):
    jobs: list[JobItem]

class JobSearchState(TypedDict):
    job_title: str
    job_mode: str
    job_location: str
    experience: int
    skills: list[str]

    jobsList: list[JobItem]

@tool
def search_jobs(
    job_title: str,
    job_mode: str,
    job_location: str,
    experience: int,
    skills: list[str]
):
    """Search the internet for job postings
    matching the candidate's preferences."""

    query = (
        f"{job_title} jobs "
        f"{job_mode} "
        f"in {job_location} "
        f"requiring {experience} years experience "
        f"with skills {', '.join(skills)}"
    )

    results = exa.search(
        query,
        type="auto",
        num_results=5,
        contents={"highlights": True},
    )

    jobs = []

    print("Look at the jobs first \n\n")
    print(results)
    print("Now look at the end result\n\n")


    for result in results.results:
        jobs.append(
            f"""
            Title: {result.title}
            URL: {result.url}
            Description: {result.highlights}
            Author: {result.author}
            """
        )

    return "\n".join(jobs)


def job_search(state: JobSearchState) -> dict:

    results = search_jobs.invoke({
        "job_title": state["job_title"],
        "job_mode": state["job_mode"],
        "job_location": state["job_location"],
        "experience": state["experience"],
        "skills": state["skills"]
    })

    return {
        "jobsList": results
    }



job_extractor = llm.with_structured_output(JobResults)


graph=StateGraph(JobSearchState)
graph.add_node('job_search', job_search)

graph.add_edge(START, 'job_search')
graph.add_edge('job_search', END)

workflow=graph.compile()
print(workflow)



initial_state={
    'job_title': 'Software Engineer',
    'job_mode': 'onsite',
    'job_location': 'karachi',
    'experience': 1,
    'skills': ['Reactjs', 'Nodejs', 'MongoDB', 'Expressjs', 'PostgreSQL', 'AI Integration']
}

result=workflow.invoke(initial_state)
print(result)