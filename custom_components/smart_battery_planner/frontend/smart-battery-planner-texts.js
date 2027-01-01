/*
 * Texts of the sidebar and the cards, one file per language: texts/<language>.json.
 * A language is added by adding its file; what it does not translate appears in English.
 */
const VERSION = new URL(import.meta.url).search; // browsers load new texts after an update
const FALLBACK = "en";
const languages = {}; // language -> texts, null if there is no file for it
const loading = {};

const read = async function read(language) {
  const response = await fetch(new URL(`./texts/${language}.json${VERSION}`, import.meta.url));
  if (!response.ok) throw new Error(`${language}: ${response.status}`);
  return response.json();
};

// Only known texts of the right kind count; markup never belongs into a text.
const complete = function complete(english, own) {
  if (typeof english === "string") return typeof own === "string" && own && !/[<>]/.test(own) ? own : english;
  const known = own && typeof own === "object" ? own : {};
  return Object.fromEntries(Object.entries(english).map(([key, value]) => [key, complete(value, known[key])]));
};

// "de-AT" uses "de", "pt-BR" its own file if there is one, else "pt".
const candidates = function candidates(wanted) {
  const code = String(wanted || FALLBACK);
  if (!/^[a-z]{2,3}(-[a-z0-9]+)*$/i.test(code)) return [FALLBACK];
  const base = code.split("-")[0].toLowerCase();
  return ["de", FALLBACK].includes(base) ? [base] : [...new Set([code, base])];
};

const load = function load(language) {
  loading[language] = loading[language] || read(language)
    .then((own) => { languages[language] = language === FALLBACK ? own : complete(languages[FALLBACK], own); })
    .catch((err) => {
      if (language === FALLBACK) throw err;
      languages[language] = null;
    });
  return loading[language];
};

// Language of the page while no card has been given the user's settings yet.
const pageLanguage = function pageLanguage() {
  let stored = "";
  try {
    stored = document.querySelector("home-assistant")?.hass?.language || JSON.parse(window.localStorage.getItem("selectedLanguage") || "null");
  } catch (err) {
    stored = "";
  }
  return stored || navigator.language || FALLBACK;
};

const wantedLanguage = (hass) => (hass ? hass.locale?.language || hass.language || FALLBACK : pageLanguage());

// Load the texts of the user's language; resolves when they can be shown.
export const prepare = async function prepare(hass) {
  await load(FALLBACK);
  await Promise.all(candidates(wantedLanguage(hass)).map(load));
};

// Language that is shown: the user's, or English as long as or because there are no texts.
export const language = function language(hass) {
  const wanted = candidates(wantedLanguage(hass));
  if (wanted.some((code) => languages[code] === undefined)) prepare(hass);
  return wanted.find((code) => languages[code]) || FALLBACK;
};

export const texts = (hass) => languages[language(hass)];

export const ready = prepare(null);
