from dataclasses import dataclass
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.types import Command

from .brandvoice import load_brand_voice
from .config import Settings
from .graph import build_graph
from .models import Models
from .nodes.gate import parse_gate_decision
from .state import PipelineState, Status

TERMINAL_STATUSES = ("published", "publish_rejected", "rejected", "needs_revision")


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
    gate: dict | None = None


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def pending_gate(record) -> dict | None:
    for _task_id, channel, value in record.pending_writes or []:
        if channel != "__interrupt__":
            continue
        for item in value:
            if isinstance(item.value, dict) and "kind" in item.value:
                return item.value
    return None


def _graph(*, settings: Settings, models: Models, checkpointer, brief: str):
    return build_graph(
        checkpointer=checkpointer,
        models=models,
        brief=brief,
        brand_voice=load_brand_voice(settings.brand_voice_path),
    )


def start_episode(
    *,
    settings: Settings,
    models: Models,
    checkpointer: BaseCheckpointSaver,
    brief: str,
) -> EpisodeRun:
    graph = _graph(settings=settings, models=models, checkpointer=checkpointer, brief=brief)
    thread_id = uuid4().hex
    result = graph.invoke({"brief": brief}, _config(thread_id))
    return EpisodeRun(thread_id=thread_id, status=result["status"])


def read_thread(*, checkpointer: BaseCheckpointSaver, thread_id: str) -> ThreadView:
    record = checkpointer.get_tuple(_config(thread_id))
    values = (record.checkpoint.get("channel_values") if record else None) or {}
    status = values.get("status")
    if status is None:
        raise ThreadNotFound(f"Thread tidak ditemukan: {thread_id}")
    return ThreadView(
        thread_id=thread_id,
        status=status,
        state=values,
        gate=pending_gate(record) if record else None,
    )


def resume_episode(
    *,
    settings: Settings,
    models: Models,
    checkpointer: BaseCheckpointSaver,
    thread_id: str,
    decision: str,
    feedback: str | None = None,
) -> ThreadView:
    view = read_thread(checkpointer=checkpointer, thread_id=thread_id)
    if view.status in TERMINAL_STATUSES or view.gate is None:
        return view

    payload = parse_gate_decision(
        {"decision": decision, "feedback": feedback}, view.gate.get("allowed", [])
    )
    graph = _graph(
        settings=settings,
        models=models,
        checkpointer=checkpointer,
        brief=view.state["brief"],
    )
    graph.invoke(Command(resume=payload), _config(thread_id))
    return read_thread(checkpointer=checkpointer, thread_id=thread_id)
