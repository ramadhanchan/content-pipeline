import argparse
import json
import sys
from contextlib import contextmanager
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

from .brandvoice import BrandVoiceMissing
from .config import ConfigError, Settings
from .models import build_models
from .nodes.research import ResearchOutputError
from .service import ThreadNotFound, read_thread, start_episode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="content_pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Mulai Episode baru")
    run.add_argument("--topic", required=True, help="Topik Episode")
    run.add_argument("--brief", help="Berkas berisi catatan/link pendukung")

    show = subparsers.add_parser("show", help="Tampilkan state sebuah Thread")
    show.add_argument("--thread", required=True, help="Id Thread")

    return parser


def _compose_brief(args: argparse.Namespace) -> str:
    parts = [args.topic.strip()]
    if args.brief:
        parts.append(Path(args.brief).read_text(encoding="utf-8").strip())
    parts = [part for part in parts if part]
    if not parts:
        raise ConfigError("Topik tidak boleh kosong")
    return "\n\n".join(parts)


@contextmanager
def _checkpointer(settings: Settings):
    settings.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    with SqliteSaver.from_conn_string(str(settings.checkpoint_path)) as saver:
        yield saver


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        settings = Settings.from_env()
        if args.command == "run":
            brief = _compose_brief(args)
            with _checkpointer(settings) as checkpointer:
                run = start_episode(
                    settings=settings,
                    models=build_models(settings),
                    checkpointer=checkpointer,
                    brief=brief,
                )
            print(f"thread: {run.thread_id}")
            print(f"status: {run.status}")
            return 0

        with _checkpointer(settings) as checkpointer:
            view = read_thread(checkpointer=checkpointer, thread_id=args.thread)
        print(json.dumps(view.state, ensure_ascii=False, indent=2))
        return 0
    except (
        ConfigError,
        BrandVoiceMissing,
        ThreadNotFound,
        ResearchOutputError,
        OSError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
