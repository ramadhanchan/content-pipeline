import pytest

from content_pipeline.config import Settings


@pytest.fixture
def project_dir(tmp_path):
    voice = tmp_path / "brand" / "voice.md"
    voice.parent.mkdir(parents=True)
    voice.write_text("Bicara langsung, tanpa klaim berlebihan.", encoding="utf-8")
    return tmp_path


@pytest.fixture
def settings(project_dir):
    return Settings(
        model="deepseek:deepseek-flash",
        strong_model="deepseek:deepseek-v4-pro",
        checkpoint_path=project_dir / ".data" / "checkpoints.sqlite",
        brand_voice_path=project_dir / "brand" / "voice.md",
        workspace_root=project_dir / "workspaces",
    )
