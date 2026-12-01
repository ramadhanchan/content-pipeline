from typing import Literal

from langgraph.types import interrupt

from ..state import PipelineState

MAX_OUTLINE_EDITS = 2


class GateDecisionError(RuntimeError):
    pass


def parse_gate_decision(value: object, allowed: list[str]) -> dict:
    if not isinstance(value, dict):
        raise GateDecisionError(f"Keputusan gate harus objek, diterima: {value!r}")

    decision = value.get("decision")
    if decision not in allowed:
        raise GateDecisionError(
            f"Keputusan {decision!r} tidak diizinkan di gate ini; pilihan: {allowed}"
        )

    if decision == "edit":
        feedback = str(value.get("feedback") or "").strip()
        if not feedback:
            raise GateDecisionError("Keputusan edit membutuhkan catatan perbaikan")
        return {"decision": "edit", "feedback": feedback}

    return {"decision": decision}


def gate_outline(state: PipelineState) -> dict:
    gate = state.get("gate1") or {}
    edit_count = gate.get("edit_count", 0)
    allowed = (
        ["approve", "reject"]
        if edit_count >= MAX_OUTLINE_EDITS
        else ["approve", "edit", "reject"]
    )

    parsed = parse_gate_decision(
        interrupt(
            {
                "kind": "outline",
                "angle": state.get("angle", ""),
                "beats": state.get("outline", []),
                "allowed": allowed,
                "edit_count": edit_count,
            }
        ),
        allowed,
    )

    if parsed["decision"] == "reject":
        return {
            "gate1": {"decision": "reject", "edit_count": edit_count},
            "status": "rejected",
        }

    if parsed["decision"] == "edit":
        return {
            "gate1": {
                "decision": "edit",
                "edit_count": edit_count + 1,
                "feedback": [*(gate.get("feedback") or []), parsed["feedback"]],
            },
            "status": "running",
        }

    return {
        "gate1": {"decision": "approve", "edit_count": edit_count},
        "status": "running",
    }


def route_after_outline_gate(state: PipelineState) -> Literal["outline", "end"]:
    decision = (state.get("gate1") or {}).get("decision")
    return "outline" if decision == "edit" else "end"
