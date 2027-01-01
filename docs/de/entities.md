# Modi, Entitäten und Automationen

[English](../en/entities.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

**Inhalt:** [Modi](#modi) · [Aktionen](#aktionen) · [Entitäten](#entitäten) ·
[Beispiel-Automationen](#beispiel-automationen)

## Modi

**Modus und Aktion – was ist der Unterschied?** Den *Modus* stellst du ein: Er sagt, was der Planer darf. Die *Aktion*
zeigt der Planer an: Sie sagt, was die Batterie gerade tun soll. Normal ist der Modus **Automatisch**, damit läuft alles
von selbst.

Den Modus änderst du in der Seitenleiste unter *Batterieplaner → Übersicht → Kachel Modus*.

| Modus | Was passiert | Wie lange |
|---|---|---|
| **Automatisch** | Der Plan wird umgesetzt: laden, halten, entladen – zu den berechneten Zeiten. | bis du umstellst |
| **Nur empfehlen** | Der Plan wird berechnet und angezeigt, geschaltet wird nichts. | bis du umstellst |
| **Eigenverbrauch (kein Netzladen)** | Die Batterie lädt nur mit Solarstrom und versorgt das Haus, wie ohne Planer. | bis du umstellst |
| **Jetzt laden** | Die Batterie lädt sofort aus dem Netz. Ist sie voll, hält sie den Strom. | bis du umstellst – danach wieder *Automatisch* wählen |
| **Ladung halten** | Der Strom bleibt in der Batterie, Solarstrom lädt sie weiter. | bis du umstellst |
| **Einmal günstig voll laden** | Die Batterie lädt in der günstigsten Zeit der nächsten 24 Stunden einmal voll. | geht danach von selbst auf *Automatisch* |

## Aktionen

Der Plan legt für jede Viertelstunde eine **Aktion** fest:

| Aktion | Bedeutung |
|---|---|
| **Aus Netz laden** | Die Batterie lädt aus dem Netz, weil der Strom jetzt günstig ist. |
| **Halten** | Die Batterie gibt nichts ab und spart ihren Strom für teurere Stunden auf. Solarstrom geht weiter ins Haus, der Überschuss lädt die Batterie. |
| **Entladen** | Die Batterie versorgt das Haus. |
| **PV einspeisen** | Solarstrom geht zuerst ins Netz, die Batterie lädt später. Gibt es nur mit [netzdienlichem PV-Laden](strategy.md#netzdienliches-pv-laden) oder wenn sich deine [Einspeisevergütung im Laufe des Tages ändert](strategy.md#wechselnde-einspeisevergütung). |

## Entitäten

*Entitäten* sind die Sensoren, Schalter und Knöpfe, die der Planer in Home Assistant anlegt. Du findest sie unter
*Einstellungen → Geräte & Dienste → Smart Battery Planner*. Brauchst du sie nur zum Nachsehen, genügt die Seitenleiste.

Die mittlere Spalte ist für eigene Automationen: Das `*` steht für den Namen deines Batterieplaners, meist
`smart_battery_planner`.

| Name | Kennung | Bedeutung |
|---|---|---|
| **Modus** | `select.*_modus` | Was der Planer darf, siehe [Modi](#modi) |
| **Aktion** | `sensor.*_aktion` | Was die Batterie gerade tun soll. Diesen Sensor wählst du auch in den Karten aus. |
| **Aus Netz laden** | `binary_sensor.*_aus_netz_laden` | „an“, solange aus dem Netz geladen werden soll |
| **Entladen erlaubt** | `binary_sensor.*_entladen_erlaubt` | „an“, solange die Batterie das Haus versorgen darf |
| **Lange Abwesenheit** | `binary_sensor.*_lange_abwesenheit` | „an“, solange der Planer wegen langer Abwesenheit nur mit der Grundlast rechnet, also dem Strom, den dein Haus immer braucht. Gibt es nur, wenn du eine [Anwesenheit](setup.md#anwesenheit-und-urlaub) eingestellt hast. |
| **Nächstes Netzladen** | `sensor.*_nachstes_netzladen` | Wann das nächste geplante Laden aus dem Netz beginnt |
| **Ladestand (Planung)** | `sensor.*_ladestand_planung` | Wie voll die Batterie jetzt ist, so wie der Planer es verwendet. Fehlt der Messwert, ist er geschätzt. |
| **Ziel-Ladestand** | `sensor.*_ziel_ladestand` | Wie voll die Batterie nach dem nächsten geplanten Laden sein soll |
| **Lade-Schwellenpreis** ○ | `sensor.*_lade_schwellenpreis` | Bis zu diesem Preis lohnt sich Laden gerade, siehe [FAQ](../../FAQ.md#was-bedeutet-der-lade-schwellenpreis) |
| **Aktueller Preis** | `sensor.*_aktueller_preis` | Strompreis jetzt |
| **Aktuelle Einspeisevergütung** | `sensor.*_aktuelle_einspeisevergutung` | Was du gerade für eine kWh Solarstrom bekommst, die du ins Netz abgibst. Gibt es nur, wenn sich der Betrag [im Laufe des Tages ändert](strategy.md#wechselnde-einspeisevergütung). |
| **Freie Leistung für das Auto** | `sensor.*_freie_leistung_fur_das_auto`, `*_l1`, `*_l2`, `*_l3` | Wie viel Watt das Auto gerade zusätzlich laden darf. Gibt es nur mit einer [Grenze für den Netzbezug](devices.md#freie-leistung-für-das-auto). |
| **Kosten gespeicherte Energie** | `sensor.*_kosten_gespeicherte_energie` | Was eine kWh kostet, die du jetzt aus der Batterie nimmst |
| **Ersparnis gesamt** | `sensor.*_ersparnis_gesamt` | Ersparnis seit der Einrichtung oder dem letzten Zurücksetzen |
| **Ersparnis heute** | `sensor.*_ersparnis_heute` | Ersparnis seit Mitternacht |
| **Ersparnis durch günstiges Laden** / **durch PV** | `sensor.*_ersparnis_durch_gunstiges_laden`, `*_durch_pv` | Welcher Teil der Ersparnis aus billigem Netzstrom und welcher aus Solarstrom kommt |
| **Erwartete Ersparnis (Plan)** | `sensor.*_erwartete_ersparnis_plan` | Was der aktuelle Plan voraussichtlich gegenüber einem Haus ohne Batterie spart |
| **Gemessener Wirkungsgrad** | `sensor.*_gemessener_wirkungsgrad` | Wie viel vom geladenen Strom wieder herauskommt |
| **Wirkungsgrad für Planung** ○ | `sensor.*_wirkungsgrad_fur_planung` | Mit welchem Wert der Planer gerade rechnet |
| **Verbrauchsprognose 24 h** ○ | `sensor.*_verbrauchsprognose_24_h` | Erwarteter Verbrauch der nächsten 24 Stunden |
| **PV-Prognose 24 h** | `sensor.*_pv_prognose_24_h` | Erwarteter Solarstrom der nächsten 24 Stunden |
| **PV-Prognose Treffsicherheit** | `sensor.*_pv_prognose_treffsicherheit` | Gemessener Solarstrom im Verhältnis zur Vorhersage: 100 % heißt, sie passt genau, 80 % heißt, es kam weniger Sonne als vorhergesagt |
| **Ersparnis zurücksetzen** | `button.*_ersparnis_zurucksetzen` | Knopf: Ersparnis ab jetzt neu zählen |
| **Wirkungsgrad neu messen** / **PV-Prognose neu abgleichen** | `button.*_wirkungsgrad_neu_messen`, `*_pv_prognose_neu_abgleichen` | Knöpfe: neu beginnen, z. B. nach einem Gerätetausch. Wechselst du die Sensoren in den Einstellungen, passiert das von selbst. |

○ Dieser Sensor ist anfangs ausgeschaltet. Einschalten: *Einstellungen → Geräte & Dienste → Smart Battery Planner →* Sensor
anklicken → Zahnrad → **Aktiviert**.

## Beispiel-Automationen

Zum Kopieren für alle, die eigene Automationen anlegen. Die Beispiele nutzen die Namen einer Instanz namens „Smart
Battery Planner“. Heißt deine anders, passe den Teil `smart_battery_planner` an – die richtigen Namen findest du unter
*Einstellungen → Geräte & Dienste → Smart Battery Planner*. `notify.notify` ersetzt du durch dein Handy, z. B.
`notify.mobile_app_dein_handy`. Neue Automation anlegen, Menü ⋮ → **In YAML bearbeiten** und einfügen.

### Nachricht, wenn aus dem Netz geladen wird

Meldet, wann das Laden aus dem Netz beginnt, mit Preis und Ziel-Ladestand.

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

### Auto mit der freien Leistung laden

Du brauchst dafür eine eingetragene [Grenze für den Netzbezug](devices.md#freie-leistung-für-das-auto) und eine Wallbox, deren
Ladestrom du in Home Assistant einstellen kannst.

Die Automation passt den Ladestrom der Wallbox alle 30 Sekunden an die [freie Leistung](devices.md#freie-leistung-für-das-auto) an: nach
oben in Schritten von 1 Ampere, nach unten in einem Schritt so weit wie nötig. Fehlt ein Messwert, lädt das Auto mit dem
kleinsten Strom (6 Ampere). Weniger lässt die Technik nicht zu.

**Wichtig:**

- Diese Automation stoppt das Laden nicht. Verbraucht dein Haus sehr viel, kann die Grenze auch mit 6 Ampere überschritten
  werden. Der Sensor zeigt dann dauerhaft eine negative Zahl. Halte das Laden in diesem Fall selbst an.
- Solange kein Auto lädt, steigt der eingestellte Strom mit der freien Leistung. Steckst du es dann an, lädt es sofort so
  schnell, und die Grenze kann kurz überschritten werden. Hat deine Wallbox einen Sensor, der anzeigt, ob das Auto lädt,
  ergänze ihn unter *Und wenn* als Bedingung und stelle den Ladestrom nach dem Laden auf 6 Ampere zurück.

Wie du ein Beispiel einfügst, steht [oben](#beispiel-automationen). Ändere dann nur, was in den Zeilen unter `variables`
hinter dem Doppelpunkt steht:

| Zeile | Was hineingehört |
|---|---|
| `ladestrom` | Der Name des Reglers für den Ladestrom deiner Wallbox, keine Zahl. Er beginnt mit `number.`. Du findest ihn unter *Einstellungen → Geräte & Dienste* bei deiner Wallbox: Regler anklicken, dann das Zahnrad |
| `phasen` | `1` oder `3`, je nachdem, über wie viele Phasen dein Auto lädt |
| `hoechstens` | Der größte erlaubte Ladestrom in Ampere. Er steht in der Anleitung der Wallbox, oder frag den Elektriker, der sie angeschlossen hat |
| `reserve` | So viel Watt bleiben frei, weil Messwerte und Wallbox etwas verzögert reagieren |
| `gesamt` | Der Sensor für das ganze Haus. Meist bleibt die Zeile unverändert. Hast du nur eine Grenze je Phase eingetragen, schreibe `""` |
| `je_phase` | Die Sensoren der Phasen, über die dein Auto lädt, falls du eine Grenze je Phase eingetragen hast. Wie das aussieht, steht unter der Tabelle. Sonst bleibt `[]` stehen |
| `batterie_zuerst` | `true`, wenn die Batterie Vorrang vor dem Auto haben soll |

Lädt dein Auto über Phase L1, lautet die Zeile `je_phase` so, bei drei Phasen wie in der zweiten Zeile:

```text
je_phase: [sensor.smart_battery_planner_freie_leistung_fur_das_auto_l1]
je_phase: [sensor.smart_battery_planner_freie_leistung_fur_das_auto_l1, sensor.smart_battery_planner_freie_leistung_fur_das_auto_l2, sensor.smart_battery_planner_freie_leistung_fur_das_auto_l3]
```

Die Automation richtet sich immer nach der knappsten Grenze. Sind auf der Phase noch 2.000 W frei, im ganzen Haus aber nur
100 W, lädt das Auto nicht schneller.

```yaml
alias: Auto mit der freien Leistung laden
triggers:
  - trigger: time_pattern
    seconds: "/30"
variables:
  ladestrom: number.wallbox_ladestrom
  phasen: 1
  hoechstens: 16
  reserve: 300
  gesamt: sensor.smart_battery_planner_freie_leistung_fur_das_auto
  je_phase: []
  batterie_zuerst: false
  # Ab hier nichts ändern.
  jetzt: "{{ states(ladestrom) | float(6) }}"
  frei: >-
    {% set werte = namespace(liste=[]) %}
    {% for s in [gesamt] + je_phase if s %}
      {% set watt = state_attr(s, 'battery_first') if batterie_zuerst else states(s) %}
      {% set teiler = phasen if s == gesamt else 1 %}
      {% set werte.liste = werte.liste + [(watt | float(-99999) - reserve) / teiler] %}
    {% endfor %}
    {{ werte.liste | min if werte.liste else -99999 }}
  mehr: "{{ (frei / 230) | round(0, 'floor') }}"
  neu: "{{ [6, [hoechstens, jetzt + [1, mehr] | min] | min] | max | int }}"
conditions:
  - condition: template
    value_template: "{{ has_value(ladestrom) and neu != jetzt }}"
actions:
  - action: number.set_value
    target:
      entity_id: "{{ ladestrom }}"
    data:
      value: "{{ neu }}"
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
