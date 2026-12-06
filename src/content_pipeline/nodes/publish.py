from collections.abc import Callable
from typing import Any

from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph

from ..publish import Published, read_publish_outcome
from ..state import PipelineState


def _task_text(state: PipelineState) -> str:
    seo = state["seo"]
    return (
        "Episode siap dipublikasikan.\n\n"
        f"Judul: {seo['title']}\n"
        f"Caption: {seo['caption']}\n\n"
        "Panggil publish_episode dengan judul dan caption di atas."
    )


def make_publish_node(
    agent: CompiledStateGraph[Any, Any, Any, Any],
) -> Callable[[PipelineState, RunnableConfig], dict[str, object]]:
    def publish(state: PipelineState, config: RunnableConfig) -> dict[str, object]:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": _task_text(state)}]}, config
        )
        outcome = read_publish_outcome(result["messages"])
        if isinstance(outcome, Published):
            return {"publish": {"path": outcome.path}, "status": "published"}
        return {"status": "publish_rejected"}

    return publish
