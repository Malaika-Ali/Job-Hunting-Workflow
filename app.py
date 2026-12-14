# import streamlit as st
# import json
# import uuid
# from datetime import datetime

# from langgraph.types import Command

# from agent.agent import workflow, create_initial_state


# # =====================================================
# # PAGE CONFIGURATION
# # =====================================================

# st.set_page_config(
#     page_title="JobHunt AI | Agentic Job Search",
#     page_icon="🚀",
#     layout="wide",
#     initial_sidebar_state="expanded"
# )


# # =====================================================
# # CUSTOM STYLING
# # =====================================================

# st.markdown("""
# <style>

# .stApp {
#     background-color: #0E1117;
# }

# .block-container {
#     padding-top: 2rem;
#     padding-bottom: 3rem;
#     max-width: 1450px;
# }

# [data-testid="stSidebar"] {
#     background-color: #151923;
# }

# .main-title {
#     font-size: 2.3rem;
#     font-weight: 800;
#     letter-spacing: -1px;
# }

# .subtitle {
#     color: #9CA3AF;
#     font-size: 0.95rem;
# }

# .metric-card {
#     background: #191F2B;
#     border: 1px solid #303746;
#     border-radius: 12px;
#     padding: 18px;
# }

# .metric-value {
#     font-size: 1.8rem;
#     font-weight: 700;
# }

# .metric-label {
#     color: #9CA3AF;
#     font-size: 0.85rem;
# }

# .step-card {
#     background: #191F2B;
#     border: 1px solid #303746;
#     padding: 15px;
#     border-radius: 12px;
#     margin-bottom: 10px;
# }

# .status-running {
#     color: #FBBF24;
# }

# .status-completed {
#     color: #34D399;
# }

# .status-pending {
#     color: #9CA3AF;
# }

# div[data-testid="stStatusWidget"] {
#     border-radius: 10px;
# }

# </style>
# """, unsafe_allow_html=True)


# # =====================================================
# # WORKFLOW CONFIGURATION
# # =====================================================

# STEPS = {
#     "job_search": "Job Search",
#     "remove_duplicate_jobs": "Remove Duplicate Jobs",
#     "select_resume": "Resume Selection",
#     "resume_analysis": "Resume Analysis",
#     "review_tailored_resumes": "Tailored Resume Review",
#     "application_method_detection": "Application Method Detection",
#     "generate_email": "Email Generation",
#     "review_email": "Email Review",
#     "get_human_approval": "Human Approval",
#     "send_email": "Send Emails",
#     "collect_manual_application_jobs": "Collect Manual Applications",
#     "notify_human": "Human Notification"
# }


# def make_json_safe(obj):
#     """Convert Pydantic objects and other values to JSON-safe data."""

#     if hasattr(obj, "model_dump"):
#         return make_json_safe(obj.model_dump(mode="json"))

#     if hasattr(obj, "dict"):
#         return make_json_safe(obj.dict())

#     if isinstance(obj, dict):
#         return {
#             str(k): make_json_safe(v)
#             for k, v in obj.items()
#         }

#     if isinstance(obj, (list, tuple)):
#         return [make_json_safe(v) for v in obj]

#     if isinstance(obj, datetime):
#         return obj.isoformat()

#     if hasattr(obj, "value"):
#         return make_json_safe(obj.value)

#     try:
#         json.dumps(obj)
#         return obj
#     except (TypeError, ValueError):
#         return str(obj)


# # =====================================================
# # SESSION STATE
# # =====================================================

# DEFAULTS = {
#     "thread_id": None,
#     "config": None,
#     "node_outputs": {},
#     "completed_steps": [],
#     "current_step": None,
#     "pending_interrupt": None,
#     "final_state": None,
#     "is_running": False,
#     "execution_logs": [],
#     "started": False
# }

# for key, value in DEFAULTS.items():
#     if key not in st.session_state:
#         st.session_state[key] = value


# def reset_execution():

#     for key, value in DEFAULTS.items():
#         st.session_state[key] = value


# # =====================================================
# # GRAPH EXECUTION ENGINE
# # =====================================================

# def execute_workflow(graph_input):

#     config = st.session_state.config

#     st.session_state.is_running = True

#     progress = st.progress(0)
#     status_text = st.empty()

#     try:

#         with st.status(
#             "Executing LangGraph workflow...",
#             expanded=True
#         ) as status:

#             for event in workflow.stream(
#                 graph_input,
#                 config=config,
#                 stream_mode="updates"
#             ):

#                 # An interrupt pauses the graph.
#                 if "__interrupt__" in event:

#                     interrupt_obj = event["__interrupt__"][0]

#                     st.session_state.pending_interrupt = (
#                         make_json_safe(interrupt_obj.value)
#                     )

#                     status.update(
#                         label="Human intervention required",
#                         state="running",
#                         expanded=True
#                     )

#                     break

