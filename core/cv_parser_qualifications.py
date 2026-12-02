"""Ausgelagert aus cv_parser.py (Dateigröße); cv_parser importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import re
from typing import Any
from core.config import QualificationsConfig, parse_qualifications
from core.cv_parser_sections import LicenceReading, _KNOWN_LANGUAGES, _LICENSE_DISPLAY_ORDER, _LICENSE_E_VARIANT, _as_sequence, _evidence_using_licence_words, _flat_licence_tokens, _one_digit, _order_license_codes, _single_char_fragment


def read_driving_classes(raw: str | list | None) -> LicenceReading:
    """Normalise stored licence values for every reader.

    Accepts a list of sourced entries, a list of strings, or one string.
    Known classes are deduplicated and ordered. Unknown phrases stay verbatim
    (``B96``, ``Klasse 3``, ``CE 95``). A lone ``E`` is appended to ``B``, ``C``,
    ``C1``, ``D`` or ``D1`` directly before it, and that base stays.
    ``[B, E]`` is therefore ``B, BE``. A lone ``E`` with no such base is dropped,
    the same way a digit is dropped. A ``1`` directly after ``C`` or ``D``
    rebuilds ``C1`` or ``D1``; ``[C, 1, E]`` rebuilds the single class ``C1E``.
    ``A`` before ``1`` or ``2`` rebuilds ``A1`` or ``A2``. ``A`` before ``M``
    rebuilds ``AM``. When the list contains a one-digit remnant, a bare ``A``,
    ``C`` or ``D`` without that following digit is uncertain: it is not a
    display class, not a match and not letter evidence. A multi-digit token
    such as ``95`` does not make ``C`` uncertain. Pure digits never become
    their own class. ``CE 95`` is not rebuilt from leftover ``9`` and ``5``.

    Does not mutate ``raw`` and does not write the profile file.
    """
    tokens = _flat_licence_tokens(raw)
    if not tokens:
        return LicenceReading([], [], [], False)
    known = set(_LICENSE_DISPLAY_ORDER)
    has_digits = any(_one_digit(token) for token in tokens)
    recovered = any(_single_char_fragment(token) for token in tokens)
    recognised: list[str] = []
    recognised_direct: list[bool] = []
    unknown: list[str] = []
    seen_unknown: set[str] = set()
    uncertain: list[str] = []
    seen_uncertain: set[str] = set()
    previous: int | None = None

    def add_unknown(text: str) -> None:
        nonlocal previous
        key = text.casefold()
        if key not in seen_unknown:
            seen_unknown.add(key)
            unknown.append(text)
        previous = None

    def add_uncertain(code: str) -> None:
        nonlocal previous
        if code not in seen_uncertain:
            seen_uncertain.add(code)
            uncertain.append(code)
        previous = None

    stored_exact: set[str] = set()
    for token in tokens:
        if _single_char_fragment(token) or token.isdigit():
            continue
        folded = token.upper()
        stored_exact.add(folded if folded in known else token)

    i = 0
    while i < len(tokens):
        text = tokens[i]
        folded = text.upper()
        if folded.isdigit():
            previous = None
            i += 1
            continue
        if folded == "E":
            base = recognised[previous] if previous is not None else ""
            variant = _LICENSE_E_VARIANT.get(base)
            if variant and previous is not None:
                if recognised_direct[previous]:
                    recognised.append(variant)
                    recognised_direct.append(False)
                else:
                    # Fragments of one old token, such as C + 1 + E → C1E.
                    recognised[previous] = variant
                previous = None
            else:
                # A lone E with no base is a fragment, not a class.
                previous = None
            i += 1
            continue
        if folded == "M":
            previous = None
            i += 1
            continue
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        after = tokens[i + 2] if i + 2 < len(tokens) else ""
        if folded == "A" and nxt in {"1", "2"}:
            recognised.append(f"A{nxt}")
            recognised_direct.append(False)
            previous = None
            i += 2
            continue
        if folded == "A" and nxt.upper() == "M":
            recognised.append("AM")
            recognised_direct.append(False)
            previous = None
            i += 2
            continue
        if folded == "A" and has_digits:
            add_uncertain("A")
            i += 1
            continue
        if folded in {"C", "D"} and nxt == "1":
            code = f"{folded}1E" if after.upper() == "E" else f"{folded}1"
            recognised.append(code)
            recognised_direct.append(False)
            previous = None if code.endswith("E") else len(recognised) - 1
            i += 3 if code.endswith("E") else 2
            continue
        if folded in {"C", "D"} and has_digits:
            add_uncertain(folded)
            # The trailer fragment belonged to the class we will not assert.
            if i + 1 < len(tokens) and tokens[i + 1].upper() == "E":
                i += 2
            else:
                i += 1
            continue
        if folded in known:
            recognised.append(folded)
            recognised_direct.append(True)
            previous = len(recognised) - 1 if folded in _LICENSE_E_VARIANT else None
            i += 1
            continue
        add_unknown(text)
        i += 1

    display = _order_license_codes(recognised) + unknown
    if recovered:
        evidence = [code for code in display if code in stored_exact]
    else:
        # Display stays the stored phrase. Evidence uses the shared licence
        # words, so „Führerscheinklasse C“ and „Klassen B und C“ yield classes.
        evidence = _evidence_using_licence_words(display)
    return LicenceReading(display, evidence, uncertain, recovered)


def driving_classes_for_display(raw: str | list | None) -> list[str]:
    """Display classes from :func:`read_driving_classes`. Does not write the file."""
    return read_driving_classes(raw).display


def _normalize_lang_level(level: str, meta: str = "", full_line: str = "") -> str:
    level = (level or "").strip()
    meta = (meta or "").strip()
    blob = f"{meta} {level} {full_line}"
    cefr = re.findall(r"\b([ABC][12])\b", blob, re.I)
    low = blob.lower()
    native = (
        "muttersprach" in low
        or "mother tongue" in low
        or "maternal language" in low
        or "langue maternelle" in low
        or "langue natale" in low
        or "moedertaal" in low
        or "lingua materna" in low
        or "língua materna" in low
        or "mammesprooch" in low
        or "ojczysty" in low
        or "modersmål" in low
        or "modersmal" in low
        or "materni jezik" in low
        or "materinski jezik" in low
        or "rodilý mluvčí" in low
        or "rodily mluvci" in low
        or re.search(r"\bnative(?:\s+speaker)?\b", low)
    )
    # Teamlead 19.10.2026: „Muttersprache (C2)“ keeps the native class next to
    # the CEFR level; C2 alone is never native for the cover guard.
    # Only with C2 (native and below C2 contradict) and never when the native
    # wording names another language („Englisch C2 (Muttersprache: Deutsch)“).
    if cefr:
        level_c = cefr[-1].upper()
        named = re.search(
            r"(?:muttersprach\w*|native(?:\s+speaker)?|mother\s+tongue)\s*(?:[:=\-–—]|ist|is)?\s*([a-zäöüß]+)", low
        )
        other = bool(named and named.group(1) in _KNOWN_LANGUAGES)
        return f"native ({level_c})" if native and level_c == "C2" and not other else level_c
    if native:
        return "native"
    if re.fullmatch(r"[ABC][12]", level, re.I):
        return level.upper()
    return level


def parsed_to_qualifications(parsed: dict[str, Any]) -> QualificationsConfig:

    def _as_sourced(items: Any) -> list[dict[str, str]]:
        out = []
        for s in _as_sequence(items):
            if isinstance(s, dict):
                val = str(s.get("value") or s.get("name") or s.get("text") or "").strip()
                if val:
                    out.append({"value": val, "source": "cv"})
            elif str(s).strip():
                out.append({"value": str(s).strip(), "source": "cv"})
        return out

    return parse_qualifications(
        {
            "skills": _as_sourced(parsed.get("skills") or []),
            "software": _as_sourced(parsed.get("software") or []),
            # New imports persist this normalised list. A lone ``E`` after a
            # class with an E variant is stored together with that base class
            # (``[B, E]`` → ``B, BE``). This step does not undo an upstream
            # split of ``Klassen B und BE`` into ``[B, E]``; that stays with
            # the Data Engine. Unrecognised phrases such as ``Klasse 3`` and
            # ``CE 95`` are stored verbatim when they still reach this step.
            "driving_license": [
                {"value": code, "source": "cv"}
                for code in driving_classes_for_display(
                    _as_sequence(parsed.get("driving_license") or [])
                )
            ],
            "languages": _as_sequence(parsed.get("languages") or []),
            "education": parsed.get("education") or [],
            "work_experience": parsed.get("work_experience") or [],
            "certificates": parsed.get("certificates") or [],
        }
    )
