"""Cover letter template rendering (no paid AI required).

The synchronous path is a verified seed template. The desktop preview refines
it asynchronously with the shipped local model via core.cover_quality.
A letter is written only when two distinct ad requirements are each backed
by a distinct profile fact. The optional model hook runs only after that
count, at most once more if the model text drops a reference. Experience
and skills are relevance-ranked against the job text — never hallucinated,
never ``bei nan``, and never filled with a generic placeholder.

PR26: optional verified recruiting contact claims may adjust salutation;
unverified contacts never inject a person name.
"""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

from core.application_queue import is_demo_job
from core.config import AppConfig, ExperienceEntry
from core.contacts.writer_contract import (
    apply_claims_to_template_mapping,
    sanitize_cover_body_for_claims,
)
from core.matcher import _is_glue_token, _norm
from core.models import Job
from core.text_normalize import clean_company, clean_text
from core.cover_letter_wording import (  # noqa: F401  (ausgelagert, Namen bleiben hier erreichbar)
    CoverLetterRefusal,
    CoverLetterRefused,
    CoverLetterResult,
    CoverReason,
    DEFAULT_TEMPLATE,
    ENGLISH_TEMPLATE,
    REFUSAL_REGISTRY,
    RefusalSpec,
    _ABBREVIATION_END,
    _AD_CONTACT_RE,
    _COMPANY_PATTERNS,
    _COMPANY_PLACEHOLDER_BASES,
    _CONTACT_HINT,
    _CONTACT_MARK,
    _CONTENT_TOKEN,
    _COVER_ALIAS_GROUPS,
    _CoverBundle,
    _CoverFact,
    _EMPTY_SKILLS_LINE,
    _ENGLISH_AD_WORDS,
    _FEMININE_ENDINGS,
    _FEMININE_LEGAL,
    _FIELD_SUFFIX,
    _FIRMA_PLACEHOLDER,
    _FORBIDDEN_LINE,
    _GENDER_MARKER,
    _GENERIC_ROLE_FORMS,
    _GENERIC_ROLE_WORDS,
    _GERMAN_AD_WORDS,
    _HTML_TAG,
    _INFLECTION_ENDING,
    _INFLECTION_STEMS,
    _INFLECTION_TAILS,
    _KONTAKT_NAME,
    _MENTION_CACHE,
    _MUST_RE,
    _MUST_STOP,
    _MUST_TERM,
    _Mention,
    _NAME_TITLE,
    _NEVER,
    _OPEN_ENDED,
    _PACKAGE_ROOT,
    _PHRASE_BREAK,
    _PHRASE_CACHE,
    _PROFILE_CACHE,
    _ProfileEvidence,
    _READY_CACHE,
    _REQ_SPLIT,
    _ReadyToken,
    _ReferenceDecision,
    _SCHOOL_EMPLOYER,
    _SCHOOL_STAFF,
    _SENTENCE_SPLIT,
    _SKILL_CACHE,
    _SKILL_PP,
    _SKILL_PP_STOP,
    _SKILL_SPLIT,
    _STATION_CACHE,
    _SURFACE_WORD,
    _SkillCompiled,
    _StationCompiled,
    _TASK_PREPOSITIONS,
    _TEMPLATE_CACHE,
    _TEMPLATE_PATH_CACHE,
    _TITLE_PART,
    _TRAINING_ROLE,
    _WS,
    _YEAR,
    _absorb_ready_form,
    _ad_forms,
    _ad_language,
    _apply_greeting,
    _approved_body,
    _bare_station,
    _boundary_pattern,
    _bounded_phrase,
    _canonical_requirement,
    _clause_has_must,
    _company_bei,
    _company_missing,
    _company_needles,
    _compile_phrase,
    _context_after_label,
    _debt_blocks,
    _evidence_cache_key,
    _experience_key,
    _feminine_head,
    _gender_canonical,
    _greeting_line,
    _is_activity_field,
    _is_generic_role_word,
    _is_training_row,
    _is_verb_phrase,
    _join_phrases,
    _last_word,
    _local_clause,
    _mention_hits,
    _mention_spans,
    _merged_spans,
    _normalized_company,
    _noun_list,
    _one_skill_sentence,
    _period_phrase,
    _phrase_words,
    _plain_station_keys,
    _pp_from_tail,
    _pp_word,
    _raise_cover_result,
    _ready_possible,
    _refusal,
    _require_preview_hash,
    _requirement_tokens,
    _resolve_writer_claims,
    _review_of,
    _role_phrase,
    _score_station,
    _sentences,
    _sequence_in,
    _skill_block,
    _skill_keys,
    _station_key,
    _station_keys,
    _station_with_nouns,
    _strip_unfilled_claims,
    _surname_and_titles,
    _task_phrase,
    _title_part_tokens,
    _verb_frame,
    _word_forms,
    collapse_phrase,
    logger,
    normalize_cover_text,
    phrase_equals,
    phrase_in_text,
    phrase_pattern,
    resolve_cover_letter_source_text,
    save_cover_letter,
    strip_gender_from_title,
)
from core.cover_letter_ad import (  # noqa: F401  (ausgelagert, Namen bleiben hier erreichbar)
    _ad_contact,
    _ad_requirement_keys,
    _alias_forms,
    _alias_id,
    _claim_keys,
    _clean_job_description,
    _company_in_folded,
    _company_in_text,
    _compiled_station,
    _greeting_from_ad,
    _job_blob,
    _job_surface,
    _key_bounded,
    _keys_for_token,
    _label_bounded,
    _label_in_text,
    _make_ready_token,
    _mention_for,
    _mentioned,
    _missing_required,
    _specific_title_keys,
    _token_ids,
    pick_relevant_skills,
)


