import re
import sys
from functools import cache
from importlib import import_module
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph


@cache
def load_file_module(path: Path):
    spec = spec_from_file_location(f"_redaction_target_{abs(hash(path))}", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load Python graph file: {path}")
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(spec.name, None)
        raise
    return module


def wrap_target(target: str, directory: Path) -> CompiledStateGraph:
    source, export = target.rsplit(":", 1)
    module = (
        load_file_module((directory / source).resolve())
        if source.endswith(".py")
        else import_module(source)
    )
    graph = getattr(module, export, None)
    if not isinstance(graph, CompiledStateGraph):
        raise TypeError(f"{target} must export a compiled Python StateGraph")
    if "messages" not in graph.get_output_schema().model_fields:
        raise ValueError(f"{target} must expose a messages output")
    return wrap_graph(graph)


def redact_input(state: MessagesState):
    if not state.get("messages"):
        raise ValueError("The wrapper requires nonempty messages input")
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


def wrap_graph(team_graph: CompiledStateGraph) -> CompiledStateGraph:
    builder = StateGraph(MessagesState)
    builder.add_node("redact_input", redact_input)
    builder.add_node("team_agent", team_graph)
    builder.add_edge(START, "redact_input")
    builder.add_edge("redact_input", "team_agent")
    builder.add_edge("team_agent", END)
    return builder.compile()
