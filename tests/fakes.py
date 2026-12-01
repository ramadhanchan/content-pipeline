import json
from typing import ClassVar, Iterable

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class FakeToolCallingModel(GenericFakeChatModel):
    seen: ClassVar[list] = []

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        type(self).seen.append(list(messages))
        return super()._generate(messages, stop, run_manager, **kwargs)


def scripted(messages: Iterable) -> FakeToolCallingModel:
    FakeToolCallingModel.seen = []
    return FakeToolCallingModel(messages=iter(list(messages)))


def tool_call(name: str, args: dict, call_id: str = "call_1") -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}],
    )


def research_answer(notes: str, claims: list[dict] | None = None) -> AIMessage:
    return AIMessage(
        content=json.dumps(
            {"research_notes": notes, "claims": claims or []}, ensure_ascii=False
        )
    )
