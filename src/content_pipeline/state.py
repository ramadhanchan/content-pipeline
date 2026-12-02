from typing import Literal, NotRequired, TypedDict, get_args

Status = Literal[
    "running",
    "awaiting_outline",
    "awaiting_publish",
    "published",
    "publish_rejected",
    "rejected",
    "needs_revision",
]

ClaimStatus = Literal["didukung", "perlu_verifikasi", "bertentangan"]
CLAIM_STATUSES: tuple[str, ...] = get_args(ClaimStatus)


class Claim(TypedDict):
    text: str
    status: ClaimStatus
    note: str


class Beat(TypedDict):
    label: str
    purpose: str
    seconds: int


class BeatScript(TypedDict):
    beat: str
    vo: str
    on_screen: str


class GateState(TypedDict, total=False):
    decision: Literal["approve", "edit", "reject"]
    edit_count: int
    feedback: list[str]


class Issue(TypedDict):
    stage: str
    message: str
    code: NotRequired[str]


class QaReport(TypedDict, total=False):
    blocking_issues: list[Issue]
    advisory_issues: list[Issue]
    revised_beats: list[BeatScript]


class Cover(TypedDict):
    prompt: str
    overlay_text: str


class Seo(TypedDict):
    title: str
    caption: str
    hashtags: list[str]


class PublishResult(TypedDict):
    path: str


class PipelineState(TypedDict, total=False):
    brief: str
    research_notes: str
    claims: list[Claim]
    angle: str
    outline: list[Beat]
    gate1: GateState
    script: list[BeatScript]
    hooks: list[str]
    cover: Cover
    seo: Seo
    qa: QaReport
    qa_retry_count: int
    status: Status
    package_path: str
    publish: PublishResult
