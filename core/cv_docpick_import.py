"""Local Docpick + Qwen3.5-4B CV extraction (productive path).

Uses:
- ``core.cv_extract`` (pypdf / python-docx) for PDF/DOCX→text in packaged builds
- Optional Docling when ``KARRIEREKRAKE_CV_USE_DOCLING=1`` (eval harnesses only)
- Docpick schema prompt + JSON parse (Apache-2.0)
- Local Qwen3.5-4B-Q4_K_M via existing OpenAI-compatible server **or** in-process
  llama-cpp (same model — end users must not start a developer server by hand)

No DET. No silent fallback to the legacy rule parser.
On failure: raises ``CvImportError`` so the UI can show an error / manual path.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

from core.cv_docpick_models import (  # noqa: F401  (ausgelagert, Namen bleiben hier erreichbar)
    AddressModel,
    CV_IMPORT_BUDGET_COLD_S,
    CV_IMPORT_BUDGET_WARM_S,
    CV_IMPORT_CHILD_MIN_AFTER_LOAD_BYTES,
    CV_IMPORT_FRESH_APP_PRIVATE_BYTES,
    CV_IMPORT_PEAK_RSS_BYTES_MAX,
    CV_IMPORT_PEAK_RSS_GB_MAX,
    CV_IMPORT_PEAK_RSS_MB_MAX,
    CV_IMPORT_PROMPT_SAFETY,
    CV_IMPORT_PROMPT_TPS_PER_THREAD,
    CV_IMPORT_R_GEN_TPS,
    CV_IMPORT_TIMEOUT_BUFFER_S,
    CV_IMPORT_TIMEOUT_FLOOR_S,
    CV_IMPORT_T_LOAD_S,
    CvImportError,
    DEFAULT_LLM_BASE,
    EducationEntry,
    EmploymentEntry,
    JOB_LIMIT_CRASH_EXIT_CODES,
    LanguageEntry,
    NameModel,
    PARSED_CV_CONTRACT_VERSION,
    PARSED_CV_PERSONAL_KEYS,
    PARSED_CV_TOP_LEVEL_KEYS,
    PEAK_COUNTER_ANON,
    PEAK_COUNTER_JOB,
    PEAK_COUNTER_PAGEFILE,
    _DATE_RANGE_RE,
    _DOB_IN_TEXT,
    _DUTY_TITLE_RE,
    _EDU_SECTION_HEADING_RE,
    _ENV_IMPORT_TIMEOUT,
    _ENV_LLM_MAX_TOKENS,
    _FS_TAIL_RE,
    _GENERIC_EMAIL_LOCALS,
    _KLASSEN_LINE_RE,
    _LEADING_YEAR_RE,
    _LEVEL_LEAD_RE,
    _LICENCE_HEADING_RE,
    _LIST_MARK_RE,
    _LIST_SECTION_HEADINGS,
    _LLM_MAX_TOKENS_DEFAULT,
    _OTHER_SECTION_HEADING,
    _PIPE_SPLIT_RE,
    _PRESENT_END_RE,
    _PROFESSION_NEAR_RE,
    _SOFTWARE_LEVEL_RE,
    _SOFT_SECTION_HEADING_RE,
    _STATION_DATE,
    _STATION_RANGE_RE,
    _STREET_HOUSE_RE,
    _TABLE_DATE_CELL_RE,
    _THINK_BLOCK,
    _certificate_list_items,
    _compact_answer,
    _core_fields_present,
    _dob_incomplete,
    _docling_text_cache,
    _docling_version,
    _enrich_address_from_text,
    _enrich_dob_from_text,
    _enrich_education_from_text,
    _explicit_section_body,
    _fix_employment_pipe,
    _import_progress,
    _license_codes_from_source_text,
    _log_import_summary,
    _merge_split_employment,
    _missing_explicit_lists,
    _name_from_email_local,
    _norm_dob,
    _norm_licence,
    _norm_month_year,
    _normalize_person_apostrophes,
    _parse_extraction_json,
    _peak_job_memory_via_query,
    _peak_pagefile_via_get_info,
    _preserve_education_source_phrasing,
    _process_memory_counters_ex_type,
    _qualification_bracket_as_written,
    _repair_duty_as_title,
    _rss_anon_bytes_from_smaps,
    _same_period_part,
    _split_street_house,
    _strip_skill_level,
    _table_end_date_for_job,
    _want_docling,
    active_child_budget_bytes,
    child_budget_for_app_private,
    child_start_allowed,
    classify_child_private_commit,
    effective_prompt_threads,
    env_import_timeout_override,
    fresh_app_child_budget_bytes,
    import_progress_snapshot,
    is_job_limit_crash_exit,
    job_enforce_memory_bytes,
    llm_max_tokens_cap,
    logger,
    memory_kind_for_job_limit,
    normalize_process_exit,
    note_import_progress,
    physical_i3_8gb_attested,
    prompt_rate_tps,
    reset_import_progress,
)
from core.cv_docpick_repairs import (  # noqa: F401  (ausgelagert, Namen bleiben hier erreichbar)
    _enrich_software_from_text,
    _norm_period_end,
    _repair_dates_from_company_line,
    _repair_invented_heute,
)
from core.cv_docpick_schema import (  # noqa: F401  (ausgelagert, Namen bleiben hier erreichbar)
    KarrierekrakeCVSchema,
    _answer_skeleton,
    _answer_start,
    _certificate_with_year,
    _drop_skills_that_are_software,
    _native_level_as_written,
    _reroute_certs_software_skills,
    _software_as_listed,
    _without_certificates_listed_as_education,
    suggestion_to_parsed,
)


def _default_model_path() -> str:
    from core.cv_llm_runtime import CV_MODEL_FILENAME, CV_MODEL_DIRNAME, resolve_cv_model_path

    found = resolve_cv_model_path()
    if found is not None:
        return str(found)
    # Stable placeholder path for settings/status when weights are not installed yet.
    return str(
        Path.home()
        / ".cache"
        / "karrierekrake-models"
        / CV_MODEL_DIRNAME
        / CV_MODEL_FILENAME
    )


DEFAULT_MODEL = _default_model_path()


_docling_converter = None
_SCHEMA_JSON_CACHE: dict[str, str] | None = None
# Overall import wall-clock hard fail (no silent hang). Covers Docling + LLM.
# Shipped default when the formula has not run and no env override is set.
# #101 used 300 s from Windows-CI runs of 168–196 s. The formula floor is
# the same 300 s. The ceiling stays 900 s. The env var replaces the formula
# and is not clamped.
CV_IMPORT_TIMEOUT_S = 300.0
CV_IMPORT_TIMEOUT_CEILING_S = 900.0


def _schema_json_for_prompt() -> str:
    """JSON Schema for the LLM prompt.

    Round3 quality used the full schema (with field descriptions). Description
    stripping is optional via ``KARRIEREKRAKE_CV_SCHEMA_STRIP=1`` for latency
    experiments — default is full schema (REVERT of Round4 strip).
    """
    global _SCHEMA_JSON_CACHE
    strip = os.environ.get("KARRIEREKRAKE_CV_SCHEMA_STRIP", "").strip() in {"1", "true", "yes"}
    cache_key = "strip" if strip else "full"
    if isinstance(_SCHEMA_JSON_CACHE, dict) and cache_key in _SCHEMA_JSON_CACHE:
        return _SCHEMA_JSON_CACHE[cache_key]
    # Migrate legacy single-string cache
    if _SCHEMA_JSON_CACHE is not None and not isinstance(_SCHEMA_JSON_CACHE, dict):
        _SCHEMA_JSON_CACHE = {}

    def _strip(obj: Any) -> Any:
        if isinstance(obj, dict):
            out = {}
            for k, v in obj.items():
                if k in {"description", "title", "examples", "default"}:
                    continue
                out[k] = _strip(v)
            return out
        if isinstance(obj, list):
            return [_strip(x) for x in obj]
        return obj

    raw = KarrierekrakeCVSchema.model_json_schema()
    payload = _strip(raw) if strip else raw
    rendered = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if not isinstance(_SCHEMA_JSON_CACHE, dict):
        _SCHEMA_JSON_CACHE = {}
    _SCHEMA_JSON_CACHE[cache_key] = rendered
    return rendered


def _file_content_key(path: Path) -> str:
    """SHA-256 of file bytes — never cache by path alone."""
    import hashlib

    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _extract_via_docling(path: Path) -> str:
    """Docling PDF/DOCX→text (optional; not shipped in the Windows onefile)."""
    global _docling_converter
    cache_key = (_file_content_key(path), _docling_version())
    cached = _docling_text_cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        from docling.document_converter import DocumentConverter

        if _docling_converter is None:
            _docling_converter = DocumentConverter()
        text = _docling_converter.convert(str(path)).document.export_to_markdown() or ""
    except ImportError as exc:
        raise CvImportError(
            "docling_missing",
            "Docling ist nicht installiert. Für Eval: Abhängigkeit installieren "
            "oder ohne KARRIEREKRAKE_CV_USE_DOCLING den Produktions-Extrakt nutzen.",
        ) from exc
    except Exception as exc:  # noqa: BLE001
        raise CvImportError(
            "unreadable_cv",
            f"CV unlesbar / beschädigt ({type(exc).__name__}). "
            "Bitte anderes PDF/DOCX versuchen oder Felder manuell eintragen.",
        ) from exc
    if not text.strip():
        raise CvImportError(
            "empty_cv",
            "Leerer CV: kein Text extrahiert (leere Datei, Scan ohne Text, oder leeres Dokument).",
        )
    if len(_docling_text_cache) >= 32:
        _docling_text_cache.clear()
    _docling_text_cache[cache_key] = text
    return text


def _extract_via_cv_extract(path: Path) -> str:
    """Shipped production frontend: pypdf / python-docx (no Docling/torch)."""
    try:
        from core.cv_extract import extract_text
        from core.security.parser_limits import ParserLimitError
    except ImportError as exc:
        raise CvImportError(
            "extract_missing",
            "CV-Textextraktion fehlt in dieser Installation.",
        ) from exc
    try:
        text = extract_text(path) or ""
    except FileNotFoundError as exc:
        raise CvImportError("file_missing", "Datei nicht gefunden.") from exc
    except ParserLimitError as exc:
        raise CvImportError(
            "unreadable_cv",
            f"CV unlesbar / Ressourcenlimit ({type(exc).__name__}).",
        ) from exc
    except ValueError as exc:
        raise CvImportError(
            "unreadable_cv",
            "CV unlesbar / kein unterstütztes PDF- oder DOCX-Dokument.",
        ) from exc
    except Exception as exc:  # noqa: BLE001
        raise CvImportError(
            "unreadable_cv",
            f"CV unlesbar / beschädigt ({type(exc).__name__}). "
            "Bitte anderes PDF/DOCX versuchen oder Felder manuell eintragen.",
        ) from exc
    if not text.strip():
        raise CvImportError(
            "empty_cv",
            "Leerer CV: kein Text extrahiert (leere Datei, Scan ohne Text, oder leeres Dokument).",
        )
    return text


def extract_cv_text(path: Path) -> str:
    """Extract CV text for Docpick schema fill.

    Production / packaged EXE uses ``core.cv_extract`` (pypdf, python-docx).
    Docling remains available only when ``KARRIEREKRAKE_CV_USE_DOCLING=1``
    (eval harnesses). No silent switch mid-failure.
    """
    path = Path(path)
    if _want_docling():
        return _extract_via_docling(path)
    return _extract_via_cv_extract(path)


def _extraction_messages(text: str) -> list[dict[str, str]]:
    schema_json = _schema_json_for_prompt()
    # Round3 system prompt (quality reference). Round4 compact/"Dates MM/YYYY"
    # and aggressive heute instructions caused DOB + end_date regressions.
    return [
        {
            "role": "system",
            "content": (
                "You are a document data extraction assistant. "
                "Output ONLY valid JSON. No markdown. "
                "If a field is not found, use null. "
                "For arrays, include all matching items found. "
                "Do not invent values. "
                "Preserve diacritics and special letters in names exactly as written "
                "(e.g. Célina, Mikołaj). "
                "employment.position is the job title only — never duty bullets. "
                "When a job has no end date / is current, set end_date to 'heute'. "
                "Keep incomplete education outcomes in qualification "
                "(Studium abgebrochen, Schule ohne Abschluss). "
                "/no_think"
            ),
        },
        {
            "role": "user",
            "content": (
                f"## JSON Schema\n{schema_json}\n\n"
                f"## Document Text\n{text}\n\n"
                "Extract the data and output valid JSON:"
            ),
        },
    ]


def _llm_extract(
    text: str, *, transport: str = "http", messages: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    """Docpick schema extract via local Qwen (HTTP server or in-process) or the user's cloud model.

    ``transport`` is ``http`` or ``inprocess`` from ``ensure_cv_llm_ready``, or ``cloud`` when the user
    chose a cloud model for the import. Same prompts either way; the source-bound repairs after the
    model run locally in every case.
    """
    try:
        from docpick.llm.prompt import parse_llm_json
    except ImportError as exc:
        raise CvImportError("docpick_missing", "docpick_missing") from exc

    standard_prompt = messages is None
    messages = messages if messages is not None else _extraction_messages(text)
    try:
        if transport == "cloud":
            from core.cloud_ai import CloudAiError, chat

            try:
                raw_text = chat(messages, task="import", json_output=True,
                                timeout=max(10.0, remaining_import_timeout_s()))
            except CloudAiError as exc:
                raise CvImportError(f"cloud_{exc.code}", str(exc)) from exc
        elif transport == "http":
            from docpick.llm.vllm_provider import VLLMProvider

            cap, _cap_source = llm_max_tokens_cap()
            provider = VLLMProvider(
                base_url=DEFAULT_LLM_BASE,
                model=DEFAULT_MODEL,
                temperature=0.0,
                max_tokens=cap,
                timeout=max(0.05, remaining_import_timeout_s()),
            )
            if not provider.is_available():
                raise CvImportError("llm_unavailable", "llm_unavailable")
            raw_text = provider._call_chat(messages)
        else:
            from core.cv_llm_runtime import chat_completion_inprocess, resolve_cv_model_path

            model_path = resolve_cv_model_path()
            if model_path is None:
                raise CvImportError("model_missing", "model_missing")
            # max_tokens is the remainder of n_ctx, computed inside the call.
            raw_text = chat_completion_inprocess(
                messages,
                model_path=model_path,
                temperature=0.0,
                # The instructions and the schema are the same for every CV: keep them between imports.
                **({"prefix_probe": _extraction_messages} if standard_prompt else {}),
                # Only the full extraction has a known start; a follow-up question about single sections
                # has another shape and stays in the model's own layout.
                **({"answer_skeleton": _answer_skeleton(compact=True), "answer_start": _answer_start()}
                   if standard_prompt and _answer_start() else {"answer_skeleton": _answer_skeleton()}),
            )
        data = _parse_extraction_json(raw_text, parse_llm_json=parse_llm_json)
    except CvImportError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CvImportError("llm_extract_failed", "llm_extract_failed") from exc
    if not isinstance(data, dict) or not data:
        raise CvImportError("llm_empty", "llm_empty")
    return data


def _complete_explicit_lists(
    data: dict[str, Any], source: str, *, transport: str
) -> dict[str, Any]:
    """One focused Qwen retry for omitted lists/partial courses; no DET parser.

    A field is accepted only when the item is evidenced in extracted PDF text.
    Nonempty fields retain their first response; course additions are merged.
    """
    missing = _missing_explicit_lists(data, source)
    # Nonempty does not imply complete: the first answer can omit short
    # courses, particularly software courses. Ask the same model to complete
    # the explicitly labelled list, rather than silently accepting a subset.
    if ("certificates" not in missing
            and len(_certificate_list_items(source)) > len(data.get("certificates") or [])):
        missing.append("certificates")
    if not missing:
        return data

    def _literal_in_source(value: str, key: str = "") -> bool:
        evidence = _explicit_section_body(source, key) if key == "certificates" else source
        return " ".join(value.casefold().split()) in " ".join(evidence.casefold().split())

    field_spec = {
        key: (
            "array of objects with literal language and level strings"
            if key == "languages" else "array of literal strings"
        ) for key in missing
    }
    section_payload = {
        key: _explicit_section_body(source, key)[:4000] for key in missing
    }
    messages = [
        {
            "role": "system",
            "content": (
                "Complete only the requested omitted or incomplete CV fields. Output one JSON object "
                "with exactly those keys. Copy entries as printed in the document; "
                "do not infer or invent. Include EVERY short course, including software "
                "courses. Exclude degrees and school qualifications from certificates. "
                "Use [] when genuinely absent. /no_think"
            ),
        },
        {
            "role": "user",
            "content": (
                f"Fields: {json.dumps(field_spec, ensure_ascii=False)}\n"
                f"Relevant document sections:\n"
                f"{json.dumps(section_payload, ensure_ascii=False)}\nJSON:"
            ),
        },
    ]
    try:
        recovered = _llm_extract(source, transport=transport, messages=messages)
    except CvImportError:
        recovered = {}

    completed = dict(data)
    for key in missing:
        accepted = []
        candidates = recovered.get(key)
        if not isinstance(candidates, list):
            continue
        for item in candidates:
            if key == "languages":
                if not isinstance(item, dict):
                    continue
                name = str(item.get("language") or "").strip()
                level = str(item.get("level") or "").strip()
                if not name or not _literal_in_source(name):
                    continue
                if level and not _literal_in_source(level):
                    level = ""
                accepted.append({"language": name, "level": level})
            else:
                value = item.get("name") if isinstance(item, dict) else item
                if not isinstance(value, str):
                    continue
                value = value.strip()
                if (value and any(character.isalpha() for character in value)
                        and len(value) <= 160 and _literal_in_source(value, key)):
                    accepted.append(value)
        if accepted:
            if key == "certificates" and data.get(key):
                # Keep first-answer metadata and append only new grounded
                # titles. A retry must not erase already extracted courses.
                existing = list(data[key])
                def title(item):
                    value = item.get("name", "") if isinstance(item, dict) else str(item)
                    value = re.sub(r"^\d{4}\s+", "", value.strip())
                    return " ".join(value.casefold().split())
                seen = {title(item) for item in existing}
                for item in accepted:
                    if title(item) not in seen:
                        existing.append(item)
                        seen.add(title(item))
                completed[key] = existing
            else:
                completed[key] = (
                    accepted if key == "languages" else list(dict.fromkeys(accepted))
                )
    # Explicit sections must never disappear silently in a successful import.
    still_missing = _missing_explicit_lists(completed, source)
    if ("certificates" in missing and "certificates" not in still_missing
            and len(_certificate_list_items(source)) > len(completed.get("certificates") or [])):
        still_missing.append("certificates")
    if still_missing:
        raise CvImportError(
            "incomplete_extract",
            "CV-Abschnitte nicht vollständig erkannt. Bitte Import erneut versuchen "
            "oder Angaben manuell übernehmen.",
            detail={"missing_sections": ",".join(still_missing)},
        )
    return completed


def _linux_rss_anon_bytes(pid: int | str = "self") -> int:
    """One read of ``/proc/<pid>/smaps_rollup``. Not a poll loop."""
    path = Path(f"/proc/{pid}/smaps_rollup")
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    return _rss_anon_bytes_from_smaps(text)


# Handle of the job this process created so the gate can read its
# PeakJobMemoryUsed. A null handle is never queried: that would be the
# caller's existing job (for example the GitHub runner job).
_measure_job_handle: int | None = None
_measure_job_query = None


def reset_import_measure_job() -> None:
    """Drop a job bound for a previous test. Does not close a real handle."""
    global _measure_job_handle, _measure_job_query
    _measure_job_handle = None
    _measure_job_query = None


def bind_import_measure_job(handle: int, query) -> None:
    """Install the job the gate will read. ``query(handle) -> peak bytes``."""
    global _measure_job_handle, _measure_job_query
    _measure_job_handle = int(handle) if handle else None
    _measure_job_query = query


def _open_windows_measure_job() -> bool:
    """Assign this process to a new job and keep that handle.

    No memory limit is set here. The supervisor's containment job already
    carries ``JOB_OBJECT_LIMIT_JOB_MEMORY``. This job exists so the in-process
    gate can read ``PeakJobMemoryUsed`` of this process group and not
    ``PeakPagefileUsage``. If the assign fails, the outer job is not used.
    """
    import ctypes

    from devops.win_job_object import (
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
        JobObjectExtendedLimitInformation,
        kernel32,
    )

    kernel = kernel32()
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        return False
    current = kernel.GetCurrentProcess()
    if not kernel.AssignProcessToJobObject(job, current):
        kernel.CloseHandle(job)
        return False

    def query(handle: int) -> int:
        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        ok = kernel.QueryInformationJobObject(
            handle,
            JobObjectExtendedLimitInformation,
            ctypes.byref(info),
            ctypes.sizeof(info),
            None,
        )
        if not ok:
            return 0
        return int(info.PeakJobMemoryUsed)

    bind_import_measure_job(int(job), query)
    return True


def ensure_import_measure_job() -> bool:
    """Create the measure job once. False off Windows or when assign fails."""
    if _measure_job_handle:
        return True
    if sys.platform != "win32":
        return False
    try:
        return _open_windows_measure_job()
    except OSError:
        return False


def _windows_measure_job_peak_bytes() -> int:
    """``PeakJobMemoryUsed`` of this process's measure job. ``0`` if none."""
    if not _measure_job_handle:
        if not ensure_import_measure_job():
            return 0
    return _peak_job_memory_via_query(_measure_job_query, _measure_job_handle)


