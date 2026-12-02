"""Bewerbungsliste: Archiv, Merken, gespeicherte Stellenanzeige und Arbeitgeber-Antworten.

Aus PR 221 übernommen und als Mixin ausgelagert, damit ``core/database.py`` nicht weiter wächst.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from core.models import Job, utc_now_iso

# Events the user or the app records themselves; everything else (confirmation, invitation, offer,
# rejection, request for documents) is a sign of life from the employer.
_NOT_A_REPLY = frozenset({"APPLICATION_CREATED", "APPLICATION_SENT", "FOLLOWUP_SENT", "WITHDRAWN", "GHOSTED",
                          "ARCHIVED", "MANUAL_OVERRIDE"})


def ad_snapshot_from_job(job: Job) -> dict[str, Any]:
    """What a user needs to reread a job ad later; no scores or internal fields."""
    def money(value):
        return f"{value:,.0f} €".replace(",", ".") if isinstance(value, (int, float)) else ""

    salary = job.salary_text or " – ".join(p for p in (money(job.salary_min), money(job.salary_max)) if p)
    work_model = {"remote": "Remote", "hybrid": "Hybrid", "onsite": "Vor Ort"}.get(job.remote_type or "", "")
    return {
        "captured_at": utc_now_iso(),
        "title": job.title, "company": job.company,
        "location": ", ".join(p for p in (job.postal_code, job.city) if p) or job.address,
        "address": job.address, "country": job.country_code,
        "employment_type": job.employment_type, "work_model": work_model, "salary": salary,
        "published_at": job.published_at, "source": job.source,
        "url": job.url, "application_url": job.application_url if job.application_url != job.url else "",
        "description": job.description,
    }


def migrate_application_columns(conn) -> None:
    """Older DBs get the archive/star/snapshot columns (idempotent)."""
    app_cols = {row[1] for row in conn.execute("PRAGMA table_info(applications)").fetchall()}
    if app_cols and "archived_at" not in app_cols:
        conn.execute("ALTER TABLE applications ADD COLUMN archived_at TEXT DEFAULT ''")
    if app_cols and "starred" not in app_cols:
        conn.execute("ALTER TABLE applications ADD COLUMN starred INTEGER DEFAULT 0")
    if app_cols and "ad_snapshot" not in app_cols:
        conn.execute("ALTER TABLE applications ADD COLUMN ad_snapshot TEXT DEFAULT ''")


class _ApplicationArchiveMixin:
    # Statuses where the user still has to act; these never leave the active list on their own.
    _NEVER_AUTO_ARCHIVE = ("needs_review", "applying", "queued", "captcha")

    def application_ad_snapshot(self, application_id: str) -> dict[str, Any]:
        """The saved job ad of an application. Older applications get one from the stored job on first use."""
        with self.connection() as conn:
            row = conn.execute("SELECT job_id, ad_snapshot FROM applications WHERE id = ?", (application_id,)).fetchone()
        if row is None:
            return {}
        if row["ad_snapshot"]:
            try:
                data = json.loads(row["ad_snapshot"])
                return data if isinstance(data, dict) else {}
            except ValueError:
                return {}
        job = self.get_job(row["job_id"]) if row["job_id"] else None
        if job is None:
            return {}
        snapshot = ad_snapshot_from_job(job)
        with self.connection() as conn:
            conn.execute("UPDATE applications SET ad_snapshot = ? WHERE id = ? AND COALESCE(ad_snapshot, '') = ''",
                         (json.dumps(snapshot, ensure_ascii=False), application_id))
        return snapshot

    def set_ad_page_text(self, application_id: str, text: str, *, attempted_at: str | None = None) -> None:
        """Add the captured ad page to the application's snapshot (an empty text records the attempt)."""
        snapshot = self.application_ad_snapshot(application_id)
        if not snapshot:
            return
        snapshot["page_attempted_at"] = attempted_at or utc_now_iso()
        if text:
            snapshot["page_text"] = text
            snapshot["page_captured_at"] = snapshot["page_attempted_at"]
        with self.connection() as conn:
            conn.execute("UPDATE applications SET ad_snapshot = ? WHERE id = ?",
                         (json.dumps(snapshot, ensure_ascii=False), application_id))

    def applications_without_ad_page(self, *, limit: int = 5) -> list[tuple[str, str]]:
        """(application id, ad URL) for applications whose ad page has not been tried yet."""
        out: list[tuple[str, str]] = []
        for record in self.list_applications(limit=500):
            if len(out) >= limit:
                break
            snapshot = self.application_ad_snapshot(record.id)
            url = str(snapshot.get("url") or "")
            if url.startswith("https://") and not snapshot.get("page_attempted_at"):
                out.append((record.id, url))
        return out

    def set_application_result(self, application_id: str, result: str) -> None:
        with self.connection() as conn:
            conn.execute("UPDATE applications SET result = ? WHERE id = ?", (result, application_id))

    def set_application_starred(self, application_id: str, starred: bool) -> None:
        with self.connection() as conn:
            conn.execute("UPDATE applications SET starred = ? WHERE id = ?", (1 if starred else 0, application_id))

    def set_application_archived(self, application_id: str, archived: bool, *, now: str | None = None) -> None:
        with self.connection() as conn:
            conn.execute("UPDATE applications SET archived_at = ? WHERE id = ?",
                         ((now or utc_now_iso()) if archived else "", application_id))

    def archive_inactive_applications(self, older_than_days: int, *, now: datetime | None = None) -> int:
        """Archive applications with no activity for ``older_than_days`` days. 0 or less turns it off.

        Activity is the application date or the newest event of its case (reply, interview, …).
        Applications that still wait for the user are left alone. Returns how many were archived.
        """
        if older_than_days <= 0:
            return 0
        now = now or datetime.now(timezone.utc)
        cutoff = (now - timedelta(days=older_than_days)).isoformat()
        skip = ", ".join("?" for _ in self._NEVER_AUTO_ARCHIVE)
        query = (  # nosec B608  # only '?' placeholders are interpolated; values are bound
            f"""
                UPDATE applications SET archived_at = ?
                WHERE COALESCE(archived_at, '') = ''
                  AND COALESCE(application_date, '') <> '' AND application_date < ?
                  AND LOWER(COALESCE(status, '')) NOT IN ({skip})
                  AND NOT EXISTS (
                      SELECT 1 FROM application_cases c JOIN lifecycle_events e ON e.case_id = c.id
                      WHERE c.job_id = applications.job_id AND applications.job_id <> ''
                        AND e.occurred_at >= ?
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM application_cases c JOIN email_messages m ON m.case_id = c.id
                      WHERE c.job_id = applications.job_id AND applications.job_id <> ''
                        AND m.association_status = 'linked'
                        AND COALESCE(NULLIF(m.received_at, ''), m.created_at) >= ?
                  )
                """
        )
        with self.connection() as conn:
            cursor = conn.execute(query, (now.isoformat(), cutoff, *self._NEVER_AUTO_ARCHIVE, cutoff, cutoff))
            return int(cursor.rowcount or 0)

    def employer_replies_since(self, since: str, *, limit: int = 20) -> list[dict[str, str]]:
        """Signs of life from employers recorded after ``since`` (ISO time): case events and linked mails.

        Newest first; each item has company, position, kind ('event' or 'mail'), detail and at.
        """
        skip = ", ".join("?" for _ in _NOT_A_REPLY)
        events_query = (  # nosec B608  # only '?' placeholders are interpolated; values are bound
            f"""
                SELECT e.id AS id, c.company, c.position, e.event_type AS detail, e.recorded_at AS at, 'event' AS kind
                FROM lifecycle_events e JOIN application_cases c ON c.id = e.case_id
                WHERE e.recorded_at >= ? AND e.event_type NOT IN ({skip})
                  AND COALESCE(e.source, '') NOT IN ('migration_backfill', 'status_seed')
                """
        )
        with self.connection() as conn:
            events = conn.execute(events_query, (since, *_NOT_A_REPLY)).fetchall()
            mails = conn.execute(
                """
                SELECT m.id AS id, c.company, c.position, m.subject AS detail, m.created_at AS at, 'mail' AS kind
                FROM email_messages m JOIN application_cases c ON c.id = m.case_id
                WHERE m.created_at >= ? AND m.association_status = 'linked'
                """,
                (since,),
            ).fetchall()
        rows = [dict(r) for r in [*events, *mails]]
        rows.sort(key=lambda r: r.get("at") or "", reverse=True)
        return rows[:limit]

    def reactivate_case_applications(self, case_id: str) -> int:
        """A reply or a new step brings archived applications of this case back to the active list."""
        with self.connection() as conn:
            cursor = conn.execute(
                """
                UPDATE applications SET archived_at = ''
                WHERE COALESCE(archived_at, '') <> '' AND job_id <> ''
                  AND job_id IN (SELECT job_id FROM application_cases WHERE id = ? AND COALESCE(job_id, '') <> '')
                """,
                (case_id,),
            )
            return int(cursor.rowcount or 0)
