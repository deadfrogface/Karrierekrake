# Karrierekrake

## DFF Studios Status (Pflicht am Ende jeder Sitzung)

Dieses Repo erscheint in **DFF Studios** als Projekt-Steckbrief. Die App liest `.dff/status.json` aus dem Standard-Branch.
Bevor du eine Sitzung beendest oder pushst, aktualisiere `.dff/status.json` und committe sie mit dem übrigen Stand (kein eigener Commit):
- `now`: ein Satz, woran gerade gearbeitet wird (das sieht der Nutzer zuerst).
- `log`: neuen Eintrag **oben** einfügen (`date` = YYYY-MM-DD, `summary` = ein Satz, was erledigt wurde, `by` = "Claude Code"); höchstens 20 Einträge behalten.
- `next`: die nächsten 1–5 Schritte. `blockers`: was ohne den Nutzer nicht weitergeht (leer lassen, wenn nichts).
- `stage` nur ändern, wenn sich der Entwicklungsstand wirklich geändert hat; `version` bei Releases anpassen.
- `updated`: jetzt (ISO-Zeit).

Gültige Werte für `stage`: Idee, Prototyp, In Arbeit, Alpha, Beta, Release-reif, Veröffentlicht, Wartung, Pausiert, Archiv.
Pflichtfelder: `project`, `stage`, `updated`, `now`, `log`. Optional: `version`, `next`, `blockers`,
`tagline` (ein Satz, was das Projekt ist), `color` (#hex, die Farbe des Projekts), `icon` (Pfad zu PNG/JPG im Repo oder `lucide:name`),
`covers` (Pfade zu Bildern im Repo), `music` (Liste: `{ "title", "path" }` für Audiodateien im Repo oder `{ "title", "url", "prompt" }` für Suno-Links).
Offene Aufgaben gehören als GitHub-Issues ins Repo (Labels: bug, feature, release-blocker, design, idee) – DFF Studios zeigt sie an.

**DFF Studios ist das Gedächtnis des Studios.** Erinnerungen, Entscheidungen, Fristen, Musik, Ideen und Projektstand liegen dort – nicht nur in diesem Repo.
- Start: Das Studio-Briefing (Regeln, Fokus, Fristen, rote Checks, Issues mit Label `claude`) kommt per Hook. Fehlt es (Hintergrund-Agent, anderes Werkzeug, Cloud), selbst holen:
  `node node_modules/electron/cli.js scripts/dff.js brief --repo=<owner/name>` und `… scripts/dff.js project <name>` im Ordner `%USERPROFILE%\Desktop\dff-studios` (Skill „dff-studio“).
- Was dort steht, hat Vorrang vor eigenen Annahmen. Nichts neu entscheiden, was dort schon entschieden ist.
- Unterwegs: Größere Ergebnisse als Neuigkeit eintragen (`… scripts/dff.js news "<Projekt>: <kurz>" --project=<id>`); neue Entscheidungen, Risiken und Blocker in `.dff/status.json`.
- Studio-Daten nur über die DFF-CLI ändern, Schreiben erst mit `--dry`, Buchungen (`books`) nie.
Issues mit Label `claude` sind vom Nutzer für dich vorgemerkt – zuerst erledigen. Erledigte Issues im Commit mit „Closes #n“ schließen, dann sieht DFF Studios es sofort.
GitHub-Actions sparen (privat: 2.000 Min./Monat, Windows ×2, macOS ×10): Doku-/Status-Commits mit `[skip ci]`, keine Workflows auf jeden Push/PR, teure Builds nur auf Knopfdruck oder Tag.

## Software-Check (Playbook „Fixing AI Slop in normaler Software“) – Pflicht

DFF Studios zeigt den Software-Check im Projekt an. Vor jedem Push: `node .dff/app-check.js . --write` ausführen und
`.dff/app-check.json` mitcommitten. Keine neuen ✖ einführen; bestehende nur nach Absprache angehen.
- **Plan zuerst** bei Auth, Steuer-/Rechnungslogik, personenbezogenen Daten (Lebensläufe) und Migrationen; danach Review in frischem Kontext.
- **Server prüft, Client zeigt:** jeder Endpunkt authentifiziert und autorisiert selbst (Test: ohne Token 401, fremde ID 403).
- **Schlüssel nie im Repo, Renderer oder APK**; Keystores, `.env`, Zugangsdaten nie lesen oder committen.
- **Electron:** `contextIsolation: true`, `sandbox: true`, `nodeIntegration: false`, CSP, `will-navigate` und `setWindowOpenHandler` sperren, `shell.openExternal` nur mit Allowlist.
- **Kein `innerHTML` mit Nutzer- oder KI-Text**, kein `eval`, kein `shell=True`, TLS-Prüfung nie abschalten.
- **Neue Pakete** nur mit fester Version, mindestens zwei Wochen alt, nachweislich vorhanden, Begründung im Commit.
- **KI-Modelle:** nur GGUF/safetensors, feste Revision, SHA-256 nach dem Download prüfen. Rechnungsdaten gehen nie an Cloud-KI. Lebensläufe/Anschreiben nur, wenn der Nutzer selbst eine Cloud-KI seiner Wahl mit eigenem Schlüssel angebunden und eingewilligt hat (Standard: aus).
- **Keine finalen Texte** (Store, Onboarding, Fehlermeldungen): Entwürfe mit `TODO(Text)` markieren, der Nutzer schreibt. Eigener Look statt Vibe-Code-Standard (kein Lila-Verlauf, nicht Inter als Standard); bestehende Projektfarben bleiben.
- **Echtdaten:** Tests nur gegen Testdaten, Schreiben auf Server/Live-Daten nur nach Trockenlauf, Deploy macht der Nutzer.
- **„Fertig“ heißt Beweis:** Befehl und Ausgabe der Tests im Verlauf; die Testanzahl muss > 0 sein.
- **ARCHITECTURE.md** aktuell halten; Dateien über ~60 KB aufteilen statt erweitern.

## Projekt-Hinweise (aus claude/claude-code-setup übernommen)

Lokale Desktop-App (PySide6, Python 3.11+) für Jobsuche und Bewerbungen. Windows ist das Hauptziel, macOS/Linux werden ebenfalls gebaut.
Branch-Regeln: siehe @AGENTS.md (immer frisch von `origin/main` abzweigen, keine gemergten Branches weiterverwenden).

### Leitlinien (nicht verhandelbar)

- **Local-first:** kein eigener Server, keine kostenpflichtigen APIs von uns. Cloud-KI ist ein bewusstes Opt-in: wer will, bindet seine eigene an (lokal bleibt der Standard). Geo über lokale DE/AT/CH-GeoNames, nicht Google Maps.
- **Kein Google-Zwang:** Gmail/Kalender optional; der Verbinden-Button bleibt. Keinen eigenen Kalender bauen.
- **Standardbrowser des Nutzers** verwenden (Firefox/Edge ok), Chrome nicht erzwingen.
- **Sicherheit:** Dry-Run standardmäßig an; bei CAPTCHA/2FA/Review vor dem Absenden stoppen; unbekannte ATS nie blind absenden.
- **CV-Import:** Sprachmodell (lokal Qwen oder angebundene Cloud-KI) nur dort, wo es nachweislich besser ist; sonst deterministisch. Der Regel-Parser (`core/cv_parser*`) selbst bleibt ohne Netz und ohne Sprachmodell.
- **Stabilität vor Features:** keine Freezes (lange Arbeit in QThread/Workern, nie im UI-Thread), keine Abstürze bei Modell-Downloads oder Login.
- UI-Texte auf Deutsch, für Laien verständlich.

### Struktur

| Ordner | Inhalt |
|---|---|
| `app/`, `desktop/` | Einstieg, Qt-UI (`pages/`, `widgets/`, `viewmodels/`, `wizard/`, `services/`) |
| `core/` | Domänenlogik: CV-Parser, Matcher, DB, Geo, Updates, Modell-Download |
| `search/` | Jobquellen (Bundesagentur, Indeed, ATS, Firmenseiten) |
| `apply/` | ATS-Formular-Adapter (Greenhouse, Lever, Workday, …) |
| `browser/` | Playwright-Browserverwaltung, Site-Pausen |
| `integrations/` | Mail/Kalender (Gmail, Outlook, iCloud, CalDAV), OAuth, Follow-ups |
| `guenther/` | Optionaler lokaler KI-Assistent „Günther“ |
| `mobile/`, `contracts/` | Mobile Apps + gemeinsame JSON-Schemas |
| `scripts/` | CI, Packaging, Benchmarks, Korpus-Auswertung |
| `tests/` | pytest; Holdout-/Blind-Korpora liegen als Zips/Ordner hier |
| `docs/` | Architektur, ADRs, Audits |

### Befehle

```bash
# Setup (Linux/macOS): bash .cursor/install.sh   ·   Windows: setup.bat
source .venv/bin/activate            # Windows: .venv\Scripts\activate
QT_QPA_PLATFORM=offscreen python -m pytest -q -m "not network" tests/test_<bereich>*.py   # gezielt testen
python scripts/run_cv_corpus.py && python scripts/run_cv_sollwerte_corpus.py         # CV-Korpus
python scripts/privacy_scan.py       # muss vor jedem PR grün sein
ruff check <geänderte Dateien>
```

- Die volle Suite ist groß (CI shardet sie 6-fach). Lokal nur betroffene Tests laufen lassen, nicht alles.
- `network`-markierte Tests sind optional und laufen nicht in CI.
- Holdout-/Blind-Daten (`tests/*holdout*`, `*_PHASE_B_SOLUTIONS*`) **nie** zum Tunen des Parsers verwenden; nur zum Auswerten.

### Arbeitsweise

- Vor Behauptungen wie „behoben“ oder „läuft“: Test/Befehl ausführen und Ergebnis zeigen.
- Kleine, fokussierte PRs; Diff gegen `main` darf nur beabsichtigte Änderungen enthalten.
- Keine Secrets/Tokens committen (gitleaks + privacy_scan laufen in CI).

### Kosten-Regeln (Claude-Nutzung und GitHub-Minuten, aus PR 221)

- **Gesammelt pushen:** erst lokal fertig machen und testen, dann ein Push mit allen Änderungen.
- **Zuerst lokal testen.** GitHub nur für das, was lokal nicht geht (Windows-Build, macOS, Android/iOS).
- **CI:** läuft nur nach Merge auf main; Desktop-Builds nur bei Tags oder auf Knopfdruck (Studio-Entscheidung).
- **Nicht auf CI warten oder pollen.** Keine Agenten-Schwärme, Screenshots nur auf Wunsch, Antworten kurz (Deutsch).
- **Release-Fokus:** nur Muss-Punkte bis zum Release; Ideen als Notiz, nicht sofort umsetzen.
