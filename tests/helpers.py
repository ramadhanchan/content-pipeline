from langgraph.checkpoint.memory import InMemorySaver

from content_pipeline.service import (
    resume_episode,
    start_episode,
)
from tests.fakes import scripted_models


def start(settings, *, brief="Topik X", **scripts):
    scripted = scripted_models(**scripts)
    checkpointer = InMemorySaver()
    run = start_episode(
        settings=settings,
        models=scripted.models,
        checkpointer=checkpointer,
        brief=brief,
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