def _meipass_dir() -> Path | None:
    """PyInstaller extract dir when running as a frozen onefile/onedir bundle."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return None


def resolve_cover_letter_template(config: AppConfig) -> Path | None:
    """Locate the cover-letter template on disk, including frozen _MEIPASS."""
    template_path = Path(config.settings.cover_letter_template)
    candidates: list[Path] = []
    if template_path.is_absolute():
        candidates.append(template_path)
    else:
        mi = _meipass_dir()
        if mi is not None:
            candidates.append(mi / template_path)
        candidates.append(config.root / template_path)
        candidates.append(_PACKAGE_ROOT / template_path)
    for path in candidates:
        if path.is_file():
            return path
    return None


# Hard minimum: two distinct ad requirements, each backed by a distinct profile fact.
MIN_DISTINCT_COVER_HITS = 2

# Product letters stay on the template. A model is reached only through this hook,
# and only after the two-reference count. None means the hook is not installed,
# so compose never loads Qwen, Phi, or Günther.
_COVER_MODEL_FN: Any = None
_COVER_MODEL_CALLS = 0


def _experience_relevance(exp: ExperienceEntry, job_blob: str, ad_keys: frozenset[str]) -> int:
    """Score one station. Token sets come from the station cache, not this call."""
    return _score_station(_compiled_station(exp), job_blob, ad_keys)


def pick_relevant_experience(
    experiences: list[ExperienceEntry], job: Job
) -> ExperienceEntry | None:
    """Prefer JD-overlapping experience over mere list order (newest)."""
    if not experiences:
        return None
    blob = _job_blob(job)
    surface = f"{clean_text(job.title)} {_clean_job_description(getattr(job, 'description', ''))}"
    ad_keys = _ad_requirement_keys(surface)
    ranked = sorted(
        experiences,
        key=lambda e: (_experience_relevance(e, blob, ad_keys),),
        reverse=True,
    )
    best = ranked[0]
    if _experience_relevance(best, blob, ad_keys) > 0:
        return best
    return experiences[0]


def _section_confirmed(config: AppConfig, name: str) -> bool:
    """Confirmed profile section.

    Mirrors ``core.match_contract.section_confirmed`` when that module is
    present (debt-gate branch). Without an extract review, profile facts are
    the user's own data.
    """
    review = _review_of(config)
    try:
        from core.match_contract import section_confirmed
    except ImportError:
        section_confirmed = None  # type: ignore[assignment]
    if section_confirmed is not None:
        return bool(section_confirmed(review, name))
    if review is None:
        return True
    if bool(getattr(review, "confirmed", False)):
        return True
    if name in (getattr(review, "confirmed_fields", None) or []):
        return True
    source = str(getattr(review, "source", "") or "")
    uncertain = getattr(review, "uncertain_fields", None) or []
    if source != "cv" and name not in uncertain:
        return True
    return False


def _ad_mentions(token: str, blob: str) -> bool:
    """Alias match plus the inflection normalizer, against the ad text."""
    if not token or not blob:
        return False
    return _mention_for(token).hits(blob, collapse_phrase(blob))


# Last full fact list for one ad + profile gate. Repeated checks in the same
# compose reuse it instead of scanning the ad again.
_FACTS_SLOT: tuple[tuple, list[_CoverFact]] | None = None


# Final Personaler decision: a station with neither tasks nor a period does
# not count as a station. The result is no_evidence when no other station
# carries the letter. The station is still reported in stations_without_tasks.
# The hint to add what was done there comes from the UI.
ALLOW_STATION_WITHOUT_TASKS_OR_PERIOD = False


def cover_model_calls() -> int:
    """How often the cover-letter model hook actually ran."""
    return _COVER_MODEL_CALLS


def _unify_requirements(facts: list[_CoverFact]) -> list[_CoverFact]:
    """Collapse keys that are the same requirement.

    A composite such as ``tok:sachbearbeiter|sap`` must not pull two atomic
    keys into one root. A composite merges only when it contains exactly one
    atomic key (``sap`` and ``sap tm``).
    """
    keys: list[str] = []
    for fact in facts:
        for key in fact.requirements:
            if key and key not in keys:
                keys.append(key)
    parent = {key: key for key in keys}

    def find(key: str) -> str:
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def union(left: str, right: str) -> None:
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    token_sets = {key: _requirement_tokens(key) for key in keys}
    for index, left in enumerate(keys):
        left_tokens = token_sets[left]
        if not left_tokens:
            continue
        for right in keys[index + 1 :]:
            if left_tokens == token_sets[right]:
                union(left, right)
    atomics = [key for key in keys if len(token_sets[key]) == 1]
    for composite in keys:
        tokens = token_sets[composite]
        if len(tokens) <= 1:
            continue
        contained = [
            atom
            for atom in atomics
            if token_sets[atom] <= tokens and atom != composite
        ]
        if len(contained) == 1:
            union(contained[0], composite)
    unified: list[_CoverFact] = []
    for fact in facts:
        roots = frozenset(find(key) for key in fact.requirements if key)
        if not roots:
            continue
        unified.append(replace(fact, requirements=roots))
    return unified


def _profile_gate(config: AppConfig) -> tuple[bool, bool, bool, bool]:
    return (
        _debt_blocks(config),
        _section_confirmed(config, "work_experience"),
        _section_confirmed(config, "skills"),
        _section_confirmed(config, "software"),
    )


def _cover_bundle(
    job: Job,
    config: AppConfig,
    source_text: str = "",
    *,
    description: str | None = None,
) -> _CoverBundle:
    """Facts for one job and profile state. A repeated call does not rebuild."""
    global _FACTS_SLOT
    empty = _CoverBundle((), (), ())
    evidence = cached_profile_evidence(config)
    gate = _profile_gate(config)
    if gate[0]:
        return empty
    resolved_source = resolve_cover_letter_source_text(config, source_text=source_text)
    slot_key = (
        id(evidence),
        getattr(job, "title", ""),
        getattr(job, "description", ""),
        resolved_source,
        gate,
    )
    if _FACTS_SLOT is not None and _FACTS_SLOT[0] == slot_key:
        return _FACTS_SLOT[1]
    bundle = _build_cover_facts(
        job,
        config,
        source_text,
        description=description,
        evidence=evidence,
        gate=gate,
    )
    _FACTS_SLOT = (slot_key, bundle)
    return bundle


def _cover_facts(
    job: Job,
    config: AppConfig,
    source_text: str = "",
    *,
    description: str | None = None,
) -> list[_CoverFact]:
    """Fact list for one job and profile state. A repeated call does not rebuild."""
    return list(
        _cover_bundle(job, config, source_text, description=description).facts
    )


_OPENING_SLOT: tuple[str, str] | None = None


def _opening_role(title: str) -> str:
    """Same field test as a station title. The phrase uses the title without a gender suffix."""
    global _OPENING_SLOT
    if _OPENING_SLOT is not None and _OPENING_SLOT[0] == title:
        return _OPENING_SLOT[1]
    shown = strip_gender_from_title(title)
    phrase = (
        f"Stelle in der {shown}" if _is_activity_field(shown) else f"Position als {shown}"
    )
    _OPENING_SLOT = (title, phrase)
    return phrase


def _build_cover_facts(
    job: Job,
    config: AppConfig,
    source_text: str = "",
    *,
    description: str | None = None,
    evidence: _ProfileEvidence | None = None,
    gate: tuple[bool, bool, bool, bool] | None = None,
) -> list[_CoverFact]:
    """One scan of the ad against the compiled profile. Not a cache lookup."""
    if evidence is None:
        evidence = cached_profile_evidence(config)
    if gate is None:
        gate = _profile_gate(config)
    surface = _job_surface(job, description)
    ad_keys = _ad_requirement_keys(surface)
    blob = _norm(surface)
    if not blob:
        return _CoverBundle((), (), ())
    folded_surface = collapse_phrase(surface)
    facts: list[_CoverFact] = []
    bare_stations: list[str] = []
    # A stored CV text still has to filter stations. The ready pairs skip that
    # walk only when this profile has no source text to check.
    if (
        gate[0]
        or not gate[1]
        or resolve_cover_letter_source_text(config, source_text=source_text)
    ):
        station_pairs = tuple(
            (exp, evidence.stations[_station_key(exp)])
            for exp in evidenced_stations(config, source_text=source_text, evidence=evidence)
            if _station_key(exp) in evidence.stations
        )
    else:
        station_pairs = evidence.ready_pairs
    for index, (exp, compiled) in enumerate(station_pairs):
        qualifies, keys = _station_keys(compiled, ad_keys)
        if not qualifies or not keys:
            continue
        title = strip_gender_from_title(clean_text(exp.title))
        company = clean_text(exp.company)
        score = _score_station(compiled, blob, ad_keys)
        matching = tuple(
            phrase
            for phrase, phrase_keys in zip(compiled.task_phrases, compiled.task_phrase_keys)
            if phrase_keys & ad_keys
        )
        title_hit = bool(compiled.title_keys & ad_keys)
        title_only = title_hit and not matching
        counted = compiled.task_phrases if title_only else matching
        period = _period_phrase(getattr(exp, "start_date", ""), getattr(exp, "end_date", ""))
        if not compiled.task_phrases:
            bare_stations.append(f"{company}, {title}".strip(", "))
        facts.append(
            _CoverFact(
                fact_id=f"station:{index}:{title}|{company}",
                kind="station",
                label=title or company,
                requirements=keys,
                score=score,
                title=title,
                company=company,
                tasks=compiled.task_phrases,
                counted_tasks=tuple(counted),
                counted_task_folded=tuple(collapse_phrase(item) for item in counted if item),
                title_only=title_only,
                has_tasks=bool(compiled.task_phrases),
                period=period,
                period_folded=collapse_phrase(period),
                role_key=collapse_phrase(title),
                label_key=collapse_phrase(title or company),
                company_needles=_company_needles(company) if company else (),
                activity_field=_is_activity_field(title),
            )
        )
    if not gate[0]:
        pool: list[_SkillCompiled] = []
        if gate[2]:
            pool.extend(evidence.skills)
        if gate[3]:
            pool.extend(evidence.software)
        seen: set[str] = set()
        for offset, skill in enumerate(pool):
            if not skill.label or skill.glue or skill.label in seen:
                continue
            keys = _skill_keys(skill, ad_keys)
            if not keys:
                continue
            seen.add(skill.label)
            label_key = collapse_phrase(skill.label)
            facts.append(
                _CoverFact(
                    fact_id=f"skill:{offset}:{skill.label}",
                    kind="skill",
                    label=skill.label,
                    requirements=keys,
                    score=0,
                    title="",
                    company="",
                    label_key=label_key,
                    quoted=bool(label_key) and label_key in folded_surface,
                )
            )
    unified = _unify_requirements(facts)
    required = _missing_required(surface, evidence.cover_keys)
    return _CoverBundle(
        tuple(unified),
        required,
        tuple(dict.fromkeys(bare_stations)),
    )


def _assign_cover_facts(facts: list[_CoverFact]) -> list[tuple[_CoverFact, str]]:
    """Maximum matching of distinct facts to distinct ad requirements."""
    if not facts:
        return []
    owner: dict[str, int] = {}

    def visit(index: int, seen: set[str]) -> bool:
        for req in sorted(facts[index].requirements):
            if req in seen:
                continue
            seen.add(req)
            current = owner.get(req)
            if current is None or visit(current, seen):
                owner[req] = index
                return True
        return False

    order = sorted(
        range(len(facts)),
        key=lambda index: (
            -facts[index].score,
            0 if facts[index].kind == "station" else 1,
            index,
        ),
    )
    for index in order:
        visit(index, set())
    pairs = [(facts[index], req) for req, index in owner.items()]
    pairs.sort(
        key=lambda item: (
            item[0].kind != "station",
            -item[0].score,
            item[0].fact_id,
            item[1],
        )
    )
    return pairs


def _fact_in_text(fact: _CoverFact, text: str) -> bool:
    if not _label_in_text(fact.label, text):
        return False
    if fact.kind == "station" and fact.company and not _company_in_text(fact.company, text):
        return False
    return True


def _label_in_folded(label: str, blob: str, folded: str) -> bool:
    if not label or not folded:
        return False
    if _bounded_phrase(label, folded) or _bounded_phrase(collapse_phrase(label), folded):
        return True
    if not collapse_phrase(label):
        return False
    if phrase_pattern(label).search(folded) is not None:
        return True
    return _mention_for(label).hits(blob, folded)


def available_cover_references(facts: list[_CoverFact]) -> tuple[str, ...]:
    """Profile labels that hit the ad. Built from the facts, not from empty text."""
    return tuple(fact.label for fact, _root in _assign_cover_facts(facts))


def _labels_in_sentence(sentence: str, labels: list[str]) -> list[str]:
    folded = collapse_phrase(sentence)
    return [label for label in labels if label and _label_bounded(label, folded)]


def _station_supported(fact: _CoverFact, folded: str) -> bool:
    """Company, role, and the task or period already stored on the fact."""
    if not fact.company_needles or not _company_in_folded(fact.company_needles, folded):
        return False
    if not fact.role_key or not _key_bounded(fact.role_key, folded):
        return False
    if fact.has_tasks:
        return any(task and task in folded for task in fact.counted_task_folded)
    if not fact.period_folded and not ALLOW_STATION_WITHOUT_TASKS_OR_PERIOD:
        return False
    return bool(fact.period_folded) and fact.period_folded in folded


def _skill_supported(fact: _CoverFact, folded: str) -> bool:
    key = fact.label_key or collapse_phrase(fact.label)
    return bool(key) and _key_bounded(key, folded)


def _station_countable(fact: _CoverFact) -> bool:
    if fact.kind != "station":
        return False
    if fact.has_tasks:
        return bool(fact.counted_task_folded)
    if fact.period:
        return True
    return ALLOW_STATION_WITHOUT_TASKS_OR_PERIOD


def cover_letter_reference_hits(
    text: str,
    job: Job,
    config: AppConfig,
    *,
    source_text: str = "",
    facts: list[_CoverFact] | None = None,
) -> _ReferenceDecision:
    """The only place that decides which references a letter text carries.

    Preview and generation both call this. Two hits must name two different ad
    requirements, and at least one hit must be a station from work experience.
    A station with tasks counts only when company, role, and a profile task
    stand in the text. If tasks of that station meet the ad, only those tasks
    count. A station with no tasks counts only with company, role, and the
    profile period. Two skills and no station are not enough. Education never
    arrives here. Task keys were stored on the facts; this function does not
    walk the profile. The decision is the return value. Nothing is stored on
    the function.
    """
    if facts is None:
        facts = _cover_facts(job, config, source_text)
    return _decide_references(text, facts)


def _decide_references(text: str, facts: list[_CoverFact]) -> _ReferenceDecision:
    full = _assign_cover_facts(facts)
    if not full or not text or not str(text).strip():
        return _ReferenceDecision(False, (), tuple(fact.label for fact, _root in full))
    folded = collapse_phrase(text)
    present = [
        fact
        for fact in facts
        if (fact.kind == "station" and _station_supported(fact, folded))
        or (fact.kind == "skill" and _skill_supported(fact, folded))
    ]
    found = _assign_cover_facts(present)
    found_roots = {root for _fact, root in found}
    hits = tuple(fact.label for fact, _root in found)
    missing = tuple(fact.label for fact, root in full if root not in found_roots)
    has_station = any(fact.kind == "station" for fact, _root in found)
    accepted = len(found) >= MIN_DISTINCT_COVER_HITS and has_station
    return _ReferenceDecision(accepted, hits, missing)


def _can_render(facts: list[_CoverFact]) -> bool:
    assigned = _assign_cover_facts(facts)
    if len(assigned) < MIN_DISTINCT_COVER_HITS:
        return False
    return any(_station_countable(fact) for fact, _root in assigned)


# Same station block, next letter. One slot, same idea as ``_FACTS_SLOT``.
# The third field is the casefold, so the skill filter does not fold it again.
_EXPERIENCE_SLOT: tuple[tuple, str, str] | None = None


def _experience_sentences(stations: list[_CoverFact]) -> str:
    """One block per station. Nouns and infinitives never share one list."""
    global _EXPERIENCE_SLOT
    key = _experience_key(stations)
    if _EXPERIENCE_SLOT is not None and _EXPERIENCE_SLOT[0] == key:
        return _EXPERIENCE_SLOT[1]
    parts: list[str] = []
    index = 0
    for fact in stations:
        if not _station_countable(fact):
            continue
        place = _company_bei(fact.company) if fact.company else ""
        role = _role_phrase(fact)
        period = fact.period
        nouns: list[str] = []
        verbs: list[str] = []
        for task in fact.counted_tasks:
            if not task:
                continue
            if _is_verb_phrase(task):
                verbs.append(task)
            else:
                nouns.append(task)
        block: list[str] = []
        if nouns:
            block.append(_station_with_nouns(place, period, role, nouns, index))
        else:
            block.append(_bare_station(place, period, role, index))
        if verbs:
            block.append(_verb_frame(verbs))
        parts.append(" ".join(block))
        index += 1
    text = "\n\n".join(parts)
    _EXPERIENCE_SLOT = (key, text, text.casefold())
    return text


def _english_experience_sentences(stations: list[_CoverFact]) -> str:
    """Keep the verified profile wording inside English station sentences."""
    parts: list[str] = []
    for fact in stations:
        if not _station_countable(fact):
            continue
        role = fact.title or fact.label
        station = f"At {fact.company}, I worked as {role}"
        if fact.counted_tasks:
            parts.append(f"{station}, with responsibilities including {', '.join(fact.counted_tasks)}.")
        elif fact.period:
            # Preserve the exact verified period for the downstream evidence gate.
            parts.append(f"{station} ({fact.period}).")
    return "\n\n".join(parts)


def _english_skill_sentences(skills: list[_CoverFact], experience: str) -> str:
    """Only mention additional profile labels backed by ad requirements."""
    folded = collapse_phrase(experience)
    return "\n\n".join(
        f"I have practical experience with {fact.label}."
        for fact in skills
        if fact.label and not _key_bounded(fact.label_key or collapse_phrase(fact.label), folded)
    )


# Same first sentence and the same remaining skills. The finder stops at the
# first bounded label, so a later sentence cannot change that letter.
_SKILL_SLOT: tuple[tuple, str] | None = None


def _skill_sentences(
    skills: list[_CoverFact],
    description: str = "",
    experience: str = "",
) -> str:
    """Skills that the station block does not already name."""
    global _SKILL_SLOT
    if experience and _EXPERIENCE_SLOT is not None and experience is _EXPERIENCE_SLOT[1]:
        folded_experience = _EXPERIENCE_SLOT[2]
    else:
        folded_experience = experience.casefold() if experience else ""
    pending: list[_CoverFact] = []
    for fact in skills:
        if not fact.label:
            continue
        key = fact.label_key or collapse_phrase(fact.label)
        if folded_experience and _key_bounded(key, folded_experience):
            continue
        pending.append(fact)
    if not pending or not description:
        return "" if not pending else _skill_block(pending, description, "")
    # ``lower`` keeps the same index as the ad. ``casefold`` turns „ß“ into „ss“
    # and would cut the adverbial at the wrong place, so the whole ad lost it.
    head, _dot, _rest = description.partition(".")
    head_folded = head.lower()
    if len(head_folded) == len(head) and all(
        fact.label_key and _bounded_phrase(fact.label_key, head_folded) for fact in pending
    ):
        cache_key = (head, tuple(fact.label for fact in pending))
        if _SKILL_SLOT is not None and _SKILL_SLOT[0] == cache_key:
            return _SKILL_SLOT[1]
        lowered = description.lower()
        folded = lowered if len(lowered) == len(description) else ""
        text = _skill_block(pending, description, folded)
        _SKILL_SLOT = (cache_key, text)
        return text
    lowered = description.lower()
    folded = lowered if len(lowered) == len(description) else ""
    return _skill_block(pending, description, folded)


def _try_cover_model(
    job: Job,
    config: AppConfig,
    missing: tuple[str, ...],
    *,
    attempt: int,
) -> str | None:
    """Run the optional model hook. Returns None when no model is installed.

    On this main the product path is the template. Günther ``suggest_writing``
    is a separate pipeline and is not called here, so refusals never load a
    model. A hooked model may be invoked at most twice (first draft, one retry).
    """
    global _COVER_MODEL_CALLS
    fn = _COVER_MODEL_FN
    if fn is None:
        return None
    if attempt > 1:
        return None
    _COVER_MODEL_CALLS += 1
    return fn(job, config, missing, attempt)


def _compiled_skill(label: str) -> _SkillCompiled:
    cached = _SKILL_CACHE.get(label)
    if cached is not None:
        return cached
    keys: set[str] = set()
    if label:
        keys |= _claim_keys(label)
    for part in _SKILL_SPLIT.split(label):
        part = part.strip()
        if len(part) >= 3 and not _is_glue_token(part):
            keys |= _claim_keys(part)
    compiled = _SkillCompiled(
        label,
        _is_glue_token(label) if label else True,
        (),
        (),
        frozenset(keys),
    )
    _SKILL_CACHE[label] = compiled
    return compiled


def _profile_fingerprint(
    config: AppConfig,
    job: Job | None = None,
    source_text: str = "",
) -> tuple:
    """Every input of ``_cover_facts`` and ``_decide_references``.

    Skills, software, stations, ``cv_source_text`` and an explicit
    ``source_text``, the ad title and description, the profile gate, and the
    two guard settings ``ALLOW_STATION_WITHOUT_TASKS_OR_PERIOD`` and
    ``MIN_DISTINCT_COVER_HITS``. Raw strings, not ``clean_text``.
    """
    app = getattr(config, "application", None)
    if job is None:
        ad = ("", "")
    else:
        ad = (
            str(getattr(job, "title", "") or ""),
            str(getattr(job, "description", "") or ""),
        )
    return (
        _evidence_cache_key(config),
        str(getattr(app, "cv_source_text", "") or ""),
        str(source_text or ""),
        ad,
        _profile_gate(config),
        (
            bool(ALLOW_STATION_WITHOUT_TASKS_OR_PERIOD),
            int(MIN_DISTINCT_COVER_HITS),
        ),
    )


def cover_profile_fingerprint(
    config: AppConfig,
    job: Job | None = None,
    source_text: str = "",
) -> str:
    """Hash of every input cover facts and the reference decision are built from.

    The preview stores this value for the job it rendered. Approval compares
    it with the profile and the ad it is given. Contact fields are not included.
    """
    raw = repr(_profile_fingerprint(config, job, source_text))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def cached_profile_evidence(config: AppConfig) -> _ProfileEvidence:
    """Compile mention patterns once per profile, then reuse them per job."""
    key = _evidence_cache_key(config)
    cached = _PROFILE_CACHE.get(key)
    if cached is not None:
        return cached
    quals = config.profile.qualifications
    station_map = {
        _station_key(exp): _compiled_station(exp)
        for exp in (quals.work_experience or [])
    }
    plain_keys = _plain_station_keys(quals)
    ready_pairs = tuple(
        (exp, compiled)
        for exp in (quals.work_experience or [])
        if (station_key := _station_key(exp)) in plain_keys
        and (compiled := station_map.get(station_key)) is not None
    )
    skills = tuple(_compiled_skill(clean_text(item)) for item in quals.skill_values())
    software = tuple(_compiled_skill(clean_text(item)) for item in quals.software_values())
    cover_keys: set[str] = set()
    for compiled in station_map.values():
        cover_keys |= set(compiled.title_keys)
        for phrase_keys in compiled.task_phrase_keys:
            cover_keys |= set(phrase_keys)
    for skill in (*skills, *software):
        cover_keys |= set(skill.keys)
    evidence = _ProfileEvidence(
        skills=skills,
        software=software,
        stations=station_map,
        plain_keys=plain_keys,
        ready_pairs=ready_pairs,
        cover_keys=frozenset(cover_keys),
    )
    _PROFILE_CACHE[key] = evidence
    return evidence


def evidenced_stations(
    config: AppConfig,
    *,
    source_text: str = "",
    evidence: _ProfileEvidence | None = None,
) -> list[ExperienceEntry]:
    """Confirmed, non-debt professional stations. Training rows are excluded.

    When ``ApplicationProfile.cv_source_text`` (or an explicit source) is set,
    titles/companies must also appear in that CV text — closes the desktop
    import → Anschreiben evidence gap without inventing stations.
    """
    if _debt_blocks(config) or not _section_confirmed(config, "work_experience"):
        return []
    if evidence is None:
        evidence = cached_profile_evidence(config)
    source = resolve_cover_letter_source_text(config, source_text=source_text)
    check_source = None
    if source:
        from core.cv_evidence import evidence_in_source

        check_source = evidence_in_source
    stations: list[ExperienceEntry] = []
    for exp in list(config.profile.qualifications.work_experience or []):
        key = _station_key(exp)
        if key not in evidence.plain_keys:
            continue
        if check_source is not None:
            title, company = key[0], key[1]
            if title and not check_source(title, source):
                continue
            if company and not check_source(company, source):
                continue
        stations.append(exp)
    return stations


def evidenced_skills_matching_description(config: AppConfig, description: str) -> list[str]:
    """Confirmed skills/software that hit distinct requirements in the description.

    Two labels that land on the same ad requirement (Excel and MS Excel) count
    once. The kept label is the first one in the profile.
    """
    if _debt_blocks(config):
        return []
    if not description or not str(description).strip():
        return []
    evidence = cached_profile_evidence(config)
    pool: list[_SkillCompiled] = []
    if _section_confirmed(config, "skills"):
        pool.extend(evidence.skills)
    if _section_confirmed(config, "software"):
        pool.extend(evidence.software)
    ad_keys = _ad_requirement_keys(description)
    facts: list[_CoverFact] = []
    seen: set[str] = set()
    for offset, skill in enumerate(pool):
        if not skill.label or skill.glue or skill.label in seen:
            continue
        keys = _skill_keys(skill, ad_keys)
        if not keys:
            continue
        seen.add(skill.label)
        facts.append(
            _CoverFact(
                fact_id=f"skill:{offset}:{skill.label}",
                kind="skill",
                label=skill.label,
                requirements=keys,
                score=0,
                title="",
                company="",
            )
        )
    assigned = _assign_cover_facts(_unify_requirements(facts))
    return [fact.label for fact, _root in assigned]


def _matching_stations(
    config: AppConfig, job: Job, *, source_text: str = ""
) -> list[ExperienceEntry]:
    """Best two stations that qualify against the ad.

    A station qualifies with a title hit or at least two distinct task words.
    A company-name-only score does not qualify. A single task word does not.
    """
    stations = evidenced_stations(config, source_text=source_text)
    if not stations:
        return []
    evidence = cached_profile_evidence(config)
    surface = _job_surface(job)
    ad_keys = _ad_requirement_keys(surface)
    blob = _norm(surface)
    ranked: list[tuple[int, int, ExperienceEntry]] = []
    for index, exp in enumerate(stations):
        compiled = evidence.stations.get(_station_key(exp))
        if compiled is None:
            continue
        qualifies, _keys = _station_keys(compiled, ad_keys)
        if not qualifies:
            continue
        score = _score_station(compiled, blob, ad_keys)
        ranked.append((score, -index, exp))
    ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [exp for _score, _index, exp in ranked[:2]]


def _render_template(
    job: Job,
    config: AppConfig,
    *,
    contact_claims: Any | None,
    skills_list: list[str],
    experience_sentence: str,
    language: str = "de",
) -> str:
    setting = str(config.settings.cover_letter_template)
    root = str(config.root)
    meipass = str(_meipass_dir() or "")
    path_key = (setting, root, meipass)
    if path_key in _TEMPLATE_PATH_CACHE:
        template_path = _TEMPLATE_PATH_CACHE[path_key]
    else:
        template_path = resolve_cover_letter_template(config)
        _TEMPLATE_PATH_CACHE[path_key] = template_path
    default_english = language == "en" and setting == "templates/cover_letter.txt"
    if default_english:
        template = ENGLISH_TEMPLATE
    elif template_path is not None:
        cache_key = str(template_path)
        stat = template_path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        cached = _TEMPLATE_CACHE.get(cache_key)
        if cached is not None and cached[0] == stamp:
            template = cached[1]
        else:
            template = template_path.read_text(encoding="utf-8")
            _TEMPLATE_CACHE[cache_key] = (stamp, template)
    else:
        template = ENGLISH_TEMPLATE if language == "en" else DEFAULT_TEMPLATE

    company = "" if _company_missing(job) else clean_company(job.company)
    position = clean_text(job.title)
    position_phrase = (position if language == "en" else _opening_role(position)) if position else "Position"

    claims = _resolve_writer_claims(config, contact_claims)

    mapping = {
        "job_title": strip_gender_from_title(clean_text(job.title))
        or "die ausgeschriebene Position",
        "position_phrase": position_phrase,
        "company": company,
        "company_bei": _company_bei(company) if company else company,
        "skills": ", ".join(skills_list),
        "experience_sentence": experience_sentence,
        "full_name": clean_text(config.application.full_name) or "[Ihr Name]",
        "first_name": clean_text(config.application.first_name),
        "last_name": clean_text(config.application.last_name),
        "salutation": "Dear Hiring Team" if language == "en" else "Sehr geehrte Damen und Herren",
    }
    mapping = apply_claims_to_template_mapping(mapping, claims)
    if language == "en":
        mapping["salutation"] = (
            f"Dear {claims.CONTACT_NAME}"
            if claims.CONTACT_VERIFIED and claims.CONTACT_NAME
            else "Dear Hiring Team"
        )

    class _Safe(dict):
        def __missing__(self, key: str) -> str:
            return "{" + key + "}"

    try:
        text = template.format_map(_Safe(mapping))
    except (ValueError, IndexError):
        text = (ENGLISH_TEMPLATE if language == "en" else DEFAULT_TEMPLATE).format_map(_Safe(mapping))

    text = sanitize_cover_body_for_claims(
        text,
        claims,
        applicant_name=mapping.get("full_name") or "",
    )
    return _strip_unfilled_claims(text)


def compose_cover_letter(
    job: Job,
    config: AppConfig,
    *,
    contact_claims: Any | None = None,
    source_text: str = "",
) -> CoverLetterResult:
    """Render a letter or a structured refusal. Never a placeholder letter.

    The same function is the only generation path (headless, preview, apply).
    """
    if is_demo_job(job):
        return _refusal(CoverReason.BLOCKED_DEMO)
    description = _clean_job_description(getattr(job, "description", ""))
    if not description:
        return _refusal(CoverReason.JOB_INCOMPLETE)
    # Before the template. A present description stays company_missing, not job_incomplete.
    if _company_missing(job):
        return _refusal(CoverReason.COMPANY_MISSING)
    # One ad scan, before the template and before any model hook.
    # Stopping at two facts would drop later skills the letter still has to name.
    bundle = _cover_bundle(job, config, source_text, description=description)
    facts = list(bundle.facts)
    found = available_cover_references(facts)
    shared = dict(
        found_references=found,
        missing_required=bundle.missing_required,
        stations_without_tasks=bundle.stations_without_tasks,
        description_used=description,
    )
    if not _can_render(facts):
        return _refusal(CoverReason.NO_EVIDENCE, **shared)
    assigned = _assign_cover_facts(facts)
    station_facts = [
        fact for fact, _root in assigned if fact.kind == "station" and _station_countable(fact)
    ][:2]
    skill_facts = [fact for fact, _root in assigned if fact.kind == "skill"]
    language = _ad_language(description)
    if language == "en":
        experience_sentence = _english_experience_sentences(station_facts)
        skill_block = _english_skill_sentences(skill_facts, experience_sentence)
    else:
        experience_sentence = _experience_sentences(station_facts)
        skill_block = _skill_sentences(skill_facts, description, experience_sentence)

    text = _render_template(
        job,
        config,
        contact_claims=contact_claims,
        skills_list=[skill_block] if skill_block else [],
        experience_sentence=experience_sentence,
        language=language,
    )
    greeting = _greeting_from_ad(description) if language == "de" else ""
    model_text = _try_cover_model(job, config, missing=(), attempt=0)
    if model_text is not None:
        text = _apply_greeting(_strip_unfilled_claims(model_text), greeting)
        decision = cover_letter_reference_hits(text, job, config, facts=facts)
        if not decision.accepted:
            retried = _try_cover_model(job, config, missing=decision.missing, attempt=1)
            if not retried or not str(retried).strip():
                return _refusal(CoverReason.NO_EVIDENCE, **shared)
            text = _apply_greeting(_strip_unfilled_claims(retried), greeting)
            decision = cover_letter_reference_hits(text, job, config, facts=facts)
            if not decision.accepted:
                return _refusal(CoverReason.NO_EVIDENCE, **shared)
    else:
        text = _apply_greeting(text, greeting)
        decision = cover_letter_reference_hits(text, job, config, facts=facts)
        if not decision.accepted:
            return _refusal(CoverReason.NO_EVIDENCE, **shared)
    normalized = normalize_cover_text(text)
    return CoverLetterResult(
        ok=True,
        text=normalized,
        generated_sha256=hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
        **shared,
    )


def render_cover_letter(
    job: Job,
    config: AppConfig,
    *,
    contact_claims: Any | None = None,
    source_text: str = "",
) -> str:
    """Return letter text. Refusals raise; they are not returned as a letter."""
    result = compose_cover_letter(
        job, config, contact_claims=contact_claims, source_text=source_text
    )
    if not result.ok or result.refusal is not None:
        spec = REFUSAL_REGISTRY[CoverReason.NO_EVIDENCE]
        refusal = result.refusal or CoverLetterRefusal(
            CoverReason.NO_EVIDENCE.value, spec.message_key
        )
        raise CoverLetterRefused(refusal)
    return result.text


def set_pasted_job_description(
    job: Job,
    raw: str,
    config: AppConfig,
    *,
    db: Any | None = None,
) -> CoverLetterResult:
    """Store a user-pasted ad through ``clean_text``, then run the same gate.

    There is no second generator. Callers receive the ``compose_cover_letter``
    result for the cleaned text.
    """
    job.description = _clean_job_description(raw)
    if db is not None:
        db.upsert_job(job)
    return compose_cover_letter(job, config)


def _job_shape_refusal(job: Job) -> CoverLetterResult | None:
    """Demo, empty ad, or missing company. These do not build cover facts."""
    if is_demo_job(job):
        return _refusal(CoverReason.BLOCKED_DEMO)
    if not _clean_job_description(getattr(job, "description", "")):
        return _refusal(CoverReason.JOB_INCOMPLETE)
    if _company_missing(job):
        return _refusal(CoverReason.COMPANY_MISSING)
    return None


def _save_approved_letter(
    job: Job,
    config: AppConfig,
    body: str,
    *,
    edited: bool,
    sha: str,
    description_used: str,
) -> Path:
    path = Path(config.root) / "cover_letters" / f"{job.id}.txt"
    save_cover_letter(body, path)
    meta_path = Path(config.root) / "cover_letters" / f"{job.id}.meta.json"
    meta_path.write_text(
        json.dumps(
            {
                "job_id": job.id,
                "description_used": description_used,
                "edited": edited,
                "generated_sha256": sha,
                "profile_fingerprint": cover_profile_fingerprint(config, job),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return path


def approve_cover_letter(
    job: Job,
    config: AppConfig,
    text: str | None = None,
    *,
    generated_sha256: str = "",
    profile_fingerprint: str = "",
) -> Path:
    """Persist the approved preview via ``save_cover_letter``.

    ``profile_fingerprint`` is the value the preview stored. A passed letter
    without that value raises ``ValueError`` and writes nothing; it does not
    fall back to ``compose_cover_letter``. When the value matches the profile
    and the ad given here, facts are not built again. When it differs, facts
    are built once from this profile and ``cover_letter_reference_hits`` runs
    on the text being approved. A letter that no longer meets the rule is
    refused with ``profile_changed_evidence_lost`` and nothing is written.
    ``generated_sha256`` is the hash from preview generation and is stored
    as given. Line endings and trailing whitespace are normalized before
    the edited flag is decided.
    """
    supplied = str(profile_fingerprint or "").strip()
    if text is not None and not supplied:
        logger.error(
            "approve_cover_letter refused job %s: profile fingerprint was not passed",
            getattr(job, "id", ""),
        )
        raise ValueError(
            "Freigabe mit Brieftext braucht den Profil-Fingerabdruck der Vorschau."
        )
    # A missing letter still has to be composed. The preview dialog always
    # passes the text, and that is the path that skips a second fact build.
    if text is not None:
        blocked = _job_shape_refusal(job)
        if blocked is not None:
            _raise_cover_result(blocked)
        description_used = _clean_job_description(getattr(job, "description", ""))
        if cover_profile_fingerprint(config, job) != supplied:
            bundle = _cover_bundle(job, config, description=description_used)
            facts = list(bundle.facts)
            letter = normalize_cover_text(text)
            decision = cover_letter_reference_hits(letter, job, config, facts=facts)
            if not decision.accepted:
                logger.error(
                    "approve_cover_letter refused job %s: profile_changed_evidence_lost",
                    getattr(job, "id", ""),
                )
                spec = REFUSAL_REGISTRY[CoverReason.PROFILE_CHANGED_EVIDENCE_LOST]
                raise CoverLetterRefused(
                    CoverLetterRefusal(
                        CoverReason.PROFILE_CHANGED_EVIDENCE_LOST.value,
                        spec.message_key,
                    )
                )
        sha = _require_preview_hash(job, generated_sha256)
        body, edited = _approved_body(text, "", sha)
        return _save_approved_letter(
            job,
            config,
            body,
            edited=edited,
            sha=sha,
            description_used=description_used,
        )
    result = compose_cover_letter(job, config)
    if not result.ok or result.refusal is not None:
        _raise_cover_result(result)
    sha = _require_preview_hash(job, generated_sha256)
    generated = normalize_cover_text(result.text)
    body, edited = _approved_body(text, generated, sha)
    return _save_approved_letter(
        job,
        config,
        body,
        edited=edited,
        sha=sha,
        description_used=result.description_used,
    )


