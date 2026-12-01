from dataclasses import dataclass
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver

from .brandvoice import load_brand_voice
from .config import Settings
from .graph import build_graph
from .state import PipelineState, Status


class ThreadNotFound(LookupError):
    pass


@dataclass(frozen=True)
class EpisodeRun:
    thread_id: str
    status: Status


@dataclass(frozen=True)
class ThreadView:
    thread_id: str
    status: Status
    state: PipelineState


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def start_episode(
    *, settings: Settings, checkpointer: BaseCheckpointSaver, brief: str
) -> EpisodeRun:
    load_brand_voice(settings.brand_voice_path)
    graph = build_graph(checkpointer=checkpointer)
    thread_id = uuid4().hex
    result = graph.invoke({"brief": brief}, _config(thread_id))
    return EpisodeRun(thread_id=thread_id, status=result["status"])


def read_thread(*, checkpointer: BaseCheckpointSaver, thread_id: str) -> ThreadView:
    graph = build_graph(checkpointer=checkpointer)
    values = graph.get_state(_config(thread_id)).values
    status = values.get("status")
    if status is None:
        raise ThreadNotFound(f"Thread tidak ditemukan: {thread_id}")
    return ThreadView(thread_id=thread_id, status=status, state=values)
