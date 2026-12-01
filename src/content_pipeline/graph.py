from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from .agents import build_research_agent
from .models import Models
from .nodes.research import make_research_node
from .state import PipelineState


def build_graph(
    *,
    checkpointer: BaseCheckpointSaver,
    models: Models,
    brief: str,
    brand_voice: str,
):
    research_agent = build_research_agent(
        model=models.default,
        fact_checker_model=models.strong,
        brief=brief,
        brand_voice=brand_voice,
    )

    graph = StateGraph(PipelineState)
    graph.add_node("research", make_research_node(research_agent))
    graph.add_edge(START, "research")
    graph.add_edge("research", END)
    return graph.compile(checkpointer=checkpointer)