def model_process_peak_job_memory_used_bytes() -> int:
    """``PeakJobMemoryUsed`` of the job that holds this process.

    This is the #69 process-group high-water mark. ``0`` off Windows and
    when this process has no measure job. A null handle is not queried, so
    the outer runner job is not this number. ``PeakPagefileUsage`` is not
    this number.
    """
    if sys.platform != "win32":
        return 0
    return int(_windows_measure_job_peak_bytes())


def _windows_peak_pagefile_bytes() -> int:
    """``PeakPagefileUsage`` of this process, for the app-share subtraction.

    The import gate does not compare this counter. It reads
    ``PeakJobMemoryUsed`` of the measure job. CI head 2d6837a compared
    ``PeakPagefileUsage`` with the fresh child budget and aborted DE_01
    at elapsed_s 12.625, before generation.
    """
    import ctypes
    from ctypes import wintypes

    psapi = ctypes.WinDLL("psapi")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    return _peak_pagefile_via_get_info(
        psapi.GetProcessMemoryInfo,
        kernel32.GetCurrentProcess,
    )


# Max of Linux anonymous-RSS samples in this process. The kernel has no
# Rss_Anon peak; VmHWM includes file-backed mmap and is not used. Reset at
# the start of each import so a previous run cannot poison the next one.
_private_commit_high_water = 0


