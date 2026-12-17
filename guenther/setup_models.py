"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.model_catalog`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import core.model_catalog as _module

sys.modules[__name__] = _module
