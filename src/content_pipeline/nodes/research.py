from collections.abc import Callable
from typing import Any, cast

from langgraph.graph.state import CompiledStateGraph

from ..agents import ask_agent
from ..errors import PipelineError
from ..state import CLAIM_STATUSES, Claim, ClaimStatus, PipelineState
from ..text import decode_object


class ResearchOutputError(PipelineError):
    pass


def _normalize_status(value: object) -> ClaimStatus:
    if value in CLAIM_STATUSES:
        return cast(ClaimStatus, value)
    return "perlu_verifikasi"


def parse_research_output(content: str) -> tuple[str, list[Claim]]:
    data = decode_object(content, error=ResearchOutputError, label="riset")
    if "research_notes" not in data:
        raise ResearchOutputError(
            f"Jawaban riset tidak memuat research_notes: {content[:200]!r}"
        )

    raw_claims = data.get("claims", [])
    if not isinstance(raw_claims, list):
        raise ResearchOutputError(
            f"Jawaban riset memuat claims yang bukan array: {content[:200]!r}"
        )

    claims: list[Claim] = []
    for item in raw_claims:
        if not isinstance(item, dict):
            raise ResearchOutputError(
                f"Butir claims riset bukan objek: {content[:200]!r}"
            )
        claims.append(
            {
                "text": str(item.get("text", "")),
                "status": _normalize_status(item.get("status")),
                "note": str(item.get("note", "")),
            }
        )
    return str(data["research_notes"]), claims


def make_research_node(
    agent: CompiledStateGraph[Any, Any, Any, Any],
) -> Callable[[PipelineState], dict[str, object]]:
    def research(state: PipelineState) -> dict[str, object]:
        notes, claims = parse_research_output(ask_agent(agent, state["brief"]))
        return {"research_notes": notes, "claims": claims, "status": "running"}

    return research
