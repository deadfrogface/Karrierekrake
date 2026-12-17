"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.model_manager`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import core.model_manager as _module

sys.modules[__name__] = _module
