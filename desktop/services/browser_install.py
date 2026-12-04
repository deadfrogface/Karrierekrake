"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``browser.install`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import browser.install as _module

sys.modules[__name__] = _module