def reset_private_commit_high_water() -> None:
    global _private_commit_high_water
    _private_commit_high_water = 0


def _macos_physical_footprint_bytes() -> int:
    """Read Darwin's physical footprint, excluding clean file-backed mappings.

    proc_pid_rusage RUSAGE_INFO_V0 is available on both Mac architectures.
    Keep a sampled high-water just as on Linux; failure remains unmeasured.
    ABI: https://github.com/apple/darwin-xnu/blob/main/bsd/sys/resource.h
    """
    import ctypes

    class RUsageInfoV0(ctypes.Structure):
        _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [
            (name, ctypes.c_uint64) for name in (
                "user_time", "system_time", "pkg_idle_wkups", "interrupt_wkups",
                "pageins", "wired_size", "resident_size", "phys_footprint",
                "proc_start_abstime", "proc_exit_abstime",
            )
        ]

    try:
        lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
        query = lib.proc_pid_rusage
        query.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
        query.restype = ctypes.c_int
        usage = RUsageInfoV0()
        if query(os.getpid(), 0, ctypes.byref(usage)) != 0:
            return 0
        return int(usage.phys_footprint)
    except (OSError, AttributeError):
        return 0


def _self_rss_bytes() -> int:
    """Private memory for the in-app #69 gate, in bytes (Windows commit, Linux anon resident).

    Windows: ``PeakPagefileUsage`` via ``GetProcessMemoryInfo``. That is the
    process private-commit high-water and excludes file-backed GGUF mmap
    pages. ``PeakJobMemoryUsed`` is logged separately for diagnostics / the
    laptop harness; on GitHub-hosted runners it charges the mapped GGUF and
    must not be the gate. The ``resource`` module is not used.

    Linux: anonymous RSS from ``/proc/self/smaps_rollup`` (``Anonymous``, or
    ``Rss_Anon`` when that key exists). ``ru_maxrss`` and ``VmHWM`` are not
    used because they include file-backed mmap pages such as the GGUF. The
    Linux value is the anonymous RSS at this call. The import keeps the max
    of its phase samples; the kernel has no Rss_Anon peak. ``0`` means the
    read failed and is not a pass.

    macOS: proc_pid_rusage physical footprint (sampled high-water), including
    compressed private pages and excluding clean file-backed GGUF mappings.
    """
    if sys.platform == "win32":
        return _windows_peak_pagefile_bytes()
    if sys.platform == "darwin":
        return _macos_physical_footprint_bytes()
    return _linux_rss_anon_bytes("self")


