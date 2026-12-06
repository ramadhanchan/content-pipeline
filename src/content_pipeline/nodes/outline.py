from ..context import Section
from ..errors import PipelineError
from ..prompts import OUTLINE_SYSTEM
from ..stages import Stage
from ..state import Beat, PipelineState
from ..text import decode_object


class OutlineOutputError(PipelineError):
    pass


def parse_outline_output(content: str) -> tuple[str, list[Beat]]:
    data = decode_object(content, error=OutlineOutputError, label="outline")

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


def _update(content: str, _state: PipelineState) -> dict[str, object]:
    angle, beats = parse_outline_output(content)
    return {"angle": angle, "outline": beats, "status": "awaiting_outline"}


OUTLINE_STAGE = Stage(
    name="outline",
    system_prompt=OUTLINE_SYSTEM,
    sections=(
        Section.BRIEF,
        Section.RESEARCH,
        Section.CLAIMS,
        Section.OUTLINE_FEEDBACK,
    ),
    update=_update,
)
