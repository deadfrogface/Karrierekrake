# Audit: Wie kommen persönliche Daten zur Cloud-KI? (Dezember 2026)

Stand: `main` @ 9e8ee79. Nur Bestandsaufnahme – an der App wurde **nichts geändert**. Neu ist nur ein
Schutz-Test (`tests/test_cv_import_cloud_guard.py`). Was mit den Funden passiert, entscheidet der Nutzer.

**Die Regel (CLAUDE.md):** „Lebensläufe und Rechnungsdaten gehen nie an Cloud-KI“ und „Local-first: keine
kostenpflichtigen APIs, keine Cloud-KI im freien Pfad“.

## Kurz gesagt

- Es gibt **genau ein Modul**, das Daten an eine Cloud-KI schickt: `core/cloud_ai.py` (Grok, ChatGPT, Claude,
  Kimi – mit dem eigenen, bezahlten API-Schlüssel des Nutzers).
- Es wird an **zwei Stellen** benutzt: beim **Lebenslauf einlesen** und beim **Anschreiben schreiben**.
- Im Standardzustand ist beides **aus**. Es geht erst etwas raus, wenn der Nutzer Anbieter, Schlüssel, Modell
  und Aufgabe wählt und zustimmt. Das ist sauber gebaut – **widerspricht aber dem Wortlaut der Regel**: Die Regel
  sagt „nie“, der Code sagt „nur mit Zustimmung“.
- Rechnungsdaten gehen an keine KI. Die beiden anderen Meldungen des Software-Checks (`core/privacy/inventory.py`,
  `guenther/privacy.py`) sind **keine Datenwege**, nur Text bzw. eine Sperrliste.

## 1. Tabelle aller Wege

| # | Weg | Wie wird er eingeschaltet? | Was geht raus? | Hinweis / Einwilligung in der App | Bewertung gegen die Regel |
|---|---|---|---|---|---|
| A | **CV-Import über Cloud** – `core/cv_docpick_import.py:1183-1185` wählt `transport = "cloud"`, `core/cv_docpick_import.py:367-371` ruft `core.cloud_ai.chat(..., task="import")` | Standard **aus**. Nur wenn `core/cloud_ai.py:167` (`active_settings("import")`) alles findet: Anbieter + Modell + Haken „Lebenslauf einlesen“ + Zustimmung `consent_version >= CONSENT_VERSION` (`core/cloud_ai.py:26`) + Schlüssel im Schlüsselbund. Einstellungen in `cloud_ai.json` im Datenordner. **Keine** Umgebungsvariable schaltet ihn ein. | Der **gesamte Lebenslauf-Text** (Name, Adresse, Geburtsdatum, Telefon, Mail, Stationen, alles was im Dokument steht) plus Anweisungen und Antwortschema (`core/cv_docpick_import.py:317-346`). Danach ein **zweiter Aufruf** mit einzelnen Abschnitten (bis 4000 Zeichen je Feld) für vergessene Listen (`core/cv_docpick_import.py:445-469`). Nicht die Datei selbst. | Einmalig im Dialog „KI-Anbieter“ (Einstellungen → Lokale KI): Text `desktop/i18n_texts/de_2.py:510-514` nennt „Text deines Lebenslaufs“ und den Anbieter; Speichern erst mit Haken „Ich bin einverstanden.“ (`desktop/widgets/cloud_ai_dialog.py:164-166`, `:228`). **Beim Import selbst** gibt es keinen Hinweis, dass gerade die Cloud liest. | **Verstößt gegen den Wortlaut** („Lebensläufe gehen nie an Cloud-KI“). Mit Opt-in und Einwilligung datenschutzrechtlich vertretbar, aber nicht regelkonform. Zusätzlich: kostenpflichtige API (eigener Schlüssel). |
| B | **Anschreiben über Cloud** – `core/cover_quality.py:154-156` (`active_settings("cover")`), Aufruf `core/cover_quality.py:229-232` | Standard **aus**. Gleiche Bedingungen wie A, Haken „Anschreiben schreiben“. Ausgelöst wird es dann **automatisch beim Öffnen der Bewerbungs-Vorschau** (`desktop/widgets/apply_preview_dialog.py:477-481` → `:506`) – sofern zusätzlich das lokale Modell installiert ist (`core/cover_quality.py:17-24`). | Payload aus `core/cover_quality.py:90-121`: voller Name, Zielfirma/-stelle, bestätigte Profilangaben (`confirmed_profile_text`, `core/cover_guard.py:1041`: Name, Kenntnisse, Sprachen, Ausbildung, Stationen, Zertifikate, Führerschein), Stationen mit Aufgaben – die Aufgaben werden **wörtlich aus dem Lebenslauf-Text** ergänzt (`with_source_duties`, `core/cover_quality.py:143-147`) –, ein fertiger Grundentwurf, die Stellenanzeige und ggf. **Name und Rolle der Ansprechperson** beim Arbeitgeber (`core/cover_quality.py:108-109`). | Gleicher Einwilligungsdialog. Text nennt „bestätigte Profilangaben und die Stellenanzeige“. Nicht genannt: Ansprechperson (Daten eines Dritten) und wörtliche Lebenslauf-Zeilen. Kein Hinweis im Moment des Sendens; die Vorschau zeigt nur „Anschreiben wird formuliert …“. | **Grauzone / eher Verstoß:** Es sind Profil-, also Lebenslaufdaten, teils wörtlich aus dem CV. Opt-in vorhanden, Einwilligungstext unvollständig. |
| C | **Verbindung testen** – `desktop/widgets/cloud_ai_dialog.py:183` → `core/cloud_ai.py:338` (`list_models`) | Nur auf Knopfdruck im Dialog. | Nur der API-Schlüssel an den gewählten Anbieter, **keine** persönlichen Daten. | Knopf ist klar beschriftet. | Unkritisch. |
| D | **Serverseitiges Ausweichmodell bei Claude** – `core/cloud_ai.py:321-324` | Automatisch, wenn Weg A/B aktiv ist und ein Claude-Modell aus der Liste gewählt wurde. | Lehnt das Modell ab, verarbeitet Anthropic dieselbe Anfrage mit einem anderen eigenen Modell. | Nicht erwähnt. | Gleicher Empfänger, aber im Einwilligungstext nicht beschrieben. Klein. |
| E | **KI-Chat-Brücke** – `core/ai_chat_bridge.py` (Daten-Inventar `core/privacy/inventory.py:410`) | **Derzeit nirgends in der Oberfläche eingebaut** (nur `tests/test_ai_chat_bridge.py` nutzt es). | Würde einen Text mit Profil + Anzeige bauen, den der Nutzer selbst in chatgpt.com/claude.ai einfügt. Die App sendet nichts. | – | Kein automatischer Weg. Wird es eingebaut, gilt dasselbe wie für B. |
| F | **Auswerte-Skripte** – z. B. `scripts/run_docpick_round7_sealed_extract.py:132`, `scripts/run_docpick_peak_rss_gate.py:152` rufen `import_cv_docpick` | Wenn auf dem Entwickler-Rechner Weg A eingeschaltet ist, laufen auch diese Skripte über die Cloud. | Korpus-Lebensläufe (Testdaten, teils Holdout). | Keiner. | Nur Entwickler-Risiko, aber Holdout-Daten würden das Haus verlassen. |

