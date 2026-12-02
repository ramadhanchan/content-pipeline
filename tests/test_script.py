import json

import pytest

from content_pipeline.nodes.script import ScriptOutputError, parse_script_output
from tests.fakes import BEATS, outline_answer, research_answer, script_answer
from tests.helpers import package, resume, start

RESEARCH = [research_answer("Catatan riset.")]


def test_script_follows_the_approved_outline(settings):
    run, scripted, checkpointer = start(
        settings,
        research=RESEARCH,
        outline=[outline_answer()],
        **package(script=[script_answer()]),
    )

    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")

    assert view.state["script"] == [
        {"beat": "hook", "vo": "Narasi pembuka.", "on_screen": "Buka"},
        {"beat": "isi", "vo": "Narasi isi.", "on_screen": "Isi"},
    ]


def test_script_uses_the_human_feedback(settings):
    run, scripted, checkpointer = start(
        settings,
        research=RESEARCH,
        outline=[outline_answer("Angle A"), outline_answer("Angle B")],
        **package(script=[script_answer()]),
    )
    resume(
        settings, scripted, checkpointer, run.thread_id, "edit", feedback="angle terlalu umum"
    )

    resume(settings, scripted, checkpointer, run.thread_id, "approve")

    assert "angle terlalu umum" in scripted.seen("script")[-1][-1].content


def test_script_unit_count_must_match_the_beats():
    with pytest.raises(ScriptOutputError):
        parse_script_output(
            json.dumps({"script": [{"beat": "hook", "vo": "a", "on_screen": "b"}]}),
            BEATS,
        )


def test_script_unit_must_point_at_the_right_beat():
    with pytest.raises(ScriptOutputError):
        parse_script_output(
            json.dumps(
                {
                    "script": [
                        {"beat": "isi", "vo": "a", "on_screen": "b"},
                        {"beat": "hook", "vo": "c", "on_screen": "d"},
                    ]
                }
            ),
            BEATS,
        )


def test_script_tolerates_a_trailing_duration_on_the_label():
    units = parse_script_output(
        json.dumps(
            {
                "script": [
                    {"beat": "Hook (3s)", "vo": "a", "on_screen": "b"},
                    {"beat": "Isi (45s)", "vo": "c", "on_screen": "d"},
                ]
            }
        ),
        BEATS,
    )

    assert [unit["beat"] for unit in units] == ["hook", "isi"]


def test_script_without_narration_is_rejected():
    with pytest.raises(ScriptOutputError):
        parse_script_output(
            json.dumps(
                {
                    "script": [
                        {"beat": "hook", "vo": "  ", "on_screen": "b"},
                        {"beat": "isi", "vo": "c", "on_screen": "d"},
                    ]
                }
            ),
            BEATS,
        )


def test_script_with_non_string_narration_is_rejected():
    with pytest.raises(ScriptOutputError):
        parse_script_output(
            json.dumps(
                {
                    "script": [
                        {"beat": "hook", "vo": None, "on_screen": "b"},
                        {"beat": "isi", "vo": "c", "on_screen": "d"},
                    ]
                }
            ),
            BEATS,
        )


def test_script_without_on_screen_text_is_rejected():
    with pytest.raises(ScriptOutputError):
        parse_script_output(
            json.dumps(
                {
                    "script": [
                        {"beat": "hook", "vo": "a", "on_screen": ""},
                        {"beat": "isi", "vo": "c", "on_screen": "d"},
                    ]
                }
            ),
            BEATS,
        )


def test_script_without_units_is_rejected():
    with pytest.raises(ScriptOutputError):
        parse_script_output(json.dumps({"script": []}), BEATS)


def test_script_that_is_not_json_is_rejected():
    with pytest.raises(ScriptOutputError):
        parse_script_output("bukan json", BEATS)
