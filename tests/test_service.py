from dataclasses import replace

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

from content_pipeline.brandvoice import BrandVoiceMissing
from content_pipeline.models import Models
from content_pipeline.service import ThreadNotFound, read_thread, start_episode
from tests.fakes import research_answer, scripted


def fake_models() -> Models:
    model = scripted([research_answer("Catatan riset.")])
    return Models(default=model, strong=model)


def test_run_stores_thread_that_show_can_read(settings):
    checkpointer = InMemorySaver()

    run = start_episode(
        settings=settings,
        models=fake_models(),
        checkpointer=checkpointer,
        brief="Cara memakai tool transkrip untuk rapat",
    )
    view = read_thread(checkpointer=checkpointer, thread_id=run.thread_id)

    assert run.status == "running"
    assert view.thread_id == run.thread_id
    assert view.status == "running"
    assert "tool transkrip" in view.state["brief"]


def test_thread_survives_a_fresh_process(settings):
    settings.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as checkpointer:
        run = start_episode(
            settings=settings,
            models=fake_models(),
            checkpointer=checkpointer,
            brief="Brief pertama",
        )

    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as reopened:
        view = read_thread(checkpointer=reopened, thread_id=run.thread_id)

    assert view.state["brief"] == "Brief pertama"


def test_unknown_thread_is_reported():
    with pytest.raises(ThreadNotFound):
        read_thread(checkpointer=InMemorySaver(), thread_id="tidak-ada")


def test_run_requires_brand_voice_before_touching_state(settings, tmp_path):
    broken = replace(settings, brand_voice_path=tmp_path / "tidak-ada.md")

    with pytest.raises(BrandVoiceMissing):
        start_episode(
            settings=broken,
            models=fake_models(),
            checkpointer=InMemorySaver(),
            brief="Brief",
        )
