from dataclasses import dataclass
from typing import Iterable

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from pydantic import PrivateAttr

from content_pipeline.models import Models


class FakeToolCallingModel(GenericFakeChatModel):
    _seen: list = PrivateAttr(default_factory=list)

    @property
    def seen(self) -> list:
        return self._seen

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self._seen.append(list(messages))
        return super()._generate(messages, stop, run_manager, **kwargs)


@dataclass(frozen=True)
class ScriptedModels:
    models: Models
    default: FakeToolCallingModel
    strong: FakeToolCallingModel


def scripted_models(
    *, default: Iterable[AIMessage], strong: Iterable[AIMessage] = ()
) -> ScriptedModels:
    default_model = FakeToolCallingModel(messages=iter(list(default)))
    strong_model = FakeToolCallingModel(messages=iter(list(strong)))
    return ScriptedModels(
        models=Models(default=default_model, strong=strong_model),
        default=default_model,
        strong=strong_model,
    )


def tool_call(name: str, args: dict, call_id: str = "call_1") -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}],
    )


def research_answer(notes: str, claims: list[dict] | None = None) -> AIMessage:
    return AIMessage(
        content=json_payload({"research_notes": notes, "claims": claims or []})
    )


def json_payload(data: dict) -> str:
    import json

    return json.dumps(data, ensure_ascii=False)
