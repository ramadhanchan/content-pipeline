from pathlib import Path

from langchain_core.tools import BaseTool, tool

from .checks import MAX_CAPTION_CHARS

PUBLISH_DIRNAME = "publish"
PUBLISH_FILENAME = "episode.md"
PUBLISH_RESULT_PREFIX = "published:"


def _required_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} tidak boleh kosong.")
    return value.strip()


def validate_publish_args(args: dict) -> dict:
    caption = _required_text(args.get("caption"), "Caption")
    if len(caption) > MAX_CAPTION_CHARS:
        raise ValueError(f"Caption melebihi {MAX_CAPTION_CHARS} karakter.")
    return {"title": _required_text(args.get("title"), "Judul"), "caption": caption}


def parse_publish_result(content: str) -> str | None:
    index = content.rfind(PUBLISH_RESULT_PREFIX)
    if index == -1:
        return None
    return content[index + len(PUBLISH_RESULT_PREFIX) :].strip()


def make_publish_episode_tool(thread_dir: Path) -> BaseTool:
    publish_dir = Path(thread_dir) / PUBLISH_DIRNAME
    target = publish_dir / PUBLISH_FILENAME

    @tool(
        "publish_episode",
        description=(
            "Tulis Episode yang sudah disetujui ke folder publish milik Thread ini. "
            "Panggil sekali dengan judul dan caption final setelah Paket ditinjau manusia."
        ),
    )
    def publish_episode(title: str, caption: str) -> str:
        validated = validate_publish_args({"title": title, "caption": caption})

        if not target.is_file():
            publish_dir.mkdir(parents=True, exist_ok=True)
            target.write_text(
                f"# {validated['title']}\n\n{validated['caption']}\n",
                encoding="utf-8",
            )

        return f"{PUBLISH_RESULT_PREFIX}{target}"

    return publish_episode


def make_read_brief(brief: str) -> BaseTool:
    @tool(
        "read_brief",
        description=(
            "Baca isi Brief Episode ini secara utuh. Panggil sebelum merangkum, "
            "mengutip, atau menilai kelengkapan Brief."
        ),
    )
    def read_brief() -> str:
        return brief

    return read_brief
