from typing import Literal

from langgraph.types import interrupt

from ..gates import (
    apply_outline_decision,
    gate_state,
    gate_to_dict,
    parse_outline_decision,
    propose_outline,
)
from ..state import PipelineState


def gate_outline(state: PipelineState) -> dict[str, object]:
    gate = propose_outline(state)
    decision = interrupt(gate_to_dict(gate))
    return apply_outline_decision(state, parse_outline_decision(decision, gate))


def route_after_outline_gate(state: PipelineState) -> Literal["outline", "script", "end"]:
    decision = gate_state(state).get("decision")
    if decision == "edit":
        return "outline"
    if decision == "approve":
        return "script"
    return "end"
