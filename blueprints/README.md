# Blueprints

Automationen zum Importieren: Sie starten Haushaltsgeräte zur günstigsten Zeit, berechnet vom Smart Battery
Planner aus Strompreisen, Sonne und Batterie. Voraussetzung: Smart Battery Planner ab 1.4.0, das Gerät ist
dort angelegt (*Gerät hinzufügen*). / Import an automation that starts an appliance at the cheapest time.

| Gerät | Blueprint |
|---|---|
| **Miele** (SmartStart bzw. Startvorwahl) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fmiele.yaml) |
| **Bosch, Siemens, Neff, Gaggenau** (Home Connect) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fhome_connect.yaml) |
| **Alle anderen** – du legst selbst fest, wie dein Gerät startet | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fany_appliance.yaml) |

## Eigenen Blueprint beitragen / contribute

Der Batterieplaner berechnet, **wann** ein Gerät startet. **Wie** es startet, ist bei jedem Hersteller anders
und steht nur im Blueprint. Für einen neuen Hersteller brauchst du deshalb keine Änderung an der Integration.

1. **Ausprobieren:** Nimm zuerst *Alle anderen* und trage unter *So startet mein Gerät* deine Aktion ein.
   Klappt das zuverlässig, lohnt sich ein eigener Blueprint.
2. **Vorlage kopieren** nach `blueprints/automation/smart_battery_planner/<hersteller>.yaml`:
   - [`home_connect.yaml`](automation/smart_battery_planner/home_connect.yaml), wenn dein Gerät eine
     Verzögerung annimmt und dann selbst startet. Das ist robuster, weil Home Assistant zur Startzeit nicht
     laufen muss.
   - [`miele.yaml`](automation/smart_battery_planner/miele.yaml), wenn es zur Startzeit einen Befehl braucht.
3. **Anpassen:** `name` (beginnt mit `Smart Battery Planner: `), `description` auf Deutsch und Englisch,
   `author`, `source_url` und die Entitäten deines Herstellers.
4. **Das gehört dazu:** eine Zeitgrenze (`latest_start` oder `latest_end`), `reserve: true`, prüfen, ob das
   Gerät wirklich gestartet ist, und eine Meldung über *Bei Problemen* (`on_problem`).
5. **Sensoren erkennen lassen** (optional): ein Eintrag in
   [`appliance_profiles.py`](../custom_components/smart_battery_planner/appliance_profiles.py), dann muss
   beim Anlegen niemand Sensoren auswählen.
6. **Pull Request öffnen** und dazuschreiben, mit welchem Gerät du getestet hast. Ob der Blueprint gültig
   ist, wird automatisch geprüft (`tests/test_blueprints.py`).
