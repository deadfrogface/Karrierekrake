"""Application data paths under %LOCALAPPDATA%\\Karrierekrake.

On first launch after upgrade, legacy AppData may be migrated once via
``core.legacy_migration`` (isolated legacy folder recognition).
Qt-frei: Kern, Adapter und Oberfläche teilen diese Ablage; ``desktop.paths`` ist derselbe Modul-Alias.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from core.legacy_migration import migrate_legacy_appdata_if_needed
from core.platform_paths import user_data_dir

APP_NAME = "Karrierekrake"  # = desktop.branding.DATA_DIR_NAME (Test: test_architecture_boundaries)


def project_root() -> Path:
    """Source tree root (or frozen bundle root)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def app_data_dir() -> Path:
    canonical = user_data_dir()
    # Skip migration when tests/CI point LOCALAPPDATA at an isolated temp tree
    # that already is the intended root parent — still run migrate (cheap/idempotent).
    path = (migrate_legacy_appdata_if_needed(canonical)
            if (sys.platform == "win32" or os.environ.get("LOCALAPPDATA"))
            and not os.environ.get("KARRIEREKRAKE_DATA_DIR") else canonical)
    path.mkdir(parents=True, exist_ok=True)
    return path


def ensure_app_dirs() -> dict[str, Path]:
    root = app_data_dir()
    dirs = {
        "root": root,
        "config": root / "config",
        "data": root / "data",
        "logs": root / "logs",
        "browser_profile": root / "browser_profile",
        "browsers": root / "browsers",
        "cvs": root / "cvs",
        "cache": root / "cache",
        "cover_letters": root / "cover_letters",
        "models": root / "models",
    }
    for path in dirs.values():
        path.mkdir(parents=True, exist_ok=True)
    return dirs
