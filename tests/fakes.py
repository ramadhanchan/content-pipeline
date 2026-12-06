from collections.abc import Iterable
from dataclasses import dataclass, fields

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from pydantic import PrivateAttr

from content_pipeline.models import Models

NODE_FIELDS = tuple(field.name for field in fields(Models))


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
        content=json_payload({"angle": angle, "beats": BEATS if beats is None else beats})
    )


SCRIPT_UNITS = [
    {"beat": "hook", "vo": "Narasi pembuka.", "on_screen": "Buka"},
    {"beat": "isi", "vo": "Narasi isi.", "on_screen": "Isi"},
]


def script_answer(units: list[dict] | None = None) -> AIMessage:
    return AIMessage(
        content=json_payload({"script": units if units is not None else SCRIPT_UNITS})
    )


HOOKS = [
    "Kenapa transkrip rapat masih manual?",
    "Saya berhenti mencatat rapat sejak pakai ini.",
    "Tiga langkah transkrip otomatis.",
]


def hooks_answer(hooks: list[str] | None = None) -> AIMessage:
    return AIMessage(content=json_payload({"hooks": HOOKS if hooks is None else hooks}))


COVER = {"prompt": "Meja kerja rapi dengan laptop terbuka.", "overlay_text": "Rapat tanpa catatan"}


def cover_answer(cover: dict | None = None) -> AIMessage:
    return AIMessage(content=json_payload(COVER if cover is None else cover))


def seo_answer(seo: dict | None = None) -> AIMessage:
    payload = seo if seo is not None else {
        "title": "Transkrip rapat otomatis",
        "caption": "Coba alur ini untuk transkrip rapat.",
        "hashtags": ["#aitools", "#produktivitas"],
    }
    return AIMessage(content=json_payload(payload))


def publish_call(
    title: str = "Transkrip rapat otomatis",
    caption: str = "Coba alur ini untuk transkrip rapat.",
    call_id: str = "call_publish",
) -> AIMessage:
    return tool_call(
        "publish_episode", {"title": title, "caption": caption}, call_id
    )


def qa_answer(report: dict | None = None) -> AIMessage:
    payload = {
        "blocking_issues": [],
        "advisory_issues": [],
        "revised_beats": [],
    }
    payload.update(report or {})
    return AIMessage(content=json_payload(payload))
