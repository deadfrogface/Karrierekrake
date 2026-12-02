"""Ausgelagert aus cv_parser_sections.py (Dateigröße); cv_parser_sections importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import logging
import re
from dataclasses import dataclass
from typing import Any
from core.licence_words import LEADING_CLASS_PREFIX_PATTERN
from core.cv_sections import is_heading_value as _is_heading_value


logger = logging.getLogger("karrierekrake")


_MONTH = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)


_DATE = (
    rf"(?:{_MONTH}\s+\d{{4}}|"
    r"\d{1,2}\.\d{1,2}\.\d{2,4}|"
    r"\d{1,2}[./]\d{4}|"
    r"\d{4})"
)


_END = rf"(?:{_DATE}|heute|aktuell|present|current|ohne\s+abschluss|abgebrochen|abbruch)"


_PERIOD = re.compile(
    rf"(?P<start>(?:Seit|seit)\s+{_DATE}|{_DATE})\s*[–\-—]\s*(?P<end>{_END})",
    re.IGNORECASE,
)


_SINCE = re.compile(rf"^(?:Seit|seit)\s+(?P<start>{_DATE})\s*$", re.IGNORECASE)


_SINCE_INLINE = re.compile(
    rf"^(?:Seit|seit)\s+(?P<start>{_DATE})\s*[–\-—]?\s+(?P<title>.+)$",
    re.IGNORECASE,
)


# Standalone date line (split ranges: "01/2018" then "06/2020" on the next line).
_DATE_ONLY_LINE = re.compile(rf"^(?P<date>{_DATE})\s*$", re.IGNORECASE)


_ABSCHLUSS = re.compile(
    rf"Abschluss\s*:\s*(?P<date>{_DATE})",
    re.IGNORECASE,
)


_LEVEL = re.compile(
    r"\b("
    r"[ABC][12]|"
    r"Muttersprache|Muttersprachler(?:in)?|"
    r"native(?:\s+speaker)?|"
    r"mother\s+tongue|maternal\s+language|"
    r"langue\s+maternelle|langue\s+natale|"
    r"moedertaal|"
    r"l[ií]ngua\s+materna|"
    r"mammesprooch|"
    r"ojczysty|"
    r"modersm[aå]l|"
    r"materni\s+jezik|materinski\s+jezik|"
    r"rodil[yý]\s+mluv[cč][ií]"
    r")\b",
    re.IGNORECASE,
)


# EU driving licence class tokens (normalized uppercase).
# Order matters for alternation: longer tokens first so BE matches before B, C1E before C1, etc.
_LICENSE_CLASS = re.compile(
    r"\b(AM|A1|A2|A|B1|BE|B|C1E|C1|CE|C|D1E|D1|DE|D|L|T)\b",
    re.IGNORECASE,
)


_DEGREE_HINT = re.compile(
    r"(?i)\b("
    r"bachelor|master|b\.?a\.?|b\.?sc\.?|bcom|m\.?a\.?|m\.?sc\.?|mba|"
    r"ausbildung|kaufmann|kauffrau|abitur|fachabitur|realschule|"
    r"hauptschule|mittlere\s+reife|fachhochschulreife|studium|"
    r"promotion|diplom|ihk|university|hochschule|college|a\s*levels?"
    r")\b"
)


# Overlap with CEFR language levels — only accept with explicit licence context.
_AMBIGUOUS_LICENCE_CEFR = frozenset({"A1", "A2", "B1", "C1"})


_LICENCE_CONTEXT = re.compile(
    r"(?i)(führerschein|fuehrerschein|fahrerlaubnis|fahrerlaubnis|"
    r"klasse|klassen|category|categories|driving\s*licen)"
)


def normalize_driving_license(raw: str | list[str]) -> list[str]:
    """Normalize German/EU licence text to class codes like ``B``, ``BE``, ``C1``.

    Bare CEFR-overlapping tokens (A1/A2/B1/C1) are ignored unless the chunk
    contains licence context (``Klasse``, ``Führerschein``, …) or an unambiguous
    licence class (``B``, ``BE``, ``C``, …) on the same chunk.
    """
    chunks = raw if isinstance(raw, list) else [raw]
    found: list[str] = []
    for chunk in chunks:
        text = str(chunk or "").strip()
        if not text or _is_heading_value(text):
            continue
        codes = [m.group(1).upper() for m in _LICENSE_CLASS.finditer(text)]
        if not codes:
            continue
        has_context = bool(_LICENCE_CONTEXT.search(text))
        has_unambiguous = any(c not in _AMBIGUOUS_LICENCE_CEFR for c in codes)
        for code in codes:
            if code in _AMBIGUOUS_LICENCE_CEFR and not (has_context or has_unambiguous):
                continue
            if code not in found:
                found.append(code)
    return found


# Canonical EU class order for display. Only an exact token from this list is
# reordered. Anything else is kept verbatim so a later drawer save cannot drop it.
_LICENSE_DISPLAY_ORDER: tuple[str, ...] = (
    "AM",
    "A1",
    "A2",
    "A",
    "B1",
    "B",
    "BE",
    "C1",
    "C1E",
    "C",
    "CE",
    "D1",
    "D1E",
    "D",
    "DE",
    "L",
    "T",
)


def _license_chunks(raw: str | list | None) -> list[str]:
    """Copy licence text out of a string, list, or sourced entries. Does not mutate ``raw``."""
    if raw is None:
        return []
    if isinstance(raw, str):
        text = raw.strip()
        return [text] if text else []
    chunks: list[str] = []
    for item in raw:
        if isinstance(item, dict):
            text = str(item.get("value") or item.get("text") or "")
        else:
            value = getattr(item, "value", None)
            text = str(item if value is None else value)
        text = text.strip()
        if text:
            chunks.append(text)
    return chunks


# Commas, "und"/"and" and slashes always separate licence pieces.
# Whitespace splits a piece only when every part is a known class.
_LICENSE_DELIM_SPLIT = re.compile(r"\s*(?:,|/|\bund\b|\band\b)\s*")


_RECOGNISED_LICENCE_CLASSES = frozenset(_LICENSE_DISPLAY_ORDER)


def _split_licence_text(text: str) -> list[str]:
    """Turn one licence string into tokens without tearing unknown phrases apart.

    ``B, BE`` and ``B BE`` become ``B`` and ``BE``. ``Klasse 3``, ``CE 95`` and
    ``B96 (Anhänger)`` stay whole, because a space splits only when every
    resulting part is a class from ``_LICENSE_DISPLAY_ORDER``.
    """
    raw = text.strip()
    if not raw:
        return []
    pieces = [part.strip() for part in _LICENSE_DELIM_SPLIT.split(raw) if part.strip()]
    tokens: list[str] = []
    for piece in pieces:
        parts = piece.split()
        if len(parts) > 1 and all(part.upper() in _RECOGNISED_LICENCE_CLASSES for part in parts):
            tokens.extend(parts)
        else:
            tokens.append(piece)
    return tokens


def _order_license_codes(codes: list[str]) -> list[str]:
    rank = {code: pos for pos, code in enumerate(_LICENSE_DISPLAY_ORDER)}
    seen: list[str] = []
    for code in codes:
        token = str(code or "").strip().upper()
        if token and token not in seen:
            seen.append(token)
    known = sorted((code for code in seen if code in rank), key=lambda code: rank[code])
    unknown = [code for code in seen if code not in rank]
    return known + unknown


# Base classes that have a trailer-E variant. A lone ``E`` is appended to the
# class directly before it; the base class itself stays.
_LICENSE_E_VARIANT: dict[str, str] = {
    "B": "BE",
    "C": "CE",
    "C1": "C1E",
    "D": "DE",
    "D1": "D1E",
}


@dataclass(frozen=True)
class LicenceReading:
    """One read of stored licence values. The file is not rewritten.

    ``display`` is what the UI and the summary show. Matching uses those
    classes plus :func:`leading_driving_class` on a verbatim phrase.
    ``evidence`` is what a cover letter may state: a class built by recovering
    fragments is not evidence until the stored list itself contains that class.
    ``uncertain`` holds ``A``, ``C`` or ``D`` that cannot be completed because
    the list still contains a one-digit remnant. ``recovered`` is true when
    the stored list contains a one-character fragment (a lone ``E``, a lone
    ``M``, or one digit).
    """

    display: list[str]
    evidence: list[str]
    uncertain: list[str]
    recovered: bool


def _flat_licence_tokens(raw: str | list | None) -> list[str]:
    tokens: list[str] = []
    for chunk in _license_chunks(raw):
        text = chunk.strip()
        if not text or not any(ch.isalnum() for ch in text):
            continue
        for piece in _split_licence_text(text):
            piece = piece.strip()
            if piece and any(ch.isalnum() for ch in piece):
                tokens.append(piece)
    return tokens


def _single_char_fragment(token: str) -> bool:
    """A leftover from the old character split: lone ``E``, lone ``M``, or one digit."""
    text = token.strip()
    if len(text) != 1:
        return False
    folded = text.upper()
    return folded in {"E", "M"} or text.isdigit()


def _one_digit(token: str) -> bool:
    """One digit. ``95`` is a code suffix, not a remnant of the old split."""
    text = token.strip()
    return len(text) == 1 and text.isdigit()


# Longer classes first. A class is a whole token, never a prefix of B96.
_LICENCE_CLASS_CODES: tuple[str, ...] = (
    "C1E",
    "D1E",
    "C1",
    "D1",
    "BE",
    "CE",
    "DE",
    "AM",
    "A1",
    "A2",
    "B1",
    "A",
    "B",
    "C",
    "D",
    "L",
    "T",
)


# After a hyphen the class stays only for these words: B-Führerschein, B-licence.
_HYPHEN_KEEPS_CLASS = re.compile(
    r"(?:führerschein|fuehrerschein|fahrerlaubnis|klasse|licen[cs]e)\b",
    re.IGNORECASE,
)


_LEADING_CLASS_PREFIX = re.compile(LEADING_CLASS_PREFIX_PATTERN, re.IGNORECASE)


def _licence_class_tail_rejects(text: str, end: int) -> bool:
    """True when the characters after a class code disqualify that code.

    ``+`` and ``#`` always do (``C++``, ``C#``). ``.`` does only when a letter
    follows (``B.Sc.``, ``D.I.Y.``); ``Klasse B.`` stays ``B``. ``-`` does only
    when the next word is not Führerschein, Fahrerlaubnis, Klasse, licence or
    license, so ``T-Systems`` drops out and ``B-Führerschein`` stays.
    """
    if end >= len(text):
        return False
    nxt = text[end]
    if nxt.isalnum():
        return True
    if nxt in "+#":
        return True
    if nxt == ".":
        after = text[end + 1 : end + 2]
        return bool(after) and after.isalpha()
    if nxt == "-":
        return _HYPHEN_KEEPS_CLASS.match(text[end + 1 :]) is None
    return False


def _iter_licence_classes(text: str) -> list[tuple[int, str]]:
    """``(start, CODE)`` for every class that survives the punctuation rule."""
    raw = text or ""
    upper = raw.upper()
    found: list[tuple[int, str]] = []
    i = 0
    limit = len(raw)
    while i < limit:
        if i > 0 and raw[i - 1].isalnum():
            i += 1
            continue
        accepted = ""
        step = 1
        for code in _LICENCE_CLASS_CODES:
            size = len(code)
            if not upper.startswith(code, i):
                continue
            if _licence_class_tail_rejects(raw, i + size):
                continue
            accepted = code
            step = size
            break
        if accepted:
            found.append((i, accepted))
        i += step
    return found


def licence_class_tokens(text: str) -> list[str]:
    """Class codes in ``text``, using :func:`_licence_class_tail_rejects`.

    The cover-letter guard and :func:`leading_driving_class` both use this
    scan, so a hyphen or a dot means the same thing in a profile entry and
    in a sentence.
    """
    return [code for _start, code in _iter_licence_classes(text)]


def leading_driving_class(entry: str) -> str:
    """Class at the start of one verbatim entry.

    ``Klasse B``, ``Führerschein der Klasse B``, ``Klassen B``,
    ``Führerscheinklassen B``, ``Kl. B``, ``Driving licence: B`` and
    ``Category B`` yield ``B``. ``Fahrerlaubnis der Klasse CE`` yields ``CE``.
    ``Klasse 3`` yields nothing. ``C++``, ``B.Sc.`` and ``T-Systems`` yield
    nothing. ``Klasse B.`` yields ``B``. The stored text is not rewritten.
    """
    text = (entry or "").strip()
    while text:
        prefix = _LEADING_CLASS_PREFIX.match(text)
        if prefix is None:
            break
        text = text[prefix.end() :]
    found = _iter_licence_classes(text)
    if not found or found[0][0] != 0:
        return ""
    return found[0][1]


def _classes_spelled_after_licence_words(text: str) -> list[str] | None:
    """Class codes when ``text`` is only shared licence words plus classes.

    ``Führerscheinklasse C`` is ``C``. ``Klassen B`` is ``B``. ``Klasse 3``,
    ``CE 95`` and ``Klasse B.`` stay phrases, so this returns ``None``.
    """
    rest = text.strip()
    peeled = False
    while rest:
        prefix = _LEADING_CLASS_PREFIX.match(rest)
        if prefix is None:
            break
        peeled = True
        rest = rest[prefix.end() :].lstrip()
    if not peeled or not rest:
        return None
    pieces = [part.strip() for part in _LICENSE_DELIM_SPLIT.split(rest) if part.strip()]
    codes: list[str] = []
    for piece in pieces:
        parts = piece.split()
        if parts and all(part.upper() in _RECOGNISED_LICENCE_CLASSES for part in parts):
            codes.extend(part.upper() for part in parts)
            continue
        return None
    return codes or None


def _evidence_using_licence_words(display: list[str]) -> list[str]:
    codes: list[str] = []
    phrases: list[str] = []
    for item in display:
        spelled = _classes_spelled_after_licence_words(item)
        if spelled:
            codes.extend(spelled)
        elif item.upper() in _RECOGNISED_LICENCE_CLASSES:
            codes.append(item.upper())
        else:
            phrases.append(item)
    ordered = _order_license_codes(codes)
    return ordered + phrases


# User-facing label when a field is simply absent from the CV — not a parser crash.
MISSING_IN_DOCUMENT = "Im Dokument nicht gefunden"


def field_confidence(value: Any) -> str:
    """Return ``high`` / ``low`` / ``Im Dokument nicht gefunden`` for empty values."""
    if value is None:
        return MISSING_IN_DOCUMENT
    if isinstance(value, (list, dict, str)) and not value:
        return MISSING_IN_DOCUMENT
    if isinstance(value, list) and all(not str(v).strip() for v in value):
        return MISSING_IN_DOCUMENT
    return "high"


def _split_language_chunks(line: str) -> list[str]:
    """Split one line that may contain several language/level pairs."""
    # "English - Native | German - B2 | French - A2"
    # "Deutsch: Muttersprache; Englisch: B2"
    # Do NOT split "Deutsch | C2" (single pair).
    level_hits = len(_LEVEL.findall(line))
    seps = len(re.findall(r"[|;]", line))
    if seps >= 1 and level_hits >= 2:
        return [p.strip() for p in re.split(r"\s*[|;]\s*", line) if p.strip()]
    if re.search(r",\s*[A-Za-zÄÖÜäöüßÀ-ÖØ-öø-ÿ].*", line, re.I) and level_hits >= 2:
        # "Deutsch C2, Englisch B2, Tschechisch A2"
        return [p.strip() for p in re.split(r"\s*,\s*", line) if p.strip()]
    return [line]


# Real spoken/written languages only (DE + EN names). Never treat software,
# soft skills, or Weiterbildungen as Sprachen.
_KNOWN_LANGUAGES = frozenset(
    {
        "deutsch",
        "englisch",
        "französisch",
        "franzoesisch",
        "spanisch",
        "italienisch",
        "portugiesisch",
        "niederländisch",
        "niederlaendisch",
        "holländisch",
        "hollaendisch",
        "russisch",
        "polnisch",
        "tschechisch",
        "slowakisch",
        "ungarisch",
        "rumänisch",
        "rumaenisch",
        "bulgarisch",
        "griechisch",
        "türkisch",
        "tuerkisch",
        "arabisch",
        "hebräisch",
        "hebraeisch",
        "chinesisch",
        "japanisch",
        "koreanisch",
        "schwedisch",
        "norwegisch",
        "dänisch",
        "daenisch",
        "finnisch",
        "isländisch",
        "islaendisch",
        "kroatisch",
        "serbisch",
        "bosnisch",
        "slowenisch",
        "ukrainisch",
        "weißrussisch",
        "weissrussisch",
        "litauisch",
        "lettisch",
        "estnisch",
        "albanisch",
        "vietnamesisch",
        "thailändisch",
        "thailaendisch",
        "hindi",
        "persisch",
        "farsi",
        "kurdisch",
        "latein",
        "german",
        "english",
        "french",
        "spanish",
        "italian",
        "portuguese",
        "dutch",
        "russian",
        "polish",
        "czech",
        "slovak",
        "hungarian",
        "romanian",
        "bulgarian",
        "greek",
        "turkish",
        "arabic",
        "hebrew",
        "chinese",
        "mandarin",
        "cantonese",
        "japanese",
        "korean",
        "swedish",
        "norwegian",
        "danish",
        "finnish",
        "icelandic",
        "croatian",
        "serbian",
        "bosnian",
        "slovenian",
        "ukrainian",
        "belarusian",
        "lithuanian",
        "latvian",
        "estonian",
        "albanian",
        "vietnamese",
        "thai",
        "persian",
        "latin",
        "sign language",
        "gebärdensprache",
        "gebaerdensprache",
        "dgs",
        # Additional real languages seen in DE CVs / minority languages
        "romanes",
        "romani",
        "romanesisch",
        "sinti",
        "romanes-sintitikes",
        # Endonyms / autonyms commonly printed on multilingual EU CVs
        "français",
        "francais",
        "nederlands",
        "português",
        "portugues",
        "español",
        "espanol",
        "italiano",
        "polski",
        "čeština",
        "cestina",
        "česky",
        "cesky",
        "dansk",
        "svenska",
        "norsk",
        "suomi",
        "magyar",
        "română",
        "romana",
        "slovenčina",
        "slovencina",
        "slovenščina",
        "slovenscina",
        "hrvatski",
        "српски",
        "lëtzebuergesch",
        "letzebuergesch",
        "luxembourgish",
        "luxembourgeois",
        "català",
        "catala",
        "euskara",
        "galego",
    }
)
