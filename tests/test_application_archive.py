"""Applications without activity leave the active list after the configured days; history stays."""
from datetime import datetime, timedelta, timezone

from core.database import Database
from core.models import ApplicationRecord, Job

NOW = datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc)


def _db(tmp_path):
    db = Database(tmp_path / "jobs.db")
    db.upsert_job(Job(id="j1", title="Sachbearbeitung", company="Muster GmbH", url="https://example.org/1"))
    return db


def _app(db, days_ago, status="applied", job_id="j1"):
    when = (NOW - timedelta(days=days_ago)).replace(microsecond=0).isoformat()
    return db.save_application(ApplicationRecord(job_id=job_id, company="Muster GmbH", position="Sachbearbeitung",
                                                 application_date=when, status=status))


def test_old_quiet_applications_are_archived_and_others_stay(tmp_path):
    db = _db(tmp_path)
    old = _app(db, 20)
    fresh = _app(db, 3)
    waiting = _app(db, 30, status="needs_review")

    assert db.archive_inactive_applications(14, now=NOW) == 1
    active = {r.id for r in db.list_applications(archived=False)}
    assert active == {fresh, waiting}
    assert [r.id for r in db.list_applications(archived=True)] == [old]
    assert len(db.list_applications()) == 3  # export and statistics still see everything
    assert db.archive_inactive_applications(14, now=NOW) == 0  # idempotent


def test_zero_days_turns_it_off(tmp_path):
    db = _db(tmp_path)
    _app(db, 400)
    assert db.archive_inactive_applications(0, now=NOW) == 0
    assert db.list_applications(archived=True) == []


def test_recent_case_activity_keeps_it_active(tmp_path):
    db = _db(tmp_path)
    _app(db, 30)
    with db.connection() as conn:
        conn.execute("INSERT INTO application_cases (id, job_id, company, position) VALUES ('c1', 'j1', 'M', 'S')")
        conn.execute("INSERT INTO lifecycle_events (id, case_id, event_type, occurred_at, recorded_at) "
                     "VALUES ('e1', 'c1', 'INTERVIEW_SCHEDULED', ?, ?)",
                     ((NOW - timedelta(days=2)).isoformat(), NOW.isoformat()))
    assert db.archive_inactive_applications(14, now=NOW) == 0


def test_manual_archive_and_restore(tmp_path):
    db = _db(tmp_path)
    app_id = _app(db, 1)
    db.set_application_archived(app_id, True)
    assert db.list_applications(archived=False) == []
    db.set_application_archived(app_id, False)
    assert [r.id for r in db.list_applications(archived=False)] == [app_id]


def test_old_database_gets_the_column(tmp_path):
    import sqlite3
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE applications (id TEXT PRIMARY KEY, job_id TEXT NOT NULL, company TEXT, position TEXT,"
                     " application_date TEXT, platform TEXT, status TEXT, cv_used TEXT, cover_letter_used TEXT,"
                     " result TEXT, error_message TEXT)")
        conn.execute("INSERT INTO applications (id, job_id, status, application_date) VALUES ('a', '', 'applied', '2026-01-01')")
    db = Database(path)
    assert db.list_applications(archived=False)[0].archived_at == ""
