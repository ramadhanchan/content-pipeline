from ..context import Section
from ..errors import PipelineError
from ..prompts import SEO_SYSTEM
from ..stages import Stage
from ..state import PipelineState
from ..text import decode_object

SEO_FIELDS = ("title", "caption", "hashtags")


class SeoOutputError(PipelineError):
    pass


def parse_seo_output(content: str) -> dict[str, object]:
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
        "title": str(data["title"]).strip(),
        "caption": str(data["caption"]).strip(),
        "hashtags": [hashtag.strip() for hashtag in hashtags],
    }


def _update(content: str, _state: PipelineState) -> dict[str, object]:
    return {"seo": parse_seo_output(content)}


SEO_STAGE = Stage(
    name="seo",
    system_prompt=SEO_SYSTEM,
    sections=(Section.ANGLE, Section.HOOKS),
    update=_update,
)
