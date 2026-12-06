import json

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from content_pipeline.checks import MAX_CAPTION_CHARS
from content_pipeline.prompts import CLASSIFY_SYSTEM, EXTRACT_SYSTEM
from content_pipeline.publish import PUBLISH_DIRNAME
from content_pipeline.qa import (
    QaOutputError,
    apply_style_revisions,
    blocking_issues,
    parse_qa_output,
)
from content_pipeline.threads import read_thread
from tests.fakes import (
    BEATS,
    cover_answer,
    hooks_answer,
    outline_answer,
    qa_answer,
    research_answer,
    script_answer,
    seo_answer,
    tool_call,
)
from tests.helpers import package, resume, start

RESEARCH = [research_answer("Catatan riset.")]

BLOCKING = qa_answer(
    {
        "blocking_issues": [
            {"stage": "script", "message": "Klaim harga tidak didukung riset."}
        ]
    }
)

FACT_TASK = tool_call(
    "task",
    {"subagent_type": "fact_checker", "description": "Verifikasi klaim harga"},
    "call_fact",
)
STYLE_TASK = tool_call(
    "task",
    {"subagent_type": "style_editor", "description": "Perbaiki nada Beat isi"},
    "call_style",
)
CLAIMS = json.dumps(["harga fitur X"])
VERDICTS = json.dumps(
    [{"claim": "harga fitur X", "status": "bertentangan", "note": "tidak ada di brief"}],
    ensure_ascii=False,
)
STYLE_REVISION = json.dumps(
    [{"beat": "isi", "vo": "Narasi isi yang lebih tenang.", "on_screen": "Isi"}],
    ensure_ascii=False,
)


def approved(settings, **overrides):
    run, scripted, checkpointer = start(
        settings,
        research=RESEARCH,
        outline=[outline_answer()],
        **package(**overrides),
    )
    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")
    return view, scripted


def retry_path(**overrides):
    scripts = {
        "script": [script_answer(), script_answer()],
        "hooks": [hooks_answer(), hooks_answer()],
        "cover": [cover_answer(), cover_answer()],
        "seo": [seo_answer(), seo_answer()],
    }
    scripts.update(overrides)
    return scripts


def tool_results(messages):
    return [message.content for message in messages if isinstance(message, ToolMessage)]


def test_qa_passes_and_does_not_rewrite_the_script(settings):
    view, scripted = approved(settings)

    assert view.status == "awaiting_publish"
    assert view.state["qa"]["blocking_issues"] == []
    assert len(scripted.seen("script")) == 1


def test_style_revision_replaces_the_beat_without_rewriting_script(settings):
    view, scripted = approved(
        settings,
        qa=[
            qa_answer(
                {
                    "revised_beats": [
                        {
                            "beat": "isi",
                            "vo": "Narasi isi yang lebih tenang.",
                            "on_screen": "Isi",
                        }
                    ]
                }
            )
        ],
    )

    assert len(scripted.seen("script")) == 1
    assert view.state["script"][1]["vo"] == "Narasi isi yang lebih tenang."
    assert view.state["qa"]["revised_beats"][0]["beat"] == "isi"


def test_blocking_triggers_one_rewrite_and_then_passes(settings):
    view, scripted = approved(
        settings, **retry_path(qa=[BLOCKING, qa_answer()])
    )

    assert view.status == "awaiting_publish"
    assert view.state["qa_retry_count"] == 1
    assert view.state["qa"]["blocking_issues"] == []
    assert len(scripted.seen("script")) == 2


def test_rewrite_receives_the_qa_findings(settings):
    _, scripted = approved(
        settings, **retry_path(qa=[BLOCKING, qa_answer()])
    )

    assert "Klaim harga tidak didukung riset." in scripted.seen("script")[-1][-1].content


def test_blocking_after_the_retry_ends_needs_revision(settings):
    view, scripted = approved(
        settings, **retry_path(qa=[BLOCKING, BLOCKING])
    )

    assert len(scripted.seen("script")) == 2
    assert view.state["qa_retry_count"] == 1
    assert view.status == "needs_revision"
    assert view.state["qa"]["blocking_issues"]


def test_publish_is_never_reached_on_the_failure_paths(settings):
    passed, _ = approved(settings)
    failed, failed_models = approved(
        settings, **retry_path(qa=[BLOCKING, BLOCKING])
    )

    assert "publish" not in failed.state
    assert len(failed_models.seen("publish")) == 0
    assert not (
        settings.workspace_root / failed.thread_id / PUBLISH_DIRNAME
    ).exists()
    assert not (
        settings.workspace_root / passed.thread_id / PUBLISH_DIRNAME
    ).exists()


def test_model_cannot_set_the_final_status(settings):
    view, _ = approved(settings, qa=[qa_answer({"status": "published"})])

    assert view.status == "awaiting_publish"


