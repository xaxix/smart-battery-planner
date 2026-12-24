# Mehrere Batterien

[English](../en/multiple-batteries.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Für jedes System eine eigene Instanz anlegen (*Integration hinzufügen → Smart Battery Planner*). Jede Instanz hat
eigene Entitäten, einen eigenen Plan und eine eigene Ersparnis.

Teilen sich mehrere Systeme **einen Stromzähler**:

- **Anteil am Hausverbrauch** (Bereich *Messung & Prognose*) aufteilen, z. B. je 50 %. Jede Batterie plant dann
  ihren Teil des Verbrauchs ein, und die Nulleinspeisung wird ebenfalls aufgeteilt.
- Bei **Wechselrichter-Ausgangsleistung** in jeder Instanz **alle** Wechselrichter auswählen, damit der
  Hausverbrauch richtig gelernt wird.
- Als **PV-Prognose** je Instanz die Einträge der Module wählen, die dieses System laden – oder die Gesamtprognose
  über den *Faktor PV-Prognose* aufteilen.
- Jede Steuer-Entität gehört zu genau einer Instanz; der Assistent schlägt nur Batterien vor, die noch keiner
  Instanz zugeordnet sind.

Eine Gesamt-Ersparnis bildest du mit dem Helfer *Sensoren kombinieren* (Summe) aus den *Ersparnis
gesamt*-Sensoren.

> **Tipp:** Mehrere Wechselrichter oder PV-Strings an **einer** Batterie brauchen keine eigene Instanz: In
> *Wechselrichter-Ausgangsleistung*, *PV-Erzeugung*, *AC-Ladeleistung der Batterie* und *Batterieleistung* lassen
> sich mehrere Sensoren auswählen, sie werden addiert.
