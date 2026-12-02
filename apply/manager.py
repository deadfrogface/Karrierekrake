"""Application manager — safety checks and adapter dispatch."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

from apply.ashby import AshbyApplier
from apply.base import ApplyResult, BaseApplier, SubmitOutcome
from apply.detector import ATSDetector, classify_ats_support
from apply.greenhouse import GreenhouseApplier
from apply.indeed import IndeedApplier
from apply.lever import LeverApplier
from apply.linkedin import LinkedInApplier
from apply.personio import PersonioApplier
from apply.preview import build_application_preview
from apply.smartrecruiters import SmartRecruitersApplier
from apply.stepstone import StepstoneApplier
from apply.successfactors import SuccessFactorsApplier
from apply.workday import WorkdayApplier
from core.application_queue import is_application_source
from core.config import AppConfig
from core.cover_letter import compose_cover_letter, cover_profile_fingerprint
from core.database import Database
from core.known_jobs import refuse_reapply
from core.lifecycle import CaseStatus
from core.models import ApplicationRecord, Job, JobStatus, OperatingMode, utc_now_iso
from core.parser_debt import auto_actions_blocked

logger = logging.getLogger("karrierekrake")

APPLIERS: dict[str, type[BaseApplier]] = {
    "greenhouse": GreenhouseApplier,
    "lever": LeverApplier,
    "ashby": AshbyApplier,
    "indeed": IndeedApplier,
    "linkedin": LinkedInApplier,
    "workday": WorkdayApplier,
    "personio": PersonioApplier,
    "stepstone": StepstoneApplier,
    "smartrecruiters": SmartRecruitersApplier,
    "successfactors": SuccessFactorsApplier,
}


class ApplicationManager:
    def __init__(self, config: AppConfig, db: Database, page=None) -> None:
        self.config = config
        self.db = db
        self.page = page
        self.applied_this_run = 0
        self.failed_this_run = 0
        self._last_submission_at: float | None = None
        # Fail-closed submit gate: snapshot at manager creation. A mid-run settings
        # escalate (dry_run off / auto-submit on) must never open this gate.
        # Tightening safety live still closes submit via _submit_allowed().
        settings = config.settings
        self._submit_gate_open = (
            settings.mode == OperatingMode.FULLY_AUTOMATIC.value
            and not bool(settings.dry_run)
            and bool(getattr(settings, "automatic_submission", False))
        )

    def _resolve_cv_path(self) -> Path | None:
        """Resolve the active CV (role=cv). Cover letters never win."""
        from core.documents import resolve_active_cv_path

        meta: dict = {}
        meta_path = self.config.root / "meta.json"
        if meta_path.is_file():
            try:
                import json

                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                meta = {}
        path = resolve_active_cv_path(
            meta,
            fallback_cv_path=self.config.application.cv_path,
            root=self.config.root,
        )
        if path is None:
            return None
        # Refuse non-cv roles even if path was somehow set.
        variants = meta.get("cv_variants") or []
        for v in variants:
            if str(v.get("path") or "") in {str(path), self.config.application.cv_path}:
                from core.documents import normalize_role

                if normalize_role(v.get("role")) != "cv":
                    return None
        return path

    def _extra_document_paths(self) -> list[Path]:
        from core.documents import sendable_extra_documents

        meta_path = self.config.root / "meta.json"
        try:
            import json

            meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
        except (OSError, ValueError):
            return []
        return sendable_extra_documents(meta, root=self.config.root)

    def _submit_allowed(self, settings, *, force_submit: bool | None) -> bool:
        """Final submit only when start-of-run gate AND live settings permit it."""
        live_dry = bool(settings.dry_run)
        if force_submit is not None:
            return bool(force_submit) and not live_dry and self._submit_gate_open
        live_ok = (
            settings.mode == OperatingMode.FULLY_AUTOMATIC.value
            and not live_dry
            and bool(getattr(settings, "automatic_submission", False))
        )
        return bool(self._submit_gate_open and live_ok)

    def can_auto_apply(self, job: Job) -> tuple[bool, str]:
        settings = self.config.settings
        debt = auto_actions_blocked(self.config)
        if debt.blocked:
            return False, debt.reason
        if not is_application_source(job):
            return False, "source not allowlisted"
        if job.match_score < settings.minimum_match_for_auto_apply:
            return False, f"score {job.match_score} < {settings.minimum_match_for_auto_apply}"
        # Defense in depth: ApplicationCase known statuses even if search dedup failed.
        blocked, block_reason = refuse_reapply(self.db, job)
        if blocked:
            return False, block_reason
        if self.db.has_applied(job):
            return False, "already applied (safety)"
        if self.applied_this_run >= settings.max_applications_per_run:
            return False, "max applications per run reached"
        if self.db.count_applications_today() >= settings.max_applications_per_day:
            return False, "max applications per day reached"
        if self.failed_this_run >= settings.max_failed_applications_per_run:
            return False, "max failed applications per run reached"
        app = self.config.application
        missing = [
            f
            for f, v in {
                "first_name": app.first_name,
                "last_name": app.last_name,
                "email": app.email,
                "phone": app.phone,
                "cv_path": app.cv_path,
            }.items()
            if not str(v or "").strip()
        ]
        if missing:
            return False, f"missing profile fields: {', '.join(missing)}"
        cv_path = self._resolve_cv_path()
        if cv_path is None or not cv_path.is_file():
            return False, "CV file missing or unreadable"
        # Role hard-block: active document must be a CV.
        try:
            with cv_path.open("rb") as fh:
                fh.read(1)
        except OSError:
            return False, "CV file missing or unreadable"
        # Treat stored "unknown" like empty so URL re-detection can still win.
        ats = (
            job.ats_type
            if job.ats_type and job.ats_type != "unknown"
            else ATSDetector.detect(job.application_url or job.url)
        )
        if ats == "unknown" or ats not in APPLIERS:
            return False, f"ATS unsupported: {ats}"
        return True, "ok"

    def _needs_review(self, job: Job, reason: str) -> ApplyResult:
        job.status = JobStatus.NEEDS_REVIEW.value
        job.rejection_reasons = list({*job.rejection_reasons, reason})
        self.db.upsert_job(job)
        return ApplyResult(success=False, needs_review=True, error_message=reason)

    def _approved_letter_paths(self, job: Job) -> tuple[Path, Path]:
        letter = Path(self.config.root) / "cover_letters" / f"{job.id}.txt"
        return letter, letter.with_name(f"{job.id}.meta.json")

    def _matching_approved_cover(self, job: Job) -> tuple[str, Path] | ApplyResult | None:
        """Approved file bytes when the stored fingerprint still matches.

        A file plus meta.json is an approval. A mismatch keeps those bytes
        and returns needs_review. No pair means there is nothing to send.
        """
        letter_path, meta_path = self._approved_letter_paths(job)
        if not (letter_path.is_file() and meta_path.is_file()):
            return None
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeError):
            meta = {}
        stored = str(meta.get("profile_fingerprint") or "").strip()
        current = cover_profile_fingerprint(self.config, job)
        if not stored or stored != current:
            return self._needs_review(job, "profile_changed_evidence_lost")
        try:
            cover = letter_path.read_bytes().decode("utf-8")
        except (OSError, UnicodeError):
            return self._needs_review(job, "profile_changed_evidence_lost")
        return cover, letter_path

    def _save_unapproved_draft(self, job: Job) -> None:
        """Compose a draft beside the approval path. Never write that path."""
        outcome = compose_cover_letter(job, self.config)
        text = outcome.text if outcome.ok else ""
        if not text.strip():
            return
        draft = Path(self.config.root) / "cover_letters" / "drafts" / f"{job.id}.txt"
        draft.parent.mkdir(parents=True, exist_ok=True)
        draft.write_text(text, encoding="utf-8", newline="")

    def _screen_approved_cover(self, job: Job, cover: str) -> ApplyResult | None:
        from core.cover_guard import (
            ClaimScreen,
            confirmed_profile_text,
            prepare_cover_check,
            screen_cover_letter,
            screen_prepared_letter,
        )

        debt = auto_actions_blocked(self.config)
        job_text = f"{job.title} {job.description}"
        allowed = f"{job.title} {job.company}"
        # Same profile side as the preview dialog: named-contact salutation,
        # gender and native rules with the confirmed languages.
        check = prepare_cover_check(self.config, job_text, allowed)
        # The legacy scan gets the same native languages and gender, so a
        # confirmed native language is not blocked there by an empty profile.
        # Both scans must pass, so nothing either scan blocks is let through.
        legacy = screen_cover_letter(
            cover,
            confirmed_text=confirmed_profile_text(self.config),
            job_text=job_text,
            allowed_context=allowed,
            native_languages=check.native_languages,
            profile_languages=check.profile_languages,
            level_languages=check.level_languages,
            applicant_gender=check.applicant_gender,
        )
        prepared = screen_prepared_letter(cover, check)
        claim_screen = ClaimScreen(
            ok=legacy.ok and prepared.ok,
            violations=list(legacy.violations) + list(prepared.violations),
        )
        # Supervised path only (review_before_submit: a person reviews before
        # anything is sent): native / gender / salutation findings the user
        # confirmed in the preview for exactly this letter version count.
        # The unattended fully automatic path never uses confirmations.
        if (
            not claim_screen.ok
            and not debt.blocked
            and cover.strip()
            and self.config.settings.mode == OperatingMode.REVIEW_BEFORE_SUBMIT.value
        ):
            from core.cover_guard import (
                confirmed_findings_release,
                stored_confirmation_keys,
            )

            # Keys were computed on the preview text (LF); an approved file
            # read back with CRLF (Windows write_text) is the same version.
            letter = cover.replace("\r\n", "\n")
            if confirmed_findings_release(
                letter,
                check,
                claim_screen.violations,
                stored_confirmation_keys(self.config.root, str(job.id or "")),
            ):
                claim_screen = ClaimScreen(ok=True, violations=[])
        if debt.blocked or not cover.strip() or not claim_screen.ok:
            reason = debt.reason or (
                "needs_confirmation: unsubstantiated_claims"
                if not claim_screen.ok
                else "needs_confirmation: cover_blocked"
            )
            return self._needs_review(job, reason)
        return None

    def prepare_and_apply(self, job: Job, *, force_submit: bool | None = None) -> ApplyResult:
        settings = self.config.settings
        mode = settings.mode
        submit = self._submit_allowed(settings, force_submit=force_submit)

        allowed, reason = self.can_auto_apply(job)
        if not allowed:
            # Hard safety blocks apply in every mode (review must not open ATS
            # without CV / against duplicates). Soft reasons (score, ATS) still
            # allow review-mode preview attempts.
            hard_block = (
                reason.startswith("already applied")
                or reason.startswith("missing profile fields")
                or reason.startswith("CV file missing")
                or reason.startswith("max applications")
                or reason.startswith("max failed")
                or reason.startswith("source not allowlisted")
                or reason.startswith("demo source")
                or reason.startswith("needs_confirmation")
            )
            if hard_block or mode == OperatingMode.FULLY_AUTOMATIC.value:
                existing = self.db.get_job(job.id) if job.id else None
                protected = {
                    JobStatus.APPLIED.value,
                    JobStatus.FAILED.value,
                    JobStatus.NEEDS_REVIEW.value,
                    JobStatus.CAPTCHA.value,
                    JobStatus.APPLYING.value,
                }
                # Never demote an attempt/outcome row when blocking re-entry.
                if existing is None or existing.status not in protected:
                    job.status = JobStatus.NEEDS_REVIEW.value
                    job.rejection_reasons = list({*job.rejection_reasons, reason})
                    self.db.upsert_job(job)
                return ApplyResult(success=False, needs_review=True, error_message=reason)

        from browser.site_pauses import SitePauses
        site_pauses = SitePauses(self.config.root / "cache" / "application-site-pauses.sqlite3")
        if site_pauses.paused(job.application_url or job.url):
            return self._needs_review(job, "website_temporarily_paused")

        ats = ATSDetector.detect(job.application_url or job.url)
        job.ats_type = ats
        support, note = classify_ats_support(ats, job.application_url or job.url)
        # Safety: never final-submit for partial/unknown ATS (Personio etc.),
        # even under fully_automatic + automatic_submission.
        if submit and support != "supported":
            submit = False
            logger.info(
                "Submit blocked: ATS %s classified as %s (final submit only when supported)",
                ats,
                support,
            )
        preview = build_application_preview(
            job,
            self.config,
            meta=(
                __import__("json").loads(
                    (self.config.root / "meta.json").read_text(encoding="utf-8")
                )
                if (self.config.root / "meta.json").is_file()
                else None
            ),
        )
        if getattr(preview, "quality_gate", "") == "BLOCKED":
            reason = "CV hard-block: " + "; ".join(preview.warnings[:2] or ["document role/CV invalid"])
            job.status = JobStatus.NEEDS_REVIEW.value
            job.rejection_reasons = list({*job.rejection_reasons, reason})
            self.db.upsert_job(job)
            return ApplyResult(success=False, needs_review=True, error_message=reason)
        if ats == "unknown" or ats not in APPLIERS:
            job.status = JobStatus.NEEDS_REVIEW.value
            job.rejection_reasons = list(
                {
                    *job.rejection_reasons,
                    f"ATS {ats}: {note}",
                    f"URL: {job.application_url or job.url or '—'}",
                }
            )
            self.db.upsert_job(job)
            self.db.save_application(
                ApplicationRecord(
                    job_id=job.id,
                    company=job.company,
                    position=job.title,
                    application_date=utc_now_iso(),
                    platform=ats,
                    status=JobStatus.NEEDS_REVIEW.value,
                    cv_used=str(self.config.application.cv_path or ""),
                    cover_letter_used="",
                    result="manual_required",
                    error_message=(
                        f"Unsupported ATS: {ats} ({support}). {note}\n\n"
                        f"--- PREVIEW ---\n{preview.text_report()}"
                    ),
                )
            )
            return ApplyResult(
                success=False,
                needs_review=True,
                manual_required=True,
                error_message=f"Unsupported ATS: {ats} — open URL manually",
            )

        if self.page is None:
            return ApplyResult(success=False, error_message="Browser page not available")

        # Final never-apply-twice check
        if self.db.has_applied(job):
            return ApplyResult(success=False, error_message="already applied (safety)")

        approved = self._matching_approved_cover(job)
        if isinstance(approved, ApplyResult):
            return approved
        if approved is None:
            self._save_unapproved_draft(job)
            return self._needs_review(job, "needs_confirmation: cover_not_approved")
        cover, cover_path = approved
        screened = self._screen_approved_cover(job, cover)
        if screened is not None:
            return screened
        cv_path = self._resolve_cv_path()

        # Gratis-Test (nur wenn der Verkauf aktiv ist): nach 3 abgeschickten Bewerbungen nicht mehr
        # selbst absenden, sondern zur Prüfung legen; vorbereiten und selbst absenden bleibt frei.
        from core.commercial import trial
        would_submit = bool(submit) and not bool(settings.dry_run) and self._submit_gate_open
        if would_submit and not trial.application_allowed(job.id or job.url):
            return self._needs_review(job, "trial_exhausted")

        job.status = JobStatus.APPLYING.value
        self.db.upsert_job(job)

        # Central safety: dry_run always forces submit=False on every applier.
        # Fail-closed: live dry_run OR closed start gate both force dry.
        effective_dry_run = bool(settings.dry_run) or not submit or not self._submit_gate_open
        effective_submit = bool(submit) and not effective_dry_run
        if effective_dry_run:
            logger.info(
                "TEST MODE: ApplicationManager will not allow final submit "
                "(settings.dry_run=%s, mode=%s, force_submit=%s, gate_open=%s)",
                settings.dry_run,
                mode,
                force_submit,
                self._submit_gate_open,
            )
        applier_cls = APPLIERS[ats]
        applier = applier_cls(
            self.page, dry_run=effective_dry_run, submit=effective_submit
        )
        applier.extra_documents = self._extra_document_paths()
        if effective_submit and self._last_submission_at is not None:
            remaining = settings.delay_between_applications_seconds - (time.monotonic() - self._last_submission_at)
            if remaining > 0:
                time.sleep(remaining)
        result = applier.apply(
            job,
            cv_path if cv_path is not None and cv_path.is_file() else None,
            cover,
            self.config.application,
        )

        # Always attach intended preview for dry-run / review inspection.
        preview_blob = preview.text_report()
        if result.dry_run_stopped or result.needs_review or not result.submitted:
            extra = (result.error_message or "").strip()
            result.error_message = (
                f"{extra}\n\n--- PREVIEW ---\n{preview_blob}".strip()
                if extra
                else f"--- PREVIEW ---\n{preview_blob}"
            )

        status = JobStatus.NEEDS_REVIEW.value
        if result.captcha_detected:
            status = JobStatus.CAPTCHA.value
            site_pauses.pause(job.application_url or job.url)
            # A deferred website is not an application failure and must not
            # exhaust the run's failure budget for unrelated employers.
        elif result.needs_review or result.manual_required or result.dry_run_stopped:
            status = JobStatus.NEEDS_REVIEW.value
        elif result.success and result.submitted:
            status = JobStatus.APPLIED.value
            self.applied_this_run += 1
            trial.record_application(job.id or job.url)
        elif result.success and not result.submitted:
            status = JobStatus.NEEDS_REVIEW.value
        else:
            status = JobStatus.FAILED.value
            self.failed_this_run += 1

        job.status = status
        self.db.upsert_job(job)
        self.db.save_application(
            ApplicationRecord(
                job_id=job.id,
                company=job.company,
                position=job.title,
                application_date=utc_now_iso(),
                platform=ats,
                status=status,
                cv_used=str(cv_path or ""),
                cover_letter_used=str(cover_path),
                result=_record_result(result),
                error_message=result.error_message or "",
            )
        )
        # Lifecycle: track ApplicationCase so search never rediscovers as new.
        case_status = CaseStatus.TO_APPLY.value
        if status == JobStatus.APPLIED.value:
            case_status = CaseStatus.APPLIED.value
        elif status in {
            JobStatus.NEEDS_REVIEW.value,
            JobStatus.CAPTCHA.value,
            JobStatus.FAILED.value,
            JobStatus.APPLYING.value,
        }:
            # Still suppress rediscovery of attempted vacancies.
            case_status = CaseStatus.APPLIED.value
        try:
            self.db.ensure_case_from_job(job, status=case_status)
        except Exception:
            logger.exception("Failed to upsert ApplicationCase for job %s", job.id)
        # Enforce spacing before the next real submission; no delay after the
        # final application, a preview, failure or cancelled attempt.
        # A clicked-but-unconfirmed submit may still have reached the employer.
        if result.submitted or result.submit_clicked:
            self._last_submission_at = time.monotonic()
        return result


def _record_result(result: ApplyResult) -> str:
    if result.submitted:
        return "submitted"
    if result.submit_outcome == SubmitOutcome.UNKNOWN.value:
        return "submit_unknown"
    if result.submit_outcome == SubmitOutcome.REJECTED.value:
        return "submit_rejected"
    return "dry_run" if result.dry_run_stopped else "stopped"
