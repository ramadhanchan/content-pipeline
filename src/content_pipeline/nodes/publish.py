from typing import Callable

from langchain_core.messages import BaseMessage, ToolMessage
from langchain_core.runnables import RunnableConfig

from ..errors import PipelineError
from ..state import PipelineState
from ..tools import parse_publish_result

REJECTION_MARKER = "User rejected the tool call"


def _task_text(state: PipelineState) -> str:
    seo = state["seo"]
    return (
        "Episode siap dipublikasikan.\n\n"
        f"Judul: {seo['title']}\n"
        f"Caption: {seo['caption']}\n\n"
        "Panggil publish_episode dengan judul dan caption di atas."
    )


def _publish_outcome(messages: list[BaseMessage]) -> tuple[str, str | None]:
    for message in reversed(messages):
        if not isinstance(message, ToolMessage) or message.name != "publish_episode":
            continue
        content = str(message.content)
        if message.status == "success":
            path = parse_publish_result(content)
            if path is not None:
                return "published", path
        elif REJECTION_MARKER in content:
            return "rejected", None
    raise PipelineError("publish_episode tidak menghasilkan hasil yang dikenali")


def make_publish_node(agent) -> Callable[[PipelineState, RunnableConfig], dict]:
    def publish(state: PipelineState, config: RunnableConfig) -> dict:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": _task_text(state)}]}, config
        )
        outcome, path = _publish_outcome(result["messages"])
        if outcome == "published" and path is not None:
            return {"publish": {"path": path}, "status": "published"}
        return {"status": "publish_rejected"}

    return publish
