"""Vollversion über ein dauerhaftes Microsoft-Store-Add-on.

Nur wenn Karrierekrake als Store-Paket (MSIX, mit Paket-Identität) läuft und ``store_addon_id`` in
config/commercial_release.json steht, fragt die App den Store, ob das Add-on gekauft ist. Ohne Paket oder
ohne ID wird nie gefragt – dann gilt alles wie bisher (Lizenzschlüssel). Gekauft wird auf der Store-Seite des
Add-ons (``store_page_url``); die App sieht keine Zahlungsdaten.

Die Abfrage nutzt Windows.Services.Store über das Paket ``winrt-Windows.Services.Store`` (pywinrt), das erst
mit dem MSIX-Build hinzukommt. Fehlt es oder antwortet der Store nicht, gilt: nicht gekauft, später neu fragen.
Ein Treffer wird für die Sitzung gemerkt, ein Fehlschlag kurz.
"""
from __future__ import annotations

import logging
import re
import sys
import threading
import time

logger = logging.getLogger("karrierekrake")

QUERY_TIMEOUT_S = 5.0
RETRY_AFTER_S = 600.0
STORE_ID_RE = re.compile(r"^[0-9A-Z]{12}$")

_CACHE: dict[str, tuple[bool, float]] = {}
_LOCK = threading.Lock()


def forget_cache() -> None:
    with _LOCK:
        _CACHE.clear()


def has_package_identity() -> bool:
    """True, wenn der Prozess als MSIX-Paket läuft (nur dann kennt der Store die App)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        length = ctypes.c_uint32(0)
        rc = ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(length), None)
    except (AttributeError, OSError):
        return False
    return rc != 15700  # APPMODEL_ERROR_NO_PACKAGE; 122 = Puffer zu klein = Paket vorhanden


def store_page_url(addon_id: str) -> str:
    addon_id = (addon_id or "").strip()
    return f"ms-windows-store://pdp/?ProductId={addon_id}" if STORE_ID_RE.match(addon_id) else ""


def _query_store(addon_id: str) -> bool:
    import asyncio

    from winrt.windows.services.store import StoreContext  # nur im MSIX-Build vorhanden

    async def run() -> bool:
        license_ = await StoreContext.get_default().get_app_license_async()
        addons = license_.add_on_licenses
        values = addons.values() if hasattr(addons, "values") else [pair.value for pair in addons]
        return any(
            str(getattr(lic, "sku_store_id", "")).startswith(addon_id) and bool(getattr(lic, "is_active", False))
            for lic in values
        )

    return asyncio.run(run())


def _ask_with_timeout(addon_id: str) -> bool:
    result: dict[str, bool] = {}

    def worker() -> None:
        try:
            result["owned"] = bool(_query_store(addon_id))
        except Exception as exc:  # noqa: BLE001 - Store/winrt fehlt oder offline: gilt als nicht gekauft
            logger.info("store_license_query_failed reason=%s", type(exc).__name__)

    thread = threading.Thread(target=worker, name="store-license", daemon=True)
    thread.start()
    thread.join(QUERY_TIMEOUT_S)
    if thread.is_alive():
        logger.info("store_license_query_timeout s=%s", QUERY_TIMEOUT_S)
    return result.get("owned", False)


def owns_addon(addon_id: str) -> bool:
    """Ist das Store-Add-on ``addon_id`` für dieses Konto gekauft und aktiv?"""
    addon_id = (addon_id or "").strip()
    if not STORE_ID_RE.match(addon_id) or not has_package_identity():
        return False
    now = time.monotonic()
    with _LOCK:
        hit = _CACHE.get(addon_id)
    if hit and (hit[0] or now - hit[1] < RETRY_AFTER_S):
        return hit[0]
    owned = _ask_with_timeout(addon_id)
    with _LOCK:
        _CACHE[addon_id] = (owned, now)
    return owned
