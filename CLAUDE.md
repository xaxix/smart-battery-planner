# Smart Battery Planner – Hinweise für die Arbeit am Repository

Home-Assistant-Integration (HACS), herstellerneutral. Code-Kommentare und Commits auf Englisch,
Nutzer-Kommunikation, README und CHANGELOG auf Deutsch (README mit englischer Kurzfassung).

## Entwicklung
- Tests: `pip install -r requirements_test.txt && pytest` (alle müssen grün sein).
- Lint/Format: `ruff check custom_components tests` und `ruff format custom_components tests`.
- Übersetzungen: `translations/de.json` und `en.json` vollständig halten; `strings.json` == `en.json`
  (wird von `tests/test_translations.py` geprüft).
- Keine zusätzlichen Python-Abhängigkeiten (`requirements: []`), Ressourcen schonen (Raspberry Pi).
- Code-Qualität (CodeFactor): Funktionen klein halten – zyklomatische Komplexität höchstens 15
  (`lizard custom_components tests assets -C 15 -w` ohne Treffer – CodeFactor prüft auch Tests und Skripte; keine Semikolon-Mehrfachanweisungen), keine `assert` im Integrationscode
  (`bandit -r custom_components` ohne Befund). Refactorings der Karte per Render-Vergleich prüfen.
- CI: `.github/workflows/hassfest.yml`, `hacs.yml`, `tests.yml` (ruff + pytest) – alle drei grün.

## README- und FAQ-Regeln
- Beschreiben, was die Integration tut und wie man sie nutzt – keine Listen mit „Grenzen“ oder
  Aussagen darüber, was es nicht gibt (z. B. „keine Zusatzpakete“, „nicht modelliert“).
- Nur Aussagen, die dem aktuellen Code entsprechen; keine Versionsangaben in Abschnitten.
- Keine ungeprüften Leistungs- oder Kompatibilitätsbehauptungen (z. B. Laufzeiten auf einem Pi).
- Hinweise für Nutzer als positive Tipps formulieren.

## Release-Checkliste (bei jeder neuen Version)
1. Version in `custom_components/smart_battery_planner/manifest.json` erhöhen.
2. `CHANGELOG.md`: neuen Abschnitt mit Datum und Änderungen (Neu / Geändert / Behoben) + Link unten.
3. `README.md` aktualisieren: Funktionsliste „Was sie macht“, betroffene Abschnitte, englische
   Kurzfassung, ggf. Vorschaubild `assets/card-preview.png`.
   `FAQ.md` aktualisieren: empfohlene Einstellungen je Gerät und neue häufige Fragen (Antworten aus
   Nutzer-Rückfragen dort ergänzen). Gerätebeispiele nur in der FAQ pflegen, nicht doppelt.
4. Release-Text für GitHub vorbereiten (der Nutzer legt das Release selbst an; diese Sitzung darf
   keine Releases, Tags oder Repo-Einstellungen ändern).
5. Wenn sich der Funktionsumfang geändert hat: neuen Vorschlag für die **Repo-Beschreibung**
   („About“) und ggf. Topics liefern – der Nutzer trägt sie auf GitHub ein.
6. Nach dem Release prüfen: Release veröffentlicht, Tag zeigt auf `main`, Version passt.
