# Architektur – Kurzüberblick

Ausführlich: `docs/architecture/`, Ordnerübersicht in `CLAUDE.md` (Abschnitt „Struktur“), Mobile: `mobile/ARCHITECTURE.md`.

## Systemkarte und Abhängigkeitsregeln

Abhängigkeiten zeigen nur nach innen: Oberfläche → Adapter → Kern. Geprüft von `tests/test_architecture_boundaries.py`
(liest die Quellen per `ast`, zählt auch späte Importe in Funktionen; läuft mit den normalen Tests).

```
            ┌───────────────────────────── Oberfläche (Qt) ─────────────────────────────┐
            │ app/ (Einstieg, Pipeline run_pipeline, Planer-Lauf app/scheduler.py)       │
            │ desktop/ (Seiten, Widgets, Assistent, Worker, Qt-Übersetzer)               │
            └───────────────┬──────────────────────────────┬────────────────────────────┘
                            ▼                              ▼
  ┌──────────── Adapter (kein Qt, nie desktop/app) ──────────────────────────────────────────┐
  │ search/  Jobportale (BA, Indeed, Stepstone, ATS, Firmenseiten)                            │
  │ apply/   Bewerbungs-Formulare je ATS (Greenhouse, Lever, Workday, …) ──► browser/         │
  │ browser/ Playwright, Browser-Installation (install.py), Site-Pausen                       │
  │ integrations/  Mail, Kalender, OAuth, Follow-ups                                          │
  │ guenther/      lokale KI (Modelle, Download, llama.cpp/Ollama) ──► integrations (Mail)    │
  └───────────────────────────────┬──────────────────────────────────────────────────────────┘
                                  ▼
  ┌──────────── Kern core/ (kein Qt, nie desktop/app) ───────────────────────────────────────┐
  │ Lebenslauf: cv_parser*, cv_sections, cv_docpick_*, cv_intelligence (Parser deterministisch)│
  │ Bewerbungen/Archiv: database*, application_*, lifecycle*, case_pipeline                    │
  │ Dokumente/Anschreiben: documents, cover_letter*, cover_guard*, cover_quality               │
  │ Suche/Abgleich: matcher, hard_filter, geo_*, location, search_intent, deduplicator         │
  │ Lizenz/Kauf: commercial/ (Offline-Lizenz, Gratis-Test; Store nur in store_license.py)      │
  │ Datenschutz: privacy/ (Export, Löschen, Inventar), security/                               │
  │ Cloud-KI (optional, mit Einwilligung): nur cloud_ai.py                                     │
  │ Plattform ohne Qt: app_paths, legacy_migration, platform_paths, shutdown, i18n, cancel     │
  └──────────────────────────────────────────────────────────────────────────────────────────┘
```

| Regel | Test |
|---|---|
| Qt (PySide6) nur in `desktop/` und `app/` | `test_qt_only_in_the_gui` |
| `core`, `search`, `apply`, `browser`, `integrations`, `guenther` importieren nie `desktop`/`app` | `test_core_and_adapters_never_import_the_gui` |
| `core` → Adapter nur an bekannten Stellen (Liste `CORE_TO_ADAPTER`, darf nur schrumpfen) | `test_core_reaches_adapters_only_through_known_doors` |
| Adapter → Adapter nur `apply→browser`, `guenther→integrations` (Liste `ADAPTER_TO_ADAPTER`) | `test_adapters_stay_apart` |
| Lebenslauf-Parser ohne Netz, Cloud-KI, Sprachmodell | `test_cv_parser_stays_local_and_deterministic` |
| `winrt` (Store-Kauf) nur `core/commercial/store_license.py`, Cloud-SDKs nur `core/cloud_ai.py` | `test_platform_access_stays_in_its_adapter` |

**Verschoben (Systeme trennen, 12/2026), alte Pfade bleiben gültig:** `desktop.paths` → `core.app_paths`,
`desktop.legacy_migration` → `core.legacy_migration`, `desktop.services.shutdown` → `core.shutdown`,
`desktop.services.browser_install` → `browser.install`, `desktop.i18n` (+ `i18n_texts`) → `core.i18n`.
Die alten Module setzen `sys.modules[__name__]` auf das neue Modul: gleiches Objekt, gleicher Zustand,
Monkeypatches in Tests wirken weiter. Neuer Code importiert den neuen Pfad.
Qt-Teile blieben in der Oberfläche: `desktop/qt_translator.py` (Qt-Standardtexte), Beenden der QApplication meldet
`desktop.services.shutdown` per `core.shutdown.register_quit_hook` an. `core/scheduler.py` → `app/scheduler.py`.

