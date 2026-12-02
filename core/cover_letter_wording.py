"""Ausgelagert aus cover_letter.py (Dateigröße); cover_letter importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import hashlib
import logging
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any
from core.config import AppConfig, ExperienceEntry
from core.contacts.writer_contract import WriterContactClaims, build_writer_claims
from core.matcher import _is_glue_token, _norm
from core.models import Job
from core.text_normalize import clean_company, clean_text


DEFAULT_TEMPLATE = """{salutation},

die {position_phrase} bei {company_bei} bietet mir die Möglichkeit, meine berufliche Erfahrung gezielt einzubringen.

{experience_sentence}

{skills}

Gerne erläutere ich Ihnen in einem persönlichen Gespräch, wie ich Ihre Aufgaben mit meiner Erfahrung unterstützen kann.

Mit freundlichen Grüßen
{full_name}
"""


ENGLISH_TEMPLATE = """{salutation},

I am applying for the {job_title} position at {company}.

{experience_sentence}

{skills}

I would welcome the opportunity to discuss my experience with you.

Sincerely,
{full_name}
"""


_ENGLISH_AD_WORDS = frozenset({
    "the", "we", "our", "and", "with", "for", "you", "your", "are",
    "will", "role", "requirements", "experience", "skills", "apply",
    "please", "work", "team", "offer",
})


_GERMAN_AD_WORDS = frozenset({
    "der", "die", "das", "und", "mit", "für", "wir", "sie", "ihre",
    "erfahrung", "kenntnisse", "bewerbung", "stellen", "aufgaben",
    "voraussetzungen", "bieten", "suchen", "bei",
})


def _ad_language(description: str) -> str:
    """Choose English only when the ad supplies clear language evidence.

    Tool names, a foreign company name, or a single translated job title do
    not change the letter language. Ambiguous short ads retain German.
    """
    words = re.findall(r"[^\W\d_]+", description.casefold(), flags=re.UNICODE)
    english = sum(word in _ENGLISH_AD_WORDS for word in words)
    german = sum(word in _GERMAN_AD_WORDS for word in words)
    distinct = len(_ENGLISH_AD_WORDS.intersection(words))
    return "en" if english >= 4 and distinct >= 3 and english > german * 2 else "de"


def _gender_canonical(token: str) -> str:
    """One stem for gendered job titles. Not a list of occupations.

    ``-frau`` and ``-mann`` share the ``-mann`` stem, so Industriekauffrau
    and Industriekaufmann are the same title. A trailing ``-in`` drops when
    the stem stays at least five letters (Sachbearbeiterin, Disponentin).
    Markers such as ``(m/w/d)`` never become tokens: parentheses already end
    a word, and the letters inside are shorter than three.
    """
    if len(token) >= 8 and token.endswith("frau"):
        return token[:-4] + "mann"
    if len(token) >= 7 and token.endswith("in"):
        stem = token[:-2]
        if len(stem) >= 5:
            return stem
    return token


def _sequence_in(haystack: list[str], needle: list[str]) -> bool:
    width = len(needle)
    if not width or width > len(haystack):
        return False
    for index in range(len(haystack) - width + 1):
        if haystack[index : index + width] == needle:
            return True
    return False


# Longer endings before shorter ones so "em" is not eaten by "e".
_INFLECTION_ENDING = r"(?:em|en|er|es|e|s)?"


# Whole company field. Matched with the same inflection normalizer as bans.
_COMPANY_PLACEHOLDER_BASES = (
    "Ihr Unternehmen",
    "Firma 0",
    "Firma",
    "Unternehmen",
    "Company",
    "the company",
    "Musterfirma",
    "Platzhalter",
)


# Compiled once. collapse_phrase, company placeholders, and the numbered
# "Firma N" stand-in must not compile again per call or per job.
_WS = re.compile(r"\s+")


_NEVER = re.compile(r"(?!)")


_FIRMA_PLACEHOLDER = re.compile(r"firma(?:\s*\d+)?")


_SKILL_SPLIT = re.compile(r"[,/|]")


_TITLE_PART = re.compile(r"[A-Za-zÄÖÜäöüß0-9]{3,}")


_CONTENT_TOKEN = re.compile(r"[a-z0-9äöüß]{3,}")


_SURFACE_WORD = re.compile(r"[A-Za-zÄÖÜäöüß0-9]+")


_REQ_SPLIT = re.compile(r"[|\s]+")


# A period, comma, or line break ends a product name. ``SAP. Excel`` is two
# requirements. Spaces and hyphens stay inside ``SAP Business One``.
_PHRASE_BREAK = frozenset(".;:!?,\n/|()[]\"'«»–—")


def collapse_phrase(text: str) -> str:
    """Casefold and collapse whitespace. The shared first step of phrase match."""
    return _WS.sub(" ", (text or "").casefold()).strip()


def _compile_phrase(phrase: str) -> re.Pattern[str]:
    """Build one inflection pattern. Callers cache the result."""
    words = [word for word in collapse_phrase(phrase).split(" ") if word]
    if not words:
        return _NEVER
    body = r"\s+".join(re.escape(word) + _INFLECTION_ENDING for word in words)
    return re.compile(rf"(?<!\w){body}(?!\w)")


# Phrase text -> compiled pattern. Static bans are filled at import.
# Profile tokens go through ``cached_profile_evidence`` instead of this dict.
_PHRASE_CACHE: dict[str, re.Pattern[str]] = {}


def phrase_pattern(phrase: str) -> re.Pattern[str]:
    """Word-sequence pattern for one banned or placeholder phrase.

    Rules: casefold, collapse whitespace, then each word may take one optional
    German ending ``-e``, ``-em``, ``-en``, ``-er``, ``-es``, or ``-s``.
    The match is bounded by non-word characters, so ``Unternehmen`` does not
    hit ``Unternehmensberatung`` or ``Unternehmung``.

    The compiled pattern is reused. A repeated phrase does not compile again.
    """
    key = collapse_phrase(phrase)
    cached = _PHRASE_CACHE.get(key)
    if cached is not None:
        return cached
    compiled = _compile_phrase(phrase) if key else _NEVER
    _PHRASE_CACHE[key] = compiled
    return compiled


_COMPANY_PATTERNS = tuple(phrase_pattern(base) for base in _COMPANY_PLACEHOLDER_BASES)


def phrase_in_text(text: str, phrase: str) -> bool:
    """True when ``phrase`` occurs in ``text``, including inflected forms."""
    if not collapse_phrase(phrase) or not collapse_phrase(text):
        return False
    return phrase_pattern(phrase).search(collapse_phrase(text)) is not None


def phrase_equals(text: str, phrase: str) -> bool:
    """True when the whole of ``text`` is ``phrase`` or an inflected form."""
    if not collapse_phrase(phrase) or not collapse_phrase(text):
        return False
    return phrase_pattern(phrase).fullmatch(collapse_phrase(text)) is not None


def _normalized_company(job: Job) -> str:
    return clean_company(getattr(job, "company", "")).strip(" .,-")


def _company_missing(job: Job) -> bool:
    """True when the ad has no real employer name.

    Runs before the template. Empty text is missing. A placeholder base such
    as ``Ihr Unternehmen`` or ``Firma 0`` also matches inflected forms
    (``Ihrem Unternehmen``, ``Ihres Unternehmens``) via ``phrase_equals``.
    """
    company = _normalized_company(job)
    if not company:
        return True
    folded = collapse_phrase(company)
    # Patterns were compiled at import. The loop only runs fullmatch.
    if any(pattern.fullmatch(folded) for pattern in _COMPANY_PATTERNS):
        return True
    return _FIRMA_PLACEHOLDER.fullmatch(folded) is not None


_CONTACT_MARK = re.compile(
    r"(?i)(?:ihre[rn]?[ \t]+)?ansprechpartner(?:in)?"
    r"(?:[^\n]{0,80}?\b(?:ist|:))"
    r"[ \t]*((?:frau|herr)[ \t]+(?:(?:prof|dr|dipl)\.?[ \t]+)*"
    r"[A-ZÄÖÜ][\wÄÖÜäöüß\-]+(?:[ \t]+[A-ZÄÖÜ][\wÄÖÜäöüß\-]+)*)"
)


_KONTAKT_NAME = re.compile(
    r"(?m)^Kontakt[ \t]*\n([A-ZÄÖÜ][a-zäöüß]+(?:[ \t]+[A-ZÄÖÜ][a-zäöüß\-]+)+)[ \t]*$"
)


_CONTACT_HINT = re.compile(r"(?im)ansprechpartner|^\s*Kontakt\s*$")


_NAME_TITLE = frozenset({"dr", "prof", "dipl", "ing", "med"})


def _surname_and_titles(raw: str) -> tuple[str, str]:
    titles: list[str] = []
    names: list[str] = []
    for part in raw.replace(",", " ").split():
        bare = part.casefold().rstrip(".")
        if bare in {"frau", "herr"}:
            continue
        if bare in _NAME_TITLE:
            titles.append(part if part.endswith(".") else part + ".")
            continue
        names.append(part.strip(".,;:"))
    surname = names[-1] if names else ""
    return surname, " ".join(titles)


def _greeting_line(kind: str, raw: str) -> str:
    surname, titles = _surname_and_titles(raw)
    if not surname:
        return ""
    core = f"{titles} {surname}".strip() if titles else surname
    if kind == "herr":
        return f"Sehr geehrter Herr {core},"
    if kind == "frau":
        return f"Sehr geehrte Frau {core},"
    return f"Guten Tag {raw.strip()},"


def _apply_greeting(text: str, greeting: str) -> str:
    if not greeting:
        return text
    lines = (text or "").lstrip().split("\n")
    if lines and lines[0].casefold().startswith(("sehr geehrte", "guten tag")):
        lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
    body = "\n".join(lines).strip()
    return f"{greeting}\n\n{body}\n" if body else f"{greeting}\n"


def _resolve_writer_claims(
    config: AppConfig,
    contact_claims: Any | None,
) -> Any:
    binding = bool(getattr(config.settings, "contact_writer_binding_enabled", True))
    if isinstance(contact_claims, WriterContactClaims):
        if not binding:
            return build_writer_claims(None, writer_binding_enabled=False)
        return contact_claims
    if contact_claims is not None and hasattr(contact_claims, "contact_verified"):
        return build_writer_claims(contact_claims, writer_binding_enabled=binding)
    return WriterContactClaims.empty(writer_binding_enabled=binding)


class CoverReason(str, Enum):
    """Refusal codes for a letter and for approval after a profile change.

    A new member without a ``REFUSAL_REGISTRY`` entry fails the registry test.
    ``compose_cover_letter`` returns the generation codes.
    ``approve_cover_letter`` also returns ``profile_changed_evidence_lost``
    when the profile changed since the preview and the letter no longer
    meets the rule. ``blocked_demo`` keeps the i18n key ``cover.demo_excluded``.
    Its only action is ``hide_demo`` (de: Beispiele ausblenden).
    """

    JOB_INCOMPLETE = "job_incomplete"
    NO_EVIDENCE = "no_evidence"
    COMPANY_MISSING = "company_missing"
    BLOCKED_DEMO = "blocked_demo"
    PROFILE_CHANGED_EVIDENCE_LOST = "profile_changed_evidence_lost"


@dataclass(frozen=True)
class RefusalSpec:
    """i18n key and UI action ids. No widgets are built from this."""

    message_key: str
    actions: tuple[str, ...]


REFUSAL_REGISTRY: dict[CoverReason, RefusalSpec] = {
    CoverReason.JOB_INCOMPLETE: RefusalSpec(
        "cover.job_incomplete",
        ("open_job", "paste_description"),
    ),
    CoverReason.NO_EVIDENCE: RefusalSpec(
        "cover.no_evidence",
        ("complete_profile",),
    ),
    CoverReason.COMPANY_MISSING: RefusalSpec(
        "cover.company_missing",
        ("enter_company", "open_job"),
    ),
    CoverReason.BLOCKED_DEMO: RefusalSpec(
        "cover.demo_excluded",
        ("hide_demo",),
    ),
    CoverReason.PROFILE_CHANGED_EVIDENCE_LOST: RefusalSpec(
        "cover.profile_changed_evidence_lost",
        ("refresh_preview",),
    ),
}


# Exact pairs the Personaler gold names. No open synonym list.
_COVER_ALIAS_GROUPS = (
    frozenset({"disponent", "dispatcher"}),
    frozenset({"tourenplanung", "route planning"}),
)


_HTML_TAG = re.compile(r"<[^>]+>")


_AD_CONTACT_RE = re.compile(
    r"\b(Ansprechpartnerin|Ansprechpartner)\b.{0,220}?\b(?:Frau|Herrn|Herr)\s+"
    r"([A-ZÄÖÜ][A-Za-zÄÖÜäöüß\-]+(?:\s+[A-ZÄÖÜ][A-Za-zÄÖÜäöüß\-]+)+)",
    re.DOTALL,
)


# Lines that only exist to host an empty {skills} placeholder.
_EMPTY_SKILLS_LINE = re.compile(
    r"^[ \t]*Zu meinen relevanten Kenntnissen zählen insbesondere:\s*\.?\s*$",
    re.MULTILINE,
)


_FORBIDDEN_LINE = re.compile(
    r"^.*meine bisherigen beruflichen Erfahrungen.*$",
    re.MULTILINE,
)


@dataclass(frozen=True)
class CoverLetterRefusal:
    """Structured refusal. User text comes from i18n keys (de + en)."""

    reason_code: str
    message_key: str

    def text(self, language: str = "de") -> str:
        from desktop.i18n import TRANSLATIONS

        lang = "en" if str(language or "de").lower().startswith("en") else "de"
        table = TRANSLATIONS.get(lang) or TRANSLATIONS["de"]
        return table.get(self.message_key) or TRANSLATIONS["de"].get(self.message_key) or self.message_key


class CoverLetterRefused(Exception):
    """Raised when a caller asks for letter text the gate will not produce."""

    def __init__(self, refusal: CoverLetterRefusal) -> None:
        self.refusal = refusal
        super().__init__(refusal.text("de"))


@dataclass(frozen=True)
class CoverLetterResult:
    ok: bool
    text: str = ""
    refusal: CoverLetterRefusal | None = None
    description_used: str = ""
    # Profile wording of the ad hits, including a no_evidence result with one hit.
    found_references: tuple[str, ...] = ()
    # Ad wording of must-marked requirements the profile does not cover.
    missing_required: tuple[str, ...] = ()
    # "Firma, Rolle" for stations without tasks that affect the result.
    stations_without_tasks: tuple[str, ...] = ()
    # Hash of the normalized letter, taken when the letter is generated.
    generated_sha256: str = ""

    @property
    def reason_code(self) -> str:
        return self.refusal.reason_code if self.refusal else ""

    @property
    def message_key(self) -> str:
        return self.refusal.message_key if self.refusal else ""

    def message(self, language: str = "de") -> str:
        return self.refusal.text(language) if self.refusal else ""


def _refusal(
    reason: CoverReason,
    *,
    found_references: tuple[str, ...] = (),
    missing_required: tuple[str, ...] = (),
    stations_without_tasks: tuple[str, ...] = (),
    description_used: str = "",
) -> CoverLetterResult:
    spec = REFUSAL_REGISTRY[reason]
    return CoverLetterResult(
        ok=False,
        text="",
        refusal=CoverLetterRefusal(reason.value, spec.message_key),
        description_used=description_used,
        found_references=tuple(found_references),
        missing_required=tuple(missing_required),
        stations_without_tasks=tuple(stations_without_tasks),
    )


def _review_of(config: AppConfig) -> Any:
    return getattr(getattr(config, "profile", None), "extract_review", None)


def _debt_blocks(config: AppConfig) -> bool:
    """True when parser debt says the profile must not support a letter.

    The debt module lands with the matching contract. Until then there is no
    debt flag, so manual and stored profile facts are non-debt.
    """
    try:
        from core.parser_debt import assess_parser_debt
    except ImportError:
        return False
    gate = assess_parser_debt(config)
    return bool(getattr(gate, "blocked", False))


# Same split the CV parser uses when Ausbildung and Berufserfahrung share a
# section: a course of study or school attendance is not a job. Staff titles
# at a school stay employment.
_TRAINING_ROLE = re.compile(
    r"(?i)\b(?:ausbildung|berufsausbildung|studium|bachelor|master|diplom|"
    r"abitur|matura|promotion|referendariat|lehre)\b"
)


_SCHOOL_EMPLOYER = re.compile(
    r"(?i)\b(?:schule|berufskolleg|berufsschule|universit\w*|hochschule|"
    r"fachhochschule|gymnasium|college)\b"
)


_SCHOOL_STAFF = re.compile(
    r"(?i)\b(?:lehrer\w*|dozent\w*|professor\w*|rektor\w*|hausmeister\w*|sekret\w*)\b"
)


def _is_training_row(exp: ExperienceEntry) -> bool:
    """True when a stored work row is schooling, not a professional station."""
    title = clean_text(exp.title)
    company = clean_text(exp.company)
    if title and _TRAINING_ROLE.search(title):
        return True
    if company and _SCHOOL_EMPLOYER.search(company) and not _SCHOOL_STAFF.search(title):
        return True
    return False


@dataclass(frozen=True)
class _Mention:
    """Precompiled alias, word-boundary, and inflection checks for one token."""

    boundaries: tuple[re.Pattern[str], ...]
    substrings: tuple[str, ...]
    phrase: re.Pattern[str] | None

    def hits(self, blob: str, folded: str) -> bool:
        for pattern in self.boundaries:
            if pattern.search(blob):
                return True
        for form in self.substrings:
            if form in blob:
                return True
        if self.phrase is not None and folded and self.phrase.search(folded):
            return True
        return False


@dataclass(frozen=True)
class _ReadyToken:
    """Profile token plus the ad-word forms that can make it hit.

    Built once with the profile. A job checks these forms before any regex.
    """

    token: str
    norm: str
    forms: frozenset[str]
    phrases: tuple[str, ...]
    needles: tuple[str, ...]
    allow_substring: bool
    mention: _Mention


@dataclass(frozen=True)
class _StationCompiled:
    title_active: bool
    title_norm: str
    title_mention: _Mention | None
    title_words: tuple[_Mention, ...]
    title_part_tokens: tuple[str, ...]
    resp_words: tuple[_Mention, ...]
    company_mention: _Mention | None
    ready_title: _ReadyToken | None = None
    ready_parts: tuple[_ReadyToken, ...] = ()
    ready_tasks: tuple[_ReadyToken, ...] = ()
    ready_title_words: tuple[_ReadyToken, ...] = ()
    ready_resps: tuple[_ReadyToken, ...] = ()
    ready_company: _ReadyToken | None = None
    title_keys: frozenset[str] = frozenset()
    task_keysets: tuple[frozenset[str], ...] = ()
    title_word_keysets: tuple[frozenset[str], ...] = ()
    resp_keysets: tuple[frozenset[str], ...] = ()
    company_keys: frozenset[str] = frozenset()
    # Profile wording and keys, once per station. The letter check does not
    # walk the profile again.
    task_phrases: tuple[str, ...] = ()
    task_phrase_keys: tuple[frozenset[str], ...] = ()


@dataclass(frozen=True)
class _SkillCompiled:
    label: str
    glue: bool
    mentions: tuple[_Mention, ...]
    ready: tuple[_ReadyToken, ...] = ()
    keys: frozenset[str] = frozenset()


class _ProfileEvidence:
    """Patterns for one profile. Built once, then reused for every job."""

    __slots__ = ("skills", "software", "stations", "plain_keys", "ready_pairs", "cover_keys")

    def __init__(
        self,
        skills: tuple[_SkillCompiled, ...],
        software: tuple[_SkillCompiled, ...],
        stations: dict[tuple, _StationCompiled],
        plain_keys: frozenset[tuple],
        ready_pairs: tuple[tuple[ExperienceEntry, _StationCompiled], ...] = (),
        cover_keys: frozenset[str] = frozenset(),
    ) -> None:
        self.skills = skills
        self.software = software
        self.stations = stations
        self.plain_keys = plain_keys
        self.ready_pairs = ready_pairs
        self.cover_keys = cover_keys


_MENTION_CACHE: dict[str, _Mention] = {}


_READY_CACHE: dict[tuple[str, bool], _ReadyToken] = {}


_STATION_CACHE: dict[tuple, _StationCompiled] = {}


_SKILL_CACHE: dict[str, _SkillCompiled] = {}


_PROFILE_CACHE: dict[tuple, _ProfileEvidence] = {}


_TEMPLATE_CACHE: dict[str, tuple[tuple[int, int], str]] = {}


_TEMPLATE_PATH_CACHE: dict[tuple[str, str, str], Path | None] = {}


_PACKAGE_ROOT = Path(__file__).resolve().parent.parent


_INFLECTION_STEMS = ("em", "en", "er", "es", "e", "s")


def _boundary_pattern(token: str) -> re.Pattern[str] | None:
    """Word-boundary pattern for ``_token_in_text``. None when that helper is false."""
    normalized = _norm(token)
    if _is_glue_token(normalized) or len(normalized) < 3:
        return None
    return re.compile(rf"(?<!\w){re.escape(normalized)}(?!\w)")


def _absorb_ready_form(text: str, forms: set[str], phrases: list[str], needles: list[str], *, needle: bool) -> None:
    folded = collapse_phrase(text)
    if not folded:
        return
    if " " in folded:
        phrases.append(folded)
    elif needle:
        needles.append(folded)
    for part in _CONTENT_TOKEN.findall(folded):
        if not _is_glue_token(part):
            forms.add(part)


def _ad_forms(folded: str) -> frozenset[str]:
    """Words of one ad, plus one stripped inflection, for set lookups."""
    words = _CONTENT_TOKEN.findall(folded)
    forms = set(words)
    for word in words:
        for ending in _INFLECTION_STEMS:
            if len(word) - len(ending) >= 3 and word.endswith(ending):
                forms.add(word[: -len(ending)])
                break
    return frozenset(forms)


def _ready_possible(ready: _ReadyToken, blob: str, folded: str, ad_forms: frozenset[str]) -> bool:
    """False when this token cannot occur in the ad. No regex."""
    if ready.forms & ad_forms:
        return True
    if any(phrase in folded for phrase in ready.phrases):
        return True
    if any(needle in folded for needle in ready.needles):
        return True
    return bool(ready.allow_substring and ready.norm and ready.norm in blob)


# A title hit is the specific role. The words below name a rank or a generic
# activity, in German and in English, so they are not that role by themselves.
# Sachbearbeiter Lohn still matches over Lohn. The same words are too broad as
# task tokens: two of them (Bearbeitung and Unterstützung, Betreuung and
# Erstellung) must not qualify a station. The list is the class of words, not
# the gold fixtures.
_GENERIC_ROLE_WORDS = frozenset(
    {
        "sachbearbeiter",
        "sachbearbeiterin",
        "mitarbeiter",
        "mitarbeiterin",
        "assistent",
        "assistentin",
        "kaufmann",
        "kauffrau",
        "kaufleute",
        "fachkraft",
        "fachkräfte",
        "helfer",
        "helferin",
        "leiter",
        "leiterin",
        "manager",
        "managerin",
        "referent",
        "referentin",
        "berater",
        "beraterin",
        "spezialist",
        "spezialistin",
        "koordinator",
        "koordinatorin",
        "specialist",
        "consultant",
        "coordinator",
        "assistant",
        "associate",
        "officer",
        "bearbeitung",
        "unterstützung",
        "koordination",
        "planung",
        "verwaltung",
        "organisation",
        "betreuung",
        "erstellung",
    }
)


logger = logging.getLogger("core.cover_letter")  # Name des Hauptmoduls behalten


def _word_forms(token: str) -> set[str]:
    forms = {token}
    for ending in ("em", "en", "er", "es", "e", "s", "in"):
        if len(token) - len(ending) >= 4 and token.endswith(ending):
            forms.add(token[: -len(ending)])
            break
    return forms


_GENERIC_ROLE_FORMS = frozenset(
    form for word in _GENERIC_ROLE_WORDS for form in _word_forms(word)
)


def _is_generic_role_word(word: str) -> bool:
    token = collapse_phrase(word)
    if not token:
        return False
    return bool(_word_forms(token) & _GENERIC_ROLE_FORMS)


def _station_key(exp: ExperienceEntry) -> tuple:
    return (
        clean_text(exp.title),
        clean_text(exp.company),
        tuple(clean_text(item) for item in (exp.responsibilities or [])),
    )


_ABBREVIATION_END = re.compile(r"(?:\b(?:etc|usw|bzw|ggf|inkl|ca|co|inc|ltd|u\.\s?a|z\.\s?b|o\.\s?ä|u\.\s?ä)\.)$", re.I)


def _task_phrase(item: str) -> str:
    """A duty as it stands inside a sentence: without the full stop a CV line ends with.

    A CV lists duties as lines („Koordination eines Teams, Reklamationsbearbeitung und KPI-Reporting.“). In a
    letter the same words stand in the middle of a sentence, so the final mark is not part of the duty: with it
    the letter built from the profile read „… und Prozessverbesserung. zuständig“, and a correct letter that
    left it out did not count as naming the duty.
    """
    phrase = (item or "").strip()
    while phrase and phrase[-1] in ".;,:" and not _ABBREVIATION_END.search(phrase):
        phrase = phrase[:-1].rstrip()
    return phrase


def _mention_hits(
    ready: _ReadyToken | None,
    mention: _Mention | None,
    blob: str,
    folded: str,
    ad_forms: frozenset[str],
) -> bool:
    if ready is None or mention is None:
        return False
    if not _ready_possible(ready, blob, folded, ad_forms):
        return False
    return mention.hits(blob, folded)


def _score_station(
    station: _StationCompiled, blob: str, ad_keys: frozenset[str]
) -> int:
    score = 0
    if station.title_active:
        if station.title_keys & ad_keys or (station.title_norm and station.title_norm in blob):
            score += 12
        for keys in station.title_word_keysets:
            if keys & ad_keys:
                score += 3
    for keys in station.resp_keysets:
        if keys & ad_keys:
            score += 2
    if station.company_keys & ad_keys:
        score += 1
    return score


def _title_part_tokens(title: str) -> tuple[str, ...]:
    """Hyphen and space parts of a title. ``SAP`` in ``SAP-Sachbearbeiter`` counts."""
    full = _norm(title)
    seen: set[str] = set()
    parts: list[str] = []
    for word in _TITLE_PART.findall(title or ""):
        if _is_glue_token(word):
            continue
        key = _norm(word)
        if not key or key == full or key in seen:
            continue
        seen.add(key)
        parts.append(word)
    return tuple(parts)


def _merged_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not spans:
        return []
    ordered = sorted(spans)
    merged: list[list[int]] = [[ordered[0][0], ordered[0][1]]]
    for start, end in ordered[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def _mention_spans(mention: _Mention, folded: str) -> list[tuple[int, int]]:
    if not folded:
        return []
    found: list[tuple[int, int]] = []
    for pattern in mention.boundaries:
        found.extend(match.span() for match in pattern.finditer(folded))
    for form in mention.substrings:
        start = 0
        while form:
            index = folded.find(form, start)
            if index < 0:
                break
            found.append((index, index + len(form)))
            start = index + len(form)
    if mention.phrase is not None:
        found.extend(match.span() for match in mention.phrase.finditer(folded))
    return found


def _canonical_requirement(text: str) -> str:
    """One ad-requirement id. Alias pairs share an id. Inflected text keeps its tokens."""
    folded = collapse_phrase(text)
    if not folded:
        return ""
    for group in _COVER_ALIAS_GROUPS:
        if folded in group:
            return "alias:" + "|".join(sorted(group))
    tokens = tuple(
        sorted(
            token
            for token in _CONTENT_TOKEN.findall(folded)
            if not _is_glue_token(token)
        )
    )
    if len(tokens) == 1:
        for group in _COVER_ALIAS_GROUPS:
            if tokens[0] in group:
                return "alias:" + "|".join(sorted(group))
    if not tokens:
        return ""
    return "tok:" + "|".join(tokens)


def _requirement_tokens(key: str) -> frozenset[str]:
    if key.startswith("alias:"):
        return frozenset(part for part in key[6:].split("|") if part)
    body = key[4:] if key.startswith("tok:") else key
    return frozenset(part for part in _REQ_SPLIT.split(body) if part)


@dataclass(frozen=True)
class _CoverFact:
    fact_id: str
    kind: str
    label: str
    requirements: frozenset[str]
    score: int
    title: str
    company: str
    # Precomputed for the letter check. Empty on skills except label_key.
    tasks: tuple[str, ...] = ()
    counted_tasks: tuple[str, ...] = ()
    counted_task_folded: tuple[str, ...] = ()
    title_only: bool = False
    has_tasks: bool = False
    period: str = ""
    period_folded: str = ""
    role_key: str = ""
    label_key: str = ""
    company_needles: tuple[str, ...] = ()
    quoted: bool = False
    activity_field: bool = False


def _station_keys(
    station: _StationCompiled,
    ad_keys: frozenset[str],
) -> tuple[bool, frozenset[str]]:
    """A station qualifies on a title hit or two distinct task words.

    A company-name hit does not qualify. One task word does not qualify.
    Hits are the intersection of precomputed profile keys and the ad's keys.
    """
    keys: set[str] = set()
    title_hit = bool(station.title_keys & ad_keys)
    if title_hit:
        keys |= station.title_keys & ad_keys
    task_hits = 0
    for task_keys in station.task_keysets:
        found = task_keys & ad_keys
        if not found:
            continue
        task_hits += 1
        keys |= found
    if not title_hit and task_hits < 2:
        return False, frozenset()
    return True, frozenset(keys)


def _skill_keys(skill: _SkillCompiled, ad_keys: frozenset[str]) -> frozenset[str]:
    return skill.keys & ad_keys


@dataclass(frozen=True)
class _CoverBundle:
    facts: tuple[_CoverFact, ...]
    missing_required: tuple[str, ...]
    stations_without_tasks: tuple[str, ...]


_YEAR = re.compile(r"(?:19|20)\d{2}")


_OPEN_ENDED = frozenset({"heute", "aktuell", "present", "current", "now"})


_MUST_RE = re.compile(
    r"voraussetz|setzt\s+voraus|setzen\s+\w+\s+voraus|zwingend|erforderlich|"
    r"voraussetzung|\brequired\b|must[\s-]have",
    re.IGNORECASE,
)


# Short adverbial on the same line as the skill label. No second walk of the ad.
_SKILL_PP = re.compile(
    r"^(?:im|in der|in dem|beim|am)[ \t]+"
    r"[A-Za-zÄÖÜäöüß][\wÄÖÜäöüß\-]{2,}"
    r"(?:[ \t]+[A-Za-zÄÖÜäöüß][\wÄÖÜäöüß\-]{2,})?",
    re.IGNORECASE,
)


_SKILL_PP_STOP = frozenset(
    {
        "und", "oder", "sowie", "ist", "sind", "setzen", "setzt",
        "wird", "werden", "sie", "wir", "ebenso",
    }
)


_FEMININE_ENDINGS = ("ung", "ion", "heit", "keit", "schaft", "ität")


_MUST_TERM = re.compile(
    r"\b([A-ZÄÖÜ][\wÄÖÜäöüß]*(?:-[\wÄÖÜäöüß]+)+|[A-ZÄÖÜ]{2,}(?:-[\wÄÖÜäöüß]+)?|"
    r"[A-ZÄÖÜ][a-zäöüß]{2,}(?:\s+[A-ZÄÖÜ][a-zäöüß]{2,})*)"
)


_FIELD_SUFFIX = ("ung", "schaft", "heit", "keit", "ion", "tät", "ik")


# One pattern for every gender suffix that may sit in a job title.
# Factual brackets such as "(Nahverkehr)" do not match.
_GENDER_MARKER = re.compile(
    r"(?:"
    r"\(\s*(?:all\s+genders|gn|(?:div|[mwdfxgn])(?:\s*[\/|]\s*(?:div|[mwdfxgn])){1,4})\s*\)"
    r"|"
    r"\bm\s*/\s*w\s*/\s*d\b"
    r")",
    re.IGNORECASE,
)


_MUST_STOP = frozenset(
    {
        "das", "der", "die", "den", "dem", "des", "ein", "eine", "einen", "einem",
        "sie", "wir", "bitte", "und", "mit", "für", "von", "im", "in", "ist",
        "sind", "einen", "gültigen",
    }
)


_FEMININE_LEGAL = frozenset({"gmbh", "ag", "kg", "ohg", "ug", "eg", "se", "gbr", "mbh"})


def _period_phrase(start: str, end: str) -> str:
    """Years taken from the profile dates. Nothing is invented."""
    start_year = _YEAR.search(start or "")
    end_raw = (end or "").strip()
    end_year = _YEAR.search(end_raw)
    if start_year and end_year:
        return f"von {start_year.group(0)} bis {end_year.group(0)}"
    if start_year and end_raw.casefold() in _OPEN_ENDED:
        return f"seit {start_year.group(0)}"
    if start_year and not end_raw:
        return f"seit {start_year.group(0)}"
    return ""


def _is_activity_field(title: str) -> bool:
    """A field of work, not a person. ``Rechnungsprüfung`` is a field."""
    parts = (title or "").casefold().split()
    word = parts[-1] if parts else ""
    if not word:
        return False
    if word.endswith(("ist", "ent", "ant", "mann", "frau", "erin", "eur")):
        return False
    return word.endswith(_FIELD_SUFFIX)


def _company_bei(company: str) -> str:
    """Words after ``bei``. GmbH and the other feminine legal forms take ``der``."""
    parts = (company or "").casefold().split()
    if any(part in _FEMININE_LEGAL for part in parts[-2:]):
        return f"der {company}"
    return company


def _role_phrase(fact: _CoverFact) -> str:
    title = fact.title or fact.label
    if fact.activity_field:
        return f"in der {title}"
    return f"als {title}"


def strip_gender_from_title(title: str) -> str:
    """Drop a gender suffix from a title, including one in the middle.

    ``Disponent / Dispatcher (m/w/d) Nahverkehr`` becomes
    ``Disponent / Dispatcher Nahverkehr``. ``Disponent (Nahverkehr)`` stays.
    """
    stripped = _GENDER_MARKER.sub(" ", title or "")
    return " ".join(stripped.split())


def _phrase_words(phrase: str) -> list[str]:
    """Split a short profile phrase. Not the ad normalizer."""
    return (phrase or "").casefold().split()


def _last_word(phrase: str) -> str:
    words = _phrase_words(phrase)
    return words[-1] if words else ""


_TASK_PREPOSITIONS = frozenset(
    {
        "für", "mit", "im", "in", "von", "zur", "zum", "am", "beim",
        "auf", "aus", "nach", "über", "unter", "zwischen",
    }
)


def _is_verb_phrase(phrase: str) -> bool:
    """An infinitive at the end, and the phrase does not open as a noun.

    ``Fahrer zuordnen`` is a verb phrase. ``Tourenplanung für Stückgut`` is not.
    A preposition marks a noun phrase; its head is the first word.
    """
    words = _phrase_words(phrase)
    if not words or any(word in _TASK_PREPOSITIONS for word in words):
        return False
    word = words[-1]
    if len(word) < 5 or word.endswith(_FEMININE_ENDINGS):
        return False
    if word.endswith(("chen", "lein", "tum", "nis")):
        return False
    if not word.endswith(("eln", "ern", "en")):
        return False
    return not words[0].endswith(_FEMININE_ENDINGS)


def _join_phrases(bits: list[str]) -> str:
    if not bits:
        return ""
    if len(bits) == 1:
        return bits[0]
    if len(bits) == 2:
        return f"{bits[0]} und {bits[1]}"
    return ", ".join(bits[:-1]) + " und " + bits[-1]


def _feminine_head(phrase: str) -> bool:
    """Head ending only. The caller already kept verbs out of this list."""
    words = _phrase_words(phrase)
    return bool(words) and words[0].endswith(_FEMININE_ENDINGS)


def _noun_list(phrases: list[str]) -> str:
    """Article only on a noun whose gender is fixed by its ending."""
    bits = []
    for phrase in phrases:
        if _feminine_head(phrase):
            bits.append(f"die {phrase}")
        else:
            bits.append(phrase)
    return _join_phrases(bits)


def _verb_frame(phrases: list[str]) -> str:
    """Keep the profile wording. Do not place an infinitive after an article."""
    listed = _join_phrases(list(phrases))
    if len(phrases) == 1:
        return f"Zu meinen Aufgaben gehörte dort: {listed}."
    return f"Zu meinen Aufgaben gehörten dort: {listed}."


_INFLECTION_TAILS = ("em", "en", "er", "es", "e", "s")


def _company_needles(company: str) -> tuple[str, ...]:
    """Collapsed company and its leading names. Built once per company string."""
    folded_company = collapse_phrase(company)
    if not folded_company:
        return ()
    tokens = [
        part
        for part in _CONTENT_TOKEN.findall(folded_company)
        if not _is_glue_token(part)
    ]
    needles = [folded_company]
    if len(tokens) == 1:
        needles.extend(tokens[0] + ending for ending in _INFLECTION_TAILS)
    for length in range(1, len(tokens) + 1):
        needles.append(" ".join(tokens[:length]))
    return tuple(dict.fromkeys(needle for needle in needles if needle))


def _bounded_phrase(needle: str, haystack: str) -> bool:
    """True when ``needle`` occurs on a non-letter boundary. No regex."""
    if not needle or not haystack:
        return False
    start = 0
    while True:
        index = haystack.find(needle, start)
        if index < 0:
            return False
        before = haystack[index - 1] if index else " "
        after_at = index + len(needle)
        after = haystack[after_at] if after_at < len(haystack) else " "
        if not before.isalnum() and not after.isalnum() and before != "_" and after != "_":
            return True
        start = index + 1


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_SPLIT.split(text.strip()) if part.strip()]


@dataclass(frozen=True)
class _ReferenceDecision:
    accepted: bool
    hits: tuple[str, ...]
    missing: tuple[str, ...]


def _bare_station(place: str, period: str, role: str, index: int) -> str:
    """A station without a task sentence. The second station uses another shape."""
    when = f" {period}" if period else ""
    if index == 0:
        if period.startswith("seit "):
            return f"Bei {place} arbeite ich{when} {role}."
        return f"Bei {place} war ich{when} {role} tätig."
    if period.startswith("seit "):
        return f"Bei {place} arbeite ich {period} {role}."
    if period:
        return f"Ich habe {period} bei {place} {role} gearbeitet."
    return f"Bei {place} habe ich {role} gearbeitet."


def _station_with_nouns(place: str, period: str, role: str, nouns: list[str], index: int) -> str:
    listed = _noun_list(nouns)
    when = f" {period}" if period else ""
    if period.startswith("seit "):
        return f"Bei {place} arbeite ich{when} {role} und bin für {listed} zuständig."
    if index == 0:
        return f"Bei {place} war ich{when} {role} für {listed} zuständig."
    if period:
        return f"Ich habe {period} bei {place} {role} für {listed} gearbeitet."
    return f"Bei {place} habe ich {role} für {listed} gearbeitet."


def _experience_key(stations: list[_CoverFact]) -> tuple:
    return tuple(
        (
            fact.kind,
            fact.company,
            fact.label,
            fact.title,
            fact.activity_field,
            fact.period,
            fact.has_tasks,
            fact.counted_tasks,
        )
        for fact in stations
    )


def _local_clause(description: str, start: int, end: int) -> str:
    """The line or sentence that holds the label. Stops at the next break."""
    left_nl = description.rfind("\n", 0, start)
    left_dot = description.rfind(".", 0, start)
    begin = max(left_nl, left_dot) + 1
    right_nl = description.find("\n", end)
    right_dot = description.find(".", end)
    finish = len(description)
    if right_nl >= 0:
        finish = right_nl
    if right_dot >= 0 and right_dot < finish:
        finish = right_dot
    return description[begin:finish]


def _pp_word(original: str, folded: str, index: int) -> tuple[str, int]:
    """One adverbial word. At least three characters, same cut as ``_SKILL_PP``."""
    size = len(folded)
    if index >= size or not folded[index].isalpha():
        return "", index
    end = index + 1
    while end < size and (folded[end].isalnum() or folded[end] in "-_"):
        end += 1
    if end - index < 3:
        return "", index
    return original[index:end], end


def _pp_from_tail(tail: str) -> str:
    """Short adverbial at the start of the tail. Empty when the regex would miss."""
    if not tail:
        return ""
    folded = tail.casefold()
    # „ß“ grows under casefold. The regex still sees the original characters.
    if len(folded) != len(tail):
        match = _SKILL_PP.match(tail)
        if match is None:
            return ""
        words = match.group(0).rstrip(" .,;:").split()
        while len(words) > 1 and words[-1].casefold() in _SKILL_PP_STOP:
            words.pop()
        if len(words) < 2 or any(word.casefold() in _SKILL_PP_STOP for word in words):
            return ""
        return " ".join(words)
    size = len(folded)
    prefix_end = 0
    for text in ("in der", "in dem", "beim", "im", "am"):
        length = len(text)
        if folded.startswith(text) and (size == length or folded[length] in " \t"):
            prefix_end = length
            break
    if not prefix_end:
        return ""
    index = prefix_end
    while index < size and folded[index] in " \t":
        index += 1
    first, index = _pp_word(tail, folded, index)
    if not first:
        return ""
    parts = [tail[:prefix_end], first]
    look = index
    while look < size and folded[look] in " \t":
        look += 1
    second, _end = _pp_word(tail, folded, look)
    if second:
        parts.append(second)
    while len(parts) > 1 and parts[-1].casefold() in _SKILL_PP_STOP:
        parts.pop()
    if len(parts) < 2 or any(part.casefold() in _SKILL_PP_STOP for part in parts):
        return ""
    return " ".join(parts)


def _clause_has_must(clause: str) -> bool:
    """Must-marker in this clause. The hint skips the regex when it cannot hit."""
    folded = clause.casefold()
    if (
        "voraus" not in folded
        and "zwingend" not in folded
        and "erforderlich" not in folded
        and "required" not in folded
        and "must" not in folded
    ):
        return False
    return _MUST_RE.search(clause) is not None


def _context_after_label(needle: str, description: str, folded: str) -> tuple[str, str]:
    """A short prepositional phrase after the label, and its local clause."""
    if not needle or not description or not folded:
        return "", ""
    # ``casefold`` expands „ß“. A shifted index would cut the wrong words.
    if len(folded) != len(description):
        return "", ""
    start = 0
    while True:
        idx = folded.find(needle, start)
        if idx < 0:
            return "", ""
        end = idx + len(needle)
        before_ok = idx == 0 or not folded[idx - 1].isalnum()
        after_ok = end >= len(folded) or not folded[end].isalnum()
        if not (before_ok and after_ok):
            start = end
            continue
        # The adverbial stays on this line. The next line is a different fact.
        line_end = description.find("\n", end)
        if line_end < 0:
            line_end = len(description)
        dot = description.find(".", end)
        if dot >= 0 and dot < line_end:
            line_end = dot
        context = _pp_from_tail(description[end:line_end].lstrip(" ,;:"))
        if not context:
            return "", ""
        return context, _local_clause(description, idx, end)


def _one_skill_sentence(
    label: str,
    description: str,
    folded: str,
    *,
    follow_up: bool,
    needle: str = "",
) -> str:
    """Two or three shapes, chosen from the ad sentence. No random pick."""
    context, clause = _context_after_label(needle or label.casefold(), description, folded)
    if context and clause and _clause_has_must(clause):
        pronoun = "die" if _last_word(label).endswith(_FEMININE_ENDINGS) else "das"
        return (
            f"Mit {label}, {pronoun} Sie {context} voraussetzen, "
            "habe ich praktische Erfahrung."
        )
    if context:
        return f"Mit {label} {context} habe ich praktische Erfahrung."
    if follow_up:
        return f"Praktische Erfahrung habe ich außerdem mit {label}."
    return f"Praktische Erfahrung habe ich mit {label}."


def _skill_block(pending: list[_CoverFact], description: str, folded: str) -> str:
    parts: list[str] = []
    for fact in pending:
        parts.append(
            _one_skill_sentence(
                fact.label,
                description,
                folded,
                follow_up=bool(parts),
                needle=fact.label_key,
            )
        )
    return "\n\n".join(parts)


def _evidence_cache_key(config: AppConfig) -> tuple:
    """Skills, software, and stations. The ad and the source text are not in this key.

    ``cached_profile_evidence`` compiles mention patterns from these fields
    only. The approval fingerprint adds the remaining fact inputs on top.
    """
    quals = config.profile.qualifications
    return (
        tuple(quals.skill_values()),
        tuple(quals.software_values()),
        tuple(
            (
                exp.title or "",
                exp.company or "",
                exp.start_date or "",
                exp.end_date or "",
                tuple(exp.responsibilities or ()),
            )
            for exp in (quals.work_experience or [])
        ),
    )


def _plain_station_keys(quals: Any) -> frozenset[tuple]:
    keys: list[tuple] = []
    for exp in quals.work_experience or []:
        if _is_training_row(exp):
            continue
        key = _station_key(exp)
        if key[0] or key[1]:
            keys.append(key)
    return frozenset(keys)


def _strip_unfilled_claims(text: str) -> str:
    """Drop empty Kenntnisse lines and any leftover placeholder sentence."""
    text = _EMPTY_SKILLS_LINE.sub("", text)
    text = _FORBIDDEN_LINE.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return (text + "\n") if text else ""


def resolve_cover_letter_source_text(
    config: AppConfig,
    source_text: str = "",
) -> str:
    """Prefer explicit ``source_text``; else use last desktop CV import text."""
    if source_text and str(source_text).strip():
        return str(source_text)
    app = getattr(config, "application", None)
    stored = str(getattr(app, "cv_source_text", "") or "").strip()
    return stored


def normalize_cover_text(text: str) -> str:
    """Line endings and trailing whitespace, before compare and hash."""
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in raw.split("\n")]
    body = "\n".join(lines).strip()
    return (body + "\n") if body else ""


def _raise_cover_result(result: CoverLetterResult) -> None:
    spec = REFUSAL_REGISTRY[CoverReason.NO_EVIDENCE]
    refusal = result.refusal or CoverLetterRefusal(
        CoverReason.NO_EVIDENCE.value, spec.message_key
    )
    raise CoverLetterRefused(refusal)


def _require_preview_hash(job: Job, generated_sha256: str) -> str:
    sha = str(generated_sha256 or "").strip()
    if not sha:
        logger.error(
            "approve_cover_letter refused job %s: preview hash was not passed",
            getattr(job, "id", ""),
        )
        raise ValueError("Freigabe braucht den Hash aus der Vorschau.")
    return sha


def _approved_body(text: str | None, generated: str, sha: str) -> tuple[str, bool]:
    """User text, or the generated letter when no text was passed.

    Refuse only an empty letter or the placeholder line.
    """
    if text is None:
        return generated, False
    body = normalize_cover_text(text)
    if not body.strip() or _FORBIDDEN_LINE.search(body):
        raise CoverLetterRefused(
            CoverLetterRefusal(
                CoverReason.NO_EVIDENCE.value,
                REFUSAL_REGISTRY[CoverReason.NO_EVIDENCE].message_key,
            )
        )
    edited = hashlib.sha256(body.encode("utf-8")).hexdigest() != sha
    return body, edited


def save_cover_letter(text: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
