from dataclasses import dataclass

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from .config import Settings


@dataclass(frozen=True)
class Models:
    default: BaseChatModel
    strong: BaseChatModel


def build_models(settings: Settings) -> Models:
    return Models(
        default=init_chat_model(settings.model),
        strong=init_chat_model(settings.strong_model),
    )
