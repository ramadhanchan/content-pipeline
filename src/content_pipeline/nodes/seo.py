from typing import Callable

from langchain_core.messages import HumanMessage, SystemMessage

from ..brandvoice import with_brand_voice
from ..errors import PipelineError
from ..prompts import SEO_SYSTEM
from ..state import PipelineState
from ..text import as_text, decode_object

SEO_FIELDS = ("title", "caption", "hashtags")


class SeoOutputError(PipelineError):
    pass


def parse_seo_output(content: str) -> dict:
    data = decode_object(content, error=SeoOutputError, label="seo")

    for field in ("title", "caption"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            raise SeoOutputError(f"Jawaban seo tidak memuat {field}.")
    hashtags = data.get("hashtags")
    if not isinstance(hashtags, list) or not hashtags:
        raise SeoOutputError("Jawaban seo tidak memuat hashtag.")
    for hashtag in hashtags:
        if not isinstance(hashtag, str) or not hashtag.strip():
            raise SeoOutputError("Setiap hashtag harus berupa teks tidak kosong.")

    return {
        "title": data["title"].strip(),
        "caption": data["caption"].strip(),
        "hashtags": [hashtag.strip() for hashtag in hashtags],
    }


def _task_text(state: PipelineState) -> str:
    hooks = state.get("hooks") or []
    return (
        f"Angle:\n{state.get('angle', '')}\n\n"
        f"Hook:\n" + "\n".join(f"- {hook}" for hook in hooks)
    )


def make_seo_node(model, brand_voice: str) -> Callable[[PipelineState], dict]:
    system_prompt = with_brand_voice(SEO_SYSTEM, brand_voice)

    def seo(state: PipelineState) -> dict:
        response = model.invoke(
            [SystemMessage(system_prompt), HumanMessage(_task_text(state))]
        )
        return {"seo": parse_seo_output(as_text(response.content))}

    return seo
