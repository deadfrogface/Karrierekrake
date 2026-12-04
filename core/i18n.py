"""Central translation service (Qt-frei; Oberfläche, Kern und Günther teilen die Texte).

``desktop.i18n`` ist derselbe Modul-Alias.
"""

from __future__ import annotations

from typing import Callable

from core.i18n_texts import de_1, de_2, de_3, en_1, en_2, en_3

# Keep keys stable; values are user-facing strings only. Base texts live in core/i18n_texts/.
TRANSLATIONS: dict[str, dict[str, str]] = {
    "de": {**de_1.TEXTS, **de_2.TEXTS, **de_3.TEXTS},
    "en": {**en_1.TEXTS, **en_2.TEXTS, **en_3.TEXTS},
}


TRANSLATIONS["de"].update({
    "updates.title": "Programm-Updates",
    "updates.startup": "Updates werden beim Start im Hintergrund geprüft.",
    "updates.check": "Nach Updates suchen",
    "updates.install": "Update herunterladen und installieren",
    "updates.model_install": "KI-Modell herunterladen und installieren",
    "updates.initial": "Erstinstallation: Das lokale KI-Modell fehlt. Lade es einmal herunter; spätere Programmupdates behalten es.",
    "updates.rollback": "Das letzte Update ist fehlgeschlagen. Die vorherige Version wurde wiederhergestellt. Du kannst das Update erneut versuchen.",
    "updates.legacy": "Automatische Updates sind im neuen Windows-Installationspaket verfügbar. Diese Version muss einmal manuell ersetzt werden.",
    "updates.offline": "Updateprüfung nicht erreichbar. Bitte später erneut versuchen.",
    "updates.error_code": "Fehlercode: {code} (für die Fehleranalyse kopieren)",
    "updates.model_choice_required": "Karrierekrake wählt auf diesem Gerät kein Modell automatisch aus. Wähle in den Einstellungen unter „Günther die Krake“ ein Modell und lade es dort herunter.",
    "updates.no_model_fits": "Keines der Modelle passt in den Arbeitsspeicher dieses Geräts. Deine bisherige Version bleibt erhalten.",
    "updates.model_not_selectable": "Das gewählte Modell passt nicht zu diesem Gerät. Wähle in den Einstellungen unter „Günther die Krake“ ein anderes Modell.",
    "updates.failure": "Update fehlgeschlagen. Prüfe Internetverbindung, freien Speicher und Schreibrechte. Deine bisherige Version bleibt erhalten.",
    "updates.checking": "Suche nach Updates …",
    "updates.notice": "Update verfügbar – Einstellungen öffnen",
    "updates.model_notice": "Lokale KI-Auswertung einrichten – Einstellungen öffnen",
    "updates.model_missing": "Das lokale KI-Modell fehlt. Lade es einmal herunter, um Lebensläufe und Anschreiben lokal zu verarbeiten.",
    "updates.current": "Du verwendest die aktuelle Version.",
    "updates.confirm_title": "Update installieren",
    "updates.confirm": "Das Update wird heruntergeladen. Anschließend wird Karrierekrake geschlossen und neu gestartet. Speichere vorher offene Änderungen. Jetzt fortfahren?",
    "updates.downloading": "Update wird heruntergeladen und geprüft …",
    "updates.launch_failed": "Installation konnte nicht gestartet werden. Deine bisherige Version bleibt erhalten.",
    "updates.restarting": "Update geprüft. Karrierekrake wird für die Installation geschlossen …",
    "updates.version": "Installierte Version: {version}",
    "updates.development": "Entwicklungsversion",
    "updates.available": "Neue Version verfügbar. Download: {megabytes} MB. Unveränderte Komponenten bleiben erhalten.",
    "updates.progress": "Download: {percent} % ({done} / {total} MB) – danach wird das Update geprüft."
})
TRANSLATIONS["en"].update({
    "updates.title": "Application updates",
    "updates.startup": "Updates are checked in the background at startup.",
    "updates.check": "Check for updates",
    "updates.install": "Download and install update",
    "updates.model_install": "Download and install local AI model",
    "updates.initial": "First installation: download the local AI model once. Future app updates keep it.",
    "updates.rollback": "The last update failed and the previous version was restored. You can retry the update.",
    "updates.legacy": "Automatic updates are available in the new Windows installation package. Replace this version manually once.",
    "updates.offline": "Update checks are unavailable. Please try again later.",
    "updates.error_code": "Error code: {code} (copy for troubleshooting)",
    "updates.model_choice_required": "Karrierekrake doesn't pick a model automatically on this device. Choose a model under “Günther die Krake” in Settings and download it there.",
    "updates.no_model_fits": "None of the models fits this device's memory. Your current version is preserved.",
    "updates.model_not_selectable": "The selected model doesn't fit this device. Choose a different model under “Günther die Krake” in Settings.",
    "updates.failure": "Update failed. Check your connection, free space and write permissions. Your current version is preserved.",
    "updates.checking": "Checking for updates …",
    "updates.notice": "Update available – open Settings",
    "updates.model_notice": "Set up local AI processing – open Settings",
    "updates.model_missing": "Download the local AI model once to process CVs and cover letters locally.",
    "updates.current": "You are using the current version.",
    "updates.confirm_title": "Install update",
    "updates.confirm": "The update will download, then Karrierekrake will close and restart. Save any open changes first. Continue?",
    "updates.downloading": "Downloading and verifying update …",
    "updates.launch_failed": "The installer could not start. Your current version is preserved.",
    "updates.restarting": "Update verified. Closing Karrierekrake to install …",
    "updates.version": "Installed version: {version}",
    "updates.development": "Development version",
    "updates.available": "New version available. Download: {megabytes} MB. Unchanged components are retained.",
    "updates.progress": "Download: {percent}% ({done} / {total} MB) – verification follows."
})


