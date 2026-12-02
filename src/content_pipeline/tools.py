from pathlib import Path

from langchain_core.tools import BaseTool, tool

from .checks import MAX_CAPTION_CHARS

MAX_TITLE_CHARS = 120
PUBLISH_FILENAME = "episode.md"


def _validated_text(value: object, label: str, max_chars: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} tidak boleh kosong.")
    text = value.strip()
    if len(text) > max_chars:
        raise ValueError(f"{label} melebihi {max_chars} karakter.")
    return text


def validate_publish_args(args: dict) -> dict:
    return {
        "title": _validated_text(args.get("title"), "Judul", MAX_TITLE_CHARS),
        "caption": _validated_text(args.get("caption"), "Caption", MAX_CAPTION_CHARS),
    }


def make_publish_episode_tool(
    thread_dir: Path, executions: list[str] | None = None
) -> BaseTool:
    publish_dir = Path(thread_dir) / "publish"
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

        if executions is not None:
            executions.append(str(target))
        return str(target)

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