#                 # Every event normally contains a node name
#                 # and that node's returned state updates.

#                 for node_name, output in event.items():

#                     if node_name not in STEPS:
#                         continue

#                     safe_output = make_json_safe(output)

#                     st.session_state.current_step = node_name

#                     st.session_state.node_outputs[
#                         node_name
#                     ] = safe_output

#                     if node_name not in st.session_state.completed_steps:

#                         st.session_state.completed_steps.append(
#                             node_name
#                         )

#                     st.session_state.execution_logs.append({
#                         "node": node_name,
#                         "time": datetime.now().strftime("%H:%M:%S"),
#                         "output": safe_output
#                     })

#                     completed = len(
#                         st.session_state.completed_steps
#                     )

#                     progress.progress(
#                         min(completed / len(STEPS), 1.0)
#                     )

#                     status_text.markdown(
#                         f"**Executing:** {STEPS[node_name]}"
#                     )

#                     st.write(
#                         f"✅ {STEPS[node_name]} completed"
#                     )

#             else:
#                 # Stream ended normally without an interrupt.
#                 status.update(
#                     label="Workflow execution finished",
#                     state="complete"
#                 )

#         # Retrieve the latest persisted graph state.
#         snapshot = workflow.get_state(config)

#         st.session_state.final_state = make_json_safe(
#             snapshot.values
#         )

#         st.session_state.is_running = False

#     except Exception as e:

#         st.session_state.is_running = False

#         st.error(f"Workflow execution failed: {str(e)}")

#         st.exception(e)

#         return

#     st.rerun()


# # =====================================================
# # HEADER
# # =====================================================

# header_left, header_right = st.columns([3, 1])

# with header_left:

#     st.markdown(
#         '<div class="main-title">🚀 JobHunt AI</div>',
#         unsafe_allow_html=True
#     )

#     st.markdown(
#         '<div class="subtitle">'
#         'An agentic job search and application automation system '
#         'powered by LangGraph.'
#         '</div>',
#         unsafe_allow_html=True
#     )

# with header_right:

#     st.markdown("### 🟢 System Ready")
#     st.caption("LangGraph · Python · Streamlit")


# st.divider()


# # =====================================================
# # SIDEBAR: SEARCH CONFIGURATION
# # =====================================================

# with st.sidebar:

#     st.header("⚙️ Search Configuration")

#     st.caption("Configure your job search agent.")

#     with st.form("job_search_form"):

#         job_title = st.text_input(
#             "Target Job Title",
#             value="Software Engineer"
#         )

#         job_mode = st.selectbox(
#             "Work Mode",
#             ["remote", "onsite", "hybrid"],
#             index=0
#         )

#         city = st.text_input(
#             "City",
#             value="Karachi"
#         )

#         country = st.text_input(
#             "Country",
#             value="Pakistan"
#         )

#         experience = st.number_input(
#             "Years of Experience",
#             min_value=0,
#             max_value=30,
#             value=0
#         )

#         experience_level = st.selectbox(
#             "Experience Level",
#             [
#                 "internship",
#                 "junior",
#                 "entry",
#                 "mid",
#                 "senior"
#             ]
#         )

#         skills_text = st.text_area(
#             "Technical Skills",
#             value=(
#                 "Python, Reactjs, Nodejs, MongoDB, "
#                 "Expressjs, PostgreSQL, AI Integration, "
#                 "Authentication"
#             )
#         )

#         submitted = st.form_submit_button(
#             "🚀 Start Job Search",
#             use_container_width=True
#         )

#     if submitted:

#         reset_execution()

#         skills = [
#             skill.strip()
#             for skill in skills_text.split(",")
#             if skill.strip()
#         ]

#         st.session_state.thread_id = str(uuid.uuid4())

#         st.session_state.config = {
#             "configurable": {
#                 "thread_id": st.session_state.thread_id
#             }
#         }

#         initial_state = create_initial_state(
#             job_title=job_title,
#             job_mode=job_mode,
#             city=city,
#             country=country,
#             experience=experience,
#             experience_level=experience_level,
#             skills=skills
#         )

#         st.session_state.started = True

#         execute_workflow(initial_state)

#     st.divider()

#     st.markdown("### 🧠 Agent Architecture")

#     st.caption("Graph-based orchestration")

#     st.markdown("""
#     - LangGraph StateGraph
#     - Conditional Routing
#     - MemorySaver Checkpointing
#     - Human-in-the-Loop
#     - Structured Outputs
#     """)

#     if st.button(
#         "🔄 Reset Dashboard",
#         use_container_width=True
#     ):
#         reset_execution()
#         st.rerun()


# # =====================================================
# # EXECUTION METRICS
# # =====================================================

# completed_count = len(
#     st.session_state.completed_steps
# )

# total_steps = len(STEPS)

# metric1, metric2, metric3, metric4 = st.columns(4)

