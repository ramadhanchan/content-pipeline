from dataclasses import dataclass
from typing import Any, cast

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver

from .gates import Gate, normalize_gate
from .state import PipelineState, Status


class ThreadNotFound(LookupError):
    pass


@dataclass(frozen=True)
class ThreadView:
    thread_id: str
    status: Status
    state: PipelineState
    gate: Gate | None = None


def config_for(thread_id: str) -> RunnableConfig:
    return {"configurable": {"thread_id": thread_id}}


def pending_gate(record: Any, state: PipelineState) -> Gate | None:
    for _task_id, channel, value in record.pending_writes or []:
        if channel != "__interrupt__":
            continue
        for item in value:
            gate = normalize_gate(item.value, state)
            if gate is not None:
                return gate
    return None


def read_thread(
    *, checkpointer: BaseCheckpointSaver[Any], thread_id: str
) -> ThreadView:
    record = checkpointer.get_tuple(config_for(thread_id))
    values = (record.checkpoint.get("channel_values") if record else None) or {}
    status = values.get("status")
    if status is None:
        raise ThreadNotFound(f"Thread tidak ditemukan: {thread_id}")

    state = cast(PipelineState, values)
    return ThreadView(
        thread_id=thread_id,
        status=status,
        state=state,
        gate=pending_gate(record, state) if record else None,
    )
