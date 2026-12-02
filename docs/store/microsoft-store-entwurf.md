# Microsoft Store – Eintrag (Entwurf)

Stand 02.12.2026 · **Entwurf, nichts eingereicht.** Alle Texte mit `TODO(Text)` schreibt der Nutzer final.
Einreichen, Partner-Center-Konto und Preise freigeben macht nur der Nutzer.

## Eckdaten

| Feld | Wert |
|---|---|
| Name | Karrierekrake (Name im Partner Center reservieren – vorher Markenlage in `docs/commercial/brand_evidence_2026-10-20/` prüfen) |
| Kategorie | Produktivität · Unterkategorie: keine |
| Preis | 29,99 € einmalig (siehe `docs/commercial/pricing-decision.md`) |
| Test | Gratis-Test: 3 selbst abgeschickte Bewerbungen (`core/commercial/trial.py`, nur aktiv bei `sales_enabled`) |
| Sprachen | Deutsch (Hauptsprache), Englisch |
| Märkte | Deutschland, Österreich, Schweiz (Start) |
| Altersfreigabe | IARC-Fragebogen im Partner Center ausfüllen (keine Gewalt, keine Käufe von Dritten, Netzwerkzugriff: Jobportale) |
| Datenschutz-URL | TODO: öffentliche URL der Datenschutzerklärung (`docs/privacy/`) |
| Support | TODO: Kontaktadresse (gleiche wie in `SECURITY.md`) |
| Systemanforderungen | Windows 10/11 x64, 8 GB RAM (16 GB empfohlen für die lokale KI), ca. 6 GB frei mit KI-Modell |

## Paket – offene Entscheidung

1. **Win32-Installer (.exe) einreichen** – geht seit 2021 ohne MSIX; Store verlinkt den vorhandenen Inno-Setup-Installer
   (`packaging/windows/Karrierekrake.iss`). Updates weiter über den eigenen Updater. Store kann dann **keine Bezahlung** abwickeln
   → nur als kostenloser Eintrag sinnvoll oder Kauf außerhalb des Stores (Lizenzdatei, `core/commercial/license_file.py`).
2. **MSIX** – nötig, wenn der Store den Kauf (29,99 €) und den Test abwickeln soll. Dann Lizenzprüfung über die Store-API
   (`Windows.Services.Store`) statt Lizenzdatei, eigener Updater aus. Mehr Aufwand, aber Kauf mit einem Klick.

Empfehlung für den Start: Variante 1 kostenlos mit Gratis-Test, Kauf über die eigene Seite; MSIX später.

## Texte (Entwürfe)

**Kurzbeschreibung** (max. 100 Zeichen)
TODO(Text): Bewerbungen lokal vorbereiten – Lebenslauf einlesen, Stellen finden, Anschreiben. Ohne Abo, ohne Cloud.

**Beschreibung**
TODO(Text): Karrierekrake liest deinen Lebenslauf auf deinem Rechner ein, sucht passende Stellen bei Bundesagentur,
StepStone, XING und Firmenseiten und schreibt Anschreiben mit einer lokalen KI. Dein Lebenslauf verlässt das Gerät nicht.
Abschicken tust du selbst oder nach deiner Freigabe. Sicherheitsabfragen (CAPTCHA) löst Karrierekrake nie selbst.

**Funktionen** (Stichpunkte, max. 20)
- TODO(Text): Lebenslauf (PDF/Word) lokal einlesen
- TODO(Text): Jobsuche in mehreren Portalen mit Entfernungsfilter
- TODO(Text): Anschreiben mit lokaler KI, du gibst frei
- TODO(Text): Bewerbungen verfolgen, Erinnerungen
- TODO(Text): 3 Bewerbungen gratis testen, danach einmal 29,99 €

**Suchbegriffe** (max. 7)
TODO(Text): Bewerbung, Lebenslauf, Anschreiben, Jobsuche, Karriere, Stellenangebote, KI lokal

**Neuerungen dieser Version**
TODO(Text): aus `CHANGELOG` übernehmen.

## Bilder

| Was | Format | Quelle |
|---|---|---|
| Screenshots (mind. 1, bis 10) | 1366×768 oder größer, PNG | Prüflauf mit Demo-Daten, keine echten Lebensläufe |
| Store-Logo | 300×300 PNG | `assets/brand/icons/` |
| Hero-Bild (optional) | 1920×1080 | TODO: aus Marketing-Ordner |

Keine echten Personendaten auf Screenshots (`C:\Users\…\Karrierekrake-Profil-Sicherung` nie verwenden).

## Checkliste vor dem Einreichen (Nutzer)

- [ ] Partner-Center-Konto (für Einzelpersonen laut Microsoft seit 2024 kostenlos – vorher prüfen)
- [ ] Name reserviert
- [ ] Texte final (alle `TODO(Text)` ersetzt)
- [ ] Datenschutzerklärung öffentlich erreichbar
- [ ] Installer signiert (Code-Signing) – sonst SmartScreen-Warnung
- [ ] `config/commercial_release.json`: `sales_enabled` erst setzen, wenn Kauf, AGB, Widerruf und Impressum stehen
- [ ] Altersfreigabe-Fragebogen
- [ ] Einreichen (nur der Nutzer)
