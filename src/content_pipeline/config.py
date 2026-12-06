import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .errors import PipelineError

DEFAULT_MODEL = "deepseek:deepseek-flash"
DEFAULT_STRONG_MODEL = "deepseek:deepseek-v4-pro"
DEFAULT_CHECKPOINT_PATH = Path(".data") / "checkpoints.sqlite"
DEFAULT_BRAND_VOICE_PATH = Path("brand") / "voice.md"
DEFAULT_WORKSPACE_ROOT = Path(".data") / "workspaces"

PROVIDER_CREDENTIALS = {
    "deepseek": "DEEPSEEK_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "google_genai": "GOOGLE_API_KEY",
}


class ConfigError(PipelineError):
    pass


def project_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    return current


@dataclass(frozen=True)
class Settings:
    model: str
    strong_model: str
    checkpoint_path: Path
    brand_voice_path: Path
    workspace_root: Path

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if env is None else env
        model = env.get("PIPELINE_MODEL") or DEFAULT_MODEL
        strong_model = env.get("PIPELINE_MODEL_STRONG") or DEFAULT_STRONG_MODEL

        for spec in (model, strong_model):
            provider, _, name = spec.partition(":")
            if not provider or not name:
                raise ConfigError(
                    f"Spec model harus berformat 'provider:model', diterima: {spec!r}"
                )
            credential = PROVIDER_CREDENTIALS.get(provider)
            if credential and not env.get(credential):
                raise ConfigError(
                    f"Kredensial {credential} belum diset, dibutuhkan oleh {spec}"
                )

        root = project_root()
        return cls(
            model=model,
            strong_model=strong_model,
            checkpoint_path=root / DEFAULT_CHECKPOINT_PATH,
            brand_voice_path=root / DEFAULT_BRAND_VOICE_PATH,
            workspace_root=root / DEFAULT_WORKSPACE_ROOT,
        )