def app_private_commit_bytes() -> int:
    """This process's private commit, for the one app-share subtraction.

    Same counter as ``_self_rss_bytes`` on both platforms (Windows pagefile
    peak / Linux Anonymous, resident not commit). The child gate compares that counter with the
    budget derived from this number.
    """
    if sys.platform == "win32":
        return _windows_peak_pagefile_bytes()
    if sys.platform == "darwin":
        return _macos_physical_footprint_bytes()
    return _linux_rss_anon_bytes("self")


def peak_counter_name() -> str:
    """Fixed identifier of the counter ``_self_rss_bytes`` just read."""
    if sys.platform == "win32":
        return PEAK_COUNTER_PAGEFILE
    if sys.platform == "darwin":
        return "PhysicalFootprint"
    return PEAK_COUNTER_ANON


def _self_rss_mb() -> float:
    return _self_rss_bytes() / (1024.0 * 1024.0)


def _llama_server_rss_bytes() -> int:
    """Sum anonymous RSS of local llama.cpp server processes (0 if none).

    File-backed GGUF mappings are excluded, same rule as ``_self_rss_bytes``.
    """
    total = 0
    try:
        proc = Path("/proc")
        for entry in proc.iterdir():
            if not entry.name.isdigit():
                continue
            try:
                cmdline = (entry / "cmdline").read_bytes().decode("utf-8", "ignore")
            except OSError:
                continue
            if "llama_cpp.server" not in cmdline and "llama-server" not in cmdline:
                continue
            total += _linux_rss_anon_bytes(entry.name)
    except OSError:
        return total
    return total


