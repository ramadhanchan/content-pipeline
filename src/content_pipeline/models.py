from dataclasses import dataclass

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from .config import Settings


@dataclass(frozen=True)
class Models:
    research: BaseChatModel
    fact_checker: BaseChatModel
    outline: BaseChatModel
    script: BaseChatModel
    hooks: BaseChatModel
    cover: BaseChatModel
    seo: BaseChatModel
    qa: BaseChatModel
    style_editor: BaseChatModel
    publish: BaseChatModel


def build_models(settings: Settings) -> Models:
    return Models(
        research=init_chat_model(settings.model),
        fact_checker=init_chat_model(settings.strong_model),
        outline=init_chat_model(settings.strong_model),
        script=init_chat_model(settings.strong_model),
        hooks=init_chat_model(settings.model),
        cover=init_chat_model(settings.model),
        seo=init_chat_model(settings.model),
        qa=init_chat_model(settings.strong_model),
        style_editor=init_chat_model(settings.strong_model),
        publish=init_chat_model(settings.model),
    )
