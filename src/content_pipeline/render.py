from .state import Beat, Issue


def beat_lines(beats: list[Beat]) -> list[str]:
    return [
        f"- Label: {beat['label']} | Durasi: {beat['seconds']}s | Tujuan: {beat['purpose']}"
        for beat in beats
    ]


def issue_lines(issues: list[Issue]) -> list[str]:
    return [f"- [{issue['stage']}] {issue['message']}" for issue in issues]
