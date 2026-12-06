from collections.abc import Callable, Iterable
from enum import StrEnum

from .errors import PipelineError
from .gates import gate_state
from .qa import blocking_issues
from .render import beat_lines, issue_lines
from .state import PipelineState


class ContextSectionError(PipelineError):
    pass


class Section(StrEnum):
    BRIEF = "brief"
    RESEARCH = "research"
    CLAIMS = "claims"
    RESEARCH_CLAIMS = "research_claims"
    ANGLE = "angle"
    BEATS = "beats"
    SCRIPT = "script"
    HOOKS = "hooks"
    SELECTED_HOOK = "selected_hook"
    COVER = "cover"
    SEO = "seo"
    OUTLINE_FEEDBACK = "outline_feedback"
    QA_FINDINGS = "qa_findings"
    BLOCKING_ISSUES = "blocking_issues"


def _brief(state: PipelineState) -> str:
    brief = state.get("brief") or ""
    return f"Brief:\n{brief}" if brief else ""


def _research(state: PipelineState) -> str:
    notes = state.get("research_notes") or ""
    return f"Catatan riset:\n{notes}" if notes else ""


def _claim_lines(state: PipelineState) -> list[str]:
    return [
        f"- [{claim['status']}] {claim['text']} ({claim['note']})"
        for claim in state.get("claims") or []
    ]


def _claims(state: PipelineState) -> str:
    lines = _claim_lines(state)
    return "Klaim:\n" + "\n".join(lines) if lines else ""


def _research_claims(state: PipelineState) -> str:
    lines = _claim_lines(state)
    return "Klaim dari riset:\n" + "\n".join(lines) if lines else ""


def _angle(state: PipelineState) -> str:
    angle = state.get("angle") or ""
    return f"Angle:\n{angle}" if angle else ""


def _beats(state: PipelineState) -> str:
    outline = state.get("outline") or []
    if not outline:
        return ""
    return "Beat:\n" + "\n".join(beat_lines(outline))


def _script(state: PipelineState) -> str:
    script = state.get("script") or []
    if not script:
        return ""
    lines = [
        f"- {unit['beat']}: {unit['vo']} (teks layar: {unit['on_screen']})"
        for unit in script
    ]
    return "Script:\n" + "\n".join(lines)


def _hooks(state: PipelineState) -> str:
    hooks = state.get("hooks") or []
    if not hooks:
        return ""
    return "Hook:\n" + "\n".join(f"- {hook}" for hook in hooks)


def _selected_hook(state: PipelineState) -> str:
    hooks = state.get("hooks") or []
    if not hooks:
        return ""
    return f"Hook terpilih:\n{hooks[0]}"


def _cover(state: PipelineState) -> str:
    cover = state.get("cover")
    if not cover:
        return ""
    return f"Cover:\nPrompt: {cover['prompt']}\nOverlay: {cover['overlay_text']}"


def _seo(state: PipelineState) -> str:
    seo = state.get("seo")
    if not seo:
        return ""
    return (
        f"SEO:\nJudul: {seo['title']}\nCaption: {seo['caption']}\n"
        f"Hashtag: {' '.join(seo['hashtags'])}"
    )


def _outline_feedback(state: PipelineState) -> str:
    feedback = gate_state(state).get("feedback") or []
    if not feedback:
        return ""
    return "Catatan perbaikan:\n" + "\n".join(f"- {item}" for item in feedback)


def _qa_findings(state: PipelineState) -> str:
    issues = blocking_issues(state)
    if not issues:
        return ""
    return "Temuan QA yang wajib diperbaiki:\n" + "\n".join(issue_lines(issues))


def _blocking_issues(state: PipelineState) -> str:
    issues = blocking_issues(state)
    if not issues:
        return ""
    return (
        "Masalah blocking deterministik yang sudah ditemukan kode:\n"
        + "\n".join(issue_lines(issues))
    )


_RENDERERS: dict[Section, Callable[[PipelineState], str]] = {
    Section.BRIEF: _brief,
    Section.RESEARCH: _research,
    Section.CLAIMS: _claims,
    Section.RESEARCH_CLAIMS: _research_claims,
    Section.ANGLE: _angle,
    Section.BEATS: _beats,
    Section.SCRIPT: _script,
    Section.HOOKS: _hooks,
    Section.SELECTED_HOOK: _selected_hook,
    Section.COVER: _cover,
    Section.SEO: _seo,
    Section.OUTLINE_FEEDBACK: _outline_feedback,
    Section.QA_FINDINGS: _qa_findings,
    Section.BLOCKING_ISSUES: _blocking_issues,
}


def render_context(state: PipelineState, sections: Iterable[Section]) -> str:
    parts: list[str] = []
    for section in sections:
        renderer = _RENDERERS.get(section)
        if renderer is None:
            raise ContextSectionError(f"Section context tidak dikenal: {section!r}")
        rendered = renderer(state)
        if rendered:
            parts.append(rendered)
    return "\n\n".join(parts)
