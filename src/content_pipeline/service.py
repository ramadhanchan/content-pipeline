from dataclasses import dataclass
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver

from .brandvoice import load_brand_voice
from .config import Settings
from .graph import build_graph
from .models import Models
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
    *,
    settings: Settings,
    models: Models,
    checkpointer: BaseCheckpointSaver,
    brief: str,
) -> EpisodeRun:
    brand_voice = load_brand_voice(settings.brand_voice_path)
    graph = build_graph(
        checkpointer=checkpointer,
        models=models,
        brief=brief,
        brand_voice=brand_voice,
    )
    thread_id = uuid4().hex
    result = graph.invoke({"brief": brief}, _config(thread_id))
    return EpisodeRun(thread_id=thread_id, status=result["status"])


def read_thread(*, checkpointer: BaseCheckpointSaver, thread_id: str) -> ThreadView:
    record = checkpointer.get_tuple(_config(thread_id))
    values = (record.checkpoint.get("channel_values") if record else None) or {}
    status = values.get("status")
    if status is None:
        raise ThreadNotFound(f"Thread tidak ditemukan: {thread_id}")
    return ThreadView(thread_id=thread_id, status=status, state=values)
