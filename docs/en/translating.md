# Translating

**English** · [Deutsch](../de/translating.md) · [Back to the start page](../../README.md)

The interface is available in German and English. Is your language missing? Then you can contribute it. You do not have to
program, you only translate texts. You need a free account at [GitHub](https://github.com/signup), the site where this
project lives.

**You do not have to translate everything.** Whatever is missing appears in English. Feel free to start with a part.

## The two files

| What | English original | Your file goes into the folder |
|---|---|---|
| Sidebar and cards | [texts/en.json](../../custom_components/smart_battery_planner/frontend/texts/en.json) | [frontend/texts](../../custom_components/smart_battery_planner/frontend/texts) |
| Setup, settings and names of the sensors | [translations/en.json](../../custom_components/smart_battery_planner/translations/en.json) | [translations](../../custom_components/smart_battery_planner/translations) |

Your file is named after the abbreviation of your language, for example `nl.json` for Dutch or `fr.json` for French. Both
files get the same name. It is best to start with *sidebar and cards*.

## How to do it

1. Sign in to GitHub and open the English original from the table above. Click the symbol with the two sheets at the top right of the text
   (*Copy raw file*). The whole text is now copied.
2. Paste it into a simple text program on your computer, for example Notepad, and translate the texts (see below). Take
   your time, you can save in between.
3. Open the folder from the table. Click *Add file → Create new file* at the top right. If GitHub asks whether you want to
   create your own copy of the project (*Fork this repository*), confirm it.
4. Enter the file name at the top, for example `nl.json`, and paste your translated text into the large field.
5. Click *Commit changes* at the top right, then *Propose changes*, and on the next page *Create pull request* twice. Your
   translation is now submitted.
6. Do the same again for the second file. You can also do that later.

We then look at the translation, and an automatic check searches for mistakes. If something is wrong, the answer is on the
same page and we will help you. Your language is included in the next version. Home Assistant shows it to everyone who has
chosen this language in their profile.

## What to look out for

Every line has two parts. Left of the colon is the name of the text, on the right the text itself:

```json
"chargingUntil": "charging until {end}",
```

- **Only translate the right part.** In Dutch the line becomes, for example, `"chargingUntil": "laadt tot {end}",`.
- **Words in curly brackets stay as they are**, here `{end}`. The program puts a value there later, for example the time.
  You may move them within the sentence.
- **Leave the quotation marks and commas at the edges.** If you need quotation marks within the text, use “these” instead
  of the straight ones.
- **Simply leave English what you do not translate.** Do not delete lines.
- Write the way you would explain it to a friend. Names like *Home Assistant* or *Smart Battery Planner* stay.

The guides are only available in German and English, the FAQ and the news about each version only in German.
