# Architektur – Kurzüberblick

Ausführlich: `docs/architecture/`, Ordnerübersicht in `CLAUDE.md` (Abschnitt „Struktur“), Mobile: `mobile/ARCHITECTURE.md`.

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
| `desktop/i18n.py` | `desktop/i18n_texts/{de,en}_{1,2}.py` (Grundtexte; Nachträge bleiben in `i18n.py`) |

## Kauf und Gratis-Test

`core/commercial/`: signierte Offline-Lizenz (`license_file.py`), Verkaufsschalter `config/commercial_release.json`.
`trial.py`: 3 selbst abgeschickte Bewerbungen gratis – nur aktiv bei `sales_enabled`, Prüfung in `apply/manager.py` vor dem Absenden.

## Jobportale

`search/portal_html.py` → `check_empty_page`: leere Seite mit Stellenlinks = `LayoutChangedError`, Bot-Prüfung = Block.
CAPTCHAs löst Karrierekrake nie; `search/web_search_guard.py` pausiert die Quelle (`web_search_provider_captcha`), der Nutzer bekommt einen Hinweis.

## KI-Modell-Download

Einrichtung: `guenther/model_manager.py` (stabile `.part`, HTTP-Range, Wiederholungen).
Update-Pfad in Teilen: `core/native_model_download.py` (eine `.part`, fertige Teile per SHA-256 geprüft, offener Teil per Range fortgesetzt).
