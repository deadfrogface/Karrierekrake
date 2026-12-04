"""Bewerbungen — demo list + interactive detail (timeline/actions on detail)."""

from __future__ import annotations

import webbrowser

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.database import Database
from core.models import JobStatus
from desktop.design_system.a11y import set_accessible_name
from desktop.design_system.polish import (
    apply_button_icon,
    footer_actions_layout,
    polish_interactive,
)
from desktop.design_system.v2_chrome import ContentCard, EmptyStatePanel, StatusChip
from desktop.i18n import de_en, tr
from desktop.services import ConfigService
from desktop.status_labels import status_label
from desktop.util.human_time import format_human_datetime
from desktop.viewmodels.case_timeline import build_case_timeline_viewmodel
from desktop.widgets.product_panels import CaseTimelinePanel


STATUS_FILTERS = [
    "",
    JobStatus.QUEUED.value,
    JobStatus.APPLYING.value,
    JobStatus.APPLIED.value,
    JobStatus.NEEDS_REVIEW.value,
    JobStatus.CAPTCHA.value,
    JobStatus.FAILED.value,
    JobStatus.CLOSED.value,
]


class ApplicationsPage(QWidget):
    def __init__(self, config_service: ConfigService, parent=None) -> None:
        super().__init__(parent)
        self.config_service = config_service
        self._records = []
        self._selected_row = -1

        self.stack = QStackedWidget()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(self.stack)

        # --- List surface (demo) ---
        list_page = QWidget()
        list_l = QVBoxLayout(list_page)
        list_l.setContentsMargins(24, 16, 24, 16)
        list_l.setSpacing(12)

        self.page_title = QLabel()
        self.page_title.setObjectName("PageTitle")
        self.page_subtitle = QLabel()
        self.page_subtitle.setObjectName("PageSubtitle")
        self.page_subtitle.setWordWrap(True)
        list_l.addWidget(self.page_title)
        list_l.addWidget(self.page_subtitle)

        # Two rows so nothing gets squeezed on a laptop window or at 200 % scaling:
        # search, status and sort on top; filters and actions below.
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)
        left_tools = QHBoxLayout()
        left_tools.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("apps.search_placeholder"))
        self.search.setMinimumWidth(200)
        self.search.setMaximumWidth(420)
        self.search.textChanged.connect(self.refresh)
        self.status = QComboBox()
        self.status.setMinimumWidth(160)
        self.status.addItem("", "")
        for s in STATUS_FILTERS:
            if s:
                self.status.addItem(s, s)
        self.status.currentIndexChanged.connect(self.refresh)
        self.lbl_status = QLabel()
        self.lbl_status.hide()  # demo embeds status in control
        left_tools.addWidget(self.search, stretch=1)
        left_tools.addWidget(self.status)
        filter_row = QHBoxLayout()
        filter_row.setSpacing(16)
        self.show_archive = QCheckBox()
        self.show_archive.toggled.connect(self.refresh)
        filter_row.addWidget(self.show_archive)
        self.starred_only = QCheckBox()
        self.starred_only.toggled.connect(self.refresh)
        filter_row.addWidget(self.starred_only)
        filter_row.addStretch(1)
        self.refresh_btn = QPushButton("↻")
        self.refresh_btn.setObjectName("SecondaryButton")
        self.refresh_btn.setMinimumWidth(36)
        self.refresh_btn.clicked.connect(self.refresh)
        filter_row.addWidget(self.refresh_btn)
        toolbar.addLayout(left_tools, stretch=1)
        sort_row = QHBoxLayout()
        self.lbl_sort = QLabel()
        self.sort = QComboBox()
        self.sort.setMinimumWidth(150)
        self.sort.addItem("", "updated")
        self.sort.addItem("", "company")
        self.sort.addItem("", "status")
        self.sort.currentIndexChanged.connect(self.refresh)
        sort_row.addWidget(self.lbl_sort)
        sort_row.addWidget(self.sort)
        # Overview for one's own records or the employment agency (PDF or Excel/CSV).
        self.export_btn = QPushButton()
        self.export_btn.setObjectName("SecondaryButton")
        self.export_btn.clicked.connect(self._export_overview)
        filter_row.addWidget(self.export_btn)
        toolbar.addLayout(sort_row)
        list_l.addLayout(toolbar)
        list_l.addLayout(filter_row)

        self.alert = QFrame()
        self.alert.setObjectName("Card")
        alert_l = QHBoxLayout(self.alert)
        self.alert_text = QLabel()
        self.alert_text.setWordWrap(True)
        self.alert_btn = QPushButton()
        self.alert_btn.setObjectName("SecondaryButton")
        self.alert_btn.clicked.connect(self.show_review_only)
        alert_l.addWidget(self.alert_text, stretch=1)
        alert_l.addWidget(self.alert_btn)
        self.alert.hide()
        list_l.addWidget(self.alert)

        self.review_btn = QPushButton()
        self.review_btn.setObjectName("SecondaryButton")
        self.review_btn.clicked.connect(self.show_review_only)
        self.review_btn.hide()  # use alert CTA / status filter instead of permanent wall
        # Compatibility aliases (preview/open live on detail)
        self.open_btn = QPushButton()
        self.open_btn.hide()
        self.open_btn.clicked.connect(self.open_selected)
        self.preview_btn = QPushButton()
        self.preview_btn.hide()
        self.preview_btn.clicked.connect(self.preview_selected)

        content_wrap = QWidget()
        content_l = QVBoxLayout(content_wrap)
        content_l.setContentsMargins(0, 0, 0, 0)
        content_l.setSpacing(0)

        self.table = QTableWidget(0, 5)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(False)
        self.table.itemSelectionChanged.connect(self._on_selection)
        self.table.doubleClicked.connect(self._open_detail)
        self.table.cellClicked.connect(lambda *_: self._open_detail())
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

        self.empty = EmptyStatePanel()
        self.empty.setVisible(False)
        self.empty.action_btn.clicked.connect(self._go_jobs)
        content_l.addWidget(self.table, 1)
        content_l.addWidget(self.empty, 1)
        list_l.addWidget(content_wrap, stretch=1)
        self.stack.addWidget(list_page)

        # --- Detail surface ---
        detail_page = QWidget()
        detail_l = QVBoxLayout(detail_page)
        detail_l.setContentsMargins(16, 12, 16, 16)
        detail_l.setSpacing(12)
        top = QHBoxLayout()
        self.back_btn = QPushButton()
        self.back_btn.setObjectName("SecondaryButton")
        self.back_btn.clicked.connect(self._back_to_list)
        top.addWidget(self.back_btn)
        top.addStretch()
        detail_l.addLayout(top)

        head = ContentCard()
        hb = head.body()
        self.detail_title = QLabel()
        self.detail_title.setObjectName("PageTitle")
        self.detail_title.setWordWrap(True)
        self.detail_company = QLabel()
        self.detail_company.setObjectName("PageSubtitle")
        self.detail_status = StatusChip("", kind="info")
        title_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.addWidget(self.detail_title)
        title_col.addWidget(self.detail_company)
        title_row.addLayout(title_col, stretch=1)
        title_row.addWidget(self.detail_status)
        hb.addLayout(title_row)
        detail_l.addWidget(head)

        from desktop.widgets.evidence_rail import EvidenceRail

        self.rail = EvidenceRail()
        detail_l.addWidget(self.rail)
        self.timeline = CaseTimelinePanel()
        detail_l.addWidget(self.timeline, 1)

        self.confirm_sent_btn = QPushButton(de_en("Als gesendet bestätigen", "Confirm as sent"))
        self.confirm_sent_btn.setObjectName("SecondaryButton")
        self.confirm_sent_btn.setToolTip(de_en("Du hast die Bewerbung selbst abgeschickt? Dann halte das hier als Beleg fest.",
                                              "You sent the application yourself? Record that here as proof."))
        self.confirm_sent_btn.clicked.connect(self._confirm_sent)
        self.confirm_sent_btn.hide()
        self._detail_case_id = ""
        self.withdraw_btn = QPushButton()
        self.withdraw_btn.setObjectName("SecondaryButton")
        self.withdraw_btn.clicked.connect(self._withdraw)
        self.folder_btn = QPushButton()
        self.folder_btn.setObjectName("SecondaryButton")
        self.folder_btn.clicked.connect(self._save_folder)
        self.ad_btn = QPushButton()
        self.ad_btn.setObjectName("SecondaryButton")
        self.ad_btn.clicked.connect(self._show_ad)
        self.star_btn = QPushButton()
        self.star_btn.setObjectName("SecondaryButton")
        self.star_btn.clicked.connect(self._toggle_starred)
        self.archive_btn = QPushButton()
        self.archive_btn.setObjectName("SecondaryButton")
        self.archive_btn.clicked.connect(self._toggle_archived)
        self.detail_open = QPushButton()
        self.detail_open.setObjectName("SecondaryButton")
        self.detail_open.clicked.connect(self.open_selected)
        self.detail_preview = QPushButton()
        self.detail_preview.setObjectName("PrimaryButton")
        self.detail_preview.clicked.connect(self.preview_selected)
        polish_interactive(self.detail_preview)
        detail_l.addLayout(footer_actions_layout(self.withdraw_btn, self.folder_btn, self.ad_btn, self.star_btn, self.archive_btn, self.confirm_sent_btn, self.detail_open, self.detail_preview))
        self.stack.addWidget(detail_page)

        self.retranslate_ui()

    def _export_overview(self) -> None:
        from datetime import date

        from PySide6.QtWidgets import QFileDialog, QMessageBox

        from desktop.services.application_export import export_overview

        cfg = self.config_service.load()
        german = (cfg.settings.language or "de").startswith("de")
        suggested = f"Bewerbungen_{date.today().isoformat()}.pdf" if german else f"applications_{date.today().isoformat()}.pdf"
        path, _filter = QFileDialog.getSaveFileName(
            self, tr("apps.export_title"), suggested, tr("apps.export_filter"))
        if not path:
            return
        try:
            count = export_overview(Database(cfg.db_path), path, applicant=cfg.application.full_name, german=german)
        except OSError:
            QMessageBox.warning(self, tr("apps.export_title"), tr("apps.export_failed"))
            return
        QMessageBox.information(self, tr("apps.export_title"), tr("apps.export_done", count=count, path=path))

    def retranslate_ui(self) -> None:
        self.page_title.setText(tr("apps.page_title"))
        self.export_btn.setText(tr("apps.export"))
        self.page_subtitle.setText(tr("apps.page_subtitle"))
        self.lbl_status.setText(tr("jobs.status"))
        self.show_archive.setText(tr("apps.show_archive"))
        self.starred_only.setText(tr("apps.starred_only"))
        self.ad_btn.setText(tr("apps.ad"))
        self.folder_btn.setText(tr("apps.folder"))
        self.withdraw_btn.setText(tr("withdraw.button"))
        self.folder_btn.setToolTip(tr("apps.folder_tip"))
        self.lbl_sort.setText(tr("apps.sort_label"))
        self.search.setPlaceholderText(tr("apps.search_placeholder"))
        self.status.setItemText(0, tr("jobs.all"))
        for i in range(1, self.status.count()):
            raw = self.status.itemData(i)
            self.status.setItemText(i, status_label(str(raw)))
        sort_labels = {
            "updated": tr("apps.sort_updated"),
            "company": tr("apps.sort_company"),
            "status": tr("apps.sort_status"),
        }
        for i in range(self.sort.count()):
            key = str(self.sort.itemData(i))
            self.sort.setItemText(i, sort_labels.get(key, key))
        self.refresh_btn.setText("↻")
        self.refresh_btn.setToolTip(tr("btn.refresh"))
        set_accessible_name(self.refresh_btn, tr("btn.refresh"))
        self.review_btn.setText(tr("btn.review_only"))
        self.open_btn.setText(tr("btn.open_manual"))
        self.preview_btn.setText(tr("btn.preview_apply"))
        self.detail_open.setText(tr("btn.open_manual"))
        self.detail_preview.setText(tr("btn.preview_apply"))
        apply_button_icon(self.detail_preview, "apply", color="#ffffff")
        self.back_btn.setText(tr("apps.back"))
        set_accessible_name(self.back_btn, tr("apps.back"))
        self.empty.set_texts(
            tr("apps.empty_title"),
            tr("apps.empty_body"),
            action_text=tr("apps.empty_cta"),
        )
        self.alert_btn.setText(tr("apps.alert_cta"))
        self.table.setHorizontalHeaderLabels(
            [
                tr("apps.col_company_role"),
                tr("jobs.status"),
                tr("apps.date"),
                tr("apps.col_next"),
                tr("col.fit"),
            ]
        )

    def show_review_only(self) -> None:
        idx = self.status.findData(JobStatus.NEEDS_REVIEW.value)
        if idx >= 0:
            self.status.setCurrentIndex(idx)
        self.stack.setCurrentIndex(0)
        self.refresh()

    def _on_selection(self) -> None:
        self._selected_row = self.table.currentRow()
        row = self._selected_row
        if row < 0 or row >= len(self._records):
            self.timeline.clear()
            return
        # Keep timeline bound on selection for compatibility; detail page shows it.
        rec = self._records[row]
        cfg = self.config_service.load()
        db = Database(cfg.db_path)
        case = None
        if rec.job_id:
            cases = db.list_cases(limit=500)
            case = next((c for c in cases if c.job_id == rec.job_id), None)
        if case is None:
            self.timeline.clear()
            return
        events = db.list_lifecycle_events(case.id)
        vm = build_case_timeline_viewmodel(case.id, events, current_status=case.status)
        self.timeline.bind(vm)
        self._bind_rail(events, rec.status, case.id)

    def _bind_rail(self, events, status: str, case_id: str = "") -> None:
        from desktop.viewmodels.evidence_rail import DONE, build_evidence_rail

        steps = build_evidence_rail(events, application_status=status)
        self.rail.bind(steps)
        self._detail_case_id = case_id
        self.confirm_sent_btn.setVisible(bool(case_id) and steps[1].state != DONE)

    def _confirm_sent(self) -> None:
        """The person says: I sent this myself. Recorded as their own statement, with its source."""
        if not self._detail_case_id:
            return
        from core.lifecycle import LifecycleEvent, LifecycleEventType

        db = Database(self.config_service.load().db_path)
        db.append_lifecycle_event(LifecycleEvent(
            event_type=LifecycleEventType.APPLICATION_SENT.value, case_id=self._detail_case_id, source="manual",
            idempotency_key="manual-sent:" + self._detail_case_id, payload={"note": "von dir als gesendet bestätigt"}))
        self._open_detail()

    def _open_detail(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._records):
            return
        self._selected_row = row
        rec = self._records[row]
        self.detail_title.setText(rec.position or "—")
        self.detail_company.setText(rec.company or "—")
        self.detail_status.set_status(status_label(rec.status), kind="info")
        self.archive_btn.setText(tr("apps.unarchive") if rec.archived_at else tr("apps.archive"))
        self._show_star(rec.starred)
        cfg = self.config_service.load()
        db = Database(cfg.db_path)
        case = None
        if rec.job_id:
            cases = db.list_cases(limit=500)
            case = next((c for c in cases if c.job_id == rec.job_id), None)
        if case is None:
            self.timeline.clear()
            self._bind_rail([], rec.status)
        else:
            events = db.list_lifecycle_events(case.id)
            vm = build_case_timeline_viewmodel(case.id, events, current_status=case.status)
            self.timeline.bind(vm)
            self._bind_rail(events, rec.status, case.id)
        self.stack.setCurrentIndex(1)

    def _withdraw(self) -> None:
        row = getattr(self, "_selected_row", -1)
        if row < 0 or row >= len(self._records):
            return
        from core.lifecycle import LifecycleEvent
        from desktop.widgets.withdraw_dialog import WithdrawDialog

        rec = self._records[row]
        cfg = self.config_service.load()
        db = Database(cfg.db_path)
        case = next((c for c in db.list_cases(limit=500) if rec.job_id and c.job_id == rec.job_id), None)
        case_dict = {"id": case.id, "contact_name": case.contact_name, "contact_email": case.contact_email} if case else {}
        dialog = WithdrawDialog(case=case_dict, company=rec.company or "", position=rec.position or "",
                                applicant_name=cfg.application.full_name, parent=self)
        dialog.exec()
        if not dialog.should_mark():
            return
        from datetime import date

        rec.result = tr("withdraw.result", day=date.today().strftime("%d.%m.%Y"))
        db.set_application_result(rec.id, rec.result)
        if case is not None:
            db.append_lifecycle_event(LifecycleEvent(event_type="WITHDRAWN", case_id=case.id, source="user"))
        self._back_to_list()
        self.refresh()

    def _save_folder(self) -> None:
        row = getattr(self, "_selected_row", -1)
        if row < 0 or row >= len(self._records):
            return
        from datetime import date

        from PySide6.QtWidgets import QFileDialog

        from core.application_folder import approved_letter, collect_parts
        from desktop.i18n import i18n
        from desktop.services import signature
        from desktop.services.application_folder import build_folder_pdf

        rec = self._records[row]
        cfg = self.config_service.load()
        letter = approved_letter(cfg.root, rec.job_id)
        if not letter:
            QMessageBox.information(self, tr("apps.folder"), tr("apps.folder_no_letter"))
            return
        company = "".join(c for c in (rec.company or "") if c.isalnum() or c in " -_").strip().replace(" ", "_")
        path, _ = QFileDialog.getSaveFileName(self, tr("apps.folder"),
                                              f"Bewerbung_{company or 'Firma'}_{date.today().isoformat()}.pdf", "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        app = cfg.application
        sender = {"name": app.full_name, "street": app.street, "postal_code": app.postal_code, "city": app.city,
                  "phone": app.phone, "email": app.email}
        parts = collect_parts(letter, self.config_service.get_active_cv_info().get("path") or "",
                              self.config_service.extra_documents())
        try:
            skipped = build_folder_pdf(parts, path, sender=sender, company=rec.company or "", position=rec.position or "",
                                       signature=signature.signature_path() if signature.has_signature() else None,
                                       german=not (i18n.language or "de").startswith("en"))
        except OSError:
            QMessageBox.warning(self, tr("apps.folder"), tr("apps.export_failed"))
            return
        note = tr("apps.folder_done", path=path)
        if skipped:
            note += "\n\n" + tr("apps.folder_skipped", files=", ".join(skipped))
        if not signature.has_signature():
            note += "\n\n" + tr("apps.folder_no_signature")
        QMessageBox.information(self, tr("apps.folder"), note)

    def _capture_ad_pages(self, db_path) -> None:
        """Save the ad page of new applications as text in the background, once per application."""
        import os

        if os.environ.get("KARRIEREKRAKE_NO_AD_PAGE_CAPTURE") == "1":
            return
        from desktop.workers import FunctionWorker, start_worker, thread_is_running

        if thread_is_running(getattr(self, "_capture_thread", None)):
            return
        try:  # no thread at all when there is nothing to fetch (the usual case)
            if not Database(db_path).applications_without_ad_page(limit=1):
                return
        except Exception:  # noqa: BLE001 - tried again on the next refresh
            return

        def capture() -> int:
            from search.job_detail import capture_ad_page

            db = Database(db_path)
            saved = 0
            for app_id, url in db.applications_without_ad_page(limit=5):
                text = capture_ad_page(url)
                db.set_ad_page_text(app_id, text)
                saved += bool(text)
            return saved

        self._capture_worker = FunctionWorker(capture)
        self._capture_thread = start_worker(self._capture_worker)

    def _show_ad(self) -> None:
        row = getattr(self, "_selected_row", -1)
        if row < 0 or row >= len(self._records):
            return
        from desktop.widgets.ad_snapshot_dialog import AdSnapshotDialog

        snapshot = Database(self.config_service.load().db_path).application_ad_snapshot(self._records[row].id)
        AdSnapshotDialog(snapshot, self).exec()

    def _show_star(self, starred: bool) -> None:
        self.star_btn.setText(tr("apps.unstar") if starred else tr("apps.star"))
        self.star_btn.setToolTip(tr("apps.star_tip"))

    def _toggle_starred(self) -> None:
        row = getattr(self, "_selected_row", -1)
        if row < 0 or row >= len(self._records):
            return
        rec = self._records[row]
        rec.starred = not rec.starred
        Database(self.config_service.load().db_path).set_application_starred(rec.id, rec.starred)
        self._show_star(rec.starred)
        item = self.table.item(row, 0)
        if item is not None:
            item.setText(("★ " if rec.starred else "") + f"{rec.company}\n{rec.position}")

    def _toggle_archived(self) -> None:
        row = getattr(self, "_selected_row", -1)
        if row < 0 or row >= len(self._records):
            return
        rec = self._records[row]
        Database(self.config_service.load().db_path).set_application_archived(rec.id, not rec.archived_at)
        self._back_to_list()
        self.refresh()

    def _back_to_list(self) -> None:
        self.stack.setCurrentIndex(0)

    def refresh(self) -> None:
        cfg = self.config_service.load()
        db = Database(cfg.db_path)
        db.archive_inactive_applications(int(getattr(cfg.settings, "archive_after_days", 14) or 0))
        status_val = self.status.currentData()
        records = db.list_applications(
            statuses=[status_val] if status_val else None,
            limit=500,
            archived=None if self.show_archive.isChecked() else False,
            starred_only=self.starred_only.isChecked(),
        )
        q = self.search.text().strip().lower()
        if q:
            records = [
                r
                for r in records
                if q in (r.company or "").lower() or q in (r.position or "").lower()
            ]
        key = str(self.sort.currentData() or "updated")
        if key == "company":
            records = sorted(records, key=lambda r: (r.company or "").lower())
        elif key == "status":
            records = sorted(records, key=lambda r: (r.status or "").lower())
        else:
            records = sorted(records, key=lambda r: r.application_date or "", reverse=True)
        self._records = records

        needs = sum(1 for r in db.list_applications(limit=500) if r.status == JobStatus.NEEDS_REVIEW.value)
        if needs:
            self.alert_text.setText(tr("apps.alert_needs_help", n=needs))
            self.alert.show()
        else:
            self.alert.hide()

        self._capture_ad_pages(cfg.db_path)
        self.table.setRowCount(0)
        from desktop.viewmodels.job_fit import build_job_fit_viewmodel

        _fit_i18n = {
            "sehr_passend": tr("fit.sehr_passend"),
            "passend": tr("fit.passend"),
            "teilweise_passend": tr("fit.teilweise_passend"),
            "nicht_passend": tr("fit.nicht_passend"),
            "unbekannt": tr("fit.unbekannt"),
        }
        for rec in records:
            job = db.get_job(rec.job_id) if rec.job_id else None
            fit_label = ""
            if job is not None:
                fit = build_job_fit_viewmodel(job, cfg)
                fit_label = _fit_i18n.get(fit.headline_key, tr("fit.unbekannt"))
            row = self.table.rowCount()
            self.table.insertRow(row)
            company_role = ("★ " if rec.starred else "") + f"{rec.company}\n{rec.position}"
            next_step = rec.error_message or rec.result or "—"
            when = format_human_datetime(rec.application_date, lang=(cfg.settings.language or "de"))
            status_text = status_label(rec.status)
            if rec.archived_at:
                status_text += f" · {tr('apps.archived_badge')}"
            values = [
                company_role,
                status_text,
                when,
                next_step[:80],
                fit_label,
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(value))
        # Company and position are two lines; without this the row cuts them to "Firma…".
        self.table.resizeRowsToContents()
        empty = len(records) == 0
        self.table.setVisible(not empty)
        self.empty.setVisible(empty)
        if empty:
            self.timeline.clear()

    def _go_jobs(self) -> None:
        parent = self.window()
        if parent is not None and hasattr(parent, "navigate_to"):
            parent.navigate_to("nav.jobs")  # type: ignore[attr-defined]

    def open_selected(self) -> None:
        row = self._selected_row if self._selected_row >= 0 else self.table.currentRow()
        if row < 0 or row >= len(self._records):
            return
        rec = self._records[row]
        cfg = self.config_service.load()
        db = Database(cfg.db_path)
        job = db.get_job(rec.job_id) if rec.job_id else None
        url = ""
        if job:
            url = job.application_url or job.url
        if url:
            webbrowser.open(url)
        else:
            QMessageBox.information(self, tr("nav.applications"), tr("jobs.no_url"))

    def preview_selected(self) -> None:
        row = self._selected_row if self._selected_row >= 0 else self.table.currentRow()
        if row < 0 or row >= len(self._records):
            return
        rec = self._records[row]
        cfg = self.config_service.load()
        db = Database(cfg.db_path)
        job = db.get_job(rec.job_id) if rec.job_id else None
        if job is None:
            from apply.preview import ApplicationPreview
            from desktop.widgets.apply_preview_dialog import ApplyPreviewDialog

            preview = ApplicationPreview(
                job_id=rec.job_id,
                company=rec.company,
                title=rec.position,
                application_url="",
                ats=rec.platform or "unknown",
                ats_support="unknown",
                ats_note=rec.error_message or "",
                dry_run=bool(cfg.settings.dry_run),
                mode=cfg.settings.mode,
                will_submit=False,
                form_values={},
                documents={"CV": rec.cv_used, "Anschreiben": rec.cover_letter_used},
                cover_letter_preview=rec.error_message or "",
                warnings=["Job-Datensatz nicht gefunden — gespeicherte Notiz wird angezeigt."],
            )
            ApplyPreviewDialog(preview, self).exec()
            return
        from apply.preview import build_application_preview
        from desktop.widgets.apply_preview_dialog import ApplyPreviewDialog

        preview = build_application_preview(job, cfg)
        ApplyPreviewDialog(preview, self, config=cfg, job=job).exec()
