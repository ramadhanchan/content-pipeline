from collections.abc import Callable
from typing import Any

from langgraph.graph.state import CompiledStateGraph

from ..agents import ask_agent
from ..context import Section, render_context
from ..qa import parse_qa_output, resolve_qa
from ..state import PipelineState


def _task_text(state: PipelineState) -> str:
    return render_context(
        state,
        (
            Section.ANGLE,
            Section.BEATS,
            Section.RESEARCH_CLAIMS,
            Section.SCRIPT,
            Section.HOOKS,
            Section.COVER,
            Section.SEO,
            Section.BLOCKING_ISSUES,
        ),
    )


def make_qa_node(
    agent: CompiledStateGraph[Any, Any, Any, Any],
) -> Callable[[PipelineState], dict[str, object]]:
    def qa(state: PipelineState) -> dict[str, object]:
        report = parse_qa_output(
            ask_agent(agent, _task_text(state)), state.get("outline") or []
        )
        outcome = resolve_qa(state, report)
        return {
            "qa": outcome.qa,
            "script": outcome.script,
            "qa_retry_count": outcome.retry_count,
            "status": outcome.status,
        }

    return qa
