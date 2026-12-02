"""Ausgelagert aus database.py (Dateigröße); database importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
from urllib.parse import parse_qs, urlparse


def _url_identity(url: str) -> str:
    """Stable identity for job URLs (Indeed jk=, strip tracking params)."""
    raw = (url or "").strip()
    if not raw:
        return ""
    try:
        parsed = urlparse(raw)
    except Exception:
        return raw.lower()
    host = (parsed.netloc or "").lower()
    path = (parsed.path or "").rstrip("/").lower()
    qs = parse_qs(parsed.query or "")
    if "jk" in qs and qs["jk"]:
        return f"indeed:jk:{qs['jk'][0].lower()}"
    # Drop common tracking params
    keep = []
    for key in sorted(qs):
        if key.lower() in {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "from", "ref", "si"}:
            continue
        for val in qs[key]:
            keep.append(f"{key.lower()}={val.lower()}")
    query = "&".join(keep)
    return f"{host}{path}?{query}" if query else f"{host}{path}"


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    source TEXT,
    source_job_id TEXT,
    title TEXT,
    company TEXT,
    description TEXT,
    city TEXT,
    postal_code TEXT,
    address TEXT,
    country_code TEXT DEFAULT '',
    latitude REAL,
    longitude REAL,
    distance_km REAL,
    airline_km REAL,
    commute_duration_minutes REAL,
    distance_source TEXT DEFAULT '',
    distance_error TEXT DEFAULT '',
    remote_type TEXT,
    employment_type TEXT,
    salary_min REAL,
    salary_max REAL,
    salary_text TEXT,
    published_at TEXT,
    discovered_at TEXT,
    url TEXT,
    application_url TEXT,
    ats_type TEXT,
    match_score INTEGER DEFAULT 0,
    match_reasons TEXT DEFAULT '[]',
    rejection_reasons TEXT DEFAULT '[]',
    status TEXT DEFAULT 'new',
    duplicate_of TEXT,
    alt_sources TEXT DEFAULT '[]',
    run_id TEXT DEFAULT '',
    ranking_version TEXT DEFAULT '',
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS applications (
    id TEXT PRIMARY KEY,
    job_id TEXT NOT NULL,
    company TEXT,
    position TEXT,
    application_date TEXT,
    platform TEXT,
    status TEXT,
    cv_used TEXT,
    cover_letter_used TEXT,
    result TEXT,
    error_message TEXT,
    archived_at TEXT DEFAULT '',
    starred INTEGER DEFAULT 0,
    ad_snapshot TEXT DEFAULT '',
    FOREIGN KEY(job_id) REFERENCES jobs(id)
);

CREATE TABLE IF NOT EXISTS geocode_cache (
    query TEXT PRIMARY KEY,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    display_name TEXT,
    cached_at TEXT,
    data_source TEXT DEFAULT '',
    data_version TEXT DEFAULT '',
    country_code TEXT DEFAULT '',
    resolution_status TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS source_status (
    source TEXT PRIMARY KEY,
    status TEXT,
    message TEXT,
    checked_at TEXT,
    jobs_found INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS search_runs (
    id TEXT PRIMARY KEY,
    started_at TEXT,
    finished_at TEXT,
    status TEXT,
    stats_json TEXT DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_company_title ON jobs(company, title);
CREATE INDEX IF NOT EXISTS idx_jobs_match ON jobs(match_score DESC);
CREATE INDEX IF NOT EXISTS idx_apps_job ON applications(job_id);
-- Query patterns: find_by_source, has_applied URL/status, dashboard date counts
CREATE INDEX IF NOT EXISTS idx_jobs_source_job_id ON jobs(source, source_job_id);
CREATE INDEX IF NOT EXISTS idx_jobs_discovered ON jobs(discovered_at);
CREATE INDEX IF NOT EXISTS idx_jobs_url ON jobs(url);
CREATE INDEX IF NOT EXISTS idx_apps_date ON applications(application_date);
CREATE INDEX IF NOT EXISTS idx_apps_status ON applications(status);

CREATE TABLE IF NOT EXISTS application_cases (
    id TEXT PRIMARY KEY,
    job_id TEXT DEFAULT '',
    company TEXT,
    position TEXT,
    status TEXT DEFAULT 'to_apply',
    source TEXT DEFAULT '',
    url TEXT DEFAULT '',
    application_url TEXT DEFAULT '',
    contact_email TEXT DEFAULT '',
    contact_name TEXT DEFAULT '',
    contact_phone TEXT DEFAULT '',
    applied_at TEXT DEFAULT '',
    updated_at TEXT,
    created_at TEXT,
    notes TEXT DEFAULT '',
    company_key TEXT DEFAULT '',
    title_key TEXT DEFAULT '',
    url_key TEXT DEFAULT '',
    legacy_status TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS case_events (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT DEFAULT '{}',
    created_at TEXT,
    confidence REAL DEFAULT 1.0,
    FOREIGN KEY(case_id) REFERENCES application_cases(id)
);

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
);

CREATE TABLE IF NOT EXISTS email_messages (
    id TEXT PRIMARY KEY,
    gmail_id TEXT DEFAULT '',
    thread_id TEXT DEFAULT '',
    subject TEXT DEFAULT '',
    sender TEXT DEFAULT '',
    body_text TEXT DEFAULT '',
    category TEXT DEFAULT '',
    confidence REAL DEFAULT 0,
    case_id TEXT DEFAULT '',
    association_status TEXT DEFAULT 'unlinked',
    association_policy_version TEXT DEFAULT '',
    association_explanation TEXT DEFAULT '',
    association_evidence_json TEXT DEFAULT '[]',
    association_confirmed INTEGER DEFAULT 0,
    received_at TEXT DEFAULT '',
    created_at TEXT,
    UNIQUE(gmail_id)
);

CREATE TABLE IF NOT EXISTS lifecycle_tasks (
    id TEXT PRIMARY KEY,
    case_id TEXT DEFAULT '',
    kind TEXT DEFAULT '',
    title TEXT DEFAULT '',
    body TEXT DEFAULT '',
    status TEXT DEFAULT 'open',
    due_at TEXT DEFAULT '',
    created_at TEXT,
    auto_send INTEGER DEFAULT 0
);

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
);

CREATE INDEX IF NOT EXISTS idx_cases_status ON application_cases(status);
CREATE INDEX IF NOT EXISTS idx_cases_company_title ON application_cases(company_key, title_key);
CREATE INDEX IF NOT EXISTS idx_cases_url_key ON application_cases(url_key);
CREATE INDEX IF NOT EXISTS idx_cases_job ON application_cases(job_id);
CREATE INDEX IF NOT EXISTS idx_case_events_case ON case_events(case_id);
CREATE INDEX IF NOT EXISTS idx_lifecycle_events_case ON lifecycle_events(case_id);
CREATE INDEX IF NOT EXISTS idx_lifecycle_events_occurred ON lifecycle_events(case_id, occurred_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_lifecycle_events_idem
    ON lifecycle_events(case_id, idempotency_key)
    WHERE idempotency_key != '';
CREATE INDEX IF NOT EXISTS idx_email_case ON email_messages(case_id);
CREATE INDEX IF NOT EXISTS idx_email_assoc ON email_messages(association_status);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON lifecycle_tasks(status);
CREATE INDEX IF NOT EXISTS idx_followup_reminders_status ON followup_reminders(status);
CREATE INDEX IF NOT EXISTS idx_followup_reminders_case ON followup_reminders(case_id);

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
);

CREATE INDEX IF NOT EXISTS idx_recruiting_contacts_job ON recruiting_contacts(job_id);
CREATE INDEX IF NOT EXISTS idx_recruiting_contacts_case ON recruiting_contacts(case_id);
CREATE INDEX IF NOT EXISTS idx_recruiting_contacts_cache ON recruiting_contacts(cache_key);
CREATE INDEX IF NOT EXISTS idx_recruiting_contacts_status ON recruiting_contacts(status);
"""