# with metric1:
#     st.metric("Workflow Nodes", total_steps)

# with metric2:
#     st.metric("Executed Nodes", completed_count)

# with metric3:
#     st.metric(
#         "Jobs Found",
#         len(
#             st.session_state.final_state.get("jobsList", [])
#         ) if st.session_state.final_state else 0
#     )

# with metric4:
#     st.metric(
#         "Final Jobs",
#         len(
#             st.session_state.final_state.get("final_jobsList", [])
#         ) if st.session_state.final_state else 0
#     )


# st.divider()


# # =====================================================
# # MAIN DASHBOARD TABS
# # =====================================================

# tab1, tab2, tab3, tab4, tab5 = st.tabs([
#     "⚡ Workflow Execution",
#     "💼 Job Results",
#     "📄 Resume Analysis",
#     "📧 Applications",
#     "📊 Execution Logs"
# ])


# # =====================================================
# # TAB 1: WORKFLOW EXECUTION
# # =====================================================

# with tab1:

#     st.subheader("Workflow Execution Pipeline")

#     st.caption(
#         "Monitor the execution of individual LangGraph nodes "
#         "and inspect their outputs."
#     )

#     for node_name, label in STEPS.items():

#         completed = (
#             node_name in st.session_state.completed_steps
#         )

#         current = (
#             node_name == st.session_state.current_step
#             and st.session_state.pending_interrupt is not None
#         )

#         if completed:
#             icon = "✅"
#             status = "Completed"

#         elif current:
#             icon = "🟡"
#             status = "Awaiting interaction"

#         else:
#             icon = "⚪"
#             status = "Pending"

#         with st.expander(
#             f"{icon} {label} — {status}",
#             expanded=(
#                 node_name == st.session_state.current_step
#             )
#         ):

#             output = st.session_state.node_outputs.get(
#                 node_name
#             )

#             if output is not None:

#                 st.markdown("**Node Output**")

#                 st.json(output)

#             else:

#                 st.info(
#                     "This node has not executed yet."
#                 )


# # =====================================================
# # TAB 2: JOB RESULTS
# # =====================================================

# with tab2:

#     st.subheader("Discovered Job Opportunities")

#     state = st.session_state.final_state or {}

#     jobs = state.get("final_jobsList", [])

#     if jobs:

#         search_query = st.text_input(
#             "Search job title or company"
#         )

#         filtered_jobs = [
#             job for job in jobs
#             if (
#                 search_query.lower() in str(
#                     job.get("jobTitle", "")
#                 ).lower()
#                 or search_query.lower() in str(
#                     job.get("company", "")
#                 ).lower()
#             )
#         ]

#         st.caption(f"{len(filtered_jobs)} matching jobs")

#         for index, job in enumerate(filtered_jobs):

#             with st.expander(
#                 f"💼 {job.get('jobTitle', 'Untitled')} | "
#                 f"{job.get('company', 'Unknown company')}"
#             ):

#                 col1, col2 = st.columns(2)

#                 with col1:

#                     st.write(
#                         "**Location:**",
#                         job.get("job_location")
#                     )

#                     st.write(
#                         "**Experience:**",
#                         job.get("required_experience")
#                     )

#                     st.write(
#                         "**Work Mode:**",
#                         job.get("job_mode")
#                     )

#                 with col2:

#                     st.write(
#                         "**Job Status:**",
#                         job.get("application_status")
#                     )

#                     st.write(
#                         "**Published:**",
#                         job.get("published_date")
#                     )

#                     st.write(
#                         "**Deadline:**",
#                         job.get("application_deadline")
#                     )

#                 st.write("**Required Skills**")

#                 st.write(
#                     ", ".join(
#                         job.get("required_skills", [])
#                     )
#                 )

#                 st.write("**Description**")

#                 st.write(job.get("description", "Not available"))

#                 if job.get("job_url"):

#                     st.link_button(
#                         "View Job Posting",
#                         job["job_url"]
#                     )

#     else:

#         st.info("No final jobs available yet.")


# # =====================================================
# # TAB 3: RESUME ANALYSIS
# # =====================================================

# with tab3:

#     st.subheader("Resume Compatibility Analysis")

#     analyses = state.get("resume_analyses", [])

#     if analyses:

#         for index, analysis in enumerate(analyses):

#             with st.expander(
#                 f"Resume Analysis #{index + 1}",
#                 expanded=index == 0
#             ):

#                 st.json(analysis)

#     else:

#         st.info(
#             "Resume analysis will appear here after execution."
#         )

#     tailored = st.session_state.node_outputs.get(
#         "review_tailored_resumes"
#     )

#     if tailored:

#         st.divider()

#         st.subheader("Tailored Resume Suggestions")

#         st.json(tailored)


# # =====================================================
# # TAB 4: APPLICATIONS
# # =====================================================

# with tab4:

#     st.subheader("Application Management")

#     state = st.session_state.final_state or {}

