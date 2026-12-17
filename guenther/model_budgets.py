"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.model_budgets`` (Qt-frei, siehe ARCHITECTURE.md)."""

import sys

import core.model_budgets as _module

sys.modules[__name__] = _module
