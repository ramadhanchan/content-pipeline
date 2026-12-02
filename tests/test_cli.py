import json

import pytest

import content_pipeline.cli as cli
from content_pipeline.cli import main
from tests.fakes import outline_answer, research_answer, scripted_models
from tests.helpers import package


@pytest.fixture
def workspace(project_dir, monkeypatch):
    monkeypatch.chdir(project_dir)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dummy")
    monkeypatch.setenv("PIPELINE_MODEL", "deepseek:deepseek-flash")
    monkeypatch.setenv("PIPELINE_MODEL_STRONG", "deepseek:deepseek-v4-pro")
    return project_dir


@pytest.fixture
def models(monkeypatch):
    scripted = scripted_models(
        research=[research_answer("Catatan riset.")],
        outline=[outline_answer("Angle A"), outline_answer("Angle B")],
        **package(),
    )
    monkeypatch.setattr(cli, "build_models", lambda settings: scripted.models)
    return scripted


def _thread_id(stdout: str) -> str:
    for line in stdout.splitlines():
        if line.startswith("thread: "):
            return line.removeprefix("thread: ").strip()
    raise AssertionError(f"thread id tidak ditemukan pada output: {stdout!r}")


def _status(stdout: str) -> str:
    for line in stdout.splitlines():
        if line.startswith("status: "):
            return line.removeprefix("status: ").strip()
    raise AssertionError(f"status tidak ditemukan pada output: {stdout!r}")


def _state_of(stdout: str) -> dict:
    return json.loads(stdout.split("gate: ")[0])


def test_run_then_show_with_a_fresh_checkpointer(workspace, models, capsys):
    assert main(["run", "--topic", "Riset tool transkrip"]) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert (workspace / ".data" / "checkpoints.sqlite").is_file()

    assert main(["show", "--thread", thread_id]) == 0
    output = capsys.readouterr().out
    state = _state_of(output)
    assert state["brief"] == "Riset tool transkrip"
    assert state["research_notes"] == "Catatan riset."
    assert state["status"] == "awaiting_outline"
    assert "gate: " in output


def test_resume_approves_the_outline(workspace, models, capsys):
    assert main(["run", "--topic", "Topik A"]) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert main(["resume", "--thread", thread_id, "--decision", "approve"]) == 0
    assert _status(capsys.readouterr().out) == "awaiting_publish"


def test_resume_edits_the_outline(workspace, models, capsys):
    assert main(["run", "--topic", "Topik A"]) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert (
        main(
            [
                "resume",
                "--thread",
                thread_id,
                "--decision",
                "edit",
                "--feedback",
                "angle terlalu umum",
            ]
        )
        == 0
    )
    assert _status(capsys.readouterr().out) == "awaiting_outline"

    assert main(["show", "--thread", thread_id]) == 0
    assert _state_of(capsys.readouterr().out)["angle"] == "Angle B"


def test_resume_edits_publish_arguments_from_a_file(workspace, models, capsys):
    assert main(["run", "--topic", "Topik A"]) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert main(["resume", "--thread", thread_id, "--decision", "approve"]) == 0
    assert _status(capsys.readouterr().out) == "awaiting_publish"

    args_file = workspace / "args.json"
    args_file.write_text(
        json.dumps({"title": "Judul edit", "caption": "Caption edit."}),
        encoding="utf-8",
    )

    assert (
        main(
            [
                "resume",
                "--thread",
                thread_id,
                "--decision",
                "edit",
                "--args-file",
                str(args_file),
            ]
        )
        == 0
    )
    assert _status(capsys.readouterr().out) == "published"

    published = (
        workspace / ".data" / "workspaces" / thread_id / "publish" / "episode.md"
    )
    assert published.read_text(encoding="utf-8") == "# Judul edit\n\nCaption edit.\n"


def test_resume_with_an_invalid_args_file_exits_non_zero(workspace, models, capsys):
    assert main(["run", "--topic", "Topik A"]) == 0
    thread_id = _thread_id(capsys.readouterr().out)
    assert main(["resume", "--thread", thread_id, "--decision", "approve"]) == 0
    capsys.readouterr()

    args_file = workspace / "args.json"
    args_file.write_text("bukan json", encoding="utf-8")

    assert (
        main(
            [
                "resume",
                "--thread",
                thread_id,
                "--decision",
                "edit",
                "--args-file",
                str(args_file),
            ]
        )
        == 1
    )
    assert "JSON" in capsys.readouterr().err


def test_resume_after_publish_exits_zero(workspace, models, capsys):
    assert main(["run", "--topic", "Topik A"]) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert main(["resume", "--thread", thread_id, "--decision", "approve"]) == 0
    assert _status(capsys.readouterr().out) == "awaiting_publish"

    assert main(["resume", "--thread", thread_id, "--decision", "approve"]) == 0
    assert _status(capsys.readouterr().out) == "published"

    assert main(["resume", "--thread", thread_id, "--decision", "approve"]) == 0
    assert _status(capsys.readouterr().out) == "published"


def test_resume_on_a_finished_thread_exits_zero(workspace, models, capsys):
    assert main(["run", "--topic", "Topik A"]) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert main(["resume", "--thread", thread_id, "--decision", "reject"]) == 0
    capsys.readouterr()

    assert main(["resume", "--thread", thread_id, "--decision", "approve"]) == 0
    assert _status(capsys.readouterr().out) == "rejected"


def test_brief_file_is_merged_into_the_brief(workspace, models, capsys):
    notes = workspace / "catatan.md"
    notes.write_text("Sumber: dokumentasi resmi.", encoding="utf-8")

    assert main(["run", "--topic", "Topik A", "--brief", str(notes)]) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert main(["show", "--thread", thread_id]) == 0
    state = _state_of(capsys.readouterr().out)
    assert "Topik A" in state["brief"]
    assert "dokumentasi resmi" in state["brief"]


def test_missing_credential_exits_non_zero(workspace, monkeypatch, capsys):
    monkeypatch.delenv("DEEPSEEK_API_KEY")

    assert main(["run", "--topic", "Topik"]) == 1
    assert "DEEPSEEK_API_KEY" in capsys.readouterr().err


def test_unknown_thread_exits_non_zero(workspace, capsys):
    assert main(["show", "--thread", "tidak-ada"]) == 1
    assert "tidak ditemukan" in capsys.readouterr().err


def test_empty_topic_is_rejected(workspace, capsys):
    assert main(["run", "--topic", "   "]) == 1
    assert "Topik tidak boleh kosong" in capsys.readouterr().err
