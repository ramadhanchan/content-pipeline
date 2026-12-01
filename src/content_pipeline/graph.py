from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from .nodes.intake import intake
from .state import PipelineState


def build_graph(*, checkpointer: BaseCheckpointSaver):
    graph = StateGraph(PipelineState)
    graph.add_node("intake", intake)
    graph.add_edge(START, "intake")
    graph.add_edge("intake", END)
    return graph.compile(checkpointer=checkpointer)
