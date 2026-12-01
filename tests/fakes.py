from dataclasses import dataclass
from typing import Iterable

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from pydantic import PrivateAttr

from content_pipeline.models import Models

NODE_FIELDS = ("research", "fact_checker", "outline", "script")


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
    fakes: dict[str, FakeToolCallingModel]

    def seen(self, node: str) -> list:
        return self.fakes[node].seen


def scripted_models(**scripts: Iterable[AIMessage]) -> ScriptedModels:
    fakes = {
        node: FakeToolCallingModel(messages=iter(list(scripts.get(node, []))))
        for node in NODE_FIELDS
    }
    return ScriptedModels(models=Models(**fakes), fakes=fakes)


def tool_call(name: str, args: dict, call_id: str = "call_1") -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}],
    )


def json_payload(data: dict) -> str:
    import json

    return json.dumps(data, ensure_ascii=False)


def research_answer(notes: str, claims: list[dict] | None = None) -> AIMessage:
    return AIMessage(
        content=json_payload({"research_notes": notes, "claims": claims or []})
    )


BEATS = [
    {"label": "hook", "purpose": "menahan penonton", "seconds": 3},
    {"label": "isi", "purpose": "menjelaskan cara", "seconds": 45},
]


def outline_answer(angle: str = "Angle pertama", beats: list[dict] | None = None) -> AIMessage:
    return AIMessage(
        content=json_payload({"angle": angle, "beats": beats or BEATS})
    )


SCRIPT_UNITS = [
    {"beat": "hook", "vo": "Narasi pembuka.", "on_screen": "Buka"},
    {"beat": "isi", "vo": "Narasi isi.", "on_screen": "Isi"},
]


def script_answer(units: list[dict] | None = None) -> AIMessage:
    return AIMessage(
        content=json_payload({"script": units if units is not None else SCRIPT_UNITS})
    )
