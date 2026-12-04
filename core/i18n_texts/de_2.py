"""Oberflächentexte DE (Teil 2); zusammengesetzt in desktop/i18n.py."""

TEXTS: dict[str, str] = {
        "settings.source_linkedin_hint": (
            "LinkedIn: begrenzte Gäste-Suche. Timeouts werden angezeigt — "
            "keine Zugangsumgehung."
        ),
        "privacy.delete_mail": "Mail-Cache löschen",
        "privacy.delete_calendar": "Kalender-Cache löschen",
        "privacy.delete_logs": "Logs löschen",
        "privacy.delete_all": "ALLE lokalen Daten löschen",
        "privacy.action_ok": "Erledigt und verifiziert.",
        "privacy.action_failed": "Aktion fehlgeschlagen oder nicht verifiziert.",
        "cv_import.title": "Profil aus Lebenslauf",
        "cv_import.intro": "Erkannte Angaben prüfen. Empfohlen: Profil aus CV ersetzen.",
        "cv_import.mode": "Import-Modus",
        "cv_import.mode_replace": "Profil aus CV ersetzen (empfohlen)",
        "cv_import.mode_merge": "Mit bestehendem Profil zusammenführen",
        "cv_import.mode_hint": "Ersetzen entfernt alte CV-Daten vor dem Übernehmen. Zusammenführen ergänzt ohne Duplikate.",
        "cv_import.detected": "Erkanntes Profil",
        "cv_import.personal": "Persönliche Daten",
        "cv_import.will_replace": "Wird ersetzt / aktualisiert",
        "cv_import.will_keep": "Bleibt erhalten",
        "cv_import.old_cv_quals": "Alte CV-Qualifikationen",
        "cv_import.keep_manual_quals": "Manuell eingetragene Qualifikationen",
        "cv_import.conflicts": "Konflikte (manuell vs. CV)",
        "cv_import.use_cv": "CV-Wert verwenden",
        "cv_import.keep_current": "Aktuellen Wert behalten",
        "cv_import.current": "Aktuell",
        "cv_import.apply": "Übernehmen",
        "cv_import.file": "Datei",
        "cv_import.none": "nichts erkannt",
        "cv_import.not_detected": "Im Dokument nicht gefunden",
        "cv_import.confidence": "Erkennungsstatus",
        "cv_import.review_items": "Zur Prüfung (unklar / umklassifiziert)",
        "cv_import.read_error": "Konnte nicht gelesen werden:",
        "cv_import.parsing": "Lebenslauf wird gelesen … Die Oberfläche bleibt bedienbar.",
        "cv_import.ready": "Lebenslauf gelesen. Bitte prüfen und übernehmen.",
        "cv_import.retry": "Erneut versuchen",
        "cv_import.oom": (
            "Zu wenig Arbeitsspeicher. Die Eingaben bleiben erhalten. "
            "Es gibt keinen automatischen Neustart — bitte manuell erneut versuchen."
        ),
        "cv_import.timeout": (
            "Zeitüberschreitung beim Lesen. Die Eingaben bleiben erhalten. "
            "Bitte manuell erneut versuchen."
        ),
        "cv_import.cancelled": "Einlesen abgebrochen. Es wurde nichts übernommen.",
        "cv_import.cancel_btn": "Abbrechen",
        "cv_import.close": "Schließen",
        "cv_import.progress": "Lebenslauf wird eingelesen…",
        "cv_import.read_again": "Erneut einlesen",
        "cv_import.choose_other": "Andere Datei wählen",
        "cv_import.empty_title": "Nichts erkannt",
        "cv_import.empty_body": (
            "In dieser Datei wurden keine Profildaten erkannt. Es wurde nichts übernommen. "
            "Wähle eine andere Datei oder schließe den Dialog."
        ),
        "cv_import.error_memory_exceeded": (
            "Für diese Datei braucht das KI-Modell mehr Arbeitsspeicher, als Karrierekrake "
            "dafür nutzen darf. Es wurde nichts übernommen. "
            "Wähle ein kleineres Modell oder trage dein Profil selbst ein."
        ),
        "cv_import.error_memory_exceeded_no_smaller": (
            "Für diese Datei braucht das KI-Modell mehr Arbeitsspeicher, als Karrierekrake "
            "dafür nutzen darf. Es wurde nichts übernommen. Trage dein Profil selbst ein."
        ),
        "cv_import.error_memory_busy": (
            "Andere Programme belegen gerade viel Arbeitsspeicher. Es wurde nichts übernommen. "
            "Schließe einige Programme und versuche es dann erneut."
        ),
        "cv_import.choose_smaller_model": "Kleineres Modell wählen",
        "cv_import.enter_profile_manually": "Profil selbst eintragen",
        "cv_import.error_oom": (
            "Nicht genug Arbeitsspeicher, um diese Datei einzulesen. Es wurde nichts übernommen. "
            "Karrierekrake startet den Vorgang nicht automatisch neu."
        ),
        "cv_import.error_timeout": (
            "Das Einlesen hat zu lange gedauert und wurde abgebrochen. Es wurde nichts übernommen. "
            "Es wird nicht automatisch erneut versucht."
        ),
        "cv_import.error_generic": (
            "Die Datei konnte nicht gelesen werden. Pfad und Eingaben bleiben erhalten."
        ),
        "cv_import.error_model_missing": (
            "Das lokale Lebenslauf-Modell fehlt in dieser Installation. "
            "Bitte Karrierekrake neu installieren. Es wurde nichts übernommen."
        ),
        "cv_import.error_llama_missing": (
            "Die lokale Auswertung fehlt in dieser Installation. "
            "Bitte Karrierekrake neu installieren. Es wurde nichts übernommen."
        ),
        "cv_import.error_llm_unavailable": (
            "Die lokale Auswertung ist gerade nicht verfügbar. "
            "Bitte erneut versuchen oder Karrierekrake neu starten."
        ),
        "cv_import.error_docpick_missing": (
            "Die Lebenslauf-Auswertung fehlt in dieser Installation. "
            "Bitte Karrierekrake neu installieren."
        ),
        "cv_import.error_empty_file": (
            "Die Datei ist leer oder enthält keinen lesbaren Text. "
            "Bitte eine andere Datei wählen."
        ),
        "cv_import.error_unreadable": (
            "Die Datei konnte nicht als PDF oder Word-Dokument gelesen werden. "
            "Bitte eine andere Datei wählen."
        ),
        "cv_import.error_extract_failed": (
            "Der Lebenslauf konnte nicht zuverlässig ausgelesen werden. "
            "Bitte Felder manuell nachtragen. Es wurde nichts übernommen."
        ),
        "cv_import.error_unreliable": (
            "Ohne Namen und Kontakt ist das Ergebnis nicht verlässlich. "
            "Bitte Profil manuell ausfüllen. Es wurde nichts übernommen."
        ),
        "cv_import.error_incomplete": (
            "Sprachen, Kenntnisse, Software oder Weiterbildungen wurden nicht vollständig erkannt. "
            "Es wurde nichts übernommen. Bitte erneut versuchen oder manuell eintragen."
        ),
        "cv_import.empty": (
            "Im Dokument wurde nichts erkannt. Trag das Profil manuell ein "
            "oder lies die Datei erneut ein."
        ),
        "cv_import.manual_profile": "Profil manuell eintragen",
        "cv_import.pipeline": "Lebenslauf-Import",
        "cv_import.pipeline_det": "Auf diesem Gerät ausgewertet – der Lebenslauf wurde nicht ins Internet gesendet.",
        "cv_import.manual_hint": (
            "Bitte Felder manuell ergänzen. Es gibt keinen automatischen Ersatz-Import."
        ),
        "cv_import.needs_review": "Bitte Angaben prüfen und fehlende Felder manuell ergänzen.",
        "cv_import.extracting": "Lebenslauf wird ausgelesen…",
        "cv_import.extracting_hint": "Die Oberfläche bleibt bedienbar. Das Auslesen kann 1–2 Minuten dauern. Abbrechen schließt den Dialog; der Abbruch greift zwischen den Arbeitsschritten.",
        "cv_import.extract_done": "Auslesen abgeschlossen — bitte prüfen und übernehmen.",
        "cv_import.progress_preflight": "Lokale Auswertung wird geprüft…",
        "cv_import.progress_pdf": "PDF wird gelesen…",
        "cv_import.progress_model": "Lebenslauf wird ausgewertet…",
        "btn.reset_profile": "Profil zurücksetzen",
        "settings.general": "Allgemein",
        "settings.appearance": "Darstellung",
        "settings.search": "Suche",
        "settings.applications": "Bewerbungen",
        "settings.lifecycle": "Nach der Bewerbung",
        "settings.preferred_contact": "Bevorzugter Kontakt",
        "settings.phone_available": "Telefonische Erreichbarkeit anbieten",
        "settings.telephone_availability": "Telefon-Zeitfenster",
        "settings.working_hours": "Arbeitszeiten (Kalender)",
        "settings.follow_up_days": "Nachfassen nach (Tagen)",
        "settings.ghosted_days": "Ghosting-Hinweis nach (Tagen)",
        "settings.followup_enabled": "Nachfassen / Ghosting-Hinweise aktiv",
        "settings.followup_reminders_enabled": "Persistente Nachfass-Erinnerungen (kein Auto-Send)",
        "settings.email_draft_only": "Arbeitgeber-Mails nur als Entwurf (Standard)",
        "settings.allow_employer_email_send": "Echten Versand freigeben (nur mit Freigabe pro Mail)",
        "settings.guenther": "Günther die Krake",
        "settings.guenther_enabled": "Günther (immer aktiv, nur lokal)",
        "settings.guenther_model": "Schreibhilfe",
        "settings.guenther_model.sole": "Lokale Schreibhilfe (mitgeliefert)",
        "settings.guenther_model.phi_only": "Lokale Schreibhilfe (mitgeliefert)",
        "settings.guenther_model.auto": "Automatisch (lokale Schreibhilfe)",
        "settings.guenther_model.primary": "Empfohlen — lokale Schreibhilfe",
        "settings.guenther_model.light": "Entfernt — kein zweites Modell",
        "settings.guenther_model.legacy4b": "Entfernt — kein zweites Modell",
        "settings.guenther_model.standard": "Entfernt — kein zweites Modell",
        "settings.guenther_model.alt": "Empfohlen — lokale Schreibhilfe",
        "settings.guenther_hint": (
            "Günther ist immer aktiv und nutzt die mitgelieferte lokale Schreibhilfe "
            "(Anschreiben, E-Mails, Motivationstexte). "
            "Fehlt die Schreibhilfe: Funktion nicht verfügbar "
            "(kein stiller Ersatz). Günther schlägt vor — Karrierekrake entscheidet."
        ),
        "settings.guenther_writer_status_on": "Schreibhilfe: aktiv (lokal, mitgeliefert)",
        "settings.guenther_writer_status_off": "Schreibhilfe: aktiv (lokal, mitgeliefert)",
        "settings.guenther_writer_unavailable": (
            "Schreibhilfe: fehlt in dieser Installation — bitte neu installieren."
        ),
        "settings.cv_import_path_title": "Lebenslauf-Import",
        "settings.cv_import_path_body": (
            "Lebensläufe werden lokal und offline ausgewertet. "
            "Modell und Laufzeit sind in der Installation enthalten."
        ),
        "settings.cv_import_status_ready": "Lebenslauf-Import: bereit (lokal, offline)",
        "settings.cv_import_status_unavailable": (
            "Lebenslauf-Import: lokale Auswertung nicht verfügbar — "
            "bitte Karrierekrake neu installieren."
        ),
        "settings.local_llm_cv_parsing": "Lokale Lebenslauf-Auswertung (Diagnose-Schalter)",
        "settings.local_llm_cv_kill": (
            "wird die lokale Lebenslauf-Auswertung auf dieser Hardware gestrichen; "
            "der manuelle Profilimport bleibt möglich."
        ),
        "settings.local_llm_cv_escalation": (
            "Erster Eskalationsschritt: kleinere lokale Auswertung unter denselben "
            "Qualitäts-, RAM- und Laufzeit-Gates messen. Kein automatischer "
            "Ersatz und kein zweites Modell in diesem Schritt."
        ),
        "settings.local_llm_cv_disabled_hint": (
            "Der Lebenslauf-Import nutzt die mitgelieferte lokale Auswertung. "
            "Dieser Schalter steuert nur einen separaten Diagnose-/Benchmark-Pfad "
            "und ist hier deaktiviert."
        ),
        "settings.local_llm_cv_unavailable": (
            "Diagnose-Schalter nur über Umgebungsvariable "
            "KARRIEREKRAKE_LOCAL_LLM_CV_PARSING — nicht über die Oberfläche."
        ),
        "guenther.validator.unsupported_credential": (
            "Eine behauptete Qualifikation ist im Profil nicht belegt."
        ),
        "guenther.validator.writing_blocked_hard_requirement": (
            "Schreiben blockiert: formale Pflichtqualifikation fehlt im Profil."
        ),
        "guenther.validator.repair_exhausted": (
            "Nach begrenzten Korrekturversuchen bleibt der Vorschlag unsicher."
        ),
        "guenther.validator.empty_talking_points": (
            "Interview-Prep ohne nutzbare Talking Points trotz vorhandener Belege."
        ),
        "settings.automation": "Automation",
        "settings.browser": "Browser",
        "settings.language": "Sprache",
        "settings.theme": "Theme",
        "settings.theme.system": "System",
        "settings.theme.light": "Hell",
        "settings.theme.dark": "Dunkel",
        "settings.start_windows": "Mit Windows starten",
        "settings.minimize_tray": "Beim Schließen im Hintergrund (Infobereich) weiterlaufen",
        "shutdown.busy_title": "Karrierekrake führt gerade einen Vorgang aus.",
        "shutdown.busy_body": "Beim Beenden wird dieser Vorgang abgebrochen.",
        "shutdown.cancel": "Abbrechen",
        "shutdown.quit_anyway": "Karrierekrake beenden",
        "settings.mode": "Bewerbungsmodus",
        "settings.mode.search": "Nur Suche – nie bewerben",
        "settings.mode.review": "Vor Absenden prüfen",
        "settings.mode.auto": "Vollautomatisch (sichere Bewerbungen)",
        "settings.dry_run": "Dry Run (nie endgültig absenden)",
        "settings.sources": "Jobquellen",
        "settings.company_sites": "Unternehmensseiten",
        "settings.published_days": "Veröffentlichungsalter (Tage)",
        "settings.min_match_dash": "Min. Match Anzeige",
        "settings.search_mode": "Suchmodus",
        "settings.search_mode.discovery": "Profil-Entdeckung (Wunschberufe optional)",
        "settings.search_mode.explicit": "Explizite Wunschberufe",
        "settings.jobs_per_search": "Jobs pro Suche (pro Quelle)",
        "settings.jobs_per_search.max": "Max",
        "settings.max_distance": "Max. Fahrtstrecke (km)",
        "settings.auto_apply": "Auto-Apply",
        "settings.min_match_apply": "Min. Match Auto-Apply",
        "settings.max_per_run": "Max. Bewerbungen / Lauf",
        "settings.max_per_day": "Max. Bewerbungen / Tag",
        "settings.max_fail": "Max. Fehler / Lauf",
        "settings.delay": "Pause zwischen Bewerbungen (s)",
        "settings.auto_cover": "Automatische Anschreiben",
        "settings.auto_submit": "Automatisch absenden",
        "settings.run_auto": "Automatisch ausführen",
        "settings.schedule": "Zeitplan",
        "settings.interval": "Intervall (Stunden)",
        "settings.times": "Zeiten",
        "settings.paused": "Automation pausiert",
        "settings.schedule.on_login": "Bei Windows-Anmeldung",
        "settings.schedule.every": "Alle X Stunden",
        "settings.schedule.once": "Einmal täglich",
        "settings.schedule.twice": "Zweimal täglich",
        "settings.schedule.custom": "Benutzerdefinierte Zeiten",
        "settings.saved": "Gespeichert.",
        "settings.lang_restart": "Die Sprache wird nach einem Neustart vollständig übernommen.",
        "settings.no_source_status": "Noch kein Quellenstatus.",
        "settings.source_active": "Aktiv",
        "settings.source_ok_results": "OK mit Treffern",
        "settings.source_ok_empty": "OK aber leer",
        "settings.source_timeout": "Timeout",
        "settings.source_blocked": "Blockiert",
        "settings.source_parser": "Parser-Fehler",
        "settings.source_network": "Netzwerkfehler",
        "settings.source_rate": "Rate-Limit",
        "settings.source_placeholder": "Nicht verfügbar (kein Abruf)",
        "settings.source_cancelled": "Abgebrochen",
        "settings.source_error": "Fehler",
        "settings.source_login": "Login erforderlich",
        "settings.source_unavailable": "Nicht verfügbar",
        "settings.browser_ok": "Browser-Automatisierung: bereit",
        "settings.browser_missing": (
            "Browser-Automatisierung: noch nicht installiert (nur für das automatische "
            "Ausfüllen von Bewerbungen nötig – die Jobsuche funktioniert auch ohne)."
        ),
        "settings.browser_missing_body": (
            "Die Browser-Automatisierung ist noch nicht installiert. Du brauchst sie nur, "
            "wenn Karrierekrake Bewerbungsformulare für dich ausfüllen soll – Jobsuche "
            "und Übersicht funktionieren auch ohne.\n\n"
            "Die Installation ist ein einmaliger Download (danach offline nutzbar) nach:\n{path}"
        ),
        "settings.browser_install_now": "Jetzt installieren",
        "settings.browser_later": "Später",
        "settings.browser_installing": "Prüfung/Reparatur läuft…",
        "settings.browser_checking": "Browser-Komponente wird geprüft…",
        "settings.browser_repairing": "Browser-Komponente wird repariert…",
        "logs.refresh": "Aktualisieren",
        "logs.empty": "Noch keine Logs.",
        "msg.pipeline_running": "Es läuft bereits ein Auftrag.",
        "msg.automation_paused": "Automatisierung ist pausiert. Bitte fortsetzen, um zu suchen.",
        "msg.run_done": "Lauf abgeschlossen",
        "msg.run_cancelled": "Lauf abgebrochen",
        "msg.run_cancelled_body": "Die Suche wurde abgebrochen.",
        "status.cancelled": "Abgebrochen",
        "msg.clear_jobs_title": "Jobdaten zurücksetzen",
        "msg.clear_jobs_body": "Alle gespeicherten Jobs, Quellenstatus und Suchläufe werden gelöscht. Dein Bewerberprofil bleibt erhalten.",
        "msg.clear_jobs_done": "Jobdaten wurden geleert.",
        "msg.error": "Fehler",
        "msg.error_body": "Ein Schritt ist fehlgeschlagen. Details stehen in den Logs.\n\n{err}",
        "msg.new": "Neu",
        "msg.matches": "Matches",
        "msg.applied": "Beworben",
        "msg.review": "Review",
        "full_time": "Vollzeit",
        "part_time": "Teilzeit",
        "remote": "Remote",
        "hybrid": "Hybrid",
        "onsite": "Vor Ort",
        "wizard.welcome_title": "Willkommen bei Karrierekrake",
        "wizard.welcome_body": (
            "Diese App sucht Jobs in Deutschland, bewertet Matches und kann "
            "optional Bewerbungen vorbereiten.\n\n"
            "Standard: Nur Suche, Dry Run an, Automation aus."
        ),
        "wizard.personal": "Persönliche Daten",
        "wizard.first_name": "Vorname",
        "wizard.last_name": "Nachname",
        "wizard.email": "E-Mail",
        "wizard.phone": "Telefon",
        "wizard.location": "Standort",
        "wizard.address": "Heimatadresse",
        "wizard.distance": "Max. Pendelweg",
        "wizard.jobs": "Gewünschte Jobs",
        "wizard.jobs_hint": "Trag deine gewünschten Jobtitel ein:",
        "wizard.skills": "Skills & Erfahrung",
        "wizard.cv": "Lebenslauf",
        "wizard.cv_none": "Noch kein CV gewählt (optional)",
        "wizard.mode": "Modus",
        "wizard.finish": "Fertig",
        "wizard.finish_body": (
            "Setup abgeschlossen.\n"
            "Du kannst später alles unter Profil und Einstellungen ändern."
        ),
        "field.first_name": "Vorname",
        "field.last_name": "Nachname",
        "field.street": "Straße",
        "field.postal": "PLZ",
        "field.city": "Ort",
        "field.country": "Land",
        "field.email": "E-Mail",
        "field.phone": "Telefon",
        "field.dob": "Geburtsdatum",
        "field.license_form": "Führerschein (Formular)",
        "field.work_auth": "Arbeitserlaubnis",
        "field.notice": "Kündigungsfrist",
        "field.start": "Frühester Start",
        "field.salary": "Gehaltsvorstellung",
        "field.current_job": "Aktuelle Position",
        "field.edu_short": "Ausbildung (Kurztext)",
        "field.lang_short": "Sprachen (Kurztext)",
        "field.travel": "Reisebereitschaft",
        "field.relocate": "Umzugsbereitschaft",
        "field.remote_pref": "Remote-Präferenz",
        "lang.de": "Deutsch",
        "lang.en": "English",
        "placeholder.add_entry": "Eintrag hinzufügen…",
        "placeholder.job_title": "Gewünschter Beruf…",
        "placeholder.alt_title": "Alternativer Beruf…",
        "placeholder.exclude": "Ausschluss…",
        "placeholder.industry": "Branche…",
        "placeholder.skill": "Skill…",
        "placeholder.software": "Software…",
        "placeholder.license": "z. B. Klasse B (PKW)",
        "col.match": "Match %",
        "col.title": "Titel",
        "col.company": "Firma",
        "col.city": "Stadt",
        "col.distance": "Fahrtstrecke",
        "jobs.commute_drive": "ca. {km} km Fahrstrecke",
        "jobs.commute_airline": "ca. {km} km Luftlinie",
        "jobs.commute_road": "ca. {km} km Fahrstrecke",
        "jobs.commute_duration": "ca. {min} Min.",
        "jobs.commute_unknown": "Standort nicht prüfbar",
        "jobs.commute_road_unknown": "Fahrstrecke nicht bestimmbar ({reason})",
        "jobs.commute_road_unknown_generic": "Standort oder Route unklar",
        "jobs.commute_remote": "Entfernung egal",
        "col.remote": "Remote",
        "col.explanation": "Begründung",
        "col.model": "Modell",
        "col.salary": "Gehalt",
        "col.source": "Quelle",
        "col.date": "Datum",
        "col.status": "Status",

        "btn.find_jobs": "Jobs suchen",
        "btn.prepare_application": "Bewerbung vorbereiten",
        "dash.page_title": "Übersicht",
        "dash.page_subtitle": "Hier ist dein aktueller Status.",
        "dash.next_search_title": "Als Nächstes: Jobs finden",
        "dash.next_search_body": "Starte eine Suche bei Bundesagentur und Indeed. Dry-Run bleibt aktiv, bis du ihn in den Einstellungen änderst.",
        "dash.next_review_title": "Als Nächstes: Warteschlange prüfen",
        "dash.next_review_body": "Es gibt Einträge, die deine Prüfung brauchen (CAPTCHA, unklare Felder oder Review-Modus).",
        "dash.next_profile_title": "Als Nächstes: Profil ergänzen",
        "dash.next_profile_body": "Trag mindestens einen Wunschberuf ein, damit die Suche passende Stellen finden kann.",
        "dash.next_profile_cta": "Zum Profil",
        "dash.next_inbox_title.one": "1 Nachricht muss zugeordnet werden",
        "dash.next_inbox_title.other": "{n} Nachrichten müssen zugeordnet werden",
        "dash.next_inbox_body": "Im Postfach liegen Antworten, die nicht eindeutig zugewiesen werden konnten.",
        "dash.next_inbox_cta": "Jetzt prüfen",
        "jobs.page_title": "Jobs",
        "jobs.page_subtitle": "Treffer scannen, Details prüfen, Bewerbung vorbereiten.",
        "jobs.empty": "Noch keine Jobs. Starte eine Suche über „Jobs suchen“.",
        "jobs.detail_empty_title": "Kein Job ausgewählt",
        "jobs.detail_empty_body": "Wähle einen Eintrag in der Liste, um Details zu sehen.",
        "jobs.no_description": "Keine Beschreibung gespeichert.",
        "jobs.match_reasons": "Match-Gründe",
        "jobs.reject_reasons": "Offene Punkte",
        "jobs.count": "{n} Treffer",
        "jobs.select_first": "Bitte zuerst einen Job auswählen.",
        "jobs.no_url": "Keine URL vorhanden.",
        "apps.page_title": "Bewerbungen",
        "apps.page_subtitle": "Behalte den Stand deiner Bewerbungen im Blick.",
        "apps.search_placeholder": "Firma oder Stelle suchen…",
        "apps.sort_label": "Sortierung:",
        "apps.sort_updated": "Aktualität",
        "apps.sort_company": "Firma",
        "apps.sort_status": "Status",
        "apps.col_company_role": "Firma & Stelle",
        "apps.col_next": "Nächster Schritt",
        "apps.back": "← Zurück zur Liste",
        "apps.alert_needs_help": "{n} Bewerbung(en) brauchen deine Hilfe",
        "apps.alert_cta": "Jetzt prüfen",
        "apps.empty": "Noch keine Bewerbungen.",
        "apps.cover_yes": "ja",
        "logs.page_title": "Protokolle",
        "logs.page_subtitle": "Ereignisse in Alltagssprache; technische Details darunter.",
        "logs.technical": "Technische Details",
        "logs.read_error": "Log konnte nicht gelesen werden",
        "logs.event.captcha": "CAPTCHA erkannt — manuelle Prüfung nötig",
        "logs.event.review": "Eintrag wartet auf deine Prüfung",
        "logs.event.dry_run": "Dry-Run: kein endgültiges Absenden",
        "logs.event.search_start": "Suche gestartet",
        "logs.event.search_done": "Suche abgeschlossen",
        "logs.event.error": "Ein Fehler ist aufgetreten",
        "logs.event.apply": "Bewerbungsschritt",
        "logs.event.dedup": "Duplikat herausgefiltert",
        "wizard.window_title": "Erste Einrichtung",
        "wizard.step_cv_title": "1 · Lebenslauf",
        "wizard.step_cv_body": "Optional: Lade deinen Lebenslauf hoch. Du kannst das Profil später jederzeit anpassen.",
        "wizard.step_cv_skip": "Ohne Lebenslauf weiter — Angaben kannst du später im Profil ergänzen.",
        "wizard.step_prefs_title": "2 · Sucheinstellungen",
        "wizard.step_prefs_body": "Wunschberufe und Standort festlegen. Remote-Jobs in Deutschland können erlaubt werden.",
        "wizard.step_ready_title": "4 · Wie soll Karrierekrake arbeiten?",
        "wizard.step_ready_body": (
            "Wähle deinen Modus für den ersten Start. Du kannst dies später jederzeit "
            "in den Einstellungen ändern. Dry Run bleibt an — kein stiller Versand."
        ),
        "wizard.mode_search_title": "Nur Jobs finden",
        "wizard.mode_search_body": (
            "Karrierekrake sucht nach passenden Stellen und zeigt sie dir in der Übersicht."
        ),
        "wizard.mode_review_title": "Bewerbungen vorbereiten",
        "wizard.mode_review_body": (
            "Formulare und Anschreiben werden vorbereitet. Du prüfst vor dem Absenden."
        ),
        "wizard.cta_find_jobs": "Jobs finden",
        "settings.advanced": "Erweitert",
        "status_label.new": "Neu",
        "status_label.matched": "Passend",
        "status_label.queued": "In Warteschlange",
        "status_label.applying": "Wird beworben",
        "status_label.applied": "Beworben",
        "status_label.failed": "Fehlgeschlagen",
        "status_label.needs_review": "Prüfung nötig",
        "status_label.captcha": "CAPTCHA",
        "status_label.closed": "Geschlossen",
        "status_label.skipped": "Übersprungen",
        "status_label.unsupported_ats": "ATS nicht unterstützt",
        "status_label.duplicate": "Duplikat",
        "status_label.ignored": "Ignoriert",
        "about.title": "Über Karrierekrake",
        "about.open": "Über Karrierekrake…",
        "about.tech": "{display} — {exe}",
        "about.data_dir": "Deine Daten liegen lokal unter:\n{path}",
        "about.open_data_dir": "Datenordner öffnen",
        "cloud_ai.title": "KI-Anbieter",
        "cloud_ai.open": "KI-Anbieter wählen …",
        "cloud_ai.intro": (
            "Standardmäßig liest und schreibt die lokale KI auf diesem Rechner – offline und ohne Kosten. "
            "Optional kannst du ein Cloud-Modell mit deinem eigenen API-Schlüssel nutzen: oft schneller und auf "
            "schwachen Rechnern besser. Die Kosten rechnet der Anbieter direkt mit dir ab, und die gewählten Daten "
            "werden an ihn gesendet. Die Prüfung auf erfundene Angaben läuft in jedem Fall hier auf dem Rechner."
        ),
        "cloud_ai.provider": "Anbieter",
        "cloud_ai.provider_local": "Nur lokal (empfohlen)",
        "cloud_ai.key": "API-Schlüssel",
        "cloud_ai.key_placeholder": "Schlüssel einfügen – er wird im Schlüsselbund des Systems gespeichert",
        "cloud_ai.key_saved": "Ein Schlüssel ist gespeichert. Feld leer lassen, um ihn zu behalten.",
        "cloud_ai.key_missing": "Noch kein Schlüssel gespeichert.",
        "cloud_ai.key_delete": "Schlüssel löschen",
        "cloud_ai.key_page": 'Schlüssel erstellen: <a href="{url}">{url}</a>',
        "cloud_ai.key_invalid": "Der Schlüssel ist leer oder enthält Leerzeichen.",
        "cloud_ai.key_store_failed": "Der Schlüssel konnte nicht im Schlüsselbund des Systems gespeichert werden.",
        "cloud_ai.test": "Verbindung testen",
        "cloud_ai.testing": "Verbinde mit dem Anbieter …",
        "cloud_ai.test_ok": "Verbunden. {count} Modelle verfügbar – bitte eines auswählen.",
        "cloud_ai.test_failed": "Die Verbindung ist fehlgeschlagen.",
        "cloud_ai.model": "Modell",
        "cloud_ai.tasks": "Verwenden für",
        "cloud_ai.task_import": "Lebenslauf einlesen",
        "cloud_ai.task_cover": "Anschreiben schreiben",
        "cloud_ai.consent": (
            "Für die angehakten Aufgaben werden Daten an {provider} gesendet: beim Einlesen der Text deines "
            "Lebenslaufs, beim Anschreiben deine bestätigten Profilangaben und die Stellenanzeige. Es gelten die "
            "Datenschutz- und Nutzungsbedingungen von {provider}."
        ),
        "cloud_ai.consent_box": "Ich bin einverstanden.",
        "cloud_ai.summary_local": "KI: lokal auf diesem Rechner.",
        "cloud_ai.summary_cloud": "KI: {provider} ({model}) für {tasks}.",
        "about.license": (
            "© 2026 Karrierekrake. Proprietäre Software – alle Rechte vorbehalten. "
            "Mitgelieferte Fremdkomponenten: siehe THIRD_PARTY_NOTICES.txt im Programmordner."
        ),
        "about.help_hint": (
            "So geht's: Profil ausfüllen → Jobs suchen → Treffer prüfen. "
            "Bei Problemen: Einstellungen → Erweitert → Protokolle öffnen."
        ),
                "col.fit": 'Passung',
        "jobs.fit_detail": 'Warum dieser Job',
        "fit.sehr_passend": 'Sehr passend',
        "fit.passend": 'Passend',
        "fit.teilweise_passend": 'Teilweise passend',
        "fit.nicht_passend": 'Nicht passend',
        "fit.unbekannt": 'Passung unbekannt',
        "fit.empty": 'Job wählen für nachvollziehbare Passung',
        "fit.no_bullets": 'Keine strukturierten Passungsgründe hinterlegt.',
        "fit.sort_hint": 'Sortierhinweis (intern): {n}',
        "timeline.empty": 'Timeline — Fall wählen',
        "timeline.no_events": 'Noch keine Lifecycle-Ereignisse.',
        "timeline.correction": 'auditierbare Korrektur',
        "timeline.stage.created": 'Entwurf',
        "timeline.stage.sent": 'Gesendet',
        "timeline.stage.received": 'Eingang bestätigt',
        "timeline.stage.review": 'In Prüfung',
        "timeline.stage.interview": 'Einladung',
        "timeline.stage.scheduled": 'Gespräch vereinbart',
        "timeline.stage.completed": 'Gespräch geführt',
        "timeline.stage.offer": 'Angebot',
        "timeline.stage.rejected": 'Absage',
        "timeline.stage.manual_override": 'Manuelle Korrektur',
        "timeline.stage.document": 'Dokumente angefragt',
        "timeline.stage.assessment": 'Aufgabe',
        "timeline.stage.rescheduled": 'Interview verschoben',
        "timeline.stage.cancelled": 'Interview abgesagt',
        "timeline.stage.followup": 'Nachgefasst',
        "timeline.stage.withdrawn": 'Zurückgezogen',
        "timeline.stage.ghosted": 'Keine Antwort',
        "timeline.stage.archived": 'Archiviert',
        "timeline.stage.other": 'Ereignis',
        "case_status.to_apply": 'Zu bewerben',
        "case_status.applied": 'Beworben',
        "case_status.confirmation": 'Eingangsbestätigung',
        "case_status.assessment": 'Assessment',
        "case_status.interview": 'Interview',
        "case_status.offer": 'Angebot',
        "case_status.rejected": 'Abgelehnt',
        "case_status.withdrawn": 'Zurückgezogen',
        "case_status.ghosted": 'Ghosted',
        "case_status.closed": 'Geschlossen',
        "case_status.unknown": 'Unbekannter Status',
        "approval.approve": 'Freigeben',
        "approval.cancel": 'Abbrechen',
        "approval.needs_explicit": 'Externe Aktion — Freigabe erforderlich (kein Auto-Approve).',
        "approval.already_approved": 'Bereits freigegeben.',
        "approval.blocked": 'Blockiert: {reason}',
        "approval.calendar_title": 'Kalender-Vorschlag freigeben',
        "approval.calendar_body": 'Terminvorschlag prüfen. Schreiben in den Kalender erst nach Freigabe.',
        "approval.calendar_ack": 'Vorschlag freigegeben (noch kein Kalender-Write ohne Write-Gate).',
        "approval.reply_title": 'Antwort-Entwurf freigeben',
        "approval.mail_title": 'Mehrdeutige E-Mail zuordnen',
        "approval.mail_done": 'E-Mail zugeordnet.',
        "approval.draft_ready": 'Entwurf bereit (kein Versand ohne Send-Freigabe).',
        "lifecycle.calendar_proposal": 'Kalender-Vorschlag',
        "lifecycle.ambiguous": 'Mehrdeutige E-Mails (Zuordnung braucht Freigabe)',
        "guenther.bar_hint": 'Günther — kontextuelle Hilfe (kein freier Chatbot).',
        "guenther.bar_disabled": 'Günther-Aktionen eingeschränkt oder deaktiviert.',
        "guenther.action.improve_cover": 'Anschreiben verbessern',
        "guenther.action.draft_reply": 'Antwort erstellen',
        "guenther.action.explain_job": 'Job erklären',
        "guenther.action.prep_interview": 'Interview vorbereiten',
        "guenther.hint.improve_cover": 'Lokale Hilfe zum Anschreiben — nur mit aktiviertem Günther.',
        "guenther.hint.draft_reply": 'Deterministischer Antwort-Entwurf; Versand nur nach Freigabe.',
        "guenther.hint.explain_job": 'Erklärt die Passung anhand SearchIntent und Match-Gründen.',
        "guenther.hint.prep_interview": 'Interview-Prep aus Fall- und Job-Kontext.',
        "brand.tagline": "FINDE. BEWIRB. BEHALTE DEN ÜBERBLICK.",
        "cover.job_incomplete": "Die Anzeige hat keinen Beschreibungstext.",
        "cover.no_evidence": "Das Anschreiben nutzt nur, was in deinem Profil steht, und dazu findet das Programm bei dieser Anzeige nichts Passendes. Ergänze unter Profil deine Aufgaben und Kenntnisse (zum Beispiel Programme oder Tätigkeiten aus deinen Stationen) oder wähle eine Anzeige, die näher an deiner Erfahrung liegt.",
        "cover.demo_excluded": "Demo-Anzeigen sind von Bewerbungen und Anschreiben ausgeschlossen.",
        "cover.action.hide_demo": "Beispiele ausblenden",
        "cover.company_missing": "In der Anzeige fehlt der Firmenname.",
        "cover.profile_changed_evidence_lost": "Das Profil hat sich seit der Vorschau geändert. Der Brief hat nicht mehr zwei verschiedene belegte Bezüge.",
        "cover.preview_required": "Die Freigabe braucht die Vorschau. Bitte den Entwurf erneut öffnen.",
        "cover.saved": "Anschreiben gespeichert.",
        "cover.preview_stale": "Die Vorschau ist veraltet. Bitte schließe sie und öffne sie neu.",
}