#     email_jobs = state.get("email_jobs", [])
#     reviewed_jobs = state.get("reviewed_email_jobs", [])
#     approved_jobs = state.get("approved_email_jobs", [])
#     manual_jobs = state.get("manual_application_jobs", [])

#     col1, col2, col3 = st.columns(3)

#     col1.metric("Email Jobs", len(email_jobs))
#     col2.metric("Approved Emails", len(approved_jobs))
#     col3.metric("Manual Applications", len(manual_jobs))

#     st.divider()

#     with st.expander("📨 Generated Emails"):

#         st.json(email_jobs)

#     with st.expander("✏️ Reviewed Emails"):

#         st.json(reviewed_jobs)

#     with st.expander("✅ Approved Emails"):

#         st.json(approved_jobs)

#     with st.expander("📝 Manual Applications"):

#         st.json(manual_jobs)


# # =====================================================
# # TAB 5: EXECUTION LOGS
# # =====================================================

# with tab5:

#     st.subheader("Agent Execution Logs")

#     logs = st.session_state.execution_logs

#     if logs:

#         for log in reversed(logs):

#             st.markdown(
#                 f"""
#                 **{log['time']}** — {STEPS.get(log['node'], log['node'])}
#                 """
#             )

#             with st.expander("Inspect node response"):

#                 st.json(log["output"])

#     else:

#         st.info("Execution logs will appear here.")


# # =====================================================
# # HUMAN-IN-THE-LOOP INTERACTION PANEL
# # =====================================================

# interrupt_data = st.session_state.pending_interrupt

# if interrupt_data:

#     st.divider()

#     st.header("🧑‍💻 Human-in-the-Loop")

#     st.warning(
#         "The workflow is paused and requires your input "
#         "before continuing."
#     )

#     interrupt_type = interrupt_data.get("type")

#     st.write("**Interaction Type:**", interrupt_type)

#     # -----------------------------------------------
#     # TAILORED RESUME REVIEW
#     # -----------------------------------------------

#     if interrupt_type == "resume_review":

#         st.subheader("Review Tailored Resumes")

#         decisions = {}

#         with st.form("resume_review_form"):

#             for item in interrupt_data.get("jobs", []):

#                 st.markdown(
#                     f"### {item.get('job_title')}"
#                 )

#                 st.write("Missing Requirements")

#                 for requirement in item.get(
#                     "missing_requirements", []
#                 ):

#                     st.write(f"- {requirement}")

#                 st.json(item.get("tailored_resume", {}))

#                 decision = st.radio(
#                     "Use this tailored resume?",
#                     ["yes", "no"],
#                     key=f"resume_{item['job_url']}"
#                 )

#                 decisions[item["job_url"]] = decision

#                 st.divider()

#             resume_submit = st.form_submit_button(
#                 "Submit Resume Decisions"
#             )

#         if resume_submit:

#             st.session_state.pending_interrupt = None

#             execute_workflow(
#                 Command(
#                     resume={
#                         "decisions": decisions
#                     }
#                 )
#             )

#     # -----------------------------------------------
#     # EMAIL REVIEW
#     # -----------------------------------------------

#     elif interrupt_type == "email_review":

#         st.subheader("Review Generated Email")

#         st.write("**Job:**", interrupt_data.get("job_title"))

#         st.write("**Subject:**", interrupt_data.get("subject"))

#         st.text_area(
#             "Generated Email",
#             value=interrupt_data.get("body", ""),
#             height=250,
#             disabled=True,
#             key="review_email_body"
#         )

#         with st.form("email_review_form"):

#             edit_requested = st.radio(
#                 "Would you like to edit this email?",
#                 ["no", "yes"]
#             )

#             submit = st.form_submit_button(
#                 "Continue"
#             )

#         if submit:

#             st.session_state.pending_interrupt = None

#             execute_workflow(
#                 Command(
#                     resume={
#                         "edit_requested": edit_requested
#                     }
#                 )
#             )

#     # -----------------------------------------------
#     # EMAIL EDIT
#     # -----------------------------------------------

#     elif interrupt_type == "email_edit":

#         st.subheader("Edit Generated Email")

#         st.write("**Job:**", interrupt_data.get("job_title"))

#         st.write("**Current Subject:**", interrupt_data.get("subject"))

#         st.text_area(
#             "Current Email",
#             value=interrupt_data.get("body", ""),
#             disabled=True,
#             key="current_email"
#         )

#         with st.form("email_edit_form"):

#             instructions = st.text_area(
#                 "Describe the changes you want",
#                 placeholder=(
#                     "Make the email more concise and "
#                     "highlight my React experience."
#                 )
#             )

#             submit = st.form_submit_button(
#                 "Submit Editing Instructions"
#             )

#         if submit:

#             st.session_state.pending_interrupt = None

#             execute_workflow(
#                 Command(
#                     resume={
#                         "instructions": instructions
#                     }
#                 )
#             )

