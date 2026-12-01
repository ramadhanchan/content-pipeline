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


def build_models(settings: Settings) -> Models:
    return Models(
        research=init_chat_model(settings.model),
        fact_checker=init_chat_model(settings.strong_model),
        outline=init_chat_model(settings.strong_model),
        script=init_chat_model(settings.strong_model),
    )
