import json
from typing import Callable

from langchain_core.messages import HumanMessage, SystemMessage

from ..brandvoice import with_brand_voice
from ..errors import PipelineError
from ..prompts import SCRIPT_SYSTEM
from ..state import Beat, BeatScript, PipelineState
from ..text import as_text


class ScriptOutputError(PipelineError):
    pass


def parse_script_output(content: str, outline: list[Beat]) -> list[BeatScript]:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ScriptOutputError(
            f"Jawaban script bukan JSON yang valid: {content[:200]!r}"
        ) from exc
    if not isinstance(data, dict):
        raise ScriptOutputError(f"Jawaban script bukan objek: {content[:200]!r}")

    raw_segments = data.get("segments")
    if not isinstance(raw_segments, list) or not raw_segments:
        raise ScriptOutputError("Jawaban script tidak memuat segments.")
    if len(raw_segments) != len(outline):
        raise ScriptOutputError(
            f"Jumlah segmen ({len(raw_segments)}) tidak sama dengan jumlah Beat ({len(outline)})."
        )

    segments: list[BeatScript] = []
    for index, item in enumerate(raw_segments):
        if not isinstance(item, dict):
            raise ScriptOutputError("Butir segments bukan objek.")
        expected = outline[index]["label"]
        label = str(item.get("beat", "")).strip()
        if label.lower() != expected.strip().lower():
            raise ScriptOutputError(
                f"Segmen {index + 1} menunjuk Beat {label!r}, seharusnya {expected!r}."
            )
        vo = str(item.get("vo", "")).strip()
        on_screen = str(item.get("on_screen", "")).strip()
        if not vo:
            raise ScriptOutputError(f"Segmen {index + 1} tidak memuat narasi.")
        if not on_screen:
            raise ScriptOutputError(f"Segmen {index + 1} tidak memuat teks layar.")
        segments.append({"beat": expected, "vo": vo, "on_screen": on_screen})

    return segments


def _task_text(state: PipelineState) -> str:
    beats = state.get("outline") or []
    sections = [
        f"Angle:\n{state.get('angle', '')}",
        "Beat:\n"
        + "\n".join(
            f"- {beat['label']} ({beat['seconds']}s): {beat['purpose']}" for beat in beats
        ),
    ]
    if state.get("research_notes"):
        sections.append(f"Catatan riset:\n{state['research_notes']}")
    feedback = (state.get("gate1") or {}).get("feedback") or []
    if feedback:
        sections.append(
            "Catatan perbaikan dari manusia:\n"
            + "\n".join(f"- {item}" for item in feedback)
        )
    return "\n\n".join(sections)


def make_script_node(model, brand_voice: str) -> Callable[[PipelineState], dict]:
    system_prompt = with_brand_voice(SCRIPT_SYSTEM, brand_voice)

    def script(state: PipelineState) -> dict:
        response = model.invoke(
            [SystemMessage(system_prompt), HumanMessage(_task_text(state))]
        )
        segments = parse_script_output(
            as_text(response.content), state.get("outline") or []
        )
        return {"script": segments, "status": "running"}

    return script
