from content_pipeline.qa import (
    MAX_QA_RETRIES,
    apply_style_revisions,
    final_status,
    merge_deterministic,
    resolve_qa,
    route_after_finalize,
    route_after_qa,
)

DETERMINISTIC = {
    "stage": "seo",
    "code": "caption_too_long",
    "message": "Caption terlalu panjang.",
}
MODEL_ISSUE = {"stage": "script", "message": "Klaim tidak didukung riset."}
BEAT = {"label": "isi", "purpose": "menjelaskan", "seconds": 5}


def report(*, blocking=None, revised=None):
    return {
        "blocking_issues": blocking or [],
        "advisory_issues": [],
        "revised_beats": revised or [],
    }


def test_merge_deterministic_replaces_its_own_findings_and_keeps_model_ones():
    state = {
        "qa": {"blocking_issues": [DETERMINISTIC, MODEL_ISSUE]},
    }

    merged = merge_deterministic(state, [DETERMINISTIC])

    assert merged["blocking_issues"] == [MODEL_ISSUE, DETERMINISTIC]


def test_resolve_qa_applies_revisions_and_passes():
    state = {
        "script": [
            {"beat": "hook", "vo": "pembuka", "on_screen": "Buka"},
            {"beat": "isi", "vo": "lama", "on_screen": "Isi"},
        ],
        "outline": [BEAT],
    }

    outcome = resolve_qa(
        state,
        report(
            revised=[{"beat": "isi", "vo": "baru", "on_screen": "Isi baru"}]
        ),
    )

    assert outcome.status == "running"
    assert outcome.retry_count == 0
    assert outcome.script[1]["vo"] == "baru"


def test_resolve_qa_retries_once_then_needs_revision():
    state = {"script": [], "qa_retry_count": 0}
    first = resolve_qa(state, report(blocking=[MODEL_ISSUE]))
    assert first.status == "running"
    assert first.retry_count == 1

    second = resolve_qa({**state, "qa_retry_count": MAX_QA_RETRIES}, report(blocking=[MODEL_ISSUE]))
    assert second.status == "needs_revision"
    assert second.retry_count == MAX_QA_RETRIES


def test_resolve_qa_keeps_deterministic_issues_across_a_clean_report():
    state = {"qa": {"blocking_issues": [DETERMINISTIC]}}

    outcome = resolve_qa(state, report())

    assert outcome.qa["blocking_issues"] == [DETERMINISTIC]


def test_final_status_depends_on_blocking_issues():
    assert final_status({"qa": {"blocking_issues": []}}) == "awaiting_publish"
    assert final_status({"qa": {"blocking_issues": [MODEL_ISSUE]}}) == "needs_revision"


def test_routes_follow_the_outcome():
    assert route_after_qa({"qa": {"blocking_issues": []}}) == "finalize"
    assert route_after_qa(
        {"qa": {"blocking_issues": [MODEL_ISSUE]}, "status": "needs_revision"}
    ) == "finalize"
    assert route_after_qa(
        {"qa": {"blocking_issues": [MODEL_ISSUE]}, "status": "running"}
    ) == "script"
    assert route_after_finalize({"status": "awaiting_publish"}) == "publish"
    assert route_after_finalize({"status": "needs_revision"}) == "end"


def test_apply_style_revisions_is_idempotent():
    script = [{"beat": "isi", "vo": "baru", "on_screen": "Isi"}]
    revised = [{"beat": "isi", "vo": "baru", "on_screen": "Isi"}]

    assert apply_style_revisions(script, revised) == script
    assert apply_style_revisions(script, []) == script
