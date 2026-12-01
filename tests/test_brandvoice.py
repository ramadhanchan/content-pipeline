import pytest

from content_pipeline.brandvoice import (
    BrandVoiceMissing,
    load_brand_voice,
    with_brand_voice,
)


def test_loads_brand_voice_from_file(tmp_path):
    path = tmp_path / "voice.md"
    path.write_text("Bicara langsung, tanpa hiperbola.", encoding="utf-8")

    assert load_brand_voice(path) == "Bicara langsung, tanpa hiperbola."


def test_missing_brand_voice_is_reported(tmp_path):
    with pytest.raises(BrandVoiceMissing) as excinfo:
        load_brand_voice(tmp_path / "tidak-ada.md")

    assert "Brand voice tidak ditemukan" in str(excinfo.value)


def test_empty_brand_voice_is_rejected(tmp_path):
    path = tmp_path / "voice.md"
    path.write_text("   \n", encoding="utf-8")

    with pytest.raises(BrandVoiceMissing):
        load_brand_voice(path)


def test_brand_voice_is_appended_to_system_prompt():
    prompt = with_brand_voice("Kamu penulis script.", "Hindari hiperbola.")

    assert prompt.startswith("Kamu penulis script.")
    assert "## Brand voice" in prompt
    assert "Hindari hiperbola." in prompt
