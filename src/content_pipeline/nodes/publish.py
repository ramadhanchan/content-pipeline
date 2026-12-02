from typing import Callable

from langchain_core.messages import ToolMessage
from langchain_core.runnables import RunnableConfig

from ..state import PipelineState
from ..tools import PUBLISH_RESULT_PREFIX


def _task_text(state: PipelineState) -> str:
    seo = state["seo"]
    return (
        "Episode siap dipublikasikan.\n\n"
        f"Judul: {seo['title']}\n"
        f"Caption: {seo['caption']}\n\n"
        "Panggil publish_episode dengan judul dan caption di atas."
    )


def _published_path(messages: list) -> str | None:
    for message in reversed(messages):
        if not isinstance(message, ToolMessage):
            continue
        if message.name != "publish_episode" or message.status != "success":
            continue
        content = str(message.content)
        index = content.rfind(PUBLISH_RESULT_PREFIX)
        if index != -1:
            return content[index + len(PUBLISH_RESULT_PREFIX) :].strip()
    return None


def make_publish_node(
    agent,
) -> Callable[[PipelineState, RunnableConfig], dict]:
    def publish(state: PipelineState, config: RunnableConfig) -> dict:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": _task_text(state)}]}, config
        )
        path = _published_path(result["messages"])
        if path is not None:
            return {"publish": {"path": path}, "status": "published"}
        return {"status": "publish_rejected"}

    return publish
