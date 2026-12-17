"""Where local model weights live, and the legacy default model id.

Qt-free and adapter-free so ``core`` can find the model folder without importing ``guenther``.
``guenther.model_manager`` re-exports both names (old import path stays valid).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Legacy default; setup selection takes precedence for both runtime paths.
PRODUCTION_MODEL_ID = "qwen3.5-4b"


def default_models_dir() -> Path:
    """Resolve AppData models dir without importing the GUI."""
    override = os.environ.get("KARRIEREKRAKE_MODELS_DIR")
    if override:
        return Path(override)
    try:
        from core.app_paths import ensure_app_dirs

        dirs = ensure_app_dirs()
        path = dirs["root"] / "models"
        path.mkdir(parents=True, exist_ok=True)
        return path
    except Exception:
        path = Path(tempfile.gettempdir()) / "Karrierekrake" / "models"
        path.mkdir(parents=True, exist_ok=True)
        return path
