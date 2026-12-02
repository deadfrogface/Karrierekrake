"""Methoden von Database (ausgelagert aus database.py wegen Dateigröße)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Callable, Iterable, Iterator
from core.models import ApplicationRecord, Job, JobStatus
from core.deduplicator import company_key as _company_key, title_key as _title_key
from core.lifecycle import ApplicationCase, CaseEvent, LifecycleEvent
from core.database_schema import SCHEMA, _url_identity
from core.database_applications import _NOT_A_REPLY, ad_snapshot_from_job, migrate_application_columns


class _DatabaseStoreMixin:
    """Teil von Database; nur zusammen mit Database nutzbar."""

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a connection. Commit on the way out, unless a transaction() is open.

        Inside transaction() or an open batch() this joins that connection and
        does not commit or close it. Callers on the same Database then see
        uncommitted rows. A second Database() on the same file does not.
        """
        if self._txn_conn is not None:
            yield self._txn_conn
            return
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Run the block on one connection. Commit on success, roll back on any exception.

        Nested transaction() calls join the outermost transaction.
        The exception is not swallowed. The connection is closed afterwards.
        """
        if self._txn_conn is not None:
            yield self._txn_conn
            return
        conn = self._connect()
        self._txn_conn = conn
        try:
            yield conn
            conn.commit()
        except BaseException:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            self._txn_conn = None
            conn.close()

    @property
    def batch_skipped_writes(self) -> bool:
        """True when a batch() refused an upsert after a committed chunk."""
        return self._batch_skipped

    def _init_schema(self) -> None:
        with self.connection() as conn:
            # 1) Base tables/indexes that are safe for both fresh and legacy DBs.
            #    Do NOT create idx_jobs_run_id here — legacy jobs tables lack run_id.
            conn.executescript(SCHEMA)

            # 2) Migrate older DBs that predate run_id / search_runs / ranking_version / DACH.
            cols = {row[1] for row in conn.execute("PRAGMA table_info(jobs)").fetchall()}
            if "run_id" not in cols:
                conn.execute("ALTER TABLE jobs ADD COLUMN run_id TEXT DEFAULT ''")
            if "ranking_version" not in cols:
                conn.execute(
                    "ALTER TABLE jobs ADD COLUMN ranking_version TEXT DEFAULT ''"
                )
            if "country_code" not in cols:
                # Lazy-normalize on enrich; no mass backfill without backup.
                conn.execute(
                    "ALTER TABLE jobs ADD COLUMN country_code TEXT DEFAULT ''"
                )
            if "commute_duration_minutes" not in cols:
                conn.execute(
                    "ALTER TABLE jobs ADD COLUMN commute_duration_minutes REAL"
                )
            if "distance_source" not in cols:
                conn.execute(
                    "ALTER TABLE jobs ADD COLUMN distance_source TEXT DEFAULT ''"
                )
            if "airline_km" not in cols:
                conn.execute("ALTER TABLE jobs ADD COLUMN airline_km REAL")
            if "distance_error" not in cols:
                conn.execute(
                    "ALTER TABLE jobs ADD COLUMN distance_error TEXT DEFAULT ''"
                )

            migrate_application_columns(conn)

            # Geocode cache provenance (data_source / version) for DACH invalidation.
            geo_cols = {
                row[1]
                for row in conn.execute("PRAGMA table_info(geocode_cache)").fetchall()
            }
            if geo_cols:
                if "data_source" not in geo_cols:
                    conn.execute(
                        "ALTER TABLE geocode_cache ADD COLUMN data_source TEXT DEFAULT ''"
                    )
                if "data_version" not in geo_cols:
                    conn.execute(
                        "ALTER TABLE geocode_cache ADD COLUMN data_version TEXT DEFAULT ''"
                    )
                if "country_code" not in geo_cols:
                    conn.execute(
                        "ALTER TABLE geocode_cache ADD COLUMN country_code TEXT DEFAULT ''"
                    )
                if "resolution_status" not in geo_cols:
                    conn.execute(
                        "ALTER TABLE geocode_cache ADD COLUMN resolution_status TEXT DEFAULT ''"
                    )
                # Local-first migration: invalidate Google/Nominatim/empty-provenance rows.
                # Old API keys are never migrated; LocationService ignores stale sources.
                try:
                    conn.execute(
                        """
                        UPDATE geocode_cache
                        SET resolution_status = 'STALE',
                            data_source = 'stale_cleared',
                            data_version = '',
                            latitude = 0.0,
                            longitude = 0.0,
                            display_name = '__unresolved__'
                        WHERE lower(COALESCE(data_source, '')) IN (
                            '', 'google_geocoding', 'google_route_matrix',
                            'nominatim', 'maps', 'stale_cleared'
                        )
                        OR COALESCE(data_version, '') = ''
                        """
                    )
                    conn.execute(
                        """
                        DELETE FROM app_meta WHERE key IN (
                            'google_maps_api_key', 'maps_api_key',
                            'GOOGLE_MAPS_API_KEY', 'KARRIEREKRAKE_GOOGLE_MAPS_API_KEY',
                            'maps_proxy_token', 'maps_proxy_url'
                        )
                        """
                    )
                except Exception:
                    pass

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS search_runs (
                    id TEXT PRIMARY KEY,
                    started_at TEXT,
                    finished_at TEXT,
                    status TEXT,
                    stats_json TEXT DEFAULT '{}'
                )
                """
            )

            # 3) Index only after run_id is guaranteed to exist.
            cols = {row[1] for row in conn.execute("PRAGMA table_info(jobs)").fetchall()}
            if "run_id" in cols:
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_jobs_run_id ON jobs(run_id)"
                )

            # 4) Invalidate cached match scores from older ranking/alias algorithms.
            self._invalidate_stale_ranking_scores(conn)

            # 5) Recruiting contact discovery store (PR25).
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS recruiting_contacts (
                    id TEXT PRIMARY KEY,
                    job_id TEXT DEFAULT '',
                    case_id TEXT DEFAULT '',
                    schema_version INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL,
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    source_type TEXT DEFAULT '',
                    source_url TEXT DEFAULT '',
                    discovered_at TEXT,
                    invalidated_at TEXT DEFAULT '',
                    cache_key TEXT DEFAULT '',
                    contact_kind TEXT DEFAULT ''
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_recruiting_contacts_job "
                "ON recruiting_contacts(job_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_recruiting_contacts_case "
                "ON recruiting_contacts(case_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_recruiting_contacts_cache "
                "ON recruiting_contacts(cache_key)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_recruiting_contacts_status "
                "ON recruiting_contacts(status)"
            )

            # 6) Email association policy metadata (PR29) — never auto-overwrite confirmed.
            email_cols = {
                row[1]
                for row in conn.execute("PRAGMA table_info(email_messages)").fetchall()
            }
            if email_cols:
                if "association_policy_version" not in email_cols:
                    conn.execute(
                        "ALTER TABLE email_messages ADD COLUMN "
                        "association_policy_version TEXT DEFAULT ''"
                    )
                if "association_explanation" not in email_cols:
                    conn.execute(
                        "ALTER TABLE email_messages ADD COLUMN "
                        "association_explanation TEXT DEFAULT ''"
                    )
                if "association_evidence_json" not in email_cols:
                    conn.execute(
                        "ALTER TABLE email_messages ADD COLUMN "
                        "association_evidence_json TEXT DEFAULT '[]'"
                    )
                if "association_confirmed" not in email_cols:
                    conn.execute(
                        "ALTER TABLE email_messages ADD COLUMN "
                        "association_confirmed INTEGER DEFAULT 0"
                    )

            self._ensure_lifecycle_event_schema(conn)
            self._backfill_lifecycle_events_if_needed(conn)

            # 7) PR32 follow-up reminders (restart-persistent; never auto-send).
            self._ensure_followup_reminders_schema(conn)

    @staticmethod
    def _ensure_lifecycle_event_schema(conn: sqlite3.Connection) -> None:
        case_cols = {
            row[1]
            for row in conn.execute("PRAGMA table_info(application_cases)").fetchall()
        }
        if case_cols and "legacy_status" not in case_cols:
            conn.execute(
                "ALTER TABLE application_cases ADD COLUMN legacy_status TEXT DEFAULT ''"
            )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS lifecycle_events (
                id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                occurred_at TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                idempotency_key TEXT DEFAULT '',
                payload_json TEXT DEFAULT '{}',
                source TEXT DEFAULT '',
                confidence REAL DEFAULT 1.0,
                FOREIGN KEY(case_id) REFERENCES application_cases(id)
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_lifecycle_events_case ON lifecycle_events(case_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_lifecycle_events_occurred "
            "ON lifecycle_events(case_id, occurred_at)"
        )
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_lifecycle_events_idem
            ON lifecycle_events(case_id, idempotency_key)
            WHERE idempotency_key != ''
            """
        )

    @staticmethod
    def _ensure_followup_reminders_schema(conn: sqlite3.Connection) -> None:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS followup_reminders (
                id TEXT PRIMARY KEY,
                case_id TEXT DEFAULT '',
                kind TEXT DEFAULT '',
                title TEXT DEFAULT '',
                body TEXT DEFAULT '',
                status TEXT DEFAULT 'open',
                due_at TEXT DEFAULT '',
                created_at TEXT,
                fired_at TEXT DEFAULT '',
                auto_send INTEGER DEFAULT 0,
                schema_version INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_followup_reminders_status "
            "ON followup_reminders(status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_followup_reminders_case "
            "ON followup_reminders(case_id)"
        )

    @staticmethod
    def _invalidate_stale_ranking_scores(conn: sqlite3.Connection) -> None:
        """Zero scores whose ranking_version does not match the current strategy.

        Never softens hard filters — only clears stale soft scores so rematch
        can recompute. Jobs already hard-ignored keep their status.
        """
        from core.intent_aliases import ranking_version_token

        current = ranking_version_token()
        cols = {row[1] for row in conn.execute("PRAGMA table_info(jobs)").fetchall()}
        if "ranking_version" not in cols:
            return
        # Incomplete legacy stubs in tests may lack status/source_job_id — skip safely.
        required = {"match_score", "match_reasons", "ranking_version"}
        if not required.issubset(cols):
            return
        try:
            conn.execute(
                """
                UPDATE jobs
                SET match_score = 0,
                    match_reasons = '[]',
                    ranking_version = ''
                WHERE ranking_version IS NOT NULL
                  AND ranking_version != ''
                  AND ranking_version != ?
                """,
                (current,),
            )
        except Exception:
            return

    def recover_interrupted_state(self) -> None:
        """Heal rows left mid-flight after a crash / force-kill."""
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        with self.connection() as conn:
            conn.execute(
                "UPDATE jobs SET status = ?, updated_at = ? WHERE status = ?",
                ("needs_review", now, "applying"),
            )
            # Only status='running' — do not treat empty finished_at alone as interrupted
            # (live runs insert finished_at='' and must survive GUI Database() opens).
            try:
                conn.execute(
                    "UPDATE search_runs SET status = ?, finished_at = ? "
                    "WHERE status = ?",
                    ("interrupted", now, "running"),
                )
            except Exception:
                pass

    def upsert_jobs(
        self,
        jobs: Iterable[Job],
        *,
        chunk_size: int | None = None,
        should_stop: Callable[[], Any] | None = None,
    ) -> int:
        """Upsert jobs in committed chunks. Returns how many upserts ran.

        Same rules as upsert_job. A failed upsert rolls back only that job
        (its SAVEPOINT). Upserts that already succeeded are committed and
        the exception propagates, so a caller that continues keeps every
        other row. ``should_stop`` is checked between chunks. When it
        becomes true, already committed chunks stay and the rest is not written.
        """
        with self.batch(should_stop=should_stop, chunk_size=chunk_size):
            for job in jobs:
                self.upsert_job(job)
        return self._batch_written

    def get_job(self, job_id: str) -> Job | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return self._row_to_job(row) if row else None

    def list_jobs(
        self,
        *,
        min_match: int | None = None,
        max_distance: float | None = None,
        statuses: list[str] | None = None,
        hide_applied: bool = False,
        hide_duplicates: bool = True,
        remote_types: list[str] | None = None,
        source: str | None = None,
        company_query: str | None = None,
        title_query: str | None = None,
        city_query: str | None = None,
        limit: int = 500,
        include_unknown_distance: bool = False,
    ) -> list[Job]:
        clauses: list[str] = []
        params: list[Any] = []
        if min_match is not None:
            clauses.append("match_score >= ?")
            params.append(min_match)
        if max_distance is not None:
            # Remote always passes; hybrid/onsite need a known distance within radius.
            # NULL distance must not slip through (was: IS NULL OR …), except when
            # the caller still has to resolve places that were waiting on the index.
            if include_unknown_distance:
                clauses.append(
                    "(remote_type = 'remote' OR distance_km IS NULL "
                    "OR (distance_km IS NOT NULL AND distance_km <= ?))"
                )
            else:
                clauses.append(
                    "(remote_type = 'remote' OR (distance_km IS NOT NULL AND distance_km <= ?))"
                )
            params.append(max_distance)
        if statuses:
            clauses.append(f"status IN ({','.join('?' for _ in statuses)})")
            params.extend(statuses)
        if hide_applied:
            clauses.append("status != ?")
            params.append(JobStatus.APPLIED.value)
        if hide_duplicates:
            clauses.append("duplicate_of IS NULL")
        if remote_types:
            clauses.append(f"remote_type IN ({','.join('?' for _ in remote_types)})")
            params.extend(remote_types)
        if source:
            clauses.append("source = ?")
            params.append(source)
        if company_query:
            clauses.append("LOWER(company) LIKE ?")
            params.append(f"%{company_query.lower()}%")
        if title_query:
            clauses.append("LOWER(title) LIKE ?")
            params.append(f"%{title_query.lower()}%")
        if city_query:
            clauses.append("LOWER(city) LIKE ?")
            params.append(f"%{city_query.lower()}%")
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        sql = (
            f"SELECT * FROM jobs{where} "
            "ORDER BY match_score DESC, discovered_at DESC LIMIT ?"
        )
        params.append(limit)
        with self.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_job(r) for r in rows]

    def _applied_watcher(self) -> sqlite3.Connection:
        watch = self._applied_watch
        if watch is None:
            watch = self._connect()
            watch.rollback()
            self._applied_watch = watch
        return watch

    def _applied_block_keys(
        self,
    ) -> tuple[set[str], set[str], set[str], set[tuple[str, str]]]:
        """Normalized block keys. Rebuilt when another connection commits.

        ``PRAGMA data_version`` on the long-lived watcher changes for every
        commit except one made on the watcher itself. Hits do not open a
        connection. The watcher is rolled back so it does not keep a lock.
        """
        watch = self._applied_watcher()
        version = int(watch.execute("PRAGMA data_version").fetchone()[0])
        cached = self._applied_cache
        if cached is not None and cached[0] == version:
            watch.rollback()
            return cached[1]
        try:
            keys = self._load_applied_block_keys(watch)
        finally:
            watch.rollback()
        self._applied_cache = (version, keys)
        return keys

    @staticmethod
    def _load_applied_block_keys(
        conn: sqlite3.Connection,
    ) -> tuple[set[str], set[str], set[str], set[tuple[str, str]]]:
        prior_statuses = (
            JobStatus.APPLIED.value,
            JobStatus.FAILED.value,
            JobStatus.NEEDS_REVIEW.value,
            JobStatus.CAPTCHA.value,
            JobStatus.APPLYING.value,
        )
        placeholders = ",".join("?" for _ in prior_statuses)
        query = (  # nosec B608  # only '?' placeholders are interpolated
            "SELECT id, status, url, application_url, company, title FROM jobs "
            f"WHERE status IN ({placeholders})"
        )
        rows = conn.execute(query, prior_statuses).fetchall()
        applied_ids: set[str] = set()
        blocked_urls: set[str] = set()
        blocked_pairs: set[tuple[str, str]] = set()
        applied = JobStatus.APPLIED.value
        for record in rows:
            if record["status"] == applied and record["id"] is not None:
                applied_ids.add(record["id"])
            for candidate in (record["url"], record["application_url"]):
                key = _url_identity(candidate or "")
                if key:
                    blocked_urls.add(key)
            company_key = _company_key(record["company"] or "")
            title_key = _title_key(record["title"] or "")
            if company_key and title_key:
                blocked_pairs.add((company_key, title_key))
        application_job_ids = {
            record["job_id"]
            for record in conn.execute("SELECT job_id FROM applications").fetchall()
            if record["job_id"] is not None
        }
        return applied_ids, application_job_ids, blocked_urls, blocked_pairs

    def has_applied(self, job: Job) -> bool:
        """Hard safety: never apply twice (id, normalized URL, or company+title).

        Twin URL / company+title matching scans prior attempt statuses, not only
        APPLIED — FAILED/NEEDS_REVIEW/CAPTCHA/APPLYING must also block re-apply.

        The old body loaded every prior-status row and normalized URL, company
        and title in Python on every call, so n calls over n rows were
        superlinear. Block keys are built once per database generation.
        """
        url_keys = {_url_identity(u) for u in (job.url, job.application_url) if u}
        url_keys.discard("")
        company_key = _company_key(job.company)
        title_key = _title_key(job.title)
        applied_ids, application_job_ids, blocked_urls, blocked_pairs = (
            self._applied_block_keys()
        )
        if job.id in applied_ids:
            return True
        # Any applications row for this job_id counts as already handled,
        # including status APPLIED.
        if job.id in application_job_ids:
            return True
        for key in url_keys:
            if key in blocked_urls:
                return True
        if company_key and title_key and (company_key, title_key) in blocked_pairs:
            return True
        return False

    def count_applications_today(self) -> int:
        """Count only real applied submissions toward the daily cap."""
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) AS c FROM applications
                WHERE application_date LIKE ?
                  AND LOWER(COALESCE(status, '')) IN ('applied', 'submitted', 'ok')
                """,
                (f"{day}%",),
            ).fetchone()
        return int(row["c"] if row else 0)

    def list_applications(
        self,
        *,
        statuses: list[str] | None = None,
        limit: int = 500,
        archived: bool | None = None,
        starred_only: bool = False,
    ) -> list[ApplicationRecord]:
        """``archived``: None = all, False = only active, True = only archived."""
        sql = "SELECT * FROM applications"
        params: list[Any] = []
        where: list[str] = []
        if statuses:
            placeholders = ", ".join("?" for _ in statuses)
            where.append(f"status IN ({placeholders})")
            params.extend(statuses)
        if archived is not None:
            where.append("COALESCE(archived_at, '') " + ("<> ''" if archived else "= ''"))
        if starred_only:
            where.append("COALESCE(starred, 0) = 1")
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY application_date DESC LIMIT ?"
        params.append(limit)
        with self.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        result: list[ApplicationRecord] = []
        for row in rows:
            data = dict(row)
            result.append(
                ApplicationRecord(
                    id=data.get("id") or "",
                    job_id=data.get("job_id") or "",
                    company=data.get("company") or "",
                    position=data.get("position") or "",
                    application_date=data.get("application_date") or "",
                    platform=data.get("platform") or "",
                    status=data.get("status") or "",
                    cv_used=data.get("cv_used") or "",
                    cover_letter_used=data.get("cover_letter_used") or "",
                    result=data.get("result") or "",
                    error_message=data.get("error_message") or "",
                    archived_at=data.get("archived_at") or "",
                    starred=bool(data.get("starred") or 0),
                    ad_snapshot=data.get("ad_snapshot") or "",
                )
            )
        return result

    def get_meta(self, key: str) -> str | None:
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
            row = conn.execute(
                "SELECT value FROM app_meta WHERE key = ?", (key,)
            ).fetchone()
        return row["value"] if row else None

    def save_application(self, record: ApplicationRecord) -> str:
        if not record.id:
            record.id = str(uuid.uuid4())
        if not record.ad_snapshot and record.job_id:
            job = self.get_job(record.job_id)
            if job is not None:
                record.ad_snapshot = json.dumps(ad_snapshot_from_job(job), ensure_ascii=False)
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO applications (
                    id, job_id, company, position, application_date, platform,
                    status, cv_used, cover_letter_used, result, error_message, archived_at, starred, ad_snapshot
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.job_id,
                    record.company,
                    record.position,
                    record.application_date,
                    record.platform,
                    record.status,
                    record.cv_used,
                    record.cover_letter_used,
                    record.result,
                    record.error_message,
                    record.archived_at,
                    1 if record.starred else 0,
                    record.ad_snapshot,
                ),
            )
        return record.id

    def get_geocode(self, query: str) -> tuple[float, float, str, str] | None:
        """Return (lat, lon, display_name, cached_at) or None.

        Extra provenance columns (data_source/version) are available via
        ``get_geocode_record`` — this tuple shape stays backward compatible.
        """
        rec = self.get_geocode_record(query)
        if not rec:
            return None
        return (
            float(rec["latitude"]),
            float(rec["longitude"]),
            rec.get("display_name") or "",
            rec.get("cached_at") or "",
        )

    def get_geocode_record(self, query: str) -> dict[str, Any] | None:
        """Full geocode cache row including data_source / data_version."""
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM geocode_cache WHERE query = ?",
                (query.lower().strip(),),
            ).fetchone()
        if not row:
            return None
        keys = row.keys()
        return {k: row[k] for k in keys}

    def list_source_status(self) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM source_status ORDER BY source"
            ).fetchall()
        return [dict(r) for r in rows]

    def dashboard_stats(self, run_id: str | None = None) -> dict[str, int]:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self.connection() as conn:
            found = conn.execute(
                "SELECT COUNT(*) AS c FROM jobs WHERE discovered_at LIKE ?",
                (f"{day}%",),
            ).fetchone()["c"]
            new = conn.execute(
                "SELECT COUNT(*) AS c FROM jobs WHERE status = 'new' AND discovered_at LIKE ?",
                (f"{day}%",),
            ).fetchone()["c"]
            from core.matcher import percent_to_min_score

            # "75 %" of the realistic top score; a raw 75 is never reached (see core.matcher).
            matches = conn.execute(
                "SELECT COUNT(*) AS c FROM jobs WHERE match_score >= ? AND duplicate_of IS NULL",
                (percent_to_min_score(75),),
            ).fetchone()["c"]
            applied = conn.execute(
                "SELECT COUNT(*) AS c FROM applications WHERE status = 'applied' AND application_date LIKE ?",
                (f"{day}%",),
            ).fetchone()["c"]
            needs = conn.execute(
                "SELECT COUNT(*) AS c FROM jobs WHERE status = 'needs_review'"
            ).fetchone()["c"]
            errors = conn.execute(
                "SELECT COUNT(*) AS c FROM jobs WHERE status = 'failed'"
            ).fetchone()["c"]
            captcha = conn.execute(
                "SELECT COUNT(*) AS c FROM jobs WHERE status = 'captcha'"
            ).fetchone()["c"]
            applications_active = conn.execute(
                """
                SELECT COUNT(*) AS c FROM applications
                WHERE LOWER(COALESCE(status, '')) NOT IN (
                    'failed', 'closed', 'rejected', 'withdrawn', 'cancelled'
                )
                """
            ).fetchone()["c"]
            replies_attention = conn.execute(
                """
                SELECT COUNT(*) AS c FROM email_messages
                WHERE association_status IN ('ambiguous', 'review_required')
                """
            ).fetchone()["c"]
            this_run = 0
            rid = run_id or self.latest_run_id()
            if rid:
                this_run = conn.execute(
                    "SELECT COUNT(*) AS c FROM jobs WHERE run_id = ? AND duplicate_of IS NULL",
                    (rid,),
                ).fetchone()["c"]
            total_jobs = conn.execute("SELECT COUNT(*) AS c FROM jobs").fetchone()["c"]
        return {
            "jobs_found_today": int(found),
            "new_today": int(new),
            "matches_ge_75": int(matches),
            "applications_today": int(applied),
            "applications_active": int(applications_active),
            "replies_attention": int(replies_attention),
            "needs_review": int(needs),
            "errors": int(errors),
            "captcha": int(captcha),
            "this_run": int(this_run),
            "total_jobs": int(total_jobs),
        }

    def latest_run_id(self) -> str | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT id FROM search_runs ORDER BY started_at DESC, rowid DESC LIMIT 1"
            ).fetchone()
        return str(row["id"]) if row else None

    def clear_job_data(
        self,
        *,
        clear_applications: bool = True,
        clear_source_status: bool = True,
        clear_search_runs: bool = True,
        clear_geocode_cache: bool = False,
    ) -> dict[str, int]:
        """Remove job search data; never touches applicant profile files."""
        counts: dict[str, int] = {}
        with self.connection() as conn:
            if clear_applications:
                counts["applications"] = conn.execute("SELECT COUNT(*) AS c FROM applications").fetchone()["c"]
                conn.execute("DELETE FROM applications")
            counts["jobs"] = conn.execute("SELECT COUNT(*) AS c FROM jobs").fetchone()["c"]
            conn.execute("DELETE FROM jobs")
            if clear_source_status:
                counts["source_status"] = conn.execute(
                    "SELECT COUNT(*) AS c FROM source_status"
                ).fetchone()["c"]
                conn.execute("DELETE FROM source_status")
            if clear_search_runs:
                counts["search_runs"] = conn.execute(
                    "SELECT COUNT(*) AS c FROM search_runs"
                ).fetchone()["c"]
                conn.execute("DELETE FROM search_runs")
            if clear_geocode_cache:
                counts["geocode_cache"] = conn.execute(
                    "SELECT COUNT(*) AS c FROM geocode_cache"
                ).fetchone()["c"]
                conn.execute("DELETE FROM geocode_cache")
        return {k: int(v) for k, v in counts.items()}

    def find_existing_by_source(self, source: str, source_job_id: str) -> Job | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM jobs WHERE source = ? AND source_job_id = ?",
                (source, source_job_id),
            ).fetchone()
        return self._row_to_job(row) if row else None

    def get_case(self, case_id: str) -> ApplicationCase | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM application_cases WHERE id = ?", (case_id,)
            ).fetchone()
        return ApplicationCase.from_dict(dict(row)) if row else None

    def list_cases(
        self,
        *,
        statuses: list[str] | None = None,
        limit: int = 500,
    ) -> list[ApplicationCase]:
        sql = "SELECT * FROM application_cases"
        params: list[Any] = []
        if statuses:
            sql += f" WHERE status IN ({','.join('?' for _ in statuses)})"
            params.extend(statuses)
        sql += " ORDER BY updated_at DESC LIMIT ?"
        params.append(limit)
        with self.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [ApplicationCase.from_dict(dict(r)) for r in rows]

    def find_case_for_job(
        self,
        *,
        job_id: str = "",
        url_keys: set[str] | None = None,
        company_key: str = "",
        title_key: str = "",
        statuses: set[str] | frozenset[str] | None = None,
    ) -> dict[str, Any] | None:
        """Match a suppressing case. Never company-only (no company blacklist)."""
        url_keys = {k for k in (url_keys or set()) if k}
        status_filter = list(statuses) if statuses else None
        with self.connection() as conn:
            if job_id:
                row = conn.execute(
                    "SELECT * FROM application_cases WHERE job_id = ? LIMIT 1",
                    (job_id,),
                ).fetchone()
                if row and (
                    status_filter is None or (row["status"] or "") in status_filter
                ):
                    data = dict(row)
                    data["match_reason"] = "job_id"
                    return data
            if url_keys:
                rows = conn.execute(
                    "SELECT * FROM application_cases WHERE url_key != ''"
                ).fetchall()
                for r in rows:
                    if status_filter is not None and (r["status"] or "") not in status_filter:
                        continue
                    if (r["url_key"] or "") in url_keys:
                        data = dict(r)
                        data["match_reason"] = "url"
                        return data
            if company_key and title_key:
                rows = conn.execute(
                    """
                    SELECT * FROM application_cases
                    WHERE company_key = ? AND title_key = ?
                    """,
                    (company_key, title_key),
                ).fetchall()
                for r in rows:
                    if status_filter is not None and (r["status"] or "") not in status_filter:
                        continue
                    data = dict(r)
                    data["match_reason"] = "company_title"
                    return data
        return None

    def append_lifecycle_event(
        self,
        event: LifecycleEvent,
        *,
        recompute: bool = True,
    ) -> tuple[LifecycleEvent, bool]:
        if not event.case_id:
            raise ValueError("lifecycle event requires case_id")
        case = self.get_case(event.case_id)
        if case is None:
            raise ValueError(f"unknown case_id: {event.case_id}")

        self._ensure_seed_lifecycle_event(case)

        ev = event.with_defaults()
        if not ev.id:
            ev = LifecycleEvent(
                event_type=ev.event_type,
                occurred_at=ev.occurred_at,
                idempotency_key=ev.idempotency_key,
                payload=dict(ev.payload or {}),
                id=str(uuid.uuid4()),
                case_id=ev.case_id or event.case_id,
                recorded_at=ev.recorded_at,
                source=ev.source,
                confidence=ev.confidence,
            )
        inserted = True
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
                        ev.id,
                        ev.case_id,
                        ev.event_type,
                        ev.occurred_at,
                        ev.recorded_at,
                        ev.idempotency_key or "",
                        json.dumps(ev.payload or {}, ensure_ascii=False),
                        ev.source or "",
                        float(ev.confidence),
                    ),
                )
        except sqlite3.IntegrityError:
            inserted = False
            if ev.idempotency_key:
                with self.connection() as conn:
                    row = conn.execute(
                        """
                        SELECT * FROM lifecycle_events
                        WHERE case_id = ? AND idempotency_key = ?
                        LIMIT 1
                        """,
                        (ev.case_id, ev.idempotency_key),
                    ).fetchone()
                if row:
                    ev = self._row_to_lifecycle_event(row)

        if inserted and ev.event_type not in _NOT_A_REPLY:
            self.reactivate_case_applications(ev.case_id)
        if recompute:
            self.recompute_case_status(ev.case_id)
        return ev, inserted

    @staticmethod
    def _row_to_lifecycle_event(row: Any) -> LifecycleEvent:
        payload_raw = row["payload_json"] or "{}"
        try:
            payload = json.loads(payload_raw) if isinstance(payload_raw, str) else {}
        except json.JSONDecodeError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        return LifecycleEvent(
            id=row["id"],
            case_id=row["case_id"],
            event_type=row["event_type"],
            occurred_at=row["occurred_at"] or "",
            recorded_at=row["recorded_at"] or "",
            idempotency_key=row["idempotency_key"] or "",
            payload=payload,
            source=row["source"] or "",
            confidence=float(row["confidence"] or 0),
        )

    def list_lifecycle_events(
        self, case_id: str, *, limit: int = 500
    ) -> list[LifecycleEvent]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM lifecycle_events WHERE case_id = ?
                ORDER BY occurred_at ASC, recorded_at ASC, id ASC
                LIMIT ?
                """,
                (case_id, limit),
            ).fetchall()
        return [self._row_to_lifecycle_event(r) for r in rows]

    def list_case_events(self, case_id: str, *, limit: int = 100) -> list[CaseEvent]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM case_events WHERE case_id = ?
                ORDER BY created_at DESC LIMIT ?
                """,
                (case_id, limit),
            ).fetchall()
        out: list[CaseEvent] = []
        for r in rows:
            out.append(
                CaseEvent(
                    id=r["id"],
                    case_id=r["case_id"],
                    event_type=r["event_type"],
                    payload_json=r["payload_json"] or "{}",
                    created_at=r["created_at"] or "",
                    confidence=float(r["confidence"] or 0),
                )
            )
        return out

    def get_email_message(self, email_id: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM email_messages WHERE id = ? OR gmail_id = ? LIMIT 1",
                (email_id, email_id),
            ).fetchone()
        return dict(row) if row else None

    def get_email_by_gmail_id(self, gmail_id: str) -> dict[str, Any] | None:
        gid = (gmail_id or "").strip()
        if not gid:
            return None
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM email_messages WHERE gmail_id = ? LIMIT 1",
                (gid,),
            ).fetchone()
        return dict(row) if row else None

    def has_gmail_message(self, gmail_id: str) -> bool:
        return self.get_email_by_gmail_id(gmail_id) is not None

    def list_ambiguous_emails(self, *, limit: int = 100) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM email_messages
                WHERE association_status IN ('ambiguous', 'review_required')
                ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def count_unrelated_emails(self) -> int:
        with self.connection() as conn:
            return int(conn.execute(
                f"SELECT COUNT(*) FROM email_messages WHERE {self.UNRELATED_MAIL_SQL}").fetchone()[0])  # nosec B608  # constant SQL fragment

    def list_inbox_emails(self, *, limit: int = 200, query: str = "", category: str = "",
                          relevant_only: bool = False) -> list[dict[str, Any]]:
        """Filter before pagination so older sorted mail remains discoverable."""
        clauses, parameters = [], []
        if relevant_only:
            clauses.append("NOT " + self.UNRELATED_MAIL_SQL)
        q = (query or "").strip().lower()
        if q:
            clauses.append("(instr(lower(COALESCE(subject, '')), ?) > 0 OR instr(lower(COALESCE(sender, '')), ?) > 0 OR instr(lower(COALESCE(body_text, '')), ?) > 0)")
            parameters.extend([q, q, q])
        if category:
            clauses.append("category = ?")
            parameters.append(category)
        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        parameters.append(int(limit))
        with self.connection() as conn:
            query = (  # nosec B608  # fixed clauses, values bound as parameters
                f"SELECT * FROM email_messages {where} "
                "ORDER BY CASE WHEN association_status IN ('ambiguous', 'review_required') THEN 0 ELSE 1 END, "
                "COALESCE(NULLIF(received_at, ''), created_at) DESC LIMIT ?"
            )
            rows = conn.execute(query, parameters).fetchall()
        return [dict(row) for row in rows]
