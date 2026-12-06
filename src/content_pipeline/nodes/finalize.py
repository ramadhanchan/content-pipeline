from collections.abc import Callable
from pathlib import Path

from ..qa import final_status
from ..state import PipelineState
from ..workspace import export_package


def make_finalize_node(
    workspace_root: Path, thread_id: str
) -> Callable[[PipelineState], dict[str, object]]:
    directory = Path(workspace_root) / thread_id

    def finalize(state: PipelineState) -> dict[str, object]:
        path = export_package(state, directory)
        return {
            "script": state["script"],
            "package_path": str(path),
            "status": final_status(state),
        }

    return finalize
