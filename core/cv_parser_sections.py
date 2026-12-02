"""Ausgelagert aus cv_parser.py (Dateigröße); cv_parser importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import re
from typing import Any
from core.config import CertificateEntry, ExperienceEntry
from core.cv_sections import is_document_title as _is_document_title, is_heading as _is_heading, is_heading_value as _is_heading_value, normalize_bullet as _normalize_bullet
from core.cv_parser_patterns import (  # noqa: F401  (ausgelagert, Namen bleiben hier erreichbar)
    LicenceReading,
    MISSING_IN_DOCUMENT,
    _ABSCHLUSS,
    _AMBIGUOUS_LICENCE_CEFR,
    _DATE,
    _DATE_ONLY_LINE,
    _DEGREE_HINT,
    _END,
    _HYPHEN_KEEPS_CLASS,
    _KNOWN_LANGUAGES,
    _LEADING_CLASS_PREFIX,
    _LEVEL,
    _LICENCE_CLASS_CODES,
    _LICENCE_CONTEXT,
    _LICENSE_CLASS,
    _LICENSE_DELIM_SPLIT,
    _LICENSE_DISPLAY_ORDER,
    _LICENSE_E_VARIANT,
    _MONTH,
    _PERIOD,
    _RECOGNISED_LICENCE_CLASSES,
    _SINCE,
    _SINCE_INLINE,
    _classes_spelled_after_licence_words,
    _evidence_using_licence_words,
    _flat_licence_tokens,
    _iter_licence_classes,
    _licence_class_tail_rejects,
    _license_chunks,
    _one_digit,
    _order_license_codes,
    _single_char_fragment,
    _split_language_chunks,
    _split_licence_text,
    field_confidence,
    leading_driving_class,
    licence_class_tokens,
    logger,
    normalize_driving_license,
)


_SOFTWARE_PROFICIENCY = re.compile(
    r"(?i)\s*[-–—:]\s*(?:"
    r"grundlagen|grundkenntnisse|basis|täglich|taeglich|daily|"
    r"sehr\s+gute\s+kenntnisse|gute\s+kenntnisse|solide\s+kenntnisse|"
    r"sehr\s+sicher|sehr\s+gut|gut|sicher|"
    r"fortgeschritten|experte|expert|"
    r"beginner|intermediate|advanced|basic|proficient|"
    r"kenntnisse"
    r")\s*$"
)


_BARE_PROFICIENCY = re.compile(
    r"(?i)^(grundlagen|grundkenntnisse|basis|täglich|taeglich|daily|fortgeschritten|sehr\s+sicher|"
    r"sehr\s+gut|gut|sicher|beginner|intermediate|advanced|basic|proficient|"
    r"gute\s+kenntnisse|sehr\s+gute\s+kenntnisse|solide\s+kenntnisse)$"
)


def _looks_like_non_software_dump(line: str) -> bool:
    """Reject employment/education/heading/date dumps that leaked into software."""
    text = (line or "").strip()
    if not text:
        return True
    if _BARE_PROFICIENCY.match(text):
        return True
    if _is_heading_value(text) or _is_heading(text):
        return True
    if re.match(
        r"(?i)^(zertifikat|zertifikate|certificates?|führerschein|fuehrerschein|"
        r"fahrerlaubnis|driving\s+licen)",
        text,
    ):
        return True
    # Date ranges / employment timeline fragments.
    if re.search(r"(?i)\b(0?[1-9]|1[0-2])/\d{4}\b", text):
        return True
    if re.search(r"(?i)^\d{4}\s*[-–—]\s*(?:\d{4}|heute|present|aktuell)\b", text):
        return True
    # Bullet skill lists glued with middots are skills, not tools.
    if "•" in text or text.count("·") >= 2:
        return True
    return False


def _join_software_wrap_lines(lines: list[str]) -> list[str]:
    """Join ``Microsoft Dynamics 365 -`` + ``fortgeschritten`` into one entry."""
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.rstrip().endswith(("-", "–", "—", ":")) and i + 1 < len(lines):
            nxt = lines[i + 1].strip()
            if nxt and _BARE_PROFICIENCY.match(nxt):
                out.append(f"{line.rstrip().rstrip('-–—:').strip()} - {nxt}")
                i += 2
                continue
        # "Software: … Microsoft" / next line "365, ProTool, …"
        if out and re.fullmatch(
            r"(?i)microsoft(?:\s+office)?|ms\s*office|adobe|google",
            out[-1].strip().rstrip(",;"),
        ):
            nxt = line.strip()
            if re.match(r"^\d{2,4}\b", nxt):
                prev = out.pop().rstrip(",;")
                line = f"{prev} {nxt}"
        out.append(line)
        i += 1
    return out


def _parse_certificates(body: str) -> list[CertificateEntry]:
    result: list[CertificateEntry] = []
    for raw in body.splitlines():
        line = _normalize_bullet(raw)
        if not line or _is_heading_value(line):
            continue
        # Strip trailing years: "IHK Beschwerdemanagement, 2024"
        line = re.sub(r",?\s*\b(?:19|20)\d{2}\b\s*$", "", line).strip(" ,;")
        parts = re.split(r"\s*;\s*", line) if ";" in line else [line]
        for part in parts:
            part = part.strip()
            if part and not _is_heading_value(part):
                result.append(CertificateEntry(name=part))
    return result


def _inline_licence_mentions(text: str) -> list[str]:
    """Only extract licences from explicit licence phrases — never bare CEFR tokens."""
    found: list[str] = []
    # Same-line only: "Fahrerlaubnis\\nTürkisch" must NOT capture T from the
    # language name (composite Sprachen & Fahrerlaubnis headings).
    patterns = (
        r"(?:Führerschein|Fuehrerschein|Führerscheinklasse(?:n)?|"
        r"Fahrerlaubnis|Fahrerlaubnisklasse(?:n)?|"
        r"Driving\s+Licen[cs]e|Licen[cs]e\s+Class(?:es)?|"
        r"Driving\s+Permits?|"
        r"Rijbewijs|Permis\s+de\s+conduire|Permis\s+de\s+conducir)"
        r"[^\S\n]*[:\-]?[^\S\n]*"
        r"(?:Klassen?[^\S\n]+)?"
        r"([A-Z0-9]{1,3}(?:[^\S\n]*(?:und|,|/|&)[^\S\n]*[A-Z0-9]{1,3})*)",
        r"Category[^\S\n]+([A-Z0-9]{1,3})",
    )
    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            found.extend(normalize_driving_license(m.group(1)))
    return list(dict.fromkeys(found))


_QUAL_START = re.compile(
    r"^(Berufsausbildung|Ausbildung\s+zum|Ausbildung\s+zur|"
    r"Kaufmann|Kauffrau|Mittlere Reife|Fachhochschulreife|Abitur|Bachelor|Master|"
    r"Studium|Fachabitur|Realschulabschluss|Hauptschulabschluss|Promotion|"
    r"B\.?\s*A\.?|B\.?\s*Sc\.?|BCom|M\.?\s*A\.?|M\.?\s*Sc\.?|MBA|A\s*Levels?)",
    re.IGNORECASE,
)


def _looks_like_certificate_line(line: str) -> bool:
    """Single-year training/cert line without a degree-range."""
    if _PERIOD.search(line):
        return False
    # Year-dash open ranges that are education rows (pipe-separated) are not certs.
    if re.match(r"^(?:19|20)\d{2}\s*[–\-—]\s*.+\|", line):
        return False
    if _DEGREE_HINT.search(line) and re.search(r"\d{4}\s*[–\-—]\s*\d{4}", line):
        return False
    return bool(re.match(r"^(?:19|20)\d{2}\s+\S+", line))


_CAREER_BREAK = re.compile(
    r"(?i)\b("
    r"elternzeit|erziehungszeit|elternurlaub|mutterschutz|"
    r"arbeitslosigkeit|arbeitssuchend|sabbatical|pflegezeit|"
    r"unemployment|parental\s+leave|maternity\s+leave|career\s+break"
    r")\b"
)


def _is_career_break_line(line: str) -> bool:
    """True for parental leave / unemployment / sabbatical — not education."""
    cleaned = _normalize_bullet(line)
    if not cleaned:
        return False
    return bool(_CAREER_BREAK.search(cleaned))


def _parse_experience(body: str) -> list[ExperienceEntry]:
    lines = [ln.rstrip() for ln in body.splitlines()]
    entries: list[ExperienceEntry] = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if _is_heading(line):
            i += 1
            continue

        start = end = ""
        title = ""
        company = ""
        location = ""
        opened_by_date = False

        sm_inline = _SINCE_INLINE.match(line)
        pm = _PERIOD.search(line)
        sm = _SINCE.match(line)
        date_only = _DATE_ONLY_LINE.match(line)

        if sm_inline and not pm:
            start = sm_inline.group("start")
            end = "aktuell"
            title = sm_inline.group("title").strip(" |–—-")
            opened_by_date = True
            i += 1
        elif pm and pm.start() <= 2:
            start = pm.group("start").replace("Seit ", "").replace("seit ", "").strip()
            end = pm.group("end").strip()
            rest = line[pm.end() :].strip(" |–—-")
            opened_by_date = True
            i += 1
            if rest:
                # "date | title | company" or "date - title"
                parts = [p.strip() for p in re.split(r"\s*\|\s*", rest) if p.strip()]
                if len(parts) >= 2:
                    title = parts[0]
                    company = parts[1]
                    if len(parts) >= 3:
                        location = parts[2]
                else:
                    title = rest
        elif sm:
            start = sm.group("start")
            end = "aktuell"
            opened_by_date = True
            i += 1
        elif date_only:
            # Split range on two consecutive date-only lines: "01/2018" / "06/2020"
            start = date_only.group("date")
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            end_m = _DATE_ONLY_LINE.match(lines[j].strip()) if j < len(lines) else None
            if end_m:
                end = end_m.group("date")
                i = j + 1
                opened_by_date = True
            else:
                i += 1
                continue
        else:
            if line.startswith(("•", "-", "–", "*")):
                i += 1
                continue
            # Title-/company-first layouts: peek ahead for a date line.
            look = None
            look_idx = None
            for j in range(i + 1, min(i + 4, len(lines))):
                cand = lines[j].strip()
                if not cand:
                    continue
                if (
                    _PERIOD.search(cand)
                    or _SINCE.match(cand)
                    or _SINCE_INLINE.match(cand)
                ):
                    look = cand
                    look_idx = j
                    break
                if _is_heading(cand) or cand.startswith(("•", "-", "–", "*")):
                    break
            if look is None or look_idx is None:
                i += 1
                continue
            title = line
            # Optional company line between title and date
            company_candidate = ""
            for j in range(i + 1, look_idx):
                mid = lines[j].strip()
                if mid and not mid.startswith(("•", "-", "–", "*")):
                    company_candidate = mid
                    break
            if company_candidate:
                company = company_candidate
            sm_inline = _SINCE_INLINE.match(look)
            pm = _PERIOD.search(look)
            sm = _SINCE.match(look)
            if sm_inline and not pm:
                start = sm_inline.group("start")
                end = "aktuell"
                if sm_inline.group("title").strip():
                    # rare: "Seit DATE title" after company
                    pass
            elif pm:
                start = pm.group("start").replace("Seit ", "").replace("seit ", "").strip()
                end = pm.group("end").strip()
            elif sm:
                start = sm.group("start")
                end = "aktuell"
            i = look_idx + 1

        def _next_nonempty(idx: int) -> tuple[int, str]:
            while idx < len(lines) and not lines[idx].strip():
                idx += 1
            if idx >= len(lines):
                return idx, ""
            return idx, lines[idx].strip()

        if not title:
            i, title = _next_nonempty(i)
            if title and not (_PERIOD.search(title) or _SINCE.match(title) or _is_heading(title)):
                i += 1
            else:
                title = ""

        # Title may still contain "title | company"
        if title and "|" in title and not company:
            parts = [p.strip() for p in title.split("|")]
            title = parts[0]
            if len(parts) > 1:
                company = parts[1]
            if len(parts) > 2:
                location = parts[2]

        if not company:
            i, company_line = _next_nonempty(i)
            if company_line and not (
                _PERIOD.search(company_line)
                or _SINCE.match(company_line)
                or _is_heading(company_line)
                or company_line.startswith(("•", "-", "–", "*"))
            ):
                company = company_line
                i += 1
                if "," in company_line:
                    company, location = [p.strip() for p in company_line.rsplit(",", 1)]

        responsibilities: list[str] = []
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt:
                i += 1
                if i < len(lines) and (
                    _PERIOD.search(lines[i].strip()) or _SINCE.match(lines[i].strip()) or _SINCE_INLINE.match(lines[i].strip())
                ):
                    break
                continue
            if (
                _PERIOD.search(nxt)
                or _SINCE.match(nxt)
                or _SINCE_INLINE.match(nxt)
                or _DATE_ONLY_LINE.match(nxt)
                or _is_heading(nxt)
            ):
                break
            # Title-first next job (title [/ company] / date). Skip this heuristic
            # for date-first records: the next job always starts with a date, so
            # prose / middot duty lines before that date are responsibilities.
            if not nxt.startswith(("•", "-", "–", "*")) and not opened_by_date:
                date_line: str | None = None
                intervening = 0
                for j in range(i + 1, min(i + 4, len(lines))):
                    cand = lines[j].strip()
                    if not cand:
                        continue
                    if _PERIOD.search(cand) or _SINCE.match(cand) or _SINCE_INLINE.match(cand):
                        date_line = cand
                        break
                    if cand.startswith(("•", "-", "–", "*")) or _is_heading(cand):
                        break
                    intervening += 1
                if date_line is not None:
                    embeds_title = "|" in date_line or bool(
                        _SINCE_INLINE.match(date_line) and not _PERIOD.search(date_line)
                    )
                    if not (embeds_title and intervening == 0):
                        break
            cleaned = _normalize_bullet(nxt)
            if cleaned:
                responsibilities.append(cleaned)
            i += 1

        if title or company:
            entries.append(
                ExperienceEntry(
                    title=title,
                    company=company,
                    location=location,
                    start_date=start,
                    end_date=end,
                    responsibilities=responsibilities,
                )
            )
    return entries


_LICENCE_LINE = re.compile(
    r"(?i)^(führerschein|fuehrerschein|fahrerlaubnis|driving\s+licen|"
    r"rijbewijs|permis\s+de\s+conduire|permis\s+de\s+conducir)"
)


_EDU_LINE_HINT = re.compile(
    r"(?i)\b("
    r"ausbildung|studium|bachelor|master|diplom|magister|abitur|matura|"
    r"schule|schulisch|university|hochschule|fachhochschule|berufsschule|"
    r"handelsschule|realschule|gymnasium|volksschule|oberschule|"
    r"student|studierende|lehrgang\s+zum|lehre\b"
    r")\b"
)


def _split_education_and_experience_body(body: str) -> tuple[str, str, str]:
    """Split a compound Ausbildung+Berufserfahrung section into edu / work / other."""
    edu_lines: list[str] = []
    exp_lines: list[str] = []
    other_lines: list[str] = []
    for raw in body.splitlines():
        stripped = raw.strip()
        if not stripped:
            continue
        if re.match(r"(?i)^(software|edv|it|tools)\s*:", stripped):
            other_lines.append(raw)
            continue
        if _EDU_LINE_HINT.search(stripped):
            edu_lines.append(raw)
        else:
            exp_lines.append(raw)
    return "\n".join(edu_lines), "\n".join(exp_lines), "\n".join(other_lines)


def _split_kenntnisse_list_items(payload: str) -> list[str]:
    """Split labeled Kenntnisse payloads without breaking product slashes (S/4HANA)."""
    parts: list[str] = []
    for part in re.split(r"\s*[,;|]\s*", payload or ""):
        part = part.strip(" .")
        if part:
            parts.append(part)
    return parts


_KNOWN_SOFTWARE_TOKENS = (
    "microsoft 365", "microsoft office", "office 365", "m365", "docuware",
    "sharepoint", "onedrive", "teams", "power automate", "power apps",
    "datev", "sap", "salesforce", "hubspot", "jira", "confluence",

    "office", "excel", "word", "outlook", "powerpoint", "sap", "datev", "jira",
    "confluence", "salesforce", "teams", "windows", "linux", "photoshop",
    "illustrator", "indesign", "adobe indesign", "autocad", "python", "java", "sql", "powerpoint",
    "power bi", "powerbi", "tableau", "zendesk", "hubspot", "navision", "odoo",
    "za office", "upway", "sage", "lexware", "tobii", "chrome", "firefox",
    # Common tools in DE skilled-trade / tech CVs (secondary signal only)
    "figma", "docker", "blender", "qgis", "protool", "davinci resolve", "davinci",
    "unreal engine", "unreal engine 5", "siemens tia portal",
    "tia portal", "s/4hana", "sap s/4hana",
)


_SOFT_SKILL_HINTS = (
    # Note: bare "management" / "-tion" are intentionally NOT hints — they over-match
    # (e.g. compound product names, "Automation", "Documentation"). Compounds like
    # Beschwerdemanagement are handled via _SOFT_SKILL_COMPOUND below.
    "beratung", "orientierung", "kommunikation", "organisation",
    "teamfähigkeit", "teamfaehigkeit", "belastbarkeit", "zuverlässigkeit",
    "zuverlaessigkeit", "verkauf", "akquise", "verhandlung", "reklamation",
    "beschwerde", "kunden", "serviceorient", "führung", "fuehrung",
)


# Compounds / phrases that are soft skills without treating bare "management" as a hint.
_SOFT_SKILL_COMPOUND = re.compile(
    r"(?i)(?:"
    r"\w{3,}(?:management|orientierung|beratung)\b"
    r"|(?<!\w)management(?!\w)\s+\w"
    r"|\w+\s+(?<!\w)management(?!\w)"
    r")"
)


def _known_software_token_match(low: str) -> bool:
    """True when a known software token appears as a whole word (not a substring)."""
    return any(
        re.search(rf"(?<!\w){re.escape(tok)}(?!\w)", low)
        for tok in _KNOWN_SOFTWARE_TOKENS
    )


def _soft_skill_hint_match(low: str) -> bool:
    """Stem/prefix hint match with a leading word boundary (not mid-token)."""
    return any(re.search(rf"(?<!\w){re.escape(h)}", low) for h in _SOFT_SKILL_HINTS)


def _looks_like_soft_skill(value: str) -> bool:
    """True for competency phrases that should not live in the software list."""
    low = (value or "").strip().lower()
    if not low or " / " in low or "(" in low:
        return False
    if _known_software_token_match(low):
        return False
    # Product-like tokens (digits, versions, brand-ish single tokens)
    if re.search(r"\d|\b(office|excel|word|sap|datev|sql|linux|windows|notion|asana|jira|slack|trello)\b", low):
        return False
    if len(low) > 60 or len(low) < 4:
        return False
    hint = _soft_skill_hint_match(low)
    compound = bool(_SOFT_SKILL_COMPOUND.search(low))
    # Single-token product names (Notion, DocuWare) are NOT soft skills.
    if " " not in low and not hint and not compound:
        return False
    if hint or compound:
        return True
    # Multi-word competency suffixes — exclude bare "-tion" (too many FPs).
    return " " in low and any(low.endswith(suf) for suf in ("keit", "ung", "ismus"))


def _looks_like_software(value: str) -> bool:
    low = (value or "").lower()
    if " / " in low:
        return True
    return _known_software_token_match(low)


_HEADING_LINE = re.compile(
    r"^(Berufserfahrung|Berufliche Erfahrung|Beruflicher Werdegang|Ausbildung|"
    r"Weiterbildungen|Sprachen|Sprachkenntnisse|EDV|EDV-Kenntnisse|Führerschein|"
    r"Fähigkeiten|Kompetenzen|Kenntnisse|Experience|Education|Skills|"
    r"Professional Experience|Employment History|Career History|Employment|"
    r"Academic Background|Language Proficiency|Certifications|Certificates|"
    r"Tech Stack|Tools|Systems|Additional Skills|Core Skills|Key Skills|"
    r"Capabilities|Praxiserfahrung|Fahrerlaubnis|Qualifikation|Weiterbildung|"
    r"Persönliche Daten|Über mich|Profil|Zusammenfassung|Kontakt|"
    r"Praxis|Stationen|Werdegang|Bildungsweg|Schule\s*&\s*Ausbildung|"
    r"Schule\s+und\s+Ausbildung|Werkzeuge)\b",
    re.I,
)


_COUNTRY_TOKEN = (
    r"DE|AT|CH|FR|NL|BE|LU|PL|DK|CZ|IT|ES|PT|SE|NO|FI|IE|UK|GB|SI|"
    r"Deutschland|Österreich|Schweiz|France|Frankreich|Netherlands|Nederland|"
    r"Niederlande|Luxemburg|Luxembourg|"
    r"Belgium|Belgien|Belgium|Poland|Polen|Polska|Denmark|Dänemark|Daenemark|"
    r"Czechia|Tschechien|Germany|Austria|Switzerland|United Kingdom|Ireland|"
    r"Sweden|Schweden|Sverige|Norway|Norwegen|Slovenia|Slowenien"
)


# Unicode letters for EU street/city names (ł, ś, å, é, č, …).
# Latin-1 + Latin Extended-A/B cover PL/CZ/SI/SE/DK/FR accented letters.
_CITY_CHARS = r"A-Za-zÀ-ÖØ-öø-ÿ\u0100-\u024FÄÖÜäöüß\(\)"


# Optional street prefix so city-only headers ("1234 City | AT", "350 02 City | CZ") match.
_STREET_OPT = r"(?:(?P<street>.+?)\s*[|,]?\s*)?"


_POSTAL_DE = re.compile(
    rf"{_STREET_OPT}(?P<plz>\d{{5}})\s+(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s']*?)"
    rf"(?:\s*[,|·]\s*(?P<country>{_COUNTRY_TOKEN}))?"
    r"(?=\s*[,|·]|\s*$)"
)


_POSTAL_AT_CH = re.compile(
    # AT/CH/BE/DK (and some FR/NL border cases) use 4-digit postal codes.
    rf"{_STREET_OPT}(?P<plz>\d{{4}})\s+(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s']*?)"
    rf"(?:\s*[,|·]\s*(?P<country>{_COUNTRY_TOKEN}))?"
    r"(?=\s*[,|·]|\s*$)"
)


# Dutch: "7511 AB Enschede" (4 digits + 2 letters)
_POSTAL_NL = re.compile(
    rf"{_STREET_OPT}(?P<plz>\d{{4}})\s+(?P<letters>[A-Z]{{2}})\s+"
    rf"(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s']*?)"
    rf"(?:\s*[,|·]\s*(?P<country>{_COUNTRY_TOKEN}))?"
    r"(?=\s*[,|·]|\s*$)",
    re.I,
)


# Luxembourg: "L-1616 Luxembourg"
_POSTAL_LU = re.compile(
    rf"{_STREET_OPT}L-?(?P<plz>\d{{4}})\s+(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s']*?)"
    rf"(?:\s*[,|·]\s*(?P<country>{_COUNTRY_TOKEN}))?"
    r"(?=\s*[,|·]|\s*$)",
    re.I,
)


# Poland: "NN-NNN City" (street optional for city-only headers)
_POSTAL_PL = re.compile(
    rf"{_STREET_OPT}(?P<plz>\d{{2}}-\d{{3}})\s+"
    rf"(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s']*?)"
    rf"(?:\s*[,|·]\s*(?P<country>{_COUNTRY_TOKEN}))?"
    r"(?=\s*[,|·]|\s*$)",
    re.I,
)


# Czech / Swedish spaced postal codes: "NNN NN City" / "NN NNN City"
_POSTAL_SPACED = re.compile(
    rf"{_STREET_OPT}(?P<plz>\d{{3}}\s+\d{{2}}|\d{{2}}\s+\d{{3}})\s+"
    rf"(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s']*?)"
    rf"(?:\s*[,|·]\s*(?P<country>{_COUNTRY_TOKEN}))?"
    r"(?=\s*[,|·]|\s*$)",
    re.I,
)


_POSTAL_UK_IE = re.compile(
    r"(?P<street>.+?)\s*[·|,]\s*(?P<city>[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ\-\s]+?)\s+"
    r"(?P<pc>(?:[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}|[A-Z]\d{2}\s*[A-Z0-9]{4}))"
    r"(?:\s*[,|·]?\s*(?P<country>United Kingdom|Ireland|UK|IE))?",
    re.I,
)


_CITY_ONLY = re.compile(
    rf"^(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s']{{1,40}})"
    rf"(?:\s*[,|·]\s*(?P<country>{_COUNTRY_TOKEN}|[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ\s]+))?"
    r"\s*(?:\||$)",
    re.I,
)


_COUNTRY_INLINE = re.compile(
    rf"(?i)(?:^|[\s|·,])(?P<country>{_COUNTRY_TOKEN})(?=$|[\s|·,])"
)


_DOB = re.compile(
    r"(?:Geburtsdatum|geboren(?:\s+am)?|DoB|Date of birth|Born|"
    r"N[eé]\s*\(\s*e\s*\)|Nee|Né|Ne)\s*[:\-]?\s*"
    r"(?P<dob>\d{1,2}\.\d{1,2}\.\d{2,4})",
    re.I,
)


_NAME_RE = re.compile(
    # Unicode letters (incl. Ş, ł) with optional internal apostrophe/hyphen
    # (N'Diaye, El-Sayed). Digits and underscores rejected.
    r"^[^\W\d_](?:[^\W\d_]|['\-])*(?:\s+[^\W\d_](?:[^\W\d_]|['\-])*){1,3}$",
    re.UNICODE,
)


def _norm_simple(s: str) -> str:
    s = (s or "").strip().lower()
    s = s.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s)


def _contains_name(text: str, personal: dict[str, str]) -> bool:
    full = f"{personal.get('first_name', '')} {personal.get('last_name', '')}".strip().lower()
    return bool(full) and full in (text or "").strip().lower()


def _clean_street_fragment(
    street: str,
    personal: dict[str, str],
    *,
    labels: tuple[str, ...] = ("Adresse", "Anschrift"),
) -> str:
    """Strip name prefixes, bullets, and address labels from street captures."""
    raw = (street or "").strip(" ,;·|•-*–—")
    if not raw:
        return ""
    label_re = "|".join(re.escape(l) for l in labels)
    raw = re.sub(rf"^(?:{label_re})\s*[:\-]?\s*", "", raw, flags=re.I)
    raw = re.sub(r",?\s*(Germany|Deutschland|United Kingdom|Ireland)\s*$", "", raw, flags=re.I)
    raw = re.sub(r"^[\s•\-–—*·]+", "", raw)
    # Drop leading person name duplicated onto the address line.
    fn = (personal.get("first_name") or "").strip()
    ln = (personal.get("last_name") or "").strip()
    if fn and ln:
        raw = re.sub(
            rf"^{re.escape(fn)}\s+{re.escape(ln)}\s*[,|]?\s*",
            "",
            raw,
            flags=re.I,
        )
    elif fn:
        raw = re.sub(rf"^{re.escape(fn)}\s*[,|]?\s*", "", raw, flags=re.I)
    raw = raw.strip(" ,;·|")
    if not raw or "@" in raw:
        return ""
    # Prefer streets that look like an address (digit or known street suffix).
    if re.search(r"\d", raw) or re.search(
        r"(?i)\b("
        r"str(?:asse|\.|aße)?|weg|platz|allee|ring|gasse|"
        r"ul\.?|ulica|vej|gatan|gata|boulevard|blvd\.?|avenue|ave\.?|"
        r"rue|route|laan|straat|chemin"
        r")\b",
        raw,
    ):
        return raw
    return ""


def _apply_postal_match(m: re.Match[str], personal: dict[str, str], *, labels: tuple[str, ...] = ("Adresse", "Anschrift")) -> None:
    street_raw = m.groupdict().get("street") or ""
    street = _clean_street_fragment(street_raw, personal, labels=labels)
    if street:
        personal["street"] = street
    if "plz" in m.groupdict() and m.group("plz"):
        plz = m.group("plz")
        # Dutch postal codes keep the letter pair: "7511 AB"
        if m.groupdict().get("letters"):
            plz = f"{plz} {m.group('letters').upper()}"
        # Preserve spaced CZ/SE codes as written.
        personal["postal_code"] = re.sub(r"\s+", " ", plz.strip())
    if "pc" in m.groupdict() and m.groupdict().get("pc"):
        personal["postal_code"] = re.sub(r"\s+", " ", m.group("pc").strip().upper())
    city = (m.group("city") or "").strip(" ,;·|")
    city = re.sub(
        r"[,|·]?\s*(Germany|Deutschland|France|Frankreich|Austria|Österreich|"
        r"Switzerland|Schweiz|Poland|Polen|Polska|Sweden|Schweden|Sverige|"
        r"Belgium|Belgien|Slovenia|Slowenien|Denmark|Dänemark|Czechia|Tschechien)\s*$",
        "",
        city,
        flags=re.I,
    ).strip()
    if city:
        personal["city"] = city
    if m.groupdict().get("country"):
        personal["country"] = m.group("country").strip()
    # House number: "... 22" or "ul. Name 22" — last numeric token.
    hn = re.search(r"^(?P<s>.+?)\s+(?P<n>\d+[a-zA-Z]?)$", personal.get("street", ""))
    if hn:
        personal["house_number"] = hn.group("n")
        personal["street"] = hn.group("s").strip(" ,;·|")


def _match_postal_line(line: str) -> re.Match[str] | None:
    """Try DE/FR 5-digit, PL, spaced CZ/SE, NL, LU, AT/CH/BE 4-digit, then UK/IE."""
    m = _POSTAL_DE.search(line)
    if m:
        return m
    m = _POSTAL_PL.search(line)
    if m:
        return m
    m = _POSTAL_SPACED.search(line)
    if m:
        return m
    m = _POSTAL_NL.search(line)
    if m:
        return m
    m = _POSTAL_LU.search(line)
    if m:
        return m
    m = _POSTAL_AT_CH.search(line)
    if m:
        # Avoid treating house numbers as AT PLZ: require a country token or
        # a clear structured separator (", PLZ City" or pipe-separated header).
        if m.groupdict().get("country") or "," in line or "|" in line:
            return m
    return _POSTAL_UK_IE.search(line)


def _maybe_fill_country_from_line(line: str, personal: dict[str, str]) -> None:
    """Capture an explicit country token from a contact/address line."""
    if personal.get("country"):
        return
    # Prefer country after a separator so "Luxembourg | Luxemburg" keeps city≠country.
    m_after = re.search(
        rf"(?i)[,|·]\s*(?P<country>{_COUNTRY_TOKEN})(?=$|[\s|·,])",
        line or "",
    )
    if m_after:
        personal["country"] = m_after.group("country").strip()
        return
    m = _COUNTRY_INLINE.search(line or "")
    if not m:
        return
    token = m.group("country").strip()
    city = (personal.get("city") or "").strip()
    if city and token.lower() == city.lower():
        return
    personal["country"] = token


def _extract_personal_from_lines(lines: list[str], personal: dict[str, str]) -> dict[str, str]:
    """Fill missing name/address fields from an arbitrary list of CV lines."""
    for line in lines:
        line = (line or "").strip()
        if not line:
            continue
        if "@" in line or re.search(r"\+?\d[\d\s\-()]{7,}\d", line):
            continue
        if _DOB.search(line):
            continue
        if _is_heading_value(line) or _is_heading(line) or _is_document_title(line):
            continue
        if line.isupper() and len(line.split()) >= 2:
            continue
        if not personal.get("first_name") and _NAME_RE.fullmatch(line):
            parts = line.split()
            if 2 <= len(parts) <= 4:
                personal["first_name"] = parts[0]
                personal["last_name"] = " ".join(parts[1:])
                break

    for idx, line in enumerate(lines):
        line = (line or "").strip()
        if not line or personal.get("postal_code"):
            continue
        m = _match_postal_line(line)
        if m:
            labels = ("Adresse", "Address") if "pc" in m.groupdict() else ("Adresse", "Anschrift")
            _apply_postal_match(m, personal, labels=labels)
            _maybe_fill_country_from_line(line, personal)
            # City+PLZ-only match: previous non-empty line is often the street
            # ("Beispielweg 5" / "80331 München").
            if not personal.get("street") and idx > 0:
                prev = (lines[idx - 1] or "").strip()
                if prev and "@" not in prev and not re.match(r"^\d{5}\b", prev):
                    if not (_NAME_RE.fullmatch(prev) and len(prev.split()) >= 2):
                        cleaned = _clean_street_fragment(prev, personal)
                        if cleaned:
                            personal["street"] = cleaned
                            hn = re.search(r"^(?P<s>.+?)\s+(?P<n>\d+[a-zA-Z]?)$", cleaned)
                            if hn:
                                personal["house_number"] = hn.group("n")
                                personal["street"] = hn.group("s").strip(" ,;·|")
            break
        _maybe_fill_country_from_line(line, personal)

    # Standalone "12345 München" or street-only line above PLZ.
    if not personal.get("postal_code"):
        for idx, line in enumerate(lines):
            line = (line or "").strip()
            m = re.match(
                rf"^(?P<plz>\d{{5}}|\d{{4}}|\d{{2}}-\d{{3}}|\d{{3}}\s+\d{{2}}|\d{{2}}\s+\d{{3}})\s+"
                rf"(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s']*)$",
                line,
            )
            if not m:
                continue
            personal["postal_code"] = re.sub(r"\s+", " ", m.group("plz").strip())
            personal["city"] = m.group("city").strip()
            # Previous non-empty line may be the street
            if not personal.get("street") and idx > 0:
                prev = (lines[idx - 1] or "").strip()
                if prev and "@" not in prev and not re.match(r"^\d{5}\b", prev):
                    if not (_NAME_RE.fullmatch(prev) and len(prev.split()) >= 2):
                        cleaned = _clean_street_fragment(prev, personal)
                        if cleaned:
                            personal["street"] = cleaned
                            hn = re.search(r"^(?P<s>.+?)\s+(?P<n>\d+[a-zA-Z]?)$", cleaned)
                            if hn:
                                personal["house_number"] = hn.group("n")
                                personal["street"] = hn.group("s").strip(" ,;·|")
            break

    if not personal.get("city"):
        for line in lines:
            candidate = (line or "").split("|", 1)[0].strip()
            if not candidate or "@" in candidate or re.search(r"\d", candidate):
                continue
            if personal.get("first_name") and _contains_name(candidate, personal):
                continue
            if _NAME_RE.fullmatch(candidate) and len(candidate.split()) >= 2:
                continue
            m3 = _CITY_ONLY.match(candidate) or _CITY_ONLY.match(line)
            if m3 and not re.search(r"\d", m3.group("city")):
                city = m3.group("city").strip()
                if city.lower() not in {"germany", "deutschland", "united kingdom", "ireland"}:
                    personal["city"] = city
                    if m3.group("country"):
                        personal["country"] = m3.group("country").strip()
                    break

    if personal.get("street") or personal.get("postal_code"):
        street_disp = personal.get("street", "")
        hn = personal.get("house_number", "")
        if street_disp and hn and hn not in street_disp:
            street_disp = f"{street_disp} {hn}"
        parts = [
            street_disp,
            f"{personal.get('postal_code', '')} {personal.get('city', '')}".strip(),
        ]
        personal["address"] = ", ".join(p for p in parts if p)
    elif personal.get("city") and not personal.get("address"):
        personal["address"] = personal["city"]
    return personal


def _parse_personal_header(text: str, sections: dict[str, str]) -> dict[str, str]:
    """Extract name/address from the CV header (before first known section)."""
    personal: dict[str, str] = {}
    header_lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if header_lines and not all(_is_document_title(x) for x in header_lines):
                break
            continue
        # Document titles must be skipped before heading detection so that
        # "Resume" / "Curriculum Vitae" / "PROFILE" never end the header early.
        if _is_document_title(line):
            continue
        if _HEADING_LINE.match(line) or _is_heading(line):
            break
        header_lines.append(line)
        if len(header_lines) >= 12:
            break

    for line in header_lines:
        if "@" in line or re.search(r"\+?\d[\d\s\-()]{7,}\d", line):
            continue
        if _DOB.search(line):
            continue
        if _is_heading_value(line) or _is_heading(line) or _is_document_title(line):
            continue
        # Reject ALL-CAPS multi-word titles that aren't typical names
        if line.isupper() and len(line.split()) >= 2:
            continue
        if _NAME_RE.fullmatch(line):
            parts = line.split()
            if 2 <= len(parts) <= 4:
                personal["first_name"] = parts[0]
                personal["last_name"] = " ".join(parts[1:])
                break

    for line in header_lines:
        m = _match_postal_line(line)
        if m:
            labels = ("Adresse", "Address") if "pc" in m.groupdict() else ("Adresse", "Anschrift")
            _apply_postal_match(m, personal, labels=labels)
            _maybe_fill_country_from_line(line, personal)
            break
        _maybe_fill_country_from_line(line, personal)

    # City-only headers (deliberately incomplete contact data)
    if not personal.get("city"):
        for line in header_lines:
            # "Luxembourg | Luxemburg · email" — city + country without street/PLZ
            m_city_country = re.match(
                rf"^(?P<city>[{_CITY_CHARS}][{_CITY_CHARS}\-\s]{{1,40}}?)\s*[|·,]\s*"
                rf"(?P<country>{_COUNTRY_TOKEN})\b",
                line,
                re.I,
            )
            if m_city_country and not re.search(r"\d", m_city_country.group("city")):
                city = m_city_country.group("city").strip()
                country = m_city_country.group("country").strip()
                # Allow city names that are also country tokens (e.g. Luxembourg | Luxemburg)
                # when a distinct country token follows.
                if city.lower() != country.lower():
                    personal["city"] = city
                    personal["country"] = country
                    break
                if city.lower() not in {
                    "germany",
                    "deutschland",
                    "united kingdom",
                    "ireland",
                    "niederlande",
                    "netherlands",
                    "schweiz",
                    "switzerland",
                    "österreich",
                    "austria",
                }:
                    personal["city"] = city
                    personal["country"] = country
                    break
            # Prefer the segment before "|" when contact is "City | email"
            candidate = line.split("|", 1)[0].strip()
            if "@" in candidate or re.search(r"\d", candidate):
                continue
            # Do not treat the person's name line as a city.
            if personal.get("first_name") and _contains_name(candidate, personal):
                continue
            if _NAME_RE.fullmatch(candidate) and len(candidate.split()) >= 2:
                continue
            m3 = _CITY_ONLY.match(candidate) or _CITY_ONLY.match(line)
            if m3 and not re.search(r"\d", m3.group("city")):
                city = m3.group("city").strip()
                if city.lower() not in {"germany", "deutschland", "united kingdom", "ireland"}:
                    personal["city"] = city
                    if m3.group("country"):
                        personal["country"] = m3.group("country").strip()
                    else:
                        _maybe_fill_country_from_line(line, personal)
                    break
            _maybe_fill_country_from_line(line, personal)

    dob_m = _DOB.search(text)
    if dob_m:
        personal["date_of_birth"] = dob_m.group("dob")

    if personal.get("street") or personal.get("postal_code"):
        street_disp = personal.get("street", "")
        hn = personal.get("house_number", "")
        if street_disp and hn and hn not in street_disp:
            street_disp = f"{street_disp} {hn}"
        parts = [
            street_disp,
            f"{personal.get('postal_code', '')} {personal.get('city', '')}".strip(),
        ]
        personal["address"] = ", ".join(p for p in parts if p)
    elif personal.get("city"):
        personal["address"] = personal["city"]

    # Many German CVs put contact data under "Persönliche Daten" / Profil —
    # that content lands in sections["profile"] and was previously ignored.
    needs = not (personal.get("first_name") and (personal.get("street") or personal.get("city")))
    if needs:
        profile_body = sections.get("profile") or sections.get("general") or ""
        if profile_body.strip():
            personal = _extract_personal_from_lines(profile_body.splitlines(), personal)

    return personal


def _as_sequence(items: Any) -> list:
    """Turn a parsed field into entries. A string is never walked character by character.

    Commas, ``und``/``and`` and slashes separate tokens. A piece that still
    contains spaces is split only when every part is a recognised licence
    class, so ``B BE`` becomes ``B`` and ``BE`` while ``Klasse 3`` stays one entry.
    """
    if isinstance(items, str):
        return _split_licence_text(items)
    return list(items or [])
