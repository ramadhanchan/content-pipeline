import json
import re

from .errors import PipelineError

_DURATION_SUFFIX = re.compile(r"\s*\(\s*\d+\s*(?:s|detik)?\s*\)\s*$")


def beat_key(label: str) -> str:
    return _DURATION_SUFFIX.sub("", label.strip()).strip().lower()


def as_text(content: object) -> str:
    if isinstance(content, str):
        return content
    return json.dumps(content, ensure_ascii=False)


def decode_object(
    content: str, *, error: type[PipelineError], label: str
) -> dict[str, object]:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise error(f"Jawaban {label} bukan JSON yang valid: {content[:200]!r}") from exc
    if not isinstance(data, dict):
        raise error(f"Jawaban {label} bukan objek: {content[:200]!r}")
    return data