def _llama_server_rss_mb() -> float:
    return _llama_server_rss_bytes() / (1024.0 * 1024.0)


def cv_path_peak_rss_bytes(*, include_llama_server: bool = True) -> int:
    """Private memory of this process plus optional local LLM servers.

    Windows counts private commit; Linux counts resident anonymous memory
    (a different quantity). File-backed mmap pages do not count.

    Windows: ``PeakPagefileUsage`` of this process. Linux: ``Anonymous`` from
    ``smaps_rollup`` (not ``ru_maxrss``). Agent-VM numbers are not ship
    evidence. Ship evidence remains a Windows Job Object on the i3 laptop
    with ``KARRIEREKRAKE_PHYSICAL_I3_8GB=1``.

    When the import loads Qwen in-process, external llama.cpp servers are not
    part of this path and must not trip the preflight gate.
    """
    total = _self_rss_bytes()
    if include_llama_server:
        total += _llama_server_rss_bytes()
    return total


def cv_path_peak_rss_mb(*, include_llama_server: bool = True) -> float:
    """Honest CV-path footprint in MiB (derived from bytes)."""
    return cv_path_peak_rss_bytes(include_llama_server=include_llama_server) / (
        1024.0 * 1024.0
    )


_chosen_import_timeout_s: float | None = None
_import_timeout_formula_s: int | None = None
_import_timeout_source: str | None = None
_import_started_at: float | None = None


