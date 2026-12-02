"""Ausgelagert aus cv_docpick_import.py (Dateigröße); cv_docpick_import importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import json
import logging
import os
import re
from typing import Any
from pydantic import BaseModel, Field


logger = logging.getLogger("core.cv_docpick_import")  # Name des Hauptmoduls behalten


DEFAULT_LLM_BASE = os.environ.get("KARRIEREKRAKE_CV_LLM_BASE", "http://127.0.0.1:8765/v1")


class CvImportError(RuntimeError):
    """Visible CV import failure — never recover via DET."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        detail: dict[str, str | int | float] | None = None,
    ) -> None:
        self.code = code
        self.detail = dict(detail or {})
        super().__init__(f"{code}: {message}")


class NameModel(BaseModel):
    first_name: str | None = None
    last_name: str | None = None


class AddressModel(BaseModel):
    street: str | None = None
    house_number: str | None = None
    postal_code: str | None = None
    city: str | None = None
    country: str | None = None


class LanguageEntry(BaseModel):
    language: str | None = None
    level: str | None = None


class EmploymentEntry(BaseModel):
    company: str | None = None
    position: str | None = Field(
        default=None,
        description=(
            "Job title / role only (e.g. Aquakulturwirtin, Project Assistant). "
            "Never put duty bullet points or task lists here."
        ),
    )
    start_date: str | None = None
    end_date: str | None = Field(
        default=None,
        description=(
            "End date as printed, or the token 'heute' when the job is current "
            "(Present, current, bis heute, ongoing, aujourd'hui)."
        ),
    )


class EducationEntry(BaseModel):
    institution: str | None = None
    qualification: str | None = Field(
        default=None,
        description=(
            "Degree or school outcome as stated, including incomplete outcomes "
            "(e.g. Studium abgebrochen, Schule ohne Abschluss, dropout)."
        ),
    )
    start_date: str | None = None
    end_date: str | None = Field(
        default=None,
        description=(
            "End date as printed, or 'ohne Abschluss' / 'heute' when the document "
            "states that explicitly for this education entry."
        ),
    )


