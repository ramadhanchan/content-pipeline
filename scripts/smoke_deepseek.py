"""Smoke test manual terhadap API DeepSeek asli.

Bukan test otomatis: setiap node terstruktur dipanggil sekali dengan model asli,
lalu hasilnya divalidasi oleh parser node itu sendiri.

Panggilan API berbayar. Cetak rencana dulu tanpa memanggil API:

    uv run --env-file .env python scripts/smoke_deepseek.py --dry-run

Lanjutkan dengan kredit API setelah rencana sesuai:

    uv run --env-file .env python scripts/smoke_deepseek.py --yes
    uv run --env-file .env python scripts/smoke_deepseek.py --deep --yes
"""

import argparse
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from content_pipeline.agents import (
    build_publish_agent,
    build_qa_agent,
    build_research_agent,
)
from content_pipeline.brandvoice import load_brand_voice
from content_pipeline.config import Settings
from content_pipeline.errors import PipelineError
from content_pipeline.models import Models, build_models
from content_pipeline.nodes.checks import checks_node
from content_pipeline.nodes.cover import COVER_STAGE
from content_pipeline.nodes.hooks import HOOKS_STAGE
from content_pipeline.nodes.outline import OUTLINE_STAGE
from content_pipeline.nodes.publish import make_publish_node
from content_pipeline.nodes.qa import make_qa_node
from content_pipeline.nodes.research import make_research_node
from content_pipeline.nodes.script import SCRIPT_STAGE
from content_pipeline.nodes.seo import SEO_STAGE
from content_pipeline.publish import make_publish_episode_tool
from content_pipeline.stages import make_stage_node


class Recorder:
    """Delegasikan model asli sambil menyimpan respons terakhir."""

    def __init__(self, model):
        self.model = model
        self.last = None

    def invoke(self, *args, **kwargs):
        self.last = self.model.invoke(*args, **kwargs)
        return self.last

    def __getattr__(self, name):
        return getattr(self.model, name)


def _summary(name: str, state: dict) -> str:
    if name == "outline":
        return f"angle={state['angle']!r} beats={len(state['outline'])}"
    if name == "script":
        return f"units={len(state['script'])}"
    if name == "hooks":
        return f"variants={len(state['hooks'])}"
    if name == "cover":
        return f"overlay_words={len(state['cover']['overlay_text'].split())}"
    if name == "seo":
        return f"hashtags={len(state['seo']['hashtags'])}"
    if name == "checks":
        return f"blocking={len(state['qa']['blocking_issues'])}"
    if name == "research":
        return f"claims={len(state['claims'])}"
    if name == "qa":
        qa = state["qa"]
        return (
            f"blocking={len(qa['blocking_issues'])} "
            f"advisory={len(qa['advisory_issues'])} "
            f"revised={len(qa['revised_beats'])}"
        )
    return ""


def _run(name, label, fn, state, results):
    started = time.perf_counter()
    try:
        update = fn(state)
        if isinstance(update, dict):
            state.update(update)
        ok = True
        error = ""
    except Exception as exc:
        ok = False
        error = f"{type(exc).__name__}: {exc}"
        traceback.print_exc()

    elapsed = time.perf_counter() - started
    results.append((name, label, ok, elapsed, error))
    detail = _summary(name, state) if ok else error
    print(f"{name:<10} {label:<28} {'ok' if ok else 'GAGAL':<6} {elapsed:6.1f}s  {detail}")
    return ok


class PublishSmokeState(TypedDict, total=False):
    seo: dict
    publish: dict
    status: str


def _smoke_publish(settings: Settings, models: Models) -> int:
    with tempfile.TemporaryDirectory(prefix="smoke-publish-") as directory:
        thread_dir = Path(directory) / "thread"
        agent = build_publish_agent(
            model=models.publish,
            tool=make_publish_episode_tool(thread_dir),
        )
        graph = StateGraph(PublishSmokeState)
        graph.add_node("publish", make_publish_node(agent))
        graph.add_edge(START, "publish")
        graph.add_edge("publish", END)
        compiled = graph.compile(checkpointer=InMemorySaver())
        config = {"configurable": {"thread_id": "smoke-publish"}}
        started = time.perf_counter()

        try:
            interrupted = compiled.invoke(
                {
                    "seo": {
                        "title": "Smoke test publish",
                        "caption": "Contoh caption dummy untuk smoke test.",
                        "hashtags": [],
                    }
                },
                config,
            )
        except PipelineError as exc:
            print(f"publish      GAGAL: {exc}")
            return 1
        if not interrupted.get("__interrupt__"):
            print("publish      GAGAL: model tidak meminta persetujuan")
            return 1

        result = compiled.invoke(
            Command(resume={"decisions": [{"type": "approve"}]}), config
        )
        elapsed = time.perf_counter() - started
        path = (result.get("publish") or {}).get("path")
        ok = (
            path is not None
            and Path(path).is_file()
            and "Smoke test publish" in Path(path).read_text(encoding="utf-8")
        )
        print(
            f"publish      {settings.model:<28} {'ok' if ok else 'GAGAL':<6} "
            f"{elapsed:6.1f}s  {path if ok else 'file tidak tertulis'}"
        )
        return 0 if ok else 1


