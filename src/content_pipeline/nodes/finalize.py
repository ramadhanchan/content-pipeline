from pathlib import Path
from typing import Callable

from ..state import PipelineState
from ..workspace import export_package
from .qa import apply_style_revisions


def make_finalize_node(
    workspace_root: Path, thread_id: str
) -> Callable[[PipelineState], dict]:
    directory = Path(workspace_root) / thread_id

    def finalize(state: PipelineState) -> dict:
        qa = state.get("qa") or {}
        script = apply_style_revisions(
            state.get("script") or [], qa.get("revised_beats") or []
        )
        path = export_package({**state, "script": script}, directory)
        status = "needs_revision" if qa.get("blocking_issues") else "awaiting_publish"
        return {"script": script, "package_path": str(path), "status": status}

    return finalize


def route_after_finalize(state: PipelineState) -> str:
    return "publish" if state.get("status") == "awaiting_publish" else "end"
