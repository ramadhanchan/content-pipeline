from ..context import Section
from ..errors import PipelineError
from ..prompts import COVER_SYSTEM
from ..stages import Stage
from ..state import PipelineState
from ..text import decode_object

MAX_OVERLAY_WORDS = 5


class CoverOutputError(PipelineError):
    pass


def parse_cover_output(content: str) -> dict[str, str]:
    data = decode_object(content, error=CoverOutputError, label="cover")

    prompt = data.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise CoverOutputError("Jawaban cover tidak memuat prompt visual.")

    overlay = data.get("overlay_text")
    if not isinstance(overlay, str) or not overlay.strip():
        raise CoverOutputError("Jawaban cover tidak memuat teks overlay.")
    if len(overlay.split()) > MAX_OVERLAY_WORDS:
        raise CoverOutputError(
            f"Teks overlay melebihi {MAX_OVERLAY_WORDS} kata: {overlay!r}"
        )

    return {"prompt": prompt.strip(), "overlay_text": overlay.strip()}


def _update(content: str, _state: PipelineState) -> dict[str, object]:
    return {"cover": parse_cover_output(content)}


COVER_STAGE = Stage(
    name="cover",
    system_prompt=COVER_SYSTEM,
    sections=(Section.ANGLE, Section.SELECTED_HOOK),
    update=_update,
)