**Altlasten `core` → Adapter: 20 → 12 → 7 (12/2026).** In den Kern verlagert, alte Pfade bleiben gültig:
`integrations.secure_tokens` → `core.secure_tokens`, `integrations.providers.{enums,migration}` →
`core.provider_{enums,migration}`, `search.remote_text` → `core.remote_text` (je `sys.modules`-Alias);
re-exportiert: `default_models_dir`/`PRODUCTION_MODEL_ID` (`core.model_paths`, aus `guenther.model_manager`),
`extract_json_object` (`core.llm_json`, aus `guenther.validation`), `ASSOCIATION_POLICY_VERSION`
(`core.email_policy`, aus `integrations.email_associate`), `iter_job_postings` (`core.schema_org`, aus `search.jsonld`).
Modellverwaltung im Kern (je `sys.modules`-Alias, Monkeypatches auf dem alten Pfad wirken weiter):
`guenther.setup_models` → `core.model_catalog`, `guenther.model_manager` → `core.model_manager`,
`guenther.model_budgets` → `core.model_budgets`, `guenther.privacy` → `core.ai_privacy`.
Offen (echter Umbau nötig): Mail-Ablauf `case_pipeline`, Anschreiben-Umformulierung
`cover_quality`, Gmail-Abmeldung in `privacy/lifecycle`, Such-Selbsttest `security/search_runtime`, `shared_contracts`.

**Neue Abhängigkeit nötig?** Kern braucht etwas aus einem Adapter → schmale Funktion/Haken im Kern, den der Adapter
oder die Oberfläche anmeldet (Beispiel `register_quit_hook`). Nie die Listen im Test erweitern, ohne das hier zu begründen.

## Aufgeteilte Module (Dateigröße < 60 KB)

Große Module sind in Teilmodule zerlegt. Das Hauptmodul importiert die ausgelagerten Namen wieder,
Aufrufer und Tests (`monkeypatch` auf dem Hauptmodul) bleiben unverändert. Funktionen, die Tests am
Hauptmodul austauschen, bleiben im Hauptmodul.

| Hauptmodul | Teilmodule |
|---|---|
| `core/cv_parser.py` | `cv_parser_sections.py` (Abschnitte, Zertifikate, Erfahrung), `cv_parser_patterns.py` (Datums-/Führerschein-Muster), `cv_parser_qualifications.py` |
| `core/cv_docpick_import.py` | `cv_docpick_models.py` (Schema-Modelle, Normalisierung), `cv_docpick_repairs.py`, `cv_docpick_schema.py` |
| `core/cover_letter.py` | `cover_letter_wording.py` (Vorlagen, Sprache), `cover_letter_ad.py` (Anzeige, Anforderungen) |
| `core/cover_guard.py` | `cover_guard_patterns.py` |
| `core/cv_llm_runtime.py` | `cv_llm_settings.py` (Modellpfade, Threads, Token-Budget) |
| `core/database.py` | `database_schema.py` (SQL-Schema), `database_store.py` (`_DatabaseStoreMixin`, Methoden von `Database`) |
| `desktop/pages/settings.py` | `settings_layout.py`, `settings_sections.py` (`_SettingsSectionsMixin`) |
| `core/i18n.py` | `core/i18n_texts/{de,en}_{1,2,3}.py` (Grundtexte; Nachträge bleiben in `i18n.py`) |

## Kauf und Gratis-Test

`core/commercial/`: signierte Offline-Lizenz (`license_file.py`), Verkaufsschalter `config/commercial_release.json`.
`trial.py`: 3 selbst abgeschickte Bewerbungen gratis – nur aktiv bei `sales_enabled`, Prüfung in `apply/manager.py` vor dem Absenden.

## Jobportale

`search/portal_html.py` → `check_empty_page`: leere Seite mit Stellenlinks = `LayoutChangedError`, Bot-Prüfung = Block.
CAPTCHAs löst Karrierekrake nie; `search/web_search_guard.py` pausiert die Quelle (`web_search_provider_captcha`), der Nutzer bekommt einen Hinweis.

## KI-Modell-Download

Einrichtung: `core/model_manager.py` (stabile `.part`, HTTP-Range, Wiederholungen).
Update-Pfad in Teilen: `core/native_model_download.py` (eine `.part`, fertige Teile per SHA-256 geprüft, offener Teil per Range fortgesetzt).
