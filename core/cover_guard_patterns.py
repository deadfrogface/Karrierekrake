"""Ausgelagert aus cover_guard.py (Dateigröße); cover_guard importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import re
from core.licence_words import ENGLISH_CLASS_WORDS, LICENCE_WORD_ALTERNATIVES
from core.text_normalize import clean_text


_CLAIM_TOKEN = re.compile(r"[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß0-9+\-]{2,}")


# C1/B1/A2 are also language levels. A class counts only in a licence sentence.
# German compounds (Führerscheinklasse, Klassen, …) are enough. English
# „class“/„category“ count only together with licence/license in the same sentence.
_LICENCE_WORD_BODY: tuple[str, ...] = tuple(
    word for word in LICENCE_WORD_ALTERNATIVES if word not in ENGLISH_CLASS_WORDS and word != r"kl\."
)


_LICENCE_SENTENCE = re.compile(
    r"\b(?:" + "|".join(_LICENCE_WORD_BODY) + r")\b|\bkl\.",
    re.I,
)


_ENGLISH_CLASS_WORD = re.compile(
    r"\b(?:"
    + "|".join(word for word in LICENCE_WORD_ALTERNATIVES if word in ENGLISH_CLASS_WORDS)
    + r")\b",
    re.I,
)


_ENGLISH_LICENCE_WORD = re.compile(r"\blicen[cs]e\b", re.I)


_VEHICLE_LICENCE = re.compile(
    r"\b(?P<vehicle>lkw|lastwagen|truck|hgv|bus|motorrad|motorcycle|motorbike)"
    r"(?:[-\s]*)"
    r"(?:führerschein|fuehrerschein|fahrerlaubnis|(?:(?:driver(?:['’]s)?|driving)\s+)?licen[cs]e)\b|"
    r"\b(?:führerschein|fuehrerschein|fahrerlaubnis|(?:(?:driver(?:['’]s)?|driving)\s+)?licen[cs]e)"
    r"\s+(?:für|fuer|for)\s+(?:einen?\s+)?"
    r"(?P<after>lkw|lastwagen|truck|hgv|bus|motorrad|motorcycle|motorbike)\b",
    re.I,
)


_VEHICLE_LICENCE_CLASSES = {
    "lkw": frozenset({"C1", "C1E", "C", "CE"}),
    "bus": frozenset({"D1", "D1E", "D", "DE"}),
    "motorrad": frozenset({"A1", "A2", "A"}),
}


def _vehicle_licence_claims(sentence: str, allowed: frozenset[str]) -> list[str]:
    """Reject broad vehicle claims unless a fitting confirmed class exists."""
    unsupported: list[str] = []
    for match in _VEHICLE_LICENCE.finditer(sentence):
        vehicle = (match.group("vehicle") or match.group("after")).casefold()
        if vehicle in {"lastwagen", "truck", "hgv"}:
            vehicle = "lkw"
        elif vehicle in {"motorcycle", "motorbike"}:
            vehicle = "motorrad"
        if not (_VEHICLE_LICENCE_CLASSES[vehicle] & allowed):
            unsupported.append(match.group(0))
    return unsupported


# A newline always ends a sentence. Space after . ! ? ends it too, except when
# the period belongs to an abbreviation. ``\s`` is not used: it would swallow
# the newline and glue the next line to a class (``Klasse C.\nMit``).
_CLAIM_SENTENCE_BREAK = re.compile(r"[.!?][ \t]+|\n+")


_ABBREV_BEFORE_PERIOD = frozenset(
    {
        "jan",
        "feb",
        "febr",
        "mär",
        "maerz",
        "mrz",
        "apr",
        "mai",
        "jun",
        "juni",
        "jul",
        "juli",
        "aug",
        "sept",
        "sep",
        "okt",
        "nov",
        "dez",
        "nr",
        "kl",
        "ca",
        "bzw",
        "inkl",
        "evtl",
        "ggf",
        "usw",
        "dr",
        "str",
    }
)


_WORD_BEFORE_PERIOD = re.compile(r"[A-Za-zÄÖÜäöüß]+$")


_ORDINAL_BEFORE_PERIOD = re.compile(r"\d+$")


_WORD_AFTER_PERIOD = re.compile(r"[ \t]+([A-Za-zÄÖÜäöüß]+)")


# „u. a.“, „z. B.“, „d. h.“: letter, period, optional space, letter, period.
# The second letter may be uppercase (``z. B.``).
_LETTER_DOT_PAIR_AFTER = re.compile(r"[ \t]*[A-Za-zÄÖÜäöüß]\.")


_LETTER_DOT_PAIR_BEFORE = re.compile(r"[A-Za-zÄÖÜäöüß]\.[ \t]*[A-Za-zÄÖÜäöüß]$")


# A number keeps the sentence only when a month or a lowercase word follows.
_MONTH_AFTER_NUMBER = frozenset(
    {
        "januar",
        "jan",
        "februar",
        "feb",
        "febr",
        "märz",
        "maerz",
        "mär",
        "mrz",
        "april",
        "apr",
        "mai",
        "juni",
        "jun",
        "juli",
        "jul",
        "august",
        "aug",
        "september",
        "sept",
        "sep",
        "oktober",
        "okt",
        "november",
        "nov",
        "dezember",
        "dez",
    }
)


# A lowercase class counts only when a licence word stands directly before it.
_LOWER_CODE_AFTER_LICENCE_WORD = re.compile(
    r"(?:^|\W)(?:"
    r"führerscheinklassen|fuehrerscheinklassen|fahrerlaubnisklassen|"
    r"führerscheinklasse|fuehrerscheinklasse|fahrerlaubnisklasse|"
    r"führerschein|fuehrerschein|fahrerlaubnis|"
    r"klassen|klasse|"
    r"categories|category|classes|class|"
    r"licen[cs]es|licen[cs]e|"
    r"kl\."
    r")\s*:?\s*$",
    re.IGNORECASE,
)


_FIRST_PERSON = re.compile(
    r"\b(ich|meine|meiner|meinem|meinen|mir|mich|i|my|mine)\b",
    re.I,
)


_APPLICATION_SENTENCE = re.compile(
    r"bewerbe ich mich|ausgeschriebene position|persönlichen gespräch|"
    r"mit freundlichen grüßen|sehr geehrte",
    re.I,
)


_CREDENTIAL = re.compile(
    r"\b([A-Za-z0-9][A-Za-z0-9+\-]{2,})\s*-?\s*zertifikat\b|"
    r"\bzertifikat\s+([A-Za-z0-9][A-Za-z0-9+\-]{2,})\b|"
    r"\babschluss\s+als\s+([A-Za-zÄÖÜäöüß0-9+\-]{3,})\b|"
    r"\bausbildung\s+als\s+([A-Za-zÄÖÜäöüß0-9+\-]{3,})",
    re.I,
)


# „den Master in BWL abgeschlossen“ is a degree claim. The name has to sit
# in the same sentence as the completion, which the sentence splitter keeps
# together across „3.“ and „u. a.“.
_COMPLETED_DEGREE = re.compile(
    r"\b((?:master|bachelor|diplom|staatsexamen|promotion)"
    r"(?:\s+in\s+[A-Za-zÄÖÜäöüß0-9+\-]{2,})?)\b"
    r"(?=[^.!?\n]{0,40}\babgeschlossen\b)",
    re.I,
)


_METRIC = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:%|prozent)\b|\b\d+\s*jahre\b",
    re.I,
)


_EMPLOYER = re.compile(
    r"\b(?:bei|für|fuer|arbeitgeber)\s+([A-ZÄÖÜ][\w&.'\-]+(?:\s+[A-ZÄÖÜ][\w&.'\-]+){0,3})",
)


# Glue that must never count as a personal qualification.
_STOP = frozenset(
    {
        "ich",
        "meine",
        "meiner",
        "meinem",
        "meinen",
        "mir",
        "mich",
        "habe",
        "hat",
        "besitze",
        "bringe",
        "bringen",
        "insbesondere",
        "kenntnissen",
        "kenntnisse",
        "tätigkeit",
        "taetigkeit",
        "erfahrungen",
        "erfahrung",
        "praktische",
        "praktischen",
        "praktischer",
        "praktisches",
        "stelle",
        "relevanten",
        "relevante",
        "bisherigen",
        "beruflichen",
        "team",
        "gespräch",
        "gespraech",
        "möglichkeit",
        "moeglichkeit",
        "freundlichen",
        "grüßen",
        "gruesse",
        "position",
        "unternehmen",
        "gern",
        "gerne",
        "zählen",
        "zaehlen",
        "zählt",
        "fuer",
        "für",
        "und",
        "oder",
        "mit",
        "bei",
        "als",
        "ein",
        "eine",
        "einer",
        "einem",
        "eines",
        "der",
        "die",
        "das",
        "den",
        "dem",
        "des",
        "ihr",
        "ihre",
        "ihrem",
        "ihren",
        "über",
        "ueber",
        "aus",
        "von",
        "vom",
        "zum",
        "zur",
        "nicht",
        "auch",
        "sowie",
        "diese",
        "dieser",
        "dieses",
        "persönlichen",
        "persoenlichen",
        "freue",
        "sammle",
        "gesammelt",
        "zertifikat",
        "abschluss",
        "ausbildung",
        "jahre",
        "jahr",
        "fünf",
        "fuenf",
        # Verbs and other function words of an ad („… sind erwünscht“, „Gesucht wird …“). A sentence in the
        # letter that happens to use one of them is no claim about the person.
        "sind", "ist", "war", "waren", "wird", "werden", "wurde", "wurden", "sein", "haben", "hatte", "kann",
        "können", "koennen", "soll", "sollen", "muss", "müssen", "gesucht", "erwünscht", "erwuenscht",
        "wir", "sie", "uns", "unser", "unsere", "unserem", "unseren", "wie", "was", "dass", "wenn", "nach",
        "vor", "durch", "bis", "sehr", "the", "and", "for", "are", "was", "were", "with", "you", "your", "our",
        "will", "have", "has", "this", "that", "from",
    }
)


# --- Anrede, Geschlecht, Muttersprache (Personaler, 18.10.2026) -------------
# A gendered noun the applicant uses for themself. The article (or „als“)
# before it ties the noun to the writer; „viele Bewerber“ stays untouched.
_GENDERED_SELF = re.compile(
    r"\b(?i:als|bin|sei|ein|eine|einen|einem|einer|der|die|den|dem|zum|zur)\s+"
    r"(?:[A-Za-zÄÖÜäöüß\-]+\s+){0,3}?"
    r"(?P<noun>Kandidatin|Kandidaten|Kandidat|Bewerberin|Bewerber|Fachfrau|Fachmann|"
    r"Muttersprachlerin|Muttersprachler)\b"
)


_FEMININE_SELF = frozenset({"kandidatin", "bewerberin", "fachfrau", "muttersprachlerin"})


_PROFILE_FEMALE = frozenset({"w", "f", "weiblich", "female", "frau"})


_PROFILE_MALE = frozenset({"m", "männlich", "maennlich", "male", "herr", "mann"})


# „Muttersprache“, „Muttersprachler(in)“, „muttersprachlich“, „native speaker“,
# „native German“, „mother tongue“, „first language“.
# Only the technical compounds „React Native“ and „cloud-native“ (space or
# hyphen) are not language claims. Every other „native“ still counts.
_NATIVE_CLAIM = re.compile(
    r"\bmuttersprach\w*|"
    r"(?<!react )(?<!react-)(?<!cloud )(?<!cloud-)\bnative\b|"
    # „cloud native speaker“, „React-Native speaker“ stay native claims.
    r"\bnative(?=[\s-]+speakers?\b)|"
    r"\bmother[\s-]+tongue\b|\bfirst\s+language\b|"
    # Kritiker/Teamlead #190: „Erstsprache“, „natively“; „zweisprachig“ and
    # „bilingual“ claim two native languages.
    r"\berstsprach\w*|\bnatively\b|\bzweisprachig\w*|\bbilingual\w*",
    re.I,
)


# Signals that claim two native languages: both must be named and native.
_TWO_NATIVE_CLAIM = re.compile(r"\bzweisprachig\w*|\bbilingual\w*", re.I)


_NATIVE_LEVEL = re.compile(
    r"muttersprach|\bnative\b|mother\s+tongue|\bfirst\s+language\b|\berstsprach", re.I
)


# Profile side: near-native is C2, never native. A negation is never native.
_NEAR_NATIVE_LEVEL = re.compile(
    r"\b(?:nahezu|fast|annähernd|annaehernd|beinahe|quasi|near|almost|nearly)[\s-]*"
    r"(?:(?:wie|like)\s+(?:eine?\s+|a\s+)?)?(?:muttersprach\w*|native|erstsprach\w*)|"
    # „muttersprachenah“, „Muttersprachniveau“, „muttersprachliches Niveau“,
    # „native-like“, „native level“: a level, not a native language.
    r"muttersprach\w*?nah\b|muttersprach\w*?niveau\b|muttersprachliche[ns]?\s+niveau\b|"
    r"\bnative[\s-]*(?:like|level)\b|\bwie\s+(?:eine?\s+)?muttersprach\w*|"
    r"\blike\s+a\s+native\b",
    re.I,
)


_NEGATED_NATIVE_LEVEL = re.compile(
    r"\bnon[\s-]*native\b|\bnot\s+(?:a\s+)?native\b|\bno\s+native\b|"
    r"\bkeine?\s+(?:muttersprach\w*|native|erstsprach\w*)|"
    r"\bnicht\s+(?:muttersprach\w*|native|erstsprach\w*|zweisprachig\w*)|"
    r"\bnot\s+bilingual\b|"
    # „Muttersprache: nein“, „native: no“
    r"(?:muttersprach\w*|native|erstsprach\w*)\s*[:=\-–]?\s*(?:nein|no|false)\b",
    re.I,
)


_C2_LEVEL = re.compile(r"\bc2\b", re.I)


# Teamlead #190: „zweisprachig“/„bilingual“ in the profile is C2, never native.
_BILINGUAL_LEVEL = re.compile(r"\bzweisprachig\w*|\bbilingual\w*", re.I)


# The only level statements a C2 profile carries („auf muttersprachlichem
# Niveau“, „muttersprachliche (Deutsch)kenntnisse“). Never a native claim.
_NATIVE_LEVEL_PHRASE = re.compile(
    r"\bauf\s+muttersprachliche[mn]?\s+niveau\b|"
    r"\bmuttersprachliche[mnrs]?\s+niveau\b|"
    r"\bmuttersprachliche[mnrs]?\s+[a-zäöüß]*kenntnisse[n]?\b",
    re.I,
)


_NATIVE_KENNTNISSE_PHRASE = re.compile(r"muttersprachliche[mnrs]?\s+[a-zäöüß]*kenntnisse[n]?", re.IGNORECASE)


def _level_class(level: str) -> str:
    """``native``, ``c2`` or ``other`` for one profile language level."""
    text = clean_text(level or "")
    # A negation first: it never counts as native, nor as an approximation.
    if _NEGATED_NATIVE_LEVEL.search(text):
        return "c2" if _C2_LEVEL.search(text) else "other"
    if _NEAR_NATIVE_LEVEL.search(text) or _BILINGUAL_LEVEL.search(text):
        return "c2"
    if _NATIVE_LEVEL.search(text):
        return "native"
    if _C2_LEVEL.search(text):
        return "c2"
    return "other"


# Closed alias list: German and English names of one language map to one key.
_LANGUAGE_ALIASES: dict[str, tuple[str, ...]] = {
    "deutsch": ("deutsch", "german"),
    "englisch": ("englisch", "english"),
    "französisch": ("französisch", "franzoesisch", "french"),
    "spanisch": ("spanisch", "spanish"),
    "italienisch": ("italienisch", "italian"),
    "polnisch": ("polnisch", "polish"),
    "türkisch": ("türkisch", "tuerkisch", "turkish"),
    "russisch": ("russisch", "russian"),
    "ukrainisch": ("ukrainisch", "ukrainian"),
    "arabisch": ("arabisch", "arabic"),
    "niederländisch": ("niederländisch", "niederlaendisch", "dutch"),
    "portugiesisch": ("portugiesisch", "portuguese"),
    "rumänisch": ("rumänisch", "rumaenisch", "romanian"),
    "tschechisch": ("tschechisch", "czech"),
    "ungarisch": ("ungarisch", "hungarian"),
    "griechisch": ("griechisch", "greek"),
    "kroatisch": ("kroatisch", "croatian"),
    "serbisch": ("serbisch", "serbian"),
    "chinesisch": ("chinesisch", "chinese"),
    "japanisch": ("japanisch", "japanese"),
    "albanisch": ("albanisch", "albanian"),
    "bosnisch": ("bosnisch", "bosnian"),
    "bulgarisch": ("bulgarisch", "bulgarian"),
    "dänisch": ("dänisch", "daenisch", "danish"),
    "finnisch": ("finnisch", "finnish"),
    "schwedisch": ("schwedisch", "swedish"),
    "norwegisch": ("norwegisch", "norwegian"),
    "slowakisch": ("slowakisch", "slovak"),
    "slowenisch": ("slowenisch", "slovenian", "slovene"),
    "litauisch": ("litauisch", "lithuanian"),
    "lettisch": ("lettisch", "latvian"),
    "estnisch": ("estnisch", "estonian"),
    "mazedonisch": ("mazedonisch", "makedonisch", "macedonian"),
    "persisch": ("persisch", "farsi", "persian"),
    "dari": ("dari",),
    "paschtu": ("paschtu", "pashto"),
    "kurdisch": ("kurdisch", "kurdish"),
    "hebräisch": ("hebräisch", "hebraeisch", "hebrew"),
    "hindi": ("hindi",),
    "urdu": ("urdu",),
    "bengalisch": ("bengalisch", "bengali"),
    "tamil": ("tamil",),
    "vietnamesisch": ("vietnamesisch", "vietnamese"),
    "koreanisch": ("koreanisch", "korean"),
    "thai": ("thai",),
    "indonesisch": ("indonesisch", "indonesian"),
    "malaiisch": ("malaiisch", "malay"),
    "tagalog": ("tagalog", "filipino"),
    "georgisch": ("georgisch", "georgian"),
    "armenisch": ("armenisch", "armenian"),
    "aserbaidschanisch": ("aserbaidschanisch", "azerbaijani"),
    "kasachisch": ("kasachisch", "kazakh"),
    "usbekisch": ("usbekisch", "uzbek"),
    "belarussisch": ("belarussisch", "weißrussisch", "belarusian"),
    "amharisch": ("amharisch", "amharic"),
    "tigrinya": ("tigrinya", "tigrinisch"),
    "somali": ("somali", "somalisch"),
    "swahili": ("swahili", "suaheli"),
    "katalanisch": ("katalanisch", "catalan"),
    "isländisch": ("isländisch", "islaendisch", "icelandic"),
    "irisch": ("irisch", "irish"),
    "luxemburgisch": ("luxemburgisch", "luxembourgish"),
}


# Closed suffix list for a closed-list language stem (Windows Smoke 80f8838:
# „Deutschkompetenz“). Any other stem or suffix keeps its own key (fail-closed).
_COMPOUND_TAIL = re.compile(
    r"(?:sprach)?(?:kenntnis(?:se[n]?)?|kompetenz(?:en)?|f(?:ä|ae)higkeit(?:en)?|niveau)$"
)


def _profile_language_alias(token: str, profile_languages: frozenset[str]) -> bool:
    """``German`` is confirmed when the profile has ``Deutsch`` (and vice versa).

    Only a name from the closed alias list, and only for a language the
    confirmed profile actually lists. Level and native status are not implied.
    """
    folded = token.casefold()
    for key, aliases in _LANGUAGE_ALIASES.items():
        if folded in aliases:
            return key in profile_languages
    return False


# Inflected German adjective of a closed-list language: „deutscher
# Muttersprachler“, „deutsche Muttersprache“ → ``deutsch``.
_ADJECTIVE_ENDING = re.compile(r"e[mnrs]?")


def _languages_in(text: str, extra: frozenset[str]) -> list[tuple[int, str]]:
    """(position, language key) for every language word in ``text``.

    A language word also counts as the head of a compound
    (``Deutschkenntnisse``), never in the middle of a word.
    """
    found: list[tuple[int, str]] = []
    folded = text.casefold()
    names = {alias: key for key, aliases in _LANGUAGE_ALIASES.items() for alias in aliases}
    for key in extra:
        names.setdefault(key, key)
    for alias, key in names.items():
        if len(alias) < 3:
            continue
        for match in re.finditer(rf"(?<!\w){re.escape(alias)}", folded):
            found.append((match.start(), key))
    return sorted(found)


def _norm_salutation(line: str) -> str:
    return re.sub(r"\s+", " ", (line or "").casefold()).strip().rstrip(",;:!. ")
