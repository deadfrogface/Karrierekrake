"""Small shared helpers for the HTML job portals (StepStone, XING)."""
from __future__ import annotations

import json
import logging
import re
import unicodedata
import urllib.parse
from collections.abc import Callable
from typing import Any

from bs4 import BeautifulSoup

from core.cancel import current_cancel_generation, searches_cancelled
from core.models import Job
from search.base import PartialResultsError, SearchQuery, is_source_blocked

logger = logging.getLogger("karrierekrake")

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.6",
}


def slug(text: str) -> str:
    """URL path slug: lower case, umlauts transliterated, words joined by hyphens."""
    text = (text or "").casefold().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def json_ld_payloads(soup: BeautifulSoup) -> list[Any]:
    """All parseable ``application/ld+json`` documents of a page (broken ones are skipped)."""
    payloads = []
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            payloads.append(json.loads(script.string or script.get_text()))
        except (ValueError, TypeError):
            continue
    return payloads


def absolute(base: str, link: Any) -> str:
    target = str(link or "").strip()
    if not target:
        return ""
    joined = urllib.parse.urljoin(base, target)
    return joined if urllib.parse.urlsplit(joined).scheme in {"http", "https"} else ""


def clean_text(node: Any) -> str:
    return " ".join(node.get_text(" ", strip=True).split()) if node is not None else ""


# Bot checks that come back as a normal 200 page. Karrierekrake never solves them; the source is paused
# (search/web_search_guard.py) and the user can open the portal in their own browser.
_BOT_CHECK = re.compile(
    r"captcha|cf-challenge|challenge-platform|cf_chl_|just a moment\.\.\.|datadome|perimeterx|px-captcha"
    r"|are you a robot|bist du ein mensch|sicherheitsüberprüfung|ungewöhnlichen datenverkehr", re.I)


class LayoutChangedError(RuntimeError):
    """The page lists job links, but the parser found no jobs: the portal changed its page layout."""

    def __init__(self, source_id: str, links: int) -> None:
        # TODO(Text): Fehlermeldung für die Oberfläche (Quelle bleibt aktiv, andere Quellen laufen weiter).
        super().__init__(f"{source_id}: Seitenaufbau geändert – {links} Stellenlinks, aber keine Treffer lesbar")
        self.source_id = source_id
        self.links = links


def check_empty_page(source_id: str, html: str, soup: BeautifulSoup, job_link: re.Pattern[str]) -> None:
    """Call when a page gave no jobs: raise for a bot check or a changed layout instead of reporting 0 hits.

    An honest empty result (no job links on the page) passes.
    """
    links = sum(1 for a in soup.select("a[href]") if job_link.search(a.get("href", "")))
    if links == 0 and _BOT_CHECK.search(html[:300_000] if html else ""):
        raise RuntimeError(f"{source_id} blocked: captcha page")
    if links >= 3:
        raise LayoutChangedError(source_id, links)


def raise_first(source_id: str, errors: list[Exception]) -> None:
    """Re-raise the first error; a block (403/429/captcha) becomes a RuntimeError the search guard understands."""
    first = errors[0]
    if is_source_blocked(first):
        raise RuntimeError(f"{source_id} blocked: {first}") from first
    raise first


def run_queries(source_id: str, queries: list[SearchQuery], search_one: Callable[[SearchQuery], list[Job]],
                *, max_queries: int = 6) -> list[Job]:
    """Run each query; one failing query keeps the others' jobs (``PartialResultsError``), a block stops early."""
    generation = current_cancel_generation()
    found: dict[str, Job] = {}
    errors: list[Exception] = []
    for query in list(queries or [])[:max_queries]:
        if searches_cancelled(generation):
            break
        try:
            for job in search_one(query):
                found.setdefault(job.id, job)
        except Exception as exc:  # noqa: BLE001 - isolate one query's failure
            logger.warning("%s query %r failed: %s", source_id, query.keyword, exc)
            errors.append(exc)
            if is_source_blocked(exc):
                break
    jobs = list(found.values())
    if errors and jobs:
        raise PartialResultsError(jobs, f"{len(errors)} Suchen fehlgeschlagen: {errors[0]}")
    if errors:
        raise_first(source_id, errors)
    return jobs
