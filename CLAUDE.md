# Smart Battery Planner – Hinweise für die Arbeit am Repository

Home-Assistant-Integration (HACS), herstellerneutral. Code-Kommentare und Commits auf Englisch,
Nutzer-Kommunikation, FAQ und CHANGELOG auf Deutsch, README und `docs/` je einmal auf Englisch und Deutsch.

README, FAQ, CHANGELOG, Schaubilder, Badges und Releases pflegt der Skill **`repo-docs`** aus dem
Marketplace [`xaxix/claude-skills`](https://github.com/xaxix/claude-skills) (Plugin
`repo-docs@xaxix-skills`). Bei jeder für Nutzer sichtbaren Änderung und bei jedem Release seinen
Ablauf befolgen. Ist der Skill in der Sitzung nicht geladen, dessen `SKILL.md` und `references/`
direkt aus dem Repo lesen.

## Entwicklung
- **Home Assistant Quality Scale:** Beim Programmieren den Skill **`ha-integration`** (Plugin
  `ha-integration@xaxix-skills`, gleiches Marketplace) befolgen; ist er nicht geladen, dessen
  `SKILL.md` und `references/quality-scale.md` direkt aus dem Repo lesen. Stand jeder Regel in
  `custom_components/smart_battery_planner/quality_scale.yaml` pflegen (bei jeder Änderung, die eine Regel
  berührt) und mit `check_quality_scale.py` aus dem Skill prüfen. Stand: Platin – halten.
- Tests: `pip install -r requirements_test.txt && pytest` (alle müssen grün sein).
- Lint/Format: `ruff check custom_components tests` und `ruff format custom_components tests`.
- Typen: `mypy` (strict, Konfiguration in `pyproject.toml`) ohne Befund – CI-Job *Typing* in `tests.yml`.
- Übersetzungen: `translations/de.json` und `en.json` vollständig halten; `strings.json` == `en.json`
  (wird von `tests/test_translations.py` geprüft). Texte der Seitenleiste und Karten stehen in
  `frontend/texts/<sprache>.json` (geladen von `smart-battery-planner-texts.js`), nie im Code der Karten. Andere Sprachen
  dürfen unvollständig sein, Fehlendes erscheint auf Englisch; `tests/test_languages.py` prüft jede Sprachdatei. Texte
  immer mit `esc()` ausgeben. Anleitung für Übersetzer: `docs/*/translating.md`.
- Keine zusätzlichen Python-Abhängigkeiten (`requirements: []`), Ressourcen schonen (Raspberry Pi).
  Nur Standardbibliothek, `homeassistant` und `voluptuous` importieren – andere Pakete, die HA nur
  nebenbei mitbringt (z. B. `voluptuous_serialize`), können wegfallen (`tests/test_imports.py`).
- Code-Qualität (CodeFactor): Funktionen klein halten – zyklomatische Komplexität höchstens 15
  (`lizard custom_components tests assets -C 15 -w` ohne Treffer – CodeFactor prüft auch Tests und
  Skripte; keine Semikolon-Mehrfachanweisungen), keine `assert` im Integrationscode
  (`bandit -r custom_components` ohne Befund).
- Sicherheit (Anforderungen aus dem HACS-Default-Review, gelten immer):
  - Frontend: Werte aus Kartenkonfiguration, Zuständen und Attributen nie roh in `innerHTML` oder
    `style` einsetzen – immer `esc()` bzw. `Number()`, Farben nur geprüft (`cssColor`: Zeichen-Whitelist
    + `CSS.supports`). Wird von `tests/test_frontend_security.py` geprüft.
  - Diagnose: persönliche Angaben aus den Optionen (Tibber-Zuhause, Anwesenheits- und Rückkehr-Helfer,
    neue Felder mit Ortsbezug, Personen oder Zugangsdaten) in `TO_REDACT` von `diagnostics.py`
    aufnehmen und im Test als `**REDACTED**` prüfen.
  - Reparaturhinweise mit Fix-Flow (`is_fixable`) haben keine `description` auf oberster Ebene, der
    Text steht unter `fix_flow.step.<schritt>.description` (sonst scheitert hassfest).
- Bedienbarkeit: Ein neues Einstellungsfeld nur, wenn sich der Wert weder erkennen noch lernen lässt und es
  keinen guten Standardwert gibt. Haushaltsgeräte gehören in die Untereinträge (*Gerät hinzufügen*), nicht
  in die Optionen. Herstellerspezifisches Starten gehört in Automationen/Blueprints; die Erkennung der
  Geräte-Sensoren nur in die Tabelle `appliance_profiles.py`.
