"""Schutz-Test: Im Standardzustand liest der CV-Import nie über ein Cloud-Modell.

Leitlinie aus CLAUDE.md: „Lebensläufe ... gehen nie an Cloud-KI“. Dieser Test belegt den heutigen
Standard (frische Einstellungen, kein ``cloud_ai.json``): ``import_cv_docpick`` nimmt den lokalen Weg,
``core.cloud_ai.chat`` und die HTTP-/SDK-Helfer dahinter werden nie aufgerufen. Auch ein im
Schlüsselbund liegender API-Schlüssel oder ein nur fürs Anschreiben eingerichteter Anbieter ändert
daran nichts. Nur erfundene Testdaten (example.com), kein Netz, kein echtes Modell.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from core import cloud_ai

pytest.importorskip("docpick")
pytest.importorskip("docx")

_FAKE_ANSWER = json.dumps({
    "name": {"first_name": "Erika", "last_name": "Musterfrau"},
    "email": "erika.musterfrau@example.com",
})


def _forbidden(name: str):
    def _fail(*_args, **_kwargs):
        pytest.fail(f"Lebenslauf-Text darf im Standardzustand nicht an die Cloud: {name} aufgerufen")
    return _fail


@pytest.fixture()
def fresh_local_import(tmp_path, monkeypatch):
    """Frischer Datenordner, Cloud-Aufrufe scharf verboten, lokales Modell durch eine Attrappe ersetzt."""
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("KARRIEREKRAKE_DATA_DIR", str(data))
    monkeypatch.delenv("KARRIEREKRAKE_CV_USE_DOCLING", raising=False)
    assert not cloud_ai.settings_path().exists()

    # Selbst wenn ein Schlüssel im Schlüsselbund liegt: ohne Einstellungen und Zustimmung bleibt es lokal.
    monkeypatch.setattr(cloud_ai, "load_api_key", lambda provider: "sk-test-not-a-real-key")
    for name in ("chat", "list_models", "_openai_request", "_openai_chat", "_anthropic_chat",
                 "_anthropic_http", "_anthropic_client"):
        monkeypatch.setattr(cloud_ai, name, _forbidden(f"core.cloud_ai.{name}"))

    model = tmp_path / "test.gguf"
    model.touch()
    local_calls: list[list[dict[str, str]]] = []

    def local_model(messages, **_kwargs):
        local_calls.append(messages)
        return _FAKE_ANSWER

    monkeypatch.setattr("core.cv_llm_runtime.ensure_cv_llm_ready", lambda: "inprocess")
    monkeypatch.setattr("core.cv_llm_runtime.resolve_cv_model_path", lambda: model)
    monkeypatch.setattr("core.cv_llm_runtime.chat_completion_inprocess", local_model)
    monkeypatch.setattr("core.cv_docpick_import.model_process_peak_job_memory_used_bytes", lambda: 0)

    from docx import Document

    cv = tmp_path / "lebenslauf.docx"
    doc = Document()
    for line in ("Erika Musterfrau", "erika.musterfrau@example.com",
                 "Berufserfahrung", "01/2020 – heute Sachbearbeiterin, Beispiel GmbH"):
        doc.add_paragraph(line)
    doc.save(cv)
    return cv, local_calls


def _import(cv: Path) -> dict:
    from core.cv_docpick_import import import_cv_docpick

    return import_cv_docpick(cv)


def test_fresh_settings_cv_import_never_calls_cloud(fresh_local_import):
    cv, local_calls = fresh_local_import
    assert cloud_ai.active_settings("import") is None

    parsed = _import(cv)

    assert parsed["llm_transport"] == "inprocess"
    assert local_calls, "der lokale Weg muss den Lebenslauf gelesen haben"
    assert "Erika Musterfrau" in local_calls[0][1]["content"]


@pytest.mark.parametrize("settings", [
    # Anbieter nur fürs Anschreiben eingerichtet: der Import bleibt lokal.
    cloud_ai.CloudAiSettings(provider="anthropic", model="claude-test", use_for_import=False,
                             use_for_cover=True, consent_version=cloud_ai.CONSENT_VERSION),
    # Import angehakt, aber keine Zustimmung gegeben.
    cloud_ai.CloudAiSettings(provider="openai", model="gpt-test", use_for_import=True,
                             use_for_cover=False, consent_version=0),
    # Anbieter gewählt, aber kein Modell.
    cloud_ai.CloudAiSettings(provider="xai", model="", use_for_import=True,
                             use_for_cover=False, consent_version=cloud_ai.CONSENT_VERSION),
], ids=["nur_anschreiben", "ohne_zustimmung", "ohne_modell"])
def test_incomplete_cloud_setup_keeps_cv_import_local(fresh_local_import, settings):
    cv, local_calls = fresh_local_import
    cloud_ai.save_settings(settings)

    parsed = _import(cv)

    assert parsed["llm_transport"] == "inprocess"
    assert local_calls
