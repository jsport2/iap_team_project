"""First-run model setup for the packaged desktop application."""

from pathlib import Path
import os
import sys

from llm.download_progress import FILES, TOTAL, observe_download
from progress import emit

MODEL_REPO_ID = "kakaocorp/kanana-1.5-2.1b-instruct-2505"
MODEL_REVISION = "7df4bc35ccd610e451809d7106e1c3cf82bfd44c"
MODEL_ALLOW_PATTERNS = list(FILES)


def default_model_directory() -> Path:
    """Return the user-writable model directory used by source and packaged builds."""
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    if override := os.environ.get("KANANA_MODEL_DIR"):
        return Path(override)
    standard = root / "KananaNotes" / "model"
    if sys.platform == "darwin":
        standard = Path.home() / "Library" / "Application Support" / "KananaNotes" / "model"
    if not getattr(sys, "frozen", False) and not is_model_installed(standard):
        team_model = Path(__file__).resolve().parents[2] / "models" / MODEL_REPO_ID.split("/")[-1]
        if is_model_installed(team_model):
            return team_model
    return standard


def is_model_installed(directory: Path) -> bool:
    """Return True only when the minimum tokenizer/config/weight files are present."""
    directory = Path(directory)
    required = [
        directory / "config.json",
        directory / "tokenizer.json",
        directory / "tokenizer_config.json",
    ]
    return all(path.is_file() for path in required) and any(directory.glob("*.safetensors"))


def ensure_model_installed(directory: Path | None = None, on_status=None, on_progress=None) -> Path:
    """Download the pinned Kanana model when it is not already installed."""
    target = Path(directory or default_model_directory())
    if is_model_installed(target):
        if on_status:
            on_status("Kanana model is ready.")
        return target

    if on_status:
        on_status("Downloading Kanana model (~4.65 GB). Keep this window open...")
    target.mkdir(parents=True, exist_ok=True)

    try:
        from huggingface_hub import snapshot_download

        with observe_download(target, on_progress):
            snapshot_download(
                repo_id=MODEL_REPO_ID,
                revision=MODEL_REVISION,
                local_dir=str(target),
                allow_patterns=MODEL_ALLOW_PATTERNS,
            )
    except Exception as error:
        raise RuntimeError(
            "Kanana model setup failed. Check your internet connection and try again. "
            f"Details: {error}"
        ) from error

    if not is_model_installed(target):
        raise RuntimeError(
            "Kanana model download finished but required model files are missing. "
            "Delete the model folder and retry."
        )

    emit(on_progress, "Kanana model ready", TOTAL, TOTAL)
    if on_status:
        on_status("Kanana model installation complete.")
    return target
