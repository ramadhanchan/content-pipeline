from typing import Callable

from ..checks import CHECK_CODES
from ..errors import PipelineError
from ..state import Beat, BeatScript, Issue, PipelineState, QaReport
from ..text import as_text, beat_key, decode_object

MAX_QA_RETRIES = 1

QA_INVALID_CODE = "qa_report_invalid"


class QaOutputError(PipelineError):
    pass


def _parse_issues(raw: object, field: str) -> list[Issue]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise QaOutputError(f"{field} harus berupa array.")

    issues: list[Issue] = []
    for item in raw:
        if not isinstance(item, dict):
            raise QaOutputError(f"Butir {field} bukan objek.")
        stage = item.get("stage")
        message = item.get("message")
        if not isinstance(stage, str) or not stage.strip():
            raise QaOutputError(f"Butir {field} tanpa stage.")
        if not isinstance(message, str) or not message.strip():
            raise QaOutputError(f"Butir {field} tanpa message.")
        issue: Issue = {"stage": stage.strip(), "message": message.strip()}
        code = item.get("code")
        if isinstance(code, str) and code.strip():
            issue["code"] = code.strip()
        issues.append(issue)
    return issues


def _parse_revised(raw: object, outline: list[Beat]) -> list[BeatScript]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise QaOutputError("revised_beats harus berupa array.")

    labels = {beat_key(beat["label"]): beat["label"] for beat in outline}
    revised: list[BeatScript] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            raise QaOutputError("Butir revised_beats bukan objek.")
        label = item.get("beat")
        if not isinstance(label, str) or not label.strip():
            raise QaOutputError("Butir revised_beats tanpa label Beat.")
        key = beat_key(label)
        if key not in labels:
            raise QaOutputError(
                f"revised_beats menunjuk Beat {label!r} yang tidak ada di outline."
            )
        if key in seen:
            raise QaOutputError(f"Beat {label!r} muncul lebih dari sekali di revised_beats.")
        seen.add(key)

        vo = item.get("vo")
        on_screen = item.get("on_screen")
        if not isinstance(vo, str) or not vo.strip():
            raise QaOutputError(f"Beat {label!r} tanpa narasi.")
        if not isinstance(on_screen, str) or not on_screen.strip():
            raise QaOutputError(f"Beat {label!r} tanpa teks layar.")
        revised.append(
            {"beat": labels[key], "vo": vo.strip(), "on_screen": on_screen.strip()}
        )
    return revised


def parse_qa_output(content: str, outline: list[Beat]) -> QaReport:
    data = decode_object(content, error=QaOutputError, label="qa")
    return {
        "blocking_issues": _parse_issues(data.get("blocking_issues"), "blocking_issues"),
        "advisory_issues": _parse_issues(data.get("advisory_issues"), "advisory_issues"),
        "revised_beats": _parse_revised(data.get("revised_beats"), outline),
    }


def apply_style_revisions(
    script: list[BeatScript], revised: list[BeatScript]
) -> list[BeatScript]:
    replacements = {beat_key(unit["beat"]): unit for unit in revised}
    return [replacements.get(beat_key(unit["beat"]), unit) for unit in script]


def _task_text(state: PipelineState) -> str:
    sections = [f"Angle:\n{state.get('angle', '')}"]

    outline = state.get("outline") or []
    if outline:
        sections.append(
            "Beat:\n"
            + "\n".join(
                f"- Label: {beat['label']} | Durasi: {beat['seconds']}s | Tujuan: {beat['purpose']}"
                for beat in outline
            )
        )

    claims = state.get("claims") or []
    if claims:
        sections.append(
            "Klaim dari riset:\n"
            + "\n".join(
                f"- [{claim['status']}] {claim['text']} ({claim['note']})"
                for claim in claims
            )
        )

    script = state.get("script") or []
    if script:
        sections.append(
            "Script:\n"
            + "\n".join(
                f"- {unit['beat']}: {unit['vo']} (teks layar: {unit['on_screen']})"
                for unit in script
            )
        )

    hooks = state.get("hooks") or []
    if hooks:
        sections.append("Hook:\n" + "\n".join(f"- {hook}" for hook in hooks))

    cover = state.get("cover")
    if cover:
        sections.append(
            f"Cover:\nPrompt: {cover['prompt']}\nOverlay: {cover['overlay_text']}"
        )

    seo = state.get("seo")
    if seo:
        sections.append(
            f"SEO:\nJudul: {seo['title']}\nCaption: {seo['caption']}\n"
            f"Hashtag: {' '.join(seo['hashtags'])}"
        )

    existing = (state.get("qa") or {}).get("blocking_issues") or []
    if existing:
        sections.append(
            "Masalah blocking deterministik yang sudah ditemukan kode:\n"
            + "\n".join(f"- [{issue['stage']}] {issue['message']}" for issue in existing)
        )

    return "\n\n".join(sections)


def make_qa_node(agent) -> Callable[[PipelineState], dict]:
    def qa(state: PipelineState) -> dict:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": _task_text(state)}]}
        )

        previous = (state.get("qa") or {}).get("blocking_issues") or []
        deterministic = [
            issue for issue in previous if issue.get("code") in CHECK_CODES
        ]
        try:
            report = parse_qa_output(
                as_text(result["messages"][-1].content), state.get("outline") or []
            )
        except QaOutputError as exc:
            report = {
                "blocking_issues": [
                    {"stage": "qa", "code": QA_INVALID_CODE, "message": str(exc)}
                ],
                "advisory_issues": [],
                "revised_beats": [],
            }

        blocking = deterministic + report["blocking_issues"]
        qa: QaReport = {
            "blocking_issues": blocking,
            "advisory_issues": report["advisory_issues"],
            "revised_beats": report["revised_beats"],
        }
        script = apply_style_revisions(
            state.get("script") or [], report["revised_beats"]
        )
        retries = state.get("qa_retry_count", 0)

        if blocking and retries < MAX_QA_RETRIES:
            return {
                "qa": qa,
                "script": script,
                "qa_retry_count": retries + 1,
                "status": "running",
            }
        if blocking:
            return {"qa": qa, "script": script, "status": "needs_revision"}
        return {"qa": qa, "script": script, "status": "running"}

    return qa


def route_after_qa(state: PipelineState) -> str:
    if not (state.get("qa") or {}).get("blocking_issues"):
        return "finalize"
    if state.get("status") == "needs_revision":
        return "finalize"
    return "script"
