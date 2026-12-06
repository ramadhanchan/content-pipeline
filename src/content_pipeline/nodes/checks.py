from ..checks import check_episode
from ..qa import merge_deterministic
from ..state import PipelineState


def checks_node(state: PipelineState) -> dict[str, object]:
    issues = check_episode(outline=state["outline"], seo=state["seo"])
    return {"qa": merge_deterministic(state, issues)}
