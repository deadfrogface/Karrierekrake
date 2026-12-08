"""Oberflächentexte EN (Teil 2); zusammengesetzt in desktop/i18n.py."""

TEXTS: dict[str, str] = {
        "settings.source_linkedin_hint": (
            "LinkedIn: limited guest search. Timeouts are shown — no access bypass."
        ),
        "privacy.delete_mail": "Delete mail cache",
        "privacy.delete_calendar": "Delete calendar cache",
        "privacy.delete_logs": "Delete logs",
        "privacy.delete_all": "Delete ALL local data",
        "privacy.action_ok": "Done and verified.",
        "privacy.action_failed": "Action failed or was not verified.",
        "cv_import.title": "Import profile from CV",
        "cv_import.intro": "Review detected data. Recommended: replace profile from CV.",
        "cv_import.mode": "Import mode",
        "cv_import.mode_replace": "Replace profile from CV (recommended)",
        "cv_import.mode_merge": "Merge with existing profile",
        "cv_import.mode_hint": "Replace removes old CV data before applying. Merge adds without duplicates.",
        "cv_import.detected": "Detected profile",
        "cv_import.personal": "Personal data",
        "cv_import.will_replace": "Will replace / update",
        "cv_import.will_keep": "Will keep",
        "cv_import.old_cv_quals": "Previous CV qualifications",
        "cv_import.keep_manual_quals": "Manually entered qualifications",
        "cv_import.conflicts": "Conflicts (manual vs CV)",
        "cv_import.use_cv": "Use CV value",
        "cv_import.keep_current": "Keep current value",
        "cv_import.current": "Current",
        "cv_import.apply": "Apply",
        "cv_import.file": "File",
        "cv_import.none": "nothing detected",
        "cv_import.not_detected": "Not found in document",
        "cv_import.confidence": "Detection status",
        "cv_import.review_items": "Needs review (unclear / reclassified)",
        "cv_import.read_error": "Could not read:",
        "cv_import.parsing": "Reading the CV … The window stays responsive.",
        "cv_import.ready": "CV read. Review it, then apply.",
        "cv_import.retry": "Try again",
        "cv_import.oom": (
            "Out of memory. Your entries are unchanged. "
            "There is no automatic restart — try again manually."
        ),
        "cv_import.timeout": (
            "Reading timed out. Your entries are unchanged. Try again manually."
        ),
        "cv_import.cancelled": "Reading cancelled. Nothing was applied.",
        "cv_import.cancel_btn": "Cancel",
        "cv_import.close": "Close",
        "cv_import.progress": "Reading the CV…",
        "cv_import.read_again": "Read again",
        "cv_import.choose_other": "Choose another file",
        "cv_import.empty_title": "Nothing detected",
        "cv_import.empty_body": (
            "No profile data was detected in this file. Nothing was applied. "
            "Choose another file or close the dialog."
        ),
        "cv_import.error_memory_exceeded": (
            "For this file, the AI model needs more memory than Karrierekrake may use for it. "
            "Nothing was applied. Choose a smaller model or enter your profile yourself."
        ),
        "cv_import.error_memory_exceeded_no_smaller": (
            "For this file, the AI model needs more memory than Karrierekrake may use for it. "
            "Nothing was applied. Enter your profile yourself."
        ),
        "cv_import.error_memory_busy": (
            "Other programs are using a lot of memory right now. Nothing was applied. "
            "Close some programs, then try again."
        ),
        "cv_import.choose_smaller_model": "Choose a smaller model",
        "cv_import.enter_profile_manually": "Enter profile yourself",
        "cv_import.error_oom": (
            "Not enough memory to read this file. Nothing was applied. "
            "Karrierekrake will not restart this on its own."
        ),
        "cv_import.error_timeout": (
            "Reading took too long and was stopped. Nothing was applied. "
            "It will not be tried again automatically."
        ),
        "cv_import.error_generic": (
            "The file could not be read. The path and your entries stay as they are."
        ),
        "cv_import.error_model_missing": (
            "The local CV model is missing from this installation. "
            "Please reinstall Karrierekrake. Nothing was applied."
        ),
        "cv_import.error_llama_missing": (
            "Local CV analysis is missing from this installation. "
            "Please reinstall Karrierekrake. Nothing was applied."
        ),
        "cv_import.error_llm_unavailable": (
            "Local CV analysis is temporarily unavailable. "
            "Please try again or restart Karrierekrake."
        ),
        "cv_import.error_docpick_missing": (
            "CV analysis is missing from this installation. "
            "Please reinstall Karrierekrake."
        ),
        "cv_import.error_empty_file": (
            "The file is empty or has no readable text. Please choose another file."
        ),
        "cv_import.error_unreadable": (
            "The file could not be read as PDF or Word document. Please choose another file."
        ),
        "cv_import.error_extract_failed": (
            "The CV could not be read reliably. Please complete fields manually. "
            "Nothing was applied."
        ),
        "cv_import.error_unreliable": (
            "Without name and contact the result is not reliable. "
            "Please fill the profile manually. Nothing was applied."
        ),
        "cv_import.error_incomplete": (
            "Languages, skills, software or certificates were not fully recognized. "
            "Nothing was applied. Please retry or enter the missing details manually."
        ),
        "cv_import.empty": (
            "Nothing was found in the document. Enter the profile manually "
            "or read the file again."
        ),
        "cv_import.manual_profile": "Enter profile manually",
        "cv_import.pipeline": "CV import",
        "cv_import.pipeline_det": "Analysed on this device – the CV was not sent to the internet.",
        "cv_import.manual_hint": (
            "Please complete fields manually. There is no automatic substitute import."
        ),
        "cv_import.needs_review": "Please review the results and fill missing fields manually.",
        "cv_import.extracting": "Reading CV…",
        "cv_import.extracting_hint": "The UI stays responsive. Reading can take 1–2 minutes. Cancel closes the dialog; abort takes effect between stages.",
        "cv_import.extract_done": "Reading finished — review and apply.",
        "cv_import.progress_preflight": "Checking local analysis…",
        "cv_import.progress_pdf": "Reading PDF…",
        "cv_import.progress_model": "Analyzing CV…",
        "btn.reset_profile": "Reset profile",
        "settings.general": "General",
        "settings.appearance": "Appearance",
        "settings.search": "Search",
        "settings.applications": "Applications",
        "settings.lifecycle": "After applying",
        "settings.preferred_contact": "Preferred contact",
        "settings.phone_available": "Offer phone availability",
        "settings.telephone_availability": "Phone windows",
        "settings.working_hours": "Working hours (calendar)",
        "settings.follow_up_days": "Follow up after (days)",
        "settings.ghosted_days": "Ghosted hint after (days)",
        "settings.followup_enabled": "Follow-up / ghosting hints enabled",
        "settings.followup_reminders_enabled": "Persistent follow-up reminders (no auto-send)",
        "settings.email_draft_only": "Employer email draft-only (default)",
        "settings.allow_employer_email_send": "Allow real send (still requires per-mail approval)",
        "settings.guenther": "Günther die Krake",
        "settings.guenther_enabled": "Günther (always on, local only)",
        "settings.guenther_model": "Writing help",
        "settings.guenther_model.sole": "Local writing help (bundled)",
        "settings.guenther_model.phi_only": "Local writing help (bundled)",
        "settings.guenther_model.auto": "Automatic (local writing help)",
        "settings.guenther_model.primary": "Recommended — local writing help",
        "settings.guenther_model.light": "Removed — no second model",
        "settings.guenther_model.legacy4b": "Removed — no second model",
        "settings.guenther_model.standard": "Removed — no second model",
        "settings.guenther_model.alt": "Recommended — local writing help",
        "settings.guenther_hint": (
            "Günther is always on and uses the bundled local writing help "
            "(cover letters, emails, motivation texts). "
            "If writing help is missing: feature unavailable "
            "(no silent substitute). Günther suggests — Karrierekrake decides."
        ),
        "settings.guenther_writer_status_on": "Writing help: active (local, bundled)",
        "settings.guenther_writer_status_off": "Writing help: active (local, bundled)",
        "settings.guenther_writer_unavailable": (
            "Writing help: missing from this installation — please reinstall."
        ),
        "settings.cv_import_path_title": "CV import",
        "settings.cv_import_path_body": (
            "CVs are analyzed locally and offline. "
            "Model and runtime ship with the installation."
        ),
        "settings.cv_import_status_ready": "CV import: ready (local, offline)",
        "settings.cv_import_status_unavailable": (
            "CV import: local analysis unavailable — please reinstall Karrierekrake."
        ),
        "settings.local_llm_cv_parsing": "Local CV analysis (diagnostic switch)",
        "settings.local_llm_cv_kill": (
            "Local CV analysis is removed on this hardware; "
            "manual profile import remains available."
        ),
        "settings.local_llm_cv_escalation": (
            "First escalation: measure a smaller local analysis under the same "
            "quality, RAM, and runtime gates. No automatic substitute and "
            "no second model in this step."
        ),
        "settings.local_llm_cv_disabled_hint": (
            "CV import uses the bundled local analysis. "
            "This switch only controls a separate diagnostic/benchmark path "
            "and is disabled here."
        ),
        "settings.local_llm_cv_unavailable": (
            "Diagnostic switch only via env "
            "KARRIEREKRAKE_LOCAL_LLM_CV_PARSING — not via the UI."
        ),
        "guenther.validator.unsupported_credential": (
            "A claimed qualification is not supported by the profile."
        ),
        "guenther.validator.writing_blocked_hard_requirement": (
            "Writing blocked: a required formal credential is missing from the profile."
        ),
        "guenther.validator.repair_exhausted": (
            "After bounded repair attempts the suggestion remains uncertain."
        ),
        "guenther.validator.empty_talking_points": (
            "Interview prep has no usable talking points despite available evidence."
        ),
        "settings.automation": "Automation",
        "settings.browser": "Browser",
        "settings.language": "Language",
        "settings.theme": "Theme",
        "settings.theme.system": "System",
        "settings.theme.light": "Light",
        "settings.theme.dark": "Dark",
        "settings.start_windows": "Start with Windows",
        "settings.minimize_tray": "Keep running in the background (system tray) when closing",
        "shutdown.busy_title": "Karrierekrake is currently running an operation.",
        "shutdown.busy_body": "Closing will abort this operation.",
        "shutdown.cancel": "Cancel",
        "shutdown.quit_anyway": "Quit Karrierekrake",
        "settings.mode": "Application mode",
        "settings.mode.search": "Search only – never apply",
        "settings.mode.review": "Review before submit",
        "settings.mode.auto": "Fully automatic (safe applications)",
        "settings.dry_run": "Dry run (never finally submit)",
        "settings.sources": "Job sources",
        "settings.company_sites": "Company sites",
        "settings.published_days": "Publication age (days)",
        "settings.min_match_dash": "Min. match (display)",
        "settings.search_mode": "Search mode",
        "settings.search_mode.discovery": "Profile discovery (titles optional)",
        "settings.search_mode.explicit": "Explicit desired titles",
        "settings.jobs_per_search": "Jobs per search (per source)",
        "settings.jobs_per_search.max": "Max",
        "settings.max_distance": "Max. drive distance (km)",
        "settings.auto_apply": "Auto-apply",
        "settings.min_match_apply": "Min. match auto-apply",
        "settings.max_per_run": "Max. applications / run",
        "settings.max_per_day": "Max. applications / day",
        "settings.max_fail": "Max. failures / run",
        "settings.delay": "Delay between applications (s)",
        "settings.auto_cover": "Automatic cover letters",
        "settings.auto_submit": "Submit automatically",
        "settings.run_auto": "Run automatically",
        "settings.schedule": "Schedule",
        "settings.interval": "Interval (hours)",
        "settings.times": "Times",
        "settings.paused": "Automation paused",
        "settings.schedule.on_login": "On Windows login",
        "settings.schedule.every": "Every X hours",
        "settings.schedule.once": "Once daily",
        "settings.schedule.twice": "Twice daily",
        "settings.schedule.custom": "Custom times",
        "settings.saved": "Saved.",
        "settings.lang_restart": "The language will be fully applied after a restart.",
        "settings.no_source_status": "No source status yet.",
        "settings.source_active": "Active",
        "settings.source_ok_results": "OK with results",
        "settings.source_ok_empty": "OK but empty",
        "settings.source_timeout": "Timeout",
        "settings.source_blocked": "Blocked",
        "settings.source_parser": "Parser error",
        "settings.source_network": "Network error",
        "settings.source_rate": "Rate limited",
        "settings.source_placeholder": "Unavailable (no fetch)",
        "settings.source_cancelled": "Cancelled",
        "settings.source_error": "Error",
        "settings.source_login": "Login required",
        "settings.source_unavailable": "Unavailable",
        "settings.browser_ok": "Browser component: ready",
        "settings.browser_missing": (
            "Browser component: not installed yet (only needed to fill in application "
            "forms automatically — job search works without it)."
        ),
        "settings.browser_missing_body": (
            "The browser component is not installed yet. You only need it if Karrierekrake "
            "should fill in application forms for you — job search and the overview work "
            "without it.\n\n"
            "Installing is a one-time download (works offline afterwards) to:\n{path}"
        ),
        "settings.browser_install_now": "Install now",
        "settings.browser_later": "Later",
        "settings.browser_installing": "Check/repair in progress…",
        "settings.browser_checking": "Checking browser component…",
        "settings.browser_repairing": "Repairing browser component…",
        "logs.refresh": "Refresh",
        "logs.empty": "No logs yet.",
        "msg.pipeline_running": "A job is already running.",
        "msg.automation_paused": "Automation is paused. Resume to start a search.",
        "msg.run_done": "Run finished",
        "msg.run_cancelled": "Run cancelled",
        "msg.run_cancelled_body": "The search was cancelled.",
        "status.cancelled": "Cancelled",
        "msg.clear_jobs_title": "Clear job data",
        "msg.clear_jobs_body": "All stored jobs, source status and search runs will be deleted. Your applicant profile is kept.",
        "msg.clear_jobs_done": "Job data cleared.",
        "msg.error": "Error",
        "msg.error_body": "A step failed. Details are in the logs.\n\n{err}",
        "msg.new": "New",
        "msg.matches": "Matches",
        "msg.applied": "Applied",
        "msg.review": "Review",
        "full_time": "Full-time",
        "part_time": "Part-time",
        "remote": "Remote",
        "hybrid": "Hybrid",
        "onsite": "On-site",
        "wizard.welcome_title": "Welcome to Karrierekrake",
        "wizard.welcome_body": (
            "This app searches jobs in Germany, scores matches and can "
            "optionally prepare applications.\n\n"
            "Defaults: Search only, Dry run on, Automation off."
        ),
        "wizard.personal": "Personal details",
        "wizard.first_name": "First name",
        "wizard.last_name": "Last name",
        "wizard.email": "Email",
        "wizard.phone": "Phone",
        "wizard.location": "Location",
        "wizard.address": "Home address",
        "wizard.distance": "Max. commute",
        "wizard.jobs": "Desired jobs",
        "wizard.jobs_hint": "Enter desired job titles:",
        "wizard.skills": "Skills & experience",
        "wizard.cv": "CV",
        "wizard.cv_none": "No CV selected yet (optional)",
        "wizard.mode": "Mode",
        "wizard.finish": "Done",
        "wizard.finish_body": (
            "Setup complete.\n"
            "You can change everything later under Profile and Settings."
        ),
        "field.first_name": "First name",
        "field.last_name": "Last name",
        "field.street": "Street",
        "field.postal": "Postal code",
        "field.city": "City",
        "field.country": "Country",
        "field.email": "Email",
        "field.phone": "Phone",
        "field.dob": "Date of birth",
        "field.license_form": "Driving license (form)",
        "field.work_auth": "Work authorization",
        "field.notice": "Notice period",
        "field.start": "Earliest start",
        "field.salary": "Salary expectation",
        "field.current_job": "Current role",
        "field.edu_short": "Education (short)",
        "field.lang_short": "Languages (short)",
        "field.travel": "Willingness to travel",
        "field.relocate": "Willingness to relocate",
        "field.remote_pref": "Remote preference",
        "lang.de": "Deutsch",
        "lang.en": "English",
        "placeholder.add_entry": "Add entry…",
        "placeholder.job_title": "Desired role…",
        "placeholder.alt_title": "Alternative role…",
        "placeholder.exclude": "Exclusion…",
        "placeholder.industry": "Industry…",
        "placeholder.skill": "Skill…",
        "placeholder.software": "Software…",
        "placeholder.license": "e.g. Class B",
        "col.match": "Match %",
        "col.title": "Title",
        "col.company": "Company",
        "col.city": "City",
        "col.distance": "Drive distance",
        "jobs.commute_drive": "approx. {km} km driving distance",
        "jobs.commute_airline": "approx. {km} km straight-line",
        "jobs.commute_road": "approx. {km} km driving distance",
        "jobs.commute_duration": "approx. {min} min",
        "jobs.commute_unknown": "Location not verifiable",
        "jobs.commute_road_unknown": "Driving distance not determinable ({reason})",
        "jobs.commute_road_unknown_generic": "place or route unclear",
        "jobs.commute_remote": "distance does not matter",
        "col.remote": "Remote",
        "col.explanation": "Why",
        "col.model": "Model",
        "col.salary": "Salary",
        "col.source": "Source",
        "col.date": "Date",
        "col.status": "Status",

        "btn.find_jobs": "Find jobs",
        "btn.prepare_application": "Prepare application",
        "dash.page_title": "Overview",
        "dash.page_subtitle": "Here is your current status.",
        "dash.next_search_title": "Next: find jobs",
        "dash.next_search_body": "Start a search on Bundesagentur and Indeed. Dry-run stays on until you change it in Settings.",
        "dash.next_review_title": "Next: review the queue",
        "dash.next_review_body": "Some entries need your attention (CAPTCHA, unclear fields, or review mode).",
        "dash.next_profile_title": "Next: complete your profile",
        "dash.next_profile_body": "Add at least one desired job title so search can find matching roles.",
        "dash.next_profile_cta": "Go to profile",
        "dash.next_inbox_title.one": "1 message needs association",
        "dash.next_inbox_title.other": "{n} messages need association",
        "dash.next_inbox_body": "Your inbox has employer replies that could not be matched uniquely.",
        "dash.next_inbox_cta": "Review now",
        "jobs.page_title": "Jobs",
        "jobs.page_subtitle": "Scan matches, inspect details, prepare an application.",
        "jobs.empty": "No jobs yet. Start a search with “Find jobs”.",
        "jobs.detail_empty_title": "No job selected",
        "jobs.detail_empty_body": "Select a row to see details.",
        "jobs.no_description": "No description stored.",
        "jobs.match_reasons": "Match reasons",
        "jobs.reject_reasons": "Open issues",
        "jobs.count": "{n} results",
        "jobs.select_first": "Please select a job first.",
        "jobs.no_url": "No URL available.",
        "apps.page_title": "Applications",
        "apps.page_subtitle": "Human-readable statuses — stored enum values are unchanged.",
        "apps.search_placeholder": "Search company or role…",
        "apps.sort_label": "Sort:",
        "apps.sort_updated": "Recency",
        "apps.sort_company": "Company",
        "apps.sort_status": "Status",
        "apps.col_company_role": "Company & role",
        "apps.col_next": "Next step",
        "apps.back": "← Back to list",
        "apps.alert_needs_help": "{n} application(s) need your help",
        "apps.alert_cta": "Review now",
        "apps.empty": "No applications yet.",
        "apps.cover_yes": "yes",
        "logs.page_title": "Logs",
        "logs.page_subtitle": "Plain-language events; technical details below.",
        "logs.technical": "Technical details",
        "logs.read_error": "Could not read log",
        "logs.event.captcha": "CAPTCHA detected — manual review needed",
        "logs.event.review": "Entry waiting for your review",
        "logs.event.dry_run": "Dry-run: no final submit",
        "logs.event.search_start": "Search started",
        "logs.event.search_done": "Search finished",
        "logs.event.error": "An error occurred",
        "logs.event.apply": "Application step",
        "logs.event.dedup": "Duplicate filtered out",
        "wizard.window_title": "First-run setup",
        "wizard.step_cv_title": "1 · CV",
        "wizard.step_cv_body": "Optional: upload your CV. You can refine the profile later anytime.",
        "wizard.step_cv_skip": "Continue without a CV — add details later under Profile.",
        "wizard.step_prefs_title": "2 · Search preferences",
        "wizard.step_prefs_body": "Set desired roles and location. Fully remote jobs in Germany can be allowed.",
        "wizard.step_ready_title": "4 · How should Karrierekrake work?",
        "wizard.step_ready_body": (
            "Choose your first-run mode. You can change this anytime in Settings. "
            "Dry-run stays on — nothing is sent silently."
        ),
        "wizard.mode_search_title": "Find jobs only",
        "wizard.mode_search_body": (
            "Karrierekrake searches for matching roles and shows them on the overview."
        ),
        "wizard.mode_review_title": "Prepare applications",
        "wizard.mode_review_body": (
            "Forms and cover letters are prepared. You review before anything is submitted."
        ),
        "wizard.cta_find_jobs": "Find jobs",
        "settings.advanced": "Advanced",
        "status_label.new": "New",
        "status_label.matched": "Matched",
        "status_label.queued": "Queued",
        "status_label.applying": "Applying",
        "status_label.applied": "Applied",
        "status_label.failed": "Failed",
        "status_label.needs_review": "Needs review",
        "status_label.captcha": "CAPTCHA",
        "status_label.closed": "Closed",
        "status_label.skipped": "Skipped",
        "status_label.unsupported_ats": "Unsupported ATS",
        "status_label.duplicate": "Duplicate",
        "status_label.ignored": "Ignored",
        "about.title": "About Karrierekrake",
        "about.open": "About Karrierekrake…",
        "about.tech": "{display} — {exe}",
        "about.data_dir": "Your data is stored locally in:\n{path}",
        "about.open_data_dir": "Open data folder",
        "cloud_ai.title": "AI provider",
        "cloud_ai.open": "Choose AI provider …",
        "cloud_ai.intro": (
            "By default the local AI on this computer reads CVs and writes letters – offline and free. "
            "Optionally you can use a cloud model with your own API key: often faster and better on slower "
            "computers. The provider bills you directly, and the chosen data is sent to it. The check for "
            "invented facts always runs here on this computer."
        ),
        "cloud_ai.provider": "Provider",
        "cloud_ai.provider_local": "Local only (recommended)",
        "cloud_ai.key": "API key",
        "cloud_ai.key_placeholder": "Paste your key – it is stored in the system's credential store",
        "cloud_ai.key_saved": "A key is stored. Leave the field empty to keep it.",
        "cloud_ai.key_missing": "No key stored yet.",
        "cloud_ai.key_delete": "Delete key",
        "cloud_ai.key_page": 'Create a key: <a href="{url}">{url}</a>',
        "cloud_ai.key_invalid": "The key is empty or contains spaces.",
        "cloud_ai.key_store_failed": "The key could not be stored in the system's credential store.",
        "cloud_ai.test": "Test connection",
        "cloud_ai.testing": "Connecting to the provider …",
        "cloud_ai.test_ok": "Connected. {count} models available – please choose one.",
        "cloud_ai.test_failed": "The connection failed.",
        "cloud_ai.model": "Model",
        "cloud_ai.tasks": "Use for",
        "cloud_ai.task_import": "Reading CVs",
        "cloud_ai.task_cover": "Writing cover letters",
        "cloud_ai.consent": (
            "For the ticked tasks, data is sent to {provider}: the text of your CV when reading it, your "
            "confirmed profile details and the job ad when writing a cover letter. The privacy and usage terms "
            "of {provider} apply."
        ),
        "cloud_ai.consent_box": "I agree.",
        "cloud_ai.summary_local": "AI: local on this computer.",
        "cloud_ai.summary_cloud": "AI: {provider} ({model}) for {tasks}.",
        "about.license": (
            "© 2026 Karrierekrake. Proprietary software – all rights reserved. "
            "Bundled third-party components: see THIRD_PARTY_NOTICES.txt in the program folder."
        ),
        "about.help_hint": (
            "How it works: complete your profile → find jobs → review matches. "
            "Having trouble? Settings → Advanced → Open logs."
        ),
                "col.fit": 'Fit',
        "jobs.fit_detail": 'Why this job',
        "fit.sehr_passend": 'Strong fit',
        "fit.passend": 'Good fit',
        "fit.teilweise_passend": 'Partial fit',
        "fit.nicht_passend": 'Not a fit',
        "fit.unbekannt": 'Fit unknown',
        "fit.empty": 'Select a job for an explainable fit',
        "fit.no_bullets": 'No structured fit reasons stored.',
        "fit.sort_hint": 'Sort hint (internal): {n}',
        "timeline.empty": 'Timeline — select a case',
        "timeline.no_events": 'No lifecycle events yet.',
        "timeline.correction": 'auditable correction',
        "timeline.stage.created": 'Created',
        "timeline.stage.sent": 'Sent',
        "timeline.stage.received": 'Received',
        "timeline.stage.review": 'Review',
        "timeline.stage.interview": 'Interview',
        "timeline.stage.scheduled": 'Scheduled',
        "timeline.stage.completed": 'Completed',
        "timeline.stage.offer": 'Offer',
        "timeline.stage.rejected": 'Rejected',
        "timeline.stage.manual_override": 'Manual correction',
        "timeline.stage.document": 'Documents requested',
        "timeline.stage.assessment": 'Assessment',
        "timeline.stage.rescheduled": 'Interview rescheduled',
        "timeline.stage.cancelled": 'Interview cancelled',
        "timeline.stage.followup": 'Follow-up sent',
        "timeline.stage.withdrawn": 'Withdrawn',
        "timeline.stage.ghosted": 'Ghosted',
        "timeline.stage.archived": 'Archived',
        "timeline.stage.other": 'Event',
        "case_status.to_apply": 'To apply',
        "case_status.applied": 'Applied',
        "case_status.confirmation": 'Confirmation',
        "case_status.assessment": 'Assessment',
        "case_status.interview": 'Interview',
        "case_status.offer": 'Offer',
        "case_status.rejected": 'Rejected',
        "case_status.withdrawn": 'Withdrawn',
        "case_status.ghosted": 'Ghosted',
        "case_status.closed": 'Closed',
        "case_status.unknown": 'Unknown status',
        "approval.approve": 'Approve',
        "approval.cancel": 'Cancel',
        "approval.needs_explicit": 'External action — explicit approval required (no auto-approve).',
        "approval.already_approved": 'Already approved.',
        "approval.blocked": 'Blocked: {reason}',
        "approval.calendar_title": 'Approve calendar proposal',
        "approval.calendar_body": 'Review the proposed slot. Calendar write only after approval.',
        "approval.calendar_ack": 'Proposal approved (still no calendar write without write gate).',
        "approval.reply_title": 'Approve reply draft',
        "approval.mail_title": 'Link ambiguous email',
        "approval.mail_done": 'Email linked.',
        "approval.draft_ready": 'Draft ready (no send without send approval).',
        "lifecycle.calendar_proposal": 'Calendar proposal',
        "lifecycle.ambiguous": 'Ambiguous emails (linking requires approval)',
        "guenther.bar_hint": 'Günther — contextual help (not a free chatbot).',
        "guenther.bar_disabled": 'Günther actions limited or disabled.',
        "guenther.action.improve_cover": 'Improve cover letter',
        "guenther.action.draft_reply": 'Create reply',
        "guenther.action.explain_job": 'Explain job',
        "guenther.action.prep_interview": 'Prepare interview',
        "guenther.hint.improve_cover": 'Local cover-letter help — requires Günther enabled.',
        "guenther.hint.draft_reply": 'Deterministic reply draft; send only after approval.',
        "guenther.hint.explain_job": 'Explains fit from SearchIntent and match reasons.',
        "guenther.hint.prep_interview": 'Interview prep from case and job context.',
        "brand.tagline": "FIND. APPLY. KEEP THE OVERVIEW.",
        "cover.job_incomplete": "The job ad has no description.",
        "cover.no_evidence": "The cover letter only uses what is in your profile, and nothing in it matches this ad. Add your tasks and skills under Profile (for example programs or duties from your positions) or pick an ad closer to your experience.",
        "cover.demo_excluded": "Demo listings are excluded from applications and cover letters.",
        "cover.action.hide_demo": "Hide examples",
        "cover.company_missing": "The company name is missing from the job ad.",
        "cover.profile_changed_evidence_lost": "The profile changed since the preview. The letter no longer has two different evidenced references.",
        "cover.preview_required": "Approval needs the preview. Open the draft again.",
        "cover.saved": "Cover letter saved.",
        "cover.preview_stale": "The preview is out of date. Please close it and open it again.",
}
