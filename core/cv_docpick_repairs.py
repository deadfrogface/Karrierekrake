"""Ausgelagert aus cv_docpick_import.py (Dateigröße); cv_docpick_import importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import re
from core.cv_docpick_models import _DATE_RANGE_RE, _PRESENT_END_RE, _SOFT_SECTION_HEADING_RE, _STATION_RANGE_RE, _norm_month_year, _same_period_part, _strip_skill_level, _table_end_date_for_job


def _norm_period_end(s: str | None) -> str:
    """Map common 'current job' spellings onto the scorer token ``heute``."""
    t = (s or "").strip()
    if not t:
        return ""
    if _PRESENT_END_RE.match(t):
        return "heute"
    low = t.lower()
    if "heute" in low or low in {"present", "current", "ongoing"}:
        return "heute"
    return _norm_month_year(t)


def _repair_invented_heute(
    entries: list[dict[str, str]], text: str
) -> list[dict[str, str]]:
    """Replace invented ``heute`` only when the same job block has a dated end.

    Guard (Round5): require the dated range's start to match the entry's
    ``start_date``, and search only inside the job block from the company/title
    line to the next markdown heading — never borrow a neighbour job's end.
    """
    if not text or not entries:
        return entries
    out: list[dict[str, str]] = []
    low_text = text.lower()
    for e in entries:
        end = (e.get("end_date") or "").strip()
        if end != "heute":
            out.append(e)
            continue
        start = (e.get("start_date") or "").strip()
        if not start:
            out.append(e)
            continue
        anchor = (e.get("company") or e.get("title") or "").strip()
        if not anchor:
            out.append(e)
            continue
        idx = low_text.find(anchor.lower())
        if idx < 0:
            out.append(e)
            continue
        line_start = text.rfind("\n", 0, idx) + 1
        # Include preceding lines in the same section so start|title then
        # end|company tables remain in the window when the anchor is the company.
        lookback = text.rfind("\n## ", 0, line_start)
        if lookback < 0:
            lookback = max(0, line_start - 400)
        else:
            lookback = lookback + 1
        rest = text[lookback:]
        block_end = len(rest)
        # End at the next markdown heading after the anchor line.
        anchor_rel = line_start - lookback
        for hm in re.finditer(r"\n#{1,6}\s+\S+", rest):
            if hm.start() > anchor_rel:
                block_end = hm.start()
                break
        window = rest[: min(block_end, anchor_rel + 350)]
        start_norm = _norm_month_year(start)
        repaired = None
        for m in _DATE_RANGE_RE.finditer(window):
            end_raw = m.group("end").strip()
            start_raw = m.group("start").strip()
            if _PRESENT_END_RE.match(end_raw) or end_raw.lower() in {
                "present",
                "current",
                "ongoing",
                "heute",
                "bis heute",
            }:
                continue
            if _norm_month_year(start_raw) != start_norm:
                continue
            candidate = _norm_month_year(end_raw)
            if candidate and candidate != "heute":
                repaired = candidate
                break
        if repaired:
            out.append({**e, "end_date": repaired})
        else:
            # Markdown/Docling tables often put start|title then end|company
            # on consecutive rows without a "start - end" range token.
            table_end = _table_end_date_for_job(e, window, start_norm)
            if table_end:
                out.append({**e, "end_date": table_end})
            else:
                out.append(e)
    return out


def _repair_dates_from_company_line(
    entries: list[dict[str, str]], text: str
) -> list[dict[str, str]]:
    """A station's period is the one that stands on its employer's line in the document.

    The model sometimes gives a station the period of the station next to it (seen with eight stations: the
    last two had each other's dates). Corrected only where the document leaves no choice: the employer is
    named in exactly one line, and that line has exactly one period. Anything else stays as the model wrote it.
    """
    if not text or not entries:
        return entries
    lines = text.splitlines()
    folded = [line.casefold() for line in lines]
    out: list[dict[str, str]] = []
    for entry in entries:
        company = (entry.get("company") or "").strip()
        if len(company) < 4:
            out.append(entry)
            continue
        hits = [index for index, line in enumerate(folded) if company.casefold() in line]
        if len(hits) != 1:
            out.append(entry)
            continue
        periods = list(_STATION_RANGE_RE.finditer(lines[hits[0]]))
        if len(periods) != 1:
            out.append(entry)
            continue
        start = _norm_month_year(periods[0].group("start").strip())
        end = _norm_period_end(periods[0].group("end").strip())
        mine_start = (entry.get("start_date") or "").strip()
        mine_end = (entry.get("end_date") or "").strip()
        if _same_period_part(mine_start, start) and _same_period_part(mine_end, end):
            out.append(entry)
            continue
        out.append({**entry, "start_date": start, "end_date": end})
    return out


def _enrich_software_from_text(
    software: list[str], text: str
) -> list[str]:
    """When software is empty, harvest tool lines under Applications/Software/EDV."""
    if software or not text:
        return software
    from core.cv_parser import _known_software_token_match, _looks_like_soft_skill

    lines = text.splitlines()
    found: list[str] = []
    i = 0
    while i < len(lines):
        if not _SOFT_SECTION_HEADING_RE.match(lines[i].strip()):
            i += 1
            continue
        i += 1
        while i < len(lines):
            stripped = lines[i].strip()
            if not stripped:
                i += 1
                continue
            if _SOFT_SECTION_HEADING_RE.match(stripped) or re.match(
                r"^#{1,6}\s+\S+", stripped
            ):
                break
            # Split glued "Minitab - Grundlagen Qlik Sense - gute Kenntnisse"
            parts: list[str] = []
            for m in re.finditer(
                r"([A-Za-z][\w+]*(?:\s+[A-Za-z][\w+]*){0,2})\s*[-–—]\s*"
                r"(Grundlagen|gute\s+Kenntnisse|sehr\s+gut|Kenntnisse|"
                r"Basics?|Beginner|Intermediate|Advanced|Expert|"
                r"basic\s+knowledge|good\s+knowledge|proficient|fluent)",
                stripped,
                flags=re.I,
            ):
                parts.append(m.group(0))
            if not parts:
                parts = re.split(r"\s{2,}|[,;|/]", stripped)
            for part in parts:
                raw_part = part.strip(" .")
                part = _strip_skill_level(raw_part)
                if not part or len(part) > 60:
                    continue
                low = part.lower()
                if _looks_like_soft_skill(part):
                    continue
                if _known_software_token_match(low) or re.search(
                    r"(?i)\b(minitab|qlik(?:\s+sense)?|tableau|power\s*bi|"
                    r"excel|word|sap|jira|confluence|figma|docker)\b",
                    part,
                ):
                    if low == "qlik" and re.search(r"(?i)qlik\s+sense", raw_part):
                        part = "Qlik Sense"
                    found.append(part)
            i += 1
        break
    return list(dict.fromkeys(found)) if found else software