**Kein Weg gefunden** für: Rechnungs-/Zahlungsdaten (`core/commercial/`, Paddle – keine KI), Günther-Assistent
(`guenther/ai_route.py` ist nur eine ungenutzte Regel-Tabelle; `guenther/runtime/ollama_provider.py` spricht nur
lokal), Mobile-App (Flutter, `mobile/lib` ohne KI-Anbieter), Bewerbungs-Adapter in `apply/`, andere Cloud-SDKs
(kein `openai`-, Google- oder Mistral-Paket; nur `anthropic==2.12.0` in `requirements-runtime.txt:7`).

**Logs:** `core/cloud_ai.py:367` und `:372` schreiben nur Anbieter, Aufgabe und Zeichenzahl – keinen Inhalt.
Gut so.

## 2. Die Meldungen des Software-Checks

| Datei | Was dort steht | Echter Datenweg? |
|---|---|---|
| `core/cloud_ai.py` | Der einzige Sender (Wege A–D) | **Ja** |
| `core/privacy/inventory.py:444-463` | Beschreibung der Datenklasse `cloud_ai` im Datenverzeichnis (Hostnamen als Text) | Nein – Dokumentation. Inhaltlich korrekt, nennt aber die Ansprechperson (Weg B) nicht. |
| `guenther/privacy.py:27-37` | **Sperrliste**: `assert_no_cloud_endpoint` verbietet Cloud-Adressen für Günthers lokales Modell | Nein – Schutz. Lücke: `api.x.ai` und `api.moonshot.ai` fehlen in der Liste. |

Der Check (`.dff/app-check.js:170`) sucht nur nach Hostnamen und SDK-Aufrufen. Er nennt `core/cloud_ai.py`
(der eigentliche Sender) und zwei Dateien, die nur Text bzw. eine Sperrliste enthalten. Die **Aufrufer**
(`core/cv_docpick_import.py`, `core/cover_quality.py`) findet er nicht – sie stehen oben in der Tabelle.

