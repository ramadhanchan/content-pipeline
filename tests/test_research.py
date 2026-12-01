import json

import pytest
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from content_pipeline.models import Models
from content_pipeline.nodes.research import ResearchOutputError, parse_research_output
from content_pipeline.prompts import CLASSIFY_SYSTEM, EXTRACT_SYSTEM
from content_pipeline.service import (
    ThreadNotFound,
    read_thread,
    start_episode,
)
from tests.fakes import FakeToolCallingModel, research_answer, scripted, tool_call

BRIEF = "Riset tool transkrip rapat"
CLAIMS = json.dumps(["klaim A", "klaim D"])
VERDICTS = json.dumps(
    [
        {"claim": "klaim A", "status": "didukung", "note": "ada di brief"},
        {"claim": "klaim D", "status": "bertentangan", "note": "tidak ada"},
    ],
    ensure_ascii=False,
)
TASK_CALL = tool_call(
    "task",
    {"subagent_type": "fact_checker", "description": "Verifikasi klaim A dan D"},
    "call_task",
)


def run_episode(settings, messages):
    model = scripted(messages)
    checkpointer = InMemorySaver()
    run = start_episode(
        settings=settings,
        models=Models(default=model, strong=model),
        checkpointer=checkpointer,
        brief=BRIEF,
    )
    return read_thread(checkpointer=checkpointer, thread_id=run.thread_id)


def system_prompts() -> list:
    return [messages[0].content for messages in FakeToolCallingModel.seen]


def tool_results() -> list:
    return [
        message.content
        for messages in FakeToolCallingModel.seen
        for message in messages
        if isinstance(message, ToolMessage)
    ]


def test_research_writes_notes_and_claims(settings):
    view = run_episode(
        settings,
        [
            tool_call("read_brief", {}, "call_read"),
            TASK_CALL,
            AIMessage(CLAIMS),
            AIMessage(VERDICTS),
            research_answer(
                "Catatan riset tentang transkrip.",
                [
                    {"text": "klaim A", "status": "didukung", "note": "ada di brief"},
                    {"text": "klaim D", "status": "bertentangan", "note": "tidak ada"},
                ],
            ),
        ],
    )

    assert view.status == "running"
    assert view.state["research_notes"] == "Catatan riset tentang transkrip."
    assert [claim["status"] for claim in view.state["claims"]] == [
        "didukung",
        "bertentangan",
    ]


def test_research_reads_brief_through_its_tool(settings):
    run_episode(settings, [tool_call("read_brief", {}, "call_read"), research_answer("Catatan.")])

    assert BRIEF in tool_results()


def test_brand_voice_reaches_the_research_prompt(settings):
    run_episode(settings, [research_answer("Catatan.")])

    assert "Bicara langsung, tanpa klaim berlebihan." in system_prompts()[0]


def test_fact_checker_runs_and_reports_back_to_research(settings):
    run_episode(
        settings,
        [TASK_CALL, AIMessage(CLAIMS), AIMessage(VERDICTS), research_answer("Catatan.")],
    )

    assert EXTRACT_SYSTEM in system_prompts()
    assert CLASSIFY_SYSTEM in system_prompts()
    assert any("bertentangan" in result for result in tool_results())


def test_unparseable_verdict_is_reported_as_needs_verification(settings):
    run_episode(
        settings,
        [TASK_CALL, AIMessage(CLAIMS), AIMessage("bukan json"), research_answer("Catatan.")],
    )

    reported = [result for result in tool_results() if "tidak bisa diparse" in result]
    assert reported
    assert json.loads(reported[0])[0]["status"] == "perlu_verifikasi"


def test_unknown_claim_status_is_normalized():
    notes, claims = parse_research_output(
        json.dumps(
            {"research_notes": "n", "claims": [{"text": "x", "status": "mungkin"}]}
        )
    )

    assert notes == "n"
    assert claims[0]["status"] == "perlu_verifikasi"


def test_answer_without_notes_is_rejected():
    with pytest.raises(ResearchOutputError):
        parse_research_output("bukan json")


def test_thread_without_status_is_not_found(settings):
    with pytest.raises(ThreadNotFound):
        read_thread(checkpointer=InMemorySaver(), thread_id="tidak-ada")
