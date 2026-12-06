from collections.abc import Callable
from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from .brandvoice import with_brand_voice
from .context import Section, render_context
from .state import PipelineState
from .text import as_text

Update = Callable[[str, PipelineState], dict[str, object]]


@dataclass(frozen=True)
class Stage:
    name: str
    system_prompt: str
    sections: tuple[Section, ...]
    update: Update


def make_stage_node(
    stage: Stage, model: BaseChatModel, brand_voice: str
) -> Callable[[PipelineState], dict[str, object]]:
    system_prompt = with_brand_voice(stage.system_prompt, brand_voice)

    def node(state: PipelineState) -> dict[str, object]:
        response = model.invoke(
            [
                SystemMessage(system_prompt),
                HumanMessage(render_context(state, stage.sections)),
            ]
        )
        return stage.update(as_text(response.content), state)

    return node
