"""SQLite persistence for Karrierekrake."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

from core.models import Job, JobStatus, utc_now_iso
from core.deduplicator import company_key as _company_key, title_key as _title_key
from core.lifecycle import (
    ApplicationCase,
    CaseEvent,
    CaseEventType,
    CaseStatus,
    LifecycleEvent,
    LifecycleEventType,
    can_transition,
    reduce_lifecycle_events,
    seed_event_for_status,
    status_to_lifecycle_event,
)

from core.database_schema import (  # noqa: F401  (ausgelagert, Namen bleiben hier erreichbar)
    SCHEMA,
    _url_identity,
)
from core.database_store import _DatabaseStoreMixin
from core.database_applications import (  # noqa: F401  (Namen bleiben hier erreichbar)
    _NOT_A_REPLY,
    _ApplicationArchiveMixin,
    ad_snapshot_from_job,
)


# the jobs already written in that chunk (same loss as a per-call commit).
# VM, nicht i3, 5 runs, WAL: chunk 500 holds the write lock for at most
# 98.6 ms (p95 98.0 ms) across 5000 jobs, and 82.4 ms at 500 jobs.
# busy_timeout is 5000 ms, so 500 stays well under that ceiling.
DEFAULT_UPSERT_CHUNK_SIZE = 500

# sqlite3's default. A writer (UI status mark) waits this long on the chunk's
# write lock before OperationalError('database is locked'). Chunk holds must
# stay well under this; see the batch-upsert PR for the measured max.
BUSY_TIMEOUT_S = 5.0

# Rollback-journal mode fsyncs on every RELEASE SAVEPOINT (about 2 ms/job
# here). WAL with synchronous=NORMAL keeps the per-job savepoint and still
# commits a chunk of 500 far under BUSY_TIMEOUT_S. NORMAL survives an
# application crash; the open chunk is the crash window, same as before.


# Schema einmal je Prozess und Datei: Seiten bauen Database() bei jedem Öffnen neu.
# Ohne Cache lief die ganze Einrichtung (Migrationen, Score-Prüfung) jedes Mal auf
# dem GUI-Thread (Einstellungen/Hilfe hingen sekundenlang). Neue/ersetzte Datei
# = neue Datei-ID = neu einrichten.
_SCHEMA_READY: set[tuple[str, int, int]] = set()
_SCHEMA_LOCK = threading.Lock()


def forget_schema_cache() -> None:
    """Wie ein Programmneustart: nächstes Database() richtet das Schema wieder ein."""
    with _SCHEMA_LOCK:
        _SCHEMA_READY.clear()


def _schema_key(path: Path) -> tuple[str, int, int] | None:
    try:
        st = os.stat(path)
    except OSError:
        return None
    if not st.st_ino or st.st_size == 0:
        return None
    return (os.path.normcase(os.path.abspath(path)), st.st_dev, st.st_ino)


class Database(_ApplicationArchiveMixin, _DatabaseStoreMixin):
    def __init__(self, path: Path, *, recover: bool = False) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Must exist before _init_schema(), which uses connection().
        self._txn_conn: sqlite3.Connection | None = None
        self._batch_scope = False
        self._batch_halted = False
        self._batch_skipped = False
        self._batch_watch: Callable[[], Any] | None = None
        self._batch_chunk_size = DEFAULT_UPSERT_CHUNK_SIZE
        self._batch_count = 0
        self._batch_written = 0
        self._batch_force_rollback = False
        # (data_version, block keys). Watcher stays open so a cache hit does not
        # connect again. None until the first has_applied.
        self._applied_cache = None
        self._applied_watch: sqlite3.Connection | None = None
        key = _schema_key(self.path)
        if key is None or key not in _SCHEMA_READY:
            with _SCHEMA_LOCK:
                self._init_schema()
                key = _schema_key(self.path)
                if key is not None:
                    _SCHEMA_READY.add(key)
        # Default off: GUI page opens construct Database() frequently and must not
        # mark a live search/apply as interrupted. Call with recover=True once at
        # app/pipeline start (crash heal).
        if recover:
            self.recover_interrupted_state()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=BUSY_TIMEOUT_S)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute(f"PRAGMA busy_timeout = {int(BUSY_TIMEOUT_S * 1000)}")
        return conn


    @contextmanager
    def batch(
        self,
        should_stop: Callable[[], Any] | None = None,
        chunk_size: int | None = None,
    ) -> Iterator["Database"]:
        """Commit upsert_job calls from this block in chunks.

        The block keeps calling upsert_job. Every chunk_size writes (default
        500) are committed. Each upsert runs in its own SAVEPOINT: a failure
        rolls back only that job and is re-raised, and jobs already written
        in the chunk are committed so they are not lost on the way out.
        If should_stop is already true when the block starts, every upsert in
        the block is still written. If it becomes true between chunks, later
        upsert_job calls in this Database are skipped and
        batch_skipped_writes becomes true.
        """
        size = DEFAULT_UPSERT_CHUNK_SIZE if chunk_size is None else chunk_size
        if size < 1:
            raise ValueError("chunk_size must be >= 1")
        if self._batch_scope or self._txn_conn is not None:
            raise RuntimeError("batch() cannot nest inside transaction() or batch()")
        self._batch_chunk_size = size
        self._batch_count = 0
        self._batch_written = 0
        self._batch_force_rollback = False
        self._batch_scope = True
        conn: sqlite3.Connection | None = None
        try:
            if self._batch_halted:
                yield self
                return
            already = bool(should_stop()) if should_stop is not None else False
            self._batch_watch = None if already else should_stop
            conn = self._connect()
            self._txn_conn = conn
            yield self
            if self._batch_force_rollback:
                conn.rollback()
            elif (
                self._batch_count
                and self._batch_watch is not None
                and self._batch_watch()
            ):
                conn.rollback()
                self._batch_written -= self._batch_count
                self._batch_count = 0
                self._batch_halted = True
                self._batch_skipped = True
            else:
                conn.commit()
        except BaseException:
            if conn is not None:
                try:
                    # Jobs that already succeeded in this chunk were committed
                    # one by one on main. Keep that prefix; drop only an
                    # unfinished statement that has no savepoint.
                    if self._batch_count > 0 and not self._batch_force_rollback:
                        conn.commit()
                    else:
                        conn.rollback()
                except Exception:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
            raise
        finally:
            self._txn_conn = None
            self._batch_scope = False
            self._batch_watch = None
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass


    @staticmethod
    def _backfill_lifecycle_events_if_needed(conn: sqlite3.Connection) -> None:
        case_cols = {
            row[1]
            for row in conn.execute("PRAGMA table_info(application_cases)").fetchall()
        }
        if "legacy_status" not in case_cols:
            return
        conn.execute(
            """
            UPDATE application_cases
            SET legacy_status = status
            WHERE COALESCE(legacy_status, '') = ''
              AND COALESCE(status, '') != ''
            """
        )
        rows = conn.execute(
            "SELECT id, status, legacy_status, created_at, updated_at, applied_at "
            "FROM application_cases"
        ).fetchall()
        for row in rows:
            case_id = row["id"]
            existing = conn.execute(
                "SELECT COUNT(*) AS c FROM lifecycle_events WHERE case_id = ?",
                (case_id,),
            ).fetchone()
            if existing and int(existing["c"] or 0) > 0:
                continue
            status = (row["legacy_status"] or row["status"] or CaseStatus.TO_APPLY.value).strip()
            seed = seed_event_for_status(status)
            if not seed:
                continue
            occurred = (
                row["applied_at"] or row["created_at"] or row["updated_at"] or utc_now_iso()
            )
            recorded = row["updated_at"] or occurred
            conn.execute(
                """
                INSERT OR IGNORE INTO lifecycle_events (
                    id, case_id, event_type, occurred_at, recorded_at,
                    idempotency_key, payload_json, source, confidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    case_id,
                    seed,
                    occurred,
                    recorded,
                    f"backfill:{case_id}:{seed}:{status}",
                    json.dumps(
                        {"backfill": True, "legacy_status": status, "from": "migration"},
                        ensure_ascii=False,
                    ),
                    "migration_backfill",
                    1.0,
                ),
            )


    def upsert_job(self, job: Job) -> None:
        if not self._batch_scope:
            self._write_job(job)
            return
        if self._batch_halted:
            self._batch_skipped = True
            return
        if (
            self._batch_count == 0
            and self._batch_watch is not None
            and self._batch_watch()
        ):
            self._batch_halted = True
            self._batch_skipped = True
            return
        conn = self._txn_conn
        if conn is None:
            raise RuntimeError("batch connection is closed")
        conn.execute("SAVEPOINT kk_job")
        try:
            self._write_job(job)
            conn.execute("RELEASE SAVEPOINT kk_job")
        except BaseException:
            try:
                conn.execute("ROLLBACK TO SAVEPOINT kk_job")
                conn.execute("RELEASE SAVEPOINT kk_job")
            except Exception:
                self._batch_force_rollback = True
            else:
                # Durable, like the per-call commit on main, before the
                # error leaves this function.
                if self._batch_count > 0:
                    conn.commit()
                    self._batch_count = 0
            raise
        self._batch_written += 1
        self._batch_count += 1
        if self._batch_count >= self._batch_chunk_size:
            conn.commit()
            self._batch_count = 0
            if self._batch_watch is not None and self._batch_watch():
                self._batch_halted = True

    def _write_job(self, job: Job) -> None:
        data = job.to_dict()
        data["match_reasons"] = json.dumps(job.match_reasons, ensure_ascii=False)
        data["rejection_reasons"] = json.dumps(job.rejection_reasons, ensure_ascii=False)
        data["alt_sources"] = json.dumps(job.alt_sources, ensure_ascii=False)
        data["updated_at"] = utc_now_iso()
        # Soft-dedup losers re-upsert with status=new — do not wipe attempt /
        # outcome rows (keeps has_applied twin blocks). Explicit transitions
        # (e.g. applying → applied/failed/needs_review/captcha) must still win.
        existing = self.get_job(job.id) if job.id else None
        protected = {
            JobStatus.APPLIED.value,
            JobStatus.FAILED.value,
            JobStatus.NEEDS_REVIEW.value,
            JobStatus.CAPTCHA.value,
            JobStatus.APPLYING.value,
        }
        incoming = data.get("status") or JobStatus.NEW.value
        # Soft-dedup uses NEW; rematch may try IGNORED/INTERESTING — neither
        # may erase a prior attempt/outcome (twins must stay blocked).
        wipe_statuses = {
            JobStatus.NEW.value,
            JobStatus.IGNORED.value,
            JobStatus.INTERESTING.value,
        }
        # APPLIED is terminal for automation — never demote via rematch, blocked
        # re-apply paths, or soft status noise.
        if existing and existing.status == JobStatus.APPLIED.value and incoming != JobStatus.APPLIED.value:
            data["status"] = existing.status
            job.status = existing.status
        elif (
            existing
            and existing.status in protected
            and incoming in wipe_statuses
        ):
            data["status"] = existing.status
            job.status = existing.status
        cols = list(data.keys())
        placeholders = ", ".join("?" for _ in cols)
        col_names = ", ".join(cols)
        updates = ", ".join(f"{c}=excluded.{c}" for c in cols if c != "id")
        sql = (
            f"INSERT INTO jobs ({col_names}) VALUES ({placeholders}) "
            f"ON CONFLICT(id) DO UPDATE SET {updates}"
        )
        with self.connection() as conn:
            conn.execute(sql, [data[c] for c in cols])


    def update_job_status(self, job_id: str, status: str) -> None:
        """Update status with the same rematch protections as upsert_job.

        Soft/wipe statuses (new/ignored/interesting) must not erase attempt or
        outcome rows (applied/failed/needs_review/captcha/applying). APPLIED is
        terminal and must never be demoted via this API.
        """
        protected = {
            JobStatus.APPLIED.value,
            JobStatus.FAILED.value,
            JobStatus.NEEDS_REVIEW.value,
            JobStatus.CAPTCHA.value,
            JobStatus.APPLYING.value,
        }
        wipe_statuses = {
            JobStatus.NEW.value,
            JobStatus.IGNORED.value,
            JobStatus.INTERESTING.value,
        }
        incoming = status or JobStatus.NEW.value
        existing = self.get_job(job_id)
        if existing and existing.status == JobStatus.APPLIED.value and incoming != JobStatus.APPLIED.value:
            return
        if existing and existing.status in protected and incoming in wipe_statuses:
            return
        with self.connection() as conn:
            conn.execute(
                "UPDATE jobs SET status = ?, updated_at = ? WHERE id = ?",
                (incoming, utc_now_iso(), job_id),
            )


    def set_meta(self, key: str, value: str) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS app_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TEXT
                )
                """
            )
            conn.execute(
                """
                INSERT INTO app_meta (key, value, updated_at) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
                """,
                (key, value, utc_now_iso()),
            )


    def set_geocode(
        self,
        query: str,
        latitude: float,
        longitude: float,
        display_name: str = "",
        *,
        data_source: str = "",
        data_version: str = "",
        country_code: str = "",
        resolution_status: str = "",
    ) -> None:
        status = resolution_status or (
            "UNKNOWN" if display_name == "__unresolved__" else "RESOLVED"
        )
        with self.connection() as conn:
            # Ensure provenance columns exist (legacy DBs).
            geo_cols = {
                row[1]
                for row in conn.execute("PRAGMA table_info(geocode_cache)").fetchall()
            }
            if "data_source" in geo_cols:
                conn.execute(
                    """
                    INSERT INTO geocode_cache (
                        query, latitude, longitude, display_name, cached_at,
                        data_source, data_version, country_code, resolution_status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(query) DO UPDATE SET
                        latitude=excluded.latitude,
                        longitude=excluded.longitude,
                        display_name=excluded.display_name,
                        cached_at=excluded.cached_at,
                        data_source=excluded.data_source,
                        data_version=excluded.data_version,
                        country_code=excluded.country_code,
                        resolution_status=excluded.resolution_status
                    """,
                    (
                        query.lower().strip(),
                        latitude,
                        longitude,
                        display_name,
                        utc_now_iso(),
                        data_source,
                        data_version,
                        country_code,
                        status,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO geocode_cache (query, latitude, longitude, display_name, cached_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(query) DO UPDATE SET
                        latitude=excluded.latitude,
                        longitude=excluded.longitude,
                        display_name=excluded.display_name,
                        cached_at=excluded.cached_at
                    """,
                    (
                        query.lower().strip(),
                        latitude,
                        longitude,
                        display_name,
                        utc_now_iso(),
                    ),
                )

    def set_source_status(
        self, source: str, status: str, message: str = "", jobs_found: int = 0
    ) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO source_status (source, status, message, checked_at, jobs_found)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(source) DO UPDATE SET
                    status=excluded.status,
                    message=excluded.message,
                    checked_at=excluded.checked_at,
                    jobs_found=excluded.jobs_found
                """,
                (source, status, message, utc_now_iso(), jobs_found),
            )


    def start_search_run(self, run_id: str | None = None) -> str:
        rid = run_id or uuid.uuid4().hex
        with self.connection() as conn:
            conn.execute(
                "INSERT INTO search_runs (id, started_at, finished_at, status, stats_json) "
                "VALUES (?, ?, ?, ?, ?)",
                (rid, utc_now_iso(), "", "running", "{}"),
            )
        return rid

    def finish_search_run(self, run_id: str, status: str, stats: dict[str, Any] | None = None) -> None:
        with self.connection() as conn:
            conn.execute(
                "UPDATE search_runs SET finished_at = ?, status = ?, stats_json = ? WHERE id = ?",
                (utc_now_iso(), status, json.dumps(stats or {}, ensure_ascii=False), run_id),
            )


    # --- ApplicationCase / lifecycle ---

    def upsert_case(self, case: ApplicationCase) -> ApplicationCase:
        if not case.id:
            case.id = str(uuid.uuid4())
        if not case.company_key:
            case.company_key = _company_key(case.company)
        if not case.title_key:
            case.title_key = _title_key(case.position)
        if not case.url_key:
            case.url_key = _url_identity(case.application_url or case.url)
        case.updated_at = utc_now_iso()
        if not case.created_at:
            case.created_at = case.updated_at
        data = case.to_dict()
        cols = list(data.keys())
        placeholders = ", ".join("?" for _ in cols)
        col_names = ", ".join(cols)
        updates = ", ".join(f"{c}=excluded.{c}" for c in cols if c != "id")
        sql = (
            f"INSERT INTO application_cases ({col_names}) VALUES ({placeholders}) "
            f"ON CONFLICT(id) DO UPDATE SET {updates}"
        )
        with self.connection() as conn:
            conn.execute(sql, [data[c] for c in cols])
        return case


    def set_case_status(
        self,
        case_id: str,
        new_status: str,
        *,
        force: bool = False,
        confidence: float = 1.0,
        payload: dict[str, Any] | None = None,
        occurred_at: str = "",
        idempotency_key: str = "",
        source: str = "",
    ) -> ApplicationCase | None:
        """Mutate status only by appending a lifecycle event and reducing."""
        case = self.get_case(case_id)
        if case is None:
            return None
        new_status = (new_status or "").strip().lower()
        if not new_status:
            return case
        if not force and not can_transition(case.status, new_status, force=False):
            return case

        extra = dict(payload or {})
        if force:
            event_type = LifecycleEventType.MANUAL_OVERRIDE.value
            extra.setdefault("to", new_status)
            extra.setdefault("from", case.status)
            audit_type = CaseEventType.MANUAL_OVERRIDE.value
        else:
            mapped = status_to_lifecycle_event(new_status)
            if not mapped:
                return case
            event_type = mapped
            audit_type = CaseEventType.STATUS_CHANGED.value

        self.append_lifecycle_event(
            LifecycleEvent(
                case_id=case_id,
                event_type=event_type,
                occurred_at=occurred_at or utc_now_iso(),
                idempotency_key=idempotency_key,
                payload=extra,
                source=source
                or extra.get("source", "")
                or ("manual" if force else "status_write"),
                confidence=confidence,
            )
        )
        self.add_case_event(
            CaseEvent(
                case_id=case_id,
                event_type=audit_type,
                payload_json=json.dumps(
                    {
                        "from": case.status,
                        "to": new_status,
                        "lifecycle_event": event_type,
                        **extra,
                    },
                    ensure_ascii=False,
                ),
                confidence=confidence,
            )
        )
        return self.get_case(case_id)


    def _ensure_seed_lifecycle_event(self, case: ApplicationCase) -> None:
        with self.connection() as conn:
            count = conn.execute(
                "SELECT COUNT(*) AS c FROM lifecycle_events WHERE case_id = ?",
                (case.id,),
            ).fetchone()
        if count and int(count["c"] or 0) > 0:
            return
        status = (case.legacy_status or case.status or CaseStatus.TO_APPLY.value).strip()
        seed = seed_event_for_status(status)
        if not seed:
            return
        if not case.legacy_status and case.status:
            with self.connection() as conn:
                conn.execute(
                    "UPDATE application_cases SET legacy_status = ? WHERE id = ? "
                    "AND COALESCE(legacy_status, '') = ''",
                    (case.status, case.id),
                )
        occurred = case.applied_at or case.created_at or utc_now_iso()
        try:
            with self.connection() as conn:
                conn.execute(
                    """
                    INSERT INTO lifecycle_events (
                        id, case_id, event_type, occurred_at, recorded_at,
                        idempotency_key, payload_json, source, confidence
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        case.id,
                        seed,
                        occurred,
                        case.updated_at or occurred,
                        f"seed:{case.id}:{seed}:{status}",
                        json.dumps({"seed": True, "legacy_status": status}, ensure_ascii=False),
                        "status_seed",
                        1.0,
                    ),
                )
        except sqlite3.IntegrityError:
            return


    def recompute_case_status(self, case_id: str) -> ApplicationCase | None:
        case = self.get_case(case_id)
        if case is None:
            return None
        events = self.list_lifecycle_events(case_id)
        if not events:
            fallback = case.legacy_status or case.status
            if fallback and case.status != fallback:
                case.status = fallback
                case.updated_at = utc_now_iso()
                return self.upsert_case(case)
            return case
        result = reduce_lifecycle_events(events)
        if case.status != result.status:
            case.status = result.status
            case.updated_at = utc_now_iso()
            return self.upsert_case(case)
        return case

    def apply_lifecycle_event_for_email(
        self,
        case_id: str,
        event_type: str,
        *,
        email_id: str = "",
        occurred_at: str = "",
        confidence: float = 1.0,
        payload: dict[str, Any] | None = None,
    ) -> ApplicationCase | None:
        extra = dict(payload or {})
        if email_id:
            extra.setdefault("email_id", email_id)
        idem = f"email:{case_id}:{email_id}:{event_type}" if email_id else ""
        self.append_lifecycle_event(
            LifecycleEvent(
                case_id=case_id,
                event_type=event_type,
                occurred_at=occurred_at or utc_now_iso(),
                idempotency_key=idem,
                payload=extra,
                source="email",
                confidence=confidence,
            )
        )
        self.add_case_event(
            CaseEvent(
                case_id=case_id,
                event_type=CaseEventType.LIFECYCLE_EVENT.value,
                payload_json=json.dumps(
                    {"lifecycle_event": event_type, **extra},
                    ensure_ascii=False,
                ),
                confidence=confidence,
            )
        )
        return self.get_case(case_id)

    def add_case_event(self, event: CaseEvent) -> CaseEvent:
        if not event.id:
            event.id = str(uuid.uuid4())
        if not event.created_at:
            event.created_at = utc_now_iso()
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO case_events (id, case_id, event_type, payload_json, created_at, confidence)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    event.id,
                    event.case_id,
                    event.event_type,
                    event.payload_json or "{}",
                    event.created_at,
                    float(event.confidence),
                ),
            )
        return event


    def ensure_case_from_job(
        self, job: Job, *, status: str = CaseStatus.APPLIED.value
    ) -> ApplicationCase:
        existing = self.find_case_for_job(
            job_id=job.id or "",
            url_keys={_url_identity(u) for u in (job.url, job.application_url) if u} - {""},
            company_key=_company_key(job.company),
            title_key=_title_key(job.title),
            statuses=None,
        )
        if existing:
            case = ApplicationCase.from_dict(existing)
            case.job_id = case.job_id or job.id
            case = self.upsert_case(case)
            if status and status != case.status:
                self.set_case_status(
                    case.id,
                    status,
                    source="ensure_case_from_job",
                    payload={"job_id": job.id},
                )
                refreshed = self.get_case(case.id)
                return refreshed or case
            return case
        case = ApplicationCase(
            job_id=job.id,
            company=job.company,
            position=job.title,
            status=CaseStatus.TO_APPLY.value,
            source=job.source,
            url=job.url,
            application_url=job.application_url,
            applied_at=utc_now_iso() if status != CaseStatus.TO_APPLY.value else "",
            company_key=_company_key(job.company),
            title_key=_title_key(job.title),
            url_key=_url_identity(job.application_url or job.url),
            legacy_status=CaseStatus.TO_APPLY.value,
        )
        case = self.upsert_case(case)
        self.append_lifecycle_event(
            LifecycleEvent(
                case_id=case.id,
                event_type=LifecycleEventType.APPLICATION_CREATED.value,
                occurred_at=case.created_at or utc_now_iso(),
                idempotency_key=f"created:{case.id}",
                payload={"job_id": job.id},
                source="ensure_case_from_job",
            )
        )
        if status and status != CaseStatus.TO_APPLY.value:
            self.set_case_status(
                case.id,
                status,
                source="ensure_case_from_job",
                payload={"job_id": job.id},
                idempotency_key=f"ensure:{case.id}:{status}",
            )
        self.add_case_event(
            CaseEvent(
                case_id=case.id,
                event_type=CaseEventType.CREATED.value,
                payload_json=json.dumps({"status": status}, ensure_ascii=False),
            )
        )
        return self.get_case(case.id) or case


    def save_email_message(self, row: dict[str, Any]) -> str:
        """Persist email. Confirmed associations are never silently overwritten."""
        mid = row.get("id") or str(uuid.uuid4())
        gmail_id = row.get("gmail_id") or mid
        evidence = row.get("association_evidence_json")
        if not isinstance(evidence, str):
            evidence = json.dumps(evidence or [], ensure_ascii=False)
        with self.connection() as conn:
            existing = conn.execute(
                "SELECT * FROM email_messages WHERE gmail_id = ? LIMIT 1",
                (gmail_id,),
            ).fetchone()
            if existing is not None:
                prev = dict(existing)
                confirmed = bool(int(prev.get("association_confirmed") or 0))
                prev_case = prev.get("case_id") or ""
                if confirmed and prev_case:
                    new_case = row.get("case_id") or ""
                    # Protect confirmed link — classification may update, case_id may not.
                    if new_case and new_case != prev_case:
                        conn.execute(
                            """
                            UPDATE email_messages SET
                                subject=?, body_text=?, category=?, confidence=?
                            WHERE gmail_id=?
                            """,
                            (
                                row.get("subject") or prev.get("subject") or "",
                                row.get("body_text") or prev.get("body_text") or "",
                                row.get("category") or prev.get("category") or "",
                                float(row.get("confidence") or prev.get("confidence") or 0),
                                gmail_id,
                            ),
                        )
                        return str(prev.get("id") or mid)
                    conn.execute(
                        """
                        UPDATE email_messages SET
                            subject=?, body_text=?, category=?, confidence=?
                        WHERE gmail_id=?
                        """,
                        (
                            row.get("subject") or prev.get("subject") or "",
                            row.get("body_text") or prev.get("body_text") or "",
                            row.get("category") or prev.get("category") or "",
                            float(row.get("confidence") or prev.get("confidence") or 0),
                            gmail_id,
                        ),
                    )
                    return str(prev.get("id") or mid)

            conn.execute(
                """
                INSERT INTO email_messages (
                    id, gmail_id, thread_id, subject, sender, body_text,
                    category, confidence, case_id, association_status,
                    association_policy_version, association_explanation,
                    association_evidence_json, association_confirmed,
                    received_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(gmail_id) DO UPDATE SET
                    subject=excluded.subject,
                    body_text=excluded.body_text,
                    category=excluded.category,
                    confidence=excluded.confidence,
                    case_id=CASE
                        WHEN email_messages.association_confirmed = 1
                        THEN email_messages.case_id
                        ELSE excluded.case_id
                    END,
                    association_status=CASE
                        WHEN email_messages.association_confirmed = 1
                        THEN email_messages.association_status
                        ELSE excluded.association_status
                    END,
                    association_policy_version=CASE
                        WHEN email_messages.association_confirmed = 1
                        THEN email_messages.association_policy_version
                        ELSE excluded.association_policy_version
                    END,
                    association_explanation=CASE
                        WHEN email_messages.association_confirmed = 1
                        THEN email_messages.association_explanation
                        ELSE excluded.association_explanation
                    END,
                    association_evidence_json=CASE
                        WHEN email_messages.association_confirmed = 1
                        THEN email_messages.association_evidence_json
                        ELSE excluded.association_evidence_json
                    END
                """,
                (
                    mid,
                    gmail_id,
                    row.get("thread_id") or "",
                    row.get("subject") or "",
                    row.get("sender") or "",
                    row.get("body_text") or "",
                    row.get("category") or "",
                    float(row.get("confidence") or 0),
                    row.get("case_id") or "",
                    row.get("association_status") or "unlinked",
                    row.get("association_policy_version") or "",
                    row.get("association_explanation") or "",
                    evidence,
                    1 if row.get("association_confirmed") else 0,
                    row.get("received_at") or "",
                    row.get("created_at") or utc_now_iso(),
                ),
            )
        if row.get("case_id") and row.get("association_status") == "linked":
            self.reactivate_case_applications(str(row["case_id"]))
        return mid


    # Mail that is neither classified as hiring-related nor linked to an application (receipts, rides, ads).
    UNRELATED_MAIL_SQL = ("(category IN ('review', 'other', 'noise', '') "
                          "AND COALESCE(association_status, '') IN ('unlinked', 'excluded', ''))")


    def resolve_email_association(self, email_id: str, case_id: str) -> None:
        """Manual user confirmation — sets confirmed flag (rollback-safe)."""
        from integrations.email_associate import ASSOCIATION_POLICY_VERSION

        with self.connection() as conn:
            conn.execute(
                """
                UPDATE email_messages
                SET case_id = ?,
                    association_status = 'linked',
                    association_confirmed = 1,
                    association_policy_version = ?,
                    association_explanation = ?
                WHERE id = ? OR gmail_id = ?
                """,
                (
                    case_id,
                    ASSOCIATION_POLICY_VERSION,
                    f"Manually confirmed link to {case_id}",
                    email_id,
                    email_id,
                ),
            )
        self.reactivate_case_applications(case_id)
        self.add_case_event(
            CaseEvent(
                case_id=case_id,
                event_type=CaseEventType.EMAIL_LINKED.value,
                payload_json=json.dumps(
                    {
                        "email_id": email_id,
                        "manual": True,
                        "confirmed": True,
                        "policy_version": ASSOCIATION_POLICY_VERSION,
                    }
                ),
            )
        )

    def save_lifecycle_task(self, task: dict[str, Any]) -> str:
        tid = task.get("id") or str(uuid.uuid4())
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO lifecycle_tasks (
                    id, case_id, kind, title, body, status, due_at, created_at, auto_send
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status=excluded.status,
                    body=excluded.body,
                    title=excluded.title
                """,
                (
                    tid,
                    task.get("case_id") or "",
                    task.get("kind") or "",
                    task.get("title") or "",
                    task.get("body") or "",
                    task.get("status") or "open",
                    task.get("due_at") or "",
                    task.get("created_at") or utc_now_iso(),
                    1 if task.get("auto_send") else 0,
                ),
            )
        return tid

    def save_followup_reminder(self, reminder: dict[str, Any]) -> str:
        rid = reminder.get("id") or str(uuid.uuid4())
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO followup_reminders (
                    id, case_id, kind, title, body, status, due_at, created_at,
                    fired_at, auto_send, schema_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status=excluded.status,
                    body=excluded.body,
                    title=excluded.title,
                    due_at=excluded.due_at,
                    fired_at=excluded.fired_at,
                    auto_send=0
                """,
                (
                    rid,
                    reminder.get("case_id") or "",
                    reminder.get("kind") or "",
                    reminder.get("title") or "",
                    reminder.get("body") or "",
                    reminder.get("status") or "open",
                    reminder.get("due_at") or "",
                    reminder.get("created_at") or utc_now_iso(),
                    reminder.get("fired_at") or "",
                    0,  # never auto-send
                    int(reminder.get("schema_version") or 1),
                ),
            )
        return rid

    def list_followup_reminders(
        self, *, status: str = "open", limit: int = 100
    ) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM followup_reminders WHERE status = ?
                ORDER BY due_at ASC, created_at DESC LIMIT ?
                """,
                (status, limit),
            ).fetchall()
        out = [dict(r) for r in rows]
        for row in out:
            row["auto_send"] = 0
        return out

    def update_followup_reminder(self, reminder_id: str, **fields: Any) -> None:
        allowed = {"status", "fired_at", "body", "title", "due_at"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return
        sets = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [reminder_id]
        with self.connection() as conn:
            conn.execute(
                f"UPDATE followup_reminders SET {sets}, auto_send = 0 WHERE id = ?",  # nosec B608  # column names from a fixed allow list
                values,
            )

    def list_lifecycle_tasks(
        self, *, status: str = "open", limit: int = 100
    ) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM lifecycle_tasks WHERE status = ?
                ORDER BY created_at DESC LIMIT ?
                """,
                (status, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def lifecycle_dashboard_counts(self) -> dict[str, int]:
        with self.connection() as conn:
            by_status: dict[str, int] = {}
            for r in conn.execute(
                "SELECT status, COUNT(*) AS c FROM application_cases GROUP BY status"
            ).fetchall():
                by_status[str(r["status"])] = int(r["c"])
            ambiguous = conn.execute(
                "SELECT COUNT(*) AS c FROM email_messages WHERE association_status = 'ambiguous'"
            ).fetchone()["c"]
            open_tasks = conn.execute(
                "SELECT COUNT(*) AS c FROM lifecycle_tasks WHERE status = 'open'"
            ).fetchone()["c"]
        return {
            "cases_total": sum(by_status.values()),
            "ambiguous_emails": int(ambiguous),
            "open_tasks": int(open_tasks),
            **{f"case_{k}": v for k, v in by_status.items()},
        }

    @staticmethod
    def _row_to_job(row: sqlite3.Row) -> Job:
        data = dict(row)
        data.pop("updated_at", None)
        return Job.from_dict(data)

    # --- Recruiting contact discovery (PR25) ---

    def upsert_recruiting_contact_result(
        self, result: Any, *, cache_key: str = ""
    ) -> str:
        """Persist a DiscoveryResult (FOUND / NOT_FOUND / …). Returns row id."""
        from core.contacts.models import DiscoveryResult

        if not isinstance(result, DiscoveryResult):
            raise TypeError("expected DiscoveryResult")
        best = result.best
        row_id = str(uuid.uuid4())
        payload = json.dumps(result.to_dict(), ensure_ascii=False)
        with self.connection() as conn:
            # Replace previous cache_key row if present
            if cache_key:
                conn.execute(
                    "DELETE FROM recruiting_contacts WHERE cache_key = ? AND status != 'INVALIDATED'",
                    (cache_key,),
                )
            conn.execute(
                """
                INSERT INTO recruiting_contacts (
                    id, job_id, case_id, schema_version, status, payload_json,
                    source_type, source_url, discovered_at, invalidated_at,
                    cache_key, contact_kind
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                """,
                (
                    row_id,
                    result.job_id or "",
                    result.case_id or "",
                    int(result.schema_version),
                    result.status,
                    payload,
                    (best.source_type if best else ""),
                    (best.source_url if best else ""),
                    result.discovered_at or utc_now_iso(),
                    cache_key or "",
                    (best.contact_kind if best else ""),
                ),
            )
        return row_id

    def get_recruiting_contact_cache(self, cache_key: str) -> dict[str, Any] | None:
        if not cache_key:
            return None
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM recruiting_contacts WHERE cache_key = ? "
                "AND status != 'INVALIDATED' ORDER BY discovered_at DESC LIMIT 1",
                (cache_key,),
            ).fetchone()
        if not row:
            return None
        data = dict(row)
        try:
            data["payload_json"] = json.loads(data.get("payload_json") or "{}")
        except json.JSONDecodeError:
            data["payload_json"] = {}
        return data

    def list_recruiting_contacts(
        self,
        *,
        job_id: str | None = None,
        case_id: str | None = None,
        include_invalidated: bool = False,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if job_id:
            clauses.append("job_id = ?")
            params.append(job_id)
        if case_id:
            clauses.append("case_id = ?")
            params.append(case_id)
        if not include_invalidated:
            clauses.append("status != 'INVALIDATED'")
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            f"SELECT * FROM recruiting_contacts {where} "
            f"ORDER BY discovered_at DESC LIMIT ?"
        )
        params.append(limit)
        with self.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            data = dict(row)
            try:
                data["payload_json"] = json.loads(data.get("payload_json") or "{}")
            except json.JSONDecodeError:
                data["payload_json"] = {}
            out.append(data)
        return out

    def invalidate_recruiting_contacts(
        self,
        *,
        job_id: str | None = None,
        case_id: str | None = None,
        cache_key: str | None = None,
    ) -> int:
        clauses: list[str] = ["status != 'INVALIDATED'"]
        params: list[Any] = []
        if job_id:
            clauses.append("job_id = ?")
            params.append(job_id)
        if case_id:
            clauses.append("case_id = ?")
            params.append(case_id)
        if cache_key:
            clauses.append("cache_key = ?")
            params.append(cache_key)
        if not (job_id or case_id or cache_key):
            return 0
        now = utc_now_iso()
        sql = (
            f"UPDATE recruiting_contacts SET status = 'INVALIDATED', "
            f"invalidated_at = ? WHERE {' AND '.join(clauses)}"
        )
        with self.connection() as conn:
            cur = conn.execute(sql, [now, *params])
            return int(cur.rowcount or 0)

    def delete_recruiting_contacts(
        self,
        *,
        job_id: str | None = None,
        case_id: str | None = None,
        contact_id: str | None = None,
    ) -> int:
        clauses: list[str] = []
        params: list[Any] = []
        if contact_id:
            clauses.append("id = ?")
            params.append(contact_id)
        if job_id:
            clauses.append("job_id = ?")
            params.append(job_id)
        if case_id:
            clauses.append("case_id = ?")
            params.append(case_id)
        if not clauses:
            return 0
        sql = f"DELETE FROM recruiting_contacts WHERE {' AND '.join(clauses)}"
        with self.connection() as conn:
            cur = conn.execute(sql, params)
            return int(cur.rowcount or 0)