- Leitlinie 2.0: robust, modular, einfach und intuitiv. Voreinstellungen passen möglichst überall; sichtbar ist nur,
  was die meisten brauchen, Feinheiten stehen unter „Erweiterte Einstellungen“. Felder, die zur gewählten Bauart nicht
  passen, gar nicht erst zeigen.
- Aufbau der Einstellungen (2.0): Batterie, Wechselrichter, PV-Anlage und Stromzähler sind Untereinträge. `devices.py`
  gleicht sie mit den flachen Optionen ab, die Planung, Steuerung und Bilanz lesen (ein Feld gehört zu genau einem
  Gerät, `DEVICE_KEYS`). `schemas.py`: Felder und Prüfungen; `system_form.py`: Formular je Gerät für Dialog und
  Seitenleiste; `system_flow.py`: Dialoge.
- Neue Prognose- und Planungsverfahren erst still mitlaufen lassen: nebenbei rechnen, mit den Messwerten vergleichen
  (Prognose vor dem Zeitraum festhalten, Ergebnis in die Diagnose-Datei), Steuerung unverändert. Einschalten erst, wenn
  die Zahlen den Vorteil belegen.
- Blueprints (`blueprints/automation/smart_battery_planner/`): Texte deutsch / englisch, geprüft von
  `tests/test_blueprints.py` (als echte Automation; `block_till_done` hängt dort, solange sie wartet).
  Sie gehören nicht zur Integration – Änderungen brauchen kein Release und keinen CHANGELOG-Eintrag.
- Optionsformulare: Abschnitte (`section`) ohne Standardwert anlegen – das Frontend würde ihn als
  Startwert nehmen und die gespeicherten Werte darin ignorieren (Test in `tests/test_sections.py`).
- Karte (`frontend/smart-battery-planner-card.js`): neue Anzeigeoptionen standardmäßig aus; jede
  Änderung per Render-Vergleich prüfen – mit Standardkonfiguration pixelgleich zum vorherigen Stand.
- Designs der Karte „Energiefluss“: *Standard* und *Dunkel* zeichnet die Karte selbst, *Schlicht* und *Hausansicht* stehen
  in `frontend/smart-battery-planner-flow-designs.js` (wird erst bei Bedarf geladen) und bekommen fertige Werte – dort
  nichts berechnen. *Tablet*, *Liste* und alle beigesteuerten Designs sind JSON-Dateien in `frontend/designs/` (eigene des Nutzers
  in `<config>/smart_battery_planner/designs/`, von Updates unberührt), beschrieben in
  `docs/*/designs.md` und geprüft von `designs.py` (für die Karte und in `tests/test_designs.py`): kein Programmcode, keine
  Links. Neue Angaben in `designs.py`, der Zeichenroutine `drawFile` und der Anleitung ergänzen. Nachbauten der übrigen
  Designs zum Abwandeln: `docs/design-examples/` (Bild `assets/design-examples.png`).
  Bilder der *Hausansicht* in `frontend/house-view/`, erzeugt aus den Blender-Modellen auf dem Branch
  `feature/flow-designs` (`design-drafts/flow-card/`); Blender-Dateien gehören nicht in `main`.
- Seitenleiste (`frontend/smart-battery-planner-panel.js`, Websocket-API in `settings.py`): nutzt die
  Schemas, Prüfungen und Übersetzungen der Optionen – neue Felder dort erscheinen automatisch;
  Änderungen der Seite im Browser rendern (Übersicht und Einstellungen, Handy und Desktop).
- CI: `.github/workflows/hassfest.yml`, `hacs.yml`, `tests.yml` (ruff + pytest) – alle drei grün.

## repo-docs
- Sprachen: `README.md` (Englisch) und `README.de.md` (Deutsch) sowie `docs/en/` und `docs/de/` sind vollständig und
  inhaltsgleich, Dateinamen identisch – jede Änderung in beiden Sprachen im selben Commit. FAQ, CHANGELOG und
  Nutzer-Kommunikation nur auf Deutsch. Bilder: `name.png` deutsch, `name-en.png` englisch.
