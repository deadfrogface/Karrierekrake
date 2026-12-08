"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.legacy_migration`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import core.legacy_migration as _module

sys.modules[__name__] = _module