def reset_import_timeout() -> None:
    """Drop a timeout chosen for a previous generation in this process."""
    global _chosen_import_timeout_s, _import_timeout_formula_s, _import_timeout_source
    _chosen_import_timeout_s = None
    _import_timeout_formula_s = None
    _import_timeout_source = None


def note_import_started(t0: float) -> None:
    """Remember import start so the formula can be checked before generation."""
    global _import_started_at
    _import_started_at = float(t0)


def import_started_at() -> float | None:
    return _import_started_at


def _clamp_timeout(raw: float) -> int:
    clamped = min(CV_IMPORT_TIMEOUT_CEILING_S, max(CV_IMPORT_TIMEOUT_FLOOR_S, raw))
    return int(math.ceil(clamped - 1e-9))


def formula_import_timeout_s(
    prompt_tokens: int,
    max_tokens: int,
    *,
    n_threads_batch: int,
    physical: int,
    reserve: int,
) -> int:
    """Start deadline. Variant (a): the parent may raise it after block 1."""
    rate = prompt_rate_tps(
        n_threads_batch=n_threads_batch, physical=physical, reserve=reserve
    )
    raw = (
        CV_IMPORT_T_LOAD_S
        + int(prompt_tokens) / rate
        + int(max_tokens) / CV_IMPORT_R_GEN_TPS
        + CV_IMPORT_TIMEOUT_BUFFER_S
    )
    return _clamp_timeout(raw)


def import_timeout_seconds(
    prompt_tokens: int,
    max_tokens: int,
    *,
    n_threads_batch: int | None = None,
    physical: int | None = None,
    reserve: int | None = None,
) -> int:
    """Resolved wall-clock seconds. The env override is not clamped.

    Without an override the formula is clamped to ``[300, 900]``.
    """
    value, _source, _formula = resolve_import_timeout(
        prompt_tokens,
        max_tokens,
        n_threads_batch=n_threads_batch,
        physical=physical,
        reserve=reserve,
    )
    return value


def resolve_import_timeout(
    prompt_tokens: int,
    max_tokens: int,
    *,
    n_threads_batch: int | None = None,
    physical: int | None = None,
    reserve: int | None = None,
) -> tuple[int, str, int]:
    """``(value, source, formula)``. Formula is always computed.

    ``source`` is ``env`` or ``formula``. One env read per import.
    """
    if n_threads_batch is None or physical is None or reserve is None:
        from core.cv_llm_runtime import resolve_cv_llm_thread_plan

        _n, n_batch, phys, _logical, res = resolve_cv_llm_thread_plan()
        if n_threads_batch is None:
            n_threads_batch = n_batch
        if physical is None:
            physical = phys
        if reserve is None:
            reserve = res
    formula = formula_import_timeout_s(
        prompt_tokens,
        max_tokens,
        n_threads_batch=int(n_threads_batch),
        physical=int(physical),
        reserve=int(reserve),
    )
    override = env_import_timeout_override()
    if override is not None:
        return int(float(override)), "env", formula
    return formula, "formula", formula


def choose_import_timeout_s(
    *,
    prompt_tokens: int,
    max_tokens: int,
    n_threads_batch: int | None = None,
    physical: int | None = None,
    reserve: int | None = None,
) -> int:
    """Compute the import timeout once and keep it for the generation."""
    global _chosen_import_timeout_s, _import_timeout_formula_s, _import_timeout_source
    value, source, formula = resolve_import_timeout(
        prompt_tokens,
        max_tokens,
        n_threads_batch=n_threads_batch,
        physical=physical,
        reserve=reserve,
    )
    # A focused repair is another generation within the same import. Its
    # formula is a duration, not a new deadline measured from import start.
    if (_chosen_import_timeout_s is not None and _import_started_at is not None
            and source != "env"):
        elapsed = max(0.0, time.monotonic() - _import_started_at)
        value = _clamp_timeout(max(_chosen_import_timeout_s, elapsed + value))
    _chosen_import_timeout_s = float(value)
    _import_timeout_formula_s = int(formula)
    _import_timeout_source = source
    return value


def current_import_timeout_s() -> float:
    """Chosen timeout. Does not read the environment again.

    Before a choice, an env override already stored by the one read wins.
    A test that sets ``CV_IMPORT_TIMEOUT_S`` below the floor still wins,
    so the hard-fail test can force ``llm_timeout`` without a generation.
    """
    if _chosen_import_timeout_s is not None:
        return float(_chosen_import_timeout_s)
    override = env_import_timeout_override()
    if override is not None:
        return float(override)
    if CV_IMPORT_TIMEOUT_S < CV_IMPORT_TIMEOUT_FLOOR_S:
        return float(CV_IMPORT_TIMEOUT_S)
    return float(CV_IMPORT_TIMEOUT_CEILING_S)


