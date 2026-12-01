from typing import Callable

from langchain_core.messages import HumanMessage, SystemMessage

from ..brandvoice import with_brand_voice
from ..errors import PipelineError
from ..prompts import HOOKS_SYSTEM
from ..state import PipelineState
from ..text import as_text, decode_object
from .common import feedback_section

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


def _task_text(state: PipelineState) -> str:
    script = state.get("script") or []
    sections = [
        f"Angle:\n{state.get('angle', '')}",
        "Script:\n"
        + "\n".join(
            f"- {unit['beat']}: {unit['vo']} (teks layar: {unit['on_screen']})"
            for unit in script
        ),
    ]
    feedback = feedback_section(state)
    if feedback:
        sections.append(feedback)
    return "\n\n".join(sections)


def make_hooks_node(model, brand_voice: str) -> Callable[[PipelineState], dict]:
    system_prompt = with_brand_voice(HOOKS_SYSTEM, brand_voice)

    def hooks(state: PipelineState) -> dict:
        response = model.invoke(
            [SystemMessage(system_prompt), HumanMessage(_task_text(state))]
        )
        return {"hooks": parse_hooks_output(as_text(response.content))}

    return hooks
