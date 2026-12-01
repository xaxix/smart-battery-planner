/*
 * Smart Battery Planner sidebar panel: overview and settings of every instance.
 * Settings use the same sections, fields, validation and translations as the
 * options flow (websocket API "smart_battery_planner/*"); no external libraries.
 */
(() => {
const DOMAIN = "smart_battery_planner";
const INTEGRATION_URL = `/config/integrations/integration/${DOMAIN}`;

const TEXT = {
  de: {
    title: "Battery Planner",
    overview: "Übersicht",
    settings: "Einstellungen",
    instance: "Instanz",
    action: "Aktion",
    mode: "Modus",
    soc: "Ladestand",
    source: "Quelle",
    price: "Preis jetzt",
    storedCost: "Kosten gespeicherte Energie",
    storedCostHint: "pro kWh in der Batterie",
    savingsToday: "Ersparnis heute",
    savingsTotal: "Ersparnis gesamt",
    efficiency: "Gemessener Wirkungsgrad",
    assistant: "Anlage & Assistent",
    assistantTitle: "Anlage geändert? Felder neu vorbelegen lassen",
    assistantHint: "Hast du ein Gerät getauscht, eine Mess-Steckdose ergänzt oder eine Integration neu eingerichtet? Der Assistent fragt kurz, wie deine Anlage aufgebaut ist, und schlägt danach für alle Felder passende Entitäten vor – nur von den Geräten, die du angibst. Du prüfst die Vorschläge und speicherst sie.",
    assistantPath: "So geht's: Assistent öffnen → Konfigurieren → Anlage & Assistent.",
    openIntegration: "Assistent öffnen",
    save: "Speichern",
    saving: "Speichert …",
    saved: "Gespeichert – die Integration lädt mit den neuen Einstellungen.",
    noEntries: "Noch keine Instanz eingerichtet. Einstellungen → Geräte & Dienste → Integration hinzufügen → Smart Battery Planner.",
    noCard: "Die Karte ist noch nicht geladen – Seite bitte neu laden.",
    loading: "Lädt …",
    sources: { sensor: "Sensor", fallback: "Zweiter Sensor", estimated: "Geschätzt", stale: "Letzter Wert" },
    history: "Historie",
    actions: { c: "Aus Netz laden", h: "Halten", d: "Entladen", f: "PV einspeisen" },
    ranges: { today: "Heute", yesterday: "Gestern", week: "7 Tage", month: "30 Tage" },
    onlyEnergy: "Nur mit Energiefluss",
    columns: { start: "Beginn", end: "Ende", duration: "Dauer", action: "Aktion", soc: "Ladestand",
      grid: "Aus Netz geladen", pv: "Aus PV geladen", out: "Entladen", price: "Ø Preis", savings: "Ersparnis" },
    totals: "Summe",
    noHistory: "Für diesen Zeitraum gibt es keine Einträge.",
    historyHint: "Daten aus dem Verlauf von Home Assistant – so weit er gespeichert ist (Standard: 10 Tage).",
  },
  en: {
    title: "Battery Planner",
    overview: "Overview",
    settings: "Settings",
    instance: "Instance",
    action: "Action",
    mode: "Mode",
    soc: "State of charge",
    source: "Source",
    price: "Price now",
    storedCost: "Cost of stored energy",
    storedCostHint: "per kWh in the battery",
    savingsToday: "Savings today",
    savingsTotal: "Savings total",
    efficiency: "Measured efficiency",
    assistant: "Installation & assistant",
    assistantTitle: "Installation changed? Pre-fill the fields again",
    assistantHint: "Replaced a device, added a smart plug or set up a new integration? The assistant briefly asks how your installation is built and then suggests matching entities for every field – only from the devices you name. You review the suggestions and save them.",
    assistantPath: "How: Open assistant → Configure → Installation & assistant.",
    openIntegration: "Open assistant",
    save: "Save",
    saving: "Saving …",
    saved: "Saved – the integration reloads with the new settings.",
    noEntries: "No instance set up yet. Settings → Devices & services → Add integration → Smart Battery Planner.",
    noCard: "The card is not loaded yet – please reload the page.",
    loading: "Loading …",
    sources: { sensor: "Sensor", fallback: "Second sensor", estimated: "Estimated", stale: "Last value" },
    history: "History",
    actions: { c: "Charge from grid", h: "Hold", d: "Discharge", f: "Feed in PV" },
    ranges: { today: "Today", yesterday: "Yesterday", week: "7 days", month: "30 days" },
    onlyEnergy: "Only with energy flow",
    columns: { start: "Start", end: "End", duration: "Duration", action: "Action", soc: "State of charge",
      grid: "Charged from grid", pv: "Charged from PV", out: "Discharged", price: "Avg. price", savings: "Savings" },
    totals: "Total",
    noHistory: "No entries for this period.",
    historyHint: "Data from the Home Assistant history – as far as it is stored (default: 10 days).",
  },
};

const lang = (hass) => (((hass && (hass.locale?.language || hass.language)) || "en").startsWith("de") ? "de" : "en");

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// ---- history helpers (pure) ------------------------------------------------

const ACTIONS = ["c", "h", "d", "f"];
const ACTION_CODES = { charge: "c", hold: "h", discharge: "d", feed_in: "f" };
const ACTION_COLORS = { c: "#1e88e5", h: "#90caf9", d: "#fb8c00", f: "#26a69a" };
const DAY_MS = 86400000;

function rangeWindow(range) {
  const now = Date.now();
  const midnight = new Date();
  midnight.setHours(0, 0, 0, 0);
  const today = midnight.getTime();
  if (range === "yesterday") return [today - DAY_MS, today];
  if (range === "week") return [now - 7 * DAY_MS, now];
  if (range === "month") return [now - 30 * DAY_MS, now];
  return [today, now];
}

// History rows (minimal response) -> sorted [ms, state] pairs.
function toSeries(rows) {
  return (rows || [])
    .map((r) => [r.lu !== undefined ? r.lu * 1000 : Date.parse(r.last_updated || r.last_changed), r.s !== undefined ? r.s : r.state])
    .filter((p) => !Number.isNaN(p[0]))
    .sort((a, b) => a[0] - b[0]);
}

// Last numeric value at or before ms (null if none).
function valueAt(series, ms) {
  let value = null;
  for (const [t, v] of series) {
    if (t > ms) break;
    const n = parseFloat(v);
    if (!Number.isNaN(n)) value = n;
  }
  return value;
}

function delta(series, start, end) {
  const a = valueAt(series, start);
  const b = valueAt(series, end);
  return a === null || b === null ? 0 : Math.max(0, b - a);
}

// Time weighted average of a numeric series within [start, end).
function average(series, start, end) {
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
}

// One row per period of the same planned action.
function buildRows(actions, end, s) {
  const periods = [];
  for (const [t, state] of actions) {
    const code = ACTION_CODES[state];
    if (!code) continue;
    const last = periods[periods.length - 1];
    if (last && last.code === code) continue;
    if (last) last.end = t;
    periods.push({ code, start: t, end });
  }
  return periods.map((p) => ({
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
  }));
}

const SORT_KEYS = { action: (r) => r.code, soc: (r) => r.socStart ?? -1, price: (r) => r.price ?? -1 };

function sortRows(rows, key, desc) {
  const get = SORT_KEYS[key] || ((r) => r[key]);
  const sorted = [...rows].sort((a, b) => (get(a) > get(b) ? 1 : get(a) < get(b) ? -1 : 0));
  return desc ? sorted.reverse() : sorted;
}

const kwh = (value) => (value > 0.0005 ? `${value.toFixed(2)} kWh` : "–");
const CURRENCY_SIGNS = { EUR: "€", USD: "$", GBP: "£", CHF: "CHF" };
const money = (value, currency) =>
  Math.abs(value) > 0.0005 ? `${value.toFixed(2)} ${CURRENCY_SIGNS[currency] || currency || "€"}` : "–";

function fmtDuration(ms) {
  const minutes = Math.round(ms / 60000);
  const h = Math.floor(minutes / 60);
  return h ? `${h} h ${String(minutes % 60).padStart(2, "0")} min` : `${minutes} min`;
}

// ha-form and the selectors are lazy loaded by the frontend; an entities card
// editor pulls them in, so the panel can use them even when opened first.
async function ensureFormElements() {
  if (customElements.get("ha-form")) return;
  try {
    const helpers = await window.loadCardHelpers();
    const card = await helpers.createCardElement({ type: "entities", entities: [] });
    if (card.constructor.getConfigElement) await card.constructor.getConfigElement();
  } catch (e) {
    // fall through: wait a moment for the element below
  }
  await Promise.race([customElements.whenDefined("ha-form"), new Promise((r) => setTimeout(r, 3000))]);
}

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
    return TEXT[lang(this._hass)];
  }

  async _init() {
    this._renderShell();
    await ensureFormElements();
    try {
      await Promise.all([
        this._hass.loadBackendTranslation("options", DOMAIN),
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
        .tabs { display: flex; gap: 4px; padding: 8px 16px 0; max-width: 1100px; margin: 0 auto; }
        .tabs button { font: inherit; padding: 10px 16px; border: none; background: none; color: var(--secondary-text-color); border-bottom: 2px solid transparent; cursor: pointer; }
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
        .chip.on { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
        .chip .dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 6px; box-shadow: 0 0 0 1.5px rgba(255,255,255,.85); }
        .table-wrap { overflow-x: auto; background: var(--card-background-color); border-radius: 12px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.12)); }
        table { border-collapse: collapse; width: 100%; font-size: .92em; color: inherit; }
        th, td { padding: 8px 10px; text-align: right; white-space: nowrap; border-bottom: 1px solid var(--divider-color); }
        th { position: sticky; top: 0; background: var(--card-background-color); color: var(--secondary-text-color); font-weight: 500; cursor: pointer; user-select: none; }
        th:nth-child(-n+4), td:nth-child(-n+4) { text-align: left; }
        tfoot td { font-weight: 600; border-bottom: none; }
        .muted { color: var(--secondary-text-color); font-size: .85em; margin-top: 8px; }
        .hint-text p { margin: 6px 0 0; color: var(--secondary-text-color); }
        .hint-text .path { font-size: .9em; }
      </style>
      <div class="toolbar"><ha-menu-button></ha-menu-button><h1>${esc(t.title)}</h1><span class="picker"></span></div>
      <div class="tabs">
        <button data-tab="overview">${esc(t.overview)}</button>
        <button data-tab="history">${esc(t.history)}</button>
        <button data-tab="settings">${esc(t.settings)}</button>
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
      this._render();
    });
  }

  // ---- overview -------------------------------------------------------------

  _renderOverview(main) {
    const t = this._t;
    main.innerHTML = `<div class="tiles"></div><div class="card"></div>
      <div class="hint"><div class="hint-text"><strong>${esc(t.assistantTitle)}</strong><p>${esc(t.assistantHint)}</p><p class="path">${esc(t.assistantPath)}</p></div><a class="link" href="${INTEGRATION_URL}">${esc(t.openIntegration)}</a></div>`;
    main.querySelector(".link").addEventListener("click", (ev) => {
      ev.preventDefault();
      history.pushState(null, "", INTEGRATION_URL);
      window.dispatchEvent(new CustomEvent("location-changed"));
    });
    const holder = main.querySelector(".card");
    const entry = this._entry();
    if (customElements.get("smart-battery-planner-card") && entry.action) {
      const card = document.createElement("smart-battery-planner-card");
      card.setConfig({ entity: entry.action });
      card.hass = this._hass;
      holder.appendChild(card);
      this._card = card;
    } else {
      holder.innerHTML = `<div class="hint"><span>${esc(t.noCard)}</span></div>`;
      this._card = null;
    }
    this._renderTiles();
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
    const tile = (label, value, extra = "") =>
      `<div class="tile"><div class="label">${esc(label)}</div><div class="value">${esc(value)}</div>${extra ? `<div class="extra">${esc(extra)}</div>` : ""}</div>`;
    tiles.innerHTML = [
      tile(t.action, this._format(e.action)),
      `<div class="tile mode"><div class="label">${esc(t.mode)}</div></div>`,
      tile(t.soc, this._format(e.soc), source ? `${t.source}: ${t.sources[source] || source}` : ""),
      tile(t.price, this._format(e.current_price)),
      tile(t.storedCost, this._format(e.stored_cost), t.storedCostHint),
      tile(t.savingsToday, this._format(e.savings_today)),
      tile(t.savingsTotal, this._format(e.savings_total)),
      tile(t.efficiency, this._format(e.efficiency)),
    ].join("");
    this._renderModeSelect(tiles.querySelector(".mode"));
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
  }

  _updateLive() {
    if (this._card) this._card.hass = this._hass;
    if (this._tab === "overview" && !this.shadowRoot.activeElement) this._renderTiles();
    this.shadowRoot.querySelectorAll("ha-form").forEach((form) => {
      form.hass = this._hass;
    });
  }

  // ---- history --------------------------------------------------------------

  async _renderHistory(main) {
    const t = this._t;
    this._hist = this._hist || { range: "today", actions: new Set(["c", "h", "d", "f"]), onlyEnergy: false, sort: "start", desc: true };
    const h = this._hist;
    const chips = (items, active) =>
      items.map(([key, label, color]) => `<button class="chip ${active(key) ? "on" : ""}" data-key="${key}">${color ? `<span class="dot" style="background:${color}"></span>` : ""}${esc(label)}</button>`).join("");
    main.innerHTML = `<div class="controls">
        <div class="chips range">${chips(Object.entries(t.ranges), (k) => k === h.range)}</div>
        <div class="chips act-filter">${chips(ACTIONS.map((c) => [c, this._actionLabel(c), ACTION_COLORS[c]]), (k) => h.actions.has(k))}</div>
        <div class="chips energy">${chips([["energy", t.onlyEnergy]], () => h.onlyEnergy)}</div>
      </div><div class="table-wrap"><div class="status" style="padding:16px">${esc(t.loading)}</div></div>
      <div class="muted">${esc(t.historyHint)}</div>`;
    main.querySelectorAll(".range .chip").forEach((b) => b.addEventListener("click", () => { h.range = b.dataset.key; h.rows = null; this._renderHistory(main); }));
    main.querySelectorAll(".act-filter .chip").forEach((b) => b.addEventListener("click", () => {
      if (h.actions.has(b.dataset.key)) h.actions.delete(b.dataset.key);
      else h.actions.add(b.dataset.key);
      this._renderHistory(main);
    }));
    main.querySelector(".energy .chip").addEventListener("click", () => { h.onlyEnergy = !h.onlyEnergy; this._renderHistory(main); });
    if (!h.rows || h.rowsFor !== `${this._entryId}:${h.range}`) {
      h.rows = await this._loadHistory(h.range);
      h.rowsFor = `${this._entryId}:${h.range}`;
    }
    this._renderHistoryTable(main.querySelector(".table-wrap"));
  }

  _actionLabel(code) {
    return this._t.actions[code] || code;
  }

  async _loadHistory(range) {
    const e = this._entry();
    const [start, end] = rangeWindow(range);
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
      return [];
    }
    const series = (id) => toSeries(raw[id]);
    return buildRows(series(e.action), end, {
      soc: series(e.soc), price: series(e.current_price), grid: series(e.charged_grid),
      pv: series(e.charged_pv), out: series(e.discharged), savings: series(e.savings_total),
    });
  }

  _renderHistoryTable(wrap) {
    const t = this._t;
    const h = this._hist;
    const rows = sortRows(
      h.rows.filter((r) => h.actions.has(r.code) && (!h.onlyEnergy || r.grid + r.pv + r.out > 0.005)),
      h.sort,
      h.desc,
    );
    if (!rows.length) {
      wrap.innerHTML = `<div class="status" style="padding:16px">${esc(t.noHistory)}</div>`;
      return;
    }
    const time = this._timeFormat();
    const keys = ["start", "end", "duration", "action", "soc", "grid", "pv", "out", "price", "savings"];
    const arrow = (k) => (h.sort === k ? (h.desc ? " ▾" : " ▴") : "");
    const sum = (k) => rows.reduce((a, r) => a + (r[k] || 0), 0);
    wrap.innerHTML = `<table><thead><tr>${keys.map((k) => `<th data-key="${k}">${esc(t.columns[k])}${arrow(k)}</th>`).join("")}</tr></thead>
      <tbody>${rows.map((r) => this._historyRow(r, time)).join("")}</tbody>
      <tfoot><tr><td>${esc(t.totals)}</td><td></td><td>${fmtDuration(sum("duration"))}</td><td></td><td></td>
        <td>${kwh(sum("grid"))}</td><td>${kwh(sum("pv"))}</td><td>${kwh(sum("out"))}</td><td></td><td>${money(sum("savings"), this._currency())}</td></tr></tfoot></table>`;
    wrap.querySelectorAll("th").forEach((th) => th.addEventListener("click", () => {
      // First click: largest / newest first; the action column alphabetically.
      h.desc = h.sort === th.dataset.key ? !h.desc : th.dataset.key !== "action";
      h.sort = th.dataset.key;
      this._renderHistoryTable(wrap);
    }));
  }

  _historyRow(r, time) {
    const soc = r.socStart === null ? "–" : `${Math.round(r.socStart)} → ${Math.round(r.socEnd ?? r.socStart)} %`;
    const price = r.price === null ? "–" : `${(r.price * 100).toFixed(1)} ct`;
    return `<tr><td>${esc(time(r.start))}</td><td>${esc(time(r.end))}</td><td>${fmtDuration(r.duration)}</td>
      <td><span class="chip-dot" style="display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;background:${ACTION_COLORS[r.code]}"></span>${esc(this._actionLabel(r.code))}</td>
      <td>${soc}</td><td>${kwh(r.grid)}</td><td>${kwh(r.pv)}</td><td>${kwh(r.out)}</td><td>${price}</td><td>${money(r.savings, this._currency())}</td></tr>`;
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

  async _renderSettings(main) {
    const t = this._t;
    if (!this._sections) {
      main.innerHTML = `<div class="status">${esc(t.loading)}</div>`;
      const result = await this._hass.callWS({ type: `${DOMAIN}/settings`, entry_id: this._entryId });
      this._sections = result.sections;
      this._formData = Object.fromEntries(this._sections.map((s) => [s.name, s.data]));
    }
    main.innerHTML = "";
    for (const section of this._sections) main.appendChild(this._sectionCard(section));
  }

  _sectionCard(section) {
    const t = this._t;
    const step = `options.step.${section.name}`;
    const card = document.createElement("div");
    card.className = "section";
    const description = this._localize(`${step}.description`).replace(/\{[^}]+\}/g, "–");
    card.innerHTML = `<h2>${esc(this._localize(`${step}.title`) || section.name)}</h2>
      ${description ? `<div class="desc">${esc(description)}</div>` : ""}
      <div class="form"></div><div class="errors"></div>
      <div class="actions"><button>${esc(t.save)}</button><span class="status"></span></div>`;
    const form = document.createElement("ha-form");
    form.computeLabel = (schema, _data, options) => this._label(step, schema, options, "data");
    form.computeHelper = (schema, options) => this._label(step, schema, options, "data_description");
    form.localizeValue = (key) => this._localize(`selector.${key}`);
    form.hass = this._hass;
    form.schema = section.schema;
    form.data = this._formData[section.name];
    form.addEventListener("value-changed", (ev) => {
      this._formData[section.name] = ev.detail.value;
      form.data = ev.detail.value;
    });
    card.querySelector(".form").appendChild(form);
    card.querySelector("button").addEventListener("click", () => this._save(section, card));
    return card;
  }

  _label(step, schema, options, kind) {
    const path = (options && options.path) || [];
    if (schema.type === "expandable") {
      return kind === "data" ? this._localize(`${step}.sections.${schema.name}.name`) || schema.name : "";
    }
    const key = path.length ? `${step}.sections.${path[0]}.${kind}.${schema.name}` : `${step}.${kind}.${schema.name}`;
    return this._localize(key) || (kind === "data" ? schema.name : "");
  }

  async _save(section, card) {
    const t = this._t;
    const status = card.querySelector(".status");
    const errors = card.querySelector(".errors");
    status.textContent = t.saving;
    errors.textContent = "";
    const result = await this._hass.callWS({
      type: `${DOMAIN}/save`,
      entry_id: this._entryId,
      section: section.name,
      data: this._formData[section.name],
    });
    const codes = Object.entries(result.errors || {});
    if (codes.length) {
      status.textContent = "";
      errors.innerHTML = codes
        .map(([field, code]) => esc(this._localize(`options.error.${code}`) || `${field}: ${code}`))
        .join("<br>");
      return;
    }
    status.textContent = t.saved;
    this._sections = null; // reload values (e.g. mode option mapping) on next visit
  }
}

if (!customElements.get("smart-battery-planner-panel")) {
  customElements.define("smart-battery-planner-panel", SmartBatteryPlannerPanel);
}
})();
