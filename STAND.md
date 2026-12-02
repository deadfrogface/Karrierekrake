# Stand – 02.12.2026
Karrierekrake – Bewerbungs- und Karrierehelfer (Python, Desktop + Android), lokales KI-Modell, Lebensläufe bleiben auf dem Gerät.
**Wo wir stehen:** Alpha 1.0-alpha. Zuletzt gearbeitet auf Zweig `wip/pr144-quicksave-20261020` (PR 144: native Pakete, Hinweise); alle lokalen Zweige (pr144-port, pr144-port2, polish, polish2, fix206, cursor/ui-rework-flows, claude/*) sind auf GitHub.
**Als Nächstes:**
- Abbrüche beim KI-Modell-Download abfangen und fortsetzen
- Jobportale robust gegen CAPTCHAs und Layout-Änderungen
- Gratis-Test mit 3 Bewerbungen
- Microsoft-Store-Eintrag vorbereiten (29,99 € Einmalkauf)

**02.12.2026 (Claude Code):** Zweige gesichtet (PR 222), Software-Check 65 → 96 % (PR Check), Download-Fortsetzen, Portal-Schutz, Gratis-Test und Store-Entwurf (PR Funktionen) – alles zur Prüfung, nichts gemergt. Offen: Cloud-KI für Lebensläufe vs. Studio-Regel (Entscheidung).

CI läuft nur nach Merge auf main; Desktop-Builds nur bei Tags oder auf Knopfdruck. Software-Check: 65 % (offen: 54 Python-Pakete ohne feste Version, sehr große Dateien, yaml.load ohne SafeLoader).

Laufender Stand für Claude und DFF Studios: `.dff/status.json` (falls vorhanden).