"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.shutdown`` (Qt-frei, siehe ARCHITECTURE.md).

Hier meldet die Oberfläche das Beenden der QApplication als letzten Schritt an.
"""

import sys

import core.shutdown as _module


def _quit_qt_application() -> None:
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is not None:
        app.quit()


_module.register_quit_hook(_quit_qt_application)
sys.modules[__name__] = _module
