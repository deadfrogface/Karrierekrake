"""Pop-up when an employer answers: invitation, rejection, offer, requested documents or a linked mail.

Checks the local database every minute (mail sync and the case timeline write there). Nothing is fetched for
this. The window shows a pop-up; when the app sits in the tray, the tray shows a short message instead.
"""
from __future__ import annotations

from html import escape

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout

from core.database import Database
from core.models import utc_now_iso
from core.reply_texts import EVENT_TEXT, describe as _describe
from desktop.i18n import de_en, tr
from desktop.widgets.confirm_dialog import label_button_box

_EVENT_TEXT = EVENT_TEXT  # shared with the phone app (core/reply_texts.py)
SEEN_KEY = "replies_seen_at"
SEEN_IDS_KEY = "replies_seen_ids"


def describe(row: dict) -> str:
    return _describe(row, english=de_en("de", "en") == "en")


class ReplyNoticeDialog(QDialog):
    open_applications = Signal()

    def __init__(self, rows: list[dict], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("replies.title"))
        layout = QVBoxLayout(self)
        intro = QLabel(tr("replies.intro", n=str(len(rows))))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.items = QLabel("<ul>" + "".join(f"<li>{escape(describe(r))}</li>" for r in rows[:8]) + "</ul>")
        self.items.setWordWrap(True)
        layout.addWidget(self.items)
        buttons = label_button_box(QDialogButtonBox(QDialogButtonBox.StandardButton.Close))
        self.open_btn = buttons.addButton(tr("replies.open"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(self._open)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _open(self) -> None:
        self.open_applications.emit()
        self.accept()


class ReplyWatcher(QObject):
    """Finds new employer replies and shows them once."""

    replies_found = Signal(list)
    INTERVAL_MS = 60_000

    def __init__(self, config_service, parent=None) -> None:
        super().__init__(parent)
        self.config_service = config_service
        self.timer = QTimer(self)
        self.timer.setInterval(self.INTERVAL_MS)
        self.timer.timeout.connect(self.check)

    def start(self) -> None:
        """Begin watching; the first look is one interval after start, never during start-up."""
        self.timer.start()

    def check(self) -> list[dict]:
        meta = self.config_service.load_meta()
        if not meta.get(SEEN_KEY):  # first look: only replies from now on
            meta[SEEN_KEY] = utc_now_iso()
            self.config_service.save_meta(meta)
            return []
        return self._check(meta)

    def _check(self, meta: dict) -> list[dict]:
        cfg = self.config_service.load()
        if not getattr(cfg.settings, "reply_popups", True):
            return []
        since = str(meta.get(SEEN_KEY) or utc_now_iso())
        seen = list(meta.get(SEEN_IDS_KEY) or [])
        try:
            rows = Database(cfg.db_path).employer_replies_since(since)
        except Exception:  # noqa: BLE001 - a busy or missing database is checked again next minute
            return []
        rows = [r for r in rows if f"{r['kind']}:{r['id']}" not in seen]
        if rows:
            meta[SEEN_KEY] = max(str(r.get("at") or since) for r in rows)
            meta[SEEN_IDS_KEY] = (seen + [f"{r['kind']}:{r['id']}" for r in rows])[-200:]
            self.config_service.save_meta(meta)
            self.replies_found.emit(rows)
        return rows
