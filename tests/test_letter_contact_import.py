"""Anschreiben/Motivationsschreiben unter „Zeugnisse und weitere Unterlagen“: Kontaktdaten ins Profil.

Erfundene Beispieldaten; nur leere Felder werden gefüllt, der Empfänger (Firma) nie übernommen.
"""
from __future__ import annotations

from pathlib import Path

from core.document_facts import KIND_LETTER, detect_kind, letter_contact

LETTER = """Erika Beispiel  ▪  Lindenweg 12  ▪  12345 Musterstadt
erika.beispiel@example.org  ▪  0151 23456789



Firma Vorbild GmbH
Personalabteilung
Hauptstraße 1
54321 Anderswo
jobs@vorbild.example



Musterstadt, 01.12.2026

Bewerbung als Sachbearbeiterin

Sehr geehrte Damen und Herren,

mit großem Interesse habe ich Ihre Anzeige gelesen.

Mit freundlichen Grüßen
Erika Beispiel
"""


def test_letter_is_detected():
    assert detect_kind(LETTER, "Motivationsschreiben.pdf") == KIND_LETTER
    assert detect_kind("Sehr geehrte Frau Muster,\nanbei …", "brief.pdf") == KIND_LETTER


def test_letter_contact_takes_the_sender_not_the_recipient():
    got = letter_contact(LETTER)
    assert got["email"] == "erika.beispiel@example.org"
    assert got["phone"].replace(" ", "").endswith("23456789")
    assert got["street"].startswith("Lindenweg")
    assert got["postal_code"] == "12345"
    assert got["city"] == "Musterstadt"
    assert got["first_name"] == "Erika" and got["last_name"] == "Beispiel"
    assert "vorbild" not in " ".join(got.values()).lower()


def _service(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    from desktop import paths as paths_mod
    from desktop.services import ConfigService

    def dirs():
        root = tmp_path / "Karrierekrake"
        out = {"root": root}
        for name in ("config", "data", "logs", "cache", "cvs", "cover_letters", "browser_profile", "browsers", "models"):
            out[name] = root / name
        for p in out.values():
            p.mkdir(parents=True, exist_ok=True)
        return out

    monkeypatch.setattr(paths_mod, "ensure_app_dirs", dirs)
    monkeypatch.setattr("desktop.services.ensure_app_dirs", dirs)
    return ConfigService()


def test_adding_a_letter_fills_only_empty_contact_fields(tmp_path, monkeypatch):
    svc = _service(tmp_path, monkeypatch)
    cfg = svc.load()
    app = cfg.application
    app.first_name, app.last_name = "Eri", "Bsp"  # schon gesetzt: bleibt
    app.email = app.phone = app.street = app.postal_code = app.city = ""
    svc.save(cfg)

    src = tmp_path / "Motivationsschreiben.txt"
    src.write_text(LETTER, encoding="utf-8")
    entry, changes = svc.add_extra_document(src)

    app = svc.load().application
    assert app.email == "erika.beispiel@example.org"
    assert app.street.startswith("Lindenweg") and app.postal_code == "12345" and app.city == "Musterstadt"
    assert app.phone
    assert (app.first_name, app.last_name) == ("Eri", "Bsp")
    assert app.field_origins.get("email") == "document"
    assert entry["kind"] == KIND_LETTER
    assert entry["send"] is False  # altes Anschreiben nicht an jede Firma mitschicken
    assert any("E-Mail" in c for c in changes)
    assert any("Name" in c and c.startswith("Hinweis") for c in changes)


def test_adding_a_letter_never_overwrites_filled_contact_fields(tmp_path, monkeypatch):
    svc = _service(tmp_path, monkeypatch)
    cfg = svc.load()
    cfg.application.email = "alt@example.org"
    svc.save(cfg)
    src = tmp_path / "Anschreiben.txt"
    src.write_text(LETTER, encoding="utf-8")
    svc.add_extra_document(src)
    assert svc.load().application.email == "alt@example.org"
