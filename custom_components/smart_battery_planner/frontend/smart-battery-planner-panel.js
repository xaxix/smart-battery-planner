/*
 * Smart Battery Planner sidebar panel: overview and settings of every instance.
 * Settings use the same sections, fields, validation and translations as the
 * options flow (websocket API "smart_battery_planner/*"); no external libraries.
 */
{ // block scope: nothing leaks into the page (the card uses its own names)
const DOMAIN = "smart_battery_planner";
const INTEGRATION_URL = `/config/integrations/integration/${DOMAIN}`;

const BLUEPRINTS = "https://github.com/xaxix/smart-battery-planner/blob/main/blueprints/automation/smart_battery_planner/";
const blueprintUrl = (name) => `https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=${encodeURIComponent(`${BLUEPRINTS}${name}.yaml`)}`;

// Texts of all languages: frontend/texts/<language>.json, see smart-battery-planner-texts.js.
let Texts = null; // loaded before the first element is shown
const loadTexts = async function loadTexts() {
  const here = new URL(import.meta.url);
  const url = new URL("./smart-battery-planner-texts.js", here);
  url.search = here.search; // the version: browsers load the new file after an update
  const module = await import(url.href);
  await module.ready;
  Texts = module;
};
const lang = (hass) => Texts.language(hass);
const texts = (hass) => Texts.texts(hass).panel;


// How a diagnosis parameter is shown.
const DIAG_KINDS = {
  cheap_price: "price", cost: "price", cycle_cost: "price", peak_price: "price",
  start: "time", cheap_at: "time", peak_at: "time", until: "time", last: "time", since: "time",
  first: "day", complete: "day", next: "day",
  total: "money", saved_grid: "money", saved_pv: "money", gain: "money", loss: "money", money_day: "money",
  active: "flag", used: "flag", exact: "flag",
  field: "field", source: "source",
};

// "{key}" placeholders -> values.
const fill = (text, values) => String(text).replace(/\{(\w+)\}/g, (m, key) => (key in values ? values[key] : m));

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// ---- history helpers (pure) ------------------------------------------------

const ACTIONS = ["c", "h", "d", "f", "w", "a"];
const OPTIONAL_ACTIONS = ["w", "a"]; // offered as a filter only when there are such rows
const ACTION_CODES = { charge: "c", hold: "h", discharge: "d", feed_in: "f" };
const ACTION_COLORS = { c: "#1e88e5", h: "#90caf9", d: "#fb8c00", f: "#26a69a", w: "#9e9e9e", a: "#ab47bc" };
const DAY_MS = 86400000;

// Local "YYYY-MM-DD" of a time (value of a date input) and back to local midnight.
const dateValue = function dateValue(ms) {
  const d = new Date(ms);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const dateStart = function dateStart(value) {
  const [y, m, d] = String(value).split("-").map(Number);
  return new Date(y, m - 1, d).getTime();
};

// [start, end] of a range; today, tomorrow and the next days reach into the plan.
// "custom": whole days from..to (date input values, swapped if reversed).
const rangeWindow = function rangeWindow(range, from, to) {
  const now = Date.now();
  const midnight = new Date(now);
  midnight.setHours(0, 0, 0, 0);
  const today = midnight.getTime();
  if (range === "custom" && from && to) {
    const [a, b] = [dateStart(from), dateStart(to)].sort((x, y) => x - y);
    return [a, dateStart(dateValue(b + 1.5 * DAY_MS))]; // end of day b, DST-safe
  }
  const windows = {
    yesterday: [today - DAY_MS, today],
    tomorrow: [today + DAY_MS, today + 2 * DAY_MS],
    next2: [now, now + 2 * DAY_MS],
    week: [now - 7 * DAY_MS, now],
    month: [now - 30 * DAY_MS, now],
  };
  return windows[range] || [today, today + DAY_MS];
};

// Planned blocks (server) -> table rows clipped to [start, end].
const plannedRows = function plannedRows(blocks, start, end) {
  return (blocks || [])
    .map((b) => ({ ...b, start: Math.max(Date.parse(b.start), start), end: Math.min(Date.parse(b.end), end) }))
    .filter((b) => b.end > b.start)
    .map((b) => ({
      code: b.code, start: b.start, end: b.end, duration: b.end - b.start, socStart: b.soc_start, socEnd: b.soc_end,
      grid: b.grid, pv: b.pv, out: b.out, price: b.price, savings: b.savings, reason: b.reason, loss: b.loss, planned: true,
    }));
};

// Stored wake-up attempts -> table rows within [start, end].
const wakeRows = function wakeRows(wakes, start, end) {
  return (wakes || [])
    .map((w) => ({ t: Date.parse(w.t), s: w.s || 20, ok: w.ok }))
    .filter((w) => w.t >= start && w.t < end)
    .map((w) => ({
      code: "w", start: w.t, end: w.t + w.s * 1000, duration: w.s * 1000, socStart: null, socEnd: null,
      grid: 0, pv: 0, out: 0, price: null, savings: 0,
      reason: { id: w.ok === true ? "wake_ok" : w.ok === false ? "wake_failed" : "wake_open" },
    }));
};

// Runs of the household appliances -> table rows that overlap [start, end].
const applianceRows = function applianceRows(runs, start, end, prices) {
  return (runs || [])
    .map((r) => ({ ...r, start: Date.parse(r.start), end: Date.parse(r.end) }))
    .filter((r) => r.start < end && r.end > start)
    .map((r) => ({
      code: "a", start: r.start, end: r.end, duration: r.end - r.start, socStart: null, socEnd: null,
      grid: 0, pv: 0, out: 0, savings: 0, run: r, planned: ["planned", "latest", "expected"].includes(r.state),
      price: r.state === "done" ? average(prices, r.start, r.end) : r.price ?? null,
    }));
};

// History rows (minimal response) -> sorted [ms, state] pairs.
const toSeries = function toSeries(rows) {
  return (rows || [])
    .map((r) => [r.lu !== undefined ? r.lu * 1000 : Date.parse(r.last_updated || r.last_changed), r.s !== undefined ? r.s : r.state])
    .filter((p) => !Number.isNaN(p[0]))
    .sort((a, b) => a[0] - b[0]);
};

// Last numeric value at or before ms (null if none).
const valueAt = function valueAt(series, ms) {
  let value = null;
  for (const [t, v] of series) {
    if (t > ms) break;
    const n = parseFloat(v);
    if (!Number.isNaN(n)) value = n;
  }
  return value;
};

const delta = function delta(series, start, end) {
  const a = valueAt(series, start);
  const b = valueAt(series, end);
  return a === null || b === null ? 0 : Math.max(0, b - a);
};

// Time weighted average of a numeric series within [start, end).
const average = function average(series, start, end) {
  let sum = 0;
  let covered = 0;
  for (let i = 0; i < series.length; i++) {
    const from = Math.max(series[i][0], start);
    const to = Math.min(i + 1 < series.length ? series[i + 1][0] : end, end);
    const value = parseFloat(series[i][1]);
    if (to > from && !Number.isNaN(value)) {
      sum += value * (to - from);
      covered += to - from;
    }
  }
  if (covered) return sum / covered;
  return valueAt(series, start);
};

// An almost empty battery may change between "hold" and "discharge" for hours without
// any energy flowing: one row says the same as twenty.
const isIdle = (r) => (r.code === "h" || r.code === "d") && r.socStart !== null && r.socEnd !== null
  && r.grid + r.pv + r.out < 0.005 && Math.abs(r.socEnd - r.socStart) <= 1;
const joinIdle = function joinIdle(rows, prices) {
  const joined = [];
  for (const row of rows) {
    const last = joined[joined.length - 1];
    if (!last || !isIdle(last) || !isIdle(row) || Math.abs(row.socEnd - last.socStart) > 1) {
      joined.push(row);
      continue;
    }
    joined[joined.length - 1] = {
      ...last, code: "h", end: row.end, duration: row.end - last.start, socEnd: row.socEnd,
      price: average(prices, last.start, row.end), savings: last.savings + row.savings, reason: { id: "idle" },
    };
  }
  return joined;
};

// One row per period of the same planned action.
const buildRows = function buildRows(actions, end, s) {
  const periods = [];
  for (const [t, state] of actions) {
    const code = ACTION_CODES[state];
    if (!code) continue;
    const last = periods[periods.length - 1];
    if (last && last.code === code) continue;
    if (last) last.end = t;
    periods.push({ code, start: t, end });
  }
  return joinIdle(periods.map((p) => ({
    ...p,
    duration: p.end - p.start,
    socStart: valueAt(s.soc, p.start),
    socEnd: valueAt(s.soc, p.end),
    grid: delta(s.grid, p.start, p.end),
    pv: delta(s.pv, p.start, p.end),
    out: delta(s.out, p.start, p.end),
    price: average(s.price, p.start, p.end),
    savings: valueAt(s.savings, p.end) !== null && valueAt(s.savings, p.start) !== null
      ? valueAt(s.savings, p.end) - valueAt(s.savings, p.start) : 0,
  })), s.price);
};

// Loss of a past hold, computed like the planned ones: from the standby consumption measured up
// to now. Nothing for an empty battery or an unknown state of charge.
const MIN_LOSS_KWH = 0.005; // would be shown as 0.00 kWh
const pastLoss = function pastLoss(row, basis) {
  if (!basis || row.code !== "h" || row.socStart === null || row.socStart <= basis.empty_soc) return null;
  const left = ((row.socStart - basis.min_soc) / 100) * basis.capacity_kwh;
  const lost = Math.min((basis.watts / 1000) * (row.duration / 3600000), left);
  return { kwh: lost, percent: (lost / basis.capacity_kwh) * 100, cost: lost * basis.value };
};

const SORT_KEYS = {
  action: (r) => r.code, soc: (r) => r.socStart ?? -1, price: (r) => r.price ?? -1,
  power: (r) => chargePower(r) ?? -1,
};

const sortRows = function sortRows(rows, key, desc) {
  const get = SORT_KEYS[key] || ((r) => r[key]);
  const sorted = [...rows].sort((a, b) => (get(a) > get(b) ? 1 : get(a) < get(b) ? -1 : 0));
  return desc ? sorted.reverse() : sorted;
};

// Decimal comma or point, as in the user's language (set with every hass update).
let numberLanguage;
const decimals = (value, digits) =>
  Number(value).toLocaleString(numberLanguage, { minimumFractionDigits: digits, maximumFractionDigits: digits });
const kwh = (value) => (value > 0.0005 ? `${decimals(value, 2)} kWh` : "–");
// Average grid charging power (kW) of a charging row, null for other rows.
const chargePower = (row) => {
  if (row.code !== "c" || !(row.grid > 0.01) || !(row.duration >= 60000)) return null;
  return row.grid / (row.duration / 3600000);
};
const kw = (value) => (value === null ? "–" : `${decimals(value, 2)} kW`);

// Per-viewer display choices (browser storage may be unavailable).
const POWER_FLAG = "smart-battery-planner-history-power";
const FORUM_URL = "https://community.home-assistant.io/t/1037372";
// Buttons to start a measurement anew -> name for the backend.
const RESETS = { money: "savings", efficiency: "efficiency", pv: "pv_learning", balance: "balance" };
const FIXED_TARGETS = [70, 100]; // % every night, as calculated by balance.py
const BALANCE_FLAG = "smart-battery-planner-balance-open";
const loadFlag = (key, fallback) => {
  try {
    const value = window.localStorage.getItem(key);
    return value === null ? fallback : value === "1";
  } catch (err) {
    return fallback;
  }
};
// Without HTTPS there is no clipboard API; the older way works there and in the app.
const copyText = async (area) => {
  try {
    await navigator.clipboard.writeText(area.value);
    return true;
  } catch (err) {
    area.focus();
    area.select();
    area.setSelectionRange(0, area.value.length);
    try {
      return document.execCommand("copy");
    } catch (error) {
      return false;
    }
  }
};
const saveFlag = (key, value) => {
  try {
    window.localStorage.setItem(key, value ? "1" : "0");
  } catch (err) {
    // not stored: the choice lasts until the page is reloaded
  }
};
const CURRENCY_SIGNS = { EUR: "€", USD: "$", GBP: "£", CHF: "CHF" };
const money = (value, currency) =>
  Math.abs(value) > 0.0005 ? `${decimals(value, 2)} ${CURRENCY_SIGNS[currency] || currency || "€"}` : "–";

// Loss while holding of several months together (null if there is none).
const sumLoss = (months) => {
  const losses = months.map((m) => m.hold_loss).filter(Boolean);
  if (!losses.length) return null;
  const sum = (key) => losses.reduce((total, loss) => total + Number(loss[key] || 0), 0);
  return { kwh: sum("kwh"), cost: sum("cost") };
};

const fmtDuration = function fmtDuration(ms) {
  if (ms > 0 && ms < 60000) return `${Math.round(ms / 1000)} s`;
  const minutes = Math.round(ms / 60000);
  const h = Math.floor(minutes / 60);
  return h ? `${h} h ${String(minutes % 60).padStart(2, "0")} min` : `${minutes} min`;
};

// ha-form and the selectors are lazy loaded by the frontend; an entities card
// editor pulls them in, so the panel can use them even when opened first.
const ensureFormElements = async function ensureFormElements() {
  if (customElements.get("ha-form")) return;
  try {
    const helpers = await window.loadCardHelpers();
    const card = await helpers.createCardElement({ type: "entities", entities: [] });
    if (card.constructor.getConfigElement) await card.constructor.getConfigElement();
  } catch (e) {
    // fall through: wait a moment for the element below
  }
  await Promise.race([customElements.whenDefined("ha-form"), new Promise((r) => setTimeout(r, 3000))]);
};

class SmartBatteryPlannerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview";
    this._entries = null;
    this._entryId = null;
    this._sections = null;
    this._formData = {};
    this._status = {};
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    numberLanguage = hass.locale?.language || undefined;
    if (first) {
      this._init();
      return;
    }
    this._updateLive();
  }

  set narrow(value) {
    this._narrow = value;
    const button = this.shadowRoot.querySelector("ha-menu-button");
    if (button) button.narrow = value;
  }

  get _t() {
    return texts(this._hass);
  }

  async _init() {
    try {
      await loadTexts();
      await Texts.prepare(this._hass);
    } catch (err) {
      console.error("Smart Battery Planner: texts could not be loaded", err);
      this.shadowRoot.textContent = "Smart Battery Planner: The page could not be loaded. Please reload it.";
      return;
    }
    this._renderShell();
    await ensureFormElements();
    try {
      await Promise.all([
        this._hass.loadBackendTranslation("options", DOMAIN),
        this._hass.loadBackendTranslation("config_subentries", DOMAIN),
        this._hass.loadBackendTranslation("selector", DOMAIN),
      ]);
    } catch (e) {
      // labels fall back to field names
    }
    const result = await this._hass.callWS({ type: `${DOMAIN}/entries` });
    this._entries = result.entries;
    this._entryId = this._entries.length ? this._entries[0].entry_id : null;
    this._render();
  }

  _localize(key) {
    return (this._hass.localize && this._hass.localize(`component.${DOMAIN}.${key}`)) || "";
  }

  _entry() {
    return (this._entries || []).find((e) => e.entry_id === this._entryId);
  }

  _renderShell() {
    const t = this._t;
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; background: var(--primary-background-color); min-height: 100vh; color: var(--primary-text-color); }
        .toolbar { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 12px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
        .toolbar h1 { font-size: 20px; font-weight: 400; margin: 0; flex: 1; }
        .toolbar select { font: inherit; padding: 4px 8px; border-radius: 6px; border: none; }
        .tabs { display: flex; gap: 4px; padding: 8px 16px 0; max-width: 1100px; margin: 0 auto; overflow-x: auto; scrollbar-width: none; }
        @media (max-width: 480px) { .tabs { gap: 0; padding: 8px 8px 0; } .tabs button { padding: 10px 10px; } }
        .tabs button { font: inherit; flex: none; padding: 10px 16px; border: none; background: none; color: var(--secondary-text-color); border-bottom: 2px solid transparent; cursor: pointer; }
        .tabs button.active { color: var(--primary-color); border-bottom-color: var(--primary-color); }
        main { max-width: 1100px; margin: 0 auto; padding: 16px; box-sizing: border-box; }
        .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 12px; margin-bottom: 16px; }
        .tile { background: var(--card-background-color); border-radius: 12px; padding: 12px 14px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.12)); }
        .tile .label { color: var(--secondary-text-color); font-size: .85em; }
        .tile .value { font-size: 1.35em; margin-top: 4px; }
        .tile .extra { color: var(--secondary-text-color); font-size: .8em; margin-top: 2px; }
        .tile select { font: inherit; margin-top: 6px; width: 100%; padding: 4px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
        .section { background: var(--card-background-color); border-radius: 12px; padding: 16px; margin-bottom: 16px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.12)); }
        .section h2 { font-size: 1.2em; font-weight: 500; margin: 0 0 4px; }
        .section .desc { color: var(--secondary-text-color); font-size: .9em; margin-bottom: 12px; }
        details.device > summary { cursor: pointer; display: flex; justify-content: space-between; align-items: center; gap: 12px; list-style: none; }
        details.device > summary::-webkit-details-marker { display: none; }
        details.device > summary::before { content: "▸"; color: var(--secondary-text-color); }
        details.device[open] > summary::before { content: "▾"; }
        details.device .name { flex: 1; display: flex; flex-wrap: wrap; gap: 2px 8px; align-items: baseline; min-width: 0; }
        details.device .name b { font-weight: 500; }
        details.device .name .muted { margin: 0; }
        details.device .body:not(:empty) { margin-top: 16px; }
        details.device > summary .now { text-align: right; }
        .actions { display: flex; align-items: center; gap: 12px; margin-top: 12px; }
        .actions button, .link { font: inherit; padding: 8px 16px; border-radius: 8px; border: none; background: var(--primary-color); color: var(--text-primary-color, #fff); cursor: pointer; text-decoration: none; display: inline-block; }
        .status { font-size: .9em; color: var(--secondary-text-color); }
        .errors { color: var(--error-color, #db4437); font-size: .9em; margin-top: 8px; }
        .hint { background: var(--card-background-color); border-radius: 12px; padding: 16px; margin-top: 16px; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
        .hint span { flex: 1; min-width: 200px; color: var(--secondary-text-color); }
        .hint-text { flex: 1; min-width: 220px; }
        .controls { display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: center; margin-bottom: 12px; }
        .chips { display: flex; flex-wrap: wrap; gap: 6px; }
        .chip { font: inherit; font-size: .9em; line-height: 1.2; display: inline-flex; align-items: center; padding: 6px 12px; border-radius: 16px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); cursor: pointer; }
        .dates { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; font-size: .9em; }
        .dates input { font: inherit; padding: 5px 8px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); color-scheme: light dark; }
        .chip.on { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
        .chip .dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 6px; box-shadow: 0 0 0 1.5px rgba(255,255,255,.85); }
        .table-wrap { overflow-x: auto; background: var(--card-background-color); border-radius: 12px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.12)); }
        table { border-collapse: collapse; width: 100%; font-size: .92em; color: inherit; }
        th, td { padding: 8px 10px; text-align: right; white-space: nowrap; border-bottom: 1px solid var(--divider-color); }
        th { position: sticky; top: 0; background: var(--card-background-color); color: var(--secondary-text-color); font-weight: 500; cursor: pointer; user-select: none; }
        th:nth-child(-n+4), td:nth-child(-n+4) { text-align: left; }
        tfoot td { font-weight: 600; border-bottom: none; }
        tr.planned td { background: color-mix(in srgb, var(--primary-color) 7%, transparent); font-style: italic; }
        .plan-icon { --mdc-icon-size: 16px; color: var(--primary-color); margin-right: 4px; vertical-align: -3px; }
        tr.now-row td { padding: 0; border-bottom: 2px solid var(--primary-color); }
        tr.now-row span { display: inline-block; margin: 6px 0 4px; padding: 1px 8px; border-radius: 10px; font-size: .8em; font-weight: 600; background: var(--primary-color); color: var(--text-primary-color, #fff); }
        tr.has-reason td { border-bottom: none; padding-bottom: 2px; }
        tr.reason-row td { text-align: left; white-space: normal; padding-top: 0; font-size: .88em; color: var(--secondary-text-color); }
        .why { position: sticky; left: 10px; max-width: min(900px, calc(100vw - 72px)); }
        .muted { color: var(--secondary-text-color); font-size: .85em; margin-top: 8px; }
        .hint-text p { margin: 6px 0 0; color: var(--secondary-text-color); }
        .hint-text .path { font-size: .9em; }
        .version { font-weight: 500; margin-bottom: 8px; }
        .old-page { display: flex; gap: 12px; align-items: center; margin-bottom: 12px; }
        .old-page ha-icon { color: var(--warning-color, #ffa600); flex: none; }
        .old-page span { flex: 1; }
        .diag-head { display: flex; gap: 12px; align-items: center; justify-content: space-between; margin-bottom: 12px; flex-wrap: wrap; }
        .check { display: flex; gap: 10px; align-items: flex-start; padding: 8px 0; border-top: 1px solid var(--divider-color); line-height: 1.4; }
        .section h2 + .check { border-top: none; }
        .check ha-icon { flex: none; --mdc-icon-size: 20px; }
        .check span { min-width: 0; overflow-wrap: anywhere; }
        .reset-row { display: flex; gap: 10px; align-items: center; padding-top: 10px; border-top: 1px solid var(--divider-color); }
        .reset-row .muted { margin: 0; }
        .bal-actions { margin: 12px 0 0; }
        .bal-actions .reset-row { border-top: 0; padding-top: 0; }
        .check.ok ha-icon { color: var(--success-color, #43a047); }
        .check.info ha-icon { color: var(--info-color, #039be5); }
        .check.warn ha-icon { color: var(--warning-color, #ffa600); }
        .check.error ha-icon { color: var(--error-color, #db4437); }
        .bal-row { display: grid; grid-template-columns: minmax(140px, 1.3fr) 2fr auto; gap: 10px; align-items: center; padding: 6px 0; }
        .bal-row .bar { height: 12px; border-radius: 6px; background: var(--secondary-text-color); opacity: .35; }
        .bal-row.actual .bar { background: var(--primary-color); opacity: 1; }
        .bal-row .sum { font-variant-numeric: tabular-nums; text-align: right; min-width: 70px; }
        @media (max-width: 480px) { .bal-row { grid-template-columns: 1fr auto; } .bal-row .bar { grid-column: 1 / -1; grid-row: 2; } }
        .report textarea { display: block; width: 100%; box-sizing: border-box; margin-bottom: 12px; padding: 10px; font: 13px/1.45 monospace; resize: vertical;
          color: var(--primary-text-color); background: var(--secondary-background-color); border: 1px solid var(--divider-color); border-radius: 8px; }
        .report .make { margin: 14px 0; }
        .report .make .muted { margin-top: 10px; }
        .report .make .link { margin-right: 10px; }
        tr.year td { font-weight: 600; }
        tr.year button { all: unset; box-sizing: border-box; cursor: pointer; padding: 10px 12px 10px 0; margin: -10px 0; font-weight: 600; }
        tr.year button::before { content: "▸"; color: var(--secondary-text-color); display: inline-block; width: 1.1em; }
        tr.year button[aria-expanded="true"]::before { content: "▾"; }
        tr.year button:focus-visible { outline: 2px solid var(--primary-color); border-radius: 4px; }
        tr[data-of] td:first-child { padding-left: 28px; }
        details.balance > summary { cursor: pointer; list-style: none; }
        details.balance > summary::-webkit-details-marker { display: none; }
        details.balance > summary h2::before { content: "▸"; color: var(--secondary-text-color); display: inline-block; width: 1.1em; }
        details.balance[open] > summary h2::before { content: "▾"; }
        details.balance > summary .desc { margin-bottom: 0; }
        details.balance > .body { margin-top: 14px; }
        .bal-table td .muted { margin: 0; }
        .bal-result { font-size: 1.1em; font-weight: 500; margin-top: 10px; }
        .bal-hours { margin: 6px 0; }
        .app-section { padding-bottom: 12px; }
        .app-section .facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px 20px; margin-top: 10px; }
        .app-section .label, .app-section .extra { color: var(--secondary-text-color); font-size: .85em; }
        .app-section .value { font-size: 1.1em; margin-top: 2px; overflow-wrap: anywhere; }
        .app-section select { font: inherit; margin-top: 4px; width: 100%; max-width: 320px; padding: 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
        .app-section .app-table { overflow-x: auto; margin-top: 12px; }
        .app-section th { cursor: default; }
        .app-section th:not(:first-child), .app-section td:not(:first-child) { text-align: right; }
        .app-section td:first-child { white-space: normal; }
        @media (max-width: 480px) { .app-section th, .app-section td { padding: 8px 5px; } }
        .app-section tr:last-child td { border-bottom: none; }
        .blueprints { margin: 8px 0 0; padding-left: 20px; line-height: 1.7; }
        .blueprints a { color: var(--primary-color); }
        .bal-table th { cursor: default; }
        .bal-table th:not(:first-child), .bal-table td:not(:first-child) { text-align: right; }
      </style>
      <div class="toolbar"><ha-menu-button></ha-menu-button><h1>${esc(t.title)}</h1><span class="picker"></span></div>
      <div class="tabs">
        <button data-tab="overview">${esc(t.overview)}</button>
        <button data-tab="history">${esc(t.history)}</button>
        <button data-tab="balance">${esc(t.balance)}</button>
        <button data-tab="appliances">${esc(t.appliances)}</button>
        <button data-tab="settings">${esc(t.settings)}</button>
        <button data-tab="diagnose">${esc(t.diagnose)}</button>
      </div>
      <main><div class="status">${esc(t.loading)}</div></main>`;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    menu.hass = this._hass;
    menu.narrow = this._narrow;
    this.shadowRoot.querySelectorAll(".tabs button").forEach((b) =>
      b.addEventListener("click", () => {
        this._tab = b.dataset.tab;
        this._render();
      }),
    );
  }

  _render() {
    const t = this._t;
    this.shadowRoot.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === this._tab));
    this._renderPicker();
    const main = this.shadowRoot.querySelector("main");
    if (!this._entries) return;
    if (!this._entries.length) {
      main.innerHTML = `<div class="hint"><span>${esc(t.noEntries)}</span></div>`;
      return;
    }
    if (this._tab === "overview") this._renderOverview(main);
    else if (this._tab === "history") this._renderHistory(main);
    else if (this._tab === "diagnose") this._renderDiagnose(main);
    else if (this._tab === "balance") this._renderBalance(main);
    else if (this._tab === "appliances") this._renderDevices(main);
    else this._renderSettings(main);
  }

  _renderPicker() {
    const holder = this.shadowRoot.querySelector(".picker");
    if (!this._entries || this._entries.length < 2) {
      holder.innerHTML = "";
      return;
    }
    holder.innerHTML = `<select aria-label="${esc(this._t.instance)}">${this._entries
      .map((e) => `<option value="${esc(e.entry_id)}" ${e.entry_id === this._entryId ? "selected" : ""}>${esc(e.title)}</option>`)
      .join("")}</select>`;
    holder.querySelector("select").addEventListener("change", (ev) => {
      this._entryId = ev.target.value;
      this._sections = null;
      this._diagnosis = null;
      this._balance = null;
      this._render();
    });
  }

  // ---- overview -------------------------------------------------------------

  _renderOverview(main) {
    const t = this._t;
    main.innerHTML = `<div class="tiles"></div><div class="card"></div>
      <div class="hint"><div class="hint-text"><strong>${esc(t.assistantTitle)}</strong><p>${esc(t.assistantHint)}</p><p class="path">${esc(t.assistantPath)}</p></div><a class="link" href="${INTEGRATION_URL}">${esc(t.openIntegration)}</a></div>`;
    this._bindIntegrationLink(main);
    const holder = main.querySelector(".card");
    const entry = this._entry();
    if (customElements.get("smart-battery-planner-card") && entry.action) {
      const card = document.createElement("smart-battery-planner-card");
      card.setConfig({ entity: entry.action, show_stored_cost: true, show_past_actions: true });
      card.hass = this._hass;
      holder.appendChild(card);
      this._card = card;
    } else {
      holder.innerHTML = `<div class="hint"><span>${esc(t.noCard)}</span></div>`;
      this._card = null;
    }
    this._renderTiles();
  }

  _bindIntegrationLink(main) {
    main.querySelector(".link").addEventListener("click", (ev) => {
      ev.preventDefault();
      history.pushState(null, "", INTEGRATION_URL);
      window.dispatchEvent(new CustomEvent("location-changed"));
    });
  }

  _format(entityId) {
    const state = entityId && this._hass.states[entityId];
    if (!state) return "–";
    if (this._hass.formatEntityState) return this._hass.formatEntityState(state);
    const unit = state.attributes.unit_of_measurement;
    return unit ? `${state.state} ${unit}` : state.state;
  }

  _renderTiles() {
    const tiles = this.shadowRoot.querySelector(".tiles");
    if (!tiles) return;
    const t = this._t;
    const e = this._entry();
    const soc = e.soc && this._hass.states[e.soc];
    const source = soc && soc.attributes.source;
    const tile = (label, value, extra = "", hint = "") =>
      `<div class="tile"${hint ? ` title="${esc(hint)}"` : ""}><div class="label">${esc(label)}</div><div class="value">${esc(value)}</div>${extra ? `<div class="extra">${esc(extra)}</div>` : ""}</div>`;
    tiles.innerHTML = [
      tile(t.action, this._format(e.action), this._awayHint(e)),
      `<div class="tile mode"><div class="label">${esc(t.mode)}</div></div>`,
      tile(t.soc, this._format(e.soc), source ? `${t.source}: ${t.sources[source] || source}` : ""),
      tile(t.price, this._format(e.current_price)),
      tile(t.storedCost, this._format(e.stored_cost), t.storedCostHint),
      tile(t.savingsToday, this._format(e.savings_today)),
      tile(t.savingsTotal, this._format(e.savings_total), this._since(e.savings_total)),
      this._efficiencyTile(e, tile),
      this._pvTile(e, tile),
    ].join("");
    this._renderModeSelect(tiles.querySelector(".mode"));
  }

  // "since 04.12.2026" from the last reset of the savings total.
  _since(entityId) {
    const state = entityId && this._hass.states[entityId];
    const reset = state && state.attributes.last_reset;
    if (!reset) return "";
    const day = new Date(reset).toLocaleDateString(this._hass.locale?.language || undefined, { day: "2-digit", month: "2-digit", year: "numeric" });
    return fill(this._t.since, { day });
  }

  // Long absence: the plan uses the base load (attribute of the action sensor).
  _awayHint(e) {
    const state = e.action && this._hass.states[e.action];
    return state && state.attributes.away ? this._t.awayHint : "";
  }

  _efficiencyTile(e, tile) {
    const t = this._t;
    const state = e.efficiency && this._hass.states[e.efficiency];
    const a = state ? state.attributes : {};
    if (!state || a.progress === undefined) return tile(t.efficiency, this._format(e.efficiency));
    const samples = (a.samples || []).length;
    const needed = a.samples_needed ?? 3;
    if (samples >= needed) return tile(t.efficiency, this._format(e.efficiency), fill(t.effSamples, { samples: Math.min(samples, a.window || samples) }));
    // Fewer samples than needed: the planner still uses the configured value.
    const hint = fill(t.effHint, { needed });
    const known = !["unknown", "unavailable"].includes(state.state);
    if (!known || !samples) return tile(t.efficiency, t.effMeasuring, fill(t.effFirst, { progress: a.progress }), hint);
    return tile(t.efficiency, this._format(e.efficiency), fill(t.effPending, { samples, needed, progress: a.progress }), hint);
  }

  _pvTile(e, tile) {
    const t = this._t;
    const state = e.pv_accuracy && this._hass.states[e.pv_accuracy];
    if (!state) return "";
    const a = state.attributes;
    if (!a.active) {
      const learning = fill(t.pvLearning, { days: a.days ?? 0, needed: a.days_needed ?? 7 });
      const known = !["unknown", "unavailable"].includes(state.state);
      return tile(t.pvAccuracy, a.enabled === false ? t.no : learning, known ? `${this._format(e.pv_accuracy)} ${t.pvMeasured}` : "");
    }
    return tile(t.pvAccuracy, this._format(e.pv_accuracy), t.pvMeasured);
  }

  // ---- diagnosis ------------------------------------------------------------

  async _renderDiagnose(main) {
    const t = this._t;
    if (!this._diagnosis) {
      main.innerHTML = `<div class="status">${esc(t.loading)}</div>`;
      this._diagnosis = await this._hass.callWS({ type: `${DOMAIN}/diagnose`, entry_id: this._entryId });
      if (this._tab !== "diagnose") return;
    }
    const { checks, labels } = this._diagnosis;
    const groups = Object.keys(t.diagGroups).filter((g) => checks.some((c) => c.group === g));
    main.innerHTML = `${this._versionInfo(this._diagnosis.version)}<div class="diag-head"><span class="muted">${esc(t.diagIntro)}</span><button class="chip refresh">${esc(t.refresh)}</button></div>${groups
      .map((g) => `<div class="section"><h2>${esc(t.diagGroups[g])}</h2>${checks
        .filter((c) => c.group === g)
        .map((c) => this._checkRow(c, labels))
        .join("")}${this._resetButton(g)}</div>`)
      .join("")}<div class="section report"><h2>${esc(t.report)}</h2><div class="muted">${esc(t.reportText)}</div><div class="make"><button class="link make-report">${esc(t.reportButton)}</button></div></div>
      <div class="section"><h2>${esc(t.diagFile)}</h2><div class="muted">${esc(t.diagFileText)}</div><p><button class="link download">${esc(t.diagFileButton)}</button></p></div>`;
    main.querySelector(".reload-page")?.addEventListener("click", () => window.location.reload());
    main.querySelector(".make-report").addEventListener("click", (ev) => this._makeReport(ev.currentTarget));
    main.querySelector(".download").addEventListener("click", (ev) => this._downloadDiagnostics(ev.currentTarget));
    main.querySelectorAll(".reset").forEach((b) => b.addEventListener("click", () => this._reset(b, main)));
    main.querySelector(".refresh").addEventListener("click", () => {
      this._diagnosis = null;
      this._renderDiagnose(main);
    });
  }

  // Running version, and a hint when the browser still uses cards or panel of another one:
  // their addresses carry the version they were loaded with.
  _versionInfo(version) {
    if (!version) return "";
    const t = this._t;
    const loaded = performance.getEntriesByType("resource")
      .map((r) => /\/smart-battery-planner-[\w-]+\.js\?v=([^&#]+)/.exec(r.name))
      .filter(Boolean)
      .map((m) => m[1]);
    const old = loaded.find((v) => v !== version);
    const hint = old
      ? `<div class="old-page"><ha-icon icon="mdi:alert-outline"></ha-icon><span>${esc(t.oldPage.replace("{v}", old))}</span><button class="chip reload-page">${esc(t.reloadPage)}</button></div>`
      : "";
    return `<div class="version">${esc(t.version.replace("{v}", version))}</div>${hint}`;
  }

  // Home Assistant's own short message at the bottom of the screen.
  _toast(message) {
    this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message }, bubbles: true, composed: true }));
  }

  // Shown before it is copied: everybody sees what is going to be public.
  async _makeReport(button) {
    const t = this._t;
    const holder = button.parentElement;
    button.disabled = true;
    try {
      const { text } = await this._hass.callWS({ type: `${DOMAIN}/report`, entry_id: this._entryId });
      holder.innerHTML = `<textarea readonly rows="${text.split("\n").length + 2}" aria-label="${esc(t.report)}"></textarea><button class="link copy">${esc(t.reportCopy)}</button><a class="link" href="${FORUM_URL}" target="_blank" rel="noopener noreferrer">${esc(t.reportForum)}</a><div class="muted" role="status"></div>`;
      const area = holder.querySelector("textarea");
      area.value = text;
      holder.querySelector(".copy").addEventListener("click", async () => {
        const copied = await copyText(area);
        holder.querySelector(".muted").textContent = copied ? t.reportCopied : t.reportSelect;
        if (copied) this._toast(t.reportToast);
      });
    } catch (err) {
      button.disabled = false;
      button.closest(".section").querySelector(".muted").textContent = t.reportError;
    }
  }

  // Home Assistant's own diagnostics download, opened with a signed link.
  async _downloadDiagnostics(button) {
    button.disabled = true;
    try {
      const path = `/api/diagnostics/config_entry/${encodeURIComponent(this._entryId)}`;
      const signed = await this._hass.callWS({ type: "auth/sign_path", path });
      const link = document.createElement("a");
      link.href = this._hass.hassUrl ? this._hass.hassUrl(signed.path) : signed.path;
      link.download = "";
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      button.closest(".section").querySelector(".muted").textContent = this._t.diagFileError;
    }
    button.disabled = false;
  }

  // ---- devices --------------------------------------------------------------

  // Household appliances, the energy system, large consumers. The energy system keeps
  // its forms while the parts around it are updated.
  async _renderDevices(main) {
    main.innerHTML = `<div class="appliances"></div><div class="system"></div><div class="consumers"></div>`;
    const system = main.querySelector(".system");
    this._renderAppliances();
    try {
      await this._loadSettings();
    } catch (err) {
      return; // the part above tells what is wrong
    }
    if (!system.isConnected) return;
    const t = this._t.system;
    system.innerHTML = `<div class="section"><h2>${esc(t.title)}</h2><div class="desc">${esc(t.intro)}</div>
        <a class="link" href="${INTEGRATION_URL}">${esc(t.add)}</a><div class="muted">${esc(t.addHint)}</div></div>`;
    this._bindIntegrationLink(system);
    for (const device of this._devices) system.appendChild(this._deviceCard(device));
  }

  // One look for everything in the devices tab: name, kind and what it does now;
  // `now` and `body` are HTML.
  _cardHtml({ id = "", title, kind, now, body = "" }) {
    return `<details class="section device" data-id="${esc(id)}" ${id && this._opened?.has(id) ? "open" : ""}>
      <summary><span class="name"><b>${esc(title)}</b><span class="muted">${esc(kind)}</span></span>${now}</summary><div class="body">${body}</div></details>`;
  }

  // Cards that are rendered again stay open.
  _keepOpen(root) {
    this._opened = this._opened || new Set();
    root.querySelectorAll("details.device").forEach((details) => {
      details.addEventListener("toggle", () => {
        if (details.isConnected) this._opened[details.open ? "add" : "delete"](details.dataset.id);
      });
    });
  }

  _deviceCard(device) {
    const holder = document.createElement("div");
    const kind = this._t.system.kinds[device.kind] || device.kind;
    holder.innerHTML = this._cardHtml({ title: device.title, kind, now: this._liveValue(this._deviceEntities(device)) });
    const details = holder.firstElementChild;
    details.addEventListener("toggle", () => {
      const body = details.querySelector(".body");
      if (details.open && !body.hasChildNodes()) this._deviceForm(device, body);
    });
    return details;
  }

  // The sensors whose value stands for the device; several are added up.
  _deviceEntities(device) {
    const field = { battery: "soc_entity", inverter: "pv_power_entity", pv: "pv_production_entity", meter: "grid_power_entity" }[device.kind];
    const ids = [device.data[field] || []].flat();
    // The state of charge the planning uses is also known while the battery is offline.
    const planned = this._entry().soc;
    return device.kind === "battery" && planned ? [planned] : ids;
  }

  _hasValue(id) {
    const state = this._hass.states[id];
    return Boolean(state) && !["unknown", "unavailable"].includes(state.state);
  }

  // A value that follows the sensors while the page is open.
  _liveValue(ids) {
    return ids.length ? `<span class="value now" data-power="${esc(ids.join(","))}">${esc(this._formatSum(ids))}</span>` : "";
  }

  _formatSum(ids) {
    const known = ids.filter((id) => this._hasValue(id));
    if (ids.length === 1 || !known.length) return this._format(ids[0]);
    const factors = { W: 1, kW: 1000, MW: 1000000 };
    const watts = known.reduce((sum, id) => {
      const state = this._hass.states[id];
      return sum + Number(state.state) * (factors[state.attributes.unit_of_measurement] || 1);
    }, 0);
    return `${Math.round(watts).toLocaleString(this._hass.locale?.language || undefined)} W`;
  }

  _deviceForm(device, body) {
    body.innerHTML = this._formHtml();
    const form = this._bindForm(device, body.querySelector(".form"));
    const button = body.querySelector("button");
    button.addEventListener("click", async () => {
      const t = this._t;
      const status = body.querySelector(".status");
      const errors = body.querySelector(".errors");
      status.textContent = t.saving;
      errors.textContent = "";
      button.disabled = true;
      let result;
      try {
        result = await this._hass.callWS({
          type: `${DOMAIN}/save_device`,
          entry_id: this._entryId,
          device: device.name,
          shape: device.shape,
          data: this._formData[device.name],
        });
      } catch (err) {
        status.textContent = "";
        errors.textContent = t.system.failed;
        return;
      } finally {
        button.disabled = false;
      }
      status.textContent = "";
      if (this._showErrors(errors, result.errors, `config_subentries.${device.kind}.error`)) return;
      if (result.form) {
        // The answers need other fields: nothing is saved yet.
        this._useForm(device, form, { ...result.form, title: device.title });
        errors.textContent = t.system.changed;
        return;
      }
      status.textContent = t.saved;
      body.closest("details").querySelector("summary b").textContent = this._formData[device.name].name;
      this._sections = null;
      this._reloadingUntil = Date.now() + 20000;
    });
  }

  // ---- appliances -----------------------------------------------------------

  async _renderAppliances() {
    const t = this._t;
    const main = this.shadowRoot.querySelector("main .appliances");
    const consumers = this.shadowRoot.querySelector("main .consumers");
    if (!main || !consumers) return;
    if (!main.querySelector(".app-list")) main.innerHTML = `<div class="status">${esc(t.loading)}</div>`;
    const entryId = this._entryId;
    let answer;
    try {
      answer = await this._hass.callWS({ type: `${DOMAIN}/appliances`, entry_id: entryId });
    } catch (err) {
      if (Date.now() < (this._reloadingUntil || 0)) {
        // Just saved: the integration is starting again.
        setTimeout(() => this._tab === "appliances" && this._renderAppliances(), 1000);
        return;
      }
      if (this._tab === "appliances") main.innerHTML = `<div class="hint"><span>${esc(t.app.error)}</span></div>`;
      consumers.innerHTML = "";
      return;
    }
    if (!main.isConnected || this._entryId !== entryId) return;
    const rows = answer.appliances;
    this._watched = rows.flatMap((a) => [a.status_entity, a.program_entity, a.energy_entity, a.planned_start_entity]).filter(Boolean);
    this._watchedStates = this._watched.map((id) => this._hass.states[id]);
    main.innerHTML = `<div class="section app-list"><h2>${esc(t.app.title)}</h2><div class="desc">${esc(t.app.intro)}</div>
        ${rows.length ? "" : `<p>${esc(t.app.empty)}</p>`}
        <a class="link" href="${INTEGRATION_URL}">${esc(t.app.add)}</a><div class="muted">${esc(t.app.addHint)}</div>${rows.length > 1 ? `<div class="muted">${esc(t.app.followUpHint)}</div>` : ""}</div>
      ${rows.map((a) => this._applianceSection(a, rows)).join("")}
      ${this._blueprintSection(rows)}`;
    consumers.innerHTML = this._consumerSections(answer.consumers || [], answer.evcc_battery || []);
    for (const part of [main, consumers]) {
      this._bindIntegrationLink(part);
      this._keepOpen(part);
    }
    main.querySelectorAll("select.follow-up").forEach((select) => {
      select.addEventListener("change", () => this._saveFollowUp(select, rows[Number(select.dataset.row)].id));
    });
  }

  async _saveFollowUp(select, appliance) {
    const status = select.parentElement.querySelector(".extra");
    select.disabled = true;
    select.blur();
    status.textContent = this._t.saving;
    try {
      await this._hass.callWS({ type: `${DOMAIN}/follow_up`, entry_id: this._entryId, appliance, follow_up: select.value || null });
    } catch (err) {
      select.disabled = false;
      status.textContent = this._t.app.followUpError;
      return;
    }
    this._reloadingUntil = Date.now() + 20000;
    if (this._tab === "appliances") this._renderAppliances();
  }

  _followUpField(a, rows) {
    if (rows.length < 2) return "";
    const t = this._t.app;
    const options = rows
      .filter((other) => other.id !== a.id)
      .map((other) => `<option value="${esc(other.id)}" ${other.id === a.follow_up ? "selected" : ""}>${esc(other.name)}</option>`);
    return `<div><div class="label">${esc(t.followUp)}</div><select class="follow-up" data-row="${rows.indexOf(a)}" aria-label="${esc(`${a.name}: ${t.followUp}`)}"><option value="">${esc(t.followUpNone)}</option>${options.join("")}</select><div class="extra"></div></div>`;
  }

  _applianceSection(a, rows) {
    const t = this._t.app;
    const fact = (label, value, extra = "") =>
      `<div><div class="label">${esc(label)}</div><div class="value">${esc(value)}</div>${extra ? `<div class="extra">${esc(extra)}</div>` : ""}</div>`;
    const { current, planned, next } = a;
    const facts = [fact(t.status, a.status_entity ? this._format(a.status_entity) : t.noStatus)];
    if (current) {
      const energy = current.energy_kwh === null ? "" : `${fill(t.soFar, { energy: `${decimals(current.energy_kwh, 2)} kWh` })} · `;
      facts.push(fact(t.running, this._applianceTime(current.start), energy + fill(t.until, { end: this._applianceTime(current.end) })));
    } else if (a.expected && !planned) {
      const start = this._applianceTime(a.expected.start);
      facts.push(fact(t.planned, fill(t.expected, { start }), fill(t.after, { name: a.expected.after })));
    } else {
      facts.push(fact(t.planned, planned ? this._plannedStart(planned) : t.notPlanned, planned ? fill(t.until, { end: this._applianceTime(planned.end) }) : ""));
    }
    const program = next.program ? `${this._programName(a, next.program)} · ` : "";
    facts.push(fact(t.next, `${kwh(next.energy_kwh)} · ${fmtDuration(next.minutes * 60000)}`, program + (t.sources[next.source] || "")));
    const hint = !a.status_entity ? t.noLearning : !a.energy_entity ? t.noMeter : "";
    const body = `<div class="app-section"><div class="facts">${facts.join("")}${this._followUpField(a, rows)}</div>${this._programTable(a)}${hint ? `<div class="muted">${esc(hint)}</div>` : ""}</div>`;
    return this._cardHtml({ id: a.id, title: a.name, kind: t.kind, now: this._applianceNow(a), body });
  }

  // Finish of the current run, else the planned start, else the reported status.
  _applianceNow(a) {
    const t = this._t.app;
    const text = a.current
      ? fill(t.until, { end: this._applianceTime(a.current.end) })
      : a.planned
        ? fill(t.starts, { start: this._applianceTime(a.planned.start) })
        : "";
    if (text) return `<span class="value now">${esc(text)}</span>`;
    return this._liveValue(a.status_entity ? [a.status_entity] : []);
  }

  _consumerSections(consumers, evccBattery) {
    const t = this._t.consumer;
    const cars = consumers.some((c) => c.kind === "wallbox");
    const evcc = !cars ? "" : evccBattery.length
      ? `<div class="hint"><span>${esc(fill(t.evccBattery, { entities: evccBattery.join(", ") }))}</span></div>`
      : `<div class="muted">${esc(t.evcc)}</div>`;
    return `<div class="section consumer-list"><h2>${esc(t.title)}</h2><div class="desc">${esc(t.intro)}</div>
        <a class="link" href="${INTEGRATION_URL}">${esc(t.add)}</a><div class="muted">${esc(t.addHint)}</div>${evcc}</div>
      ${consumers.map((c) => this._consumerSection(c)).join("")}`;
  }

  _consumerSection(c) {
    const t = this._t.consumer;
    const fact = (label, value, extra = "", attrs = "") =>
      `<div><div class="label">${esc(label)}</div><div class="value"${attrs}>${esc(value)}</div>${extra ? `<div class="extra">${esc(extra)}</div>` : ""}</div>`;
    const facts = [fact(t.power, this._format(c.power_entity), "", ` data-power="${esc(c.power_entity)}"`)];
    if (c.expected_kwh !== null) facts.push(fact(t.expected, `${decimals(c.expected_kwh, 1)} kWh`));
    if (c.kind === "wallbox") facts.push(fact(t.charging, this._chargingText(c), c.protected ? t.protected : ""));
    const [today, tomorrow] = c.temperatures || [];
    const degrees = (v) => `${Number(v).toLocaleString(this._hass.locale?.language || undefined)} °C`;
    if (today !== null && today !== undefined) {
      const next = tomorrow === null || tomorrow === undefined ? "" : fill(t.tomorrow, { value: degrees(tomorrow) });
      facts.push(fact(t.temperature, degrees(today), next));
    }
    const hint = this._consumerHint(c);
    const body = `<div class="app-section"><div class="facts">${facts.join("")}</div>${hint ? `<div class="muted">${esc(hint)}</div>` : ""}</div>`;
    return this._cardHtml({ id: c.id, title: c.name, kind: t.kinds[c.kind] || c.kind, now: this._liveValue([c.power_entity]), body });
  }

  _chargingText(c) {
    const t = this._t.consumer;
    if (!c.start) return t.chargingNone;
    const times = { start: this._applianceTime(c.start), end: this._applianceTime(c.end) };
    return fill(c.charging ? t.chargingUntil : t.chargingPlanned, times);
  }

  _consumerHint(c) {
    const t = this._t.consumer;
    if (c.beyond) return t.beyond;
    if (!c.learned) return t.learning;
    if (c.kind !== "heat_pump") return "";
    if (!c.weather) return t.noWeather;
    return c.curve_days ? "" : t.noCurve;
  }

  _plannedStart(planned) {
    const start = this._applianceTime(planned.start);
    return planned.latest ? fill(this._t.app.latest, { start }) : start;
  }

  _programTable(a) {
    if (!a.programs.length) return "";
    const t = this._t.app;
    const row = (p) =>
      `<tr><td>${esc(this._programName(a, p.program))}</td><td>${esc(p.runs)}</td><td>${p.energy_kwh === null ? "–" : esc(kwh(p.energy_kwh))}</td><td>${esc(fmtDuration(p.minutes * 60000))}</td></tr>`;
    return `<div class="app-table"><table><thead><tr><th>${esc(t.program)}</th><th>${esc(t.runs)}</th><th>${esc(t.energy)}</th><th>${esc(t.duration)}</th></tr></thead><tbody>${a.programs.map(row).join("")}</tbody></table></div>`;
  }

  // Name of a program as Home Assistant shows it for the program entity.
  _programName(a, program) {
    if (!program) return this._t.app.unknownProgram;
    const state = a.program_entity && this._hass.states[a.program_entity];
    return state && this._hass.formatEntityState ? this._hass.formatEntityState(state, program) : program;
  }

  // Time of day, with the weekday unless it is today.
  _applianceTime(iso) {
    const date = new Date(iso);
    const opts = { hour: "2-digit", minute: "2-digit", timeZone: this._hass.config?.time_zone };
    const day = (d) => d.toLocaleDateString("en", { timeZone: opts.timeZone });
    if (day(date) !== day(new Date(Date.now()))) opts.weekday = "short";
    return date.toLocaleString(this._hass.locale?.language || undefined, opts);
  }

  // The blueprints that fit the appliances; all of them while there are none.
  _blueprintSection(rows) {
    const t = this._t.app;
    const names = Object.keys(t.blueprints);
    const fitting = new Set(rows.map((a) => (names.includes(a.integration) ? a.integration : "any_appliance")));
    const items = names
      .filter((name) => !rows.length || fitting.has(name))
      .map((name) => `<li><a href="${blueprintUrl(name)}" target="_blank" rel="noopener noreferrer">${esc(t.blueprints[name])}</a></li>`);
    return `<div class="section"><h2>${esc(t.startTitle)}</h2><div class="muted">${esc(t.startHint)}</div><ul class="blueprints">${items.join("")}</ul></div>`;
  }

  // Load again when an appliance started, finished, was planned or measured.
  _updateAppliances() {
    this.shadowRoot.querySelectorAll("[data-power]").forEach((el) => {
      const text = this._formatSum(el.dataset.power.split(","));
      if (el.textContent !== text) el.textContent = text;
    });
    const states = this._watched && this._watched.map((id) => this._hass.states[id]);
    if (!states || states.every((state, i) => state === this._watchedStates[i])) return;
    const active = this.shadowRoot.activeElement;
    if (active && active.matches("select.follow-up")) return; // the list may be open
    this._watchedStates = states;
    this._renderAppliances();
  }

  // ---- balance --------------------------------------------------------------

  async _renderBalance(main) {
    const t = this._t;
    if (!this._balance) {
      main.innerHTML = `<div class="status">${esc(t.loading)}</div>`;
      try {
        this._balance = await this._hass.callWS({ type: `${DOMAIN}/balance`, entry_id: this._entryId });
      } catch (err) {
        if (this._tab === "balance") main.innerHTML = `<div class="hint"><span>${esc(t.balanceError)}</span></div>`;
        return;
      }
      if (this._tab !== "balance") return;
    }
    const { months, comparable } = this._balance;
    if (!months.length) {
      main.innerHTML = `<div class="hint"><span>${esc(t.balanceEmpty)}</span></div>`;
      return;
    }
    main.innerHTML = this._balanceSummary(months, comparable) + this._balanceAdvice() + `<div class="table-wrap">${this._balanceTable(months)}</div>`
      + `<div class="bal-actions">${this._resetButton("balance")}</div>`;
    main.querySelectorAll(".reset").forEach((b) => b.addEventListener("click", () => this._reset(b, main)));
    main.querySelectorAll("tr.year button").forEach((b) => b.addEventListener("click", () => this._toggleYear(b, main)));
    const box = main.querySelector("details.balance");
    if (box) box.addEventListener("toggle", () => box.isConnected && saveFlag(BALANCE_FLAG, box.open));
  }

  _monthName(key, long = true) {
    const [year, month] = key.split("-").map(Number);
    return new Intl.DateTimeFormat(lang(this._hass), { month: long ? "long" : "short", year: "numeric" }).format(new Date(year, month - 1, 15));
  }

  _balanceSummary(months, comparable) {
    const t = this._t;
    const compared = months.filter((m) => m.cost_none !== undefined);
    if (!comparable || !compared.length) return `<div class="section"><h2>${esc(t.balanceTitle)}</h2><div class="desc">${esc(t.balanceNeeds)}</div></div>`;
    const cur = this._currency();
    const sum = (k) => compared.reduce((a, m) => a + (m[k] || 0), 0);
    const rows = [["none", t.balanceNone, sum("cost_none")], ["simple", t.balanceSimple, sum("cost_simple")]];
    const withRule = compared.some((m) => m.cost_rule !== undefined);
    if (withRule) rows.push(["rule", t.balanceRule, sum("cost_rule")]);
    const fixed = FIXED_TARGETS.map((level) => ({ level, cost: sum(`cost_fixed_${level}`) }));
    const withFixed = compared.every((m) => m[`cost_fixed_${FIXED_TARGETS[0]}`] !== undefined);
    if (withFixed) fixed.forEach(({ level, cost }) => rows.push(["fixed", fill(t.balanceFixed, { level }), cost]));
    rows.push(["actual", t.balanceActual, sum("cost_actual")]);
    const bars = this._costBars(rows);
    const gain = sum("planning_gain");
    let result = fill(gain >= 0 ? t.balanceResult : t.balanceBehind, { saved: money(sum("saved_battery"), cur), gain: money(Math.abs(gain), cur) });
    if (withRule) {
      const ruleGain = sum("rule_gain");
      result += " " + fill(ruleGain >= 0 ? t.balanceRuleAhead : t.balanceRuleBehind, { gain: money(Math.abs(ruleGain), cur) });
    }
    if (withFixed) {
      const best = fixed.reduce((a, b) => (b.cost < a.cost ? b : a));
      const fixedGain = best.cost - sum("cost_actual");
      result += " " + fill(fixedGain >= 0 ? t.balanceFixedAhead : t.balanceFixedBehind, { level: best.level, gain: money(Math.abs(fixedGain), cur) });
    }
    const [hours, total, offline] = ["hours", "total_hours", "offline_hours"].map((k) => Math.round(sum(k)));
    const gaps = total - hours - offline;
    const coverage = [fill(t.balanceHours, { hours, total })];
    if (offline > 0) coverage.push(fill(t.balanceOffline, { hours: offline }));
    if (gaps > 0) coverage.push(fill(t.balanceGaps, { hours: gaps }));
    const since = this._monthName(compared[compared.length - 1].month);
    const holding = this._balanceHolding(compared, since);
    return `<details class="section balance" ${loadFlag(BALANCE_FLAG, false) ? "open" : ""}>
      <summary><h2>${esc(t.balanceTitle)}</h2><div class="desc">${esc(fill(t.balanceSince, { since }))}</div><div class="bal-result">${esc(result)}</div></summary>
      <div class="body">${bars}<div class="bal-hours">${esc(coverage.join(" "))}</div>${holding ? `<div class="bal-hours">${esc(holding)}</div>` : ""}<div class="muted">${esc(t.balanceNote)}</div></div></details>`;
  }

  _costBars(rows) {
    const cur = this._currency();
    const top = Math.max(...rows.map((r) => Math.abs(r[2])), 0.01);
    return rows.map(([cls, label, value]) => `<div class="bal-row ${cls}"><span>${esc(label)}</span>
      <div class="bar" style="width:${Math.max(2, (Math.abs(value) / top) * 100)}%"></div><span class="sum">${money(value, cur)}</span></div>`).join("");
  }

  // What the recommendations would have saved, only for times in the mode "Recommend only".
  _balanceAdvice() {
    const t = this._t;
    const { months, comparable, recommending } = this._balance;
    const found = months.map((m) => m.advice).filter(Boolean);
    if (!comparable || (!found.length && !recommending)) return "";
    const box = (body) => `<div class="section"><h2>${esc(t.adviceTitle)}</h2><div class="desc">${esc(t.adviceText)}</div>${body}</div>`;
    if (!found.length) return box(`<div class="bal-hours">${esc(t.adviceWaiting)}</div>`);
    const sum = (k) => found.reduce((a, m) => a + (Number(m[k]) || 0), 0);
    const gain = sum("actual") - sum("cost");
    const result = fill(gain >= 0 ? t.adviceAhead : t.adviceBehind, { gain: money(Math.abs(gain), this._currency()) });
    const rows = [["none", t.adviceNone, sum("none")], ["simple", t.adviceActual, sum("actual")], ["actual", t.adviceCost, sum("cost")]];
    return box(`<div class="bal-result">${esc(result)}</div>${this._costBars(rows)}<div class="bal-hours">${esc(fill(t.adviceHours, { hours: Math.round(sum("hours")) }))}</div>`);
  }

  // What holding cost in all months together; empty as long as the backend does not tell.
  _balanceHolding(months, since) {
    if (this._balance.standby_measured === false) return this._t.balanceHoldingLearning;
    const loss = sumLoss(months);
    return loss ? fill(this._t.balanceHolding, { since, kwh: `${decimals(loss.kwh, 2)} kWh`, cost: this._lossCost(loss.cost) }) : "";
  }

  _balanceTable(months) {
    const t = this._t;
    const cur = this._currency();
    const keys = ["month", "charged_grid", "charged_pv", "discharged", "export", "savings", "savings_grid", "savings_pv", "planning_gain", "rule_gain"];
    if (months.some((m) => m.hold_loss)) keys.push("hold_loss");
    const value = (m, k) => (k === "savings" ? (m.savings_grid || 0) + (m.savings_pv || 0) : m[k]);
    const cell = (m, k) => {
      const v = value(m, k);
      if (v === undefined || v === null) return "–";
      if (k === "hold_loss") {
        // Several months together could be more than 100 % of the battery: only kWh and money.
        const share = v.percent === undefined ? "" : `${decimals(v.percent, 1)} % · `;
        return `${kwh(v.kwh)}<div class="muted">${esc(share)}${money(v.cost, cur)}</div>`;
      }
      return ["charged_grid", "charged_pv", "discharged", "export"].includes(k) ? kwh(v) : money(v, cur);
    };
    const cells = (m) => keys.slice(1).map((k) => `<td>${cell(m, k)}</td>`).join("");
    const totals = (rows) => {
      const sums = Object.fromEntries(keys.slice(1).map((k) => [k, rows.reduce((a, m) => a + (value(m, k) || 0), 0)]));
      if (keys.includes("hold_loss")) sums.hold_loss = sumLoss(rows);
      return cells(sums);
    };
    const row = (m, attrs = "") => `<tr ${attrs}><td>${esc(this._monthName(m.month))}</td>${cells(m)}</tr>`;
    const years = [...new Set(months.map((m) => m.month.slice(0, 4)))];
    const group = (year) => {
      const rows = months.filter((m) => m.month.startsWith(year));
      const open = this._yearOpen(year, years[0]);
      return `<tr class="year"><td><button aria-expanded="${open}" data-year="${esc(year)}">${esc(year)}</button></td>${totals(rows)}</tr>`
        + rows.map((m) => row(m, `data-of="${esc(year)}" ${open ? "" : "hidden"}`)).join("");
    };
    const several = years.length > 1;
    const body = several ? years.map(group).join("") : months.map((m) => row(m)).join("");
    return `<table class="bal-table"><thead><tr>${keys.map((k) => `<th>${esc(t.balanceCols[k])}</th>`).join("")}</tr></thead>
      <tbody>${body}</tbody><tfoot><tr><td>${esc(several ? t.balanceAll : t.totals)}</td>${totals(months)}</tr></tfoot></table>`;
  }

  // The newest year shows its months at first, past years only their total.
  _yearOpen(year, newest) {
    return this._years?.[year] ?? year === newest;
  }

  _toggleYear(button, main) {
    const open = button.getAttribute("aria-expanded") !== "true";
    this._years = { ...this._years, [button.dataset.year]: open };
    button.setAttribute("aria-expanded", String(open));
    main.querySelectorAll(`tr[data-of="${button.dataset.year}"]`).forEach((tr) => { tr.hidden = !open; });
  }

  _resetButton(group) {
    const reset = this._t.resets[group];
    if (!reset) return "";
    return `<div class="reset-row"><button class="chip reset" data-what="${RESETS[group]}" data-group="${group}">${esc(reset.button)}</button><span class="muted"></span></div>`;
  }

  async _reset(button, main) {
    const what = button.dataset.what;
    const { question } = this._t.resets[button.dataset.group];
    if (!window.confirm(question)) return;
    button.disabled = true;
    await this._hass.callWS({ type: `${DOMAIN}/reset`, entry_id: this._entryId, what });
    button.nextElementSibling.textContent = this._t.resetDone;
    if (button.dataset.group === "balance") {
      this._balance = null;
      setTimeout(() => this._renderBalance(main), 800);
      return;
    }
    this._diagnosis = null;
    setTimeout(() => this._renderDiagnose(main), 800);
  }

  _checkRow(check, labels) {
    const t = this._t;
    const values = {};
    for (const [key, value] of Object.entries(check.params || {})) values[key] = this._diagValue(key, value, labels);
    let text = fill(t.diag[check.id] || check.id, values);
    if (check.id === "history" && check.level !== "ok") text += ` ${t.diag.history_hint}`;
    const icon = { ok: "mdi:check-circle", info: "mdi:information", warn: "mdi:alert", error: "mdi:alert-circle" }[check.level] || "mdi:information";
    return `<div class="check ${esc(check.level)}"><ha-icon icon="${icon}"></ha-icon><span>${esc(text)}</span></div>`;
  }

  _diagValue(key, value, labels) {
    const t = this._t;
    if (value === null || value === undefined) return "–";
    const kinds = {
      price: (v) => this._price(v),
      time: (v) => this._when(v),
      day: (v) => this._day(v),
      money: (v) => this._money(v),
      flag: (v) => (v ? t.yes : t.no),
      field: (v) => (labels[v] && this._localize(`${labels[v]}.data.${v}`)) || v,
      source: (v) => t.sources[v] || v,
    };
    const kind = DIAG_KINDS[key];
    if (kind) return kinds[kind](value);
    if (typeof value === "number") return value.toLocaleString(this._hass.locale?.language || undefined);
    return String(value);
  }


  _price(value) {
    const currency = (this._hass.config && this._hass.config.currency) || "EUR";
    const locale = this._hass.locale?.language || undefined;
    if (["EUR", "CHF"].includes(currency)) return `${(value * 100).toLocaleString(locale, { maximumFractionDigits: 1 })} ct/kWh`;
    return `${value.toLocaleString(locale, { maximumFractionDigits: 3 })} ${currency}/kWh`;
  }

  _money(value) {
    const currency = (this._hass.config && this._hass.config.currency) || "EUR";
    return value.toLocaleString(this._hass.locale?.language || undefined, { style: "currency", currency });
  }

  // "0.24 kWh (4.8 % of the battery), €0.06"; tiny amounts are not shown as zero.
  _lossText(loss) {
    return fill(this._t.lossText, { kwh: `${decimals(loss.kwh, 2)} kWh`, percent: decimals(loss.percent, 1), cost: this._lossCost(loss.cost) });
  }

  _lossCost(cost) {
    return cost > 0 && cost < 0.01 ? fill(this._t.lessThan, { cost: this._money(0.01) }) : this._money(cost);
  }

  _day(iso) {
    const opts = { day: "numeric", month: "long" };
    return new Date(iso).toLocaleDateString(this._hass.locale?.language || undefined, opts);
  }

  _when(iso) {
    const date = new Date(iso);
    const opts = { weekday: "short", hour: "2-digit", minute: "2-digit" };
    return date.toLocaleString(this._hass.locale?.language || undefined, opts);
  }

  _renderModeSelect(holder) {
    const entityId = this._entry().mode;
    const state = entityId && this._hass.states[entityId];
    if (!state) return;
    const label = (option) =>
      (this._hass.formatEntityState && this._hass.formatEntityState(state, option)) || option;
    const select = document.createElement("select");
    select.innerHTML = (state.attributes.options || [])
      .map((o) => `<option value="${esc(o)}" ${o === state.state ? "selected" : ""}>${esc(label(o))}</option>`)
      .join("");
    select.addEventListener("change", () =>
      this._hass.callService("select", "select_option", { entity_id: entityId, option: select.value }),
    );
    holder.appendChild(select);
    const hint = this._t.modeHints[state.state];
    if (!hint) return;
    const extra = document.createElement("div");
    extra.className = "extra";
    extra.textContent = hint;
    holder.appendChild(extra);
  }

  _updateLive() {
    if (!this._entries) return; // still loading
    if (this._card) this._card.hass = this._hass;
    if (this._tab === "overview" && !this.shadowRoot.activeElement) this._renderTiles();
    if (this._tab === "appliances") this._updateAppliances();
    this.shadowRoot.querySelectorAll("ha-form").forEach((form) => {
      form.hass = this._hass;
    });
  }

  // ---- history --------------------------------------------------------------

  async _renderHistory(main) {
    const t = this._t;
    this._hist = this._hist || {
      range: "today", from: dateValue(Date.now() - 7 * DAY_MS), to: dateValue(Date.now()), actions: new Set(ACTIONS), scopes: new Set(["past", "plan"]), onlyEnergy: false, showPower: loadFlag(POWER_FLAG, true), sort: "start", desc: false,
    };
    const h = this._hist;
    const chips = (items, active) =>
      items.map(([key, label, color]) => `<button class="chip ${active(key) ? "on" : ""}" data-key="${key}">${color ? `<span class="dot" style="background:${color}"></span>` : ""}${esc(label)}</button>`).join("");
    const actions = ACTIONS.filter((c) => !OPTIONAL_ACTIONS.includes(c) || (h.rows || []).some((r) => r.code === c));
    main.innerHTML = `<div class="controls">
        <div class="chips range">${chips(Object.entries(t.ranges), (k) => k === h.range)}</div>
        ${h.range === "custom" ? `<div class="dates"><label>${esc(t.rangeFrom)} <input type="date" class="from" value="${h.from}"></label>
          <label>${esc(t.rangeTo)} <input type="date" class="to" value="${h.to}"></label></div>` : ""}
        <div class="chips scope">${chips(Object.entries(t.scopes), (k) => h.scopes.has(k))}</div>
        <div class="chips act-filter">${chips(actions.map((c) => [c, this._actionLabel(c), ACTION_COLORS[c]]), (k) => h.actions.has(k))}</div>
        <div class="chips energy">${chips([["energy", t.onlyEnergy], ["power", t.showPower]], (k) => (k === "power" ? h.showPower : h.onlyEnergy))}</div>
      </div><div class="table-wrap"><div class="status" style="padding:16px">${esc(t.loading)}</div></div>
      <div class="muted">${esc(t.historyHint)}</div>`;
    const toggle = (set, key) => (set.has(key) ? set.delete(key) : set.add(key));
    main.querySelectorAll(".range .chip").forEach((b) => b.addEventListener("click", () => { h.range = b.dataset.key; h.rows = null; this._renderHistory(main); }));
    main.querySelectorAll(".dates input").forEach((input) => input.addEventListener("change", () => {
      if (!input.value) return;
      h[input.classList.contains("from") ? "from" : "to"] = input.value;
      this._renderHistory(main);
    }));
    main.querySelectorAll(".scope .chip").forEach((b) => b.addEventListener("click", () => { toggle(h.scopes, b.dataset.key); this._renderHistory(main); }));
    main.querySelectorAll(".act-filter .chip").forEach((b) => b.addEventListener("click", () => { toggle(h.actions, b.dataset.key); this._renderHistory(main); }));
    main.querySelectorAll(".energy .chip").forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.key === "power") {
        h.showPower = !h.showPower;
        saveFlag(POWER_FLAG, h.showPower);
      } else h.onlyEnergy = !h.onlyEnergy;
      this._renderHistory(main);
    }));
    const rowsFor = `${this._entryId}:${h.range}${h.range === "custom" ? `:${h.from}:${h.to}` : ""}`;
    if (!h.rows || h.rowsFor !== rowsFor) {
      h.rows = await this._loadTimeline(...rangeWindow(h.range, h.from, h.to));
      h.rowsFor = rowsFor;
      if (h.rows.some((r) => OPTIONAL_ACTIONS.includes(r.code))) return this._renderHistory(main);
    }
    if (h.lossOpen && h.rows.some((r) => r.code === "h")) {
      main.lastElementChild.textContent = `${t.historyHint} ${t.holdLearning}`;
    }
    this._renderHistoryTable(main.querySelector(".table-wrap"));
  }

  _actionLabel(code) {
    return this._t.actions[code] || code;
  }

  // Past rows from the recorder; planned rows, wake-ups and appliances from the integration.
  async _loadTimeline(start, end) {
    const now = Date.now();
    let timeline = { planned: [], wakes: [], appliances: [] };
    try {
      timeline = await this._hass.callWS({ type: `${DOMAIN}/timeline`, entry_id: this._entryId });
      this._hist.lossOpen = timeline.standby_measured === false;
    } catch (err) {
      // older backend or not loaded: past rows only
    }
    const past = start < now ? await this._loadHistory(start, Math.min(end, now)) : { rows: [], price: [] };
    const planned = end > now ? plannedRows(timeline.planned, Math.max(start, now), end) : [];
    const rows = past.rows.map((r) => ({ ...r, loss: pastLoss(r, timeline.holding) }));
    return [...rows, ...wakeRows(timeline.wakes, start, Math.min(end, now)), ...planned, ...applianceRows(timeline.appliances, start, end, past.price)];
  }

  async _loadHistory(start, end) {
    const e = this._entry();
    const ids = [e.action, e.soc, e.current_price, e.charged_grid, e.charged_pv, e.discharged, e.savings_total].filter(Boolean);
    let raw = {};
    try {
      raw = await this._hass.callWS({
        type: "history/history_during_period",
        start_time: new Date(start).toISOString(),
        end_time: new Date(end).toISOString(),
        entity_ids: ids,
        minimal_response: true,
        no_attributes: true,
        significant_changes_only: false,
      });
    } catch (err) {
      return { rows: [], price: [] };
    }
    const series = (id) => toSeries(raw[id]);
    const rows = buildRows(series(e.action), end, {
      soc: series(e.soc), price: series(e.current_price), grid: series(e.charged_grid),
      pv: series(e.charged_pv), out: series(e.discharged), savings: series(e.savings_total),
    });
    return { rows, price: series(e.current_price) };
  }

  _visibleRows() {
    const h = this._hist;
    return sortRows(
      h.rows.filter((r) => h.actions.has(r.code)
        && h.scopes.has(r.planned ? "plan" : "past")
        && (!h.onlyEnergy || r.code === "a" || r.grid + r.pv + r.out > 0.005)),
      h.sort,
      h.desc,
    );
  }

  _renderHistoryTable(wrap) {
    const t = this._t;
    const h = this._hist;
    const rows = this._visibleRows();
    if (!rows.length) {
      wrap.innerHTML = `<div class="status" style="padding:16px">${esc(t.noHistory)}</div>`;
      return;
    }
    const time = this._timeFormat();
    const keys = ["start", "end", "duration", "action", "soc", "grid", "power", "pv", "out", "price", "savings"]
      .filter((k) => k !== "power" || h.showPower);
    const arrow = (k) => (h.sort === k ? (h.desc ? " ▾" : " ▴") : "");
    const body = rows.map((r, i) => this._nowLine(rows, i, time, keys.length) + this._historyRow(r, time, keys.length)).join("");
    wrap.innerHTML = `<table><thead><tr>${keys.map((k) => `<th data-key="${k}">${esc(t.columns[k])}${arrow(k)}</th>`).join("")}</tr></thead>
      <tbody>${body}</tbody><tfoot>${this._totals(rows)}</tfoot></table>`;
    wrap.querySelectorAll("th").forEach((th) => th.addEventListener("click", () => {
      // First click: largest / newest first; text columns alphabetically.
      h.desc = h.sort === th.dataset.key ? !h.desc : th.dataset.key !== "action";
      h.sort = th.dataset.key;
      this._renderHistoryTable(wrap);
    }));
  }

  // Divider between past and planned rows when sorted by time.
  _nowLine(rows, index, time, span) {
    if (this._hist.sort !== "start" || index === 0 || !rows[index].planned === !rows[index - 1].planned) return "";
    return `<tr class="now-row"><td colspan="${span}"><span>${esc(this._t.now)} · ${esc(time(Date.now()))}</span></td></tr>`;
  }

  // Appliances run while the battery does something else: not part of the sums.
  _totals(all) {
    const t = this._t;
    const rows = all.filter((r) => r.code !== "a");
    const groups = [[t.totalsPast, rows.filter((r) => !r.planned)], [t.totalsPlan, rows.filter((r) => r.planned)]]
      .filter(([, list]) => list.length);
    const line = ([label, list]) => {
      const sum = (k) => list.reduce((a, r) => a + (r[k] || 0), 0);
      return `<tr><td>${esc(groups.length > 1 ? label : t.totals)}</td><td></td><td>${fmtDuration(sum("duration"))}</td><td></td><td></td>
        <td>${kwh(sum("grid"))}</td>${this._hist.showPower ? "<td></td>" : ""}<td>${kwh(sum("pv"))}</td><td>${kwh(sum("out"))}</td><td></td><td>${money(sum("savings"), this._currency())}</td></tr>`;
    };
    return groups.map(line).join("");
  }

  _historyRow(r, time, span = 11) {
    const soc = r.socStart === null || r.socStart === undefined ? "–" : `${Math.round(r.socStart)} → ${Math.round(r.socEnd ?? r.socStart)} %`;
    const price = r.price === null || r.price === undefined ? "–" : `${decimals(r.price * 100, 1)} ct`;
    const mark = r.planned ? `<ha-icon class="plan-icon" icon="mdi:clock-outline" title="${esc(this._t.planned)}"></ha-icon>` : "";
    const reason = this._rowText(r, time);
    const cls = [r.planned ? "planned" : "", reason ? "has-reason" : ""].join(" ").trim();
    const why = reason ? `<tr class="${r.planned ? "planned " : ""}reason-row"><td colspan="${span}"><div class="why">↳ ${esc(reason)}</div></td></tr>` : "";
    return `<tr class="${cls}"><td>${mark}${esc(time(r.start))}</td><td>${esc(time(r.end))}</td><td>${fmtDuration(r.duration)}</td>
      <td><span class="chip-dot" style="display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;background:${ACTION_COLORS[r.code]}"></span>${esc(r.run ? r.run.name : this._actionLabel(r.code))}</td>
      <td>${soc}</td><td>${kwh(r.grid)}</td>${this._hist.showPower ? `<td>${kw(chargePower(r))}</td>` : ""}<td>${kwh(r.pv)}</td><td>${kwh(r.out)}</td><td>${price}</td><td>${money(r.savings, this._currency())}</td></tr>${why}`;
  }

  // Why the row is there; a hold also says what it costs.
  _rowText(r, time) {
    if (r.run) return this._runText(r.run);
    const reason = this._reason(r.reason, time);
    if (!r.loss || r.loss.kwh < MIN_LOSS_KWH) return reason;
    const loss = fill(r.planned ? this._t.holdLoss : this._t.holdLossPast, { loss: this._lossText(r.loss) });
    return reason ? `${reason}. ${loss}` : loss;
  }

  // Name (its column may be out of sight on a phone), program, state and energy of a run.
  _runText(run) {
    const t = this._t.runs;
    const measured = run.energy_kwh !== null && run.energy_kwh !== undefined;
    const text = measured ? fill(t[run.state], { energy: `${decimals(run.energy_kwh, 2)} kWh`, after: run.after }) : t.noEnergy[run.state];
    return `${run.name}: ${run.program ? `${this._programName(run, run.program)} · ` : ""}${text}`;
  }

  _reason(reason, time) {
    if (!reason) return "";
    const values = {};
    for (const [key, value] of Object.entries(reason.params || {})) {
      if (value === null || value === undefined) values[key] = "–";
      else if (key === "at") values[key] = time(Date.parse(value));
      else values[key] = this._price(value);
    }
    return fill(this._t.reasons[reason.id] || reason.id, values);
  }

  _currency() {
    return (this._hass.config && this._hass.config.currency) || "EUR";
  }

  _timeFormat() {
    const tz = this._hass.config && this._hass.config.time_zone;
    const options = { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: tz || undefined };
    let formatter;
    try {
      formatter = new Intl.DateTimeFormat(lang(this._hass), options);
    } catch (e) {
      formatter = new Intl.DateTimeFormat(lang(this._hass), { ...options, timeZone: undefined });
    }
    return (ms) => formatter.format(new Date(ms));
  }

  // ---- settings -------------------------------------------------------------

  async _loadSettings() {
    if (this._sections) return;
    const result = await this._hass.callWS({ type: `${DOMAIN}/settings`, entry_id: this._entryId });
    this._sections = result.sections;
    this._devices = result.devices;
    this._formData = Object.fromEntries([...this._sections, ...this._devices].map((s) => [s.name, s.data]));
  }

  async _renderSettings(main) {
    if (!this._sections) main.innerHTML = `<div class="status">${esc(this._t.loading)}</div>`;
    await this._loadSettings();
    if (this._tab !== "settings") return;
    main.innerHTML = "";
    for (const section of this._sections) main.appendChild(this._sectionCard(section));
  }

  _sectionCard(section) {
    const t = this._t;
    const { title, text: description } = t.groups[section.name] || { title: section.name, text: "" };
    const card = document.createElement("div");
    card.className = "section";
    card.innerHTML = `<h2>${esc(title)}</h2>${description ? `<div class="desc">${esc(description)}</div>` : ""}${this._formHtml()}`;
    const form = this._bindForm(section, card.querySelector(".form"));
    card.querySelector("button").addEventListener("click", () => this._save(section, card, form));
    return card;
  }

  _formHtml() {
    return `<div class="form"></div><div class="errors"></div>
      <div class="actions"><button>${esc(this._t.save)}</button><span class="status"></span></div>`;
  }

  _bindForm(section, holder) {
    const form = document.createElement("ha-form");
    form.computeLabel = (schema) => this._label(section, schema, "data");
    // Bold text (Markdown) is only rendered by the dialogs of Home Assistant.
    form.computeHelper = (schema) => this._label(section, schema, "data_description").replaceAll("**", "");
    form.localizeValue = (key) => this._localize(`selector.${key}`);
    form.hass = this._hass;
    form.schema = section.schema;
    form.data = this._formData[section.name];
    form.addEventListener("value-changed", (ev) => {
      this._formData[section.name] = ev.detail.value;
      form.data = ev.detail.value;
    });
    holder.appendChild(form);
    return form;
  }

  // Other fields for the same section or device.
  _useForm(section, form, next) {
    Object.assign(section, next);
    this._formData[section.name] = section.data;
    form.schema = section.schema;
    form.data = section.data;
  }

  _showErrors(holder, errors, path) {
    const codes = Object.entries(errors || {});
    holder.innerHTML = codes
      .map(([field, code]) => esc(this._localize(`${path}.${code}`) || `${field}: ${code}`))
      .join("<br>");
    return codes.length > 0;
  }

  // Texts come from the setup step each field belongs to (paths sent by the server).
  _label(section, schema, kind) {
    if (schema.type === "expandable") {
      const key = (section.section_titles || {})[schema.name];
      return kind === "data" ? (key && this._localize(key)) || (this._t.blocks || {})[schema.name] || schema.name : "";
    }
    const base = (section.labels || {})[schema.name];
    return (base && this._localize(`${base}.${kind}.${schema.name}`)) || (kind === "data" ? schema.name : "");
  }

  async _save(section, card, form) {
    const t = this._t;
    const status = card.querySelector(".status");
    const errors = card.querySelector(".errors");
    status.textContent = t.saving;
    errors.textContent = "";
    const result = await this._hass.callWS({
      type: `${DOMAIN}/save`,
      entry_id: this._entryId,
      section: section.name,
      ...(section.shape ? { shape: section.shape } : {}),
      data: this._formData[section.name],
    });
    status.textContent = "";
    if (this._showErrors(errors, result.errors, "options.error")) return;
    if (result.form) {
      this._useForm(section, form, result.form);
      if (!result.saved) {
        errors.textContent = t.system.changed;
        return;
      }
    }
    status.textContent = t.saved;
    this._sections = null; // reload values (e.g. mode option mapping) on next visit
  }
}

if (!customElements.get("smart-battery-planner-panel")) {
  customElements.define("smart-battery-planner-panel", SmartBatteryPlannerPanel);
}
}
