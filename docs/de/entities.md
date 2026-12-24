# Modi, Entitäten und Automationen

[English](../en/entities.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

**Inhalt:** [Modi](#modi) · [Aktionen](#aktionen) · [Entitäten](#entitäten) ·
[Beispiel-Automationen](#beispiel-automationen)

## Modi

Mit dem **Modus** (`select.*_modus`) bestimmst du, was die Integration darf:

| Modus | Was passiert |
|---|---|
| **Automatisch** | Der Plan wird umgesetzt: laden, halten, entladen – zu den berechneten Zeiten. |
| **Nur empfehlen** | Der Plan wird berechnet und angezeigt, geschaltet wird nichts. |
| **Eigenverbrauch (kein Netzladen)** | Die Batterie lädt nur mit PV und versorgt das Haus – wie ohne Integration. |
| **Jetzt laden** | Sofort aus dem Netz laden, bis der maximale Ladestand erreicht ist. |
| **Ladung halten** | Die gespeicherte Energie bleibt in der Batterie, PV lädt weiter. |
| **Einmal günstig voll laden** | Lädt einmal im günstigsten Zeitfenster der nächsten 24 Stunden bis zum maximalen Ladestand – das Fenster ist so lang, wie Ladestand, Kapazität und Ladeleistung es brauchen. Danach geht es von selbst zurück auf *Automatisch*. |

## Aktionen

Der Plan besteht aus **Aktionen** je Viertelstunde (Sensor `sensor.*_aktion`):

| Aktion | Bedeutung |
|---|---|
| **Aus Netz laden** | Die Batterie lädt aus dem Netz, weil der Strom jetzt günstig ist. |
| **Halten** | Die Batterie gibt nichts ab und spart ihre Energie für teurere Stunden auf. PV-Strom geht weiter ins Haus, Überschuss lädt die Batterie. |
| **Entladen** | Die Batterie versorgt das Haus. |
| **PV einspeisen** | Nur mit netzdienlichem Laden: PV-Strom geht zuerst ins Netz, die Batterie wird später geladen. |

## Entitäten

| Entität | Bedeutung |
|---|---|
| `select.*_modus` | Betriebsmodus, siehe [Modi und Aktionen](#modi) |
| `sensor.*_aktion` | Aktuelle Aktion; trägt den Plan für Karte und Automationen |
| `binary_sensor.*_aus_netz_laden` | „an“, solange aus dem Netz geladen werden soll – für eigene Automationen |
| `binary_sensor.*_entladen_erlaubt` | „an“, solange die Batterie das Haus versorgen darf |
| `sensor.*_nachstes_netzladen` | Beginn des nächsten geplanten Netzladens |
| `sensor.*_ladestand_planung` | Ladestand, mit dem die Integration plant – vom Ladestand-Sensor, vom zweiten Sensor oder geschätzt (Attribut `source`) |
| `sensor.*_ziel_ladestand` | Geplanter Ladestand am Ende des nächsten Ladeblocks |
| `sensor.*_lade_schwellenpreis` | Bis zu diesem Preis lohnt sich Laden gerade – standardmäßig aus (siehe [FAQ](../../FAQ.md#was-bedeutet-der-lade-schwellenpreis)) |
| `sensor.*_aktueller_preis` | Strompreis jetzt |
| `sensor.*_kosten_gespeicherte_energie` | Was die Energie in der Batterie im Schnitt gekostet hat |
| `sensor.*_ersparnis_gesamt`, `*_heute` | Ersparnis gesamt (seit Einrichtung oder letztem Zurücksetzen, Attribut `last_reset`) und heute |
| `button.*_ersparnis_zurucksetzen` | Ersparnis ab jetzt neu zählen (z. B. nach einer geänderten Einrichtung) |
| `button.*_wirkungsgrad_neu_messen`, `*_pv_prognose_neu_abgleichen` | Wirkungsgrad-Messung bzw. PV-Prognose-Abgleich neu beginnen – passiert auch automatisch, wenn du die zugehörigen Sensoren änderst |
| `sensor.*_ersparnis_durch_gunstiges_laden`, `*_durch_pv` | Ersparnis nach Herkunft der Energie |
| `sensor.*_erwartete_ersparnis_plan` | Was der aktuelle Plan gegenüber „ohne Batterie“ spart |
| `sensor.*_gemessener_wirkungsgrad`, `*_wirkungsgrad_fur_planung` | Gemessener und verwendeter Wirkungsgrad (der zweite standardmäßig aus) |
| `sensor.*_verbrauchsprognose_24_h`, `*_pv_prognose_24_h` | Grundlage der Planung (die Verbrauchsprognose standardmäßig aus) |
| `sensor.*_pv_prognose_treffsicherheit` | Gemessene PV-Energie in % der Prognose (letzte Wochen); Attribute: gesammelte Tage, ob die Anpassung aktiv ist, Korrektur je Tagesstunde |

Der Teil `*` ist der Name deiner Instanz, z. B. `smart_battery_planner`. Sensoren, die standardmäßig aus sind,
schaltest du bei Bedarf unter *Einstellungen → Geräte & Dienste → Smart Battery Planner →* Sensor anklicken →
Zahnrad → **Aktiviert** ein (gilt für neue Einrichtungen; vorhandene Sensoren bleiben, wie sie sind).

## Beispiel-Automationen

Die Beispiele nutzen die Namen einer Instanz namens „Smart Battery Planner“. Heißt deine anders, passe den Teil
`smart_battery_planner` an – die richtigen Namen findest du unter *Einstellungen → Geräte & Dienste → Smart
Battery Planner*. `notify.notify` ersetzt du durch dein Handy, z. B. `notify.mobile_app_dein_handy`. Neue
Automation anlegen, Menü ⋮ → **In YAML bearbeiten** und einfügen.

### Nachricht, wenn aus dem Netz geladen wird

Meldet den Beginn des Netzladens mit Preis und Ziel-Ladestand.

```yaml
alias: Batterie lädt aus dem Netz
triggers:
  - trigger: state
    entity_id: binary_sensor.smart_battery_planner_aus_netz_laden
    to: "on"
actions:
  - action: notify.notify
    data:
      message: >-
        Die Batterie lädt jetzt aus dem Netz für
        {{ states('sensor.smart_battery_planner_aktueller_preis') }} €/kWh
        bis {{ states('sensor.smart_battery_planner_ziel_ladestand') }} %.
```

### Abends ankündigen, wann nachts geladen wird

Um 21 Uhr eine Nachricht, wenn in den nächsten zwölf Stunden geladen werden soll.

```yaml
alias: Netzladen ankündigen
triggers:
  - trigger: time
    at: "21:00:00"
conditions:
  - condition: template
    value_template: >-
      {% set t = states('sensor.smart_battery_planner_nachstes_netzladen') | as_datetime %}
      {{ t is not none and t < now() + timedelta(hours=12) }}
actions:
  - action: notify.notify
    data:
      message: >-
        Heute Nacht lädt die Batterie ab
        {{ as_local(states('sensor.smart_battery_planner_nachstes_netzladen') | as_datetime).strftime('%H:%M') }}
        Uhr bis {{ states('sensor.smart_battery_planner_ziel_ladestand') }} %.
```

### Steckdose vor dem Ladegerät schalten

Für Batterien ohne eigene Steuerung im Modus **„Nur empfehlen“**: Eine smarte Steckdose vor dem Ladegerät folgt
der Empfehlung.

```yaml
alias: Ladegerät nach Plan
triggers:
  - trigger: state
    entity_id: binary_sensor.smart_battery_planner_aus_netz_laden
actions:
  - action: >-
      switch.turn_{{ 'on' if is_state('binary_sensor.smart_battery_planner_aus_netz_laden', 'on') else 'off' }}
    target:
      entity_id: switch.ladegeraet
```

### Nachricht, wenn die Batterie keinen Ladestand mehr liefert

Meldet sich, wenn die Integration seit 30 Minuten ohne echten Ladestand plant – etwa weil die Batterie leer ist
und sich abgeschaltet hat oder die Cloud nicht erreichbar ist.

```yaml
alias: Batterie ohne Ladestand
triggers:
  - trigger: state
    entity_id: sensor.smart_battery_planner_ladestand_planung
    attribute: source
    to:
      - estimated
      - assumed
    for: "00:30:00"
actions:
  - action: notify.notify
    data:
      message: Die Batterie meldet seit 30 Minuten keinen Ladestand.
```

### Ersparnis des Tages melden

Kurz vor Mitternacht die Ersparnis des Tages.

```yaml
alias: Ersparnis des Tages
triggers:
  - trigger: time
    at: "23:55:00"
actions:
  - action: notify.notify
    data:
      message: >-
        Die Batterie hat heute
        {{ states('sensor.smart_battery_planner_ersparnis_heute') }} € gespart.
```

Haushaltsgeräte zur günstigsten Zeit starten: siehe [Haushaltsgeräte](appliances.md#gerät-starten-lassen).
