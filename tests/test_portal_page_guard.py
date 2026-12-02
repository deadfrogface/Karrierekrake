"""Job portals: a bot check or a changed page layout is reported, never shown as "0 hits"."""
import httpx
import pytest

from search import stepstone, xing
from search.base import SearchQuery, SourceError
from search.portal_html import LayoutChangedError, check_empty_page
from bs4 import BeautifulSoup

CAPTCHA_PAGE = "<html><title>Just a moment...</title><div id='cf-challenge'>captcha</div></html>"
CHANGED_STEPSTONE = "<html><body>" + "".join(
    f"<div class='neu'><a href='/stellenangebote--Sachbearbeiter-Koeln-Firma--{i}-inline.html'>Job {i}</a></div>"
    for i in range(5)) + "</body></html>"
EMPTY_STEPSTONE = "<html><body><p>Leider keine Treffer.</p></body></html>"
CHANGED_XING = "<html><body>" + "".join(
    f"<div><a href='/jobs/koeln-sachbearbeiter-{1000 + i}'>Sachbearbeiter {i}</a></div>" for i in range(4)) + "</body></html>"


def _serve(monkeypatch, module, html, status=200):
    real = httpx.Client

    def client(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(lambda request: httpx.Response(status, text=html))
        return real(*args, **kwargs)
    monkeypatch.setattr(module.httpx, "Client", client)


def test_captcha_page_is_a_block_not_an_empty_result(monkeypatch):
    _serve(monkeypatch, stepstone, CAPTCHA_PAGE)
    with pytest.raises(RuntimeError, match="blocked: captcha"):
        stepstone.StepstoneSource().search([SearchQuery(keyword="Sachbearbeiter")])


def test_changed_layout_is_reported(monkeypatch):
    _serve(monkeypatch, stepstone, CHANGED_STEPSTONE)
    with pytest.raises(LayoutChangedError, match="Seitenaufbau geändert"):
        stepstone.StepstoneSource().search([SearchQuery(keyword="Sachbearbeiter")])


def test_xing_changed_layout_is_reported(monkeypatch):
    _serve(monkeypatch, xing, CHANGED_XING)
    source = xing.XingSource()
    monkeypatch.setattr(source, "_parse_card", lambda card: None)  # simulate cards the parser no longer reads
    with pytest.raises(LayoutChangedError):
        source.search([SearchQuery(keyword="Sachbearbeiter")])


def test_honest_empty_page_stays_empty(monkeypatch):
    _serve(monkeypatch, stepstone, EMPTY_STEPSTONE)
    assert stepstone.StepstoneSource().search([SearchQuery(keyword="Sachbearbeiter")]) == []


def test_captcha_word_in_real_results_is_not_a_block():
    soup = BeautifulSoup(CHANGED_STEPSTONE + "captcha", "lxml")
    with pytest.raises(LayoutChangedError):  # links exist, so it is the layout, not a bot check
        check_empty_page("stepstone", CHANGED_STEPSTONE + "captcha", soup, stepstone._JOB_LINK)


def test_captcha_pause_tells_user_to_act_himself():
    err = SourceError(source="stepstone", message="web_search_provider_captcha")
    text = err.short_message()
    assert "CAPTCHA" in text and "löst sie nicht" in text
