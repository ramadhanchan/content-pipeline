import json

import pytest
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from content_pipeline.nodes.research import ResearchOutputError, parse_research_output
from content_pipeline.prompts import CLASSIFY_SYSTEM, EXTRACT_SYSTEM
from content_pipeline.service import read_thread, start_episode
from tests.fakes import outline_answer, research_answer, scripted_models, tool_call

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
FINAL = research_answer(
    "Catatan riset tentang transkrip.",
    [
        {"text": "klaim A", "status": "didukung", "note": "ada di brief"},
        {"text": "klaim D", "status": "bertentangan", "note": "tidak ada"},
    ],
)


def run_episode(settings, *, research, fact_checker):
    scripted = scripted_models(
        research=research, fact_checker=fact_checker, outline=[outline_answer()]
    )
    checkpointer = InMemorySaver()
    run = start_episode(
        settings=settings,
        models=scripted.models,
        checkpointer=checkpointer,
        brief=BRIEF,
    )
    return read_thread(checkpointer=checkpointer, thread_id=run.thread_id), scripted


def tool_results(messages):
    return [message.content for message in messages if isinstance(message, ToolMessage)]


def test_research_writes_notes_and_claims(settings):
    view, _ = run_episode(
        settings,
        research=[tool_call("read_brief", {}, "call_read"), TASK_CALL, FINAL],
        fact_checker=[AIMessage(CLAIMS), AIMessage(VERDICTS)],
    )

    assert view.status == "awaiting_outline"
    assert view.state["research_notes"] == "Catatan riset tentang transkrip."
    assert [claim["status"] for claim in view.state["claims"]] == [
        "didukung",
        "bertentangan",
    ]


def test_research_reads_brief_through_its_tool(settings):
    _, scripted = run_episode(
        settings,
        research=[tool_call("read_brief", {}, "call_read"), research_answer("Catatan.")],
        fact_checker=[],
    )

    assert BRIEF in tool_results(scripted.seen('research')[1])


def test_brand_voice_reaches_the_research_prompt(settings):
    _, scripted = run_episode(
        settings, research=[research_answer("Catatan.")], fact_checker=[]
    )

    assert "Bicara langsung, tanpa klaim berlebihan." in scripted.seen('research')[0][
        0
    ].content


def test_fact_checker_runs_on_its_own_model_and_reports_back(settings):
    _, scripted = run_episode(
        settings,
        research=[TASK_CALL, FINAL],
        fact_checker=[AIMessage(CLAIMS), AIMessage(VERDICTS)],
    )

    assert [messages[0].content for messages in scripted.seen('fact_checker')] == [
        EXTRACT_SYSTEM,
        CLASSIFY_SYSTEM,
    ]
    reported = tool_results(scripted.seen('research')[-1])
    assert any("bertentangan" in result for result in reported)


def test_unparseable_verdict_is_reported_as_needs_verification(settings):
    _, scripted = run_episode(
        settings,
        research=[TASK_CALL, research_answer("Catatan.")],
        fact_checker=[AIMessage(CLAIMS), AIMessage("bukan json")],
    )

    reported = [
        result
        for result in tool_results(scripted.seen('research')[-1])
        if "perlu_verifikasi" in result
    ]
    assert reported
    assert "tidak bisa diparse" in reported[0]


def test_unknown_claim_status_is_normalized():
    notes, claims = parse_research_output(
        json.dumps(
            {"research_notes": "n", "claims": [{"text": "x", "status": "mungkin"}]}
        )
    )

    assert notes == "n"
    assert claims[0]["status"] == "perlu_verifikasi"


def test_answer_that_is_not_json_is_rejected():
    with pytest.raises(ResearchOutputError):
        parse_research_output("bukan json")


def test_answer_without_research_notes_is_rejected():
    with pytest.raises(ResearchOutputError):
        parse_research_output(json.dumps({"claims": []}))


def test_answer_whose_claims_are_not_an_array_is_rejected():
    with pytest.raises(ResearchOutputError):
        parse_research_output(json.dumps({"research_notes": "n", "claims": "klaim A"}))
