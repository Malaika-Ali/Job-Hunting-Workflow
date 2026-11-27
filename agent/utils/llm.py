from langchain_groq import ChatGroq
from dotenv import load_dotenv, find_dotenv
import os

load_dotenv()
_=load_dotenv(find_dotenv())
groq_api_key=os.environ["GROQ_API_KEY"]

exa=Exa()

llm=ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=groq_api_key
)