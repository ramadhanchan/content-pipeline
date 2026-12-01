from pathlib import Path

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

from content_pipeline.brandvoice import BrandVoiceMissing
from content_pipeline.config import Settings
from content_pipeline.service import ThreadNotFound, read_thread, start_episode


def make_settings(tmp_path: Path) -> Settings:
    voice = tmp_path / "brand" / "voice.md"
    voice.parent.mkdir(parents=True, exist_ok=True)
    voice.write_text("Bicara langsung, tanpa hiperbola.", encoding="utf-8")
    return Settings(
        model="deepseek:deepseek-flash",
        strong_model="deepseek:deepseek-v4-pro",
        checkpoint_path=tmp_path / ".data" / "checkpoints.sqlite",
        brand_voice_path=voice,
    )


def test_run_stores_thread_that_show_can_read(tmp_path):
    settings = make_settings(tmp_path)
    checkpointer = InMemorySaver()

    run = start_episode(
        settings=settings,
        checkpointer=checkpointer,
        brief="Cara memakai tool transkrip untuk rapat",
    )
    view = read_thread(checkpointer=checkpointer, thread_id=run.thread_id)

    assert run.status == "running"
    assert view.thread_id == run.thread_id
    assert view.status == "running"
    assert "tool transkrip" in view.state["brief"]


def test_thread_survives_a_fresh_process(tmp_path):
    settings = make_settings(tmp_path)
    settings.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as checkpointer:
        run = start_episode(
            settings=settings, checkpointer=checkpointer, brief="Brief pertama"
        )

    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as reopened:
        view = read_thread(checkpointer=reopened, thread_id=run.thread_id)

    assert view.state["brief"] == "Brief pertama"


def test_unknown_thread_is_reported(tmp_path):
    settings = make_settings(tmp_path)

    with pytest.raises(ThreadNotFound):
        read_thread(checkpointer=InMemorySaver(), thread_id="tidak-ada")


def test_run_requires_brand_voice_before_touching_state(tmp_path):
    settings = make_settings(tmp_path)
    settings = Settings(
        model=settings.model,
        strong_model=settings.strong_model,
        checkpoint_path=settings.checkpoint_path,
        brand_voice_path=tmp_path / "tidak-ada.md",
    )
    checkpointer = InMemorySaver()

    with pytest.raises(BrandVoiceMissing):
        start_episode(settings=settings, checkpointer=checkpointer, brief="Brief")
