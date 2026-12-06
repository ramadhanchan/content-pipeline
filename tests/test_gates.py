import pytest

from content_pipeline.gates import (
    GateDecisionError,
    OutlineGate,
    PublishGate,
    apply_outline_decision,
    gate_state,
    gate_to_dict,
    normalize_gate,
    parse_outline_decision,
    parse_publish_decision,
    propose_outline,
    resume_payload,
)

BEAT = {"label": "hook", "purpose": "menahan penonton", "seconds": 3}


def state_with_outline(edit_count=0, feedback=None):
    return {
        "angle": "Angle A",
        "outline": [BEAT],
        "gate1": {"edit_count": edit_count, "feedback": feedback or []},
    }


def test_gate_state_reads_the_gate_and_defaults_to_empty():
    assert gate_state({}) == {}
    assert gate_state(state_with_outline())["edit_count"] == 0


def publish_gate(**overrides):
    fields = {
        "allowed": ("approve", "edit", "reject"),
        "tool": "publish_episode",
        "args": {"title": "T", "caption": "C"},
        "description": "d",
        "package_path": "p.md",
    }
    fields.update(overrides)
    return PublishGate(**fields)


def test_propose_outline_offers_edit_until_the_limit():
    gate = propose_outline(state_with_outline())
    assert gate.allowed == ("approve", "edit", "reject")
    assert gate.angle == "Angle A"
    assert gate.outline == [BEAT]

    limited = propose_outline(state_with_outline(edit_count=2))
    assert limited.allowed == ("approve", "reject")


def test_parse_outline_decision_requires_feedback_for_edit():
    gate = propose_outline(state_with_outline())
    assert parse_outline_decision({"decision": "approve"}, gate) == {
        "decision": "approve"
    }
    with pytest.raises(GateDecisionError):
        parse_outline_decision({"decision": "edit"}, gate)
    assert parse_outline_decision(
        {"decision": "edit", "feedback": "lebih spesifik"}, gate
    ) == {"decision": "edit", "feedback": "lebih spesifik"}
    with pytest.raises(GateDecisionError):
        parse_outline_decision(
            {"decision": "edit", "feedback": "x"},
            propose_outline(state_with_outline(edit_count=2)),
        )


def test_apply_outline_decision_updates_the_gate_state():
    approved = apply_outline_decision(state_with_outline(), {"decision": "approve"})
    assert approved["gate1"]["decision"] == "approve"
    assert approved["status"] == "running"

    edited = apply_outline_decision(
        state_with_outline(), {"decision": "edit", "feedback": "x"}
    )
    assert edited["gate1"]["edit_count"] == 1
    assert edited["gate1"]["feedback"] == ["x"]

    rejected = apply_outline_decision(state_with_outline(), {"decision": "reject"})
    assert rejected["status"] == "rejected"


def test_normalize_gate_reads_outline_and_hitl_payloads():
    outline = normalize_gate(
        gate_to_dict(propose_outline(state_with_outline())), state_with_outline()
    )
    assert isinstance(outline, OutlineGate)
    assert outline.angle == "Angle A"

    hitl = {
        "action_requests": [
            {
                "name": "publish_episode",
                "args": {"title": "T", "caption": "C"},
                "description": "d",
            }
        ],
        "review_configs": [{"allowed_decisions": ["approve", "reject"]}],
    }
    publish = normalize_gate(hitl, {"package_path": "p.md"})
    assert isinstance(publish, PublishGate)
    assert publish.tool == "publish_episode"
    assert publish.allowed == ("approve", "reject")
    assert publish.package_path == "p.md"

    restored = normalize_gate(gate_to_dict(publish_gate()), {})
    assert isinstance(restored, PublishGate)
    assert restored.tool == "publish_episode"
    assert restored.package_path == "p.md"

    assert normalize_gate({"foo": "bar"}, {}) is None


def test_publish_decision_maps_to_hitl_response():
    gate = publish_gate()
    assert parse_publish_decision("approve", None, gate) == {
        "decisions": [{"type": "approve"}]
    }
    assert parse_publish_decision("reject", None, gate) == {
        "decisions": [{"type": "reject"}]
    }

    edited = parse_publish_decision("edit", {"title": "T2", "caption": "C2"}, gate)
    assert edited["decisions"][0]["edited_action"] == {
        "name": "publish_episode",
        "args": {"title": "T2", "caption": "C2"},
    }
    with pytest.raises(GateDecisionError):
        parse_publish_decision("edit", None, gate)


def test_resume_payload_dispatches_by_gate_kind():
    outline = propose_outline(state_with_outline())
    assert resume_payload(outline, "approve", None, None) == {"decision": "approve"}
    assert resume_payload(publish_gate(), "approve", None, None) == {
        "decisions": [{"type": "approve"}]
    }