def remaining_import_timeout_s(now: float | None = None) -> float:
    """Seconds left on the resolved deadline. Not a fixed 300 s clamp."""
    limit = current_import_timeout_s()
    started = import_started_at()
    if started is None:
        return float(limit)
    clock = time.monotonic() if now is None else float(now)
    return max(0.0, float(limit) - (clock - started))


def _enforce_peak_rss(*, stage: str, include_llama_server: bool = True) -> None:
    """Fail when the child's private-commit high-water exceeds its budget.

    Hard fail only with ``KARRIEREKRAKE_PHYSICAL_I3_8GB=1`` (ship laptop).
    On CI/VMs an over-budget sample is logged and the import continues:
    host accounting and CPU_REPACK can inflate ``PeakPagefileUsage`` above
    the private-commit child budget without proving the i3 laptop failed.

    One read per call (no polling loop, and no read of the parent app).
    ``0`` and ``None`` are unmeasured: they are logged and are not a pass.
    On Linux the compared value is the max of samples taken so far in this
    process, because ``Rss_Anon`` is a current value and ``VmHWM`` includes
    file-backed pages.

    The limit is the child budget from import start (group cap minus the
    app's private commit), not the raw 3_300_000_000 group cap. A sample
    over the fresh-app child budget is ``peak_rss_exceeded``. A sample over
    only the current child budget is ``memory_budget_app_share``.
    """
    global _private_commit_high_water
    note_import_progress(stage=stage)
    rss = cv_path_peak_rss_bytes(include_llama_server=include_llama_server)
    if rss is None or int(rss) <= 0:
        logger.error(
            "cv_import private commit unmeasured stage=%s value=%r; not a pass",
            stage,
            rss,
        )
        raise CvImportError("peak_rss_unmeasured", "peak_rss_unmeasured")
    _private_commit_high_water = max(_private_commit_high_water, int(rss))
    child_budget = active_child_budget_bytes()
    fresh_budget = fresh_app_child_budget_bytes()
    app_private = os.environ.get("KARRIEREKRAKE_CV_APP_PRIVATE_BYTES", "").strip()
    counter = peak_counter_name()
    share_line = (
        "cv_import memory_shares stage=%s app_private=%s child_bytes=%s "
        "child_budget=%s fresh_child_budget=%s high_water=%s counter=%s"
        % (
            stage,
            app_private or "unset",
            int(rss),
            child_budget,
            fresh_budget,
            _private_commit_high_water,
            counter,
        )
    )
    logger.info("%s", share_line)
    from core.cv_phase_events import emit_diag

    emit_diag(share_line)
    code = classify_child_private_commit(_private_commit_high_water, child_budget)
    if code is None:
        return
    budget_for_detail = fresh_budget if code == "peak_rss_exceeded" else child_budget
    detail = {
        "stage": stage,
        "peak_bytes": int(_private_commit_high_water),
        "budget_bytes": int(budget_for_detail),
        "counter": counter,
    }
    if not physical_i3_8gb_attested():
        soft_line = (
            "cv_import %s soft-pass (not physical i3) stage=%s bytes=%s "
            "child_budget=%s fresh_child_budget=%s counter=%s"
            % (
                code,
                stage,
                _private_commit_high_water,
                child_budget,
                fresh_budget,
                counter,
            )
        )
        logger.warning("%s", soft_line)
        emit_diag(soft_line)
        return
    logger.error(
        "%s stage=%s bytes=%s child_budget=%s fresh_child_budget=%s",
        code,
        stage,
        _private_commit_high_water,
        child_budget,
        fresh_budget,
    )
    raise CvImportError(
        code,
        code,
        detail=detail,
    )


def _enforce_timeout(t0: float, *, stage: str) -> None:
    """Fail when the wall clock is past the deadline at a stage boundary.

    This does not run while tokens are streaming. A child blocked inside
    llama.cpp never reaches the next stage, so the parent watch is what
    applies the deadline mid-generation and what notices a token stall.
    """
    note_import_progress(stage=stage)
    limit_s = current_import_timeout_s()
    elapsed = time.monotonic() - t0
    if elapsed > limit_s:
        timeout_line = (
            "llm_timeout reason=deadline elapsed_s=%.3f limit_s=%s stage=%s"
            % (
                elapsed,
                limit_s,
                stage,
            )
        )
        logger.error("%s", timeout_line)
        from core.cv_phase_events import emit_diag

        emit_diag(timeout_line, level="error")
        raise CvImportError("llm_timeout", "llm_timeout")


