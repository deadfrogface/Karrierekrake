"""Oberflächentexte EN (Teil 1); zusammengesetzt in desktop/i18n.py."""

TEXTS: dict[str, str] = {
        "app.name": "Karrierekrake",
        "nav.dashboard": "Overview",
        "nav.overview": "Overview",
        "nav.jobs": "Jobs",
        "nav.applications": "Applications",
        "nav.inbox": "Inbox",
        "nav.lifecycle": "Lifecycle",
        "nav.guenther": "Günther",
        "nav.profile": "Profile",
        "nav.search": "Search",
        "nav.settings": "Settings",
        "nav.logs": "Logs",
        "nav.help": "Help",
        "inbox.subtitle": "Associate messages and review drafts — no silent best-match.",
        "inbox.refresh_tooltip": "Refresh inbox",
        "inbox.search_placeholder": "Search messages…",
        "inbox.mirrored_account": "Local copy of your mail",
        "inbox.linked_application": "Linked application",
        "inbox.open_application": "Open application",
        "inbox.no_linked_case": "Not linked to an application yet",
        "inbox.no_selection_title": "No message selected",
        "inbox.no_selection_body": "Select an email on the left to see details and actions.",
        "inbox.chip_review": "? Review association",
        "inbox.chip_linked": "✓ Linked",
        "inbox.chip_unlinked": "Unlinked",
        "inbox.action_prepare_reply": "Prepare reply",
        "inbox.action_review_association": "Review association",
        "inbox.hint_needs_association": "This message could not be associated safely.",
        "inbox.hint_prepare_reply": "Prepare a reply draft — send only after approval.",
        "inbox.hint_interview": "Interview context detected — prep and calendar only after approval.",
        "inbox.more_actions": "More actions",
        "inbox.refresh_failed": "Refresh failed",
        "inbox.empty_title": "No new application messages",
        "inbox.empty_body": "When Karrierekrake mirrors mail, messages appear here for calm association.",
        "jobs.open_search_intent": "Search parameters…",
        "search.settings": "Search settings",
        "jobs.section_result_filters": "RESULT FILTERS (already found jobs)",
        "jobs.more_filters": "More filters",
        "jobs.sort_label": "Sort:",
        "jobs.sort_match_desc": "Match (high → low)",
        "jobs.sort_match_asc": "Match (low → high)",
        "jobs.sort_distance_near": "Distance (near → far)",
        "jobs.sort_distance_far": "Distance (far → near)",
        "jobs.sort_newest": "Newest first",
        "settings.open_diagnose_logs": "Open logs (diagnostics)",
        "settings.nav.general": "General",
        "settings.nav.automation": "Automation",
        "settings.nav.communication": "Communication & scheduling",
        "settings.nav.integrations": "Integrations",
        "settings.nav.privacy": "Data & privacy",
        "settings.nav.advanced": "Advanced",
        "settings.safety_limits": "Safety limits (advanced)",
        "settings.danger_zone": "Danger zone",
        "lifecycle.subtitle": "Application cases, email linking, and follow-up suggestions (never auto-send).",
        "lifecycle.followups": "Suggest follow-ups",
        "lifecycle.link_email": "Link email",
        "lifecycle.draft_reply": "Draft reply",
        "lifecycle.interview_prep": "Interview prep",
        "lifecycle.col.status": "Status",
        "lifecycle.col.company": "Company",
        "lifecycle.col.position": "Role",
        "lifecycle.col.updated": "Updated",
        "lifecycle.col.subject": "Subject",
        "lifecycle.col.sender": "Sender",
        "lifecycle.col.category": "Category",
        "lifecycle.stats": "Cases: {cases} · Ambiguous emails: {ambiguous} · Open tasks: {tasks}",
        "lifecycle.no_tasks": "No open tasks.",
        "lifecycle.followups_done": "{n} follow-up/ghosted suggestions created (no send).",
        "lifecycle.select_email": "Select an email first.",
        "lifecycle.select_case": "Select an application case first.",
        "assoc.title": "Review association",
        "assoc.alert_title": "Association unclear",
        "assoc.alert_body": (
            "This sender is linked to more than one open application. "
            "Pick the matching case — no silent best-match."
        ),
        "assoc.from": "From",
        "assoc.subject": "Subject",
        "assoc.which_application": "Which application does this message belong to?",
        "assoc.none": "Leave unlinked",
        "assoc.no_guess": "Nothing is linked automatically without your choice.",
        "assoc.confirm": "Confirm association",
        "assoc.left_unlinked": "Message stays unlinked — you can review again later.",
        "interview.title": "Prepare interview",
        "interview.status_received": "Interview invitation received",
        "interview.scheduling": "Schedule & invitation",
        "interview.no_excerpt": "No email excerpt available.",
        "interview.calendar_hint": "Calendar proposal only after approval — no silent calendar write.",
        "interview.prep": "Talking points",
        "interview.no_points": "No talking points derived from the match yet.",
        "interview.gaps": "Open gaps",
        "interview.notes_placeholder": "Your notes for the interview…",
        "interview.close": "Close",
        "interview.draft_reply": "Draft reply",
        "status.ready": "Ready",
        "status.running": "Running…",
        "status.apply_starting": "Application run starting…",
        "status.apply_test_starting": "Application test starting (dry-run)…",
        "status.search_starting": "Search starting…",
        "msg.no_job_titles": "No search terms: set desired titles or fill the profile with experience/skills for discovery search.",
        "msg.no_search_location": "No home location and remote search disabled — cannot query sources.",
        "msg.empty_queries": "Search aborted: empty queries (check titles/location). Sources were not marked OK_EMPTY.",
        "btn.suggest_titles": "Suggest titles from CV",
        "msg.titles_suggested": "Job title suggestions were added (manual entries kept).",
        "status.done": "Done",
        "status.error": "Error",
        "status.paused": "Automation paused",
        "status.resumed": "Automation resumed",
        "tray.running": "Still running in the system tray.",
        "tray.unavailable": "System tray unavailable. Closing the window will quit the app.",
        "tray.open": "Open Karrierekrake",
        "tray.search": "Search now",
        "tray.pause": "Pause automation",
        "tray.resume": "Resume automation",
        "tray.exit": "Exit",
        "btn.search_now": "Search now",
        "btn.cancel_search": "Cancel search",
        "btn.clear_jobs": "Clear job data",
        "btn.start_apply": "Start application run",
        "btn.apply_test": "Application test",
        "btn.pause_automation": "Pause automation",
        "btn.resume_automation": "Resume automation",
        "btn.review_queue": "Review queue",
        "btn.save": "Save",
        "btn.cancel": "Cancel",
        "btn.ok": "OK",
        "btn.save_profile": "Save profile",
        "btn.save_search": "Save search intent",
        "btn.save_settings": "Save settings",
        "btn.add": "Add",
        "btn.remove": "Remove",
        "a11y.list_editor": "Entry list",
        "a11y.status_bar": "Application status",
        "a11y.high_contrast": "High contrast",
        "a11y.high_contrast_hint": (
            "Stronger borders and underlined status/errors. "
            "Not a WCAG conformity claim."
        ),
        "btn.edit": "Edit",
        "btn.filter": "Filter",
        "btn.open_job": "Open job",
        "btn.refresh": "Refresh",
        "btn.open_manual": "Open manually",
        "btn.preview_apply": "Application preview",
        "btn.close": "Close",
        "btn.select_cv": "Select CV",
        "btn.import_cv": "Import profile from CV",
        "btn.update_cv": "Update profile from CV",
        "btn.install_browser": "Check browser component",
        "btn.check_browser": "Check browser component",
        "btn.repair_browser": "Repair browser component",
        "dash.found_today": "Found today",
        "dash.this_run": "This run",
        "dash.new": "New",
        "dash.matches": "Matches ≥75%",
        "dash.kpi_matches": "Matching jobs",
        "dash.kpi_matches_hint": "{n} new today",
        "dash.kpi_applications": "Active applications",
        "dash.kpi_applications_hint": "In active processes",
        "dash.kpi_replies": "New replies",
        "dash.kpi_replies_hint": "Need association or review",
        "dash.kpi_review_hint": "Applications ready",
        "dash.kpi_review_hint_captcha": "including {n} CAPTCHA",
        "dash.section_queue": "QUEUE & ACTIONS",
        "dash.section_kpis": "KEY METRICS",
        "dash.section_advanced": "ADVANCED / DIAGNOSTICS",
        "dash.more_actions": "More actions…",
        "dash.greeting": "Good morning.",
        "dash.greeting_sub": "Here is your current status.",
        "dash.search_starting": "Starting search…",
        "dash.search_cancelling": "Stopping search…",
        "dash.search_running_title": "Search running…",
        "dash.search_running_body": "Sources are being checked. You can cancel the search anytime.",
        "btn.search_again": "Search again",
        "jobs.empty_title": "No matching jobs found.",
        "jobs.empty_body": "No role currently meets every filter. Adjust filters or open search parameters.",
        "jobs.empty_adjust_filters": "Adjust filters",
        "jobs.empty_search_intent": "Search parameters…",
        "jobs.empty_widen": "Widen radius",
        "apps.empty_title": "No applications yet",
        "apps.empty_body": "Once you apply, your applications appear here.",
        "apps.empty_cta": "View jobs",
        "btn.review_only": "Needs review only",
        "dash.applied": "Applied",
        "dash.needs_review": "Needs review",
        "dash.captcha": "CAPTCHA",
        "dash.errors": "Errors",
        "dash.mode": "Mode",
        "dash.dry_run": "Dry run",
        "dash.automation": "Automation",
        "dash.on": "on",
        "dash.off": "off",
        "dash.paused": "paused",
        "dash.active": "active",
        "dash.last_search": "Last search",
        "dash.next_run": "Next scheduled run",
        "dash.home_missing": (
            "No home location yet. Add a city or postal code in your profile so jobs "
            "can be filtered by distance."
        ),
        "dash.kpi_open_hint": "Click to open",
        "dash.home_plz_hint": (
            "Location cannot be checked. Please enter a postal code — "
            "without a postal code no place is guessed and the radius filter is skipped."
        ),
        "dash.home_resolved": "Home location resolved: {place}. Distance filter active.",
        "dash.home_checking": "Distance is being determined …",
        "dash.home_index_unavailable": (
            "Location data for {country} is missing. "
            "Search therefore runs without a distance filter."
        ),
        "dash.home_not_found": (
            "“{place}” was not found. Search runs without a distance filter."
        ),
        "dash.home_change_place": "Enter a different place",
        "jobs.distance_skipped": "Radius skipped — please enter a postal code",
        "dash.run_stats": "Run stats",
        "apps.preview_title": "Prepare application",
        "apps.preview_prepare_title": "Prepare application",
        "apps.preview_will_submit": "Final submit would be allowed.",
        "apps.preview_no_submit": "Final submit is blocked.",
        "apps.preview_status_draft": "Draft – will not be sent",
        "apps.preview_status_ready": "Draft reviewed – send only after approval",
        "apps.preview_confirm_draft": "Confirm draft",
        "apps.preview_status_check": "Check needed",
        "apps.preview_claim_blocked": (
            "‚{sentence}‘\n"
            "Confirm class {classes} in the driving-license field or remove the entry from your skills."
        ),
        "apps.preview_findings_intro": (
            "Please check each notice on its own. “Confirm draft” is available "
            "once you have confirmed every notice."
        ),
        "apps.preview_finding_confirm": "Approve anyway",
        "apps.preview_finding_save_failed": (
            "Confirmation could not be saved. This sentence is not approved yet. Please try again."
        ),
        "apps.preview_finding_line": "“{sentence}”\n{reason}",
        "apps.preview_finding_a11y": "Approve anyway: “{sentence}”. {reason}",
        "apps.preview_reason_native_level": (
            "Your profile says {profile}; the letter claims a native language."
        ),
        "apps.preview_reason_native_missing": (
            "Your profile does not list {language} as a native language; the letter claims it is."
        ),
        "apps.preview_reason_native_unnamed": (
            "The letter claims a native language that your profile does not confirm as native."
        ),
        "apps.preview_reason_gender": (
            "The letter describes you with a gendered form. Your profile says nothing about this."
        ),
        "apps.preview_reason_salutation": (
            "The ad names a contact person. Expected: “{expected}”."
        ),
        "apps.preview_reason_salutation_generic": "The salutation does not match the ad.",
        "apps.preview_draft_intro": (
            "New draft with notices. Your current text stays until you confirm every notice "
            "and adopt the new text."
        ),
        "apps.preview_draft_adopt": "Adopt new text",
        "apps.preview_draft_keep": "Keep current text",
        "apps.preview_draft_view": "New draft",
        "apps.preview_draft_rejected": (
            "The new draft was not adopted: it contains a statement your profile does not "
            "support (“{sentence}”). Your current text stays unchanged."
        ),
        "apps.preview_claim_blocked_generic": (
            "The letter states something your profile does not confirm. "
            "Confirm it in your profile."
        ),
        "apps.preview_section_cv": "Resume",
        "apps.preview_section_cover": "Cover letter",
        "apps.preview_section_form": "Form data",
        "apps.preview_section_answers": "Answers / screening",
        "apps.preview_cv_missing": "No resume on file — please add one in your profile.",
        "apps.preview_cv_role_note": "Active document: {role}",
        "apps.preview_cover_missing": "No cover letter yet.",
        "apps.preview_form_empty": "No form data detected.",
        "apps.preview_unknown_fields": "Unknown fields",
        "apps.preview_tech_details": "Technical details",
        "apps.preview_tech_warnings": "Technical notes",
        "apps.preview_tech_url": "URL",
        "apps.preview_tech_ats": "ATS",
        "apps.preview_tech_mode": "Mode",
        "apps.preview_tech_dry_run": "Dry-run",
        "apps.preview_tech_submit_allowed": "submit_allowed",
        "apps.preview_tech_will_submit": "will_submit",
        "apps.preview_tech_gate": "quality_gate",
        "apps.preview_tech_match": "Match",
        "apps.preview_tech_ats_note": "ATS note",
        "apps.preview_tech_document": "Document",
        "apps.preview_hint_no_send": "Nothing will be sent — only the draft is reviewed.",
        "apps.preview_hint_no_auto_send": "Automatic submission is turned off.",
        "apps.preview_hint_manual_finish": "Automation unavailable — please finish manually.",
        "apps.preview_hint_partial_fill": "Fields are prefilled; please review before finishing.",
        "apps.gate_ready": "Ready to prepare",
        "apps.gate_warning": "Please review",
        "apps.gate_blocked": "CV/profile blocked",
        "jobs.min_match": "Min. match",
        "jobs.max_km": "Max. km",
        "jobs.city": "City",
        "jobs.title": "Title",
        "jobs.company": "Company",
        "jobs.source": "Source",
        "jobs.status": "Status",
        "jobs.all": "All",
        "apps.date": "Date",
        "apps.ats": "ATS",
        "apps.match": "Match",
        "apps.cv": "CV",
        "apps.cover": "Cover letter",
        "apps.error": "Error / reason",
        "profile.career": "Career preferences",
        "profile.desired": "Desired roles (search intent)",
        "profile.alternative": "Alternative roles (deprecated — use Desired roles)",
        "profile.excluded": "Exclusions",
        "profile.industries": "Industries",
        "profile.industries_ex": "Exclude industries",
        "profile.subtitle": "Who am I? Qualifications, experience, and application data — not the current search wish.",
        "profile.import_from_cv": "Import from CV",
        "profile.edit": "Edit",
        "profile.add": "Add",
        "profile.expand": "Expand",
        "profile.collapse": "Collapse",
        "profile.replace_cv": "Replace",
        "profile.card_personal": "Personal details",
        "profile.card_career": "Career goal",
        "profile.card_application": "Application details",
        "profile.card_docs": "Documents & links",
        "profile.card_skills": "Skills & software",
        "profile.card_skills_certs": "Skills, software & training",
        "profile.desired_short": "Desired roles",
        "profile.present": "present",
        "profile.empty_section": "No entries yet.",
        "profile.empty_tags": "None listed",
        "profile.more_tags": "+ {n} more",
        "profile.show_more_entry": "+ show 1 more entry",
        "profile.show_more_entries": "+ show {n} more entries",
        "profile.cv_meta": "CV used for applications",
        "profile.no_linkedin": "No LinkedIn link saved",
        "profile.location": "Home & reachability",
        "profile.experience": "Work experience",
        "profile.education": "Education",
        "profile.qualifications": "Qualifications",
        "profile.skills": "Skills",
        "profile.software": "Software",
        "profile.certificates": "Certificates / training",
        "profile.license": "Driving license",
        "profile.languages": "Languages",
        "profile.location_work": "Location & work model",
        "profile.home": "Home address",
        "profile.postal": "Postal code",
        "profile.commute": "Radius (driving distance)",
        "profile.commute_airline": "Radius (driving distance; straight-line prefilter only)",
        "profile.geo_dataset": "Geo dataset",
        "profile.geo_update": "Update geo data",
        "profile.geo_status_ok": "Installed: {version} ({source})",
        "profile.geo_status_bad": "Geo data unavailable: {message}",
        "profile.allow_remote": "Allow fully remote (DE)",
        "profile.allow_hybrid": "Allow hybrid",
        "profile.country": "Country",
        "profile.work_model": "Work model",
        "profile.min_salary": "Minimum salary (EUR gross / year)",
        "profile.pref_companies": "Preferred companies",
        "profile.ex_companies": "Excluded companies",
        "profile.app_data": "Application data",
        "profile.sync_home_address": "Also use this address as the job search location.",
        "profile.custom_search_home": "Custom search location saved. The contact address is no longer copied.",
        "profile.cv": "CV",
        "profile.no_cv": "No CV selected",
        "profile.saved": "Saved.",
        "profile.licence_recovered": "Restored from an older import. Please check and save.",
        "profile.licence_uncertain": "Not recognised with certainty: {classes}. Please enter the exact class.",
        "profile.licence_unknown_kept": (
            "Not recognised with certainty: {entries}. These entries stay saved unchanged."
        ),
        "profile.licence_review": "Review",
        "profile.no_changes": "No changes.",
        "search.subtitle": "What am I looking for now? Explicit search intent — independent of profile evidence.",
        "search.roles_skills": "Target roles, skills & keywords",
        "search.target_roles": "Target roles",
        "search.mandatory_skills": "Mandatory skills",
        "search.excluded_roles": "Excluded roles",
        "search.excluded_skills": "Excluded skills",
        "search.excluded_keywords": "Exclusion keywords",
        "search.required_keywords": "Required keywords",
        "search.conditions": "Location, model & conditions",
        "search.remote_mode": "Remote / hybrid / onsite",
        "search.remote_unset": "Not set",
        "search.radius": "Radius (straight-line, km)",
        "search.countries": "Countries (DE / AT / CH)",
        "search.working_time": "Working time",
        "search.employment_types": "Employment type",
        "search.emp_permanent": "Permanent",
        "search.emp_temporary": "Temporary",
        "search.emp_contract": "Contract / freelance",
        "search.salary_min": "Minimum salary (EUR gross / year)",
        "search.strictness": "Search strictness",
        "search.strictness_label": "Mode",
        "search.strictness_unset": "Not chosen yet",
        "search.strictness_strict": "STRICT — only explicit target roles / mandatory skills",
        "search.strictness_balanced": "BALANCED — intent leads, limited expansion",
        "search.strictness_explore": "EXPLORE — broader discovery (excludes stay hard)",
        "search.strictness_hint": "STRICT is never silently expanded. With target roles but no choice, filtering uses the safe STRICT reading.",
        "search.needs_review": "Please review (migration / conflicts):",
        "search.saved": "Search intent saved.",
        "profile.cv_saved": "CV saved.\nYou can now use “Import profile from CV”.",
        "profile.cv_updated": "Profile updated.",
        "profile.reset": "Reset profile",
        "profile.reset_title": "Reset profile",
        "profile.reset_cv_only": "Clear CV-derived data only",
        "profile.reset_all": "Clear profile + documents",
        "profile.reset_wipe_all_local": "Delete all local Karrierekrake data",
        "profile.reset_choose_scope": (
            "Choose a scope:\n"
            "• CV data only — imported qualifications/fields; manual entries kept.\n"
            "• Profile + documents — applicant data, qualifications, stored CVs. "
            "Search preferences kept.\n"
            "• All local data — config, job database, logs, CVs, and cache."
        ),
        "profile.reset_confirm_cv": (
            "Clear all data imported from CVs and stored CV files?\n"
            "Manually entered entries will be kept.\n"
            "Search preferences are not changed."
        ),
        "profile.reset_confirm_all": (
            "Clear the application profile and stored documents (CVs)?\n"
            "Removes: name, contact, qualifications, answers, CV files.\n"
            "Keeps: search preferences (titles, location, filters), settings, job history.\n"
            "This cannot be undone."
        ),
        "profile.reset_confirm_wipe_all": (
            "Delete ALL local Karrierekrake data?\n"
            "Removes: profile, search preferences, settings, job database, logs, CVs, cache.\n"
            "A short config backup is created when possible.\n"
            "This cannot be undone."
        ),
        "profile.reset_done": "Profile reset.",
        "profile.reset_wipe_done": "All local Karrierekrake data has been deleted.",
        "profile.reset_wipe_failed": (
            "Deletion could not be verified. Success was not confirmed — "
            "check logs and try again."
        ),
        "privacy.tab": "Privacy",
        "privacy.title": "Data & deletion",
        "privacy.intro": (
            "Karrierekrake stores your profile, CV, jobs and applications locally "
            "on this device. There is no Karrierekrake account and no telemetry. "
            "Data only leaves this computer through actions you start — for example "
            "a job search on job portals, an application, or connecting email and "
            "calendar. You can export or delete your data here at any time."
        ),
        "privacy.export": "Export my data…",
        "privacy.export_confirm": (
            "Export includes personal data (never OAuth tokens). Continue?"
        ),
        "privacy.export_confirm_btn": "Export",
        "privacy.connect_confirm_btn": "Connect",
        "privacy.delete_confirm_btn": "Delete",
        "privacy.delete_all_confirm_btn": "Delete everything",
        "privacy.delete_mail_confirm": (
            "Delete the local mail cache? Your mailbox at the provider stays unchanged."
        ),
        "privacy.delete_calendar_confirm": (
            "Delete the local calendar cache? Your calendar at the provider stays unchanged."
        ),
        "privacy.delete_logs_confirm": (
            "Delete all local logs? They are only needed for troubleshooting."
        ),
        "integrations.disconnect_confirm": (
            "Disconnect the selected account? Stored credentials are removed; "
            "you can reconnect later."
        ),
        "integrations.disconnect_confirm_btn": "Disconnect",
        "dialog.confirm": "Confirm",
        "privacy.export_done": "Export saved:",
        "privacy.export_failed": "Export failed or cancelled.",
        "privacy.disconnect_google": "Disconnect Google",
        "integrations.mail.label": "Email",
        "integrations.mail.none": "None",
        "integrations.mail.google": "Google",
        "integrations.mail.microsoft": "Microsoft",
        "integrations.mail.other": "Other provider",
        "integrations.calendar.label": "Calendar",
        "integrations.calendar.google": "Google",
        "integrations.calendar.microsoft": "Microsoft",
        "integrations.calendar.other": "Other provider",
        "integrations.calendar.none_explicit": "No calendar",
        "integrations.calendar.mode_label": "Google Calendar feature",
        "integrations.calendar.mode_a": "Check availability only",
        "integrations.calendar.mode_b": "Check availability and add confirmed events",
        "integrations.calendar.mode_a_rights": (
            "Karrierekrake only asks Google for free/busy times. "
            "Event titles and descriptions are not read. "
            "Data stays on this PC; there is no Karrierekrake server."
        ),
        "integrations.calendar.mode_b_rights": (
            "In addition to free/busy, Karrierekrake may create events in your "
            "own calendar after you approve them. "
            "Invitations are never accepted automatically. "
            "Data stays on this PC; there is no Karrierekrake server."
        ),
        "integrations.calendar.mode_a_confirm": (
            "Connect Google account (availability only)?\n\n"
            "Only free and busy times are queried. Event details stay private. "
            "The connection goes directly to Google."
        ),
        "integrations.calendar.mode_b_confirm": (
            "Connect Google account (availability + write events)?\n\n"
            "Karrierekrake may read free/busy and, after your approval, "
            "create events in your own calendar. "
            "Connection goes directly to Google — no Karrierekrake server."
        ),
        "integrations.no_fallback_hint": (
            "Gmail and Google Calendar can be connected independently. "
            "If the connection fails, reconnect the affected Google account."
        ),
        "integrations.status.unknown": "Status: unknown",
        "integrations.connect_caldav": 'Connect CalDAV calendar',
        "integrations.connect_imap": 'Connect IMAP mailbox',
        "integrations.credentials_hint": 'Credentials are saved in the operating system credential store. Use an app password if required by your provider.',
        "integrations.server": 'Server',
        "integrations.username": 'Username',
        "integrations.password": 'Password / app password',
        "integrations.select_calendar": 'Select calendar',
        "integrations.status.checking": "Checking connection…",
        "integrations.status.none": "Status: not selected",
        "integrations.status.connected": "Status: connected",
        "integrations.status.not_connected": "Status: not connected (API probe missing or failed)",
        "integrations.status.probe_required": "Status: token present — API probe pending",
        "integrations.connect_microsoft_mail": "Connect Microsoft mail",
        "integrations.connect_microsoft_calendar": "Connect Microsoft calendar",
        "integrations.disconnect_selected": "Disconnect selected",
        "integrations.wrong_mail_provider": "Select the matching email provider first.",
        "integrations.wrong_calendar_provider": "Select the matching calendar provider first.",
        "integrations.microsoft_client_missing": (
            "Microsoft client ID is missing. Set microsoft_client_id in settings "
            "or env KARRIEREKRAKE_MS_CLIENT_ID "
            "(Azure app registration, public client / PKCE)."
        ),
        "integrations.microsoft_browser_opened": "System browser opened — finish sign-in there.",
        "integrations.probe_failed": "Sign-in stored a token but the API probe failed. Not marked connected.",
        "privacy.connect_gmail": "Connect Gmail (read-only)",
        "privacy.connect_gmail_confirm": (
            "Karrierekrake requests only gmail.readonly to associate application "
            "emails. No send/modify. The system browser will open."
        ),
        "privacy.connect_calendar": "Connect Google Calendar",
        "privacy.connect_calendar_confirm": (
            "Connect Google Calendar? Permissions depend on the selected mode "
            "(availability only, or availability + write events)."
        ),
        "privacy.connect_ok": "Google account connected.",
        "privacy.connect_failed": (
            "Google connection failed. Check the client file and network, then retry — "
            "or cancel and skip."
        ),
        "privacy.connect_cancelled": (
            "Sign-in cancelled. Nothing was connected — you can try again anytime."
        ),
        "privacy.connect_missing_client": (
            "Google client file missing. Place the Desktop OAuth file at "
            "private/gmail_credentials.json (Google Cloud Console → Desktop client), "
            "then connect again."
        ),
        "privacy.connect_libs_missing": "Google libraries are missing in this install.",
        "privacy.connect_production_not_ready": (
            "Google OAuth is not production-ready yet (privacy/homepage URL or verification). "
            "Complete the OAuth consent screen in Google Cloud Console."
        ),
        "privacy.connect_client_config": (
            "Invalid Google client configuration (redirect/port). "
            "Check the Desktop OAuth client and GMAIL_OAUTH_PORT."
        ),
        "privacy.connect_keyring": (
            "Tokens could not be stored securely (OS keyring). "
            "Allow access to the keyring and connect again."
        ),
        "privacy.connect_revoked": (
            "The saved Google sign-in was revoked or expired. Please connect again."
        ),
        "privacy.connect_probe_failed": (
            "Sign-in possible, but the Google API did not respond. "
            "Check the network and try again."
        ),
        "privacy.connect_partial": (
            "Partial consent: not all requested permissions were granted. "
            "Related features stay disabled."
        ),
        "privacy.connect_ms_cancelled": (
            "Microsoft sign-in cancelled. Nothing was connected."
        ),
        "privacy.connect_ms_failed": "Microsoft connection failed ({detail}).",
        "wizard.step_integrations_title": "3 · Mail & calendar (optional)",
        "wizard.step_integrations_body": (
            "Optional: connect mailbox and calendar. You can skip and finish later "
            "under Settings → Integrations."
        ),
        "wizard.integrations_skip": "Continue without connecting",
        "wizard.integrations_google": "Google",
        "wizard.integrations_gmail": "Gmail (read-only)",
        "wizard.integrations_gcal": "Google Calendar",
        "wizard.integrations_both": "Gmail and Calendar",
        "wizard.integrations_microsoft_mail": "Microsoft Mail",
        "wizard.integrations_microsoft_cal": "Microsoft Calendar",
        "wizard.integrations_connect": "Connect selected…",
        "wizard.integrations_status_idle": "Not connected yet — skipping is fine.",
        "wizard.integrations_status_ok": "Connected.",
        "wizard.integrations_status_failed": (
            "Connection not established (no successful login stored)."
        ),
        "wizard.reopen": "Open setup wizard again",
        "settings.source_company_sites_hint": (
            "Company sites: web discovery of career and job pages plus public "
            "Greenhouse/Lever boards. Only extracted job postings; "
            "not every website can be read automatically."
        ),
}