#     # -----------------------------------------------
#     # EMAIL APPROVAL
#     # -----------------------------------------------

#     elif interrupt_type == "approval":

#         st.subheader("Approve Application Email")

#         st.write("**Job:**", interrupt_data.get("job_title"))

#         st.write("**Subject:**", interrupt_data.get("subject"))

#         st.text_area(
#             "Final Email",
#             value=interrupt_data.get("body", ""),
#             height=250,
#             disabled=True,
#             key="final_email"
#         )

#         st.warning(
#             "Approving this email allows the workflow "
#             "to proceed to its email-sending node."
#         )

#         col1, col2 = st.columns(2)

#         with col1:

#             if st.button(
#                 "✅ Approve & Continue",
#                 use_container_width=True
#             ):

#                 st.session_state.pending_interrupt = None

#                 execute_workflow(
#                     Command(
#                         resume={"approved": "yes"}
#                     )
#                 )

#         with col2:

#             if st.button(
#                 "❌ Reject Email",
#                 use_container_width=True
#             ):

#                 st.session_state.pending_interrupt = None

#                 execute_workflow(
#                     Command(
#                         resume={"approved": "no"}
#                     )
#                 )


# # =====================================================
# # FINAL STATE INSPECTOR
# # =====================================================

# if st.session_state.final_state:

#     st.divider()

#     with st.expander("🔍 Inspect Complete LangGraph State"):

#         st.json(st.session_state.final_state)

#     if not st.session_state.pending_interrupt:

#         st.success("Workflow has reached a non-interrupted state.")










import streamlit as st
from uuid import uuid4
from langgraph.types import Command

from agent.agent import workflow, create_initial_state


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Job Hunter AI",
    page_icon="💼",
    layout="wide"
)

st.title("💼 Job Hunter AI")
st.caption(
    "Your personal job-search assistant. "
    "Find opportunities, prepare your applications, and review them before sending."
)


# --------------------------------------------------
# WORKFLOW PROGRESS
# --------------------------------------------------

STEP_LABELS = {
    "job_search": "Finding relevant jobs",
    "remove_duplicate_jobs": "Removing duplicate listings",
    "select_resume": "Selecting the most suitable resume",
    "resume_analysis": "Comparing your resume with job requirements",
    "review_tailored_resumes": "Preparing resumes for your review",
    "application_method_detection": "Checking how each employer accepts applications",
    "generate_email": "Writing application emails",
    "review_email": "Reviewing application emails",
    "get_human_approval": "Waiting for your sending approval",
    "send_email": "Sending approved applications",
    "collect_manual_application_jobs": "Collecting jobs requiring manual applications",
    "notify_human": "Sending your job application summary",
}

STEP_ORDER = list(STEP_LABELS.keys())


