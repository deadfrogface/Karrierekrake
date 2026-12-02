"""Ausgelagert aus cover_letter.py (Dateigröße); cover_letter importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import re
from core.config import AppConfig, ExperienceEntry
from core.matcher import _is_glue_token, _meaningful_words, _norm, _token_in_text
from core.models import Job
from core.text_normalize import clean_text
from core.cover_letter_wording import _AD_CONTACT_RE, _CONTACT_HINT, _CONTACT_MARK, _CONTENT_TOKEN, _COVER_ALIAS_GROUPS, _HTML_TAG, _INFLECTION_TAILS, _KONTAKT_NAME, _MENTION_CACHE, _MUST_RE, _MUST_STOP, _MUST_TERM, _Mention, _PHRASE_BREAK, _READY_CACHE, _ReadyToken, _STATION_CACHE, _SURFACE_WORD, _StationCompiled, _TITLE_PART, _absorb_ready_form, _ad_forms, _boundary_pattern, _bounded_phrase, _canonical_requirement, _company_needles, _gender_canonical, _greeting_line, _is_generic_role_word, _mention_spans, _merged_spans, _ready_possible, _sentences, _sequence_in, _station_key, _surname_and_titles, _task_phrase, _title_part_tokens, collapse_phrase, phrase_in_text, phrase_pattern


def _clean_job_description(raw: str) -> str:
    """Same blank cleanup as scraped ads, plus pasted HTML remnants."""
    text = "" if raw is None else str(raw)
    text = (
        text.replace("\xa0", " ")
        .replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
    )
    text = _HTML_TAG.sub(" ", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return clean_text(text)


def _alias_id(token: str) -> str:
    """One id for a token and its gold aliases. Inflected text is stemmed first."""
    for group in _COVER_ALIAS_GROUPS:
        if token in group:
            return "alias:" + "|".join(sorted(group))
    return token


def _token_ids(token: str) -> set[str]:
    forms = {token}
    gendered = _gender_canonical(token)
    if gendered != token:
        forms.add(gendered)
    for ending in ("em", "en", "er", "es", "e", "s"):
        if len(token) - len(ending) >= 3 and token.endswith(ending):
            stem = token[: -len(ending)]
            forms.add(stem)
            stem_gender = _gender_canonical(stem)
            if stem_gender != stem:
                forms.add(stem_gender)
            break
    return {_alias_id(form) for form in forms}


def _claim_keys(text: str) -> frozenset[str]:
    """Requirement ids one profile phrase can cover.

    A longer profile phrase covers a shorter ad phrase when that ad phrase is
    a leading token sequence (``SAP Business One`` covers ``SAP``). The keys
    are those leading sequences. Built once per profile token, not per job.
    """
    tokens = [
        part
        for part in _CONTENT_TOKEN.findall(collapse_phrase(text))
        if not _is_glue_token(part)
    ]
    if not tokens:
        return frozenset()
    keys: set[str] = set()
    for length in range(1, len(tokens) + 1):
        if length == 1:
            keys |= _token_ids(tokens[0])
        else:
            keys.add(" ".join(tokens[:length]))
    return frozenset(keys)


def _ad_requirement_keys(surface: str) -> frozenset[str]:
    """Requirement ids of one ad. One pass, then set intersection with the profile.

    An all-caps token plus the following title-case words is one phrase
    (``SAP Business One``). A shorter profile token does not hit that phrase.
    Every other word stays its own requirement, including one German ending.
    Ordinary capitalized German nouns stay separate words.
    """
    keys: set[str] = set()
    sequence: list[str] = []
    pending_acronym: str | None = None
    tail: list[str] = []

    def letters(raw: str) -> str:
        return "".join(char for char in raw if char.isalpha())

    def is_acronym(raw: str) -> bool:
        word = letters(raw)
        return len(word) >= 3 and word.isupper()

    def is_title_word(raw: str) -> bool:
        word = letters(raw)
        return len(word) >= 3 and word[:1].isupper() and not word.isupper()

    def emit_token(token: str) -> None:
        keys.update(_token_ids(token))

    def flush_product() -> None:
        nonlocal pending_acronym
        if pending_acronym is None:
            return
        if tail:
            keys.add(" ".join([pending_acronym, *tail]))
        else:
            emit_token(pending_acronym)
        pending_acronym = None
        tail.clear()

    previous_end = 0
    for match in _SURFACE_WORD.finditer(surface or ""):
        if pending_acronym is not None and any(
            char in _PHRASE_BREAK for char in surface[previous_end : match.start()]
        ):
            flush_product()
        previous_end = match.end()
        raw = match.group()
        folded = raw.casefold()
        if _is_glue_token(folded):
            flush_product()
            continue
        sequence.append(folded)
        if pending_acronym is not None and is_title_word(raw):
            tail.append(folded)
            continue
        flush_product()
        if is_acronym(raw):
            pending_acronym = folded
            continue
        emit_token(folded)
    flush_product()
    for group in _COVER_ALIAS_GROUPS:
        alias = "alias:" + "|".join(sorted(group))
        for form in group:
            parts = [part for part in form.split(" ") if part and not _is_glue_token(part)]
            if _sequence_in(sequence, parts):
                keys.add(alias)
    return frozenset(keys)


def _alias_forms(token: str) -> set[str]:
    key = _norm(token)
    if not key:
        return set()
    forms = {key}
    for group in _COVER_ALIAS_GROUPS:
        if key in group:
            forms.update(group)
    return forms


def _mentioned(token: str, blob: str) -> bool:
    """True when ``token`` or one gold alias of it occurs in ``blob``."""
    if not token or not blob:
        return False
    if _token_in_text(token, blob):
        return True
    key = _norm(token)
    for form in _alias_forms(token):
        if form == key:
            continue
        if _token_in_text(form, blob) or (len(form) >= 3 and form in blob):
            return True
    return False


def _ad_contact(description: str) -> tuple[str, str]:
    """Name and role word from an Ansprechpartner line in the ad."""
    match = _AD_CONTACT_RE.search(description or "")
    if not match:
        return "", ""
    return match.group(2).strip(), match.group(1)


def _greeting_from_ad(description: str) -> str:
    """Salutation from one unambiguous contact line. Otherwise empty.

    Empty means the template keeps ``Sehr geehrte Damen und Herren``.
    The description is cleaned first. A name that still contains a tag
    character, or two different people, stays on the general salutation.
    """
    text = description or ""
    # Compose already cleaned the ad. A second pass only pays off for raw HTML.
    cleaned = _clean_job_description(text) if ("<" in text or "&" in text) else text
    folded = cleaned.casefold()
    if "ansprech" not in folded and "\nkontakt" not in folded and not folded.startswith("kontakt"):
        return ""
    people: list[tuple[str, str]] = []
    for match in _CONTACT_MARK.finditer(cleaned):
        line = match.group(1).strip()
        if "<" in line or ">" in line or "&" in line:
            return ""
        kind = "herr" if line.casefold().startswith("herr") else "frau"
        people.append((kind, line))
    for match in _KONTAKT_NAME.finditer(cleaned):
        line = match.group(1).strip()
        if "<" in line or ">" in line or "&" in line:
            return ""
        people.append(("name", line))
    if not people and "<" in cleaned and _CONTACT_HINT.search(cleaned):
        return ""
    if not people:
        return ""
    surnames = set()
    for kind, line in people:
        surname, _titles = _surname_and_titles(line if kind != "name" else line)
        if kind == "name":
            surname = line.split()[-1]
        if surname:
            surnames.add(surname.casefold())
    if len(surnames) != 1:
        return ""
    kind, line = people[0]
    if any(item[0] in {"frau", "herr"} for item in people):
        kind, line = next(item for item in people if item[0] in {"frau", "herr"})
    return _greeting_line(kind, line)


def _job_blob(job: Job) -> str:
    description = _clean_job_description(getattr(job, "description", ""))
    return _norm(f"{clean_text(job.title)} {description}")


def pick_relevant_skills(config: AppConfig, job: Job, *, limit: int = 6) -> list[str]:
    """Skills/software that appear in the JD first; never invent new ones."""
    blob = _job_blob(job)
    quals = config.profile.qualifications
    pool = list(
        dict.fromkeys(
            [
                *[clean_text(s) for s in quals.skill_values()],
                *[clean_text(s) for s in quals.software_values()],
            ]
        )
    )
    pool = [s for s in pool if s and not _is_glue_token(s)]
    hits = [
        s
        for s in pool
        if _token_in_text(s, blob)
        or any(
            _token_in_text(part, blob)
            for part in re.split(r"[,/|]", s)
            if len(part.strip()) >= 3 and not _is_glue_token(part)
        )
    ]
    if hits:
        return hits[:limit]
    return pool[: min(3, limit)]


def _mention_for(token: str) -> _Mention:
    """Compile one profile token. Later calls with the same text reuse it."""
    cached = _MENTION_CACHE.get(token)
    if cached is not None:
        return cached
    boundaries: list[re.Pattern[str]] = []
    own = _boundary_pattern(token)
    if own is not None:
        boundaries.append(own)
    key = _norm(token)
    substrings: list[str] = []
    for form in _alias_forms(token):
        if form == key:
            continue
        alias = _boundary_pattern(form)
        if alias is not None:
            boundaries.append(alias)
        if len(form) >= 3:
            substrings.append(form)
    phrase = phrase_pattern(token) if collapse_phrase(token) else None
    compiled = _Mention(tuple(boundaries), tuple(substrings), phrase)
    _MENTION_CACHE[token] = compiled
    return compiled


def _make_ready_token(token: str, *, allow_substring: bool = False) -> _ReadyToken:
    """Token forms for the fast ad check. Compiled once per token text."""
    cached = _READY_CACHE.get((token, allow_substring))
    if cached is not None:
        return cached
    forms: set[str] = set()
    phrases: list[str] = []
    needles: list[str] = []
    _absorb_ready_form(token, forms, phrases, needles, needle=False)
    for form in _alias_forms(token):
        _absorb_ready_form(form, forms, phrases, needles, needle=True)
    ready = _ReadyToken(
        token=token,
        norm=_norm(token),
        forms=frozenset(forms),
        phrases=tuple(dict.fromkeys(phrases)),
        needles=tuple(dict.fromkeys(needles)),
        allow_substring=allow_substring,
        mention=_mention_for(token),
    )
    _READY_CACHE[(token, allow_substring)] = ready
    return ready


def _specific_title_keys(title: str) -> frozenset[str]:
    """Keys of the specific role. A lone generic word such as Sachbearbeiter is empty."""
    words = [word for word in _TITLE_PART.findall(title or "") if not _is_glue_token(word)]
    specifics = [word for word in words if not _is_generic_role_word(word)]
    if not specifics:
        return frozenset()
    keys: set[str] = set()
    for word in specifics:
        keys |= _claim_keys(word)
    if len(words) >= 2:
        generic_singles: set[str] = set()
        for word in words:
            if _is_generic_role_word(word):
                generic_singles |= {key for key in _claim_keys(word) if " " not in key}
        keys |= {key for key in _claim_keys(title) if key not in generic_singles}
    return frozenset(keys)


def _compiled_station(exp: ExperienceEntry) -> _StationCompiled:
    key = _station_key(exp)
    cached = _STATION_CACHE.get(key)
    if cached is not None:
        return cached
    title = key[0]
    active = bool(title) and not _is_glue_token(title)
    part_tokens = _title_part_tokens(title)
    title_keys = _specific_title_keys(title) if active else frozenset()
    title_word_keysets = tuple(
        _claim_keys(word) for word in _meaningful_words(title, min_len=4)
    ) if active else ()
    resp_tokens = [
        word
        for resp in key[2]
        for word in _meaningful_words(resp, min_len=5)
    ]
    resp_keysets = tuple(_claim_keys(word) for word in resp_tokens)
    seen_tasks: set[str] = set()
    task_keysets: list[frozenset[str]] = []
    for word, keys in zip(resp_tokens, resp_keysets):
        norm = _norm(word)
        if not norm or norm in seen_tasks or not keys or _is_generic_role_word(word):
            continue
        seen_tasks.add(norm)
        task_keysets.append(keys)
    company = key[1]
    task_phrases = tuple(phrase for phrase in (_task_phrase(item) for item in key[2]) if phrase)
    task_phrase_keys = tuple(
        frozenset(
            key_id
            for word in _meaningful_words(phrase, min_len=5)
            if not _is_generic_role_word(word)
            for key_id in _claim_keys(word)
        )
        for phrase in task_phrases
    )
    compiled = _StationCompiled(
        title_active=active,
        title_norm=_norm(title),
        title_mention=None,
        title_words=(),
        title_part_tokens=part_tokens,
        resp_words=(),
        company_mention=None,
        title_keys=title_keys,
        task_keysets=tuple(task_keysets),
        title_word_keysets=title_word_keysets,
        resp_keysets=resp_keysets,
        company_keys=_claim_keys(company) if company else frozenset(),
        task_phrases=task_phrases,
        task_phrase_keys=task_phrase_keys,
    )
    _STATION_CACHE[key] = compiled
    return compiled


def _keys_for_token(
    token: str,
    blob: str,
    folded: str,
    *,
    allow_substring: bool = False,
    ad_forms: frozenset[str] | None = None,
    ready: _ReadyToken | None = None,
) -> set[str]:
    if ready is None:
        if not token:
            return set()
        ready = _make_ready_token(token, allow_substring=allow_substring)
    if ad_forms is None:
        ad_forms = _ad_forms(folded)
    if not _ready_possible(ready, blob, folded, ad_forms):
        return set()
    mention = ready.mention
    # Spans stay on the hit path only. A miss already returned above.
    keys = {
        key
        for start, end in _merged_spans(_mention_spans(mention, folded))
        if (key := _canonical_requirement(folded[start:end]))
    }
    if keys:
        return keys
    matched = mention.hits(blob, folded)
    if not matched and allow_substring and ready.norm and ready.norm in blob:
        matched = True
    if not matched:
        return set()
    key = _canonical_requirement(token or ready.token)
    return {key} if key else set()


def _job_surface(job: Job, description: str | None = None) -> str:
    """Title plus cleaned description, case kept for phrase grouping."""
    if description is None:
        description = _clean_job_description(getattr(job, "description", ""))
    return f"{clean_text(job.title)} {description}".strip()


def _missing_required(surface: str, covered: frozenset[str]) -> tuple[str, ...]:
    """Must-marked ad wording the profile keys do not cover.

    Only the line that carries the marker is read, so a bullet list above
    ``setzen wir voraus`` is not swept in. No second pass over the whole ad.
    """
    if not surface or _MUST_RE.search(surface) is None:
        return ()
    found: list[str] = []
    seen: set[str] = set()
    for line in surface.splitlines():
        for sentence in _sentences(line) or [line]:
            marker = _MUST_RE.search(sentence)
            if marker is None:
                continue
            before = sentence[: marker.start()]
            terms = [
                term.strip(" .,:;")
                for term in _MUST_TERM.findall(before)
                if term.strip(" .,:;").casefold() not in _MUST_STOP
            ]
            special = [term for term in terms if "-" in term or term.isupper()]
            chosen = special or (terms[-1:] if terms else [])
            for term in chosen:
                folded = term.casefold()
                if not term or folded in seen or _claim_keys(term) & covered:
                    continue
                seen.add(folded)
                found.append(term)
    return tuple(found)


def _label_in_text(label: str, text: str) -> bool:
    if not label or not text or not str(text).strip():
        return False
    if phrase_in_text(text, label):
        return True
    blob = _norm(text)
    return _mention_for(label).hits(blob, collapse_phrase(text))


def _key_bounded(key: str, folded: str) -> bool:
    """Whole-word match of an already collapsed key. No ``re.compile``."""
    if not key or not folded:
        return False
    if key in folded and _bounded_phrase(key, folded):
        return True
    if " " in key:
        return False
    for ending in _INFLECTION_TAILS:
        variant = key + ending
        if variant in folded and _bounded_phrase(variant, folded):
            return True
    return False


def _label_bounded(label: str, folded: str) -> bool:
    """Whole-word label match, including one German ending on a single word.

    No ``re.compile``. The pattern cache stays untouched on the letter check.
    """
    return _key_bounded(collapse_phrase(label), folded)


def _company_in_folded(needles: tuple[str, ...], folded: str) -> bool:
    return any(needle in folded and _bounded_phrase(needle, folded) for needle in needles)


def _company_in_text(company: str, text: str) -> bool:
    """Company match with the same word rules as a label.

    A shortened leading name counts: ``Nordmole`` still matches
    ``Nordmole Musterlogistik GmbH``.
    """
    if not company:
        return True
    if not text or not str(text).strip():
        return False
    return _company_in_folded(_company_needles(company), collapse_phrase(text))
