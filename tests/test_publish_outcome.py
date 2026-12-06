import pytest
from langchain_core.messages import AIMessage, ToolMessage, add_notification_metadata

from content_pipeline.errors import PipelineError
from content_pipeline.publish import Published, Rejected, read_publish_outcome


def success(content: str = "published:/w/episode.md") -> ToolMessage:
    return ToolMessage(
        content=content,
        name="publish_episode",
        tool_call_id="call_publish",
    )


def rejection(content: str = "User rejected the tool call for `publish_episode`.") -> ToolMessage:
    return add_notification_metadata(
        ToolMessage(
            content=content,
            name="publish_episode",
            tool_call_id="call_publish",
            status="error",
        ),
        source="hitl_interrupt_decision",
        data={"decision": "reject"},
    )


def test_a_successful_publish_returns_its_path():
    assert read_publish_outcome([success()]) == Published("/w/episode.md")


def test_an_edit_notice_before_the_marker_is_tolerated():
    message = success(
        "Note: a reviewer replaced this call.\n\nTool response:\npublished:/w/episode.md"
    )

    assert read_publish_outcome([message]) == Published("/w/episode.md")


def test_a_rejection_is_read_from_the_notification_metadata():
    assert read_publish_outcome([rejection()]) == Rejected()


def test_rejection_detection_does_not_depend_on_the_content_text():
    assert read_publish_outcome([rejection("ditolak")]) == Rejected()


def test_a_plain_tool_error_is_not_a_rejection():
    error = ToolMessage(
        content="Caption melebihi 300 karakter.",
        name="publish_episode",
        tool_call_id="call_publish",
        status="error",
    )

    with pytest.raises(PipelineError):
        read_publish_outcome([error])


def test_a_trace_without_a_publish_call_is_rejected_as_unknown():
    with pytest.raises(PipelineError):
        read_publish_outcome([AIMessage(content="Selesai.")])


def test_other_tools_are_ignored():
    other = ToolMessage(
        content="published:/w/episode.md",
        name="read_brief",
        tool_call_id="call_brief",
    )

    with pytest.raises(PipelineError):
        read_publish_outcome([other])
