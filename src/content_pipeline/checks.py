from .state import Issue

MAX_CAPTION_CHARS = 300
MAX_HASHTAGS = 5
MIN_DURATION_SECONDS = 30
MAX_DURATION_SECONDS = 60


def check_episode(
    *,
    outline: list[dict],
    seo: dict,
) -> list[Issue]:
    issues: list[Issue] = []

    total_seconds = sum(beat["seconds"] for beat in outline)
    if not MIN_DURATION_SECONDS <= total_seconds <= MAX_DURATION_SECONDS:
        issues.append(
            {
                "stage": "script",
                "message": (
                    f"Total durasi {total_seconds} detik di luar rentang "
                    f"{MIN_DURATION_SECONDS}-{MAX_DURATION_SECONDS} detik."
                ),
            }
        )

    caption = str(seo.get("caption", ""))
    if len(caption) > MAX_CAPTION_CHARS:
        issues.append(
            {
                "stage": "seo",
                "message": (
                    f"Caption {len(caption)} karakter melebihi batas "
                    f"{MAX_CAPTION_CHARS} karakter."
                ),
            }
        )

    hashtags = seo.get("hashtags") or []
    if len(hashtags) > MAX_HASHTAGS:
        issues.append(
            {
                "stage": "seo",
                "message": (
                    f"Ada {len(hashtags)} hashtag, melebihi batas "
                    f"{MAX_HASHTAGS}."
                ),
            }
        )

    return issues
