from ..state import PipelineState


def feedback_section(state: PipelineState) -> str:
    feedback = (state.get("gate1") or {}).get("feedback") or []
    if not feedback:
        return ""
    return "Catatan perbaikan:\n" + "\n".join(f"- {item}" for item in feedback)


def qa_feedback_section(state: PipelineState) -> str:
    issues = (state.get("qa") or {}).get("blocking_issues") or []
    if not issues:
        return ""
    return "Temuan QA yang wajib diperbaiki:\n" + "\n".join(
        f"- [{issue['stage']}] {issue['message']}" for issue in issues
    )
