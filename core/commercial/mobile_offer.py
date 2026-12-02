"""Handy-App für Käufer der Desktop-Version: kostenlos über einen Google-Play-Promo-Code.

Ablauf (Studio-Entscheidung): Wer die Desktop-Vollversion gekauft hat, schreibt dem Support eine Mail mit dem
Kaufnachweis. Der Anbieter prüft den Kauf von Hand und schickt einen Promo-Code aus der Google Play Console.
Der Code wird im Play Store eingelöst und schaltet dort den In-App-Kauf „vollversion“ frei.
Kein eigener Lizenzserver, kein Freischaltcode aus der App (wäre fälschbar), keine Schlüssel im Code.

Geteilt von Desktop (Einstellungen → Kauf) und Handy-App (Hinweis „Desktop gekauft? Code einlösen“).
"""
from __future__ import annotations

import re
from urllib.parse import quote

FULL_VERSION_FEATURE = "full_version"
PLAY_REDEEM_URL = "https://play.google.com/redeem"
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}")
_ORDER = re.compile(r"[A-Za-z0-9 ._/#-]{0,80}")

# TODO(Text): Betreff und Mailtext schreibt der Nutzer; hier nur ein sachlicher Entwurf.
SUBJECT = "Karrierekrake Handy-App: Code für Desktop-Käufer"
BODY_INTRO = ("Hallo,\n\nich habe Karrierekrake für den Computer gekauft und möchte die Handy-App kostenlos "
              "freischalten (Google Play).\n\n")
BODY_OUTRO = ("\nDen Kaufbeleg habe ich angehängt bzw. die Bestellnummer oben eingetragen.\n\n"
              "Viele Grüße\n")


def eligible(license: dict | None) -> bool:
    """True when a valid desktop licence with the full version is installed."""
    return bool(license) and FULL_VERSION_FEATURE in (license.get("features") or [])


def support_email(policy: dict | None) -> str:
    """The provider's support address from the public build config; empty while it is not set."""
    value = str((policy or {}).get("support_email") or "").strip()
    return value if _EMAIL.fullmatch(value) else ""


def request_body(*, license_id: str = "", order_number: str = "", source: str = "desktop") -> str:
    order = order_number.strip() if _ORDER.fullmatch(order_number.strip()) else ""
    lines = [BODY_INTRO]
    lines.append(f"Bestellnummer / Kaufnachweis: {order or '(bitte eintragen oder Beleg anhängen)'}\n")
    if license_id:
        lines.append(f"Lizenz-ID der Desktop-App: {license_id}\n")
    lines.append(f"Angefragt aus: {'Desktop-App' if source == 'desktop' else 'Handy-App'}\n")
    lines.append(BODY_OUTRO)
    return "".join(lines)


def request_mailto(address: str, *, license_id: str = "", order_number: str = "", source: str = "desktop") -> str:
    """A ``mailto:`` link with subject and body; opens the user's own mail program, nothing is sent by the app."""
    address = address if _EMAIL.fullmatch(address or "") else ""
    body = request_body(license_id=license_id, order_number=order_number, source=source)
    return f"mailto:{address}?subject={quote(SUBJECT)}&body={quote(body)}"


# TODO(Text): Anleitung zum Einlösen – der Nutzer formuliert final.
REDEEM_STEPS_DE = (
    "So löst du den Code ein:\n"
    "1. Play Store öffnen und oben rechts auf dein Profilbild tippen.\n"
    "2. „Zahlungen & Abos“ → „Geschenkcode einlösen“ wählen.\n"
    "3. Code eingeben und bestätigen.\n"
    "4. Karrierekrake öffnen → Einstellungen → „Käufe wiederherstellen“."
)
REDEEM_STEPS_EN = (
    "How to redeem the code:\n"
    "1. Open the Play Store and tap your profile picture (top right).\n"
    "2. Choose “Payments & subscriptions” → “Redeem gift code”.\n"
    "3. Enter the code and confirm.\n"
    "4. Open Karrierekrake → Settings → “Restore purchases”."
)
