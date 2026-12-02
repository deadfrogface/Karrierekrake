"""Desktop-Käufer bekommen die Handy-App kostenlos: Anfrage per vorbereiteter Mail, kein Code in der App."""
from urllib.parse import parse_qs, unquote, urlsplit

from core.commercial import mobile_offer


def test_only_a_full_version_licence_is_eligible():
    assert not mobile_offer.eligible(None)
    assert not mobile_offer.eligible({"features": ["ad_free"]})
    assert mobile_offer.eligible({"features": ["full_version"], "license_id": "abc12345"})


def test_support_address_comes_only_from_the_config():
    assert mobile_offer.support_email({}) == ""
    assert mobile_offer.support_email({"support_email": "kein mail"}) == ""
    assert mobile_offer.support_email({"support_email": "hilfe@example.org"}) == "hilfe@example.org"


def test_mailto_carries_order_number_and_licence_id():
    url = mobile_offer.request_mailto("hilfe@example.org", license_id="lic-12345678", order_number="9876-5432")
    parts = urlsplit(url)
    assert parts.scheme == "mailto" and parts.path == "hilfe@example.org"
    query = parse_qs(parts.query)
    body = unquote(query["body"][0])
    assert "9876-5432" in body and "lic-12345678" in body and "Desktop-App" in body
    assert "Handy-App" in query["subject"][0]


def test_mailto_rejects_header_injection_and_odd_order_text():
    url = mobile_offer.request_mailto("a@example.org\r\nBcc: x@example.net", order_number="1\r\nBcc: x@example.net")
    assert urlsplit(url).path == ""  # invalid address dropped
    assert "Bcc" not in unquote(url).split("body=", 1)[0]
    assert "x@example.net" not in unquote(url)


def test_panel_shows_the_offer_only_with_a_full_version(qtbot, monkeypatch, tmp_path):
    from desktop.widgets import commerce_panel

    monkeypatch.setenv("KARRIEREKRAKE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(commerce_panel, "load_policy", lambda: {"environment": "sandbox", "support_email": "hilfe@example.org"})
    monkeypatch.setattr(commerce_panel, "current_license", lambda policy=None: None)
    panel = commerce_panel.CommercePanel()
    qtbot.addWidget(panel)
    assert panel.mobile_button.isHidden()

    licence = {"features": ["full_version"], "license_id": "lic-12345678", "expires_at": None}
    monkeypatch.setattr(commerce_panel, "current_license", lambda policy=None: licence)
    panel.refresh()
    assert not panel.mobile_button.isHidden()

    opened = []
    monkeypatch.setattr(commerce_panel.QInputDialog, "getText", lambda *a, **k: ("ORDER-1", True))
    monkeypatch.setattr(commerce_panel.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()) or True)
    panel.request_mobile_code()
    assert opened and opened[0].startswith("mailto:hilfe@example.org") and "ORDER-1" in unquote(opened[0])
