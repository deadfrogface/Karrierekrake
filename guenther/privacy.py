"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.ai_privacy`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import core.ai_privacy as _module

sys.modules[__name__] = _module
