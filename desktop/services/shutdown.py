"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.shutdown`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import core.shutdown as _module

sys.modules[__name__] = _module
