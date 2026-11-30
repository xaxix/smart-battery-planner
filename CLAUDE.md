# Smart Battery Planner – Hinweise für die Arbeit am Repository

Home-Assistant-Integration (HACS), herstellerneutral. Code-Kommentare und Commits auf Englisch,
Nutzer-Kommunikation, README und CHANGELOG auf Deutsch (README mit englischer Kurzfassung).

README, FAQ, CHANGELOG, Schaubilder, Badges und Releases pflegt der Skill **`repo-docs`** aus dem
Marketplace [`xaxix/claude-skills`](https://github.com/xaxix/claude-skills) (Plugin
`repo-docs@xaxix-skills`). Bei jeder für Nutzer sichtbaren Änderung und bei jedem Release seinen
Ablauf befolgen. Ist der Skill in der Sitzung nicht geladen, dessen `SKILL.md` und `references/`
direkt aus dem Repo lesen.

## Entwicklung
- Tests: `pip install -r requirements_test.txt && pytest` (alle müssen grün sein).
- Lint/Format: `ruff check custom_components tests` und `ruff format custom_components tests`.
- Übersetzungen: `translations/de.json` und `en.json` vollständig halten; `strings.json` == `en.json`
  (wird von `tests/test_translations.py` geprüft).
- Keine zusätzlichen Python-Abhängigkeiten (`requirements: []`), Ressourcen schonen (Raspberry Pi).
- Code-Qualität (CodeFactor): Funktionen klein halten – zyklomatische Komplexität höchstens 15
  (`lizard custom_components tests assets -C 15 -w` ohne Treffer – CodeFactor prüft auch Tests und
  Skripte; keine Semikolon-Mehrfachanweisungen), keine `assert` im Integrationscode
  (`bandit -r custom_components` ohne Befund).
- Optionsformulare: Abschnitte (`section`) ohne Standardwert anlegen – das Frontend würde ihn als
  Startwert nehmen und die gespeicherten Werte darin ignorieren (Test in `tests/test_sections.py`).
- Karte (`frontend/smart-battery-planner-card.js`): neue Anzeigeoptionen standardmäßig aus; jede
  Änderung per Render-Vergleich prüfen – mit Standardkonfiguration pixelgleich zum vorherigen Stand.
- CI: `.github/workflows/hassfest.yml`, `hacs.yml`, `tests.yml` (ruff + pytest) – alle drei grün.

## repo-docs
- Sprachen: README, FAQ, CHANGELOG und Nutzer-Kommunikation auf Deutsch; README mit englischer
  Kurzfassung und englischen Schaubildern (`*-en.svg`).
- Dateien: `README.md`, `FAQ.md`, `CHANGELOG.md`, `assets/`.
- Feldnamen: `custom_components/smart_battery_planner/translations/de.json` bzw. `en.json`
  (Schritt- und Abschnittstitel ebenfalls von dort).
- Version: `custom_components/smart_battery_planner/manifest.json`.
- Prüfungen: die Befehle unter *Entwicklung* plus `check_docs.py` aus dem Skill.
- Schaubilder: `assets/make_setup_diagram.py` (Typische Installation, de + en),
  `assets/overview.svg` / `overview-en.svg` (Überblick), Icons über `assets/make_icons.py`;
  Kartenvorschau `assets/card-preview.png`.
- Gerätebeispiele mit konkreten Entitäten nur in der FAQ (Abschnitt „Empfohlene Einstellungen“).
- Releases legt der Nutzer an; diese Sitzung erstellt keine Releases, Tags und ändert keine
  Repo-Einstellungen. Release-Text mit „Nach dem Update Home Assistant neu starten.“ abschließen.
- Commits: `git -c user.name="xaxix" -c user.email="xaxix@users.noreply.github.com"`, auf `main`.
- Community: [Forumsbeitrag](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
  (Badge, Linkzeile, englische Kurzfassung, FAQ-Einleitung).
