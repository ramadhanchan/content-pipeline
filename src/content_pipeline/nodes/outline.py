import json
from typing import Callable

from langchain_core.messages import HumanMessage, SystemMessage

from ..brandvoice import with_brand_voice
from ..prompts import OUTLINE_SYSTEM
from ..errors import PipelineError
from ..state import Beat, PipelineState
from ..text import as_text


class OutlineOutputError(PipelineError):
    pass


def parse_outline_output(content: str) -> tuple[str, list[Beat]]:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise OutlineOutputError(
            f"Jawaban outline bukan JSON yang valid: {content[:200]!r}"
        ) from exc
    if not isinstance(data, dict):
        raise OutlineOutputError(f"Jawaban outline bukan objek: {content[:200]!r}")

    angle = data.get("angle")
    if not isinstance(angle, str) or not angle.strip():
        raise OutlineOutputError("Jawaban outline tidak memuat angle.")

    raw_beats = data.get("beats")
    if not isinstance(raw_beats, list) or not raw_beats:
        raise OutlineOutputError("Jawaban outline tidak memuat beats.")

    beats: list[Beat] = []
    for item in raw_beats:
        if not isinstance(item, dict):
            raise OutlineOutputError("Butir beats bukan objek.")
        seconds = item.get("seconds")
        if isinstance(seconds, bool) or not isinstance(seconds, int) or seconds <= 0:
            raise OutlineOutputError(f"Durasi beat tidak valid: {seconds!r}")
        beats.append(
            {
                "label": str(item.get("label", "")),
                "purpose": str(item.get("purpose", "")),
                "seconds": seconds,
            }
        )
    return angle.strip(), beats


def _task_text(state: PipelineState) -> str:
    sections = [f"Brief:\n{state['brief']}"]
    if state.get("research_notes"):
        sections.append(f"Catatan riset:\n{state['research_notes']}")
    claims = state.get("claims") or []
    if claims:
        lines = [
            f"- [{claim['status']}] {claim['text']} ({claim['note']})"
            for claim in claims
        ]
        sections.append("Klaim:\n" + "\n".join(lines))
    feedback = (state.get("gate1") or {}).get("feedback") or []
    if feedback:
        sections.append("Catatan perbaikan:\n" + "\n".join(f"- {item}" for item in feedback))
    return "\n\n".join(sections)


def make_outline_node(model, brand_voice: str) -> Callable[[PipelineState], dict]:
    system_prompt = with_brand_voice(OUTLINE_SYSTEM, brand_voice)

    def outline(state: PipelineState) -> dict:
        response = model.invoke(
            [SystemMessage(system_prompt), HumanMessage(_task_text(state))]
        )
        angle, beats = parse_outline_output(as_text(response.content))
        return {"angle": angle, "outline": beats, "status": "awaiting_outline"}

    return outline
