import json

import pytest

from content_pipeline.checks import MAX_CAPTION_CHARS, MAX_HASHTAGS, check_episode
from content_pipeline.nodes.cover import CoverOutputError, parse_cover_output
from content_pipeline.nodes.hooks import HooksOutputError, parse_hooks_output
from content_pipeline.nodes.seo import SeoOutputError, parse_seo_output
from tests.fakes import (
    BEATS,
    cover_answer,
    hooks_answer,
    outline_answer,
    qa_answer,
    research_answer,
    script_answer,
    seo_answer,
)
from tests.helpers import package, resume, start

RESEARCH = [research_answer("Catatan riset.")]


def approve(settings, *, outline=None, **overrides):
    run, scripted, checkpointer = start(
        settings,
        research=RESEARCH,
        outline=outline or [outline_answer()],
        **package(**overrides),
    )
    return resume(settings, scripted, checkpointer, run.thread_id, "approve")


def retry_package(**overrides):
    scripts = {
        "script": [script_answer(), script_answer()],
        "hooks": [hooks_answer(), hooks_answer()],
        "cover": [cover_answer(), cover_answer()],
        "seo": [seo_answer(), seo_answer()],
        "qa": [qa_answer(), qa_answer()],
    }
    scripts.update(overrides)
    return scripts


def blocking_stages(view) -> list[str]:
    return [issue["stage"] for issue in view.state["qa"]["blocking_issues"]]


def test_package_is_assembled_after_the_script(settings):
    view = approve(settings)

    assert len(view.state["hooks"]) == 3
    assert view.state["cover"]["overlay_text"] == "Rapat tanpa catatan"
    assert view.state["seo"]["title"] == "Transkrip rapat otomatis"
    assert view.state["qa"]["blocking_issues"] == []
    assert view.status == "awaiting_publish"


def test_long_caption_becomes_a_blocking_issue(settings):
    long_caption = seo_answer(
        {
            "title": "Transkrip rapat",
            "caption": "x" * (MAX_CAPTION_CHARS + 1),
            "hashtags": ["#aitools"],
        }
    )

    view = approve(settings, **retry_package(seo=[long_caption, long_caption]))

    assert "seo" in blocking_stages(view)


def test_too_many_hashtags_become_a_blocking_issue(settings):
    too_many = seo_answer(
        {
            "title": "Transkrip rapat",
            "caption": "Caption pendek.",
            "hashtags": [f"#tag{index}" for index in range(MAX_HASHTAGS + 1)],
        }
    )

    view = approve(settings, **retry_package(seo=[too_many, too_many]))

    assert "seo" in blocking_stages(view)


def test_duration_outside_the_range_becomes_a_blocking_issue(settings):
    short_outline = outline_answer(
        beats=[
            {"label": "hook", "purpose": "menahan penonton", "seconds": 2},
            {"label": "isi", "purpose": "menjelaskan cara", "seconds": 5},
        ]
    )

    view = approve(settings, outline=[short_outline], **retry_package())

    assert "outline" in blocking_stages(view)


def test_duration_short_of_the_range_is_reported():
    outline = [{"label": "hook", "purpose": "x", "seconds": 10}]
    seo = {"caption": "y" * 5, "hashtags": ["#a"]}

    assert [issue["stage"] for issue in check_episode(outline=outline, seo=seo)] == [
        "outline"
    ]


@pytest.mark.parametrize("seconds", [29, 61])
def test_duration_boundaries_are_enforced(seconds):
    outline = [{"label": "hook", "purpose": "x", "seconds": seconds}]
    seo = {"caption": "pendek", "hashtags": ["#a"]}

    assert check_episode(outline=outline, seo=seo) != []


@pytest.mark.parametrize("seconds", [30, 60])
def test_duration_inside_the_range_passes(seconds):
    outline = [{"label": "hook", "purpose": "x", "seconds": seconds}]
    seo = {"caption": "pendek", "hashtags": ["#a"]}

    assert check_episode(outline=outline, seo=seo) == []


def test_cover_overlay_limit_is_enforced_by_code():
    with pytest.raises(CoverOutputError):
        parse_cover_output(
            json.dumps(
                {
                    "prompt": "Meja kerja rapi.",
                    "overlay_text": "satu dua tiga empat lima enam",
                }
            )
        )


def test_cover_without_prompt_is_rejected():
    with pytest.raises(CoverOutputError):
        parse_cover_output(json.dumps({"prompt": " ", "overlay_text": "Rapat"}))


def test_hooks_must_have_exactly_three_variants():
    with pytest.raises(HooksOutputError):
        parse_hooks_output(json.dumps({"hooks": ["satu", "dua"]}))


def test_seo_requires_hashtags():
    with pytest.raises(SeoOutputError):
        parse_seo_output(
            json.dumps({"title": "T", "caption": "C", "hashtags": []})
        )


def test_seo_rejects_blank_hashtag():
    with pytest.raises(SeoOutputError):
        parse_seo_output(
            json.dumps({"title": "T", "caption": "C", "hashtags": ["#a", "  "]})
        )


def test_outline_beats_drive_the_duration_check():
    assert (
        check_episode(
            outline=BEATS,
            seo={"caption": "pendek", "hashtags": ["#a"]},
        )
        == []
    )


def test_cover_and_hooks_answers_are_used_by_the_graph(settings):
    view = approve(
        settings,
        hooks=[hooks_answer(["Hook A", "Hook B", "Hook C"])],
        cover=[cover_answer({"prompt": "Studio kecil.", "overlay_text": "Tiga langkah"})],
    )

    assert view.state["hooks"] == ["Hook A", "Hook B", "Hook C"]
    assert view.state["cover"] == {
        "prompt": "Studio kecil.",
        "overlay_text": "Tiga langkah",
    }
    assert view.state["seo"]["hashtags"] == ["#aitools", "#produktivitas"]
    assert view.state["script"][0]["beat"] == "hook"


def test_checks_keep_model_findings_and_do_not_touch_status():
    from content_pipeline.nodes.checks import checks_node

    state = {
        "outline": BEATS,
        "seo": {"title": "T", "caption": "pendek", "hashtags": ["#a"]},
        "qa": {
            "blocking_issues": [
                {"stage": "qa", "message": "klaim tidak didukung"},
            ]
        },
        "status": "awaiting_publish",
    }

    result = checks_node(state)

    assert result["qa"]["blocking_issues"] == [
        {"stage": "qa", "message": "klaim tidak didukung"}
    ]
    assert "status" not in result


def test_checks_replace_their_own_findings_on_a_second_run():
    from content_pipeline.nodes.checks import checks_node

    state = {
        "outline": BEATS,
        "seo": {"title": "T", "caption": "pendek", "hashtags": ["#a"]},
        "qa": {
            "blocking_issues": [
                {"stage": "seo", "code": "caption_too_long", "message": "lama"},
                {"stage": "qa", "message": "temuan model"},
            ]
        },
    }

    issues = checks_node(state)["qa"]["blocking_issues"]

    assert [issue.get("stage") for issue in issues] == ["qa"]
