"""Methoden von SettingsPage (ausgelagert aus settings.py wegen Dateigröße)."""

from __future__ import annotations

from pathlib import Path
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox
from desktop.design_system.polish import apply_button_icon
from desktop.i18n import escape_mnemonic, tr
from desktop.widgets.about_dialog import AboutDialog
from desktop.pages.settings_layout import SOURCES, _SETTINGS_NAV_KEYS


class _SettingsSectionsMixin:
    """Teil von SettingsPage; nur zusammen mit SettingsPage nutzbar."""

    def _annotate_a11y_controls(self) -> None:
        from desktop.design_system.a11y import annotate_button, wire_form_row

        wire_form_row(self.lang_label, self.lang_combo)
        wire_form_row(self.theme_label, self.theme_combo)
        annotate_button(self.high_contrast)
        annotate_button(self.save_btn)
        for btn in (
            self.privacy_connect_gmail_btn,
            self.privacy_connect_cal_btn,
            self.privacy_export_btn,
            self.privacy_disconnect_btn,
            self.privacy_mail_btn,
            self.privacy_cal_btn,
            self.privacy_logs_btn,
            self.privacy_all_btn,
            self.check_browser_btn,
            self.repair_browser_btn,
            self.about_btn,
            self.open_logs_btn,
        ):
            annotate_button(btn)

    def _open_cloud_ai_dialog(self) -> None:
        from desktop.widgets.cloud_ai_dialog import CloudAiDialog

        CloudAiDialog(self).exec()
        self._refresh_cloud_ai_status()

    def _refresh_cloud_ai_status(self) -> None:
        from desktop.widgets.cloud_ai_dialog import cloud_ai_summary

        self.cloud_ai_status.setText(cloud_ai_summary())
        self.cloud_ai_btn.setText(tr("cloud_ai.open"))

    def retranslate_ui(self) -> None:
        self.header.set_texts(tr("nav.settings"))
        self.updates.retranslate()
        for i, key in enumerate(_SETTINGS_NAV_KEYS):
            item = self.nav.item(i)
            if item is not None:
                item.setText(tr(key))
        self.section_general.setText(tr("settings.nav.general"))
        self._refresh_cloud_ai_status()
        self.section_automation.setText(tr("settings.nav.automation"))
        self.section_communication.setText(tr("settings.nav.communication"))
        self.section_integrations.setText(tr("settings.nav.integrations"))
        self.section_privacy.setText(tr("settings.nav.privacy"))
        self.section_advanced.setText(tr("settings.nav.advanced"))
        self.safety_toggle.setText(tr("settings.safety_limits"))
        self.danger_toggle.setText(tr("settings.danger_zone"))
        self.oauth_box.setTitle(tr("settings.nav.integrations"))
        self.danger_box.setTitle(tr("settings.danger_zone"))
        self.privacy_box.setTitle(escape_mnemonic(tr("privacy.title")))
        self.privacy_intro.setText(tr("privacy.intro"))
        if hasattr(self, "lbl_mail_provider"):
            self.lbl_mail_provider.setText(tr("integrations.mail.label"))
            self.lbl_calendar_provider.setText(tr("integrations.calendar.label"))
            self.lbl_calendar_mode.setText(tr("integrations.calendar.mode_label"))
            mode_cur = self.calendar_google_mode.currentData()
            self.calendar_google_mode.blockSignals(True)
            self.calendar_google_mode.clear()
            self.calendar_google_mode.addItem(tr("integrations.calendar.mode_a"), "A")
            self.calendar_google_mode.addItem(tr("integrations.calendar.mode_b"), "B")
            midx = self.calendar_google_mode.findData(mode_cur or "A")
            self.calendar_google_mode.setCurrentIndex(midx if midx >= 0 else 0)
            self.calendar_google_mode.blockSignals(False)
            self._update_calendar_mode_rights()
            self.provider_hint.setText("Kostenlos: Du verbindest dein Postfach mit einem App-Passwort und deinen Kalender per Link oder Datei (Google, Samsung, Apple, Outlook). Die Schritte erklärt dir das jeweilige Fenster. Die direkte Anmeldung bei Google kommt später mit Premium.")
            # refresh combo labels
            for combo, keys in (
                (
                    self.mail_provider,
                    [
                        ("integrations.mail.none", "none"),
                        ("integrations.mail.other", "generic_imap"),
                        ("integrations.mail.google", "google_gmail"),
                    ],
                ),
                (
                    self.calendar_provider,
                    [
                        ("integrations.calendar.other", "generic_caldav"),
                        ("free.calendar.ics", "local_ics"),
                        ("integrations.calendar.google", "google_calendar"),
                        ("integrations.calendar.none_explicit", "none"),
                    ],
                ),
            ):
                cur = combo.currentData()
                combo.clear()
                for key, data in keys:
                    labels = {
                        "generic_imap": "Gmail / WEB.DE / T-Online / Outlook · kostenlos",
                        "generic_caldav": "Apple / iCloud · CalDAV (kostenlos)",
                        "local_ics": "Google / Samsung / Apple · ICS-Datei (kostenlos)",
                        "google_gmail": "Google Gmail · Premium, bald verfügbar",
                        "google_calendar": "Google Kalender · Premium, bald verfügbar",
                    }
                    combo.addItem(labels.get(data, tr(key)), data)
                idx = combo.findData(cur)
                combo.setCurrentIndex(idx if idx >= 0 else 0)
            self.mail_status.setText(tr("integrations.status.unknown"))
            self.calendar_status.setText(tr("integrations.status.unknown"))
        self.privacy_connect_gmail_btn.setText("E-Mail kostenlos verbinden …")
        self.privacy_connect_cal_btn.setText("Kalender kostenlos verbinden / importieren …")
        self.privacy_export_btn.setText(tr("privacy.export"))
        self.settings_export_btn.setText(tr("settings.transfer_export"))
        self.settings_export_btn.setToolTip(tr("settings.transfer_tip"))
        self.settings_import_btn.setText(tr("settings.transfer_import"))
        self.settings_import_btn.setToolTip(tr("settings.transfer_tip"))
        self.privacy_disconnect_btn.setText(tr("integrations.disconnect_selected"))
        self.privacy_mail_btn.setText(tr("privacy.delete_mail"))
        self.privacy_cal_btn.setText(tr("privacy.delete_calendar"))
        self.privacy_logs_btn.setText(tr("privacy.delete_logs"))
        self.privacy_all_btn.setText(tr("privacy.delete_all"))
        self.general_box.setTitle(tr("settings.general"))
        self.appear_box.setTitle(tr("settings.general"))
        self.src_box.setTitle(tr("settings.sources"))
        self.search_box.setTitle(tr("settings.search"))
        self.mode_box.setTitle(tr("settings.mode"))
        self.apply_box.setTitle(tr("settings.auto_apply"))
        self.bg_box.setTitle(tr("settings.automation"))
        self.br_box.setTitle(tr("settings.browser"))
        self.diag_box.setTitle(tr("settings.advanced"))
        self.diag_intro.setText(tr("settings.open_diagnose_logs"))
        self.open_logs_btn.setText(tr("settings.open_diagnose_logs"))
        self.apply_test_btn.setText(tr("btn.apply_test"))
        self.clear_jobs_btn.setText(tr("btn.clear_jobs"))
        self.lang_label.setText(tr("settings.language"))
        self.theme_label.setText(tr("settings.theme"))
        self.high_contrast.setText(tr("a11y.high_contrast"))
        self.high_contrast.setToolTip(tr("a11y.high_contrast_hint"))
        self.start_windows.setText(tr("settings.start_windows"))
        self.minimize_tray.setText(tr("settings.minimize_tray"))
        self.lang_combo.setItemText(0, tr("lang.de"))
        self.lang_combo.setItemText(1, tr("lang.en"))
        self.theme_combo.setItemText(0, tr("settings.theme.system"))
        self.theme_combo.setItemText(1, tr("settings.theme.light"))
        self.theme_combo.setItemText(2, tr("settings.theme.dark"))
        for key, label in SOURCES:
            text = tr("settings.company_sites") if key == "company_sites" else label
            self.source_checks[key].setText(text)
        self.mode_search.setText(tr("settings.mode.search"))
        self.mode_review.setText(tr("settings.mode.review"))
        self.mode_auto.setText(tr("settings.mode.auto"))
        self.dry_run.setText(tr("settings.dry_run"))
        self.lbl_published.setText(tr("settings.published_days"))
        self.lbl_min_match_dash.setText(tr("settings.min_match_dash"))
        self.lbl_max_distance.setText(tr("settings.max_distance"))
        self._refresh_home_notice()
        self.lbl_search_mode.setText(tr("settings.search_mode"))
        self.lbl_jobs_per_search.setText(tr("settings.jobs_per_search"))
        cur_mode = self.search_mode.currentData()
        self.search_mode.setItemText(0, tr("settings.search_mode.discovery"))
        self.search_mode.setItemText(1, tr("settings.search_mode.explicit"))
        idx = self.search_mode.findData(cur_mode)
        if idx >= 0:
            self.search_mode.setCurrentIndex(idx)
        # Refresh Max label translation-agnostic (numeric data preserved)
        for i in range(self.jobs_per_search.count()):
            data = self.jobs_per_search.itemData(i)
            if data == 0:
                self.jobs_per_search.setItemText(i, tr("settings.jobs_per_search.max"))
        self.lbl_min_match_apply.setText(tr("settings.min_match_apply"))
        self.lbl_max_per_run.setText(tr("settings.max_per_run"))
        self.lbl_max_per_day.setText(tr("settings.max_per_day"))
        self.lbl_max_fail.setText(tr("settings.max_fail"))
        self.lbl_delay.setText(tr("settings.delay"))
        self.auto_cover.setText(tr("settings.auto_cover"))
        self.cover_templates_btn.setText(tr("templates.open"))
        self.auto_submit.setText(tr("settings.auto_submit"))
        if hasattr(self, "life_box"):
            self.life_box.setTitle(tr("settings.lifecycle"))
            self.lbl_preferred_contact.setText(tr("settings.preferred_contact"))
            self.phone_available.setText(tr("settings.phone_available"))
            self.lbl_tel_avail.setText(tr("settings.telephone_availability"))
            self.lbl_working_hours.setText(tr("settings.working_hours"))
            self.lbl_follow_up_days.setText(tr("settings.follow_up_days"))
            self.lbl_ghosted_days.setText(tr("settings.ghosted_days"))
            self.lbl_archive_after_days.setText(tr("settings.archive_after_days"))
            self.reply_popups.setText(tr("settings.reply_popups"))
            self.archive_after_days.setSpecialValueText(tr("settings.archive_never"))
            self.archive_after_days.setToolTip(tr("settings.archive_after_days_tip"))
            self.followup_enabled.setText(tr("settings.followup_enabled"))
            self.followup_reminders_enabled.setText(tr("settings.followup_reminders_enabled"))
            self.email_draft_only.setText(tr("settings.email_draft_only"))
            self.allow_employer_email_send.setText(tr("settings.allow_employer_email_send"))
        if hasattr(self, "guenther_box"):
            self.guenther_box.setTitle(tr("settings.guenther"))
            self.lbl_guenther_model.setText(tr("settings.guenther_model"))
            self.guenther_hint.setText(tr("settings.guenther_hint"))
            if hasattr(self, "guenther_model_fixed"):
                self.guenther_model_fixed.setText(tr("settings.guenther_model.sole"))
            if hasattr(self, "cv_import_title"):
                self.cv_import_title.setText(tr("settings.cv_import_path_title"))
                self.cv_import_body.setText(tr("settings.cv_import_path_body"))
            if hasattr(self, "wizard_reopen_btn"):
                self.wizard_reopen_btn.setText(tr("wizard.reopen"))
            if hasattr(self, "local_llm_cv_parsing"):
                self.local_llm_cv_parsing.setText(tr("settings.local_llm_cv_parsing"))
                self._sync_local_llm_cv_hint()
            self._refresh_guenther_status_labels()
        self.run_auto.setText(tr("settings.run_auto"))
        self.lbl_schedule.setText(tr("settings.schedule"))
        self.lbl_interval.setText(tr("settings.interval"))
        self.lbl_times.setText(tr("settings.times"))
        self.paused.setText(tr("settings.paused"))
        # rebuild schedule items preserving data
        current = self.schedule_mode.currentData()
        self.schedule_mode.clear()
        for key in (
            "settings.schedule.on_login",
            "settings.schedule.every",
            "settings.schedule.once",
            "settings.schedule.twice",
            "settings.schedule.custom",
        ):
            data = {
                "settings.schedule.on_login": "on_login",
                "settings.schedule.every": "every_x_hours",
                "settings.schedule.once": "once_daily",
                "settings.schedule.twice": "twice_daily",
                "settings.schedule.custom": "custom",
            }[key]
            self.schedule_mode.addItem(tr(key), data)
        idx = self.schedule_mode.findData(current)
        self.schedule_mode.setCurrentIndex(idx if idx >= 0 else 1)
        self.custom_times.setPlaceholderText("08:00, 17:00")
        self.check_browser_btn.setText(tr("btn.check_browser"))
        self.repair_browser_btn.setText(tr("btn.repair_browser"))
        self.open_logs_btn.setText(tr("settings.open_diagnose_logs"))
        self.about_btn.setText(tr("about.open"))
        self.save_btn.setText(tr("btn.save_settings"))
        apply_button_icon(self.save_btn, "save", color="#ffffff")
        self._annotate_a11y_controls()

    def _sync_local_llm_cv_hint(self) -> None:
        if not hasattr(self, "local_llm_cv_hint"):
            return
        self.local_llm_cv_parsing.setEnabled(False)
        self.local_llm_cv_parsing.setChecked(False)
        self.local_llm_cv_parsing.setToolTip(tr("settings.local_llm_cv_unavailable"))
        self.local_llm_cv_hint.setText(tr("settings.local_llm_cv_disabled_hint"))

    def _refresh_guenther_status_labels(self) -> None:
        if not hasattr(self, "guenther_writer_status"):
            return
        from guenther.setup_models import SETUP_MODEL_CATALOG, selected_model_id
        mid = selected_model_id()
        if mid and hasattr(self, "guenther_model_fixed"):
            self.guenther_model_fixed.setText(SETUP_MODEL_CATALOG[mid]["display_name"])
        # Günther is always on — no user toggle. Status only reflects model readiness.
        writer_ok = False
        try:
            from core.cv_llm_runtime import resolve_cv_model_path

            writer_ok = resolve_cv_model_path() is not None
        except Exception:
            writer_ok = False
        if writer_ok:
            self.guenther_writer_status.setText(tr("settings.guenther_writer_status_on"))
        else:
            self.guenther_writer_status.setText(tr("settings.guenther_writer_unavailable"))
        cv_ok = False
        try:
            from core.cv_llm_runtime import resolve_cv_model_path
            from importlib.util import find_spec

            model_ok = resolve_cv_model_path() is not None
            try:
                docpick_ok = find_spec("docpick") is not None
            except Exception:
                docpick_ok = False
            # Status rendering must not load optional native DLLs on the UI thread.
            cv_ok = bool(model_ok and docpick_ok and find_spec("llama_cpp") is not None)
        except Exception:
            cv_ok = False
        if hasattr(self, "cv_import_status"):
            self.cv_import_status.setText(
                tr("settings.cv_import_status_ready")
                if cv_ok
                else tr("settings.cv_import_status_unavailable")
            )

    def _model_setup_ready(self, model_id):
        cfg = self.config_service.load()
        cfg.settings.guenther_model = model_id
        self.config_service.save(cfg)
        self._refresh_guenther_status_labels()
        self.settings_saved.emit()

    def show_updates(self) -> None:
        self.nav.setCurrentRow(0)
        from PySide6.QtWidgets import QScrollArea
        scroll = self.updates.parentWidget()
        while scroll is not None and not isinstance(scroll, QScrollArea):
            scroll = scroll.parentWidget()
        if scroll is not None:
            scroll.ensureWidgetVisible(self.updates)
        self.updates.install_button.setFocus()

    def show_model_setup(self) -> None:
        """Scroll to the model choice (used after a CV import that did not fit in memory)."""
        from PySide6.QtWidgets import QScrollArea

        panel = self.model_setup
        page = panel.parentWidget()
        while page is not None:
            idx = self.stack.indexOf(page)
            if idx >= 0:
                self.nav.setCurrentRow(idx)
                break
            page = page.parentWidget()
        scroll = panel.parentWidget()
        while scroll is not None and not isinstance(scroll, QScrollArea):
            scroll = scroll.parentWidget()
        if scroll is not None:
            scroll.ensureWidgetVisible(panel)
        panel.setFocus()

    def _reopen_setup_wizard(self) -> None:
        from desktop.wizard import FirstRunWizard

        wizard = FirstRunWizard(self.config_service, self, force=True)
        wizard.exec()
        self.load_from_config()
        parent = self.window()
        if parent is not None and hasattr(parent, "refresh_all"):
            parent.refresh_all()  # type: ignore[attr-defined]

    def _open_diagnose_logs(self) -> None:
        parent = self.window()
        if parent is not None and hasattr(parent, "open_diagnose_logs"):
            parent.open_diagnose_logs()  # type: ignore[attr-defined]

    def _request_apply_test(self) -> None:
        parent = self.window()
        if parent is not None and hasattr(parent, "run_application_test"):
            parent.run_application_test()  # type: ignore[attr-defined]

    def _request_clear_jobs(self) -> None:
        parent = self.window()
        if parent is not None and hasattr(parent, "clear_job_data"):
            parent.clear_job_data()  # type: ignore[attr-defined]

    def open_about(self) -> None:
        AboutDialog(self, data_dir=self.config_service.dirs["root"]).exec()

    def _change_place(self) -> None:
        parent = self.window()
        if parent is not None and hasattr(parent, "edit_search_home"):
            parent.edit_search_home()

    def _refresh_home_notice(self) -> None:
        """Re-read home resolution. No PLZ is guessed."""
        from core.location import home_location_notice
        from desktop.pages.dashboard import bind_home_notice_label

        cfg = self.config_service.load()
        bind_home_notice_label(
            self.home_notice,
            home_location_notice(cfg.profile.location, cfg),
            self.change_place_btn,
        )

    def _check_device(self) -> None:
        if not self.model_setup.busy:
            self.model_setup.refresh_recommendation()

    def _save_dry_run(self, enabled: bool) -> None:
        """Apply this setting immediately for subsequent runs."""
        cfg = self.config_service.load()
        cfg.settings.dry_run = enabled
        self.config_service.save(cfg)
        self.settings_saved.emit()

    def _set_browser_busy(self, busy: bool) -> None:
        self._browser_busy = busy
        self.check_browser_btn.setEnabled(not busy)
        self.repair_browser_btn.setEnabled(not busy)

    def _privacy_life(self):
        return self.config_service.privacy_lifecycle()

    def _open_cover_templates(self) -> None:
        from desktop.widgets.cover_templates_dialog import CoverTemplatesDialog

        CoverTemplatesDialog(self.config_service, self).exec()

    def _export_settings_file(self) -> None:
        from datetime import date

        from core.settings_transfer import export_all
        from desktop import __version__

        path, _ = QFileDialog.getSaveFileName(self, tr("settings.transfer_export"),
                                              f"Karrierekrake_Einstellungen_{date.today().isoformat()}.json", "JSON (*.json)")
        if not path:
            return
        try:
            export_all(self.config_service.load(), path, app_version=__version__)
        except OSError:
            QMessageBox.warning(self, tr("nav.settings"), tr("apps.export_failed"))
            return
        QMessageBox.information(self, tr("nav.settings"), tr("settings.transfer_exported", path=path))

    def _import_settings_file(self) -> None:
        from core.settings_transfer import SettingsImportError, import_all
        from desktop.widgets.confirm_dialog import confirm_action

        path, _ = QFileDialog.getOpenFileName(self, tr("settings.transfer_import"), "", "JSON (*.json)")
        if not path:
            return
        if not confirm_action(self, tr("settings.transfer_import"), tr("settings.transfer_confirm"),
                              confirm_text=tr("settings.transfer_import_go")):
            return
        try:
            cfg, applied, skipped, _profile = import_all(self.config_service.load(), path)
        except (OSError, ValueError, SettingsImportError):
            QMessageBox.warning(self, tr("nav.settings"), tr("settings.transfer_invalid"))
            return
        errors = self.config_service.validate(cfg)
        if errors:
            QMessageBox.warning(self, tr("nav.settings"), "\n".join(errors))
            return
        self.config_service.save(cfg)
        self.load_from_config()
        self.appearance_changed.emit()
        self.settings_saved.emit()
        QMessageBox.information(self, tr("nav.settings"),
                                tr("settings.transfer_imported", applied=str(len(applied)), skipped=str(len(skipped))))

    def _create_local_backup(self):
        """Explicit user-selected folder and archive; never uploads data."""
        from core.privacy.local_backup import create_backup
        source = QFileDialog.getExistingDirectory(self, 'Lokalen Datenordner auswählen')
        if not source:
            return
        destination, _ = QFileDialog.getSaveFileName(
            self, 'Backup speichern', 'karrierekrake-backup.zip', 'ZIP-Archiv (*.zip)')
        if not destination:
            return
        self._run_backup_operation(
            lambda cancelled: create_backup(Path(source), Path(destination), cancelled=cancelled),
            'Backup erstellt und überprüft.')

    def _cancel_backup_operation(self):
        worker = getattr(self, '_backup_worker', None)
        if worker is not None:
            worker.request_cancel()
        self.local_backup_cancel_btn.setEnabled(False)

    def _verify_local_backup(self):
        from core.privacy.local_backup import verify_backup
        archive, _ = QFileDialog.getOpenFileName(self, 'Backup auswählen', '', 'ZIP-Archiv (*.zip)')
        if archive:
            self._run_backup_operation(lambda cancelled: verify_backup(Path(archive), cancelled=cancelled),
                                       'Alle Dateien erfolgreich geprüft.')

    def _restore_local_backup(self):
        from core.privacy.local_backup import restore_to_empty_directory
        archive, _ = QFileDialog.getOpenFileName(self, 'Backup auswählen', '', 'ZIP-Archiv (*.zip)')
        if not archive:
            return
        destination = QFileDialog.getExistingDirectory(self, 'Leeren Wiederherstellungsordner auswählen')
        if destination:
            self._run_backup_operation(
                lambda cancelled: restore_to_empty_directory(Path(archive), Path(destination), cancelled=cancelled),
                'Backup in den gewählten Ordner wiederhergestellt. Aktive App-Daten wurden nicht ersetzt.')

    def _cancel_privacy_export(self):
        worker = getattr(self, '_privacy_export_worker', None)
        if worker is not None:
            worker.request_cancel()
        self.privacy_export_cancel_btn.setEnabled(False)

    def _cancel_account_task(self) -> None:
        worker = getattr(self, "_account_worker", None)
        if worker is not None:
            worker.request_cancel()
        self.account_cancel_btn.setEnabled(False)

    def _privacy_connect_gmail(self) -> None:
        """Primary mail CTA is always the free, provider-neutral IMAP flow.

        Direct Google OAuth remains a separate Premium preview and must never be
        reached from the free connection button, regardless of combo state.
        """
        self._connect_free_mail()

    def _update_calendar_mode_visibility(self) -> None:
        visible = self.calendar_provider.currentData() == "google_calendar"
        for widget in (self.lbl_calendar_mode, self.calendar_google_mode, self.calendar_mode_rights):
            widget.setVisible(visible)

    def _update_calendar_mode_rights(self) -> None:
        mode = str(self.calendar_google_mode.currentData() or "A").upper()
        if mode == "B":
            self.calendar_mode_rights.setText(tr("integrations.calendar.mode_b_rights"))
        else:
            self.calendar_mode_rights.setText(tr("integrations.calendar.mode_a_rights"))

    def _open_provider_setup_guide(self) -> None:
        """Open an offline HTML guide; no network or embedded browser required."""
        from tempfile import gettempdir
        from pathlib import Path
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from integrations.provider_setup_guides import guide_html
        provider = str(self.setup_provider.currentData() or "other")
        target = Path(gettempdir()) / ("karrierekrake-setup-" + provider + ".html")
        target.write_text(guide_html(provider), encoding="utf-8")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def _privacy_connect_calendar(self) -> None:
        """Free calendar: CalDAV or an explicit ICS import/subscription choice."""
        selected = self.calendar_provider.currentData()
        if selected == "generic_caldav":
            self._connect_icloud()
            return
        from desktop.widgets.connection_guide import CalendarConnectDialog

        dialog = CalendarConnectDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if dialog.choice == "link":
            self._connect_private_ics_feed()
        else:
            self._import_calendar_snapshot()

    def _privacy_disconnect_google(self) -> None:
        self._privacy_report(self._privacy_life().disconnect_google(revoke_remote=True))

    def _privacy_delete_mail(self) -> None:
        if self._confirm_delete("privacy.delete_mail_confirm"):
            self._privacy_report(self._privacy_life().delete_mail_cache())

    def _privacy_delete_calendar(self) -> None:
        if self._confirm_delete("privacy.delete_calendar_confirm"):
            self._privacy_report(self._privacy_life().delete_calendar_cache())

    def _privacy_delete_logs(self) -> None:
        if self._confirm_delete("privacy.delete_logs_confirm"):
            self._privacy_report(self._privacy_life().delete_logs())