class TranslationService:
    """Simple dictionary-based i18n with live listeners."""

    def __init__(self, language: str = "de") -> None:
        self._language = language if language in TRANSLATIONS else "de"
        self._listeners: list[Callable[[], None]] = []

    @property
    def language(self) -> str:
        return self._language

    def set_language(self, language: str) -> None:
        lang = language if language in TRANSLATIONS else "de"
        if lang == self._language:
            return
        self._language = lang
        for cb in list(self._listeners):
            try:
                cb()
            except Exception:
                pass

    def t(self, key: str, **kwargs: str) -> str:
        table = TRANSLATIONS.get(self._language) or TRANSLATIONS["de"]
        text = table.get(key) or TRANSLATIONS["de"].get(key) or key
        if kwargs:
            try:
                return text.format(**kwargs)
            except Exception:
                return text
        return text

    def register(self, callback: Callable[[], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def unregister(self, callback: Callable[[], None]) -> None:
        if callback in self._listeners:
            self._listeners.remove(callback)

    def has_key(self, key: str) -> bool:
        return key in TRANSLATIONS["de"] and key in TRANSLATIONS["en"]


# Device report (guenther.device_check): one line naming the model the setup
# wizard picks (wizard display name, fit statement only, no quality claim) and
# a neutral line for the bundled model (not a second recommendation).
TRANSLATIONS['de'].update({
    'device_report.fitting_model': 'Passendes Modell für dieses Gerät: {name}',
    'device_report.bundled_model': 'Mitgeliefertes Modell: {name}',
})
TRANSLATIONS['en'].update({
    'device_report.fitting_model': 'Model that fits this device: {name}',
    'device_report.bundled_model': 'Bundled model: {name}',
})

# Process-wide instance; language is set from config at startup.
i18n = TranslationService("de")


def tr(key: str, **kwargs: str) -> str:
    return i18n.t(key, **kwargs)


def de_en(de: str, en: str) -> str:
    """A short text given in both languages at the place it is used (for texts without a table key)."""
    return en if i18n.language == "en" else de


# Fixed names. Never a country code, never a resolver reason string.
_HOME_COUNTRY_NAMES = {
    "de": {
        "DE": "Deutschland",
        "AT": "Österreich",
        "CH": "Schweiz",
        "NL": "Niederlande",
        "BE": "Belgien",
    },
    "en": {
        "DE": "Germany",
        "AT": "Austria",
        "CH": "Switzerland",
        "NL": "Netherlands",
        "BE": "Belgium",
    },
}


def home_country_label(country_code: str) -> str:
    """Display name for a home country. Empty when the code is not in the map."""
    from core.geo_normalize import normalize_country_code

    cc = normalize_country_code(country_code) or ""
    table = _HOME_COUNTRY_NAMES.get(i18n.language) or _HOME_COUNTRY_NAMES["de"]
    return table.get(cc) or _HOME_COUNTRY_NAMES["de"].get(cc, "")


def escape_mnemonic(text: str) -> str:
    """Keep a literal "&" in widgets that treat it as a shortcut marker (QGroupBox titles)."""
    return (text or "").replace("&", "&&")


def tr_n(key: str, n: int, **kwargs: str) -> str:
    """Count-aware lookup: ``{key}.one`` for n == 1, else ``{key}.other``."""
    suffix = "one" if int(n) == 1 else "other"
    return i18n.t(f"{key}.{suffix}", n=str(n), **kwargs)


def install_qt_translator(app, lang: str) -> None:
    """Localize Qt's own standard buttons/dialog strings (best effort)."""
    from PySide6.QtCore import QLibraryInfo, QTranslator

    previous = getattr(app, "_karrierekrake_qt_translator", None)
    if previous is not None:
        app.removeTranslator(previous)
        app._karrierekrake_qt_translator = None
    translator = QTranslator(app)
    path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(f"qtbase_{lang}", path):
        app.installTranslator(translator)
        app._karrierekrake_qt_translator = translator


def tr_show_more_entries(n: int) -> str:
    """Hidden-experience label. One row uses the singular key."""
    if int(n) == 1:
        return tr("profile.show_more_entry")
    return tr("profile.show_more_entries", n=int(n))

TRANSLATIONS["de"].update({
    "calendar.connect_first": "Bitte zuerst einen Kalender in den Einstellungen verbinden.",
    "calendar.proposal_input": "Einladung oder gewünschte Termine mit Datum und Uhrzeit:",
    "calendar.choose_slot": "Freien Termin auswählen:",
    "calendar.no_slots": "Keine passenden freien Termine gefunden. Datum, Uhrzeit und Verfügbarkeit prüfen.",
    "calendar.write_after_approval": "Der Termin wird erst nach Freigabe im verbundenen Kalender angelegt.",
    "calendar.operation_failed": "Kalender konnte nicht geprüft oder aktualisiert werden. Verbindung prüfen und erneut versuchen.",
    "calendar.write_disabled": "Kalenderschreiben ist deaktiviert. In den Einstellungen freigeben.",
    "calendar.created": "Termin im verbundenen Kalender angelegt.",
    "lifecycle.no_reply_due": "Auf diese Nachricht ist keine Antwort nötig, zum Beispiel bei einer Eingangsbestätigung.",
    "lifecycle.attach_files": "Bitte diese Dateien beim Versand selbst anhängen",
})
TRANSLATIONS["en"].update({
    "calendar.connect_first": "Connect a calendar in Settings first.",
    "calendar.proposal_input": "Invitation or proposed dates including date and time:",
    "calendar.choose_slot": "Choose an available time:",
    "calendar.no_slots": "No suitable available times found. Check dates, times and availability.",
    "calendar.write_after_approval": "The event is created in your connected calendar only after approval.",
    "calendar.operation_failed": "The calendar could not be checked or updated. Check the connection and retry.",
    "calendar.write_disabled": "Calendar writing is disabled. Enable it in Settings.",
    "calendar.created": "Event created in the connected calendar.",
    "lifecycle.no_reply_due": "This message needs no reply, for example an acknowledgement of receipt.",
    "lifecycle.attach_files": "Please attach these files yourself when sending",
})

TRANSLATIONS["de"]["integrations.connection_failed"] = "Verbindung fehlgeschlagen. Bitte Serveradresse, Zugangsdaten, Berechtigungen und Netzwerk prüfen."
TRANSLATIONS["en"]["integrations.connection_failed"] = "Connection failed. Check the server address, credentials, permissions and network."


TRANSLATIONS["de"].update({
    "search.subtitle": "Passende Jobs anhand deines Lebenslaufs finden. Einen Wunschberuf kannst du optional angeben.",
    "search.roles_skills": "Was möchtest du finden?",
    "search.roles_optional": "Wunschberuf (optional)",
    "search.terms_placeholder": "Optional – mehrere Begriffe mit Komma trennen",
    "search.advanced": "Weitere Filter (optional)",
})
TRANSLATIONS["en"].update({
    "search.subtitle": "Find suitable jobs based on your CV. A preferred job title is optional.",
    "search.roles_skills": "What would you like to find?",
    "search.roles_optional": "Preferred role (optional)",
    "search.terms_placeholder": "Optional – separate multiple terms with commas",
    "search.advanced": "More filters (optional)",
})

TRANSLATIONS["de"].update({
    "integrations.gmail_app_password": "Google hat die Anmeldung abgelehnt. Für diese IMAP-Verbindung brauchst du ein Google-App-Passwort (16 Zeichen), nicht dein normales Google-Passwort. Aktiviere die Bestätigung in zwei Schritten und erstelle ein App-Passwort in deinem Google-Konto.",
    "integrations.imap_auth_failed": "Das Postfach hat die Anmeldung abgelehnt. Prüfe die E-Mail-Adresse und das App-/E-Mail-Programm-Passwort. Bei WEB.DE muss IMAP aktiviert sein; T-Online benötigt ein separates Passwort für E-Mail-Programme.",
    "integrations.imap_timeout": "Der Mailserver antwortet nicht rechtzeitig. Prüfe die Internetverbindung und versuche es erneut.",
    "integrations.imap_network_failed": "Der Mailserver ist nicht erreichbar. Prüfe Internetverbindung, Firewall und Serveradresse.",
    "integrations.imap_tls_failed": "Die sichere Verbindung zum Mailserver ist fehlgeschlagen. Prüfe Systemdatum und Zertifikate.",
    "integrations.imap_incomplete": "E-Mail-Adresse oder Zugangsdaten fehlen. Fülle die Anmeldung vollständig aus.",
    "integrations.outlook_reconnect": "Die Outlook-Anmeldung ist abgelaufen. Verbinde dein Postfach erneut.",
})
TRANSLATIONS["en"].update({
    "integrations.gmail_app_password": "Google rejected sign-in. IMAP requires a 16-character Google app password, rather than your regular password. Enable two-step verification and create an app password in your Google account.",
    "integrations.imap_auth_failed": "Sign-in was rejected. Check your email address and app password. WEB.DE requires IMAP to be enabled; T-Online requires a separate email-program password.",
    "integrations.imap_timeout": "The mail server timed out. Check your internet connection and try again.",
    "integrations.imap_network_failed": "The mail server is unreachable. Check your connection, firewall and server address.",
    "integrations.imap_tls_failed": "The secure connection failed. Check the system date and certificates.",
    "integrations.imap_incomplete": "Your email address or credentials are missing. Complete the sign-in fields.",
    "integrations.outlook_reconnect": "Your Outlook sign-in expired. Reconnect your mailbox.",
})

TRANSLATIONS["de"]["search.active_filters"] = " · {count} aktiv"
TRANSLATIONS["en"]["search.active_filters"] = " · {count} active"

TRANSLATIONS["de"].update({
    "updates.native_ready": "Neue Versionen werden automatisch geprüft. Ein Update ersetzt das Programmpaket; deine Daten bleiben im Benutzerordner.",
    "updates.native_available": "Eine neue Version ist verfügbar. Nach geprüftem Download wird die App aktualisiert und neu gestartet.",
    "updates.native_download": "Update herunterladen",
})
TRANSLATIONS["en"].update({
    "updates.native_ready": "New versions are checked automatically. Replace the application package to update; your data stays in your user folder.",
    "updates.native_available": "A new version is available. The verified download will update and restart the app.",
    "updates.native_download": "Download update",
})

TRANSLATIONS['de'].update({'setup.model.title': '1 · Lokale KI',
 'setup.model.body': 'Die lokale KI liest deinen Lebenslauf und hilft beim Schreiben. Lade das '
                     'Modell hier herunter. Du kannst die Einrichtung auch ohne KI fortsetzen.',
 'setup.accounts.title': '4 · E-Mail und Kalender',
 'setup.accounts.body': 'Verbinde dein Postfach zum lokalen Sortieren und deinen Kalender für '
                        'freie Termine. Gmail verwendet ein App-Passwort. Wenn dein Konto das '
                        'nicht erlaubt, kannst du später EML/MBOX-Dateien importieren. Alle '
                        'Verbindungen sind optional.',
 'setup.accounts.mail': 'Postfach verbinden · Gmail, Outlook und andere',
 'setup.accounts.calendar': 'Kalender verbinden oder importieren',
 'setup.accounts.status': 'Postfach: {mail}\nKalender: {calendar}',
 'setup.accounts.checking': 'Verbindung wird geprüft … Du kannst den Helfer jederzeit schließen.',
 'setup.browser.title': '5 · Browser-Komponente',
 'setup.browser.body': 'Einige Stellenquellen brauchen die Browser-Komponente. Prüfe sie hier und '
                       'installiere sie bei Bedarf. Du kannst diesen Schritt überspringen.',
 'setup.browser.unchecked': 'Noch nicht geprüft',
 'setup.browser.check': 'Browser prüfen',
 'setup.browser.install': 'Browser-Komponente installieren',
 'setup.browser.busy': 'Browser-Komponente wird bearbeitet …',
 'setup.finish': 'Einrichtung abschließen',
 'setup.ready': 'bereit',
 'setup.pending': 'noch offen',
 'setup.summary': 'Lokale KI: {model}\n'
                  'Lebenslauf: {cv}\n'
                  'Suchort: {location}\n'
                  'Postfach: {mail}\n'
                  'Kalender: {calendar}\n'
                  'Browser: {browser}\n'
                  '\n'
                  'Offene Schritte kannst du später über Einstellungen → Einrichtung fortsetzen '
                  'erledigen.',
 'wizard.step_cv_title': '2 · Lebenslauf und Profil',
 'wizard.step_prefs_title': '3 · Stellensuche',
 'wizard.step_ready_title': '6 · Prüfen und abschließen'})

TRANSLATIONS['en'].update({'setup.model.title': '1 · Local AI',
 'setup.model.body': 'Local AI reads your CV and helps with writing. Download the model here. You '
                     'can continue setup without AI.',
 'setup.accounts.title': '4 · Mail and calendar',
 'setup.accounts.body': 'Connect your mailbox for local sorting and your calendar for '
                        'availability. Gmail uses an app password. If your account does not allow '
                        'this, you can import EML/MBOX files later. All connections are optional.',
 'setup.accounts.mail': 'Connect mailbox · Gmail, Outlook and others',
 'setup.accounts.calendar': 'Connect or import calendar',
 'setup.accounts.status': 'Mailbox: {mail}\nCalendar: {calendar}',
 'setup.accounts.checking': 'Checking connection … You can close setup at any time.',
 'setup.browser.title': '5 · Browser component',
 'setup.browser.body': 'Some job sources need the browser component. Check it here and install if '
                       'needed. You can skip this step.',
 'setup.browser.unchecked': 'Not checked yet',
 'setup.browser.check': 'Check browser',
 'setup.browser.install': 'Install browser component',
 'setup.browser.busy': 'Working on browser component …',
 'setup.finish': 'Finish setup',
 'setup.ready': 'ready',
 'setup.pending': 'pending',
 'setup.summary': 'Local AI: {model}\n'
                  'CV: {cv}\n'
                  'Search location: {location}\n'
                  'Mailbox: {mail}\n'
                  'Calendar: {calendar}\n'
                  'Browser: {browser}\n'
                  '\n'
                  'Complete pending steps later under Settings → Continue setup.',
 'wizard.step_cv_title': '2 · CV and profile',
 'wizard.step_prefs_title': '3 · Job search',
 'wizard.step_ready_title': '6 · Review and finish'})

TRANSLATIONS['de'].update({'setup.back': 'Zurück',
 'setup.next': 'Weiter',
 'setup.model.card': 'Lokale KI herunterladen',
 'settings.guenther': 'Lokale KI',
 'settings.guenther_model.sole': 'Lokale KI (separater Download)',
 'settings.guenther_writer_unavailable': 'Lokale KI fehlt. Lade das Modell oben im '
                                         'Download-Bereich herunter.',
 'updates.legacy': 'In dieser Installation steht der Modell-Download nicht zur Verfügung. '
                   'Installiere das aktuelle Karrierekrake-Paket für dein Betriebssystem manuell.'})

TRANSLATIONS['en'].update({'setup.back': 'Back',
 'setup.next': 'Next',
 'setup.model.card': 'Download local AI',
 'settings.guenther': 'Local AI',
 'settings.guenther_model.sole': 'Local AI (separate download)',
 'settings.guenther_writer_unavailable': 'Local AI is missing. Download the model in the download '
                                         'section above.',
 'updates.legacy': 'Model download is unavailable in this installation. Install the current '
                   'Karrierekrake package for your operating system.'})

TRANSLATIONS['de'].update({
    'setup.model.body': 'Karrierekrake prüft kurz dein Gerät und empfiehlt eine passende lokale KI. Mit einem Klick wird sie heruntergeladen und getestet. Deine Daten bleiben auf diesem Gerät.',
    'setup.model.specs': '{ram} GB RAM · {free} GB frei · {cores} CPU-Kerne',
    'setup.model.recommended': 'Empfohlen: {name}\nDownload: {size} GB. Die Empfehlung berücksichtigt RAM, CPU und freien Speicher.',
    'setup.model.download': 'Empfohlenes Modell herunterladen',
    'setup.model.recheck': 'Gerät erneut prüfen',
    'setup.model.retry': 'Erneut versuchen',
    'setup.model.optional': 'Nach dem Download prüfen wir, ob das Modell auf deinem Gerät geladen werden kann. Du kannst die KI auch später einrichten.',
    'setup.model.insufficient': 'Aktuell ist zu wenig RAM oder Speicherplatz frei. Schließe andere Programme oder schaffe Platz und prüfe erneut. Du kannst die Einrichtung ohne KI fortsetzen.',
    'setup.model.specs_failed': 'Das Gerät konnte nicht geprüft werden. Öffne die Einrichtung später erneut.',
    'setup.model.downloading': 'Modell wird heruntergeladen …',
    'setup.model.verifying': 'Download wird geprüft …',
    'setup.model.testing': 'Modell wird auf deinem Gerät getestet …',
    'setup.model.ready': '{name} ist geprüft und einsatzbereit. Du kannst mit der Einrichtung fortfahren.',
    'setup.model.failed': 'Der Download konnte nicht abgeschlossen werden. Prüfe Internetverbindung und Speicherplatz und versuche es erneut.',
    'setup.model.probe_failed': 'Das Modell konnte auf diesem Gerät nicht geladen werden. Es wurde nicht aktiviert. Du kannst erneut versuchen oder die Einrichtung ohne KI fortsetzen.',
    'setup.model.probe_busy': 'Die lokale KI wird gerade an anderer Stelle in Karrierekrake benutzt, zum Beispiel beim Einlesen eines Lebenslaufs. Warte einen Moment und versuche es dann erneut.',
    'setup.model.cancelling': 'Abbruch wird ausgeführt …',
    'setup.model.cancelled': 'Download abgebrochen. Du kannst ihn später fortsetzen.',
})
TRANSLATIONS['en'].update({
    'setup.model.body': 'Karrierekrake briefly checks your device and recommends suitable local AI. One click downloads and tests it. Your data stays on this device.',
    'setup.model.specs': '{ram} GB RAM · {free} GB available · {cores} CPU cores',
    'setup.model.recommended': 'Recommended: {name}\nDownload: {size} GB. The recommendation considers RAM, CPU and free disk space.',
    'setup.model.download': 'Download recommended model',
    'setup.model.recheck': 'Check device again',
    'setup.model.retry': 'Try again',
    'setup.model.optional': 'After downloading, we test whether the model loads on your device. You can also set up AI later.',
    'setup.model.insufficient': 'Not enough RAM or disk space is currently available. Close other programs or free some space, then check again. You can continue setup without AI.',
    'setup.model.specs_failed': 'The device check failed. Please reopen setup later.',
    'setup.model.downloading': 'Downloading model …',
    'setup.model.verifying': 'Verifying download …',
    'setup.model.testing': 'Testing model on your device …',
    'setup.model.ready': '{name} is verified and ready. You can continue setup.',
    'setup.model.failed': 'Download could not finish. Check your connection and disk space, then try again.',
    'setup.model.probe_failed': 'The model could not load on this device and was not activated. Retry or continue setup without AI.',
    'setup.model.probe_busy': 'The local AI is in use elsewhere in Karrierekrake, for example while reading a CV. Wait a moment and try again.',
    'setup.model.cancelling': 'Cancelling …',
    'setup.model.cancelled': 'Download cancelled. You can resume it later.',
})
TRANSLATIONS['de']['updates.legacy'] = 'Programmupdates musst du in dieser Installation manuell installieren. Die lokale KI kannst du im Einrichtungsassistenten oder im Bereich „Lokale KI“ herunterladen.'
TRANSLATIONS['en']['updates.legacy'] = 'App updates are unavailable in this installation. Download local AI through setup or the Local AI section.'

TRANSLATIONS['de'].update({
    'setup.model.retrying': 'Die Verbindung wurde unterbrochen. Der Download wird automatisch fortgesetzt …',
    'setup.model.failed': 'Der Modell-Download ist fehlgeschlagen. Fehlercode: download_failed. Bereits geladene Daten bleiben für einen erneuten Versuch erhalten.',
    'setup.model.error.timeout': 'Der Modellserver hat nicht rechtzeitig geantwortet (connection_timeout). Versuche es erneut; der Download wird fortgesetzt.',
    'setup.model.error.interrupted': 'Die Verbindung zum Modellserver wurde unterbrochen (connection_interrupted). Versuche es erneut; der Download wird fortgesetzt.',
    'setup.model.error.dns': 'Der Modellserver konnte nicht gefunden werden (dns_failed). Prüfe Verbindung, DNS oder VPN und versuche es erneut.',
    'setup.model.error.tls': 'Die sichere Verbindung zum Modellserver konnte nicht geprüft werden (tls_failed). Prüfe Datum/Uhrzeit und HTTPS-Filter von Antivirus oder Proxy.',
    'setup.model.error.disk': 'Auf dem Laufwerk für die Modelle ist zu wenig Speicherplatz frei (insufficient_disk). Schaffe Platz und versuche es erneut.',
    'setup.model.error.checksum': 'Die heruntergeladene Datei ist beschädigt (checksum_mismatch). Sie wurde verworfen. Starte den Download erneut.',
    'setup.model.error.response': 'Der Modellserver hat eine ungültige Download-Antwort geliefert (invalid_download_response). Versuche es später erneut.',
    'setup.model.error.http': 'Der Modellserver hat den Download mit HTTP {status} abgelehnt. Versuche es später erneut; bei HTTP 401/403 prüfe auch Proxy oder Netzwerkfilter.',
})
TRANSLATIONS['en'].update({
    'setup.model.retrying': 'The connection was interrupted. Resuming the download automatically …',
    'setup.model.failed': 'Model download failed. Error code: download_failed. Downloaded data is retained for another attempt.',
    'setup.model.error.timeout': 'The model server did not respond in time (connection_timeout). Retry to resume the download.',
    'setup.model.error.interrupted': 'The connection to the model server was interrupted (connection_interrupted). Retry to resume the download.',
    'setup.model.error.dns': 'The model server could not be found (dns_failed). Check your connection, DNS or VPN, then retry.',
    'setup.model.error.tls': 'The secure connection to the model server could not be verified (tls_failed). Check date/time and antivirus or proxy HTTPS filtering.',
    'setup.model.error.disk': 'The model drive has insufficient disk space (insufficient_disk). Free some space and retry.',
    'setup.model.error.checksum': 'The downloaded file is corrupt (checksum_mismatch) and was discarded. Start the download again.',
    'setup.model.error.response': 'The model server returned an invalid download response (invalid_download_response). Retry later.',
    'setup.model.error.http': 'The model server rejected the download with HTTP {status}. Retry later; for HTTP 401/403 also check proxy or network filters.',
})
TRANSLATIONS['de'].update({
    'logs.event.model_failed': 'Der KI-Modell-Download oder Ladetest ist fehlgeschlagen. Die genaue Ursache steht unten.',
    'logs.event.model_installed': 'Das KI-Modell wurde heruntergeladen und die Prüfsumme bestätigt.',
})
TRANSLATIONS['en'].update({
    'logs.event.model_failed': 'AI model download or load test failed. See the exact cause below.',
    'logs.event.model_installed': 'AI model download completed and its checksum was verified.',
})


# PR144: shared by the setup wizard and the device report (guenther.device_check).
TRANSLATIONS['de'].update({'setup.model.warning.low_free_ram':
    'Gerade ist wenig Arbeitsspeicher frei. Schließe andere Programme, damit die KI flüssiger läuft.'})
TRANSLATIONS['en'].update({'setup.model.warning.low_free_ram':
    'Little memory is free right now. Close other programs so the AI runs more smoothly.'})

# Model setup (PR144 designer pass): plain-language errors, code shown as a
# secondary line, manual model choice with locked unfit models, no-fit state.
# No technical jargon ("RAM", "Peak", DNS, HTTP) in visible sentences.
TRANSLATIONS['de'].update({
    'setup.model.specs': 'Dein Gerät: {ram} GB Arbeitsspeicher ({free} GB davon frei) · {disk} GB Speicherplatz frei · {cores} Prozessorkerne',
    'setup.model.recommended': 'Empfohlen: {name} ({size} GB Download)',
    'setup.model.preselected': 'Vorausgewählt: {name} ({size} GB Download)',
    'setup.model.choice_label': 'KI-Modell',
    'setup.model.choice_a11y': 'KI-Modell auswählen',
    'setup.model.item': '{name} – {size} GB',
    'setup.model.item_recommended': '{name} – {size} GB – empfohlen',
    'setup.model.item_unverified': '{name} – {size} GB – auf diesem Gerät noch nicht gemessen',
    'setup.model.item_locked_suffix': ' · gesperrt: {reason}',
    'setup.model.block.ram_too_small': 'zu wenig Arbeitsspeicher',
    'setup.model.block.low_free_ram': 'zu wenig freier Arbeitsspeicher',
    'setup.model.block.disk_too_small': 'zu wenig freier Speicherplatz',
    'setup.model.block.not_released': 'für dieses Gerät nicht freigegeben',
    'setup.model.blocked_note': 'Passt nicht zu diesem Gerät: {reason}. Wähle ein anderes Modell oder prüfe das Gerät erneut.',
    'setup.model.blocked_note_low_free_ram': 'Gerade ist zu wenig Arbeitsspeicher frei. Schließe andere Programme und prüfe das Gerät dann erneut. Oder wähle ein anderes Modell.',
    'setup.model.free_ram_hint': 'Die ausgegrauten, größeren Modelle sind gesperrt, weil gerade zu wenig Arbeitsspeicher frei ist. Schließe andere Programme und prüfe das Gerät dann erneut, wenn du eines davon nutzen willst.',
    'setup.model.blocked_button': 'Passt nicht zu diesem Gerät',
    'setup.model.blocked_a11y': 'Herunterladen nicht möglich. Passt nicht zu diesem Gerät: {reason}',
    'setup.model.unverified_note': 'Für dieses Gerät noch nicht gemessen. Die KI kann langsam sein.',
    'setup.model.download_selected': 'Ausgewähltes Modell herunterladen',
    'setup.model.download_unavailable': 'Herunterladen nicht möglich: Gerät nicht geprüft',
    'setup.model.reverify': 'Modell erneut prüfen',
    # Settings context: no wizard wording ("mit der Einrichtung fortfahren").
    'setup.model.ready_settings': 'Aktives Modell: {name}. Es ist geprüft und einsatzbereit.',
    'setup.model.can_switch': 'Du kannst ein anderes Modell auswählen.',
    'setup.model.recheck': 'Gerät erneut prüfen',
    'setup.model.recheck_same': 'Erneut geprüft: Das Ergebnis ist unverändert.',
    'setup.model.retry': 'Erneut versuchen',
    'setup.model.retry_a11y': 'Erneut versuchen – Download fehlgeschlagen',
    'setup.model.cancel_a11y': 'Download abbrechen',
    'setup.model.progress_a11y': 'Fortschritt des Modell-Downloads',
    'setup.model.no_fit': 'Kein Modell passt zu diesem Gerät.',
    'setup.model.no_fit.ram_too_small': 'Dein Gerät hat zu wenig Arbeitsspeicher für die lokale KI. Schließe andere Programme und prüfe erneut.',
    'setup.model.no_fit.disk_too_small': 'Auf deinem Gerät ist zu wenig Speicherplatz frei. Schaffe Platz und prüfe erneut.',
    'setup.model.continue_without_ai_wizard': 'Du kannst die Einrichtung ohne KI mit „Weiter“ fortsetzen und die KI später in den Einstellungen einrichten.',
    'setup.model.continue_without_ai': 'Du kannst Karrierekrake ohne lokale KI weiter nutzen und sie später hier einrichten.',
    'setup.model.specs_failed': 'Das Gerät konnte gerade nicht geprüft werden. Prüfe es erneut.',
    'setup.model.warning.slow_cpu': 'Dein Prozessor ist eher langsam. Die KI kann lange für Antworten brauchen.',
    'setup.model.busy_hint_wizard': '„Weiter“ ist während des Downloads gesperrt. Mit „Download abbrechen“ kannst du ohne KI fortfahren; der Download lässt sich später fortsetzen.',
    'setup.model.busy_hint': 'Mit „Download abbrechen“ stoppst du den Download; er lässt sich später fortsetzen.',
    'setup.model.cancel_download': 'Download abbrechen',
    'setup.model.override': 'Trotzdem installieren …',
    'setup.model.override_title': 'Modell trotzdem installieren?',
    'setup.model.override_confirm': 'Trotzdem installieren',
    'setup.model.override_cancel': 'Nicht installieren',
    'setup.model.override_body': '{name} passt laut Gerätecheck nicht zu diesem Gerät: {reason}. Die KI kann sehr langsam sein oder gar nicht starten. Trotzdem herunterladen und installieren?',
    'setup.model.error_code': 'Fehlercode: {code}',
    'setup.model.choose_placeholder': 'Modell auswählen …',
    'setup.model.choose_hint': 'Wähle das Modell aus, um es herunterzuladen.',
    'setup.model.item_installed_suffix': ' – installiert',
    'setup.model.choose_first': 'Herunterladen nicht möglich: Erst ein Modell auswählen',
    'setup.model.choose_first_message': 'Bitte wähle zuerst ein Modell aus der Liste.',
    'setup.model.failed': 'Der Download konnte nicht abgeschlossen werden. Prüfe Internetverbindung und Speicherplatz und versuche es erneut.',
    'setup.model.error.timeout': 'Der Download-Server antwortet gerade nicht. Prüfe deine Internetverbindung und versuche es erneut.',
    'setup.model.error.interrupted': 'Die Verbindung ist abgebrochen. Prüfe deine Internetverbindung und versuche es erneut.',
    'setup.model.error.size': 'Die heruntergeladene Datei hat nicht die erwartete Größe und wurde verworfen. Versuche es später erneut. In einem Firmen- oder Schulnetz hilft oft ein anderes Netz.',
    'setup.model.error.dns': 'Der Download-Server ist nicht erreichbar. Prüfe, ob du mit dem Internet verbunden bist. Nutzt du ein VPN oder ein Firmennetz, versuche es ohne oder frage deine IT.',
    'setup.model.error.tls': 'Die sichere Verbindung zum Download-Server kam nicht zustande. Prüfe deine Internetverbindung oder versuche es später erneut. In einem Firmennetz frage deine IT.',
    'setup.model.error.disk': 'Auf deinem Computer ist nicht genug Speicherplatz frei. Lösche nicht benötigte Dateien und versuche es erneut.',
    'setup.model.error.permission': 'Dein Computer hat Karrierekrake den Zugriff verweigert, deshalb konnte das Modell nicht gespeichert werden. Starte Karrierekrake neu und versuche es erneut. Wenn es wieder passiert, frag jemanden, der deinen Computer betreut.',
    'setup.model.error.checksum': 'Die heruntergeladene Datei war beschädigt und wurde gelöscht. Lade sie bitte erneut herunter.',
    'setup.model.error.response': 'Der Download-Server hat unerwartet geantwortet. Versuche es in ein paar Minuten erneut.',
    'setup.model.error.http': 'Der Download-Server hat den Download abgelehnt. Versuche es später erneut. In Firmen- oder Schulnetzen kann ein Netzwerkfilter die Ursache sein.',
    'setup.model.error.http_416': 'Der Download konnte nicht fortgesetzt werden. Versuche es erneut. Falls nötig, beginnt der Download dabei von vorne. Klappt es dann immer noch nicht, versuche es später noch einmal.',
    'setup.model.error.activation': 'Das Modell wurde heruntergeladen, konnte aber nicht eingeschaltet werden. Versuche es erneut.',
})
TRANSLATIONS['en'].update({
    'setup.model.specs': 'Your device: {ram} GB memory ({free} GB free) · {disk} GB disk space free · {cores} processor cores',
    'setup.model.recommended': 'Recommended: {name} ({size} GB download)',
    'setup.model.preselected': 'Preselected: {name} ({size} GB download)',
    'setup.model.choice_label': 'AI model',
    'setup.model.choice_a11y': 'Choose AI model',
    'setup.model.item': '{name} – {size} GB',
    'setup.model.item_recommended': '{name} – {size} GB – recommended',
    'setup.model.item_unverified': '{name} – {size} GB – not yet measured on this device',
    'setup.model.item_locked_suffix': ' · locked: {reason}',
    'setup.model.block.ram_too_small': 'not enough memory',
    'setup.model.block.low_free_ram': 'not enough free memory',
    'setup.model.block.disk_too_small': 'not enough free disk space',
    'setup.model.block.not_released': 'not released for this device',
    'setup.model.blocked_note': "Doesn't fit this device: {reason}. Choose another model or check the device again.",
    'setup.model.blocked_note_low_free_ram': 'Not enough memory is free right now. Close other programs and then check the device again. Or choose another model.',
    'setup.model.free_ram_hint': 'The greyed-out larger models are locked because not enough memory is free right now. Close other programs and then check the device again if you want to use one of them.',
    'setup.model.blocked_button': "Doesn't fit this device",
    'setup.model.blocked_a11y': "Download not possible. Doesn't fit this device: {reason}",
    'setup.model.unverified_note': 'Not yet measured for this device. The AI may be slow.',
    'setup.model.download_selected': 'Download selected model',
    'setup.model.download_unavailable': 'Download not possible: device not checked',
    'setup.model.reverify': 'Check model again',
    # Settings context: no wizard wording ("continue setup").
    'setup.model.ready_settings': 'Active model: {name}. It is verified and ready.',
    'setup.model.can_switch': 'You can choose a different model.',
    'setup.model.recheck': 'Check device again',
    'setup.model.recheck_same': 'Checked again: the result is unchanged.',
    'setup.model.retry': 'Try again',
    'setup.model.retry_a11y': 'Try again – download failed',
    'setup.model.cancel_a11y': 'Cancel download',
    'setup.model.progress_a11y': 'Model download progress',
    'setup.model.no_fit': 'No model fits this device.',
    'setup.model.no_fit.ram_too_small': 'Your device does not have enough memory for local AI. Close other programs and check again.',
    'setup.model.no_fit.disk_too_small': 'Not enough disk space is free on your device. Free some space and check again.',
    'setup.model.continue_without_ai_wizard': 'You can continue setup without AI using "Next" and set up AI later in Settings.',
    'setup.model.continue_without_ai': 'You can keep using Karrierekrake without local AI and set it up here later.',
    'setup.model.specs_failed': 'The device could not be checked right now. Check it again.',
    'setup.model.warning.slow_cpu': 'Your processor is rather slow. The AI may take a long time to answer.',
    'setup.model.busy_hint_wizard': '"Next" is locked while downloading. Use "Cancel download" to continue without AI; the download can be resumed later.',
    'setup.model.busy_hint': 'Use "Cancel download" to stop the download; it can be resumed later.',
    'setup.model.cancel_download': 'Cancel download',
    'setup.model.override': 'Install anyway …',
    'setup.model.override_title': 'Install model anyway?',
    'setup.model.override_confirm': 'Install anyway',
    'setup.model.override_cancel': "Don't install",
    'setup.model.override_body': "According to the device check, {name} doesn't fit this device: {reason}. The AI may be very slow or not start at all. Download and install anyway?",
    'setup.model.error_code': 'Error code: {code}',
    'setup.model.choose_placeholder': 'Choose a model …',
    'setup.model.choose_hint': 'Choose the model to download it.',
    'setup.model.item_installed_suffix': ' – installed',
    'setup.model.choose_first': 'Download not possible: choose a model first',
    'setup.model.choose_first_message': 'Please choose a model from the list first.',
    'setup.model.failed': 'The download could not finish. Check your internet connection and disk space, then try again.',
    'setup.model.error.timeout': 'The download server is not responding right now. Check your internet connection and try again.',
    'setup.model.error.interrupted': 'The connection dropped. Check your internet connection and try again.',
    'setup.model.error.size': 'The downloaded file did not have the expected size and was discarded. Try again later. On a company or school network, another network often helps.',
    'setup.model.error.dns': 'The download server cannot be reached. Check that you are connected to the internet. If you use a VPN or company network, try without it or ask your IT.',
    'setup.model.error.tls': 'The secure connection to the download server could not be established. Check your internet connection or try again later. On a company network, ask your IT.',
    'setup.model.error.disk': 'Not enough disk space is free on your computer. Delete files you do not need and try again.',
    'setup.model.error.permission': 'Your computer denied Karrierekrake access, so the model could not be saved. Restart Karrierekrake and try again. If it happens again, ask the person who looks after your computer.',
    'setup.model.error.checksum': 'The downloaded file was damaged and has been deleted. Please download it again.',
    'setup.model.error.response': 'The download server answered unexpectedly. Try again in a few minutes.',
    'setup.model.error.http': 'The download server refused the download. Try again later. In company or school networks a network filter may be the cause.',
    'setup.model.error.http_416': 'The download could not be continued. Try again. If needed, the download starts over from the beginning. If it still does not work, try again later.',
    'setup.model.error.activation': 'The model was downloaded but could not be switched on. Try again.',
})