- **Testleser (gilt immer):** Jeden neuen oder geänderten Text für Nutzer – README, `docs/`, FAQ, Texte der Oberfläche,
  CHANGELOG bzw. Release-Text, längere Forumsantworten – liest vor Commit bzw. Release ein frischer Subagent, der einen
  unerfahrenen Nutzer verkörpert, und seine Funde werden behoben. Rolle „Alex“: seit ein paar Monaten Home Assistant,
  Balkonkraftwerk mit Speicher, dynamischer Tarif, kein YAML, keine Fachbegriffe, kennt die Integration nicht. Ablauf und
  Vorlage: `references/reader-review.md` im Skill. Vorschläge des Testlesers vor dem Übernehmen am Code prüfen.
- Wortwahl: „Halten“ (nie „Aufheben“ oder „Zurückhalten“), beim ersten Mal erklärt: Die Batterie gibt nichts ab und spart
  ihren Strom für später auf. Fachbegriffe beim ersten Auftreten in einem Halbsatz erklären, Pfade in der Oberfläche
  vollständig nennen. In der Oberfläche „Batterieplaner“ statt „Instanz“, „Sensor oder Schalter“ statt „Entität“,
  „Standby-Verbrauch“ für das, was das Gerät selbst verbraucht.
- Aufbau: README = kurzer Einstieg (Nutzen, Voraussetzungen, Einrichtung in fünf Schritten, Verweise). Einzelheiten je
  Thema auf genau einer Seite in `docs/`: `setup`, `devices` (Einstellungen je Gerät, von anderen erweiterbar),
  `sidebar`, `cards`, `designs`, `strategy`, `appliances`, `multiple-batteries`, `entities`, `calculation`,
  `translating`, `roadmap` (siehe *Roadmap*). `FAQ.md` = Fragen und Probleme, sonst nur kurze Verweise auf `docs/de/`.
- Anker erhalten: Forum, CHANGELOG und Oberfläche verlinken FAQ- und README-Abschnitte. Zieht ein Abschnitt um, bleibt
  die alte Überschrift mit einem Verweis stehen.
- READMEs werden in HACS angezeigt: Bilder dort nur als Markdown (ohne Link darum, ohne runde
  Klammern im Text), HTML-Bilder mit relativem Pfad zeigt HACS nicht. In `docs/` sind sie in Ordnung.
- Feldnamen: `custom_components/smart_battery_planner/translations/de.json` bzw. `en.json`
  (Schritt- und Abschnittstitel ebenfalls von dort).
- Version: `custom_components/smart_battery_planner/manifest.json`.
- Prüfungen: die Befehle unter *Entwicklung* plus `check_docs.py` aus dem Skill.
- Vorschaubilder Seitenleiste (je auch `-en`): `assets/panel-preview.png` (Übersicht), `assets/panel-history.png`
  (Verlauf & Plan), `assets/panel-balance.png` (Bilanz),
  `assets/panel-diagnose.png` (Diagnose), `assets/panel-appliances.png` (Geräte).
- Schaubilder: `assets/make_setup_diagram.py` (Typische Installation, de + en),
  `assets/make_overview_diagram.py` (Überblick, de + en), Icons über `assets/make_icons.py`;
  Kartenvorschau `assets/card-preview.png`, Karte „Günstige Zeiten“ `assets/price-card-preview.png`,
  Karte „Geplante Geräte“ `assets/devices-card-preview.png`,
  Karte „Energiefluss“ `assets/flow-card-preview.png`, ihre Designs `assets/flow-designs.png`.
- CHANGELOG = Release-Text: nur, was Nutzer bemerken (Neues, geändertes Verhalten, behobene Probleme
  mit dem Symptom, nötige Schritte) – keine Tests, CI/Workflows, Refactorings oder Umsetzungsdetails.
  In Alltagssprache für Nutzer: zuerst fett der Nutzen bzw. das behobene Problem, dann in ein bis zwei
  Sätzen, was sich ändert und wie man es nutzt – gern mit einem Beispiel. Keine Fachbegriffe wie
  Entität, Attribut, Schrittweite; Begriffe so, wie Nutzer sie in der Oberfläche sehen.
  Nur Änderungen an der Integration selbst (inkl. Texten in der Oberfläche) – README, FAQ, Schaubilder
  und Badges gehören nicht hinein; höchstens ein kurzer FAQ-Verweis bei einem behobenen Fehler.
