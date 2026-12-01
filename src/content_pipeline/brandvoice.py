from pathlib import Path


class BrandVoiceMissing(FileNotFoundError):
    pass


def load_brand_voice(path: Path) -> str:
    if not path.is_file():
        raise BrandVoiceMissing(f"Brand voice tidak ditemukan: {path}")
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise BrandVoiceMissing(f"Brand voice kosong: {path}")
    return text


def with_brand_voice(system_prompt: str, brand_voice: str) -> str:
    return f"{system_prompt.rstrip()}\n\n## Brand voice\n\n{brand_voice.strip()}\n"
