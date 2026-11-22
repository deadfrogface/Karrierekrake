"""Export app settings to a file and import them on another computer.

Only app settings travel: no profile, no CV, no applications, no account names, no file paths. Switches that
let the app act on the user's behalf (send applications or mails, write to the calendar, leave test mode) are
never taken from a file; the user turns those on deliberately on each computer.
"""
from __future__ import annotations

import json
from dataclasses import asdict, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.config import SettingsConfig

FORMAT = "karrierekrake-settings"
VERSION = 1
MAX_FILE_BYTES = 1_000_000

# Device-specific or personal: never written to the file.
PRIVATE_FIELDS = frozenset({
    "database_path", "logs_dir", "browser_profile_dir", "browser_automation_profile", "gmail_credentials_path",
    "local_calendar_path", "local_calendar_feed_url", "imap_host", "imap_username", "caldav_base_url",
    "caldav_username", "microsoft_client_id", "microsoft_redirect_uri", "oauth_privacy_policy_url",
    "oauth_homepage_url", "oauth_environment", "gmail_exclude_senders", "cover_letter_template",
})
# Let the app act for the user: exported for reference, never imported.
GUARDED_FIELDS = frozenset({
    "mode", "dry_run", "automatic_submission", "run_automatically", "allow_employer_email_send",
    "email_draft_only", "allow_calendar_write", "browser_stealth", "browser_humanized", "mail_provider",
    "calendar_provider", "gmail_sync_enabled", "calendar_freebusy_enabled", "start_with_windows",
})
_SECRET_HINTS = ("token", "secret", "password", "api_key", "credential")


def _exportable(name: str) -> bool:
    return name not in PRIVATE_FIELDS and not any(hint in name for hint in _SECRET_HINTS)


def export_settings(settings: SettingsConfig, path: str | Path, *, app_version: str = "") -> Path:
    data = {k: v for k, v in asdict(settings).items() if _exportable(k)}
    payload = {"format": FORMAT, "version": VERSION, "app_version": app_version,
               "exported_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "settings": data}
    path = Path(path)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    return path


class SettingsImportError(ValueError):
    pass


def _same_type(default: Any, value: Any) -> bool:
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, int):
        return isinstance(value, int) and not isinstance(value, bool)
    if isinstance(default, float):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if isinstance(default, str):
        return isinstance(value, str) and len(value) <= 2000
    if isinstance(default, list):
        return isinstance(value, list) and all(isinstance(v, str) for v in value) and len(value) <= 200
    if default is None or isinstance(default, dict):
        return value is None or isinstance(value, dict)
    return False


def import_settings(current: SettingsConfig, path: str | Path) -> tuple[SettingsConfig, list[str], list[str]]:
    """Return (new settings, applied names, skipped names). ``current`` is not changed."""
    path = Path(path)
    if path.stat().st_size > MAX_FILE_BYTES:
        raise SettingsImportError("too_large")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise SettingsImportError("not_json") from exc
    if not isinstance(payload, dict) or payload.get("format") != FORMAT or not isinstance(payload.get("settings"), dict):
        raise SettingsImportError("wrong_format")
    if not isinstance(payload.get("version"), int) or payload["version"] > VERSION:
        raise SettingsImportError("newer_version")
    defaults = SettingsConfig()
    known = {f.name for f in fields(SettingsConfig)}
    values = asdict(current)
    applied, skipped = [], []
    for name, value in payload["settings"].items():
        if (name not in known or not _exportable(name) or name in GUARDED_FIELDS
                or not _same_type(getattr(defaults, name), value)):
            skipped.append(str(name))
            continue
        if values.get(name) != value:
            values[name] = value
            applied.append(name)
    return SettingsConfig(**values), sorted(applied), sorted(skipped)
