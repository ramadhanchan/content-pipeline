import json

import pytest

from content_pipeline.cli import main
from content_pipeline.models import Models
from tests.fakes import research_answer, scripted


@pytest.fixture
def workspace(project_dir, monkeypatch):
    monkeypatch.chdir(project_dir)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dummy")
    monkeypatch.setenv("PIPELINE_MODEL", "deepseek:deepseek-flash")
    monkeypatch.setenv("PIPELINE_MODEL_STRONG", "deepseek:deepseek-v4-pro")
    return project_dir


@pytest.fixture
def models():
    model = scripted([research_answer("Catatan riset.")])
    return Models(default=model, strong=model)


def _thread_id(stdout: str) -> str:
    for line in stdout.splitlines():
        if line.startswith("thread: "):
            return line.removeprefix("thread: ").strip()
    raise AssertionError(f"thread id tidak ditemukan pada output: {stdout!r}")


def test_run_then_show_with_a_fresh_checkpointer(workspace, models, capsys):
    assert main(["run", "--topic", "Riset tool transkrip"], models=models) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert (workspace / ".data" / "checkpoints.sqlite").is_file()

    assert main(["show", "--thread", thread_id]) == 0
    state = json.loads(capsys.readouterr().out)
    assert state["brief"] == "Riset tool transkrip"
    assert state["research_notes"] == "Catatan riset."
    assert state["status"] == "running"


def test_brief_file_is_merged_into_the_brief(workspace, models, capsys):
    notes = workspace / "catatan.md"
    notes.write_text("Sumber: dokumentasi resmi.", encoding="utf-8")

    assert main(["run", "--topic", "Topik A", "--brief", str(notes)], models=models) == 0
    thread_id = _thread_id(capsys.readouterr().out)

    assert main(["show", "--thread", thread_id]) == 0
    state = json.loads(capsys.readouterr().out)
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
