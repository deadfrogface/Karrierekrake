"""Ausgelagert aus cv_docpick_import.py (Dateigröße); cv_docpick_import importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import re
from typing import Any
from pydantic import BaseModel, Field
from core.cv_docpick_models import AddressModel, EducationEntry, EmploymentEntry, LanguageEntry, NameModel, _LEADING_YEAR_RE, _LEVEL_LEAD_RE, _LIST_MARK_RE, _PRESENT_END_RE, _compact_answer, _enrich_address_from_text, _enrich_dob_from_text, _enrich_education_from_text, _explicit_section_body, _fix_employment_pipe, _license_codes_from_source_text, _merge_split_employment, _name_from_email_local, _norm_dob, _norm_licence, _norm_month_year, _normalize_person_apostrophes, _preserve_education_source_phrasing, _qualification_bracket_as_written, _repair_duty_as_title, _split_street_house, _strip_skill_level
from core.cv_docpick_repairs import _enrich_software_from_text, _norm_period_end, _repair_dates_from_company_line, _repair_invented_heute


class KarrierekrakeCVSchema(BaseModel):
    """Full CV-import schema (integration contract).

    Field order and descriptions are part of the Docpick prompt
    (``model_json_schema``). Skills/software/certificates are listed
    before bulky employment/education so the model fills them before
    generation can stop early. Descriptions map common DE/EN section
    headings onto the schema without document-specific rules.
    Education stays after employment; empty education is recovered from
    section headings in postprocess (see ``_enrich_education_from_text``).
    """

    name: NameModel | None = None
    email: str | None = None
    phone: str | None = None
    date_of_birth: str | None = None
    address: AddressModel | None = None
    languages: list[LanguageEntry] = Field(default_factory=list)
    licenses: list[str] = Field(
        default_factory=list,
        description="Driving licence classes only (e.g. B, BE, C1), not CEFR language levels.",
    )
    skills: list[str] = Field(
        default_factory=list,
        description=(
            "Competencies from sections named Skills, Key Skills, Kenntnisse, "
            "or similar. Do not put software tool names here."
        ),
    )
    software: list[str] = Field(
        default_factory=list,
        description=(
            "Software, systems, and tools from sections named Software, Systems, "
            "Tools, IT-Kenntnisse, or similar (e.g. Microsoft 365, SAP, Excel)."
        ),
    )
    certificates: list[str] = Field(
        default_factory=list,
        description=(
            "Certificate and short-course titles from sections named Certificates, "
            "Certifications, Training, Weiterbildung(en), Weiterbildungen. "
            "Extract each course or certificate name as a string (year optional). "
            "Do not put Ausbildung, degrees, BTEC, HNC/HND, GCSEs, or school "
            "qualifications here — those belong in education. "
            "Do not leave this array empty when certificate items appear in the text."
        ),
    )
    employment: list[EmploymentEntry] = Field(default_factory=list)
    # Keep education after employment so multi-job lists are not truncated
    # when generation stops early (Round8 regression). Empty education is
    # recovered via _enrich_education_from_text from section headings.
    education: list[EducationEntry] = Field(
        default_factory=list,
        description=(
            "Formal education outcomes from sections named Ausbildung, Education, "
            "Studium, or Schulbildung: school leaving certificates, university "
            "degrees, Ausbildung / dual apprenticeship, BTEC, HNC/HND, GCSEs, "
            "A-levels, diplomas. Do not leave this array empty when such a "
            "section exists. Short certificates and Weiterbildungen belong in "
            "certificates, not here."
        ),
    )


def _software_as_listed(software: list[str], text: str) -> list[str]:
    """A tool the document lists with its parts keeps them: ``MS Office`` → ``MS Office (Word, Excel, Outlook)``.

    Only when one line of the document is exactly the tool followed by a bracket; the bracket is the
    document's own wording, nothing is added to it.
    """
    lines = [_LIST_MARK_RE.sub("", line).strip() for line in text.splitlines()]
    out: list[str] = []
    for item in software:
        name = item.strip()
        full = [line for line in lines
                if line.casefold().startswith(name.casefold() + " (") and line.endswith(")") and line.count("(") == 1]
        choice = full[0] if name and "(" not in name and len(set(full)) == 1 and len(full[0]) <= 120 else item
        if choice not in out:
            out.append(choice)
    return out


def _native_level_as_written(languages: list[dict[str, str]], text: str) -> list[dict[str, str]]:
    """A language the document calls a native language keeps that: ``Deutsch - Muttersprache (C2)``.

    The model sometimes keeps only the CEFR code, and C2 alone is not native. Corrected only where exactly
    one line of the document starts with the language and what follows it reads as native; the level is then
    the document's own wording. Nothing is made native that the document does not call native: a line that
    goes on to another language (``German C1 | English C2 | Arabic Native``) says nothing about the first,
    so only what stands before the first ``,``, ``;``, ``|`` or ``/`` counts.
    """
    from core.cover_guard import _entry_level_class, _split_language_field

    lines = [_LIST_MARK_RE.sub("", line).strip() for line in text.splitlines()]
    names = [_split_language_field(entry.get("language") or "")[0].casefold() for entry in languages]
    out: list[dict[str, str]] = []
    for entry in languages:
        name, note = _split_language_field(entry.get("language") or "")
        level = entry.get("level") or ""
        written = set()
        for line in lines:
            rest = line[len(name):]
            if name and line.casefold().startswith(name.casefold()) and _LEVEL_LEAD_RE.match(rest):
                written.add(re.split(r"[,;|/]", _LEVEL_LEAD_RE.sub("", rest), maxsplit=1)[0].strip())
        if len(written) == 1 and _entry_level_class(level, note) != "native":
            as_written = written.pop()
            others = [other for other in names if other and other != name.casefold()]
            alone = not any(other in as_written.casefold() for other in others)
            if alone and len(as_written) <= 60 and _entry_level_class(as_written, "") == "native":
                entry = {**entry, "level": as_written}
        out.append(entry)
    return out


def _reroute_certs_software_skills(
    certs: list[dict[str, Any]],
    software: list[str],
    skills: list[str],
    *,
    source_text: str = "",
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Move misplaced tool names / soft skills out of certificates."""
    from core.cv_parser import _known_software_token_match, _looks_like_soft_skill

    kept: list[dict[str, Any]] = []
    soft = list(software)
    sk = list(skills)
    soft_l = {s.lower() for s in soft}
    sk_l = {s.lower() for s in sk}
    cert_blob = " ".join(_explicit_section_body(source_text, "certificates").casefold().split())
    for c in certs:
        name = str(c.get("name") or "").strip()
        if not name:
            continue
        low = name.lower()
        # A course explicitly listed under Weiterbildungen remains a course,
        # even when its title contains a software product or a soft skill.
        if cert_blob and " ".join(name.casefold().split()) in cert_blob:
            kept.append(c)
            continue
        if _known_software_token_match(low) or re.search(
            r"(?i)\b(tia\s*portal|minitab|qlik|excel|sap|jira|figma|docker)\b",
            name,
        ):
            if low not in soft_l:
                soft.append(name)
                soft_l.add(low)
            continue
        if _looks_like_soft_skill(name) or re.search(
            r"(?i)\b(communication|aids|session\s+notes|family\s+communication)\b",
            name,
        ):
            # Competency phrases are skills, not certificates.
            if low not in sk_l and not re.search(
                r"(?i)\b(certificate|zertifikat|diploma|course|kurs|bls|"
                r"life\s+support|erste\s+hilfe)\b",
                name,
            ):
                sk.append(name)
                sk_l.add(low)
                continue
        kept.append(c)
    return kept, soft, sk


