# Mehrere Batterien

[English](../en/multiple-batteries.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Für jede Batterie fügst du den Planer noch einmal hinzu: *Einstellungen → Geräte & Dienste → Integration hinzufügen →
Smart Battery Planner*. Jeder dieser Einträge heißt *Instanz* und hat eigene Sensoren, einen eigenen Plan und eine eigene
Ersparnis.

Hängen alle Batterien am **selben Stromzähler**, achte auf diese Felder:

- **Anteil am Hausverbrauch** (Bereich *Messung & Prognose*) aufteilen, z. B. je 50 %. Jede Batterie plant dann
  ihren Teil des Verbrauchs ein, und die Nulleinspeisung wird ebenfalls aufgeteilt.
- Bei **Wechselrichter-Ausgangsleistung** in jeder Instanz **alle** Wechselrichter auswählen, damit der
  Hausverbrauch richtig gelernt wird.
- Als **PV-Prognose** je Instanz die Einträge der Module wählen, die diese Batterie laden. Hast du nur eine
  Vorhersage für alle Module, teilst du sie mit dem *Faktor PV-Prognose* auf, z. B. 0,5 für die Hälfte.
- Trage Schalter und Leistungen einer Batterie **nur in ihrer eigenen Instanz** ein, sonst schalten zwei Planer dasselbe
  Gerät.

Eine Gesamt-Ersparnis bildest du mit dem Helfer *Sensoren kombinieren* (Summe) aus den *Ersparnis
gesamt*-Sensoren.

> **Tipp:** Mehrere Wechselrichter oder Gruppen von Solarmodulen an **einer** Batterie brauchen keine eigene Instanz: In
> *Wechselrichter-Ausgangsleistung*, *PV-Erzeugung*, *AC-Ladeleistung der Batterie* und *Batterieleistung* lassen
> sich mehrere Sensoren auswählen, sie werden addiert.
