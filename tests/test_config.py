import pytest

from content_pipeline.config import ConfigError, Settings


def test_defaults_when_credentials_present():
    settings = Settings.from_env({"DEEPSEEK_API_KEY": "dummy"})

    assert settings.model == "deepseek:deepseek-flash"
    assert settings.strong_model == "deepseek:deepseek-v4-pro"
    assert settings.brand_voice_path.name == "voice.md"


def test_missing_credential_fails_fast_and_names_the_variable():
    with pytest.raises(ConfigError) as excinfo:
        Settings.from_env({})

    assert "DEEPSEEK_API_KEY" in str(excinfo.value)


def test_spec_without_provider_is_rejected():
    with pytest.raises(ConfigError) as excinfo:
        Settings.from_env({"DEEPSEEK_API_KEY": "dummy", "PIPELINE_MODEL": "deepseek"})

    assert "provider:model" in str(excinfo.value)


def test_provider_is_not_assumed():
    settings = Settings.from_env(
        {
            "PIPELINE_MODEL": "openai:gpt-4.1-mini",
            "PIPELINE_MODEL_STRONG": "openai:gpt-4.1",
            "OPENAI_API_KEY": "dummy",
        }
    )

    assert settings.model == "openai:gpt-4.1-mini"
    assert settings.strong_model == "openai:gpt-4.1"


def test_default_paths_anchor_at_project_root(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)

    settings = Settings.from_env({"DEEPSEEK_API_KEY": "dummy"})

    assert settings.checkpoint_path == tmp_path / ".data" / "checkpoints.sqlite"
    assert settings.brand_voice_path == tmp_path / "brand" / "voice.md"
    assert settings.workspace_root == tmp_path / ".data" / "workspaces"