## 3. Was schon gut ist

- Standard ist lokal; „Nur lokal (empfohlen)“ ist die Vorauswahl (`desktop/i18n_texts/de_2.py:493`).
- Fünf Bedingungen müssen gleichzeitig stimmen (`core/cloud_ai.py:167-176`), getestet in
  `tests/test_cloud_ai.py:44-60`.
- Einwilligung ist versioniert (`CONSENT_VERSION`): Ändert sich, was rausgeht, muss neu zugestimmt werden.
- Feste HTTPS-Adressen, Schlüssel nur im Schlüsselbund, keine Inhalte im Log.
- Die Prüfung auf erfundene Angaben läuft auch bei Cloud-Antworten lokal.

## 4. Lösungsvorschläge (Entscheidung beim Nutzer)

### Option 1 – Regel durchsetzen: Cloud für den Lebenslauf ganz entfernen
CV-Import liest **immer** lokal. Haken „Lebenslauf einlesen“ im Dialog entfällt, `transport == "cloud"` in
`core/cv_docpick_import.py` fällt weg, `use_for_import` wird beim Laden ignoriert. Anschreiben bleibt optional
in der Cloud (oder siehe Option 3).
- **Pro:** Passt wörtlich zur Regel. Einfach zu testen (Schutz-Test kann dann „nie, egal welche Einstellung“
  prüfen).
- **Contra:** Nutzer mit schwachen Rechnern verlieren den schnellen Import. Bestehende Einstellungen müssen
  stillschweigend auf lokal zurückfallen (Hinweistext nötig, `TODO(Text)`).

### Option 2 – Regel anpassen: Cloud nur mit ausdrücklicher Einwilligung **pro Vorgang**
Die Regel in CLAUDE.md wird zu „nur nach ausdrücklicher Einwilligung“. Zusätzlich zur Einstellung kommt vor
**jedem** Import bzw. jedem Anschreiben eine kurze Rückfrage („Dieser Lebenslauf wird an … gesendet. Fortfahren?“),
der Einwilligungstext nennt auch Ansprechperson, wörtliche CV-Zeilen und das Claude-Ausweichmodell
(`CONSENT_VERSION` auf 2), und die Vorschau startet das Cloud-Anschreiben nicht mehr automatisch.
- **Pro:** Funktion bleibt, Nutzer sieht jedes Mal, was passiert. DSGVO-freundlich.
- **Contra:** Die Regel wird aufgeweicht; Rechtsprüfung (P32, Drittland) bleibt nötig. Mehr Klicks.

### Option 3 – Alles Cloud-KI auslagern
`core/cloud_ai.py` aus der Standard-Ausgabe entfernen (kein `anthropic`-Paket mehr im Installer) und höchstens
als getrennt aktivierbares Zusatzmodul anbieten – oder nur noch den Weg „Text kopieren, selbst im Browser
einfügen“ (`core/ai_chat_bridge.py`) nutzen, bei dem die App selbst nichts sendet.
- **Pro:** „Local-first“ und „keine kostenpflichtigen APIs“ sind ohne Ausnahme erfüllt; kleinere Angriffsfläche.
- **Contra:** Größter Umbau; Funktion für Cloud-Nutzer deutlich unbequemer.

**Unabhängig von der Wahl (klein, ohne Risiko):** `api.x.ai` und `api.moonshot.ai` in die Sperrliste
`guenther/privacy.py` aufnehmen; Datenverzeichnis-Eintrag `cloud_ai` um die Ansprechperson ergänzen.

## 5. Nebenbefund (nicht Teil dieses Audits)

CLAUDE.md sagt „CV-Parsing ist deterministisch … keine LLM-Abhängigkeit im Parser“. Der produktive Import
(`core/cv_docpick_import.py:1094`, `import_cv_docpick`) liest aber über ein **lokales** Sprachmodell (Qwen).
Das ist lokal und damit kein Cloud-Problem, aber Regel und Code passen nicht zusammen – bitte klären.

## 6. Beweis

Schutz-Test `tests/test_cv_import_cloud_guard.py`: frischer Datenordner, Schlüssel im (falschen) Schlüsselbund
vorhanden, `core.cloud_ai.chat` und alle HTTP-/SDK-Helfer schlagen bei Aufruf fehl. Geprüft: Standardzustand
sowie drei halbe Einrichtungen (nur Anschreiben angehakt / ohne Zustimmung / ohne Modell) – der Import bleibt
jedes Mal lokal (`llm_transport == "inprocess"`). Gegenprobe: Mit vollständiger Einrichtung schlägt der Test
wie gewollt fehl („darf im Standardzustand nicht an die Cloud: core.cloud_ai.chat aufgerufen“).
