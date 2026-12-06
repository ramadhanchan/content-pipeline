from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from .brandvoice import load_brand_voice
from .config import Settings
from .gates import resume_payload
from .graph import build_graph
from .models import Models
from .state import Status
from .threads import ThreadView, config_for, read_thread

TERMINAL_STATUSES = ("published", "publish_rejected", "rejected", "needs_revision")


@dataclass(frozen=True)
class EpisodeRun:
    thread_id: str
    status: Status


def _graph(
    *,
    settings: Settings,
    models: Models,
    checkpointer: BaseCheckpointSaver[Any],
    brief: str,
    thread_id: str,
) -> CompiledStateGraph[Any, Any, Any, Any]:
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
    checkpointer: BaseCheckpointSaver[Any],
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
    result = graph.invoke({"brief": brief}, config_for(thread_id))
    return EpisodeRun(thread_id=thread_id, status=result["status"])


def resume_episode(
    *,
    settings: Settings,
    models: Models,
    checkpointer: BaseCheckpointSaver[Any],
    thread_id: str,
    decision: str,
    feedback: str | None = None,
    args: Mapping[str, object] | None = None,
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
        graph.invoke(None, config_for(thread_id))
        return read_thread(checkpointer=checkpointer, thread_id=thread_id)

    payload = resume_payload(view.gate, decision, feedback, args)
    graph.invoke(Command(resume=payload), config_for(thread_id))
    return read_thread(checkpointer=checkpointer, thread_id=thread_id)
