from langgraph.graph import StateGraph, START,END
from langgraph.graph.message import add_messages

from langgraph.checkpoint.memory import MemorySaver

from utils.state import JobSearchState
from utils.nodes import job_search,remove_duplicate_jobs, resume_analysis, application_method_detection, select_resume,check_application_condition, generate_email, notify_human
from utils.resume import load_resume_variants


graph=StateGraph(JobSearchState)
graph.add_node('job_search', job_search)
graph.add_node('remove_duplicate_jobs', remove_duplicate_jobs)
# graph.add_node('recent_job_checker', recent_job_checker)
graph.add_node('select_resume', select_resume)
graph.add_node('resume_analysis', resume_analysis)
graph.add_node('application_method_detection', application_method_detection)
graph.add_node('generate_email', generate_email)
# graph.add_node('get_human_approval', get_human_approval)
graph.add_node('notify_human', notify_human)

graph.add_edge(START, 'job_search')
graph.add_edge('job_search', 'remove_duplicate_jobs')
graph.add_edge('remove_duplicate_jobs', 'select_resume')
graph.add_edge('select_resume', 'resume_analysis')
graph.add_edge('resume_analysis', 'application_method_detection')
graph.add_edge('application_method_detection', END)
graph.add_conditional_edges('application_method_detection', check_application_condition)
graph.add_edge('generate_email', END)
# graph.add_edge('generate_email', 'get_human_approval')
# graph.add_edge('get_human_approval', END)
graph.add_edge('notify_human', END)

workflow=graph.compile()
# print(workflow)

resume_variants = load_resume_variants()

initial_state={
    'job_title': 'Software Engineer',
    'job_mode': 'onsite',
    'city': 'karachi',
    'country': 'pakistan',
    'experience': 0,
    'experience_level': 'internship',
    'skills': ['Python','Reactjs', 'Nodejs', 'MongoDB', 'Expressjs', 'PostgreSQL', 'AI Integration', 'Authentication'],
    "resume_variants": resume_variants,
    # 'skills': ['Python','LangChain', 'LangGraph', 'n8n'],
    
  
}

result=workflow.invoke(initial_state)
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

count=0
for j in result['final_jobsList']:
    print("*******job no*******", count)
    print(j)
    count+=1
    print("\n\n\n")