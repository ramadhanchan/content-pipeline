from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from content_pipeline.service import (
    resume_episode,
    start_episode,
)
from tests.fakes import (
    cover_answer,
    hooks_answer,
    publish_call,
    qa_answer,
    script_answer,
    scripted_models,
    seo_answer,
)


def package(**overrides) -> dict:
    scripts = {
        "script": [script_answer()],
        "hooks": [hooks_answer()],
        "cover": [cover_answer()],
        "seo": [seo_answer()],
        "qa": [qa_answer()],
        "publish": [publish_call(), AIMessage(content="Publikasi selesai.")],
    }
    scripts.update(overrides)
    return scripts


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


def resume(
    settings, scripted, checkpointer, thread_id, decision, feedback=None, args=None
):
    return resume_episode(
        settings=settings,
        models=scripted.models,
        checkpointer=checkpointer,
        thread_id=thread_id,
        decision=decision,
        feedback=feedback,
        args=args,
    )