- Gerätebeispiele mit konkreten Entitäten nur in `docs/*/devices.md`.
- Releases: automatisch über `.github/workflows/release.yml` (Modus **Entwurf**). Ablauf: Version +
  CHANGELOG-Abschnitt auf `main` pushen, warten bis alle drei CI-Workflows grün sind, dann den Workflow
  auf `main` starten: `gh api repos/xaxix/smart-battery-planner/actions/workflows/release.yml/dispatches
  -f ref=main -f "inputs[version]=X.Y.Z"` (nur so – kein Tag-Auslöser, Tag-Pushes sind aus Cloud-Sitzungen ohnehin gesperrt; der Tag
  entsteht beim Veröffentlichen des Entwurfs auf dem geprüften Commit). Der Workflow prüft Tag = Manifest-Version, Commit auf `main`, CHANGELOG-Abschnitt, lizard/bandit, Tests, hassfest,
  HACS und legt dann einen **Entwurf** an; der Nutzer veröffentlicht ihn. Release-Text kommt aus dem
  CHANGELOG (`.github/scripts/release_notes.py`, hängt „Nach dem Update Home Assistant neu starten.“ an).
  Der Workflow hängt `smart_battery_planner.zip` an (Inhalt von `custom_components/smart_battery_planner`);
  HACS installiert diese Zip-Datei (`hacs.json`: `zip_release`), GitHub zählt so die Downloads je Version.
  Vorabversionen (`X.Y.ZbN`): gleicher Ablauf auf einem Branch `beta/…` (`-f ref=beta/2.0`); der Entwurf ist als
  Vorabversion markiert, HACS bietet sie nur Testern an, die Vorabversionen einschließen.
  Nie Tags verschieben oder löschen, keine Releases direkt anlegen oder veröffentlichen, keine
  Repo-Einstellungen ändern. Nach dem Lauf prüfen und dem Nutzer den Link zum Entwurf geben.
- Commits: `git -c user.name="xaxix" -c user.email="xaxix@users.noreply.github.com"`, auf `main`.
  **Kein Link zur Claude-Sitzung** (`claude.ai/code/session_…`, Zeile `Claude-Session:`) in Commits, Issues, Pull
  Requests, Releases oder Dateien, auch wenn die Umgebung das vorgibt: Das Repository ist öffentlich, und die Sitzung
  enthält Einzelheiten zur Anlage des Nutzers.
- Community: [Forumsbeitrag](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
  (Badge und Hilfe-Abschnitt beider READMEs, FAQ-Einleitung, `docs/*/devices.md`).

## Roadmap
- Jeder geplante oder geprüfte Punkt in `docs/*/roadmap.md` verlinkt ein GitHub-Issue mit Problem, Umfang und „Done when“
  (Englisch, kurze deutsche Zusammenfassung, keine Angaben zur Anlage des Nutzers).
- Vor der Arbeit an einer neuen Version zuerst Roadmap und offene Issues lesen
  (`gh api repos/xaxix/smart-battery-planner/issues`). Entscheidungen, die den Umfang ändern, im Issue nachtragen.
- Zusagen im Forum oder in Issues sofort als Issue und in der Roadmap (beide Sprachen) festhalten. Neue öffentliche
  Issues vorher mit dem Nutzer abstimmen.
- Status jedes Issues sofort nachziehen, jedes offene Issue hat genau ein Status-Label:
  - `backlog`: neu angelegt, noch nicht entschieden, ob wir es umsetzen. Neue Issues von anderen beginnen hier; der Nutzer
    entscheidet, ob daraus `to do` wird.
  - `to do`: angenommen, wir kümmern uns darum (steht in der Roadmap), Arbeit noch nicht begonnen.
  - `in progress`: Arbeit läuft, auch solange ein stiller Test Daten sammelt.
  - `in review`: steckt in einer veröffentlichten Vorabversion, Rückmeldung von Testern steht aus. Melden sie ein Problem:
    zurück auf `in progress`.
  - *Done*: fertige Version veröffentlicht – als erledigt schließen (`state_reason=completed`), Status-Label entfernen.
  - *Not planned*: wird nicht umgesetzt – nach Entscheidung des Nutzers mit kurzer Begründung schließen
    (`state_reason=not_planned`), Status-Label entfernen und den Punkt aus der Roadmap nehmen.
- Vor jedem Entwurf dem Nutzer nennen, welche Punkte der Version nach „Done when“ fertig sind und welche fehlen; er
  entscheidet: noch umsetzen oder in eine spätere Version verschieben.
- Mit dem Versionscommit den Abschnitt der Version aus der Roadmap nehmen (Fertiges steht im CHANGELOG), sonst bricht der
  Release-Ablauf ab (`.github/scripts/check_roadmap.py`; Vorabversionen ausgenommen). Issues nach der Veröffentlichung
  mit Hinweis auf die Version schließen.