def _drop_skills_that_are_software(skills: list[str], software: list[str]) -> list[str]:
    """The model often repeats the software list as skills; a tool belongs in one list only.

    Dropped: a skill that is a software entry, that names one in brackets ("Abrechnungssystem (ZA Office)"),
    or that contains a longer software name.
    """
    def key(value: str) -> str:
        return re.sub(r"[^a-z0-9äöüß]+", "", value.casefold())

    soft = {key(s) for s in software if key(s)}
    kept: list[str] = []
    for skill in skills:
        whole = key(skill)
        bracket = re.search(r"\(([^()]+)\)\s*$", skill)
        if whole in soft or (bracket and key(bracket.group(1)) in soft):
            continue
        if any(len(name) >= 6 and name in whole for name in soft):
            continue
        kept.append(skill)
    return kept


def _certificate_with_year(name: str) -> dict[str, str]:
    """A certificate entry; the year a CV line starts with (``2024 Lean Basics``) is its year, not its name."""
    text = (name or "").strip()
    found = _LEADING_YEAR_RE.match(text)
    if found:
        return {"name": found.group("name").strip(), "issuer": "", "year": found.group("year")}
    return {"name": text, "issuer": "", "year": ""}


def _without_certificates_listed_as_education(
    education: list[dict[str, str]], certificates: list[dict[str, Any]]
) -> list[dict[str, str]]:
    """Drop education entries that are a certificate of the same list again.

    Under a heading like "Education & Training" the model sometimes lists a course both as a certificate and
    as an education entry. Dropped only when the entry names no school and its qualification is exactly a
    certificate's name.
    """
    names = {str(cert.get("name") or "").strip().casefold() for cert in certificates if isinstance(cert, dict)}
    names.discard("")
    kept = []
    for entry in education:
        qualification = str(entry.get("qualification") or "").strip()
        bare = _certificate_with_year(qualification)["name"].casefold()
        if not str(entry.get("institution") or "").strip() and bare and bare in names:
            continue
        kept.append(entry)
    return kept


