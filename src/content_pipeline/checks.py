from .state import Beat, Issue, Seo

MAX_CAPTION_CHARS = 300
MAX_HASHTAGS = 5
MIN_DURATION_SECONDS = 30
MAX_DURATION_SECONDS = 60

CHECK_CODES = (
    "duration_out_of_range",
    "caption_too_long",
    "too_many_hashtags",
)


def check_episode(*, outline: list[Beat], seo: Seo) -> list[Issue]:
    issues: list[Issue] = []

    total_seconds = sum(beat["seconds"] for beat in outline)
    if not MIN_DURATION_SECONDS <= total_seconds <= MAX_DURATION_SECONDS:
        issues.append(
            {
                "stage": "outline",
                "code": "duration_out_of_range",
                "message": (
                    f"Total durasi {total_seconds} detik di luar rentang "
                    f"{MIN_DURATION_SECONDS}-{MAX_DURATION_SECONDS} detik."
                ),
            }
        )

    caption = seo["caption"]
    if len(caption) > MAX_CAPTION_CHARS:
        issues.append(
            {
                "stage": "seo",
                "code": "caption_too_long",
                "message": (
                    f"Caption {len(caption)} karakter melebihi batas "
                    f"{MAX_CAPTION_CHARS} karakter."
                ),
            }
        )

    hashtags = seo["hashtags"]
    if len(hashtags) > MAX_HASHTAGS:
        issues.append(
            {
                "stage": "seo",
                "code": "too_many_hashtags",
                "message": (
                    f"Ada {len(hashtags)} hashtag, melebihi batas {MAX_HASHTAGS}."
                ),
            }
        )

    return issues