def initialize_session():
    defaults = {
        "config": None,
        "started": False,
        "finished": False,
        "interrupt_payload": None,
        "completed_nodes": [],
        "current_node": None,
        "error": None,
        "resume_decisions": {},
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


initialize_session()


def get_graph_values():
    if not st.session_state.config:
        return {}

    snapshot = workflow.get_state(st.session_state.config)
    return snapshot.values or {}


def run_workflow(input_value):
    """Run or resume the graph until it finishes or requests human input."""

    progress_area = st.container()

    with progress_area:
        progress = st.progress(0)
        status = st.empty()

        try:
            for event in workflow.stream(
                input_value,
                config=st.session_state.config,
                stream_mode="updates"
            ):

                # LangGraph has paused for human input.
                if "__interrupt__" in event:
                    interrupts = event["__interrupt__"]

                    if interrupts:
                        interrupt_obj = interrupts[0]
                        st.session_state.interrupt_payload = (
                            interrupt_obj.value
                        )

                    st.session_state.current_node = None
                    break

                # A node has completed.
                for node_name in event:

                    if node_name in STEP_LABELS:

                        st.session_state.current_node = node_name

                        if node_name not in st.session_state.completed_nodes:
                            st.session_state.completed_nodes.append(
                                node_name
                            )

                        completed = len(
                            st.session_state.completed_nodes
                        )

                        progress.progress(
                            min(completed / len(STEP_LABELS), 1.0)
                        )

                        status.info(
                            f"Completed: {STEP_LABELS[node_name]}"
                        )

            else:
                # The stream ended without an interrupt.
                st.session_state.finished = True
                st.session_state.interrupt_payload = None
                progress.progress(1.0)
                status.success("Workflow completed!")

        except Exception as e:
            st.session_state.error = str(e)
            st.error(f"Something went wrong: {e}")


# --------------------------------------------------
# JOB SEARCH FORM
# --------------------------------------------------

if not st.session_state.started:

    st.subheader("Let's find your next opportunity")
    st.write("Tell the assistant what kind of jobs you are looking for.")

    with st.form("job_search_form"):

        job_title = st.text_input(
            "Job title",
            value="Software Engineer"
        )

        col1, col2 = st.columns(2)

        with col1:
            job_mode = st.selectbox(
                "Work arrangement",
                ["remote", "onsite", "hybrid"]
            )

            city = st.text_input(
                "City",
                value="Karachi"
            )

            country = st.text_input(
                "Country",
                value="Pakistan"
            )

        with col2:
            experience = st.number_input(
                "Years of experience",
                min_value=0,
                max_value=40,
                value=0
            )

            experience_level = st.selectbox(
                "Experience level",
                [
                    "internship",
                    "entry",
                    "junior",
                    "mid",
                    "senior"
                ]
            )

        skills = st.multiselect(
            "Your skills",
            [
                "Python",
                "JavaScript",
                "Reactjs",
                "Nodejs",
                "Expressjs",
                "MongoDB",
                "PostgreSQL",
                "Flask",
                "Next.js",
                "LangChain",
                "LangGraph",
                "RAG",
                "AI Integration",
                "Authentication",
                "Tailwind CSS"
            ],
            default=[
                "Python",
                "Reactjs",
                "Nodejs",
                "MongoDB"
            ]
        )

        submitted = st.form_submit_button(
            "Find jobs",
            type="primary",
            use_container_width=True
        )

    if submitted:

        if not job_title.strip():
            st.error("Please enter a job title.")

        elif not skills:
            st.error("Please select at least one skill.")

        else:
            initial_state = create_initial_state(
                job_title=job_title,
                job_mode=job_mode,
                city=city,
                country=country,
                experience=int(experience),
                experience_level=experience_level,
                skills=skills
            )

            st.session_state.config = {
                "configurable": {
                    "thread_id": str(uuid4())
                }
            }

            st.session_state.started = True

            run_workflow(initial_state)
            st.rerun()


# --------------------------------------------------
# PROGRESS DISPLAY
# --------------------------------------------------

if st.session_state.started:

    st.divider()
    st.subheader("Your job search progress")

    completed_nodes = st.session_state.completed_nodes
    current_node = st.session_state.current_node

    for node_name, label in STEP_LABELS.items():

        if node_name in completed_nodes:
            icon = "✅"
            description = "Completed"

        elif node_name == current_node:
            icon = "🔵"
            description = "In progress"

        else:
            icon = "⏳"
            description = "Upcoming"

        st.write(f"{icon} **{label}** — {description}")

    if st.session_state.error:
        st.error(st.session_state.error)


# --------------------------------------------------
# HUMAN REVIEW / APPROVAL
# --------------------------------------------------

def handle_interrupt(payload):

    interrupt_type = payload.get("type")

    st.divider()
    st.subheader("Your review is needed")

    # ----------------------------------------------
    # REVIEW TAILORED RESUMES
    # ----------------------------------------------

    if interrupt_type == "resume_review":

        st.write(
            "The assistant has prepared tailored resumes "
            "for some of the jobs. Review each one and decide "
            "whether you want to use it."
        )

        decisions = {}

        with st.form("resume_review_form"):

            for index, job_data in enumerate(payload["jobs"]):

                st.markdown(
                    f"### {index + 1}. {job_data['job_title']}"
                )

                st.write(
                    "Requirements not demonstrated in your original resume:"
                )

                for requirement in job_data["missing_requirements"]:
                    st.write(f"- {requirement}")

                with st.expander("Preview tailored resume"):

                    resume = job_data["tailored_resume"]

                    st.markdown(f"**{resume.get('name', '')}**")
                    st.write(resume.get("summary", ""))

                    st.markdown("**Technical skills**")

                    for group in resume.get("technical_skills", []):
                        st.write(
                            f"**{group.get('category', '')}:** "
                            f"{', '.join(group.get('skills', []))}"
                        )

                    st.markdown("**Experience**")

                    for item in resume.get("experience", []):
                        st.write(
                            f"**{item.get('role', '')} — "
                            f"{item.get('organization', '')}**"
                        )

                        for bullet in item.get("bullets", []):
                            st.write(f"- {bullet}")

                    st.markdown("**Projects**")

                    for project in resume.get("projects", []):
                        st.write(f"**{project.get('name', '')}**")

                        for bullet in project.get("bullets", []):
                            st.write(f"- {bullet}")

                decisions[job_data["job_url"]] = st.checkbox(
                    "Approve this tailored resume",
                    value=False,
                    key=f"resume_{index}"
                )

                st.divider()

            submitted = st.form_submit_button(
                "Submit resume decisions",
                type="primary",
                use_container_width=True
            )

        if submitted:

            response = {
                "decisions": {
                    url: ("yes" if approved else "no")
                    for url, approved in decisions.items()
                }
            }

            st.session_state.resume_decisions.update(
                response["decisions"]
            )

            st.session_state.interrupt_payload = None
            run_workflow(Command(resume=response))
            st.rerun()

    # ----------------------------------------------
    # EMAIL REVIEW
    # ----------------------------------------------

    elif interrupt_type == "email_review":

        st.markdown(f"### {payload.get('job_title', 'Job application')}")

        st.write("**Email subject**")
        st.write(payload.get("subject", ""))

        st.write("**Email message**")
        st.text_area(
            "Generated email",
            value=payload.get("body", ""),
            height=180,
            disabled=True,
            key="preview_email"
        )

        st.write(payload.get("question", "Would you like to edit this email?"))

        choice = st.radio(
            "Choose an action",
            ["Keep as it is", "I want to edit it"],
            horizontal=True,
            key="email_review_choice"
        )

        if st.button("Continue", type="primary"):

            response = {
                "edit_requested": (
                    "yes" if choice == "I want to edit it" else "no"
                )
            }

            st.session_state.interrupt_payload = None
            run_workflow(Command(resume=response))
            st.rerun()

    # ----------------------------------------------
    # EMAIL EDIT INSTRUCTIONS
    # ----------------------------------------------

    elif interrupt_type == "email_edit":

        st.markdown(f"### {payload.get('job_title', 'Job application')}")

        st.write("Tell the assistant what you want changed.")

        instructions = st.text_area(
            "Your editing instructions",
            placeholder=(
                "For example: Make the email shorter and "
                "mention my React experience."
            ),
            height=120
        )

        if st.button("Update email", type="primary"):

            if not instructions.strip():
                st.warning("Please enter your editing instructions.")

            else:
                response = {
                    "instructions": instructions
                }

                st.session_state.interrupt_payload = None
                run_workflow(Command(resume=response))
                st.rerun()

    # ----------------------------------------------
    # FINAL EMAIL APPROVAL
    # ----------------------------------------------

    elif interrupt_type == "approval":

        st.markdown(f"### {payload.get('job_title', 'Job application')}")

        st.write(f"**Recipient:** {payload.get('recipient', '')}")
        st.write(f"**Subject:** {payload.get('subject', '')}")

        st.text_area(
            "Final email",
            value=payload.get("body", ""),
            height=180,
            disabled=True,
            key="final_email_preview"
        )

        st.write(
            f"**Resume attachment:** "
            f"{payload.get('attachment', 'Not available')}"
        )

        st.warning(
            "The email will only be sent if you approve it."
        )

        choice = st.radio(
            "Do you approve sending this email?",
            ["Yes, send it", "No, do not send"],
            horizontal=True,
            key="final_approval_choice"
        )

        if st.button("Confirm decision", type="primary"):

            response = {
                "approved": (
                    "yes" if choice == "Yes, send it" else "no"
                )
            }

            st.session_state.interrupt_payload = None
            run_workflow(Command(resume=response))
            st.rerun()


if st.session_state.interrupt_payload:
    handle_interrupt(st.session_state.interrupt_payload)


# --------------------------------------------------
# JOB-BY-JOB RESULTS
# --------------------------------------------------

def get_value(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)

    return getattr(obj, key, default)


def display_tailored_resume(resume):

    st.write(f"**{get_value(resume, 'name', '')}**")
    st.write(get_value(resume, "summary", ""))

    for group in get_value(resume, "technical_skills", []) or []:
        st.write(
            f"**{get_value(group, 'category', '')}:** "
            f"{', '.join(get_value(group, 'skills', []) or [])}"
        )

    for item in get_value(resume, "experience", []) or []:
        st.write(
            f"**{get_value(item, 'role', '')} — "
            f"{get_value(item, 'organization', '')}**"
        )

        for bullet in get_value(item, "bullets", []) or []:
            st.write(f"- {bullet}")

    for project in get_value(resume, "projects", []) or []:
        st.write(f"**{get_value(project, 'name', '')}**")

        for bullet in get_value(project, "bullets", []) or []:
            st.write(f"- {bullet}")


def display_job_card(job, analysis_item=None):

    title = get_value(job, "jobTitle", "Untitled position")
    company = get_value(job, "company", "Company not specified")
    url = get_value(job, "job_url", "")

    application = get_value(job, "application_details")
    resume_details = get_value(job, "selected_resume_details")
    email = get_value(job, "email_draft")

    method = get_value(
        application,
        "application_method",
        "unknown"
    )

    sent = get_value(email, "email_sent", False)
    approved = get_value(email, "approved", None)

    if sent:
        status = "Email sent"
    elif method == "email" and approved is False:
        status = "Email not approved"
    elif method == "email":
        status = "Email application"
    else:
        status = "Manual application"

    with st.container(border=True):

        st.markdown(f"### {title}")
        st.write(f"**{company}** · {get_value(job, 'job_location', 'Location not specified')}")

        st.caption(status)

        if url:
            st.markdown(f"[View original job posting]({url})")

        with st.expander("Job details"):

            st.write(get_value(job, "description", "No description available."))

            st.write(
                f"**Country:** {get_value(job, 'country', 'Not specified')}"
            )

            st.write(
                f"**Published:** {get_value(job, 'published_date', 'Not specified')}"
            )

            st.write(
                f"**Application deadline:** "
                f"{get_value(job, 'application_deadline', 'Not specified')}"
            )

        # ------------------------------------------
        # RESUME SELECTION
        # ------------------------------------------

        st.markdown("#### Your selected resume")

        selected_resume = get_value(
            resume_details,
            "selected_resume",
            "Not selected"
        )

        st.write(f"📄 {selected_resume}")

        # ------------------------------------------
        # RESUME ANALYSIS
        # ------------------------------------------

        if analysis_item:

            analysis = get_value(analysis_item, "analysis")

            st.markdown("#### Resume analysis")

            error = get_value(analysis_item, "error")

            if error:
                st.warning(f"Resume analysis could not be completed: {error}")

            elif analysis:

                missing = get_value(
                    analysis,
                    "missing_requirements",
                    []
                )

                should_tailor = get_value(
                    analysis,
                    "should_tailor_resume",
                    False
                )

                if should_tailor:
                    st.info(
                        "The assistant identified opportunities "
                        "to improve the resume for this position."
                    )
                else:
                    st.success(
                        "Your existing resume is already suitable. "
                        "No tailoring was recommended."
                    )

                if missing:
                    st.write("**Requirements not demonstrated:**")

                    for requirement in missing:
                        st.write(f"- {requirement}")

                tailored_content = get_value(
                    analysis,
                    "tailored_resume_content"
                )

                if tailored_content:

                    with st.expander("Preview suggested resume"):

                        display_tailored_resume(tailored_content)

                    decision = st.session_state.resume_decisions.get(url)

                    if decision == "yes":
                        st.success("You approved this tailored resume.")

                    elif decision == "no":
                        st.info("You chose to keep your original resume.")

                    else:
                        st.caption(
                            "Resume decision has not yet been recorded "
                            "in this Streamlit session."
                        )

        # ------------------------------------------
        # APPLICATION METHOD
        # ------------------------------------------

        st.markdown("#### How to apply")

        st.write(f"**Application method:** {method.replace('_', ' ').title()}")

        evidence = get_value(application, "evidence")
        instructions = get_value(application, "instructions")
        application_email = get_value(application, "application_email")
        application_url = get_value(application, "application_url")

        if evidence:
            st.write(f"**Evidence:** {evidence}")

        if instructions:
            st.write(f"**Instructions:** {instructions}")

        if application_email:
            st.write(f"**Application email:** {application_email}")

        if application_url:
            st.markdown(f"[Application page]({application_url})")

        # ------------------------------------------
        # EMAIL
        # ------------------------------------------

        if method == "email":

            st.markdown("#### Application email")

            subject = get_value(email, "subject")
            body = get_value(email, "body")

            if subject:
                st.write(f"**Subject:** {subject}")

            if body:
                st.write(body)

            if approved is True and sent:
                st.success("Your email was sent successfully.")

            elif approved is False:
                st.warning("You did not approve this email.")

            elif approved is True:
                st.info("Email approved. Sending status is not yet confirmed.")

            else:
                st.caption("Email is awaiting your review and approval.")

        # ------------------------------------------
        # MANUAL APPLICATION
        # ------------------------------------------

        else:

            st.markdown("#### Your next step")

            st.info(
                "This job requires you to complete the application "
                "yourself. The assistant has included it in your "
                "manual-application notification."
            )

            if application_url:
                st.markdown(f"[Continue to application]({application_url})")


values = get_graph_values()

jobs = values.get("final_jobsList", [])

if not jobs:
    jobs = values.get("jobsList", [])

analyses = values.get("resume_analyses", [])

if jobs:

    st.divider()
    st.subheader(f"Your job opportunities ({len(jobs)})")

    analyses_by_url = {
        get_value(item, "job_url"): item
        for item in analyses
    }

    for job in jobs:

        url = get_value(job, "job_url")
        analysis_item = analyses_by_url.get(url)

        display_job_card(job, analysis_item)


# --------------------------------------------------
# COMPLETION SUMMARY
# --------------------------------------------------

if st.session_state.finished:

    st.divider()
    st.success("Your job-search workflow has finished.")

    sent_jobs = values.get("sent_email_jobs", [])
    manual_jobs = values.get("manual_application_jobs", [])

    col1, col2, col3 = st.columns(3)

    col1.metric("Jobs found", len(jobs))
    col2.metric("Emails sent", len(sent_jobs))
    col3.metric("Manual applications", len(manual_jobs))

    if manual_jobs:
        st.info(
            "Some jobs require manual applications. "
            "Check your email for the application summary."
        )

    if st.button("Start another job search"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]

        st.rerun()
