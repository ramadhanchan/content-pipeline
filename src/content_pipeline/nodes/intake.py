from ..state import PipelineState


def intake(state: PipelineState) -> dict:
    return {"brief": state["brief"].strip(), "status": "running"}
