"""Shared state that flows between the graph nodes."""
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # add_messages appends new messages instead of overwriting the history
    messages: Annotated[list[AnyMessage], add_messages]
    # number of LLM calls made for the current question (reset on each new question)
    llm_calls: int
