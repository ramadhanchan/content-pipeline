import pytest
from langgraph.checkpoint.memory import InMemorySaver

from content_pipeline.nodes.script import ScriptOutputError, parse_script_output
from content_pipeline.service import read_thread, resume_episode, start_episode
from tests.fakes import (
    BEATS,
    outline_answer,
    research_answer,
    script_answer,
    scripted_models,
)


def start(settings, *, outline_messages, script_messages):
    scripted = scripted_models(
        research=[research_answer("Catatan riset.")],
        outline=outline_messages,
        script=script_messages,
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


def test_script_follows_the_approved_outline(settings):
    run, scripted, checkpointer = start(
        settings, outline_messages=[outline_answer()], script_messages=[script_answer()]
    )

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    segments = view.state["script"]
    assert view.status == "running"
    assert [segment["beat"] for segment in segments] == ["hook", "isi"]
    assert all(segment["vo"] for segment in segments)
    assert all(segment["on_screen"] for segment in segments)


def test_script_uses_the_human_feedback(settings):
    run, scripted, checkpointer = start(
        settings,
        outline_messages=[outline_answer("Angle A"), outline_answer("Angle B")],
        script_messages=[script_answer()],
    )
    resume(
        settings,
        scripted,
        checkpointer,
        run.thread_id,
        "edit",
        feedback="angle terlalu umum",
    )

    resume(settings, scripted, checkpointer, run.thread_id, "approve")

    prompt = scripted.script.seen[-1][-1].content
    assert "angle terlalu umum" in prompt


def test_segments_must_match_the_beat_count():
    with pytest.raises(ScriptOutputError):
        parse_script_output(
            '{"segments": [{"beat": "hook", "vo": "a", "on_screen": "b"}]}', BEATS
        )


def test_segments_must_point_at_the_right_beat():
    with pytest.raises(ScriptOutputError):
        parse_script_output(
            '{"segments": [{"beat": "isi", "vo": "a", "on_screen": "b"},'
            ' {"beat": "hook", "vo": "c", "on_screen": "d"}]}',
            BEATS,
        )


def test_segment_without_narration_is_rejected():
    with pytest.raises(ScriptOutputError):
        parse_script_output(
            '{"segments": [{"beat": "hook", "vo": "  ", "on_screen": "b"},'
            ' {"beat": "isi", "vo": "c", "on_screen": "d"}]}',
            BEATS,
        )


def test_script_that_is_not_json_is_rejected():
    with pytest.raises(ScriptOutputError):
        parse_script_output("bukan json", BEATS)
