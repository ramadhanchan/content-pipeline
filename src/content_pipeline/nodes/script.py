from ..context import Section
from ..errors import PipelineError
from ..prompts import SCRIPT_SYSTEM
from ..stages import Stage
from ..state import Beat, BeatScript, PipelineState
from ..text import beat_key, decode_object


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


def _update(content: str, state: PipelineState) -> dict[str, object]:
    units = parse_script_output(content, state.get("outline") or [])
    return {"script": units, "status": "running"}


SCRIPT_STAGE = Stage(
    name="script",
    system_prompt=SCRIPT_SYSTEM,
    sections=(
        Section.ANGLE,
        Section.BEATS,
        Section.RESEARCH,
        Section.OUTLINE_FEEDBACK,
        Section.QA_FINDINGS,
    ),
    update=_update,
)
