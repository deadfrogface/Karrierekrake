"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.provider_enums`` (siehe ARCHITECTURE.md)."""

import sys

import core.provider_enums as _module

sys.modules[__name__] = _module
