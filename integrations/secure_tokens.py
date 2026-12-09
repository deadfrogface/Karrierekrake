"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.secure_tokens`` (OS-Schlüsselbund, siehe ARCHITECTURE.md)."""

import sys

import core.secure_tokens as _module

sys.modules[__name__] = _module