def _answer_skeleton(compact: bool = False) -> str:
    """Shape of an extraction answer; speeds up the fixed JSON scaffolding, never changes the answer."""
    try:
        from core.llm_lookahead import answer_skeleton

        return answer_skeleton(KarrierekrakeCVSchema, compact=compact)
    except Exception:  # noqa: BLE001 — without it the answer is the same, only slower
        return ""


def _answer_start() -> str:
    """What every extraction answer begins with, in the compact layout; empty when that layout is off."""
    if not _compact_answer():
        return ""
    try:
        from core.llm_lookahead import answer_start

        return answer_start(_answer_skeleton(compact=True))
    except Exception:  # noqa: BLE001 — without it the answer is laid out over lines, as before
        return ""


def suggestion_to_parsed(data: dict[str, Any], *, source_text: str = "") -> dict[str, Any]:
    name = data.get("name") if isinstance(data.get("name"), dict) else {}
    addr = data.get("address") if isinstance(data.get("address"), dict) else {}
    langs = []
    for item in data.get("languages") or []:
        if isinstance(item, dict):
            langs.append(
                {
                    "language": str(
                        item.get("language") or item.get("name") or ""
                    ),
                    "level": str(
                        item.get("level") or item.get("proficiency") or ""
                    ),
                }
            )
    if source_text:
        langs = _native_level_as_written(langs, source_text)
    work = []
    for e in data.get("employment") or []:
        if not isinstance(e, dict):
            continue
        work.append(
            {
                "title": str(e.get("position") or e.get("title") or ""),
                "company": str(e.get("company") or ""),
                "start_date": _norm_month_year(str(e.get("start_date") or "")),
                "end_date": _norm_period_end(str(e.get("end_date") or "")),
                "responsibilities": [],
            }
        )
    work = _fix_employment_pipe(work)
    work = _merge_split_employment(work)
    # Narrow same-block repair: only when start_date matches a dated range in
    # the job block (avoids Round5 neighbour-job over-correction).
    if source_text:
        work = _repair_dates_from_company_line(work, source_text)
        work = _repair_invented_heute(work, source_text)
        work = _repair_duty_as_title(work, source_text)
        from core.cv_employment_evidence import station_source_duties

        for entry in work:
            if not entry.get("responsibilities"):
                entry["responsibilities"] = station_source_duties(
                    entry["title"], entry["company"], source_text,
                    other_stations=[(other["title"], other["company"])
                                    for other in work if other is not entry],
                )
    edu = []
    for e in data.get("education") or []:
        if not isinstance(e, dict):
            continue
        end_raw = str(e.get("end_date") or "").strip()
        qual = str(e.get("qualification") or "")
        end_norm = end_raw
        if end_raw and re.search(r"ohne\s+abschluss", end_raw, re.I):
            end_norm = "ohne Abschluss"
        elif re.search(r"ohne\s+abschluss|abgebrochen|dropout", qual, re.I) and (
            not end_raw or _PRESENT_END_RE.match(end_raw) or "heute" in end_raw.lower()
        ):
            # LLM sometimes invents heute for incomplete education.
            end_norm = "ohne Abschluss"
        elif end_raw and (
            _PRESENT_END_RE.match(end_raw) or "heute" in end_raw.lower()
        ):
            end_norm = "heute"
        elif end_raw:
            end_norm = _norm_month_year(end_raw)
        else:
            end_norm = ""
        edu.append(
            {
                "institution": str(e.get("institution") or ""),
                "qualification": qual,
                "start_date": _norm_month_year(str(e.get("start_date") or "")),
                "end_date": end_norm,
            }
        )
    if source_text:
        edu = _enrich_education_from_text(edu, source_text)
        edu = _preserve_education_source_phrasing(edu, source_text)
    # Licences: reuse DET helper only for class-code normalization (no DET import path).
    from core.cv_parser import normalize_driving_license

    lic_codes = normalize_driving_license(
        [_norm_licence(str(x)) for x in (data.get("licenses") or [])]
    )
    certs = []
    for c in data.get("certificates") or []:
        if isinstance(c, dict):
            cname = str(c.get("name") or "")
        else:
            cname = str(c)
        # Driving-licence lines misplaced into certificates → licences.
        if re.search(r"führerschein|driving\s+licen[cs]e", cname, re.I):
            for code in normalize_driving_license(cname):
                if code not in lic_codes:
                    lic_codes.append(code)
            continue
        if isinstance(c, dict):
            certs.append(c)
        else:
            certs.append(_certificate_with_year(cname))
    edu = _without_certificates_listed_as_education(edu, certs)
    if source_text:
        edu = _qualification_bracket_as_written(edu, source_text)
    if source_text:
        for code in _license_codes_from_source_text(source_text):
            if code not in lic_codes:
                lic_codes.append(code)
    first = str(name.get("first_name") or "")
    last = str(name.get("last_name") or "")
    email = str(data["email"]) if data.get("email") else ""
    # When Docling replaces the name heading with an image, the LLM often
    # leaves name empty while the email local-part still carries first.last.
    if (not first.strip() or not last.strip()) and email:
        derived = _name_from_email_local(email)
        if derived:
            if not first.strip():
                first = derived[0]
            if not last.strip():
                last = derived[1]
    street = str(addr.get("street") or "")
    house = str(addr.get("house_number") or "")
    street, house = _split_street_house(street, house)
    personal = {
        "first_name": first,
        "last_name": last,
        "street": street,
        "house_number": house,
        "postal_code": str(addr.get("postal_code") or ""),
        "city": str(addr.get("city") or ""),
        "country": str(addr.get("country") or ""),
        "date_of_birth": _norm_dob(str(data.get("date_of_birth") or "")),
    }
    if source_text:
        personal = _enrich_address_from_text(personal, source_text)
        personal["street"], personal["house_number"] = _split_street_house(
            personal.get("street") or "", personal.get("house_number") or ""
        )
        personal = _enrich_dob_from_text(personal, source_text)
    personal = _normalize_person_apostrophes(personal)
    def _skill_text(item: Any) -> str:
        if isinstance(item, dict):
            return str(item.get("value") or item.get("name") or item.get("skill") or "")
        return str(item or "")

    skills = [
        s for s in (_strip_skill_level(_skill_text(x)) for x in (data.get("skills") or [])) if s
    ]
    software = [
        s
        for s in (_strip_skill_level(_skill_text(x)) for x in (data.get("software") or []))
        if s
    ]
    certs, software, skills = _reroute_certs_software_skills(
        certs, software, skills, source_text=source_text
    )
    if source_text:
        software = _enrich_software_from_text(software, source_text)
        software = _software_as_listed(software, source_text)
    skills = _drop_skills_that_are_software(skills, software)
    return {
        "personal": personal,
        "emails": [email] if email else [],
        "phones": [str(data["phone"])] if data.get("phone") else [],
        "languages": langs,
        "driving_license": list(lic_codes),
        "education": edu,
        "work_experience": work,
        "skills": skills,
        "software": software,
        "certificates": certs,
    }