def test_deterministic_blocking_survives_a_clean_qa_report(settings):
    long_caption = seo_answer(
        {
            "title": "Transkrip rapat",
            "caption": "x" * (MAX_CAPTION_CHARS + 1),
            "hashtags": ["#aitools"],
        }
    )

    view, _ = approved(
        settings,
        **retry_path(
            seo=[long_caption, long_caption],
            qa=[qa_answer(), qa_answer()],
        ),
    )

    codes = [issue.get("code") for issue in view.state["qa"]["blocking_issues"]]
    assert "caption_too_long" in codes
    assert view.status == "needs_revision"


def test_fact_checker_is_available_and_used_by_qa(settings):
    _, scripted = approved(
        settings,
        qa=[FACT_TASK, qa_answer()],
        fact_checker=[AIMessage(CLAIMS), AIMessage(VERDICTS)],
    )

    assert [messages[0].content for messages in scripted.seen("fact_checker")] == [
        EXTRACT_SYSTEM,
        CLASSIFY_SYSTEM,
    ]
    reported = tool_results(scripted.seen("qa")[-1])
    assert any("bertentangan" in result for result in reported)


def test_style_editor_is_available_and_used_by_qa(settings):
    _, scripted = approved(
        settings,
        qa=[STYLE_TASK, qa_answer({"revised_beats": json.loads(STYLE_REVISION)})],
        style_editor=[AIMessage(STYLE_REVISION)],
    )

    assert len(scripted.seen("style_editor")) == 1
    prompt = scripted.seen("style_editor")[0][0].content
    assert "editor gaya" in prompt
    assert "Bicara langsung, tanpa klaim berlebihan." in prompt
    reported = tool_results(scripted.seen("qa")[-1])
    assert any("Narasi isi yang lebih tenang" in result for result in reported)


def test_unparseable_qa_report_fails_the_run(settings):
    run, scripted, checkpointer = start(
        settings,
        research=RESEARCH,
        outline=[outline_answer()],
        **package(qa=[AIMessage("bukan json")]),
    )

    with pytest.raises(QaOutputError):
        resume(settings, scripted, checkpointer, run.thread_id, "approve")

    view = read_thread(checkpointer=checkpointer, thread_id=run.thread_id)
    assert view.status == "running"


def test_resume_after_a_qa_failure_retries_the_node(settings):
    run, scripted, checkpointer = start(
        settings,
        research=RESEARCH,
        outline=[outline_answer()],
        **package(qa=[AIMessage("bukan json"), qa_answer()]),
    )

    with pytest.raises(QaOutputError):
        resume(settings, scripted, checkpointer, run.thread_id, "approve")

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    assert len(scripted.seen("qa")) == 2
    assert view.status == "awaiting_publish"


def test_revised_beat_must_exist_in_the_outline():
    with pytest.raises(QaOutputError):
        parse_qa_output(
            json.dumps(
                {
                    "blocking_issues": [],
                    "advisory_issues": [],
                    "revised_beats": [
                        {"beat": "penutup", "vo": "a", "on_screen": "b"}
                    ],
                }
            ),
            BEATS,
        )


def test_revised_beat_tolerates_a_trailing_duration():
    report = parse_qa_output(
        json.dumps(
            {
                "revised_beats": [
                    {"beat": "isi (45s)", "vo": "a", "on_screen": "b"}
                ]
            }
        ),
        BEATS,
    )

    assert report["revised_beats"][0]["beat"] == "isi"


def test_revised_beat_cannot_repeat_a_beat():
    with pytest.raises(QaOutputError):
        parse_qa_output(
            json.dumps(
                {
                    "revised_beats": [
                        {"beat": "isi", "vo": "a", "on_screen": "b"},
                        {"beat": "isi", "vo": "c", "on_screen": "d"},
                    ]
                }
            ),
            BEATS,
        )


def test_qa_output_that_is_not_json_is_rejected():
    with pytest.raises(QaOutputError):
        parse_qa_output("bukan json", BEATS)


def test_style_revisions_leave_other_beats_untouched():
    script = [
        {"beat": "hook", "vo": "pembuka", "on_screen": "Buka"},
        {"beat": "isi", "vo": "lama", "on_screen": "Isi"},
    ]

    result = apply_style_revisions(
        script, [{"beat": "isi", "vo": "baru", "on_screen": "Isi baru"}]
    )

    assert result[0] == script[0]
    assert result[1]["vo"] == "baru"


def test_blocking_issues_defaults_to_an_empty_list():
    assert blocking_issues({}) == []

    issues = [{"stage": "script", "message": "Klaim tidak didukung."}]
    assert blocking_issues({"qa": {"blocking_issues": issues}}) == issues