def import_cv_docpick(
    path: Path,
    *,
    progress: Any | None = None,
    should_cancel: Any | None = None,
) -> dict[str, Any]:
    """Productive CV import via shipped cv_extract + Docpick + local Qwen3.5-4B.

    Raises ``CvImportError`` on failure. Never calls DET ``parse_cv_text``.

    Explicit fail-cases (hard, no silent hang / no UI freeze forever):
      - ``empty_cv`` — zero-byte or no extractable text
      - ``unreadable_cv`` — corrupt / unreadable document
      - ``llm_timeout`` — wall-clock over ``CV_IMPORT_TIMEOUT_S``.
        Depends on the machine, so it is not deterministic. No automatic retry.
      - ``peak_rss_exceeded`` — child private memory (Windows commit / Linux anon resident) over the fresh-app
        child budget (group cap minus the measured fresh-app private
        commit). Input-conditioned. No automatic retry.
      - ``memory_budget_app_share`` — current child budget (group cap
        minus the app's private commit at import start) is below the
        measured load need, or the child peak is over that current budget
        and not over the fresh-app budget. No automatic retry.
      - ``model_missing`` / ``llama_missing`` — sole GGUF or runtime absent

    Optional ``progress(str)`` and ``should_cancel() -> bool`` keep the UI
    honest about stages and allow cancel between text extract and the LLM call.
    """
    path = Path(path)
    t0 = time.monotonic()
    reset_private_commit_high_water()
    reset_import_timeout()
    reset_import_progress()
    ensure_import_measure_job()
    note_import_started(t0)

    def _cancelled() -> bool:
        return bool(should_cancel and should_cancel())

    def _progress(msg: str) -> None:
        if progress:
            progress(msg)

    if not path.is_file():
        raise CvImportError("file_missing", f"Datei nicht gefunden: {path}")
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise CvImportError(
            "unreadable_cv",
            f"CV-Datei nicht lesbar ({type(exc).__name__}: {exc}).",
        ) from exc
    if size <= 0:
        raise CvImportError("empty_cv", "Leerer CV: Datei hat 0 Bytes.")

    # Cheap magic check before Docling/LLM — corrupt garbage fails fast.
    try:
        head = path.read_bytes()[:8]
    except OSError as exc:
        raise CvImportError(
            "unreadable_cv",
            f"CV-Datei nicht lesbar ({type(exc).__name__}: {exc}).",
        ) from exc
    if not (head.startswith(b"%PDF") or head.startswith(b"PK")):
        raise CvImportError(
            "unreadable_cv",
            "CV unlesbar / kein erkennbares PDF- oder DOCX-Dokument.",
        )

    if _cancelled():
        raise CvImportError("cancelled", "Import abgebrochen.")

    # Reject malformed/empty documents before loading expensive model weights.
    _progress("pdf")
    _enforce_timeout(t0, stage="pdf")
    text = extract_cv_text(path)
    if _cancelled():
        raise CvImportError("cancelled", "Import abgebrochen.")

    # Fail-fast: ensure local Qwen is reachable (existing HTTP server) or
    # loadable in-process — never ask end users to start a developer server.
    try:
        import docpick  # noqa: F401
    except ImportError as exc:
        raise CvImportError("docpick_missing", "docpick_missing") from exc
    _progress("llm_preflight")
    _enforce_timeout(t0, stage="llm_preflight")
    from core.cv_llm_runtime import ensure_cv_llm_ready

    # A cloud model the user set up for the import (own API key, consent given) replaces the local one.
    from core.cloud_ai import active_settings

    transport = "cloud" if active_settings("import") is not None else ensure_cv_llm_ready()
    include_llama = transport == "http"
    # Peak gate before expensive work — hard fail if already over 3_300_000_000 bytes.
    _enforce_peak_rss(stage="preflight", include_llama_server=include_llama)
    if _cancelled():
        raise CvImportError("cancelled", "Import abgebrochen.")

    _enforce_peak_rss(stage="after_pdf", include_llama_server=include_llama)
    _enforce_timeout(t0, stage="before_model")

    _progress("model")
    raw = _llm_extract(text, transport=transport)
    raw = _complete_explicit_lists(raw, text, transport=transport)
    if _cancelled():
        raise CvImportError("cancelled", "Import abgebrochen.")
    _enforce_timeout(t0, stage="after_model")
    _enforce_peak_rss(stage="after_model", include_llama_server=include_llama)

    parsed = suggestion_to_parsed(raw, source_text=text)
    # Contract guard — top-level keys must remain stable for matching/profile.
    missing = PARSED_CV_TOP_LEVEL_KEYS - frozenset(parsed)
    if missing:
        raise CvImportError(
            "contract_drift",
            f"Parsed-CV-Contract verletzt — fehlende Keys: {sorted(missing)}",
        )
    if not _core_fields_present(parsed):
        raise CvImportError(
            "unreliable_extract",
            "Extraktion ohne Namen und Kontakt — Ergebnis nicht verlässlich. "
            "Bitte Profil manuell ausfüllen.",
        )

    parsed["source_path"] = str(path)
    parsed["source_text"] = text
    parsed["raw_text_chars"] = len(text)
    parsed["raw_text_preview"] = text[:500]
    parsed["document_backend"] = "docling" if _want_docling() else "cv_extract"
    parsed["llm_transport"] = transport
    parsed["pipeline"] = "docpick_qwen35_4b"
    parsed["intelligence_status"] = "docpick_qwen35"
    parsed["intelligence_notes"] = []
    parsed["phi_invoked"] = False
    parsed["phi_extract_call_count"] = 0
    # Ground education/employment before Matching/Cover letter consumers see them.
    # Strip unconfirmed rows here; invented leftover into Matching/CL is a hard fail
    # (see confirm_extract_for_downstream / filter_parsed_for_import).
    from core.cv_extract_confirmation import confirm_extract_for_downstream

    confirmed = confirm_extract_for_downstream(
        parsed, source_text=text, fail_on_invented=False
    )
    parsed = confirmed.parsed
    if confirmed.findings and any(
        f.get("status") == "REJECTED" for f in confirmed.findings
    ):
        parsed["needs_manual_review"] = True
        notes = list(parsed.get("intelligence_notes") or [])
        notes.append("unconfirmed_edu_or_employment_stripped")
        parsed["intelligence_notes"] = notes
    parsed["needs_manual_review"] = bool(
        parsed.get("needs_manual_review")
    ) or not bool(
        (parsed.get("personal") or {}).get("first_name")
        and (parsed.get("emails") or parsed.get("phones"))
    )
    parsed["parsed_cv_contract_version"] = PARSED_CV_CONTRACT_VERSION
    parsed["peak_rss_mb_at_end"] = round(cv_path_peak_rss_mb(), 1)
    _log_import_summary(parsed, source_chars=len(text), peak_rss_mb=parsed["peak_rss_mb_at_end"])
    return parsed
