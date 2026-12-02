from pathlib import Path

from .state import PipelineState

PACKAGE_FILENAME = "package.md"


def render_package(state: PipelineState) -> str:
    seo = state["seo"]
    lines = [f"# {seo['title']}", "", "## Script"]

    for index, unit in enumerate(state["script"], start=1):
        lines.extend(
            [
                "",
                f"### {index}. {unit['beat']}",
                f"**Voice-over:** {unit['vo']}",
                f"**Teks layar:** {unit['on_screen']}",
            ]
        )

    lines.extend(["", "## Hook"])
    lines.extend(f"{index}. {hook}" for index, hook in enumerate(state["hooks"], start=1))

    cover = state["cover"]
    lines.extend(
        [
            "",
            "## Cover",
            f"**Prompt visual:** {cover['prompt']}",
            f"**Teks overlay:** {cover['overlay_text']}",
            "",
            "## Caption & SEO",
            f"**Judul:** {seo['title']}",
            f"**Caption:** {seo['caption']}",
            f"**Hashtag:** {' '.join(seo['hashtags'])}",
        ]
    )

    blocking = (state.get("qa") or {}).get("blocking_issues") or []
    if blocking:
        lines.extend(["", "## Catatan QA"])
        lines.extend(
            f"- [{issue['stage']}] {issue['message']}" for issue in blocking
        )

    return "\n".join(lines).rstrip() + "\n"


def export_package(state: PipelineState, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / PACKAGE_FILENAME
    path.write_text(render_package(state), encoding="utf-8")
    return path
