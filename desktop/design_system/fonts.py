"""Load the bundled UI font (Inter, SIL Open Font License 1.1) from the program folder. Never from the internet."""
from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger("karrierekrake")
FONT_FILES = ("InterVariable.ttf",)
_loaded: list[str] = []


def load_bundled_fonts() -> list[str]:
    """Register the bundled fonts once; returns the family names (empty when unavailable)."""
    if _loaded:
        return list(_loaded)
    from PySide6.QtGui import QFontDatabase

    from desktop.branding import _asset_roots

    for root in _asset_roots():
        folder = Path(root) / "assets" / "fonts"
        for name in FONT_FILES:
            path = folder / name
            if not path.is_file():
                continue
            font_id = QFontDatabase.addApplicationFont(str(path))
            if font_id < 0:
                logger.info("font_load_failed %s", name)
                continue
            _loaded.extend(QFontDatabase.applicationFontFamilies(font_id))
        if _loaded:
            break
    return list(_loaded)
