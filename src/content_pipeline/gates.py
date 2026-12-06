from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from langchain.agents.middleware.human_in_the_loop import DecisionType

from .errors import PipelineError
from .publish import validate_publish_args
from .state import Beat, GateState, PipelineState

MAX_OUTLINE_EDITS = 2
PUBLISH_DECISIONS: tuple[DecisionType, ...] = ("approve", "edit", "reject")


class GateDecisionError(PipelineError):
    pass


@dataclass(frozen=True)
class OutlineGate:
    allowed: tuple[str, ...]
    angle: str
    outline: list[Beat]
    edit_count: int


@dataclass(frozen=True)
class PublishGate:
    allowed: tuple[str, ...]
    tool: str
    args: dict[str, Any]
    description: str
    package_path: str | None


Gate = OutlineGate | PublishGate


def gate_state(state: PipelineState) -> GateState:
    return state.get("gate1") or GateState()


def propose_outline(state: PipelineState) -> OutlineGate:
    gate = gate_state(state)
    edit_count = gate.get("edit_count", 0)
    allowed = (
        ("approve", "reject")
        if edit_count >= MAX_OUTLINE_EDITS
        else ("approve", "edit", "reject")
    )
    return OutlineGate(
        allowed=allowed,
        angle=state.get("angle", ""),
        outline=state.get("outline", []),
        edit_count=edit_count,
    )


def parse_outline_decision(value: object, gate: OutlineGate) -> dict[str, str]:
    if not isinstance(value, dict):
        raise GateDecisionError(f"Keputusan gate harus objek, diterima: {value!r}")

    decision = value.get("decision")
    if decision not in gate.allowed:
        raise GateDecisionError(
            f"Keputusan {decision!r} tidak diizinkan di gate ini; "
            f"pilihan: {list(gate.allowed)}"
        )

    if decision == "edit":
        feedback = str(value.get("feedback") or "").strip()
        if not feedback:
            raise GateDecisionError("Keputusan edit membutuhkan catatan perbaikan")
        return {"decision": "edit", "feedback": feedback}

    return {"decision": decision}


def apply_outline_decision(
    state: PipelineState, decision: Mapping[str, str]
) -> dict[str, object]:
    gate = gate_state(state)
    edit_count = gate.get("edit_count", 0)
    feedback = gate.get("feedback") or []

    if decision["decision"] == "reject":
        return {
            "gate1": {
                "decision": "reject",
                "edit_count": edit_count,
                "feedback": feedback,
            },
            "status": "rejected",
        }

    if decision["decision"] == "edit":
        return {
            "gate1": {
                "decision": "edit",
                "edit_count": edit_count + 1,
                "feedback": [*feedback, decision["feedback"]],
            },
            "status": "running",
        }

    return {
        "gate1": {"decision": "approve", "edit_count": edit_count, "feedback": feedback},
        "status": "running",
    }


def parse_publish_decision(
    decision: str, args: Mapping[str, object] | None, gate: PublishGate
) -> dict[str, object]:
    allowed = list(gate.allowed)
    if decision not in allowed:
        raise GateDecisionError(
            f"Keputusan {decision!r} tidak diizinkan di gate publish; pilihan: {allowed}"
        )

    if decision == "approve":
        return {"decisions": [{"type": "approve"}]}
    if decision == "reject":
        return {"decisions": [{"type": "reject"}]}

    if not isinstance(args, dict) or not args:
        raise GateDecisionError(
            "Keputusan edit publish membutuhkan argumen JSON lewat --args-file"
        )
    try:
        edited = validate_publish_args(args)
    except ValueError as exc:
        raise GateDecisionError(f"Argumen publish tidak valid: {exc}") from exc

    return {
        "decisions": [
            {
                "type": "edit",
                "edited_action": {"name": gate.tool, "args": edited},
            }
        ]
    }


def resume_payload(
    gate: Gate,
    decision: str,
    feedback: str | None,
    args: Mapping[str, object] | None,
) -> Mapping[str, object]:
    if isinstance(gate, PublishGate):
        return parse_publish_decision(decision, args, gate)
    return parse_outline_decision(
        {"decision": decision, "feedback": feedback}, gate
    )


def normalize_gate(value: object, state: PipelineState) -> Gate | None:
    if not isinstance(value, dict):
        return None

    kind = value.get("kind")
    if kind == "outline":
        return OutlineGate(
            allowed=_allowed(value.get("allowed")),
            angle=str(value.get("angle") or ""),
            outline=list(value.get("outline") or []),
            edit_count=_edit_count(value.get("edit_count")),
        )
    if kind == "publish":
        return PublishGate(
            allowed=_allowed(value.get("allowed")),
            tool=str(value.get("tool") or ""),
            args=dict(value.get("args") or {}),
            description=str(value.get("description") or ""),
            package_path=value.get("package_path") or state.get("package_path"),
        )
    return _from_hitl(value, state)


def gate_to_dict(gate: Gate) -> dict[str, Any]:
    if isinstance(gate, OutlineGate):
        return {
            "kind": "outline",
            "allowed": list(gate.allowed),
            "angle": gate.angle,
            "outline": gate.outline,
            "edit_count": gate.edit_count,
        }
    return {
        "kind": "publish",
        "allowed": list(gate.allowed),
        "tool": gate.tool,
        "args": gate.args,
        "description": gate.description,
        "package_path": gate.package_path,
    }


def _from_hitl(value: Mapping[str, Any], state: PipelineState) -> PublishGate | None:
    requests = value.get("action_requests")
    if not isinstance(requests, list) or not requests:
        return None
    request = requests[0]
    if not isinstance(request, dict):
        return None

    configs = value.get("review_configs") or []
    review = configs[0] if configs else {}
    if not isinstance(review, dict):
        review = {}

    return PublishGate(
        allowed=_allowed(review.get("allowed_decisions")),
        tool=str(request.get("name") or ""),
        args=dict(request.get("args") or {}),
        description=str(request.get("description") or ""),
        package_path=state.get("package_path"),
    )


def _allowed(value: object) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(str(item) for item in value)


def _edit_count(value: object) -> int:
    return value if isinstance(value, int) else 0
