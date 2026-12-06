from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from langchain_core.messages import BaseMessage, ToolMessage, get_notification_metadata
from langchain_core.tools import BaseTool, tool

from .checks import MAX_CAPTION_CHARS
from .errors import PipelineError

PUBLISH_DIRNAME = "publish"
PUBLISH_FILENAME = "episode.md"
PUBLISH_RESULT_PREFIX = "published:"
HITL_SOURCE = "hitl_interrupt_decision"


@dataclass(frozen=True)
class Published:
    path: str


@dataclass(frozen=True)
class Rejected:
    pass


PublishOutcome = Published | Rejected


def _required_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} tidak boleh kosong.")
    return value.strip()


def validate_publish_args(args: Mapping[str, object]) -> dict[str, str]:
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


def _is_rejection(message: ToolMessage) -> bool:
    metadata = get_notification_metadata(message)
    if metadata is None or metadata["source"] != HITL_SOURCE:
        return False
    return (metadata.get("data") or {}).get("decision") == "reject"


def read_publish_outcome(messages: Sequence[BaseMessage]) -> PublishOutcome:
    for message in reversed(messages):
        if not isinstance(message, ToolMessage) or message.name != "publish_episode":
            continue
        if _is_rejection(message):
            return Rejected()
        if message.status == "success":
            path = parse_publish_result(str(message.content))
            if path is not None:
                return Published(path)
    raise PipelineError("publish_episode tidak menghasilkan hasil yang dikenali")
