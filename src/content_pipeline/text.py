import json
import re

from .errors import PipelineError
from .state import Beat, Issue

_DURATION_SUFFIX = re.compile(r"\s*\(\s*\d+\s*(?:s|detik)?\s*\)\s*$")


def beat_key(label: str) -> str:
    return _DURATION_SUFFIX.sub("", label.strip()).strip().lower()


def beat_lines(beats: list[Beat]) -> list[str]:
    return [
        f"- Label: {beat['label']} | Durasi: {beat['seconds']}s | Tujuan: {beat['purpose']}"
        for beat in beats
    ]


def issue_lines(issues: list[Issue]) -> list[str]:
    return [f"- [{issue['stage']}] {issue['message']}" for issue in issues]


def as_text(content: object) -> str:
    if isinstance(content, str):
        return content
    return json.dumps(content, ensure_ascii=False)


def decode_object(
    content: str, *, error: type[PipelineError], label: str
) -> dict:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise error(f"Jawaban {label} bukan JSON yang valid: {content[:200]!r}") from exc
    if not isinstance(data, dict):
        raise error(f"Jawaban {label} bukan objek: {content[:200]!r}")
    return data
