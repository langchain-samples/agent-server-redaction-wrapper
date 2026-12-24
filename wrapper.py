import re

from langchain_core.messages import HumanMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agent import graph as team_graph


def redact_input(state: MessagesState):
    replacements = []
    for message in state["messages"]:
        if not isinstance(message, HumanMessage):
            continue
        if not isinstance(message.content, str) or not message.id:
            raise ValueError("Demo requires text messages with IDs")
        clean = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED]", message.content)
        if clean != message.content:
            replacements.append(message.model_copy(update={"content": clean}))
    return {"messages": replacements}


def make_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState)
    builder.add_node("redact_input", redact_input)
    builder.add_node("team_agent", team_graph)
    builder.add_edge(START, "redact_input")
    builder.add_edge("redact_input", "team_agent")
    return builder.compile()
