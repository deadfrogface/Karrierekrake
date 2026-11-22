"""The user's own cover-letter templates: save, choose, delete, and make one from a letter they wrote.

A template is plain text with placeholders such as {company}. The letter is still built by the normal writer
and checked by the cover guard; a template only changes the wording around the checked facts.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from core.platform_paths import user_data_dir

DEFAULT_SETTING = "templates/cover_letter.txt"
MAX_CHARS = 20_000
PLACEHOLDERS = {
    "salutation": "Anrede (z. B. „Sehr geehrte Frau …“)",
    "company": "Firma",
    "company_bei": "„bei“ + Firma, richtig gebeugt",
    "job_title": "Stellentitel",
    "position_phrase": "Stelle für den Einleitungssatz",
    "experience_sentence": "Satz zu deiner Erfahrung (geprüft)",
    "skills": "passende Kenntnisse (geprüft)",
    "full_name": "dein Name",
}
_SALUTATION = re.compile(r"^\s*(sehr geehrte[^\n,]*|hallo[^\n,]*|liebe[^\n,]*|guten tag[^\n,]*|dear[^\n,]*|hello[^\n,]*)(,?)",
                         re.I)


@dataclass(frozen=True)
class Template:
    name: str
    path: Path


def templates_dir() -> Path:
    path = user_data_dir() / "templates"
    path.mkdir(parents=True, exist_ok=True)
    return path


def list_templates() -> list[Template]:
    return sorted((Template(p.stem, p) for p in templates_dir().glob("*.txt") if p.is_file()),
                  key=lambda t: t.name.lower())


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^\w\- äöüÄÖÜß]", "", (name or "").strip())[:60].strip()
    if not cleaned:
        raise ValueError("name_missing")
    return cleaned


def save_template(name: str, text: str) -> Path:
    body = (text or "").replace("\r\n", "\n").strip()
    if not body:
        raise ValueError("text_missing")
    if len(body) > MAX_CHARS:
        raise ValueError("text_too_long")
    path = templates_dir() / f"{_safe_name(name)}.txt"
    path.write_text(body + "\n", encoding="utf-8")
    return path


def delete_template(path: str | Path) -> None:
    """Only files inside the templates folder can be deleted."""
    target = Path(path).resolve()
    if target.parent != templates_dir().resolve() or target.suffix != ".txt":
        raise ValueError("not_a_template")
    target.unlink(missing_ok=True)


def is_user_template(setting: str) -> bool:
    try:
        return Path(setting).resolve().parent == templates_dir().resolve()
    except (OSError, ValueError):
        return False


def template_from_letter(text: str, *, company: str = "", position: str = "", full_name: str = "") -> tuple[str, list[str]]:
    """Turn a letter the user wrote into a template. Returns (template, placeholders that were inserted).

    Braces in the letter are kept as text; company, position, name and the salutation become placeholders.
    """
    body = (text or "").replace("\r\n", "\n").strip()
    body = body.replace("{", "{{").replace("}", "}}")
    used: list[str] = []
    for value, key in ((company, "company"), (position, "job_title"), (full_name, "full_name")):
        value = (value or "").strip()
        if len(value) >= 2:
            pattern = re.compile(re.escape(value), re.I)
            if pattern.search(body):
                body = pattern.sub("{" + key + "}", body)
                used.append(key)
    match = _SALUTATION.match(body)
    if match:
        body = "{salutation}," + body[match.end():]
        used.append("salutation")
    return body, used
