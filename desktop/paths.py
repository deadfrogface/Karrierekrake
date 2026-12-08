"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.app_paths`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import core.app_paths as _module

sys.modules[__name__] = _module
