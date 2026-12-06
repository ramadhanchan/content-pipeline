from pathlib import Path

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite import SqliteSaver

from content_pipeline.errors import PipelineError
from content_pipeline.gates import GateDecisionError, PublishGate
from content_pipeline.publish import (
    PUBLISH_FILENAME,
    make_publish_episode_tool,
    parse_publish_result,
    validate_publish_args,
)
from content_pipeline.service import resume_episode, start_episode
from tests.fakes import outline_answer, research_answer, scripted_models
from tests.helpers import package, resume, start

RESEARCH = [research_answer("Catatan riset.")]

TITLE = "Transkrip rapat otomatis"
CAPTION = "Coba alur ini untuk transkrip rapat."


def approved(settings, **overrides):
    run, scripted, checkpointer = start(
        settings,
        research=RESEARCH,
        outline=[outline_answer()],
        **package(**overrides),
    )
    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")
    return run, scripted, checkpointer, view


def publish_path(settings, thread_id):
    return settings.workspace_root / thread_id / "publish" / PUBLISH_FILENAME


def test_publish_gate_shows_the_package_and_tool(settings):
    run, _, _, view = approved(settings)

    assert view.status == "awaiting_publish"
    assert isinstance(view.gate, PublishGate)
    assert view.gate.tool == "publish_episode"
    assert view.gate.allowed == ("approve", "edit", "reject")
    assert view.gate.args == {"title": TITLE, "caption": CAPTION}
    assert view.gate.package_path == str(
        settings.workspace_root / run.thread_id / "package.md"
    )
    assert not publish_path(settings, run.thread_id).exists()


def test_approve_writes_the_episode_once(settings):
    run, scripted, checkpointer, _ = approved(settings)

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    path = publish_path(settings, run.thread_id)
    assert view.status == "published"
    assert view.state["publish"]["path"] == str(path)
    assert path.read_text(encoding="utf-8") == f"# {TITLE}\n\n{CAPTION}\n"
    assert list(path.parent.iterdir()) == [path]


def test_edit_runs_the_reviewed_arguments(settings):
    run, scripted, checkpointer, _ = approved(settings)

    view = resume(
        settings,
        scripted,
        checkpointer,
        run.thread_id,
        "edit",
        args={"title": "Judul hasil edit", "caption": "Caption hasil edit."},
    )

    path = publish_path(settings, run.thread_id)
    assert view.status == "published"
    assert path.read_text(encoding="utf-8") == (
        "# Judul hasil edit\n\nCaption hasil edit.\n"
    )


def test_reject_writes_nothing(settings):
    run, scripted, checkpointer, _ = approved(settings)

    view = resume(settings, scripted, checkpointer, run.thread_id, "reject")

    assert view.status == "publish_rejected"
    assert "publish" not in view.state
    assert not publish_path(settings, run.thread_id).parent.exists()


def test_resume_after_publish_is_a_no_op(settings):
    run, scripted, checkpointer, _ = approved(settings)
    resume(settings, scripted, checkpointer, run.thread_id, "approve")
    path = publish_path(settings, run.thread_id)
    content = path.read_text(encoding="utf-8")
    model_calls = len(scripted.seen("publish"))

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    assert view.status == "published"
    assert path.read_text(encoding="utf-8") == content
    assert len(scripted.seen("publish")) == model_calls


def test_publish_gate_survives_a_fresh_process(settings):
    settings.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    scripted = scripted_models(
        research=RESEARCH, outline=[outline_answer()], **package()
    )

    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as checkpointer:
        run = start_episode(
            settings=settings,
            models=scripted.models,
            checkpointer=checkpointer,
            brief="Topik X",
        )
        resume_episode(
            settings=settings,
            models=scripted.models,
            checkpointer=checkpointer,
            thread_id=run.thread_id,
            decision="approve",
        )

    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as reopened:
        view = resume_episode(
            settings=settings,
            models=scripted.models,
            checkpointer=reopened,
            thread_id=run.thread_id,
            decision="approve",
        )

    assert view.status == "published"
    assert publish_path(settings, run.thread_id).is_file()


def test_edit_without_arguments_is_refused(settings):
    run, scripted, checkpointer, _ = approved(settings)

    with pytest.raises(GateDecisionError):
        resume(settings, scripted, checkpointer, run.thread_id, "edit")

    assert not publish_path(settings, run.thread_id).exists()


def test_invalid_edited_arguments_do_not_publish(settings):
    run, scripted, checkpointer, _ = approved(settings)

    with pytest.raises(GateDecisionError):
        resume(
            settings,
            scripted,
            checkpointer,
            run.thread_id,
            "edit",
            args={"title": "  ", "caption": "Caption."},
        )

    assert not publish_path(settings, run.thread_id).exists()


def test_publish_tool_is_idempotent(tmp_path):
    tool = make_publish_episode_tool(tmp_path)

    first = tool.invoke({"title": "Judul", "caption": "Caption"})
    target = Path(parse_publish_result(first))
    target.write_text("sentinel", encoding="utf-8")
    second = tool.invoke({"title": "Judul lain", "caption": "Caption lain"})

    assert second == first
    assert target.read_text(encoding="utf-8") == "sentinel"


def test_publish_without_a_tool_call_fails_the_run(settings):
    with pytest.raises(PipelineError):
        approved(settings, publish=[AIMessage(content="Selesai.")])


def test_publish_tool_revalidates_its_arguments(tmp_path):
    tool = make_publish_episode_tool(tmp_path)

    with pytest.raises(ValueError):
        tool.invoke({"title": " ", "caption": "Caption"})
    assert list(tmp_path.iterdir()) == []


def test_publish_tool_has_no_path_argument(tmp_path):
    tool = make_publish_episode_tool(tmp_path)

    assert set(tool.args) == {"title", "caption"}


def test_caption_outside_the_limit_is_refused():
    with pytest.raises(ValueError):
        validate_publish_args({"title": "Judul", "caption": "x" * 301})
