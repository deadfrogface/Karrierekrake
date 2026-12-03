"""Vollversion über das Microsoft-Store-Add-on (nur als Store-Paket, sonst wie bisher)."""
from __future__ import annotations

import json

import pytest

from core.commercial import store_license


@pytest.fixture(autouse=True)
def _fresh_cache():
    store_license.forget_cache()
    yield
    store_license.forget_cache()


def test_without_package_identity_the_store_is_never_asked(monkeypatch):
    monkeypatch.setattr(store_license, "has_package_identity", lambda: False)
    asked = []
    monkeypatch.setattr(store_license, "_query_store", lambda addon: asked.append(addon) or True)
    assert store_license.owns_addon("9NBLGGH4R315") is False
    assert asked == []


def test_without_addon_id_nothing_is_asked(monkeypatch):
    monkeypatch.setattr(store_license, "has_package_identity", lambda: True)
    monkeypatch.setattr(store_license, "_query_store", lambda addon: True)
    assert store_license.owns_addon("") is False


def test_owned_addon_is_remembered(monkeypatch):
    monkeypatch.setattr(store_license, "has_package_identity", lambda: True)
    calls = []
    monkeypatch.setattr(store_license, "_query_store", lambda addon: calls.append(addon) or True)
    assert store_license.owns_addon("9NBLGGH4R315") is True
    assert store_license.owns_addon("9NBLGGH4R315") is True
    assert calls == ["9NBLGGH4R315"]


def test_store_errors_mean_not_owned_and_are_retried_later(monkeypatch):
    monkeypatch.setattr(store_license, "has_package_identity", lambda: True)

    def broken(addon):
        raise OSError("store offline")

    monkeypatch.setattr(store_license, "_query_store", broken)
    assert store_license.owns_addon("9NBLGGH4R315") is False
    monkeypatch.setattr(store_license, "_query_store", lambda addon: True)
    assert store_license.owns_addon("9NBLGGH4R315") is False  # noch im Kurzzeit-Speicher
    store_license.forget_cache()
    assert store_license.owns_addon("9NBLGGH4R315") is True


def test_slow_store_does_not_block(monkeypatch):
    import time

    monkeypatch.setattr(store_license, "has_package_identity", lambda: True)
    monkeypatch.setattr(store_license, "QUERY_TIMEOUT_S", 0.2)
    monkeypatch.setattr(store_license, "_query_store", lambda addon: time.sleep(2) or True)
    start = time.perf_counter()
    assert store_license.owns_addon("9NBLGGH4R315") is False
    assert time.perf_counter() - start < 1.0


def test_store_page_link():
    assert store_license.store_page_url("9NBLGGH4R315") == "ms-windows-store://pdp/?ProductId=9NBLGGH4R315"
    assert store_license.store_page_url("") == ""


def _policy(tmp_path, monkeypatch, **extra):
    from core.commercial import release_policy

    data = json.loads(release_policy.config_path().read_text(encoding="utf-8"))
    data.update(extra)
    path = tmp_path / "commercial_release.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(release_policy, "config_path", lambda: path)
    return release_policy


def test_policy_accepts_valid_and_rejects_bad_store_ids(tmp_path, monkeypatch):
    rp = _policy(tmp_path, monkeypatch, store_addon_id="9NBLGGH4R315")
    assert rp.load_policy()["store_addon_id"] == "9NBLGGH4R315"
    rp = _policy(tmp_path, monkeypatch, store_addon_id="https://evil.example")
    with pytest.raises(ValueError):
        rp.load_policy()


def test_full_version_unlocked_by_store_only_in_production(tmp_path, monkeypatch):
    from core.commercial import license_file

    monkeypatch.setattr(store_license, "owns_addon", lambda addon: addon == "9NBLGGH4R315")
    monkeypatch.setattr(license_file, "current_license", lambda policy=None: None)
    _policy(tmp_path, monkeypatch, store_addon_id="9NBLGGH4R315")  # sandbox, nichts freigeschaltet
    assert license_file.feature_allowed("full_version") is False
    _policy(tmp_path, monkeypatch, store_addon_id="9NBLGGH4R315", environment="production",
            enabled_features=["full_version"])
    assert license_file.feature_allowed("full_version") is True
    _policy(tmp_path, monkeypatch, store_addon_id="9NBLGGH4R316", environment="production",
            enabled_features=["full_version"])
    assert license_file.feature_allowed("full_version") is False


def test_commerce_panel_store_button(monkeypatch):
    from PySide6.QtWidgets import QApplication

    from desktop.widgets import commerce_panel

    QApplication.instance() or QApplication([])
    panel = commerce_panel.CommercePanel()
    assert panel.store_button.isHidden()  # Alpha: Verkauf aus
    opened = []
    monkeypatch.setattr(commerce_panel.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()))
    panel._policy = {"store_addon_id": "9NBLGGH4R315"}
    panel.open_store()
    assert opened == ["ms-windows-store://pdp/?ProductId=9NBLGGH4R315"]
