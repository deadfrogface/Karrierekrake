"""Qt-eigene Standardtexte (Knöpfe, Dialoge) übersetzen – Oberflächenteil der Texte aus ``core.i18n``."""

from __future__ import annotations


def install_qt_translator(app, lang: str) -> None:
    """Localize Qt's own standard buttons/dialog strings (best effort)."""
    from PySide6.QtCore import QLibraryInfo, QTranslator

    previous = getattr(app, "_karrierekrake_qt_translator", None)
    if previous is not None:
        app.removeTranslator(previous)
        app._karrierekrake_qt_translator = None
    translator = QTranslator(app)
    path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(f"qtbase_{lang}", path):
        app.installTranslator(translator)
        app._karrierekrake_qt_translator = translator
