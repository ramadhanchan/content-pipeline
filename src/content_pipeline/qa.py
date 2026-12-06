from dataclasses import dataclass
from typing import Literal, cast

from .checks import CHECK_CODES
from .errors import PipelineError
from .state import (
    Beat,
    BeatScript,
    Issue,
    PipelineState,
    QaReport,
    Status,
)
from .text import beat_key, decode_object

MAX_QA_RETRIES = 1


class QaOutputError(PipelineError):
    pass


@dataclass(frozen=True)
class QaOutcome:
    qa: QaReport
    script: list[BeatScript]
    retry_count: int
    status: Status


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


def blocking_issues(state: PipelineState) -> list[Issue]:
    qa = cast(QaReport, dict(state.get("qa") or {}))
    return qa.get("blocking_issues") or []


def merge_deterministic(state: PipelineState, issues: list[Issue]) -> QaReport:
    qa = cast(QaReport, dict(state.get("qa") or {}))
    previous = blocking_issues(state)
    qa["blocking_issues"] = [
        issue for issue in previous if issue.get("code") not in CHECK_CODES
    ] + issues
    return qa


def resolve_qa(state: PipelineState, report: QaReport) -> QaOutcome:
    previous = blocking_issues(state)
    deterministic = [
        issue for issue in previous if issue.get("code") in CHECK_CODES
    ]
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
        return QaOutcome(
            qa=qa, script=script, retry_count=retries + 1, status="running"
        )
    if blocking:
        return QaOutcome(
            qa=qa, script=script, retry_count=retries, status="needs_revision"
        )
    return QaOutcome(qa=qa, script=script, retry_count=retries, status="running")


def final_status(state: PipelineState) -> Status:
    blocking = blocking_issues(state)
    return "needs_revision" if blocking else "awaiting_publish"


def route_after_qa(state: PipelineState) -> Literal["script", "finalize"]:
    if not blocking_issues(state):
        return "finalize"
    if state.get("status") == "needs_revision":
        return "finalize"
    return "script"


def route_after_finalize(state: PipelineState) -> Literal["publish", "end"]:
    return "publish" if state.get("status") == "awaiting_publish" else "end"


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
