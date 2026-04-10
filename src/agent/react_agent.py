import os
import dotenv
from langchain_chroma import Chroma
from langchain.agents import create_agent
from db_helper import create_database_tool
from .schemas import State
from .prompt import AGENT_PROMPT
from langchain_deepseek import ChatDeepSeek
from langchain_core.messages import SystemMessage
dotenv.load_dotenv()

def get_model():
    return ChatDeepSeek(model=os.getenv("LLM_MODEL"), temperature=0.7, max_tokens=2048)

def zotero_agent(state : State, vectorstore : Chroma):

    model = get_model()

    system_msg = AGENT_PROMPT
    zotero_tool = create_database_tool(vectorstore)

    tools = [zotero_tool]
    agent = create_agent(model, tools=tools, system_prompt=SystemMessage(content=system_msg))

    return agent