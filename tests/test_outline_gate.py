import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

from content_pipeline.nodes.gate import GateDecisionError
from content_pipeline.nodes.outline import OutlineOutputError, parse_outline_output
from content_pipeline.service import (
    read_thread,
    resume_episode,
    start_episode,
)
from tests.fakes import outline_answer, research_answer, script_answer, scripted_models


def start(settings, outline_messages):
    scripted = scripted_models(
        research=[research_answer("Catatan riset.")],
        outline=outline_messages,
        script=[script_answer()],
    )
    checkpointer = InMemorySaver()
    run = start_episode(
        settings=settings,
        models=scripted.models,
        checkpointer=checkpointer,
        brief="Topik X",
    )
    return run, scripted, checkpointer


def resume(settings, scripted, checkpointer, thread_id, decision, feedback=None):
    return resume_episode(
        settings=settings,
        models=scripted.models,
        checkpointer=checkpointer,
        thread_id=thread_id,
        decision=decision,
        feedback=feedback,
    )


def test_run_stops_at_the_outline_gate(settings):
    run, _, checkpointer = start(settings, [outline_answer("Angle A")])

    view = read_thread(checkpointer=checkpointer, thread_id=run.thread_id)

    assert run.status == "awaiting_outline"
    assert view.gate is not None
    assert view.gate["kind"] == "outline"
    assert view.gate["angle"] == "Angle A"
    assert view.gate["allowed"] == ["approve", "edit", "reject"]
    assert len(view.gate["outline"]) == 2
    assert view.state["outline"][0]["label"] == "hook"


def test_approve_finishes_without_rerunning_research(settings):
    run, scripted, checkpointer = start(settings, [outline_answer("Angle A")])

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    assert view.status == "running"
    assert view.state["gate1"]["decision"] == "approve"
    assert len(scripted.research.seen) == 1
    assert view.gate is None


def test_reject_ends_the_episode(settings):
    run, scripted, checkpointer = start(settings, [outline_answer("Angle A")])

    view = resume(settings, scripted, checkpointer, run.thread_id, "reject")

    assert view.status == "rejected"
    assert view.state["gate1"]["decision"] == "reject"
    assert view.gate is None


def test_edit_returns_to_outline_with_the_feedback(settings):
    run, scripted, checkpointer = start(
        settings, [outline_answer("Angle A"), outline_answer("Angle B")]
    )

    view = resume(
        settings,
        scripted,
        checkpointer,
        run.thread_id,
        "edit",
        feedback="angle terlalu umum",
    )

    assert view.status == "awaiting_outline"
    assert view.state["angle"] == "Angle B"
    assert view.state["gate1"]["edit_count"] == 1
    assert "angle terlalu umum" in scripted.outline.seen[-1][-1].content


def test_approved_outline_keeps_the_feedback_history(settings):
    run, scripted, checkpointer = start(
        settings, [outline_answer("Angle A"), outline_answer("Angle B")]
    )
    resume(
        settings, scripted, checkpointer, run.thread_id, "edit", feedback="pertama"
    )

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    assert view.state["gate1"]["feedback"] == ["pertama"]


def test_edit_is_bounded_to_two_rounds(settings):
    run, scripted, checkpointer = start(
        settings,
        [
            outline_answer("Angle 1"),
            outline_answer("Angle 2"),
            outline_answer("Angle 3"),
        ],
    )

    resume(settings, scripted, checkpointer, run.thread_id, "edit", feedback="pertama")
    resume(settings, scripted, checkpointer, run.thread_id, "edit", feedback="kedua")
    view = read_thread(checkpointer=checkpointer, thread_id=run.thread_id)

    assert view.gate is not None
    assert view.gate["allowed"] == ["approve", "reject"]

    with pytest.raises(GateDecisionError):
        resume(settings, scripted, checkpointer, run.thread_id, "edit", feedback="ketiga")


def test_edit_without_feedback_is_refused(settings):
    run, scripted, checkpointer = start(settings, [outline_answer("Angle A")])

    with pytest.raises(GateDecisionError):
        resume(settings, scripted, checkpointer, run.thread_id, "edit")


def test_gate_survives_a_fresh_process(settings):
    settings.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    scripted = scripted_models(
        research=[research_answer("Catatan riset.")],
        outline=[outline_answer("Angle A")],
        script=[script_answer()],
    )

    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as checkpointer:
        run = start_episode(
            settings=settings,
            models=scripted.models,
            checkpointer=checkpointer,
            brief="Topik X",
        )

    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as reopened:
        resumed = resume_episode(
            settings=settings,
            models=scripted.models,
            checkpointer=reopened,
            thread_id=run.thread_id,
            decision="approve",
        )

    assert resumed.status == "running"
    assert resumed.state["gate1"]["decision"] == "approve"
    assert len(scripted.research.seen) == 1


def test_resume_without_a_pending_gate_is_a_no_op(settings):
    run, scripted, checkpointer = start(settings, [outline_answer("Angle A")])
    resume(settings, scripted, checkpointer, run.thread_id, "approve")

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    assert view.status == "running"
    assert view.gate is None


def test_resume_on_a_finished_thread_is_a_no_op(settings):
    run, scripted, checkpointer = start(settings, [outline_answer("Angle A")])
    resume(settings, scripted, checkpointer, run.thread_id, "reject")

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    assert view.status == "rejected"
    assert view.state["gate1"]["decision"] == "reject"


def test_outline_without_angle_is_rejected():
    with pytest.raises(OutlineOutputError):
        parse_outline_output('{"beats": [{"label": "hook", "purpose": "x", "seconds": 3}]}')


def test_outline_with_invalid_seconds_is_rejected():
    with pytest.raises(OutlineOutputError):
        parse_outline_output(
            '{"angle": "A", "beats": [{"label": "hook", "purpose": "x", "seconds": ""}]}'
        )


def test_outline_that_is_not_json_is_rejected():
    with pytest.raises(OutlineOutputError):
        parse_outline_output("bukan json")
