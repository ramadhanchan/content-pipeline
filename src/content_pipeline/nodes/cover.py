from typing import Callable

from langchain_core.messages import HumanMessage, SystemMessage

from ..brandvoice import with_brand_voice
from ..errors import PipelineError
from ..prompts import COVER_SYSTEM
from ..state import PipelineState
from ..text import as_text, decode_object

MAX_OVERLAY_WORDS = 5


class CoverOutputError(PipelineError):
    pass


def parse_cover_output(content: str) -> dict:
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


def _task_text(state: PipelineState) -> str:
    return f"Angle:\n{state.get('angle', '')}\n\nHook terpilih:\n{(state.get('hooks') or [''])[0]}"


def make_cover_node(model, brand_voice: str) -> Callable[[PipelineState], dict]:
    system_prompt = with_brand_voice(COVER_SYSTEM, brand_voice)

    def cover(state: PipelineState) -> dict:
        response = model.invoke(
            [SystemMessage(system_prompt), HumanMessage(_task_text(state))]
        )
        return {"cover": parse_cover_output(as_text(response.content))}

    return cover
