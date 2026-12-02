from typing import Callable

from langchain_core.messages import HumanMessage, SystemMessage

from ..brandvoice import with_brand_voice
from ..errors import PipelineError
from ..prompts import SCRIPT_SYSTEM
from ..state import Beat, BeatScript, PipelineState
from ..text import as_text, beat_key, decode_object
from .common import feedback_section, qa_feedback_section


class ScriptOutputError(PipelineError):
    pass


def _required_text(value: object, message: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScriptOutputError(message)
    return value.strip()


def parse_script_output(content: str, outline: list[Beat]) -> list[BeatScript]:
    data = decode_object(content, error=ScriptOutputError, label="script")

    raw_script = data.get("script")
    if not isinstance(raw_script, list) or not raw_script:
        raise ScriptOutputError("Jawaban script tidak memuat script per Beat.")
    if len(raw_script) != len(outline):
        raise ScriptOutputError(
            f"Jumlah unit script ({len(raw_script)}) tidak sama dengan jumlah Beat ({len(outline)})."
        )

    units: list[BeatScript] = []
    for index, item in enumerate(raw_script):
        if not isinstance(item, dict):
            raise ScriptOutputError("Butir script bukan objek.")
        expected = outline[index]["label"]
        label = _required_text(item.get("beat"), f"Beat {index + 1} tanpa label.")
        if beat_key(label) != beat_key(expected):
            raise ScriptOutputError(
                f"Unit script {index + 1} menunjuk Beat {label!r}, seharusnya {expected!r}."
            )
        units.append(
            {
                "beat": expected,
                "vo": _required_text(item.get("vo"), f"Beat {index + 1} tanpa narasi."),
                "on_screen": _required_text(
                    item.get("on_screen"), f"Beat {index + 1} tanpa teks layar."
                ),
            }
        )

    return units


def _task_text(state: PipelineState) -> str:
    beats = state.get("outline") or []
    sections = [
        f"Angle:\n{state.get('angle', '')}",
        "Beat:\n"
        + "\n".join(
            f"- Label: {beat['label']} | Durasi: {beat['seconds']}s | Tujuan: {beat['purpose']}"
            for beat in beats
        ),
    ]
    if state.get("research_notes"):
        sections.append(f"Catatan riset:\n{state['research_notes']}")
    feedback = feedback_section(state)
    if feedback:
        sections.append(feedback)
    qa_feedback = qa_feedback_section(state)
    if qa_feedback:
        sections.append(qa_feedback)
    return "\n\n".join(sections)


def make_script_node(model, brand_voice: str) -> Callable[[PipelineState], dict]:
    system_prompt = with_brand_voice(SCRIPT_SYSTEM, brand_voice)

    def script(state: PipelineState) -> dict:
        response = model.invoke(
            [SystemMessage(system_prompt), HumanMessage(_task_text(state))]
        )
        units = parse_script_output(
            as_text(response.content), state.get("outline") or []
        )
        return {"script": units, "status": "running"}

    return script
