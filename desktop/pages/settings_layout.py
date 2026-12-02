"""Ausgelagert aus settings.py (Dateigröße); settings importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
from PySide6.QtWidgets import QToolButton, QVBoxLayout, QWidget
from desktop.widgets.scroll_page import wrap_scrollable


SOURCES = [
    ("bundesagentur", "Bundesagentur"),
    ("indeed", "Indeed"),
    ("linkedin", "LinkedIn"),
    ("stepstone", "StepStone"),
    ("xing", "XING"),
    ("company_sites", "company_sites"),
]


# Demo-aligned inner nav keys (order = stack index).
_SETTINGS_NAV_KEYS = (
    "settings.nav.general",
    "settings.nav.automation",
    "settings.nav.communication",
    "settings.nav.integrations",
    "settings.nav.privacy",
    "settings.nav.advanced",
    "nav.search",
)


def _scroll_form() -> tuple[QWidget, QVBoxLayout]:
    inner = QWidget()
    layout = QVBoxLayout(inner)
    layout.setContentsMargins(16, 8, 24, 16)
    layout.setSpacing(14)
    page = QWidget()
    outer = QVBoxLayout(page)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.addWidget(wrap_scrollable(inner, min_content_width=520))
    return page, layout


def _collapsible_host(title_btn: QToolButton, body: QWidget) -> QWidget:
    """Progressive-disclosure shell: checkable header toggles body visibility."""
    host = QWidget()
    lay = QVBoxLayout(host)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(4)
    title_btn.setCheckable(True)
    title_btn.setChecked(False)
    title_btn.setObjectName("SecondaryButton")
    body.setVisible(False)
    title_btn.toggled.connect(body.setVisible)
    lay.addWidget(title_btn)
    lay.addWidget(body)
    return host
