from ..checks import CHECK_CODES, check_episode
from ..state import PipelineState


def checks_node(state: PipelineState) -> dict:
    issues = check_episode(outline=state["outline"], seo=state["seo"])

    qa = dict(state.get("qa") or {})
    previous = qa.get("blocking_issues") or []
    qa["blocking_issues"] = [
        issue for issue in previous if issue.get("code") not in CHECK_CODES
    ] + issues
    return {"qa": qa}
