"""Gratis-Test: drei echte Bewerbungen ohne Kauf, danach braucht das Absenden die Vollversion.

Nur aktiv, wenn der Verkauf freigeschaltet ist (``sales_enabled`` in config/commercial_release.json).
Solange der Verkauf aus ist (Alpha), zählt nichts und nichts wird gesperrt.
Gezählt wird lokal und ohne personenbezogene Daten: nur gehashte Job-IDs. Offline lässt sich so ein
Zähler nicht gegen Manipulation durch Administratoren schützen; das ist bewusst in Kauf genommen.
Vorbereiten, Entwürfe und selbst absenden bleiben immer frei.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

FREE_TRIAL_APPLICATIONS = 3
FULL_VERSION_FEATURE = "full_version"
_LOCK = threading.Lock()


@dataclass(frozen=True)
class TrialStatus:
    active: bool  # False: Verkauf aus oder Vollversion vorhanden → keine Grenze
    used: int
    limit: int = FREE_TRIAL_APPLICATIONS

    @property
    def left(self) -> int:
        return max(0, self.limit - self.used) if self.active else self.limit


def _trial_path() -> Path:
    from core.platform_paths import user_data_dir
    return user_data_dir() / "commerce" / "trial.json"


def _key(job_id: str) -> str:
    return hashlib.sha256(f"karrierekrake-trial:{job_id}".encode()).hexdigest()[:24]


def _limited() -> bool:
    """True only when sales are on and no full version licence is present."""
    from core.commercial.license_file import feature_allowed
    from core.commercial.release_policy import load_policy
    try:
        policy = load_policy()
    except (OSError, ValueError):
        return False  # kein gültiger Verkaufsstand → Alpha-Verhalten, nichts sperren
    if not policy.get("sales_enabled"):
        return False
    return not feature_allowed(FULL_VERSION_FEATURE)


def _load(path: Path) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        used = data.get("used") if isinstance(data, dict) else None
        return [str(x) for x in used][:1000] if isinstance(used, list) else []
    except (OSError, ValueError):
        return []


def _save(path: Path, used: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".trial-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"schema": 1, "used": used}, handle)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def status(*, path: Path | None = None) -> TrialStatus:
    return TrialStatus(active=_limited(), used=len(_load(path or _trial_path())))


def application_allowed(job_id: str, *, path: Path | None = None) -> bool:
    """May this job be submitted? A job already counted stays allowed (retry after an error)."""
    if not _limited():
        return True
    used = _load(path or _trial_path())
    return _key(job_id) in used or len(used) < FREE_TRIAL_APPLICATIONS


def record_application(job_id: str, *, path: Path | None = None) -> None:
    """Count one submitted application (idempotent per job)."""
    if not _limited():
        return
    path = path or _trial_path()
    with _LOCK:
        used = _load(path)
        key = _key(job_id)
        if key not in used:
            _save(path, used + [key])
