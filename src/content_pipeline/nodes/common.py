from ..state import PipelineState


def feedback_section(state: PipelineState) -> str:
    feedback = (state.get("gate1") or {}).get("feedback") or []
    if not feedback:
        return ""
    return "Catatan perbaikan:\n" + "\n".join(f"- {item}" for item in feedback)
