# Smart Battery Planner – Hinweise für die Arbeit am Repository

Home-Assistant-Integration (HACS), herstellerneutral. Code-Kommentare und Commits auf Englisch,
Nutzer-Kommunikation, README und CHANGELOG auf Deutsch (README mit englischer Kurzfassung).

## Entwicklung
- Tests: `pip install -r requirements_test.txt && pytest` (alle müssen grün sein).
- Lint/Format: `ruff check custom_components tests` und `ruff format custom_components tests`.
- Übersetzungen: `translations/de.json` und `en.json` vollständig halten; `strings.json` == `en.json`
  (wird von `tests/test_translations.py` geprüft).
- Keine zusätzlichen Python-Abhängigkeiten (`requirements: []`), Ressourcen schonen (Raspberry Pi).

## Release-Checkliste (bei jeder neuen Version)
1. Version in `custom_components/smart_battery_planner/manifest.json` erhöhen.
2. `CHANGELOG.md`: neuen Abschnitt mit Datum und Änderungen (Neu / Geändert / Behoben) + Link unten.
3. `README.md` aktualisieren: Funktionsliste „Was sie macht“, betroffene Abschnitte, englische
   Kurzfassung, ggf. Vorschaubild `assets/card-preview.png`.
4. Release-Text für GitHub vorbereiten (der Nutzer legt das Release selbst an; diese Sitzung darf
   keine Releases, Tags oder Repo-Einstellungen ändern).
5. Wenn sich der Funktionsumfang geändert hat: neuen Vorschlag für die **Repo-Beschreibung**
   („About“) und ggf. Topics liefern – der Nutzer trägt sie auf GitHub ein.
6. Nach dem Release prüfen: Release veröffentlicht, Tag zeigt auf `main`, Version passt.
