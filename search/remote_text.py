"""Alter Pfad, bleibt gültig: dasselbe Modul wie ``core.remote_text`` (reine Textregeln, siehe ARCHITECTURE.md)."""

import sys

import core.remote_text as _module

sys.modules[__name__] = _module
