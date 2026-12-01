from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from .agents import build_research_agent
from .models import Models
from .nodes.checks import checks_node
from .nodes.cover import make_cover_node
from .nodes.gate import gate_outline, route_after_outline_gate
from .nodes.hooks import make_hooks_node
from .nodes.outline import make_outline_node
from .nodes.research import make_research_node
from .nodes.script import make_script_node
from .nodes.seo import make_seo_node
from .state import PipelineState


def build_graph(
    *,
    checkpointer: BaseCheckpointSaver,
    models: Models,
    brief: str,
    brand_voice: str,
):
    research_agent = build_research_agent(
        model=models.research,
        fact_checker_model=models.fact_checker,
        brief=brief,
        brand_voice=brand_voice,
    )

    graph = StateGraph(PipelineState)
    graph.add_node("research", make_research_node(research_agent))
    graph.add_node("outline", make_outline_node(models.outline, brand_voice))
    graph.add_node("gate_outline", gate_outline)
    graph.add_node("script", make_script_node(models.script, brand_voice))
    graph.add_node("hooks", make_hooks_node(models.hooks, brand_voice))
    graph.add_node("cover", make_cover_node(models.cover, brand_voice))
    graph.add_node("seo", make_seo_node(models.seo, brand_voice))
    graph.add_node("checks", checks_node)

    graph.add_edge(START, "research")
    graph.add_edge("research", "outline")
    graph.add_edge("outline", "gate_outline")
    graph.add_conditional_edges(
        "gate_outline",
        route_after_outline_gate,
        {"outline": "outline", "script": "script", "end": END},
    )
    graph.add_edge("script", "hooks")
    graph.add_edge("hooks", "cover")
    graph.add_edge("cover", "seo")
    graph.add_edge("seo", "checks")
    graph.add_edge("checks", END)
    return graph.compile(checkpointer=checkpointer)
