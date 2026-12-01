from ..checks import check_episode
from ..state import PipelineState


def checks_node(state: PipelineState) -> dict:
    issues = check_episode(
        outline=state.get("outline") or [],
        seo=state.get("seo") or {},
    )
    qa = dict(state.get("qa") or {})
    qa["blocking_issues"] = issues
    return {"qa": qa, "status": "running"}
