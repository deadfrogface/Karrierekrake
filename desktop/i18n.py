"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.i18n`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import core.i18n as _module

sys.modules[__name__] = _module
