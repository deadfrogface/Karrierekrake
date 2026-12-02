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
`tagline` (ein Satz, was das Projekt ist), `color` (#hex, **kein Blau**), `icon` (Pfad zu PNG/JPG im Repo oder `lucide:name`),
`covers` (Pfade zu Bildern im Repo), `music` (Liste: `{ "title", "path" }` für Audiodateien im Repo oder `{ "title", "url", "prompt" }` für Suno-Links).
Offene Aufgaben gehören als GitHub-Issues ins Repo (Labels: bug, feature, release-blocker, design, idee) – DFF Studios zeigt sie an.

**DFF Studios ist das Gedächtnis des Studios.** Erinnerungen, Entscheidungen, Fristen, Musik, Ideen und Projektstand liegen dort – nicht nur in diesem Repo.
- Start: Das Studio-Briefing (Regeln, Fokus, Fristen, rote Checks, Issues mit Label `claude`) kommt per Hook. Fehlt es (Hintergrund-Agent, anderes Werkzeug, Cloud), selbst holen:
  `node node_modules/electron/cli.js scripts/dff.js brief --repo=<owner/name>` und `… scripts/dff.js project <name>` im Ordner `C:\Users\Lenovo\Desktop\dff-studios` (Skill „dff-studio“).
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
- **KI-Modelle:** nur GGUF/safetensors, feste Revision, SHA-256 nach dem Download prüfen. Lebensläufe und Rechnungsdaten gehen nie an Cloud-KI.
- **Keine finalen Texte** (Store, Onboarding, Fehlermeldungen): Entwürfe mit `TODO(Text)` markieren, der Nutzer schreibt. Kein Blau, kein Lila-Verlauf, nicht Inter als Standard.
- **Echtdaten:** Tests nur gegen Testdaten, Schreiben auf Server/Live-Daten nur nach Trockenlauf, Deploy macht der Nutzer.
- **„Fertig“ heißt Beweis:** Befehl und Ausgabe der Tests im Verlauf; die Testanzahl muss > 0 sein.
- **ARCHITECTURE.md** aktuell halten; Dateien über ~60 KB aufteilen statt erweitern.
