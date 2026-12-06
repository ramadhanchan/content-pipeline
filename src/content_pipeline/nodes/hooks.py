from ..context import Section
from ..errors import PipelineError
from ..prompts import HOOKS_SYSTEM
from ..stages import Stage
from ..state import PipelineState
from ..text import decode_object

HOOK_VARIANTS = 3


class HooksOutputError(PipelineError):
    pass


def parse_hooks_output(content: str) -> list[str]:
    data = decode_object(content, error=HooksOutputError, label="hook")

    raw_hooks = data.get("hooks")
    if not isinstance(raw_hooks, list) or len(raw_hooks) != HOOK_VARIANTS:
        raise HooksOutputError(f"Jawaban hook harus memuat {HOOK_VARIANTS} varian.")

    hooks = []
    for item in raw_hooks:
        if not isinstance(item, str) or not item.strip():
            raise HooksOutputError("Setiap varian hook harus berupa teks tidak kosong.")
        hooks.append(item.strip())
    return hooks


def _update(content: str, _state: PipelineState) -> dict[str, object]:
    return {"hooks": parse_hooks_output(content)}


HOOKS_STAGE = Stage(
    name="hooks",
    system_prompt=HOOKS_SYSTEM,
    sections=(Section.ANGLE, Section.SCRIPT),
    update=_update,
)
