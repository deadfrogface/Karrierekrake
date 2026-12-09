"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.provider_migration`` (siehe ARCHITECTURE.md)."""

import sys

import core.provider_migration as _module

sys.modules[__name__] = _module
