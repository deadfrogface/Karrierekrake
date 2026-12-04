"""The sidebar must not cut off its own labels with large text (200 % displays, long translations)."""
from __future__ import annotations

import types

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication, QFrame, QPushButton, QVBoxLayout

from desktop.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    # An application style sheet left by an earlier test fixes the font size and overrides setFont below.
    sheet = app.styleSheet()
    app.setStyleSheet("")
    yield app
    app.setStyleSheet(sheet)


def _sidebar(point_size: float):
    sidebar = QFrame()
    sidebar.setMinimumWidth(160)
    sidebar.setMaximumWidth(220)
    layout = QVBoxLayout(sidebar)
    buttons = []
    for text in ("Jobs", "Bewerbungen", "Einstellungen"):
        button = QPushButton(text)
        font = button.font()
        font.setPointSizeF(point_size)
        button.setFont(font)
        layout.addWidget(button)
        buttons.append(button)
    return types.SimpleNamespace(sidebar=sidebar, nav_buttons=buttons[:-1], help_btn=buttons[-1])


def test_normal_text_keeps_the_usual_range(qapp):
    window = _sidebar(9)
    MainWindow._fit_sidebar_to_labels(window)
    # Fonts differ per system, so the exact width does too; the usual range must hold.
    assert 160 <= window.sidebar.minimumWidth() <= window.sidebar.maximumWidth()
    assert window.sidebar.maximumWidth() >= 220
    widest = max(b.fontMetrics().horizontalAdvance(b.text()) for b in [*window.nav_buttons, window.help_btn])
    assert window.sidebar.minimumWidth() > widest


def test_large_text_widens_the_sidebar_to_its_widest_label(qapp):
    window = _sidebar(40)
    MainWindow._fit_sidebar_to_labels(window)
    widest = max(b.fontMetrics().horizontalAdvance(b.text()) for b in [*window.nav_buttons, window.help_btn])
    assert widest > 220
    assert window.sidebar.minimumWidth() > widest
    assert window.sidebar.maximumWidth() >= window.sidebar.minimumWidth()


def test_app_name_next_to_the_logo_is_not_cut_off(qapp):
    from PySide6.QtWidgets import QLabel

    window = _sidebar(9)
    window.brand_icon = QLabel()
    window.brand_icon.setFixedSize(36, 36)
    window.brand = QLabel("Karrierekrake")
    font = window.brand.font()
    font.setPointSizeF(22)
    window.brand.setFont(font)
    MainWindow._fit_sidebar_to_labels(window)
    margins = window.sidebar.layout().contentsMargins()
    need = 36 + 8 + window.brand.fontMetrics().horizontalAdvance("Karrierekrake") + margins.left() + margins.right()
    assert window.sidebar.minimumWidth() >= need
