from langgraph.graph import StateGraph, START,END
from langgraph.graph.message import add_messages

from langgraph.checkpoint.memory import MemorySaver

from .utils.state import JobSearchState
from .utils.nodes import job_search,remove_duplicate_jobs, resume_analysis, application_method_detection, select_resume,check_application_condition, generate_email, review_email, notify_human, get_human_approval, send_email, collect_manual_application_jobs, review_tailored_resumes
from .utils.resume import load_resume_variants

# this memory saver stores our state inside the memory/RAM
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command
import json


# add a checkpoint for the state memory
checkpoint=MemorySaver()

graph=StateGraph(JobSearchState)
graph.add_node('job_search', job_search)
graph.add_node('remove_duplicate_jobs', remove_duplicate_jobs)
graph.add_node('select_resume', select_resume)
graph.add_node('resume_analysis', resume_analysis)
graph.add_node('application_method_detection', application_method_detection)
graph.add_node('generate_email', generate_email)
graph.add_node('review_email', review_email)
graph.add_node('collect_manual_application_jobs', collect_manual_application_jobs)
graph.add_node('notify_human', notify_human)
graph.add_node('get_human_approval', get_human_approval)
graph.add_node('send_email', send_email)
graph.add_node("review_tailored_resumes", review_tailored_resumes
)



graph.add_edge(START, 'job_search')
graph.add_edge('job_search', 'remove_duplicate_jobs')
graph.add_edge('remove_duplicate_jobs', 'select_resume')
graph.add_edge('select_resume', 'resume_analysis')
graph.add_edge('resume_analysis', 'review_tailored_resumes')
graph.add_edge('review_tailored_resumes', 'application_method_detection')
graph.add_conditional_edges('application_method_detection', check_application_condition)
graph.add_edge('generate_email', 'review_email')
graph.add_edge('review_email', 'get_human_approval')
graph.add_edge('get_human_approval', 'send_email')
graph.add_edge('send_email', END)
graph.add_edge('collect_manual_application_jobs', 'notify_human')
graph.add_edge('notify_human', END)

workflow=graph.compile(checkpointer=checkpoint)
# print(workflow)

resume_variants = load_resume_variants()

# initial_state={
#     'job_title': 'Software Engineer',
#     'job_mode': 'onsite',
#     'city': 'karachi',
#     'country': 'pakistan',
#     'experience': 0,
#     'experience_level': 'internship',
#     'skills': ['Python','Reactjs', 'Nodejs', 'MongoDB', 'Expressjs', 'PostgreSQL', 'AI Integration', 'Authentication'],
#     "resume_variants": resume_variants,
#     # 'skills': ['Python','LangChain', 'LangGraph', 'n8n'],
#     "email_jobs": [],
#     "reviewed_email_jobs": []
  
# }
# config={"configurable": {"thread_id": "#0001"}}
# result=workflow.invoke(initial_state, config=config)


def create_initial_state(
    job_title,
    job_mode,
    city,
    country,
    experience,
    experience_level,
    skills
):
    return {
        "job_title": job_title,
        "job_mode": job_mode,
        "city": city,
        "country": country,
        "experience": experience,
        "experience_level": experience_level,
        "skills": skills,
        "resume_variants": load_resume_variants(),
        "email_jobs": [],
        "reviewed_email_jobs": []
    }

# Keep command-line execution separate from importing the workflow.
if __name__ == "__main__":

    initial_state = create_initial_state(
        job_title="Software Engineer",
        job_mode="onsite",
        city="karachi",
        country="pakistan",
        experience=0,
        experience_level="internship",
        skills=[
            "Python", "Reactjs", "Nodejs", "MongoDB",
            "Expressjs", "PostgreSQL",
            "AI Integration", "Authentication"
        ]
    )

    config = {"configurable": {"thread_id": "#0001"}}

    result = workflow.invoke(initial_state, config=config)

    print(result)



# while "__interrupt__" in result:

#     interrupt_data = result["__interrupt__"][0].value
#     interrupt_type = interrupt_data["type"]

#     if interrupt_type == "resume_review":

#         decisions = {}

#         for item in interrupt_data["jobs"]:

#             print("\n" + "=" * 60)
#             print("JOB:", item["job_title"])

#             print("\nMISSING REQUIREMENTS:")
#             for requirement in item["missing_requirements"]:
#                 print("-", requirement)

#             print("\nTAILORED RESUME:")
#             print(json.dumps(item["tailored_resume"], indent=2))

#             answer = input(
#                 "\nUse this tailored resume? (yes/no): "
#             ).strip().lower()

#             decisions[item["job_url"]] = answer

#         resume_value = {"decisions": decisions}

#     elif interrupt_type == "email_review":

#         print("\n========== EMAIL REVIEW ==========")
#         print("Job:", interrupt_data["job_title"])
#         print("Subject:", interrupt_data.get("subject", ""))
#         print("Body:", interrupt_data.get("body", ""))

#         user_input = input(
#             "\nWould you like to edit this email? (yes/no): "
#         ).strip().lower()

#         resume_value = {"edit_requested": user_input}

#     elif interrupt_type == "email_edit":

#         print("\n========== EMAIL EDIT ==========")
#         print("Job:", interrupt_data["job_title"])
#         print("Current subject:", interrupt_data.get("subject", ""))
#         print("Current body:", interrupt_data.get("body", ""))

#         user_input = input(
#             "\nWhat changes would you like to make? "
#         ).strip()

#         resume_value = {"instructions": user_input}

#     elif interrupt_type == "approval":

#         print("\n========== EMAIL APPROVAL ==========")
#         print("Job:", interrupt_data["job_title"])
#         print("Subject:", interrupt_data.get("subject", ""))
#         print("Body:", interrupt_data.get("body", ""))

#         user_input = input(
#             "\nApprove this email? (yes/no): "
#         ).strip().lower()

#         resume_value = {"approved": user_input}

#     else:
#         raise ValueError(f"Unknown interrupt type: {interrupt_type}")

#     result = workflow.invoke(
#         Command(resume=resume_value),
#         config=config
#     )

# final_result = result







# count=1
# jobs=result['final_jobsList']
# for j in jobs:
#     print("Reading Job #",count)
#     print(j)
#     count+=1
#     print("\n\n")


# print(result['final_jobsList'])


# Now printing the resume analyses results
# print("Now printing the resume analyses results")
# analyses=result['resume_analyses']
# count2=1
# for a in analyses:
#     print("the analyses for job #", count2)
#     print(a)
#     count2+=1
#     print("\n\n")

# count=1
# for j in result['email_jobs']:
#     print("*******job no*******", count)
#     print(j)
#     count+=1
#     print("\n\n\n")

# print("******* REVIEWED EMAIL JOBS")
# count=1
# for j in result['reviewed_email_jobs']:
#     print("*******job no*******", count)
#     print(j)
#     count+=1
#     print("\n\n\n")


# print("******* APPROVED EMAIL JOBS")
# count=1
# for j in result['approved_email_jobs']:
#     print("*******job no*******", count)
#     print(j)
#     count+=1
#     print("\n\n\n")

# print("******* MANUAL EMAIL JOBS")
# count=1
# for j in result['manual_application_jobs']:
#     print("*******job no*******", count)
#     print(j)
#     count+=1
#     print("\n\n\n")


# print("******* JOBS RESUME ANALYSES")
# count=1
# for j in result['resume_analyses']:
#     print("*******job no*******", count)
#     print(j)
#     count+=1
#     print("\n\n\n")