def _thinking_note(recorder: Recorder | None) -> str:
    if recorder is None or recorder.last is None:
        return "tidak ada respons"
    response = recorder.last
    kwargs = sorted(getattr(response, "additional_kwargs", {}) or {})
    metadata = getattr(response, "response_metadata", {}) or {}
    reasoning = "reasoning_content" in kwargs or "reasoning_content" in metadata
    model_name = metadata.get("model_name") or metadata.get("model") or "?"
    return (
        f"model={model_name} additional_kwargs={kwargs or '-'} "
        f"reasoning_content={'ya' if reasoning else 'tidak'}"
    )


def _plan(args: argparse.Namespace, settings: Settings) -> str:
    if args.publish:
        nodes = ["publish"]
    else:
        nodes = ["outline", "script", "hooks", "cover", "seo", "checks"]
        if args.deep:
            nodes = ["research", *nodes, "qa"]
        if args.probe_thinking:
            nodes.append("seo (thinking off)")
    lines = [
        "Rencana smoke test API asli:",
        f"  model default : {settings.model}",
        f"  model strong  : {settings.strong_model}",
        f"  node          : {', '.join(nodes)}",
        f"  brief         : {args.brief}",
        "Setiap node memanggil API; Deep Agent research/qa dapat memanggil lebih dari sekali.",
        "Biaya dibebankan ke kredensial di .env.",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--brief",
        default="examples/brief.md",
        help="Berkas brief dummy (default: examples/brief.md)",
    )
    parser.add_argument(
        "--deep",
        action="store_true",
        help="Ikut jalankan node Deep Agent research dan qa (lebih mahal)",
    )
    parser.add_argument(
        "--probe-thinking",
        action="store_true",
        help="Jalankan ulang node seo dengan thinking dimatikan (satu panggilan tambahan)",
    )
    parser.add_argument(
        "--publish",
        action="store_true",
        help="Hanya jalankan smoke test node publish dengan persetujuan otomatis",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Cetak rencana panggilan lalu keluar tanpa memanggil API",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Konfirmasi bahwa smoke test akan memakai kredit API",
    )
    args = parser.parse_args(argv)

    try:
        settings = Settings.from_env()
        brand_voice = load_brand_voice(settings.brand_voice_path)
    except PipelineError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(_plan(args, settings))
    if args.dry_run:
        return 0
    if not args.yes:
        print(
            "Dibatalkan: smoke test memakai kredit API. Jalankan ulang dengan --yes.",
            file=sys.stderr,
        )
        return 2

    models: Models = build_models(settings)
    if args.publish:
        return _smoke_publish(settings, models)

    brief = Path(args.brief).read_text(encoding="utf-8").strip()

    recorders = {
        "outline": Recorder(models.outline),
        "script": Recorder(models.script),
        "hooks": Recorder(models.hooks),
        "cover": Recorder(models.cover),
        "seo": Recorder(models.seo),
    }

    state: dict = {"brief": brief}
    results: list[tuple] = []

    if args.deep:
        research_agent = build_research_agent(
            model=models.research,
            fact_checker_model=models.fact_checker,
            brief=brief,
            brand_voice=brand_voice,
        )
        if not _run(
            "research",
            settings.model,
            make_research_node(research_agent),
            state,
            results,
        ):
            return 1

    chain = [
        ("outline", settings.strong_model, make_stage_node(OUTLINE_STAGE, recorders["outline"], brand_voice)),
        ("script", settings.strong_model, make_stage_node(SCRIPT_STAGE, recorders["script"], brand_voice)),
        ("hooks", settings.model, make_stage_node(HOOKS_STAGE, recorders["hooks"], brand_voice)),
        ("cover", settings.model, make_stage_node(COVER_STAGE, recorders["cover"], brand_voice)),
        ("seo", settings.model, make_stage_node(SEO_STAGE, recorders["seo"], brand_voice)),
        ("checks", "kode murni", checks_node),
    ]

    for name, label, node in chain:
        if not _run(name, label, node, state, results):
            print("\nRantai berhenti: node berikutnya butuh keluaran node yang gagal.")
            break

    if args.deep and all(ok for _, _, ok, _, _ in results):
        qa_agent = build_qa_agent(
            model=models.qa,
            fact_checker_model=models.fact_checker,
            style_editor_model=models.style_editor,
            brand_voice=brand_voice,
        )
        _run("qa", settings.strong_model, make_qa_node(qa_agent), state, results)

    no_thinking = None
    if args.probe_thinking and all(ok for _, _, ok, _, _ in results):
        no_thinking = Recorder(
            init_chat_model(
                settings.model,
                extra_body={"thinking": {"type": "disabled"}},
            )
        )
        _run(
            "seo",
            f"{settings.model} (thinking off)",
            make_stage_node(SEO_STAGE, no_thinking, brand_voice),
            state,
            results,
        )

    print("\n## Metode structured output")
    print(
        "Prompt JSON + parser kode (node memanggil model.invoke lalu memvalidasi teks). "
        "Tidak memakai with_structured_output, json_schema, json_mode, atau function calling."
    )

    print("\n## Thinking mode")
    for name in ("outline", "seo"):
        print(f"{name:<12} {_thinking_note(recorders[name])}")
    if no_thinking is not None:
        print(f"{'seo/off':<12} {_thinking_note(no_thinking)}")

    failures = [item for item in results if not item[2]]
    print(f"\n{len(results) - len(failures)}/{len(results)} node lolos validasi.")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
