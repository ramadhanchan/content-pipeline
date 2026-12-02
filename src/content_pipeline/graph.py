from pathlib import Path

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from .agents import build_publish_agent, build_qa_agent, build_research_agent
from .models import Models
from .nodes.checks import checks_node
from .nodes.cover import make_cover_node
from .nodes.finalize import make_finalize_node, route_after_finalize
from .nodes.gate import gate_outline, route_after_outline_gate
from .nodes.hooks import make_hooks_node
from .nodes.outline import make_outline_node
from .nodes.publish import make_publish_node
from .nodes.qa import make_qa_node, route_after_qa
from .nodes.research import make_research_node
from .nodes.script import make_script_node
from .nodes.seo import make_seo_node
from .state import PipelineState
from .tools import make_publish_episode_tool


def build_graph(
    *,
    checkpointer: BaseCheckpointSaver,
    models: Models,
    brief: str,
    brand_voice: str,
    workspace_root: Path,
    thread_id: str,
):
    research_agent = build_research_agent(
        model=models.research,
        fact_checker_model=models.fact_checker,
        brief=brief,
        brand_voice=brand_voice,
    )
    qa_agent = build_qa_agent(
        model=models.qa,
        fact_checker_model=models.fact_checker,
        style_editor_model=models.style_editor,
        brand_voice=brand_voice,
    )
    publish_executions: list[str] = []
    publish_agent = build_publish_agent(
        model=models.publish,
        tool=make_publish_episode_tool(
            Path(workspace_root) / thread_id, publish_executions
        ),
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
    graph.add_node("qa", make_qa_node(qa_agent))
    graph.add_node("finalize", make_finalize_node(workspace_root, thread_id))
    graph.add_node("publish", make_publish_node(publish_agent, publish_executions))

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
    graph.add_edge("checks", "qa")
    graph.add_conditional_edges(
        "qa",
        route_after_qa,
        {"script": "script", "finalize": "finalize"},
    )
    graph.add_conditional_edges(
        "finalize",
        route_after_finalize,
        {"publish": "publish", "end": END},
    )
    graph.add_edge("publish", END)
    return graph.compile(checkpointer=checkpointer)
