"""Oberfläche bleibt flüssig: keine wiederholte Schema-Einrichtung, Hilfe sperrt nicht,
teure Prüfungen auf dem GUI-Thread werden gemerkt, Hänger landen im Protokoll."""
from __future__ import annotations

import logging
import time


def test_schema_runs_once_per_file(tmp_path, monkeypatch):
    from core import database as dbmod

    calls = []
    real = dbmod.Database._init_schema
    monkeypatch.setattr(dbmod.Database, "_init_schema", lambda self: (calls.append(1), real(self)))
    path = tmp_path / "jobs.db"
    dbmod.Database(path)
    dbmod.Database(path)
    dbmod.Database(path)
    assert len(calls) == 1


def test_schema_runs_again_for_replaced_file(tmp_path, monkeypatch):
    from core import database as dbmod

    calls = []
    real = dbmod.Database._init_schema
    monkeypatch.setattr(dbmod.Database, "_init_schema", lambda self: (calls.append(1), real(self)))
    path = tmp_path / "jobs.db"
    dbmod.Database(path)
    path.unlink()
    for suffix in ("-wal", "-shm"):
        (tmp_path / f"jobs.db{suffix}").unlink(missing_ok=True)
    db = dbmod.Database(path)
    assert len(calls) == 2
    assert db.list_source_status() == []


def test_help_is_modeless_single_instance(qtbot, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QWidget

    from desktop.main_window import MainWindow

    class Stub(QWidget):
        config_service = type("C", (), {"dirs": {"root": tmp_path}})()
        open_help = MainWindow.open_help

    win = Stub()
    qtbot.addWidget(win)
    win.open_help()
    first = win._help_dialog
    assert first.isVisible() and not first.isModal()
    win.open_help()
    assert win._help_dialog is first
    first.close()


def test_playwright_check_is_cached(monkeypatch):
    from desktop.services import browser_install as bi

    calls = []
    monkeypatch.setattr(bi, "_AVAILABLE_CACHE", None)
    monkeypatch.setattr(bi, "playwright_available", lambda: (calls.append(1), False)[1])
    assert bi.playwright_available_cached() is False
    assert bi.playwright_available_cached() is False
    assert len(calls) == 1
    assert bi.playwright_available_cached(ttl_s=0) is False
    assert len(calls) == 2


def test_stall_logger_reports_blocked_gui(qtbot, caplog):
    from PySide6.QtWidgets import QApplication

    from desktop import stall_logger

    app = QApplication.instance()
    stall_logger.install(app)
    qtbot.wait(200)
    with caplog.at_level(logging.WARNING, logger="karrierekrake"):
        time.sleep(0.7)  # GUI-Thread blockiert
        qtbot.wait(200)
    lines = [r.getMessage() for r in caplog.records if "ui_stall" in r.getMessage()]
    assert lines, caplog.text
    assert "test_ui_responsiveness.py" in lines[0]
