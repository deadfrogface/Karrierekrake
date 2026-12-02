"""Oberflächentexte DE (Teil 1); zusammengesetzt in desktop/i18n.py."""

TEXTS: dict[str, str] = {
        "app.name": "Karrierekrake",
        "nav.dashboard": "Übersicht",
        "nav.overview": "Übersicht",
        "nav.jobs": "Jobs",
        "nav.applications": "Bewerbungen",
        "nav.inbox": "Postfach",
        "nav.lifecycle": "Lebenszyklus",
        "nav.guenther": "Günther",
        "nav.profile": "Profil",
        "nav.search": "Suche",
        "nav.settings": "Einstellungen",
        "nav.logs": "Protokolle",
        "nav.help": "Hilfe",
        "inbox.subtitle": "Nachrichten zuordnen, Entwürfe prüfen — kein stilles Best-Match.",
        "inbox.refresh_tooltip": "Postfach aktualisieren",
        "inbox.search_placeholder": "Nachrichten durchsuchen…",
        "inbox.mirrored_account": "Lokale Kopie deiner Mails",
        "inbox.linked_application": "Zugeordnete Bewerbung",
        "inbox.open_application": "Bewerbung öffnen",
        "inbox.no_linked_case": "Noch keiner Bewerbung zugeordnet",
        "inbox.no_selection_title": "Keine Nachricht ausgewählt",
        "inbox.no_selection_body": "Wähle links eine E-Mail, um Details und Aktionen zu sehen.",
        "inbox.chip_review": "? Zuordnung prüfen",
        "inbox.chip_linked": "✓ Zugeordnet",
        "inbox.chip_unlinked": "Nicht zugeordnet",
        "inbox.action_prepare_reply": "Antwort vorbereiten",
        "inbox.action_review_association": "Zuordnung prüfen",
        "inbox.hint_needs_association": "Diese Nachricht konnte nicht sicher zugeordnet werden.",
        "inbox.hint_prepare_reply": "Antwort-Entwurf vorbereiten — Senden nur nach Freigabe.",
        "inbox.hint_interview": "Interview-Kontext erkannt — Vorbereitung und Termin nur nach Freigabe.",
        "inbox.more_actions": "Weitere Aktionen",
        "inbox.refresh_failed": "Aktualisierung fehlgeschlagen",
        "inbox.empty_title": "Keine neuen Bewerbungsnachrichten",
        "inbox.empty_body": "Sobald Karrierekrake Mails spiegelt, erscheinen sie hier zur ruhigen Zuordnung.",
        "jobs.open_search_intent": "Suchparameter…",
        "search.settings": "Sucheinstellungen",
        "jobs.section_result_filters": "ERGEBNISFILTER (bereits gefundene Jobs)",
        "jobs.more_filters": "Weitere Filter",
        "jobs.sort_label": "Sortierung:",
        "jobs.sort_match_desc": "Match (hoch → niedrig)",
        "jobs.sort_match_asc": "Match (niedrig → hoch)",
        "jobs.sort_distance_near": "Entfernung (nah → weit)",
        "jobs.sort_distance_far": "Entfernung (weit → nah)",
        "jobs.sort_newest": "Neueste zuerst",
        "settings.open_diagnose_logs": "Protokolle öffnen (Diagnose)",
        "settings.nav.general": "Allgemein",
        "settings.nav.automation": "Automation",
        "settings.nav.communication": "Kommunikation & Termine",
        "settings.nav.integrations": "Integrationen",
        "settings.nav.privacy": "Daten & Datenschutz",
        "settings.nav.advanced": "Erweitert",
        "settings.safety_limits": "Sicherheitsgrenzen (Erweitert)",
        "settings.danger_zone": "Gefahrenbereich",
        "lifecycle.subtitle": "Bewerbungsfälle, E-Mail-Zuordnung und Nachfass-Vorschläge (kein Auto-Versand).",
        "lifecycle.followups": "Nachfassen vorschlagen",
        "lifecycle.link_email": "E-Mail zuordnen",
        "lifecycle.draft_reply": "Antwort-Entwurf",
        "lifecycle.interview_prep": "Interview-Prep",
        "lifecycle.col.status": "Status",
        "lifecycle.col.company": "Firma",
        "lifecycle.col.position": "Stelle",
        "lifecycle.col.updated": "Aktualisiert",
        "lifecycle.col.subject": "Betreff",
        "lifecycle.col.sender": "Absender",
        "lifecycle.col.category": "Kategorie",
        "lifecycle.stats": "Fälle: {cases} · Mehrdeutige E-Mails: {ambiguous} · Offene Aufgaben: {tasks}",
        "lifecycle.no_tasks": "Keine offenen Aufgaben.",
        "lifecycle.followups_done": "{n} Nachfass-/Ghosting-Vorschläge erzeugt (kein Versand).",
        "lifecycle.select_email": "Bitte eine E-Mail wählen.",
        "lifecycle.select_case": "Bitte einen Bewerbungsfall wählen.",
        "assoc.title": "Zuordnung prüfen",
        "assoc.alert_title": "Zuordnung unklar",
        "assoc.alert_body": (
            "Die Absenderfirma betreut mehrere offene Bewerbungen. "
            "Bitte wähle die passende Bewerbung — kein stilles Best-Match."
        ),
        "assoc.from": "Von",
        "assoc.subject": "Betreff",
        "assoc.which_application": "Zu welcher Bewerbung gehört diese Nachricht?",
        "assoc.none": "Keiner Bewerbung zuordnen",
        "assoc.no_guess": "Ohne deine Auswahl wird nichts automatisiert verknüpft.",
        "assoc.confirm": "Zuordnung bestätigen",
        "assoc.left_unlinked": "Nachricht bleibt unzugeordnet — du kannst später erneut prüfen.",
        "interview.title": "Interview vorbereiten",
        "interview.status_received": "Interviewanfrage erhalten",
        "interview.scheduling": "Termin & Einladung",
        "interview.no_excerpt": "Keine E-Mail-Auszug verfügbar.",
        "interview.calendar_hint": "Terminvorschlag nur nach Freigabe — kein stiller Kalender-Eintrag.",
        "interview.prep": "Gesprächspunkte",
        "interview.no_points": "Noch keine Gesprächspunkte aus dem Match abgeleitet.",
        "interview.gaps": "Offene Punkte",
        "interview.notes_placeholder": "Eigene Notizen für das Gespräch…",
        "interview.close": "Schließen",
        "interview.draft_reply": "Antwort-Entwurf",
        "status.ready": "Bereit",
        "status.running": "Läuft…",
        "status.apply_starting": "Bewerbungslauf startet…",
        "status.apply_test_starting": "Bewerbungstest startet (Dry-Run)…",
        "status.search_starting": "Suche startet…",
        "msg.no_job_titles": "Keine Suchbegriffe: Wunschberufe setzen oder Profil mit Erfahrung/Skills für die Entdeckungssuche füllen.",
        "msg.no_search_location": "Kein Wohnort und Remote nicht erlaubt — Suche kann keine Orte abfragen.",
        "msg.empty_queries": "Suche abgebrochen: leere Suchanfragen (Berufe/Ort prüfen). Quellen wurden nicht als OK_EMPTY gewertet.",
        "btn.suggest_titles": "Berufsvorschläge aus Lebenslauf",
        "msg.titles_suggested": "Berufsvorschläge wurden ergänzt (manuelle Einträge bleiben erhalten).",
        "status.done": "Fertig",
        "status.error": "Fehler",
        "status.paused": "Automation pausiert",
        "status.resumed": "Automation fortgesetzt",
        "tray.running": "Läuft weiter im Infobereich.",
        "tray.unavailable": "Kein Infobereich verfügbar. Beim Schließen wird die Anwendung beendet.",
        "tray.open": "Karrierekrake öffnen",
        "tray.search": "Jetzt suchen",
        "tray.pause": "Automation pausieren",
        "tray.resume": "Automation fortsetzen",
        "tray.exit": "Beenden",
        "btn.search_now": "Jetzt suchen",
        "btn.cancel_search": "Suche abbrechen",
        "btn.clear_jobs": "Jobs leeren",
        "btn.start_apply": "Bewerbungen starten",
        "btn.apply_test": "Bewerbungstest",
        "btn.pause_automation": "Automation pausieren",
        "btn.resume_automation": "Automation fortsetzen",
        "btn.review_queue": "Zur Prüfung",
        "btn.save": "Speichern",
        "btn.cancel": "Abbrechen",
        "btn.ok": "OK",
        "btn.save_profile": "Profil speichern",
        "btn.save_search": "Suchwunsch speichern",
        "btn.save_settings": "Einstellungen speichern",
        "btn.add": "Hinzufügen",
        "btn.remove": "Entfernen",
        "a11y.list_editor": "Eintragsliste",
        "a11y.status_bar": "Anwendungsstatus",
        "a11y.high_contrast": "Hoher Kontrast",
        "a11y.high_contrast_hint": (
            "Verstärkte Rahmen und Unterstreichungen für Status/Fehler. "
            "Kein WCAG-Konformitätsnachweis."
        ),
        "btn.edit": "Bearbeiten",
        "btn.filter": "Filtern",
        "btn.open_job": "Job öffnen",
        "btn.refresh": "Aktualisieren",
        "btn.open_manual": "Manuell öffnen",
        "btn.preview_apply": "Bewerbungsvorschau",
        "btn.close": "Schließen",
        "btn.select_cv": "Lebenslauf auswählen",
        "btn.import_cv": "Profil aus Lebenslauf einlesen",
        "btn.update_cv": "Profil aus Lebenslauf aktualisieren",
        "btn.install_browser": "Browser-Automatisierung installieren",
        "btn.check_browser": "Browser-Komponente prüfen",
        "btn.repair_browser": "Browser-Automatisierung installieren / reparieren",
        "dash.found_today": "Heute gefunden",
        "dash.this_run": "Dieser Lauf",
        "dash.new": "Neu",
        "dash.matches": "Treffer ≥75%",
        "dash.kpi_matches": "Passende Jobs",
        "dash.kpi_matches_hint": "{n} neu heute",
        "dash.kpi_applications": "Laufende Bewerbungen",
        "dash.kpi_applications_hint": "In aktiven Prozessen",
        "dash.kpi_replies": "Neue Antworten",
        "dash.kpi_replies_hint": "Zuordnung oder Prüfung nötig",
        "dash.kpi_review_hint": "Bewerbungen bereit",
        "dash.kpi_review_hint_captcha": "davon {n} CAPTCHA",
        "dash.section_queue": "WARTESCHLANGE & AKTIONEN",
        "dash.section_kpis": "AKTUELLE KENNZAHLEN",
        "dash.section_advanced": "ERWEITERT / DIAGNOSE",
        "dash.more_actions": "Weitere Aktionen…",
        "dash.greeting": "Guten Morgen.",
        "dash.greeting_sub": "Hier ist dein aktueller Status.",
        "dash.search_starting": "Suche wird gestartet…",
        "dash.search_cancelling": "Suche wird beendet…",
        "dash.search_running_title": "Suche läuft…",
        "dash.search_running_body": "Quellen werden geprüft. Du kannst die Suche jederzeit abbrechen.",
        "btn.search_again": "Erneut suchen",
        "jobs.empty_title": "Keine passenden Jobs gefunden.",
        "jobs.empty_body": "Keine Stelle erfüllt aktuell alle Filter. Passe Filter an oder öffne die Suchparameter.",
        "jobs.empty_adjust_filters": "Filter anpassen",
        "jobs.empty_search_intent": "Suchparameter…",
        "jobs.empty_widen": "Umkreis erweitern",
        "apps.empty_title": "Noch keine Bewerbungen",
        "apps.empty_body": "Sobald du dich bewirbst, erscheinen deine Bewerbungen hier.",
        "apps.empty_cta": "Jobs ansehen",
        "btn.review_only": "Nur mit Prüfbedarf",
        "dash.applied": "Beworben",
        "dash.needs_review": "Prüfung nötig",
        "dash.captcha": "CAPTCHA",
        "dash.errors": "Fehler",
        "dash.mode": "Modus",
        "dash.dry_run": "Dry-Run",
        "dash.automation": "Automation",
        "dash.on": "an",
        "dash.off": "aus",
        "dash.paused": "pausiert",
        "dash.active": "aktiv",
        "dash.last_search": "Letzte Suche",
        "dash.next_run": "Nächster geplanter Lauf",
        "dash.home_missing": (
            "Noch kein Wohnort hinterlegt. Trage im Profil Ort oder Postleitzahl ein, "
            "damit Jobs nach Entfernung gefiltert werden können."
        ),
        "dash.kpi_open_hint": "Zum Öffnen klicken",
        "dash.home_plz_hint": (
            "Standort nicht prüfbar. Bitte Postleitzahl angeben — "
            "ohne PLZ wird kein Ort geschätzt und der Umkreisfilter übersprungen."
        ),
        "dash.home_resolved": "Wohnort aufgelöst: {place}. Distanzfilter aktiv.",
        "dash.home_checking": "Entfernung wird ermittelt …",
        "dash.home_index_unavailable": (
            "Für {country} fehlen die Standortdaten. "
            "Die Suche läuft deshalb ohne Entfernungsfilter."
        ),
        "dash.home_not_found": (
            "„{place}“ wurde nicht gefunden. Die Suche läuft ohne Entfernungsfilter."
        ),
        "dash.home_change_place": "Anderen Ort eintragen",
        "jobs.distance_skipped": "Umkreis übersprungen — bitte PLZ angeben",
        "dash.run_stats": "Lauf-Statistik",
        "apps.preview_title": "Bewerbung vorbereiten",
        "apps.preview_prepare_title": "Bewerbung vorbereiten",
        "apps.preview_will_submit": "Finales Absenden wäre erlaubt.",
        "apps.preview_no_submit": "Finales Absenden ist blockiert.",
        "apps.preview_status_draft": "Entwurf – wird nicht versendet",
        "apps.preview_status_ready": "Entwurf geprüft – Versand nur nach Freigabe",
        "apps.preview_confirm_draft": "Entwurf bestätigen",
        "apps.preview_status_check": "Prüfen nötig",
        "apps.preview_claim_blocked": (
            "‚{sentence}‘\n"
            "Bestätige Klasse {classes} im Führerschein-Feld oder nimm den Eintrag aus deinen Skills."
        ),
        "apps.preview_findings_intro": (
            "Bitte prüfe jeden Hinweis einzeln. „Entwurf bestätigen“ geht erst, "
            "wenn du jeden Hinweis bestätigt hast."
        ),
        "apps.preview_finding_confirm": "Trotzdem freigeben",
        "apps.preview_finding_save_failed": (
            "Bestätigung konnte nicht gespeichert werden. Der Satz ist noch nicht freigegeben. "
            "Bitte erneut versuchen."
        ),
        "apps.preview_finding_line": "„{sentence}“\n{reason}",
        "apps.preview_finding_a11y": "Trotzdem freigeben: „{sentence}“. {reason}",
        "apps.preview_reason_native_level": "Im Profil steht {profile}, im Brief Muttersprache.",
        "apps.preview_reason_native_missing": (
            "Im Profil steht {language} nicht als Muttersprache, im Brief Muttersprache."
        ),
        "apps.preview_reason_native_unnamed": (
            "Der Brief nennt eine Muttersprache, die dein Profil nicht als Muttersprache bestätigt."
        ),
        "apps.preview_reason_gender": (
            "Der Brief beschreibt dich mit einer geschlechtsbezogenen Form. "
            "Im Profil steht dazu nichts."
        ),
        "apps.preview_reason_salutation": (
            "Die Anzeige nennt eine Ansprechperson. Erwartet ist: „{expected}“."
        ),
        "apps.preview_reason_salutation_generic": "Die Anrede passt nicht zur Anzeige.",
        "apps.preview_draft_intro": (
            "Neuer Entwurf mit Hinweisen. Dein bisheriger Text bleibt, bis du jeden Hinweis "
            "bestätigst und den neuen Text übernimmst."
        ),
        "apps.preview_draft_adopt": "Neuen Text übernehmen",
        "apps.preview_draft_keep": "Bisherigen Text behalten",
        "apps.preview_draft_view": "Neuer Entwurf",
        "apps.preview_draft_rejected": (
            "Der neue Entwurf wurde nicht übernommen: Er enthält eine Angabe, die dein Profil "
            "nicht belegt („{sentence}“). Dein bisheriger Text bleibt unverändert."
        ),
        "apps.preview_claim_blocked_generic": (
            "Im Brief steht eine Angabe, die dein Profil nicht belegt. "
            "Bestätige sie im Profil."
        ),
        "apps.preview_section_cv": "Lebenslauf",
        "apps.preview_section_cover": "Anschreiben",
        "apps.preview_section_form": "Formulardaten",
        "apps.preview_section_answers": "Antworten / Screening",
        "apps.preview_cv_missing": "Kein Lebenslauf hinterlegt — bitte im Profil ergänzen.",
        "apps.preview_cv_role_note": "Aktives Dokument: {role}",
        "apps.preview_cover_missing": "Noch kein Anschreiben vorhanden.",
        "apps.preview_form_empty": "Keine Formulardaten erkannt.",
        "apps.preview_unknown_fields": "Unbekannte Felder",
        "apps.preview_tech_details": "Technische Details",
        "apps.preview_tech_warnings": "Technische Hinweise",
        "apps.preview_tech_url": "URL",
        "apps.preview_tech_ats": "ATS",
        "apps.preview_tech_mode": "Modus",
        "apps.preview_tech_dry_run": "Dry-Run",
        "apps.preview_tech_submit_allowed": "submit_allowed",
        "apps.preview_tech_will_submit": "will_submit",
        "apps.preview_tech_gate": "quality_gate",
        "apps.preview_tech_match": "Match",
        "apps.preview_tech_ats_note": "ATS-Hinweis",
        "apps.preview_tech_document": "Dokument",
        "apps.preview_hint_no_send": "Es wird nichts versendet — nur der Entwurf wird geprüft.",
        "apps.preview_hint_no_auto_send": "Automatisches Absenden ist ausgeschaltet.",
        "apps.preview_hint_manual_finish": "Automatisierung nicht verfügbar — bitte manuell abschließen.",
        "apps.preview_hint_partial_fill": "Felder werden vorausgefüllt; Abschluss bitte prüfen.",
        "apps.gate_ready": "Bereit zur Vorbereitung",
        "apps.gate_warning": "Bitte prüfen",
        "apps.gate_blocked": "CV/Profil blockiert",
        "jobs.min_match": "Min. Match",
        "jobs.max_km": "Max. km",
        "jobs.city": "Stadt",
        "jobs.title": "Titel",
        "jobs.company": "Firma",
        "jobs.source": "Quelle",
        "jobs.status": "Status",
        "jobs.all": "Alle",
        "apps.date": "Datum",
        "apps.ats": "ATS",
        "apps.match": "Match",
        "apps.cv": "CV",
        "apps.cover": "Anschreiben",
        "apps.error": "Fehler / Grund",
        "profile.career": "Berufswünsche",
        "profile.desired": "Gewünschte Berufe (Suchwunsch)",
        "profile.alternative": "Alternative Berufe (veraltet — bitte unter Gewünschte Berufe führen)",
        "profile.excluded": "Ausschlüsse",
        "profile.industries": "Branchen",
        "profile.industries_ex": "Branchen ausschließen",
        "profile.subtitle": "Wer bin ich? Qualifikationen, Erfahrung und Bewerbungsdaten — nicht der aktuelle Suchwunsch.",
        "profile.import_from_cv": "Aus CV importieren",
        "profile.edit": "Bearbeiten",
        "profile.add": "Hinzufügen",
        "profile.expand": "Aufklappen",
        "profile.collapse": "Zuklappen",
        "profile.replace_cv": "Ersetzen",
        "profile.card_personal": "Persönliche Daten",
        "profile.card_career": "Berufsziel",
        "profile.card_application": "Bewerbungsdaten",
        "profile.card_docs": "Dokumente & Links",
        "profile.card_skills": "Skills & Software",
        "profile.card_skills_certs": "Skills, Software & Weiterbildungen",
        "profile.desired_short": "Gewünschte Berufe",
        "profile.present": "heute",
        "profile.empty_section": "Noch keine Einträge.",
        "profile.empty_tags": "Keine Angaben",
        "profile.more_tags": "+ {n} weitere",
        "profile.show_more_entry": "+ 1 weiteren Eintrag anzeigen",
        "profile.show_more_entries": "+ {n} weitere Einträge anzeigen",
        "profile.cv_meta": "Lebenslauf für Bewerbungen",
        "profile.no_linkedin": "Kein LinkedIn-Link hinterlegt",
        "profile.location": "Wohnort & Erreichbarkeit",
        "profile.experience": "Berufserfahrung",
        "profile.education": "Ausbildung",
        "profile.qualifications": "Qualifikationen",
        "profile.skills": "Skills",
        "profile.software": "Software",
        "profile.certificates": "Zertifikate / Weiterbildungen",
        "profile.license": "Führerschein",
        "profile.licence_recovered": "Aus einem älteren Import wiederhergestellt. Bitte prüfen und speichern.",
        "profile.licence_uncertain": "Nicht sicher erkannt: {classes}. Bitte ergänze die genaue Klasse.",
        "profile.licence_unknown_kept": (
            "Nicht sicher erkannt: {entries}. Diese Einträge bleiben unverändert gespeichert."
        ),
        "profile.licence_review": "Prüfen",
        "profile.no_changes": "Keine Änderungen.",
        "profile.languages": "Sprachen",
        "profile.location_work": "Standort & Arbeitsmodell",
        "profile.home": "Heimatadresse",
        "profile.postal": "PLZ",
        "profile.commute": "Radius (Fahrstrecke)",
        "profile.commute_airline": "Radius (Fahrstrecke; Luftlinie nur Vorfilter)",
        "profile.geo_dataset": "Geodaten",
        "profile.geo_update": "Geodaten aktualisieren",
        "profile.geo_status_ok": "Installiert: {version} ({source})",
        "profile.geo_status_bad": "Geodaten nicht bereit: {message}",
        "profile.allow_remote": "Voll remote (DE) erlauben",
        "profile.allow_hybrid": "Hybrid erlauben",
        "profile.country": "Land",
        "profile.work_model": "Arbeitsmodell",
        "profile.min_salary": "Mindestgehalt (EUR brutto / Jahr)",
        "profile.pref_companies": "Bevorzugte Firmen",
        "profile.ex_companies": "Ausgeschlossene Firmen",
        "profile.app_data": "Bewerbungsdaten",
        "profile.sync_home_address": "Diese Adresse auch als Standort für die Jobsuche verwenden.",
        "profile.custom_search_home": "Eigener Suchort gespeichert. Die Kontaktadresse wird nicht mehr übernommen.",
        "profile.cv": "Lebenslauf",
        "profile.no_cv": "Kein CV ausgewählt",
        "profile.saved": "Gespeichert.",
        "search.subtitle": "Was suche ich jetzt? Expliziter Suchwunsch — unabhängig vom Profilnachweis.",
        "search.roles_skills": "Zielberufe, Skills & Keywords",
        "search.target_roles": "Zielberufe",
        "search.mandatory_skills": "Pflicht-Skills",
        "search.excluded_roles": "Ausgeschlossene Berufe",
        "search.excluded_skills": "Ausgeschlossene Skills",
        "search.excluded_keywords": "Ausschluss-Keywords",
        "search.required_keywords": "Keywords (Pflicht)",
        "search.conditions": "Ort, Modell & Konditionen",
        "search.remote_mode": "Remote / Hybrid / Vor Ort",
        "search.remote_unset": "Nicht festgelegt",
        "search.radius": "Radius (Luftlinie, km)",
        "search.countries": "Länder (DE / AT / CH)",
        "search.working_time": "Arbeitszeit",
        "search.employment_types": "Beschäftigungsart",
        "search.emp_permanent": "Unbefristet",
        "search.emp_temporary": "Befristet",
        "search.emp_contract": "Werkvertrag / Freelance",
        "search.salary_min": "Mindestgehalt (EUR brutto / Jahr)",
        "search.strictness": "Suchstrenge",
        "search.strictness_label": "Modus",
        "search.strictness_unset": "Noch nicht gewählt",
        "search.strictness_strict": "STRICT — nur explizite Zielberufe / Pflicht-Skills",
        "search.strictness_balanced": "BALANCED — Intent führt, begrenzte Erweiterung",
        "search.strictness_explore": "EXPLORE — breitere Entdeckung (Ausschlüsse bleiben hart)",
        "search.strictness_hint": "STRICT wird nie still erweitert. Ohne Auswahl gilt für gesetzte Zielberufe die sichere STRICT-Lesart in der Filterung.",
        "search.needs_review": "Bitte prüfen (Migration / Konflikte):",
        "search.saved": "Suchwunsch gespeichert.",
        "profile.cv_saved": "Lebenslauf gespeichert.\nDu kannst jetzt „Profil aus Lebenslauf einlesen“ nutzen.",
        "profile.cv_updated": "Profil aktualisiert.",
        "profile.reset": "Profil zurücksetzen",
        "profile.reset_title": "Profil zurücksetzen",
        "profile.reset_cv_only": "Nur CV-Daten löschen",
        "profile.reset_all": "Profil + Dokumente löschen",
        "profile.reset_wipe_all_local": "Alle lokalen Karrierekrake-Daten löschen",
        "profile.reset_choose_scope": (
            "Bitte Umfang wählen:\n"
            "• Nur CV-Daten — importierte Qualifikationen/Felder; manuelle Einträge bleiben.\n"
            "• Profil + Dokumente — Bewerberdaten, Qualifikationen und gespeicherte CVs. "
            "Suchwünsche bleiben erhalten.\n"
            "• Alle lokalen Daten — Config, Job-Datenbank, Logs, CVs und Cache."
        ),
        "profile.reset_confirm_cv": (
            "Alle aus dem Lebenslauf importierten Daten und CV-Dateien löschen?\n"
            "Manuell eingegebene Einträge bleiben erhalten.\n"
            "Suchwünsche werden nicht geändert."
        ),
        "profile.reset_confirm_all": (
            "Bewerbungsprofil und gespeicherte Dokumente (CVs) vollständig löschen?\n"
            "Entfernt: Name, Kontakt, Qualifikationen, Antworten, CV-Dateien.\n"
            "Bleibt erhalten: Suchwünsche (Titel, Ort, Filter), Einstellungen, Job-Historie.\n"
            "Diese Aktion kann nicht rückgängig gemacht werden."
        ),
        "profile.reset_confirm_wipe_all": (
            "ALLE lokalen Karrierekrake-Daten löschen?\n"
            "Entfernt: Profil, Suchwünsche, Einstellungen, Job-Datenbank, Logs, CVs, Cache.\n"
            "Eine kurze Config-Sicherung wird nach Möglichkeit angelegt.\n"
            "Diese Aktion kann nicht rückgängig gemacht werden."
        ),
        "profile.reset_done": "Profil zurückgesetzt.",
        "profile.reset_wipe_done": "Alle lokalen Karrierekrake-Daten wurden gelöscht.",
        "profile.reset_wipe_failed": (
            "Löschung konnte nicht verifiziert werden. Es wurden keine "
            "„gelöscht“-Meldung bestätigt — bitte Logs prüfen und erneut versuchen."
        ),
        "privacy.tab": "Datenschutz",
        "privacy.title": "Daten & Löschung",
        "privacy.intro": (
            "Karrierekrake speichert Profil, Lebenslauf, Jobs und Bewerbungen lokal "
            "auf diesem Gerät. Es gibt kein Karrierekrake-Konto und keine Telemetrie. "
            "Daten verlassen den Rechner nur durch Aktionen, die du startest – etwa "
            "eine Jobsuche bei Jobportalen, eine Bewerbung oder das Verbinden von "
            "E-Mail und Kalender. Hier kannst du deine Daten jederzeit exportieren "
            "oder löschen."
        ),
        "privacy.export": "Meine Daten exportieren…",
        "privacy.export_confirm": (
            "Der Export enthält personenbezogene Daten (kein OAuth-Token). Fortfahren?"
        ),
        "privacy.export_confirm_btn": "Exportieren",
        "privacy.connect_confirm_btn": "Verbinden",
        "privacy.delete_confirm_btn": "Löschen",
        "privacy.delete_all_confirm_btn": "Alles löschen",
        "privacy.delete_mail_confirm": (
            "Lokalen Mail-Cache löschen? Dein Postfach beim Anbieter bleibt unverändert."
        ),
        "privacy.delete_calendar_confirm": (
            "Lokalen Kalender-Cache löschen? Dein Kalender beim Anbieter bleibt unverändert."
        ),
        "privacy.delete_logs_confirm": (
            "Alle lokalen Protokolle löschen? Sie werden nur für die Fehlersuche benötigt."
        ),
        "integrations.disconnect_confirm": (
            "Gewählte Verbindung trennen? Gespeicherte Zugangsdaten werden entfernt; "
            "du kannst dich später erneut verbinden."
        ),
        "integrations.disconnect_confirm_btn": "Trennen",
        "dialog.confirm": "Bestätigen",
        "privacy.export_done": "Export gespeichert:",
        "privacy.export_failed": "Export fehlgeschlagen oder abgebrochen.",
        "privacy.disconnect_google": "Google-Verbindung trennen",
        "integrations.mail.label": "E-Mail",
        "integrations.mail.none": "Keine",
        "integrations.mail.google": "Google",
        "integrations.mail.microsoft": "Microsoft",
        "integrations.mail.other": "Anderer Anbieter",
        "integrations.calendar.label": "Kalender",
        "integrations.calendar.google": "Google",
        "integrations.calendar.microsoft": "Microsoft",
        "integrations.calendar.other": "Anderer Anbieter",
        "integrations.calendar.none_explicit": "Kein Kalender",
        "integrations.calendar.mode_label": "Google-Kalender-Funktion",
        "integrations.calendar.mode_a": "Nur Verfügbarkeit prüfen",
        "integrations.calendar.mode_b": "Verfügbarkeit prüfen und bestätigte Termine eintragen",
        "integrations.calendar.mode_a_rights": (
            "Karrierekrake fragt Google nur nach freien/belegten Zeiten. "
            "Termintitel und Beschreibungen werden nicht gelesen. "
            "Daten bleiben auf diesem PC; es gibt keinen Karrierekrake-Server."
        ),
        "integrations.calendar.mode_b_rights": (
            "Zusätzlich zu freien/belegten Zeiten darf Karrierekrake nach deiner "
            "Zustimmung Termine in deinen eigenen Kalender eintragen. "
            "Kein automatisches Annehmen von Einladungen. "
            "Daten bleiben auf diesem PC; es gibt keinen Karrierekrake-Server."
        ),
        "integrations.calendar.mode_a_confirm": (
            "Google-Konto verbinden (nur Verfügbarkeit)?\n\n"
            "Es werden nur freie und belegte Zeiten abgefragt. "
            "Termindetails bleiben privat. Verbindung läuft direkt zu Google."
        ),
        "integrations.calendar.mode_b_confirm": (
            "Google-Konto verbinden (Verfügbarkeit + Termine eintragen)?\n\n"
            "Karrierekrake darf freie/belegte Zeiten lesen und nach deiner "
            "Freigabe Termine in deinen eigenen Kalender schreiben. "
            "Verbindung läuft direkt zu Google — kein Karrierekrake-Server."
        ),
        "integrations.no_fallback_hint": (
            "Gmail und Google Kalender können unabhängig verbunden werden. "
            "Bei Verbindungsproblemen bitte das betroffene Google-Konto neu verbinden."
        ),
        "integrations.status.unknown": "Status: unbekannt",
        "integrations.connect_caldav": 'CalDAV-Kalender verbinden',
        "integrations.connect_imap": 'IMAP-Postfach verbinden',
        "integrations.credentials_hint": 'Zugangsdaten werden im Passwortspeicher des Betriebssystems gespeichert. Falls nötig, nutze ein App-Passwort deines Anbieters.',
        "integrations.server": 'Server',
        "integrations.username": 'Benutzername',
        "integrations.password": 'Passwort / App-Passwort',
        "integrations.select_calendar": 'Kalender auswählen',
        "integrations.status.checking": "Verbindung wird geprüft…",
        "integrations.status.none": "Status: nicht gewählt",
        "integrations.status.connected": "Status: verbunden",
        "integrations.status.not_connected": "Status: nicht verbunden (API-Probe fehlt oder fehlgeschlagen)",
        "integrations.status.probe_required": "Status: Token vorhanden — API-Probe ausstehend",
        "integrations.connect_microsoft_mail": "Microsoft-Mail verbinden",
        "integrations.connect_microsoft_calendar": "Microsoft-Kalender verbinden",
        "integrations.disconnect_selected": "Gewählte Verbindung trennen",
        "integrations.wrong_mail_provider": "Bitte zuerst den passenden E-Mail-Anbieter wählen.",
        "integrations.wrong_calendar_provider": "Bitte zuerst den passenden Kalender-Anbieter wählen.",
        "integrations.microsoft_client_missing": (
            "Microsoft-Client-ID fehlt. Setze microsoft_client_id in den Einstellungen "
            "oder die Umgebungsvariable KARRIEREKRAKE_MS_CLIENT_ID "
            "(Azure-App-Registrierung, öffentlicher Client / PKCE)."
        ),
        "integrations.microsoft_browser_opened": "Systembrowser geöffnet — Anmeldung dort abschließen.",
        "integrations.probe_failed": "Anmeldung speicherte ein Token, aber die API-Probe schlug fehl. Nicht als verbunden markiert.",
        "privacy.connect_gmail": "Gmail verbinden (nur Lesen)",
        "privacy.connect_gmail_confirm": (
            "Karrierekrake fordert nur gmail.readonly an, um Bewerbungsmails "
            "zuzuordnen. Kein Senden/Ändern. Systembrowser wird geöffnet."
        ),
        "privacy.connect_calendar": "Google-Kalender verbinden",
        "privacy.connect_calendar_confirm": (
            "Google-Kalender verbinden? Die Rechte hängen vom gewählten Modus "
            "(nur Verfügbarkeit bzw. Verfügbarkeit + Termine) ab."
        ),
        "privacy.connect_ok": "Google-Verbindung hergestellt.",
        "privacy.connect_failed": (
            "Google-Verbindung fehlgeschlagen. Prüfe Clientdatei, Netzwerk und "
            "versuche es erneut — oder brich bewusst ab und überspringe."
        ),
        "privacy.connect_cancelled": (
            "Anmeldung abgebrochen. Es wurde nichts verbunden — "
            "du kannst es jederzeit erneut versuchen."
        ),
        "privacy.connect_missing_client": (
            "Google-Clientdatei fehlt. Lege die Desktop-OAuth-Datei unter "
            "private/gmail_credentials.json ab (Google Cloud Console → "
            "OAuth-Client Typ Desktop). Dann erneut verbinden."
        ),
        "privacy.connect_libs_missing": (
            "Google-Bibliotheken fehlen in dieser Installation."
        ),
        "privacy.connect_production_not_ready": (
            "Google-OAuth ist für Produktion noch nicht freigegeben "
            "(Datenschutz-/Homepage-URL oder Verifizierung). "
            "Einrichtungsschritt: OAuth-Consent in der Google Cloud Console vervollständigen."
        ),
        "privacy.connect_client_config": (
            "Google-Clientkonfiguration ungültig (Redirect/Port). "
            "Prüfe den Desktop-OAuth-Client und GMAIL_OAUTH_PORT."
        ),
        "privacy.connect_keyring": (
            "Tokens konnten nicht sicher gespeichert werden (System-Schlüsselbund). "
            "Schlüsselbund freigeben und erneut verbinden."
        ),
        "privacy.connect_revoked": (
            "Die gespeicherte Google-Anmeldung wurde widerrufen oder ist abgelaufen. "
            "Bitte erneut verbinden."
        ),
        "privacy.connect_probe_failed": (
            "Anmeldung möglich, aber die Google-API antwortete nicht. "
            "Netzwerk prüfen und erneut versuchen."
        ),
        "privacy.connect_partial": (
            "Teilweise Zustimmung: nicht alle angeforderten Rechte wurden gewährt. "
            "Betroffene Funktionen bleiben deaktiviert."
        ),
        "privacy.connect_ms_cancelled": (
            "Microsoft-Anmeldung abgebrochen. Es wurde nichts verbunden."
        ),
        "privacy.connect_ms_failed": "Microsoft-Verbindung fehlgeschlagen ({detail}).",
        "wizard.step_integrations_title": "3 · Mail & Kalender (optional)",
        "wizard.step_integrations_body": (
            "Optional: Postfach und Kalender verbinden. Du kannst diesen Schritt "
            "überspringen und später unter Einstellungen → Integrationen nachholen."
        ),
        "wizard.integrations_skip": "Ohne Verbindung weiter",
        "wizard.integrations_google": "Google",
        "wizard.integrations_gmail": "Gmail (nur Lesen)",
        "wizard.integrations_gcal": "Google-Kalender",
        "wizard.integrations_both": "Gmail und Kalender",
        "wizard.integrations_microsoft_mail": "Microsoft-Mail",
        "wizard.integrations_microsoft_cal": "Microsoft-Kalender",
        "wizard.integrations_connect": "Gewähltes verbinden…",
        "wizard.integrations_status_idle": "Noch nicht verbunden — überspringen ist in Ordnung.",
        "wizard.integrations_status_ok": "Verbunden.",
        "wizard.integrations_status_failed": (
            "Verbindung nicht hergestellt (kein erfolgreicher Login gespeichert)."
        ),
        "wizard.reopen": "Einrichtungsassistent erneut öffnen",
        "settings.source_company_sites_hint": (
            "Unternehmensseiten: Websuche nach Karriere- und Stellenseiten plus "
            "öffentliche Greenhouse-/Lever-Boards. Nur ausgelesene Stellenanzeigen; "
            "nicht jede Website kann automatisch gelesen werden."
        ),
}
