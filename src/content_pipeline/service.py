from dataclasses import dataclass
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.types import Command

from .brandvoice import load_brand_voice
from .config import Settings
from .graph import build_graph
from .models import Models
from .nodes.gate import parse_gate_decision, parse_publish_decision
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


def _gate_payload(value: object, values: dict) -> dict | None:
    if not isinstance(value, dict):
        return None
    if "kind" in value:
        return value

    requests = value.get("action_requests")
    if not isinstance(requests, list) or not requests:
        return None
    request = requests[0]
    configs = value.get("review_configs") or []
    review = configs[0] if configs else {}
    return {
        "kind": "publish",
        "tool": request.get("name"),
        "args": request.get("args") or {},
        "allowed": review.get("allowed_decisions") or [],
        "description": request.get("description", ""),
        "package_path": values.get("package_path"),
    }


def pending_gate(record, values: dict) -> dict | None:
    for _task_id, channel, value in record.pending_writes or []:
        if channel != "__interrupt__":
            continue
        for item in value:
            payload = _gate_payload(item.value, values)
            if payload is not None:
                return payload
    return None


def _graph(
    *, settings: Settings, models: Models, checkpointer, brief: str, thread_id: str
):
    return build_graph(
        checkpointer=checkpointer,
        models=models,
        brief=brief,
        brand_voice=load_brand_voice(settings.brand_voice_path),
        workspace_root=settings.workspace_root,
        thread_id=thread_id,
    )


def start_episode(
    *,
    settings: Settings,
    models: Models,
    checkpointer: BaseCheckpointSaver,
    brief: str,
) -> EpisodeRun:
    thread_id = uuid4().hex
    graph = _graph(
        settings=settings,
        models=models,
        checkpointer=checkpointer,
        brief=brief,
        thread_id=thread_id,
    )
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
        gate=pending_gate(record, values) if record else None,
    )


def resume_episode(
    *,
    settings: Settings,
    models: Models,
    checkpointer: BaseCheckpointSaver,
    thread_id: str,
    decision: str,
    feedback: str | None = None,
    args: dict | None = None,
) -> ThreadView:
    view = read_thread(checkpointer=checkpointer, thread_id=thread_id)
    if view.status in TERMINAL_STATUSES:
        return view

    graph = _graph(
        settings=settings,
        models=models,
        checkpointer=checkpointer,
        brief=view.state["brief"],
        thread_id=thread_id,
    )
    if view.gate is None:
        graph.invoke(None, _config(thread_id))
        return read_thread(checkpointer=checkpointer, thread_id=thread_id)

    if view.gate.get("kind") == "publish":
        payload = parse_publish_decision(decision, args, view.gate)
    else:
        payload = parse_gate_decision(
            {"decision": decision, "feedback": feedback},
            view.gate.get("allowed", []),
        )
    graph.invoke(Command(resume=payload), _config(thread_id))
    return read_thread(checkpointer=checkpointer, thread_id=thread_id)
