# Übersetzen

[English](../en/translating.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Die Oberfläche gibt es auf Deutsch und Englisch. Fehlt deine Sprache? Dann kannst du sie beisteuern. Programmieren musst
du nicht, du übersetzt nur Texte. Dafür brauchst du ein kostenloses Konto bei [GitHub](https://github.com/signup), der
Seite, auf der dieses Projekt liegt.

**Du musst nicht alles übersetzen.** Was fehlt, erscheint auf Englisch. Fang ruhig mit einem Teil an.

## Die zwei Dateien

| Was | Englische Vorlage | Deine Datei kommt in den Ordner |
|---|---|---|
| Seitenleiste und Karten | [texts/en.json](../../custom_components/smart_battery_planner/frontend/texts/en.json) | [frontend/texts](../../custom_components/smart_battery_planner/frontend/texts) |
| Einrichtung, Einstellungen und Namen der Sensoren | [translations/en.json](../../custom_components/smart_battery_planner/translations/en.json) | [translations](../../custom_components/smart_battery_planner/translations) |

Deine Datei heißt wie die Abkürzung deiner Sprache, zum Beispiel `nl.json` für Niederländisch oder `fr.json` für
Französisch. Beide Dateien bekommen denselben Namen. Am besten fängst du mit *Seitenleiste und Karten* an.

## So geht es

1. Melde dich bei GitHub an und öffne die englische Vorlage über die Tabelle oben. Klicke rechts über dem Text auf das Symbol mit den zwei Blättern
   (*Copy raw file*). Damit ist der ganze Text kopiert.
2. Füge ihn auf deinem Computer in ein einfaches Textprogramm ein, zum Beispiel den Editor von Windows, und übersetze
   die Texte (siehe unten). Lass dir Zeit, du kannst zwischendurch speichern.
3. Öffne den Ordner aus der Tabelle. Klicke oben rechts auf *Add file → Create new file*. Fragt GitHub, ob du eine eigene
   Kopie des Projekts anlegen willst (*Fork this repository*), bestätige das.
4. Gib oben den Dateinamen ein, zum Beispiel `nl.json`, und füge deinen übersetzten Text in das große Feld ein.
5. Klicke oben rechts auf *Commit changes*, dann auf *Propose changes* und auf der nächsten Seite zweimal auf
   *Create pull request*. Damit ist deine Übersetzung eingereicht.
6. Für die zweite Datei machst du dasselbe noch einmal. Das geht auch später.

Danach sehen wir uns die Übersetzung an, und eine automatische Prüfung sucht nach Fehlern. Hakt etwas, steht die Antwort
auf derselben Seite, und wir helfen dir. Mit der nächsten Version ist deine Sprache dabei. Home Assistant zeigt sie allen,
die diese Sprache in ihrem Profil eingestellt haben.

## Worauf du achten musst

Jede Zeile hat zwei Teile. Links vom Doppelpunkt steht der Name des Textes, rechts der Text selbst:

```json
"chargingUntil": "charging until {end}",
```

- **Nur den rechten Teil übersetzen.** Auf Niederländisch heißt die Zeile zum Beispiel
  `"chargingUntil": "laadt tot {end}",`.
- **Wörter in geschweiften Klammern bleiben, wie sie sind**, hier `{end}`. Dort setzt das Programm später einen Wert ein,
  zum Beispiel die Uhrzeit. Du darfst sie im Satz verschieben.
- **Anführungszeichen und Kommas am Rand stehen lassen.** Brauchst du im Text selbst Anführungszeichen, nimm „diese“
  statt der geraden.
- **Was du nicht übersetzt, lässt du einfach englisch.** Lösche keine Zeilen.
- Schreib so, wie du es einem Freund erklären würdest. Namen wie *Home Assistant* oder *Smart Battery Planner* bleiben.

Die Anleitungen gibt es nur auf Deutsch und Englisch, das [FAQ](../../FAQ.md) und die Neuigkeiten zu jeder Version nur auf
Deutsch.