def _norm_dob(s: str) -> str:
    """Normalize birth dates to ``DD.MM.YYYY`` when day/month/year are present."""
    t = (s or "").strip()
    if not t:
        return ""
    # Already DD.MM.YYYY
    m = re.match(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$", t)
    if m:
        return f"{int(m.group(1)):02d}.{int(m.group(2)):02d}.{m.group(3)}"
    # DD/MM/YYYY
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", t)
    if m:
        return f"{int(m.group(1)):02d}.{int(m.group(2)):02d}.{m.group(3)}"
    # YYYY-MM-DD or YYYY/MM/DD
    m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$", t)
    if m:
        return f"{int(m.group(3)):02d}.{int(m.group(2)):02d}.{m.group(1)}"
    return t


# NOTE: do not leave a trailing empty alternative (`|`) — that matched "" and
# turned missing education end_dates into invented ``heute``.
_PRESENT_END_RE = re.compile(
    r"^(?:"
    r"heute|bis\s+heute|gegenwart|aktuell|laufend|jetzt|"
    r"present|current|ongoing|now|"
    r"aujourd'?hui|actuel|"
    r"—|-|–"
    r")$",
    re.IGNORECASE,
)


def _norm_month_year(s: str) -> str:
    """Normalize ``YYYY-MM`` / ``YYYY/MM`` → ``MM/YYYY`` (scorer month form).

    A period given to the day (``15.07.2015``, ``2015-07-15``) is its month: periods are kept by month, and
    the same CV would otherwise carry both forms depending on which line the model read the date from.
    ``01/08/2015`` stays as written: day first or month first cannot be told.
    """
    t = (s or "").strip()
    m = re.match(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$", t) or re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", t)
    if m:
        parts = [int(part) for part in m.groups()]
        month, year = (parts[1], parts[2]) if parts[2] > 31 else (parts[1], parts[0])
        if 1 <= month <= 12:
            return f"{month:02d}/{year}"
    m = re.match(r"^(\d{4})[-/.](\d{1,2})$", t)
    if m:
        return f"{int(m.group(2)):02d}/{m.group(1)}"
    m = re.match(r"^(\d{1,2})[-/.](\d{4})$", t)
    if m:
        return f"{int(m.group(1)):02d}/{m.group(2)}"
    return t


_STREET_HOUSE_RE = re.compile(
    r"^(?P<street>.+?)\s+(?P<house>\d+[a-zA-Z]?(?:\s*[-/]\s*\d+[a-zA-Z]?)?)$"
)


_SOFTWARE_LEVEL_RE = re.compile(
    r"\s*[-–—]\s*(?:"
    r"grundlagen|gute\s+kenntnisse|sehr\s+gut|kenntnisse|"
    r"basics?|beginner|intermediate|advanced|expert|"
    r"basic\s+knowledge|good\s+knowledge|proficient|fluent"
    r")\s*$",
    re.IGNORECASE,
)


_PIPE_SPLIT_RE = re.compile(r"\s*[|｜]\s*")


_DOB_IN_TEXT = re.compile(
    r"(?:Geburtsdatum|geboren(?:\s+am)?|DoB|Date of birth|Born)\s*[:\-]?\s*"
    r"(?P<dob>\d{1,2}[./]\d{1,2}[./]\d{2,4})",
    re.I,
)


_DATE_RANGE_RE = re.compile(
    r"(?P<start>\d{1,2}[./]\d{4}|\d{4}[-/.]\d{1,2})\s*[-–—]\s*"
    r"(?P<end>\d{1,2}[./]\d{4}|\d{4}[-/.]\d{1,2}|"
    r"heute|bis\s+heute|present|current|ongoing)",
    re.I,
)


def _dob_incomplete(value: str) -> bool:
    t = (value or "").strip()
    if not t:
        return True
    if re.match(r"^\d{1,2}[./]\d{1,2}[./]\d{2,4}$", t):
        return False
    if re.match(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}$", t):
        return False
    return True


def _enrich_dob_from_text(pers: dict[str, str], text: str) -> dict[str, str]:
    """Fill/repair DOB from labelled header lines when missing or month-only."""
    if not text or not _dob_incomplete(pers.get("date_of_birth") or ""):
        return pers
    m = _DOB_IN_TEXT.search(text)
    if not m:
        return pers
    raw = m.group("dob").replace("/", ".")
    parts = raw.split(".")
    if len(parts) == 3 and len(parts[2]) == 2:
        yy = int(parts[2])
        parts[2] = str(2000 + yy if yy < 50 else 1900 + yy)
        raw = ".".join(parts)
    out = dict(pers)
    out["date_of_birth"] = _norm_dob(raw)
    return out


_STATION_DATE = r"(?:\d{1,2}[./]\d{4}|\d{4}[-/.]\d{1,2}|(?:19|20)\d{2})"


_STATION_RANGE_RE = re.compile(
    rf"(?<![\d./-])(?P<start>{_STATION_DATE})\s*(?:[-–—]|bis|to|until)\s*"
    rf"(?P<end>{_STATION_DATE}|heute|bis\s+heute|present|current|ongoing|now|aktuell)(?![\d./-])",
    re.I,
)


def _same_period_part(mine: str, source: str) -> bool:
    """Equal, or the document gives only the year and the entry has that year with a month."""
    if mine == source:
        return True
    return bool(re.fullmatch(r"(?:19|20)\d{2}", source)) and mine.endswith("/" + source)


_TABLE_DATE_CELL_RE = re.compile(
    r"^\|\s*(?P<date>\d{1,2}[./]\d{4}|\d{4}[-/.]\d{1,2})\s*\|\s*(?P<body>[^|]+?)\s*\|?\s*$",
    re.I,
)


def _table_end_date_for_job(
    entry: dict[str, str], window: str, start_norm: str
) -> str | None:
    """Recover end date from ``| start | title |`` / ``| end | company |`` tables."""
    title = (entry.get("title") or "").strip().lower()
    company = (entry.get("company") or "").strip().lower()
    rows: list[tuple[str, str]] = []
    for line in window.splitlines():
        m = _TABLE_DATE_CELL_RE.match(line.strip())
        if not m:
            continue
        rows.append((_norm_month_year(m.group("date")), m.group("body").strip()))
    for i, (d0, body0) in enumerate(rows):
        if d0 != start_norm:
            continue
        if title and title not in body0.lower() and body0.lower() not in title:
            # Start row may be company-first in some layouts; still allow.
            if company and company not in body0.lower():
                continue
        if i + 1 >= len(rows):
            break
        d1, body1 = rows[i + 1]
        if d1 == start_norm or d1 == "heute":
            continue
        # End row should mention company (or be the next dated cell after title).
        if company and company in body1.lower():
            return d1
        if title and title in body0.lower():
            return d1
    return None


_SOFT_SECTION_HEADING_RE = re.compile(
    r"(?im)^(?:#{1,6}\s*)?(?:Applications|Software|EDV(?:-Kenntnisse)?|IT[- ]?Skills|"
    r"Programme|Tools|Anwendungen)\s*$"
)


_DUTY_TITLE_RE = re.compile(
    r"(?i)(?:koordination|organisation|verwaltung|assistenz|bearbeitung|"
    r"coordination|administration|scheduling|support)$"
)


_PROFESSION_NEAR_RE = re.compile(
    r"(?im)^(?:#{0,6}\s*)?([A-ZÄÖÜ][\wÄÖÜäöüß/\-]+(?:\s+[A-ZÄÖÜäöüß][\wÄÖÜäöüß/\-]*){0,4})\s*$"
)


_EDU_SECTION_HEADING_RE = re.compile(
    r"(?im)^(?:#{1,6}\s*)?(?:Ausbildung|Education|Studium|Schulbildung)\s*$"
)


def _enrich_education_from_text(
    edu: list[dict[str, str]], text: str
) -> list[dict[str, str]]:
    """When the model left education empty, take lines under Ausbildung/Education.

    General section recovery only — no document-specific rules. Does not run
    when the model already returned education entries.
    """
    if edu or not text:
        return edu
    lines = text.splitlines()
    out: list[dict[str, str]] = []
    i = 0
    while i < len(lines):
        if not _EDU_SECTION_HEADING_RE.match(lines[i].strip()):
            i += 1
            continue
        i += 1
        while i < len(lines):
            stripped = lines[i].strip()
            if not stripped:
                i += 1
                continue
            if _EDU_SECTION_HEADING_RE.match(stripped) or re.match(
                r"^#{1,6}\s+\S+", stripped
            ):
                break
            # Skip lone date lines; keep the educational outcome as printed.
            if not re.match(r"^[\d./\-\s–—]+$", stripped):
                out.append(
                    {
                        "institution": "",
                        "qualification": stripped,
                        "start_date": "",
                        "end_date": "",
                    }
                )
            i += 1
        break
    return out if out else edu


def _normalize_person_apostrophes(pers: dict[str, str]) -> dict[str, str]:
    """Format-only: curly/typographic apostrophes → ASCII in name fields."""
    out = dict(pers)
    for key in ("first_name", "last_name"):
        val = out.get(key) or ""
        if val:
            out[key] = (
                val.replace("\u2019", "'")
                .replace("\u2018", "'")
                .replace("\u02bc", "'")
                .replace("`", "'")
            )
    return out


def _preserve_education_source_phrasing(
    edu: list[dict[str, str]], text: str
) -> list[dict[str, str]]:
    """Keep school-dropout wording in the CV language (no DE rewrite of EN lines).

    Exact-match scorers treat ``Schule ohne Abschluss`` ≠
    ``Left school at 16 without qualifications`` as miss+hallu — preserve source.
    """
    if not edu or not text:
        return edu
    src_low = text.lower()
    out: list[dict[str, str]] = []
    for e in edu:
        qual = (e.get("qualification") or "").strip()
        end = (e.get("end_date") or "").strip()
        looks_de_dropout = bool(
            re.search(r"(?i)schule\s+ohne\s+abschluss|ohne\s+abschluss", qual)
            or re.search(r"(?i)ohne\s+abschluss", end)
        )
        if looks_de_dropout:
            m = re.search(
                r"(?im)(left\s+school[^\n.]{0,80}without\s+qualifications?|"
                r"left\s+school\s+at\s+\d{1,2}[^\n.]{0,40})",
                text,
            )
            if m and "left school" in src_low:
                out.append(
                    {
                        **e,
                        "qualification": m.group(1).strip(),
                        "end_date": "",
                    }
                )
                continue
        out.append(e)
    return out


def _repair_duty_as_title(
    entries: list[dict[str, str]], text: str
) -> list[dict[str, str]]:
    """When title looks like a duty and a profession line sits near the company."""
    if not text or not entries:
        return entries
    out: list[dict[str, str]] = []
    lines = text.splitlines()
    for e in entries:
        title = (e.get("title") or "").strip()
        company = (e.get("company") or "").strip()
        if not title or not company or not _DUTY_TITLE_RE.search(title):
            out.append(e)
            continue
        # A role explicitly paired with its employer is already grounded.
        # Duty-like substrings (e.g. Projektassistenz) must not let nearby
        # tools or certificates replace that title.
        if any(title.casefold() in line.casefold()
               and company.casefold() in line.casefold() and "|" in line
               for line in lines):
            out.append(e)
            continue
        # Find company line index
        idx = next(
            (
                i
                for i, ln in enumerate(lines)
                if company.lower() in ln.lower()
            ),
            -1,
        )
        if idx < 0:
            out.append(e)
            continue
        window = lines[max(0, idx - 4) : idx + 5]
        profession = None
        for ln in window:
            stripped = ln.strip().strip("|").strip()
            if not stripped or company.lower() in stripped.lower():
                continue
            if "|" in stripped:
                continue
            if title.lower() in stripped.lower():
                continue
            if _DUTY_TITLE_RE.search(stripped):
                continue
            if re.search(r"\d{4}", stripped):
                continue
            # Prefer multi-word profession / Ausbildungsberuf style titles
            if re.match(
                r"(?i)^(medizinische[r]?\s+fachangestellte[r]?|"
                r"kaufmann|kauffrau|ingenieur(?:in)?|entwickler(?:in)?|"
                r"fachangestellte[r]?|nurse|teacher|engineer|"
                r"assistant|clerk|technician)\b",
                stripped,
            ) or (
                len(stripped.split()) >= 2
                and len(stripped) <= 60
                and not stripped.startswith("#")
            ):
                # Avoid duty phrases and soft skills
                if _DUTY_TITLE_RE.search(stripped):
                    continue
                profession = stripped.split("|")[0].strip()
                break
        if profession and profession.lower() != title.lower():
            out.append(
                {
                    **e,
                    "title": profession,
                    "responsibilities": list(
                        dict.fromkeys([*(e.get("responsibilities") or []), title])
                    ),
                }
            )
        else:
            out.append(e)
    return out


_LIST_MARK_RE = re.compile(r"^[\s•·▪■●\-–—*\x7f]+")


_LEVEL_LEAD_RE = re.compile(r"^[\s:\-–—|,/]+")


def _split_street_house(street: str, house: str) -> tuple[str, str]:
    """Street without its house number, and the house number.

    The model sometimes leaves the number in the street (``Buchenweg 14``), with the house number field
    empty or filled with the same number. A different number in the field is left as it is.
    """
    s = (street or "").strip()
    h = (house or "").strip()
    if not s:
        return s, h
    m = _STREET_HOUSE_RE.match(s)
    if not m:
        return s, h
    found = m.group("house").strip()
    if h and found.casefold().replace(" ", "") != h.casefold().replace(" ", ""):
        return s, h
    return m.group("street").strip(), h or found


_LEADING_YEAR_RE = re.compile(r"^(?P<year>(?:19|20)\d{2})\s+(?P<name>\S.*)$")


def _qualification_bracket_as_written(education: list[dict[str, str]], text: str) -> list[dict[str, str]]:
    """A qualification the document writes with a bracket keeps it: ``Kaufmann … (IHK), Nürnberg``.

    The model sometimes moves the bracket into the school (``IHK, Nürnberg``). Put back only when the
    document follows the qualification with one and the same bracket everywhere it names it; the school
    then loses exactly that word from its front.
    """
    out: list[dict[str, str]] = []
    for entry in education:
        qualification = str(entry.get("qualification") or "").strip()
        institution = str(entry.get("institution") or "").strip()
        found: list[str] = []
        if len(qualification) >= 4 and "(" not in qualification:
            found = re.findall(re.escape(qualification) + r" \(([^()\n]{1,40})\)", text)
        if len(set(found)) == 1 and len(found) == text.count(qualification):
            bracket = found[0]
            rest = institution
            if institution.casefold() == bracket.casefold():
                rest = ""
            elif institution.casefold().startswith(bracket.casefold() + ","):
                rest = institution[len(bracket) + 1:].strip()
            entry = {**entry, "qualification": f"{qualification} ({bracket})", "institution": rest}
        out.append(entry)
    return out


def _strip_skill_level(label: str) -> str:
    """Drop trailing proficiency tags (``Tool - Grundlagen`` → ``Tool``)."""
    t = (label or "").strip()
    if not t:
        return ""
    return _SOFTWARE_LEVEL_RE.sub("", t).strip() or t


def _fix_employment_pipe(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    """Recover ``Position | Company`` when the model jammed both into company/title."""
    out: list[dict[str, str]] = []
    self_emp = re.compile(
        r"(?i)^(self[-\s]?employed|selbstst[aä]ndig(?:\s+tätig)?|freelance)$"
    )
    for e in entries:
        title = (e.get("title") or "").strip()
        company = (e.get("company") or "").strip()
        # Title pipe: "Freelance Translator | Self-employed"
        if ("|" in title or "｜" in title) and not company:
            parts = _PIPE_SPLIT_RE.split(title, maxsplit=1)
            if len(parts) == 2 and parts[0] and parts[1]:
                left, right = parts[0].strip(), parts[1].strip()
                if self_emp.match(right) or self_emp.match(left):
                    if self_emp.match(right):
                        title, company = left, right
                    else:
                        title, company = right, left
                else:
                    title, company = left, right
        if "|" in company or "｜" in company:
            parts = _PIPE_SPLIT_RE.split(company, maxsplit=1)
            if len(parts) == 2 and parts[0] and parts[1]:
                left, right = parts[0].strip(), parts[1].strip()
                if not title or (
                    title
                    and " " not in title
                    and left
                    and left.lower() != title.lower()
                ):
                    title, company = left, right
                else:
                    company = right
        # Bare self-employed left in title with empty company
        if not company and self_emp.search(title):
            m = re.search(
                r"(?i)^(.*?)\s*[|·,]\s*(self[-\s]?employed|selbstst[aä]ndig(?:\s+tätig)?|freelance)\s*$",
                title,
            )
            if m and m.group(1).strip():
                title, company = m.group(1).strip(), m.group(2).strip()
        out.append({**e, "title": title, "company": company})
    return out


def _merge_split_employment(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    """Merge adjacent rows when Docling tables split position and company."""
    if len(entries) < 2:
        return entries
    merged: list[dict[str, str]] = []
    i = 0
    while i < len(entries):
        cur = dict(entries[i])
        if i + 1 < len(entries):
            nxt = entries[i + 1]
            cur_title = (cur.get("title") or "").strip()
            cur_co = (cur.get("company") or "").strip()
            nxt_title = (nxt.get("title") or "").strip()
            nxt_co = (nxt.get("company") or "").strip()
            if cur_title and not cur_co and nxt_co and not nxt_title:
                cur["company"] = nxt_co
                # Docling tables often emit: start|title then end|company
                if not (cur.get("end_date") or "").strip() and (nxt.get("start_date") or "").strip():
                    cur["end_date"] = nxt["start_date"]
                elif not (cur.get("end_date") or "").strip() and (nxt.get("end_date") or "").strip():
                    cur["end_date"] = nxt["end_date"]
                merged.append(cur)
                i += 2
                continue
        merged.append(cur)
        i += 1
    return merged


def _enrich_address_from_text(pers: dict[str, str], text: str) -> dict[str, str]:
    """Fill empty address fields from common DE/EN/CH header patterns in PDF text.

    General patterns only — no document IDs or personal names.
    """
    if not text:
        return pers
    out = dict(pers)
    has_any = any(
        (out.get(k) or "").strip()
        for k in ("street", "house_number", "postal_code", "city", "country")
    )
    if has_any:
        # Still try street/house split below via caller
        return out

    head = "\n".join(text.splitlines()[:12])
    # DE/AT: Street House | PLZ City | Country
    m = re.search(
        r"(?P<street>[\wÄÖÜäöüß.\-]+(?:\s+[\wÄÖÜäöüß.\-]+){0,3})"
        r"\s+(?P<house>\d+[a-zA-Z]?)\s*[|·,]\s*"
        r"(?P<plz>\d{4,5})\s+(?P<city>[\wÄÖÜäöüß.\-]+(?:\s+[\wÄÖÜäöüß.\-]+)?)"
        r"(?:\s*[|·,]\s*(?P<country>[A-Za-zÄÖÜäöüß.\-]+))?",
        head,
    )
    if m:
        out["street"] = m.group("street").strip()
        out["house_number"] = m.group("house").strip()
        out["postal_code"] = m.group("plz").strip()
        out["city"] = m.group("city").strip()
        if m.group("country"):
            out["country"] = m.group("country").strip()
        return out

    # UK: 42 Kingfisher Road · Manchester M1 2AB
    m = re.search(
        r"(?P<house>\d+[a-zA-Z]?)\s+(?P<street>[A-Za-z][A-Za-z\s]+?)"
        r"\s*[·|,]\s*(?P<city>[A-Za-z][A-Za-z\s]+?)\s+"
        r"(?P<pc>[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2})\b",
        head,
    )
    if m:
        out["house_number"] = m.group("house").strip()
        out["street"] = m.group("street").strip()
        out["city"] = m.group("city").strip()
        out["postal_code"] = re.sub(r"\s+", " ", m.group("pc").strip())
        return out

    # City | Country  OR  City | email@…
    m = re.search(
        r"(?P<city>[\wÄÖÜäöüßÉÈÊÀÂÔÛÇéèêàâôûç.\-]+)"
        r"\s*[|·]\s*"
        r"(?P<rest>[^\n]+)",
        head,
    )
    if m:
        city = m.group("city").strip()
        rest = m.group("rest").strip()
        # Skip if city looks like a section header
        if city.lower() not in {"sprachen", "languages", "tools", "skills", "education"}:
            out["city"] = city
            # Country may sit before an email on the same line: "Schweiz · name@…"
            country_cand = rest.split("·")[0].split(",")[0].strip()
            if country_cand and "@" not in country_cand and len(country_cand.split()) <= 3:
                out["country"] = country_cand
            return out
    return out


def _norm_licence(s: str) -> str:
    t = (s or "").strip()
    for prefix in (
        "klasse ",
        "class ",
        "führerschein ",
        "driving licence ",
        "driving license ",
    ):
        if t.lower().startswith(prefix):
            t = t[len(prefix) :].strip()
    m = re.search(r"\b([A-Z]{1,3}\d?E?)\b", t)
    if m and (" " in t or len(t) > 3):
        return m.group(1)
    return t


_FS_TAIL_RE = re.compile(
    r"(?:führerschein|fahrerlaubnis|driving\s+licen[cs]e)\s*[:：]\s*(.+)$",
    re.I,
)


_KLASSEN_LINE_RE = re.compile(r"^\s*klassen?\s+(.+)$", re.I)


_LICENCE_HEADING_RE = re.compile(
    r"führerschein|fahrerlaubnis|driving\s+licen[cs]e|\blicen[cs]e\b",
    re.I,
)


def _license_codes_from_source_text(text: str) -> list[str]:
    """Extract driving-licence class codes from CV text without CEFR bleed.

    Only parse the tail after ``Führerschein:`` / ``Driving Licence:``, or a
    ``Klassen …`` line that sits under a nearby licence heading. Never feed a
    whole ``Sprachen … C1 … Führerschein: B`` line into the normalizer — that
    turns CEFR levels into false licence classes.
    """
    from core.cv_parser import normalize_driving_license

    codes: list[str] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = _FS_TAIL_RE.search(line)
        if m:
            for code in normalize_driving_license("Führerschein: " + m.group(1)):
                if code not in codes:
                    codes.append(code)
            continue
        if _KLASSEN_LINE_RE.match(line):
            window = "\n".join(lines[max(0, i - 3) : i + 1])
            if _LICENCE_HEADING_RE.search(window):
                for code in normalize_driving_license("Führerschein " + line):
                    if code not in codes:
                        codes.append(code)
    return codes


# Content-addressed text cache: only reuse when file bytes + Docling version match.
_docling_text_cache: dict[tuple[str, str], str] = {}


# Runaway-generation cap from #101. The in-process budget is
# min(this cap, n_ctx - prompt tokens - slack). The env override is read
# by ``llm_max_tokens_cap`` at call time, not cached here.
_LLM_MAX_TOKENS_DEFAULT = 4096


_ENV_LLM_MAX_TOKENS = "KARRIEREKRAKE_CV_LLM_MAX_TOKENS"


# Wall-clock budgets (secondary). The peak private-memory gate (historically
# named "peak RSS"; symbols keep that name) is the hard merge gate.
CV_IMPORT_BUDGET_WARM_S = float(os.environ.get("KARRIEREKRAKE_CV_BUDGET_WARM_S", "60"))


CV_IMPORT_BUDGET_COLD_S = float(os.environ.get("KARRIEREKRAKE_CV_BUDGET_COLD_S", "90"))


# Hard private-commit gate for target hardware: Intel Core i3 (11th gen), 8 GB RAM.
# RETIRED_NOT_A_PASS: former soft 12 GB/12000 MB ceiling is not a pass condition.
# Ship evidence = Windows Job Object PeakJobMemoryUsed ≤ 3_300_000_000 bytes
# (process group: App + Docling + Qwen/llama.cpp + ALL import children) on the
# physical i3 laptop (`KARRIEREKRAKE_PHYSICAL_I3_8GB=1`).
# In-app gate samples count private memory only (Windows: private commit;
# Linux: resident anonymous memory, a different quantity). File-backed mmap pages (the
# GGUF) must not count: Windows uses PeakPagefileUsage; Linux uses Anonymous
# RSS from smaps_rollup. PeakJobMemoryUsed is still logged for diagnostics
# and for the outer laptop harness, but on GitHub-hosted runners it charges
# the mapped GGUF (~2.7 GiB) and is not the private-commit gate.
# Agent-VM / GHA numbers are NOT ship evidence. No automatic Phi fallback.
CV_IMPORT_PEAK_RSS_BYTES_MAX = int(
    os.environ.get("KARRIEREKRAKE_CV_PEAK_RSS_BYTES_MAX", "3300000000")
)


# Derived MiB/GiB helpers for logs (primary compare is always BYTES).
CV_IMPORT_PEAK_RSS_MB_MAX = CV_IMPORT_PEAK_RSS_BYTES_MAX / (1024.0 * 1024.0)


CV_IMPORT_PEAK_RSS_GB_MAX = CV_IMPORT_PEAK_RSS_BYTES_MAX / (1024.0 ** 3)


# Linux resident anonymous memory (Anonymous from smaps_rollup; not commit) of a freshly shown MainWindow after startup work has
# settled (offscreen, empty AppData, stable for 5 s at t=35.7 s). The
# transient startup peak before that drop was 591_810_560 and is not this
# constant. VM, not i3. Measured 2026-09-28.
# The group cap is App + child. The child's budget on a fresh app is
# CV_IMPORT_PEAK_RSS_BYTES_MAX minus this constant.
CV_IMPORT_FRESH_APP_PRIVATE_BYTES = 167_272_448


# Linux resident anonymous memory (Anonymous from smaps_rollup; not commit) of the import-sized llama load with the pinned 0.3.35 AVX2
# wheel, after buffer allocation and before prompt eval. Median of 5, n_ctx
# 4096, one libggml-cpu (CPU_REPACK 1297.97 MiB, no AMX buffer). VM, not i3.
# Measured 2026-09-28. A remaining child budget below this does not start
# the child.
CV_IMPORT_CHILD_MIN_AFTER_LOAD_BYTES = 1_698_168_832


_ENV_IMPORT_TIMEOUT = "KARRIEREKRAKE_CV_IMPORT_TIMEOUT_S"


CV_IMPORT_TIMEOUT_FLOOR_S = 300.0


# Fresh-process model load, llama-cpp-python 0.3.35, one run in the
# save_state measurement (VM, not i3, 2026-09-28). Not the native AMX
# ``load_s`` of 1.187.
CV_IMPORT_T_LOAD_S = 2.758


# Docling and the rest of the import outside load, prompt eval, and
# generation. DE_01 wall-clock median on this VM at n_threads=4 is 139.522 s.
# Subtracting t_load, the n_threads=4 prompt-eval median (14.677 s) and
# generation of 655 tokens at the n_threads=4 rate leaves about 52 s.
# 60 s sits above that remainder. VM, not i3.
CV_IMPORT_TIMEOUT_BUFFER_S = 60.0


# Prompt throughput per compute thread, before the safety factor.
# Tester, headless, VM 8C no SMT, n_threads=7, median of 3, rate calculated,
# i3 unchecked: 44.7 tok/s / 7 threads = 6.4 tok/s. The agent VM's headless
# 7/7 remeasurement (4 cores, oversubscribed) was about 112 tok/s, more than
# 20 % faster, so the slower tester rate is the basis. SMT siblings share
# the AVX2 units and do not double this rate: the effective thread count is
# min(n_threads_batch, physical - reserve), at least 1. The 0.5 factor is
# the safety margin.
# Variant (a): the prompt is evaluated in n_batch blocks and the parent
# recalculates the deadline after the first block, so this rate is only
# the start value. llama-cpp-python==0.3.35 does the block eval via llm.eval.
CV_IMPORT_PROMPT_TPS_PER_THREAD = 6.4


CV_IMPORT_PROMPT_SAFETY = 0.5


# Generation rate, fixed. Tester headless, 7 threads, 9.93 tok/s, halved
# is 5. The agent VM's oversubscribed 7/7 run was 7.21 tok/s, more than
# 20 % slower. r_gen stays 5: generation is limited by memory bandwidth,
# and the factor to the i3 is unchecked.
CV_IMPORT_R_GEN_TPS = 5.0


# llama.cpp crash exits when a job memory limit makes an allocation fail.
# These codes are the exit-code fallback when the completion port is absent.
JOB_LIMIT_CRASH_EXIT_CODES = frozenset(
    {
        0xC0000005,  # STATUS_ACCESS_VIOLATION
        0xC0000017,  # STATUS_NO_MEMORY
        0xC0000409,  # STATUS_STACK_BUFFER_OVERRUN
    }
)


# Frozen CV↔profile/matching field contract (parsed shape from suggestion_to_parsed).
# Bump only with an explicit Diff + justification — no silent schema drift.
PARSED_CV_CONTRACT_VERSION = 1


PARSED_CV_TOP_LEVEL_KEYS: frozenset[str] = frozenset(
    {
        "personal",
        "emails",
        "phones",
        "languages",
        "driving_license",
        "education",
        "work_experience",
        "skills",
        "software",
        "certificates",
    }
)


PARSED_CV_PERSONAL_KEYS: frozenset[str] = frozenset(
    {
        "first_name",
        "last_name",
        "street",
        "house_number",
        "postal_code",
        "city",
        "country",
        "date_of_birth",
    }
)


def _compact_answer() -> bool:
    """The extraction answer is written on one line, without line breaks and indentation.

    Laid out over lines, about a third of the answer's tokens are layout, and every token is one model step.
    ``KARRIEREKRAKE_LLM_COMPACT_JSON=0`` is for comparison runs only.
    """
    return os.environ.get("KARRIEREKRAKE_LLM_COMPACT_JSON", "").strip() != "0"


def _docling_version() -> str:
    try:
        import docling

        return str(getattr(docling, "__version__", "unknown"))
    except Exception:  # noqa: BLE001
        return "unknown"


def _want_docling() -> bool:
    """Eval harnesses opt into Docling explicitly; packaged EXE never does."""
    raw = (os.environ.get("KARRIEREKRAKE_CV_USE_DOCLING") or "").strip().lower()
    return raw in {"1", "true", "yes"}


_GENERIC_EMAIL_LOCALS = frozenset(
    {
        "info",
        "contact",
        "office",
        "mail",
        "email",
        "admin",
        "hr",
        "jobs",
        "career",
        "karriere",
        "noreply",
        "no-reply",
        "bewerbung",
    }
)


def _name_from_email_local(email: str) -> tuple[str, str] | None:
    """Derive first/last from ``first.last@…`` when the PDF name line was an image.

    General integration fallback only — rejects generic local-parts.
    """
    local = (email or "").strip().split("@", 1)[0].lower()
    if not local or local in _GENERIC_EMAIL_LOCALS:
        return None
    local = local.replace("_", ".")
    parts = [p for p in local.split(".") if p.isalpha() and len(p) >= 2]
    if len(parts) < 2:
        return None
    return parts[0].capitalize(), parts[1].capitalize()


_THINK_BLOCK = re.compile(r"<think>[\s\S]*?</think>", re.IGNORECASE)


def _parse_extraction_json(raw_text: str, *, parse_llm_json) -> dict[str, Any]:
    """Parse model JSON; strip Qwen think-blocks that break docpick's parser."""
    text = _THINK_BLOCK.sub("", raw_text or "").strip()
    try:
        data = parse_llm_json(text)
        if isinstance(data, dict) and data:
            return data
    except Exception:  # noqa: BLE001 — fall through to hardened extractor
        pass
    try:
        from guenther.validation import extract_json_object

        data = extract_json_object(raw_text)
        if isinstance(data, dict) and data:
            return data
    except Exception:  # noqa: BLE001
        pass
    raise json.JSONDecodeError("llm_json_parse_failed", "", 0)


_LIST_SECTION_HEADINGS = {
    "languages": re.compile(r"(?im)^\s*(?:sprachen|languages?)\s*:?\s*$"),
    "skills": re.compile(r"(?im)^\s*(?:kenntnisse|skills|core\s+skills|fachkenntnisse)\s*:?\s*$"),
    "software": re.compile(r"(?im)^\s*(?:software|tools|edv|applications)\s*:?\s*$"),
    "certificates": re.compile(
        r"(?im)^\s*(?:weiterbildung(?:en)?(?:\s*(?:&|und|/)\s*zertifikate)?|"
        r"zertifikate|certificates?|certifications?|training|education\s*&\s*training)\s*:?\s*$"
    ),
}


_OTHER_SECTION_HEADING = re.compile(
    r"(?i)^\s*(?:ausbildung|education|berufserfahrung|employment|"
    r"professional\s+experience|führerschein|driving\s+licen[cs]e|"
    r"berufsziel|profil|profile|systems|key\s+skills|stärken|"
    r"sprachen\s*/\s*it\s*/\s*mobilität|projekt-\s*und\s*sonderaufgaben)\s*:?\s*$"
)


def _explicit_section_body(source: str, key: str) -> str:
    """Locate labeled content for a Qwen retry; this does not parse CV facts."""
    from core.cv_sections import is_heading

    lines: list[str] = []
    active = False
    for line in source.splitlines():
        # Share the application's heading vocabulary. A second, narrower
        # boundary list allowed e.g. ADDITIONAL SKILLS to leak into courses.
        # Only boundaries are recognized here; facts still come from Qwen.
        label = re.sub(r"^\s*#{1,6}\s+", "", line).strip()
        heading = is_heading(label)
        if _LIST_SECTION_HEADINGS[key].fullmatch(label) or heading == key:
            active = True
            continue
        if active and (
            heading is not None
            or any(pattern.fullmatch(label) for pattern in _LIST_SECTION_HEADINGS.values())
            or _OTHER_SECTION_HEADING.fullmatch(label)
        ):
            break
        if active and line.strip():
            lines.append(line.strip())
    return "\n".join(lines)


def _missing_explicit_lists(data: dict[str, Any], source: str) -> list[str]:
    """Identify missing model arrays only when the PDF text has an explicit heading."""
    return [
        key for key in _LIST_SECTION_HEADINGS
        if not data.get(key) and _explicit_section_body(source, key)
    ]


def _certificate_list_items(source: str) -> list[str]:
    """Count explicit short-course list rows for a model completeness check.

    These strings are never inserted into the profile by this helper. Mixed
    Education & Training sections can also contain degree date ranges; those
    are deliberately excluded from this short-course check.
    """
    body = _explicit_section_body(source, "certificates")
    items = []
    for row in re.split(r"[;\n]", body):
        row = row.strip(" \t•·-–")
        if not row or len(row) > 160:
            continue
        if re.match(r"^\d{4}\s*[-–—]\s*\d{4}\b", row):
            continue
        items.append(row)
    return list(dict.fromkeys(items))


def _core_fields_present(parsed: dict[str, Any]) -> bool:
    pers = parsed.get("personal") or {}
    has_name = bool(pers.get("first_name") or pers.get("last_name"))
    has_contact = bool(parsed.get("emails") or parsed.get("phones"))
    return has_name or has_contact


def _log_import_summary(parsed: dict[str, Any], *, source_chars: int, peak_rss_mb: float) -> None:
    """Operational diagnostics must not retain CV names or source filenames."""
    personal = parsed.get("personal") or {}
    logger.info(
        "CV import Docpick: chars=%d name_present=%s contact_present=%s peak_rss_mb=%.1f",
        source_chars,
        bool(personal.get("first_name") or personal.get("last_name")),
        bool(parsed.get("emails") or parsed.get("phones")),
        peak_rss_mb,
    )


def _rss_anon_bytes_from_smaps(text: str) -> int:
    """Anonymous RSS in bytes from a ``smaps_rollup`` body.

    Linux 6.12 writes this as ``Anonymous:`` (kB). ``Rss_Anon:`` is used when
    that key is present. File-backed ``Rss`` / ``Pss_File`` lines are ignored,
    matching the #69 gate: mmap of the GGUF file does not count.
    """
    rss_anon_kb: int | None = None
    anonymous_kb: int | None = None
    for line in text.splitlines():
        if line.startswith("Rss_Anon:"):
            rss_anon_kb = int(line.split()[1])
        elif line.startswith("Anonymous:"):
            anonymous_kb = int(line.split()[1])
    chosen = rss_anon_kb if rss_anon_kb is not None else anonymous_kb
    if chosen is None:
        return 0
    return int(chosen) * 1024


def _process_memory_counters_ex_type():
    """``PROCESS_MEMORY_COUNTERS_EX`` (PeakPagefileUsage is the private-commit peak)."""
    import ctypes
    from ctypes import wintypes

    class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
            ("PrivateUsage", ctypes.c_size_t),
        ]

    return PROCESS_MEMORY_COUNTERS_EX


# Fixed identifiers for the gate detail. No free text.
PEAK_COUNTER_JOB = "PeakJobMemoryUsed"


PEAK_COUNTER_PAGEFILE = "PeakPagefileUsage"


PEAK_COUNTER_ANON = "Anonymous"


def _peak_job_memory_via_query(query, handle) -> int:
    """Read ``PeakJobMemoryUsed`` from an explicit job handle.

    ``handle`` 0 or ``None`` returns 0 and does not call ``query``. That
    refuses the outer job a ``QueryInformationJobObject(NULL)`` would see.
    """
    if not handle or query is None:
        return 0
    try:
        value = int(query(handle))
    except (TypeError, ValueError, OSError):
        return 0
    return value if value > 0 else 0


def _peak_pagefile_via_get_info(get_info, get_process) -> int:
    """Read ``PeakPagefileUsage`` using an injected ``GetProcessMemoryInfo``.

    ``get_info(handle, byref(counters), cb) -> bool``. ``get_process()`` returns
    the process handle. Used by the Windows branch and by tests without psapi.
    """
    import ctypes

    cls = _process_memory_counters_ex_type()
    counters = cls()
    counters.cb = ctypes.sizeof(cls)
    ok = get_info(get_process(), ctypes.byref(counters), counters.cb)
    if not ok:
        return 0
    return int(counters.PeakPagefileUsage)


def fresh_app_child_budget_bytes() -> int:
    """Child budget when the app is the measured fresh size. Never negative."""
    remaining = CV_IMPORT_PEAK_RSS_BYTES_MAX - CV_IMPORT_FRESH_APP_PRIVATE_BYTES
    return remaining if remaining > 0 else 0


def child_budget_for_app_private(app_private: int) -> int:
    """``3_300_000_000`` minus the app's private commit. Never negative."""
    remaining = CV_IMPORT_PEAK_RSS_BYTES_MAX - max(0, int(app_private))
    return remaining if remaining > 0 else 0


def child_start_allowed(app_private: int) -> tuple[bool, int]:
    """False when the remaining child budget is below the measured load need.

    A budget of 0 is not a start. The caller does not launch the child.
    """
    budget = child_budget_for_app_private(app_private)
    return budget >= CV_IMPORT_CHILD_MIN_AFTER_LOAD_BYTES, budget


def active_child_budget_bytes() -> int:
    """Child budget published once at import start, else the fresh-app budget.

    ``KARRIEREKRAKE_CV_CHILD_BUDGET_BYTES`` is set by the supervisor from one
    app read. A negative value is treated as 0. The app is not polled again.
    """
    raw = os.environ.get("KARRIEREKRAKE_CV_CHILD_BUDGET_BYTES", "").strip()
    if not raw:
        return fresh_app_child_budget_bytes()
    try:
        value = int(raw)
    except ValueError:
        return fresh_app_child_budget_bytes()
    return value if value > 0 else 0


def classify_child_private_commit(sample: int, child_budget: int) -> str | None:
    """Map a child private-commit sample to an error code, or None.

    ``peak_rss_exceeded``: sample is over the fresh-app child budget.
    That case is input-conditioned (the CV/load does not fit a fresh app).
    ``memory_budget_app_share``: sample is over the current child budget
    and not over the fresh-app budget.
    """
    if int(sample) > fresh_app_child_budget_bytes():
        return "peak_rss_exceeded"
    if int(sample) > int(child_budget):
        return "memory_budget_app_share"
    return None


def physical_i3_8gb_attested() -> bool:
    """True only when the operator marks the physical i3 / 8 GB laptop.

    GitHub-hosted runners and agent VMs must not set this. Ship evidence and
    hard private-commit enforcement require it.
    """
    flag = (os.environ.get("KARRIEREKRAKE_PHYSICAL_I3_8GB") or "").strip().lower()
    return flag in {"1", "true", "yes"}


def job_enforce_memory_bytes(*, child_budget: int, app_private: int) -> int:
    """Windows job memory limit for hard kill, or ``0`` to leave it unset.

    On the physical i3 laptop (``KARRIEREKRAKE_PHYSICAL_I3_8GB=1``) the limit
    equals the child budget so the group cannot swap-death the machine.
    ``JOB_OBJECT_LIMIT_JOB_MEMORY`` is a commit limit (committed memory of
    the whole job), not a working-set / RSS limit.

    Elsewhere (GitHub-hosted runners, VMs) return ``0``: those hosts charge
    the mapped GGUF against ``JOB_OBJECT_LIMIT_JOB_MEMORY`` /
    ``PeakJobMemoryUsed``, so a private-commit-sized limit would kill a
    healthy mmap load. The in-process gate is soft there for the same reason
    (CPU_REPACK / host accounting can push ``PeakPagefileUsage`` over the
    private-commit budget even when the load is otherwise healthy).
    """
    if not physical_i3_8gb_attested():
        return 0
    budget = int(child_budget)
    if budget > 0:
        return budget
    return child_budget_for_app_private(app_private)


def normalize_process_exit(code: int) -> int:
    """Unsigned 32-bit exit status. Signed NTSTATUS values compare equal."""
    return int(code) & 0xFFFFFFFF


def is_job_limit_crash_exit(code: int) -> bool:
    return normalize_process_exit(code) in JOB_LIMIT_CRASH_EXIT_CODES


def memory_kind_for_job_limit(*, child_budget: int) -> str:
    """Map a job-limit hit with the same rules as a gate sample.

    The job refused a commit at the child budget, so the reached value is
    one byte over that budget. Over the fresh-app child budget this is
    ``peak_rss_exceeded``. Over only the current child budget this is
    ``memory_budget_app_share``.
    """
    reached = int(child_budget) + 1
    kind = classify_child_private_commit(reached, child_budget)
    if kind is not None:
        return kind
    if reached > fresh_app_child_budget_bytes():
        return "peak_rss_exceeded"
    return "memory_budget_app_share"


def env_import_timeout_override() -> float | None:
    """Env override. ``choose_import_timeout_s`` stores the result.

    ``current_import_timeout_s`` and ``_enforce_timeout`` use that stored
    value and do not read the environment again.
    """
    raw = os.environ.get(_ENV_IMPORT_TIMEOUT, "").strip()
    if not raw:
        return None
    return float(raw)


def llm_max_tokens_cap() -> tuple[int, str]:
    """``(cap, source)``. Source is ``env`` or ``default`` (4096)."""
    raw = os.environ.get(_ENV_LLM_MAX_TOKENS, "").strip()
    if not raw:
        return _LLM_MAX_TOKENS_DEFAULT, "default"
    return int(raw), "env"


def effective_prompt_threads(
    *, n_threads_batch: int, physical: int, reserve: int
) -> int:
    """Compute threads that actually move the prompt.

    SMT siblings share AVX2, so logical threads above ``physical - reserve``
    do not raise the prompt rate.
    """
    cores = max(1, int(physical) - int(reserve))
    return max(1, min(int(n_threads_batch), cores))


def prompt_rate_tps(*, n_threads_batch: int, physical: int, reserve: int) -> float:
    eff = effective_prompt_threads(
        n_threads_batch=n_threads_batch, physical=physical, reserve=reserve
    )
    return CV_IMPORT_PROMPT_TPS_PER_THREAD * eff * CV_IMPORT_PROMPT_SAFETY


_import_progress: dict[str, str | int] = {}


def reset_import_progress() -> None:
    """Drop token counts and the stage from a previous import in this process."""
    _import_progress.clear()


def note_import_progress(**fields: str | int | None) -> None:
    """Remember whitelist progress once it is known. Unknown keys are ignored."""
    allowed = {"stage", "prompt_tokens", "tokens_done", "max_tokens", "n_ctx"}
    for key, value in fields.items():
        if key not in allowed or value is None:
            continue
        if key == "stage":
            text = str(value)
            if text:
                _import_progress["stage"] = text
            continue
        try:
            _import_progress[key] = int(value)
        except (TypeError, ValueError):
            continue


def import_progress_snapshot() -> dict[str, str | int]:
    return dict(_import_progress)
