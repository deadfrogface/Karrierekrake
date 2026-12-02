# 🧪 Testabdeckung: Was decken unsere Tests ab?

Gemessen am 23.11.2026, Stand `cursor/presentation-feedback-d85b`. Dafür lief die komplette Testsuite einmal lokal unter
Linux mit `pytest-cov` (10.697 Tests). Diese Messung läuft nicht in der CI; sie ist eine Momentaufnahme als Antwort
auf die Frage aus der Präsentation.

## Kurzantwort

- **80,9 % aller Programmzeilen** (Anweisungen) werden von den Tests ausgeführt: 40.870 von 50.518.
- **Vollständig ist das nicht – und soll es auch nicht sein.** Was fehlt, sind vor allem Teile, die echte Hardware,
  echte Konten oder das echte Internet brauchen (lokales KI-Modell, Browser-Automatisierung, Installer/Updates,
  Anmeldung bei Google/Microsoft). Die prüft die CI an anderer Stelle mit gebauten Paketen.
- **Die Kernlogik liegt bei 82–95 %**: Abgleich, Faktenprüfung, Datenbank, Datenschutz, Sicherheit, Lizenz.

## Abdeckung je Bereich

| Bereich | Anweisungen | Abdeckung |
|---|---:|---:|
| `core` (Abgleich, Anschreiben, Datenbank, Import) | 16.904 | 82,4 % |
| `core/security` | 603 | 88,1 % |
| `core/commercial` (Lizenz) | 613 | 87,1 % |
| `core/privacy` (Löschen, Export) | 807 | 83,9 % |
| `core/contacts` | 1.109 | 83,4 % |
| `desktop/viewmodels` | 353 | 95,2 % |
| `desktop/design_system` | 1.311 | 91,3 % |
| `desktop/widgets` | 4.603 | 86,1 % |
| `desktop/wizard` | 446 | 86,8 % |
| `desktop/pages` | 5.874 | 81,3 % |
| `desktop/services` | 1.618 | 82,2 % |
| `desktop` (Hauptfenster, Start, Infobereich) | 2.984 | 62,0 % |
| `integrations` (Mail, Kalender, Antworten) | 4.087 | 84,5 % |
| `integrations/calendar` | 926 | 73,2 % |
| `integrations/mail` | 701 | 71,6 % |
| `integrations/providers` | 389 | 67,4 % |
| `search` (Jobquellen) | 1.559 | 83,1 % |
| `guenther` (KI-Schicht) | 1.781 | 78,8 % |
| `guenther/intelligence` | 1.479 | 85,8 % |
| `guenther/runtime` (lokales Modell) | 436 | 55,0 % |
| `apply` (Bewerbungsformulare) | 1.215 | 67,3 % |
| `app` (Suchablauf) | 424 | 80,4 % |
| `browser` (Browser-Automatisierung) | 194 | 47,4 % |

## Wo die Lücken sind – und warum

| Datei | Abdeckung | Grund |
|---|---:|---|
| `core/cv_metrics.py` | 0 % | Mess-Hilfen für Benchmarks, nicht im Produktablauf |
| `desktop/app.py` | 23 % | Programmstart (Einzelinstanz, Fenster, Logging); läuft im **EXE-Smoke-Test** der CI |
| `guenther/runtime/llama_cpp_provider.py` | 24 % | braucht das echte 2-GB-Modell; geprüft im Paket-Test **package-model-setup** |
| `browser/browser_manager.py` | 32 % | startet echtes Chromium; geprüft im **Windows-Smoke** |
| `integrations/calendar/caldav/dav.py` | 39 % | echter CalDAV-Server nötig (Tests nutzen Radicale nur teilweise) |
| `desktop/package_selfcheck.py` | 50 % | läuft nur im gebauten Paket (CI: Paket-Selbsttests) |
| `search/bundesagentur.py` | 50 % | Netzwerkpfade; echte Abfragen laufen im Workflow **Live sources** (manuell/zeitgesteuert) |
| `core/native_update_install.py` | 54 % | echte Update-Installation; CI-Upgrade-Test mit dem letzten Release |
| `desktop/main_window.py` | 61 % | Hauptfenster: Teile nur im echten Programm (Infobereich, Schließen) |

## Was die GitHub-Workflows prüfen

| Workflow | Was er prüft | Wann |
|---|---|---|
| **CI → unit-tests-shard** | die komplette Testsuite auf Windows, in 6 Teilen; ohne Netz-Tests und ohne Lebenslauf-Korpus | Push auf `main`, jeder PR |
| **CI → cv-regression** | Lebenslauf-Korpus (DE/EN-Testlebensläufe gegen Sollwerte) | Push, PR |
| **CI → security** | pip-audit, OSV, Bandit, Gitleaks, Datenschutz-Scan, Angriffs-Tests | Push, PR |
| **CI → linux-pytest / linux-real-systemd** | Zeitplan, Modell-Download, Geräteprüfung unter Linux; echter systemd-Timer | Push, PR |
| **CI → database-migration-tests, lifecycle-e2e** | alte Datenbanken, Bewerbungsablauf von Anfang bis Ende | Push, PR |
| **Windows Smoke** | gebaute EXE starten, Installer, Qt-Oberfläche | Push, PR |
| **Desktop platforms** | Pakete für macOS und Linux bauen und starten | Push, PR |
| **Live sources** | echte Jobquellen erreichbar und lesbar | von Hand / Zeitplan |

## Einordnung

- **80 % ist für eine Desktop-App mit KI, Browser und Installer ein guter Wert.** 100 % wären nur mit Nachbauten von
  Hardware, Konten und Websites erreichbar; diese Tests würden mehr das Nachgebaute prüfen als das Programm.
- **Lohnende nächste Schritte** (nach Nutzen):
  1. `search/bundesagentur.py` (50 %): Antworten der Bundesagentur als feste Testdaten, damit Fehlerfälle
     (Seiten, Zeitüberschreitung, leere Treffer) ohne Netz geprüft werden.
  2. `apply/` (67 %): mehr Formular-Beispiele für die Bewerbungsformulare.
  3. `integrations/mail` (72 %): Postfach-Fehlerfälle (Anmeldung abgelaufen, Server nicht erreichbar).
- **Hinweis:** Gemessen unter Linux. Reine Windows-Pfade (z. B. Autostart, Windows-Anmeldeinformationen) zählen hier
  als „nicht ausgeführt“, obwohl die Windows-Läufe der CI sie testen.
