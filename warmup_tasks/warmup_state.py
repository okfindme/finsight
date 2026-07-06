from typing import Annotated , TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

class SimpleState(TypedDict):
    messages : Annotated[list[BaseMessage], add_messages] # it like a history of chat and add_messages is a reducer which appends new message 
    task : str # it would be like task name
    done : bool # will contain true or flase like work is done or not 