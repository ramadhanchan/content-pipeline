import json
from typing import Callable, cast

from ..errors import PipelineError
from ..state import CLAIM_STATUSES, Claim, ClaimStatus, PipelineState
from ..text import as_text


class ResearchOutputError(PipelineError):
    pass


def _normalize_status(value: object) -> ClaimStatus:
    if value in CLAIM_STATUSES:
        return cast(ClaimStatus, value)
    return "perlu_verifikasi"


def parse_research_output(content: str) -> tuple[str, list[Claim]]:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ResearchOutputError(
            f"Jawaban riset bukan JSON yang valid: {content[:200]!r}"
        ) from exc
    if not isinstance(data, dict) or "research_notes" not in data:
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


def make_research_node(agent) -> Callable[[PipelineState], dict]:
    def research(state: PipelineState) -> dict:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": state["brief"]}]}
        )
        notes, claims = parse_research_output(as_text(result["messages"][-1].content))
        return {"research_notes": notes, "claims": claims, "status": "running"}

    return research
