from typing import Callable

from langchain_core.runnables import RunnableConfig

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
    agent, executions: list[str]
) -> Callable[[PipelineState, RunnableConfig], dict]:
    def publish(state: PipelineState, config: RunnableConfig) -> dict:
        agent.invoke(
            {"messages": [{"role": "user", "content": _task_text(state)}]}, config
        )
        if executions:
            return {"publish": {"path": executions[-1]}, "status": "published"}
        return {"status": "publish_rejected"}

    return publish
