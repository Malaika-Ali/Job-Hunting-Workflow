from langgraph.graph import StateGraph, START,END
from langgraph.graph.message import add_messages

from langgraph.checkpoint.memory import MemorySaver

from utils.state import JobSearchState
from utils.nodes import job_search,remove_duplicate_jobs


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