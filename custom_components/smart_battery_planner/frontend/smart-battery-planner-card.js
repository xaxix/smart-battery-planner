/*
 * Smart Battery Planner card - prices, plan, PV and state of charge in one chart.
 * Shipped with the integration (no extra installation, no external libraries).
 * Data: attribute "forecast" of the integration's "Action" sensor plus the
 * recorder history of the state-of-charge and PV sensors (actual values).
 */
const CARD_TYPE = "smart-battery-planner-card";

const TEXT = {
  de: {
    name: "Batterieplan",
    description: "Strompreise, geplante Aktionen, PV und Ladestand in einem Diagramm.",
    price: "Preis",
    soc: "Ladestand",
    socPlan: "Ladestand (Plan)",
    pvForecast: "PV-Prognose",
    pvActual: "PV (Ist)",
    load: "Verbrauch",
    now: "Jetzt",
    noPlan: "Noch kein Plan vorhanden (keine Preise oder kein Ladestand?).",
    noEntity: "Entität nicht gefunden",
    wrongEntity: "liefert keine Plandaten. Bitte in den Karteneinstellungen den Sensor „Aktion“ der Integration wählen.",
    current: "Aktuell",
    nextCharge: "Nächstes Netzladen",
    chargingUntil: "Lädt aus dem Netz bis",
    avgChargePrice: "Ø Ladepreis",
    currentPrice: "Preis jetzt",
    none: "–",
    noValue: "Wert fehlt",
    actions: { c: "Aus Netz laden", h: "Halten", d: "Entladen", f: "PV einspeisen" },
    entity: "Aktions-Sensor",
    title: "Titel",
    hours: "Stunden ab jetzt (leer = alle)",
    show_history: "Heutigen Verlauf zeigen",
    show_load: "Verbrauch zeigen",
    display: "Anzeige",
    colors: "Farben",
    show_charge: "„Aus Netz laden“ zeigen",
    show_discharge: "„Entladen“ zeigen",
    show_feed_in: "„PV einspeisen“ zeigen",
    show_pv_forecast: "PV-Prognose zeigen",
    show_pv_actual: "PV (Ist) zeigen",
    show_soc: "Ladestand zeigen",
    show_kpis: "Kennzahlen zeigen",
    show_soc_axis: "Achse für Ladestand (%) zeigen",
    show_stored_cost: "Kosten gespeicherte Energie zeigen",
    show_past_actions: "Vergangene Aktionen zeigen (schraffiert)",
    show_devices: "Haushaltsgeräte und Laden des Autos zeigen",
    devices: "Geräte",
    runs: { done: "fertig", running: "läuft", planned: "geplant", latest: "spätester Start", expected: "voraussichtlich", charging: "lädt" },
    monochrome: "Schwarz-Weiß (für E-Ink-Displays)",
    storedCost: "Kosten gespeicherte Energie",
    color_stored_cost: "Kosten gespeicherte Energie",
    color_price: "Preis",
    color_charge: "Aus Netz laden",
    color_discharge: "Entladen",
    color_feed_in: "PV einspeisen",
    color_past: "Vergangene Preise",
    color_pv_forecast: "PV-Prognose",
    color_pv_actual: "PV (Ist)",
    color_soc: "Ladestand",
    color_load: "Verbrauch",
    color_devices: "Geräte",
  },
  en: {
    name: "Battery plan",
    description: "Electricity prices, planned actions, PV and state of charge in one chart.",
    price: "Price",
    soc: "State of charge",
    socPlan: "State of charge (plan)",
    pvForecast: "PV forecast",
    pvActual: "PV (actual)",
    load: "Consumption",
    now: "Now",
    noPlan: "No plan yet (no prices or no state of charge?).",
    noEntity: "Entity not found",
    wrongEntity: "provides no plan data. Please select the integration's \"Action\" sensor in the card settings.",
    current: "Now",
    nextCharge: "Next grid charging",
    chargingUntil: "Charging from grid until",
    avgChargePrice: "Avg. charge price",
    currentPrice: "Price now",
    none: "–",
    noValue: "no value",
    actions: { c: "Charge from grid", h: "Hold", d: "Discharge", f: "Feed in PV" },
    entity: "Action sensor",
    title: "Title",
    hours: "Hours from now (empty = all)",
    show_history: "Show today's history",
    show_load: "Show consumption",
    display: "Display",
    colors: "Colors",
    show_charge: "Show \"Charge from grid\"",
    show_discharge: "Show \"Discharge\"",
    show_feed_in: "Show \"Feed in PV\"",
    show_pv_forecast: "Show PV forecast",
    show_pv_actual: "Show PV (actual)",
    show_soc: "Show state of charge",
    show_kpis: "Show key figures",
    show_soc_axis: "Show state of charge axis (%)",
    show_stored_cost: "Show cost of stored energy",
    show_past_actions: "Show past actions (hatched)",
    show_devices: "Show appliances and car charging",
    devices: "Devices",
    runs: { done: "finished", running: "running", planned: "scheduled", latest: "latest start", expected: "expected", charging: "charging" },
    monochrome: "Black and white (for e-ink displays)",
    storedCost: "Cost of stored energy",
    color_stored_cost: "Cost of stored energy",
    color_price: "Price",
    color_charge: "Charge from grid",
    color_discharge: "Discharge",
    color_feed_in: "Feed in PV",
    color_past: "Past prices",
    color_pv_forecast: "PV forecast",
    color_pv_actual: "PV (actual)",
    color_soc: "State of charge",
    color_load: "Consumption",
    color_devices: "Devices",
  },
};

// Default colors: neutral price = light blue; planned actions stand out.
// Every color can be overridden with the card option "colors".
const DEFAULT_COLORS = {
  price: "#90caf9",
  charge: "#1e88e5",
  discharge: "#fb8c00",
  feed_in: "#26a69a",
  past: "#b0bec5",
  pv_forecast: "#f57c00",
  pv_actual: "#43a047",
  soc: "#7e57c2",
  load: "#78909c",
  stored_cost: "#d81b60",
  devices: "#8d6e63",
};
const PRICE_OPACITY = { h: 0.55, c: 0.9, d: 0.75, f: 0.75, past: 0.45, past_c: 0.7, past_d: 0.7, past_f: 0.7 };
// Black and white (e-ink): patterns instead of hues, line styles instead of colors.
const MONO_COLORS = Object.fromEntries(Object.keys(DEFAULT_COLORS).map((key) => [key, "#000"]));
const MONO_FILL = {
  h: "#fff",
  c: "#000",
  d: "repeating-linear-gradient(45deg, #000 0 2px, #fff 2px 5px)",
  f: "radial-gradient(#000 1px, #fff 1.3px) 0 0 / 4px 4px",
  past: "#fff",
};
const MONO_DASH = { pv: "1 3", load: "8 3 2 3", stored_cost: "2 2" };
const MONO_COST_WIDTH = 3.5; // thick and finely dashed: unlike the dashed SoC plan
// Action sensor state -> plan code (for the actions of the past).
const STATE_CODES = { charge: "c", hold: "h", discharge: "d", feed_in: "f" };
// Plan action code -> color key / visibility option.
const ACTION_KEYS = { c: "charge", d: "discharge", f: "feed_in" };
const DEFAULT_OPTIONS = {
  show_history: true,
  show_load: false,
  show_charge: true,
  show_discharge: true,
  show_feed_in: true,
  show_pv_forecast: true,
  show_pv_actual: true,
  show_soc: true,
  show_kpis: true,
  show_soc_axis: false,
  show_stored_cost: false,
  show_past_actions: false,
  show_devices: false,
  monochrome: false,
};
// Lanes with the device runs below the time axis.
const LANE_H = 20;
const RUN_H = 15;
const RUN_CHAR = 6.2; // estimated width of a character of the labels
const RUN_OPEN = ["expected", "latest"]; // not certain: outlined only

// Accept "#rrggbb", a valid CSS color string or [r, g, b] (color picker). Colors end up in
// markup (legend, chart, tooltip): anything that is not a plain color is rejected.
const SAFE_COLOR = /^[#\w\s(),.%+-]+$/;
function cssColor(value) {
  if (Array.isArray(value) && value.length === 3) {
    return `rgb(${value.map((v) => Math.max(0, Math.min(255, Number(v) || 0))).join(",")})`;
  }
  if (typeof value !== "string" || !value.trim()) return null;
  const color = value.trim();
  if (!SAFE_COLOR.test(color)) return null;
  const supports = typeof CSS !== "undefined" && typeof CSS.supports === "function";
  return !supports || CSS.supports("color", color) ? color : null;
}

function hexToRgb(value) {
  const m = typeof value === "string" && /^#?([0-9a-f]{6})$/i.exec(value.trim());
  if (!m) return value;
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// Colors from the card options, validated and escaped once: they go into markup.
function resolveColors(custom) {
  const colors = { ...DEFAULT_COLORS };
  for (const [key, value] of Object.entries(custom || {})) {
    const color = cssColor(value);
    if (color && key in colors) colors[key] = esc(color);
  }
  return colors;
}
const HISTORY_REFRESH_MS = 5 * 60 * 1000;

function lang(hass) {
  const l = (hass && ((hass.locale && hass.locale.language) || hass.language)) || "en";
  return l.toLowerCase().startsWith("de") ? "de" : "en";
}

function findPlannerEntity(hass) {
  return Object.keys(hass.states).find(
    (id) => id.startsWith("sensor.") && hass.states[id].attributes.forecast !== undefined,
  );
}

function fmtNum(v, digits) {
  return Number(v).toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function niceTicks(min, max, count) {
  const span = max - min;
  if (span <= 0) return [min];
  const raw = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((f) => f * mag).find((s) => span / s <= count) || 10 * mag;
  const ticks = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) {
    ticks.push(Math.round(v * 1000) / 1000);
  }
  return ticks;
}

// Smooth path through points (Catmull-Rom -> cubic Bezier), y clamped to [yMin, yMax].
function smoothPath(points, yMin, yMax) {
  if (points.length < 2) return "";
  const clamp = (y) => Math.min(yMax, Math.max(yMin, y));
  let d = `M${points[0][0]},${points[0][1]}`;
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i - 1] || points[i];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2] || p2;
    const c1x = p1[0] + (p2[0] - p0[0]) / 6;
    const c1y = clamp(p1[1] + (p2[1] - p0[1]) / 6);
    const c2x = p2[0] - (p3[0] - p1[0]) / 6;
    const c2y = clamp(p2[1] - (p3[1] - p1[1]) / 6);
    d += `C${c1x},${c1y} ${c2x},${c2y} ${p2[0]},${p2[1]}`;
  }
  return d;
}

// State of a recorder history (minimal response) at ms, or undefined.
function stateAt(history, ms) {
  let state;
  for (const row of history || []) {
    const t = row.lu !== undefined ? row.lu * 1000 : Date.parse(row.last_updated || row.last_changed);
    if (t > ms) break;
    state = row.s !== undefined ? row.s : row.state;
  }
  return state;
}

// Average a recorder history (step function) into buckets [start, start+size).
// Buckets without a value that are still bridged by a line (2 x 15 min).
const MAX_HISTORY_GAP = 2;

// Split a bucket series into runs of [index, value]; longer gaps end a run.
function splitRuns(values, maxGap) {
  const runs = [];
  let run = [];
  let last = -Infinity;
  values.forEach((v, i) => {
    if (v === null || v === undefined) return;
    if (i - last > maxGap + 1 && run.length) {
      runs.push(run);
      run = [];
    }
    run.push([i, v]);
    last = i;
  });
  if (run.length) runs.push(run);
  return runs;
}

function bucketAverage(history, start, end, size, factor) {
  const result = [];
  if (!history || !history.length) return result;
  const points = history
    .map((h) => [Number(h.lu !== undefined ? h.lu * 1000 : Date.parse(h.last_updated)), parseFloat(h.s !== undefined ? h.s : h.state)])
    .filter((p) => !isNaN(p[0]))
    .sort((a, b) => a[0] - b[0]);
  for (let b = start; b < end; b += size) {
    const bEnd = Math.min(end, b + size);
    let sum = 0;
    let covered = 0;
    for (let i = 0; i < points.length; i++) {
      const segStart = Math.max(points[i][0], b);
      const segEnd = Math.min(i + 1 < points.length ? points[i + 1][0] : bEnd, bEnd);
      if (segEnd <= segStart || isNaN(points[i][1])) continue;
      sum += points[i][1] * (segEnd - segStart);
      covered += segEnd - segStart;
    }
    result.push(covered > 0 ? (sum / covered) * factor : null);
  }
  return result;
}

// Black and white: a white outline under every line keeps it visible on black areas.
function withHalo(part) {
  if (!/^<(path|polyline)\b/.test(part) || !part.includes('fill="none"')) return [part];
  const halo = part
    .replace(/ stroke="[^"]*"/, ' stroke="#fff"')
    .replace(/ stroke-width="([\d.]+)"/, (m, w) => ` stroke-width="${Number(w) + 3}"`)
    .replace(/ stroke-dasharray="[^"]*"/, "");
  return [halo, part];
}

// The plan lives on the "Action" sensor. If another sensor of the same device
// was selected, use the Action sensor of that device instead.
function resolvePlanState(hass, entityId) {
  const state = hass.states[entityId];
  if (!state || state.attributes.forecast !== undefined) return state;
  const entry = hass.entities && hass.entities[entityId];
  const device = entry && entry.device_id;
  if (!device) return state;
  const sibling = Object.keys(hass.entities).find(
    (id) =>
      hass.entities[id].device_id === device &&
      hass.states[id] &&
      hass.states[id].attributes.forecast !== undefined,
  );
  return sibling ? hass.states[sibling] : state;
}

class SmartBatteryPlannerCard extends HTMLElement {
  static getStubConfig(hass) {
    return { entity: findPlannerEntity(hass) || "" };
  }

  static getConfigElement() {
    return document.createElement(`${CARD_TYPE}-editor`);
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("entity is required");
    }
    this._config = { ...DEFAULT_OPTIONS, ...config };
    this._mono = this._config.monochrome === true;
    const colors = this._mono ? { ...MONO_COLORS } : resolveColors(config.colors);
    this._colors = colors;
    this._fill = this._mono
      ? { ...MONO_FILL }
      : { h: colors.price, c: colors.charge, d: colors.discharge, f: colors.feed_in, past: colors.past };
    this._history = null;
    this._historyAt = 0;
    this._uid = `sbp${Math.random().toString(36).slice(2, 8)}`;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const state = resolvePlanState(hass, this._config.entity);
    if (state !== this._state) {
      this._state = state;
      this._render();
    }
    this._maybeLoadHistory();
  }

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    if (this._config && this._config.show_devices === true) return { columns: 12, min_columns: 6, rows: "auto" };
    return { columns: 12, min_columns: 6, rows: 6, min_rows: 4 };
  }

  connectedCallback() {
    if (!this._resize) {
      this._resize = new ResizeObserver(() => {
        const width = this._chartWidth();
        if (width && width !== this._width) {
          this._width = width;
          this._render();
        }
      });
    }
    this._resize.observe(this);
  }

  disconnectedCallback() {
    if (this._resize) this._resize.disconnect();
  }

  _chartWidth() {
    const box = this.shadowRoot && this.shadowRoot.querySelector(".chart");
    return Math.round((box && box.clientWidth) || this.clientWidth || 0);
  }

  _t() {
    return TEXT[lang(this._hass)];
  }

  _fmt(options) {
    const tz = this._hass && this._hass.config && this._hass.config.time_zone;
    try {
      return new Intl.DateTimeFormat(lang(this._hass), { ...options, timeZone: tz || undefined });
    } catch (e) {
      return new Intl.DateTimeFormat(lang(this._hass), options);
    }
  }

  async _maybeLoadHistory() {
    if (!this._config.show_history || !this._hass || !this._state) return;
    const fc = this._state.attributes.forecast;
    if (!fc || !fc.day_start || this._historyLoading) return;
    if (Date.now() - this._historyAt < HISTORY_REFRESH_MS) return;
    const costId = this._config.show_stored_cost ? fc.sc_entity : null;
    const actionId = this._config.show_past_actions ? this._config.entity : null;
    const ids = [...new Set([fc.soc_entity, fc.soc_raw, costId, actionId, ...(fc.pv_entities || [])])].filter(
      (id) => id && this._hass.states[id],
    );
    if (!ids.length || typeof this._hass.callWS !== "function") return;
    this._historyLoading = true;
    try {
      this._history = await this._hass.callWS({
        type: "history/history_during_period",
        start_time: new Date(fc.day_start * 1000).toISOString(),
        end_time: new Date().toISOString(),
        entity_ids: ids,
        minimal_response: true,
        no_attributes: true,
        significant_changes_only: false,
      });
    } catch (e) {
      this._history = null; // history is optional
    }
    this._historyAt = Date.now();
    this._historyLoading = false;
    this._render();
  }

  _ensureDom() {
    if (this.shadowRoot) return;
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        ha-card { padding: 16px; container-type: inline-size; }
        .title { font-size: 1.1em; font-weight: 500; color: var(--primary-text-color); margin-bottom: 10px; }
        .kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 12px; }
        .kpi { min-width: 0; }
        .kpi.right { text-align: right; }
        @container (max-width: 480px) {
          .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
          .kpi.wide { grid-column: 1 / -1; order: 3; }
          .kpi .value { font-size: 1.1em; }
        }
        .kpi .label { color: var(--secondary-text-color); font-size: 0.8em; }
        .kpi .value { font-size: 1.2em; font-weight: 500; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .kpi .value.accent { color: #1e88e5; }
        .kpi .extra { color: var(--secondary-text-color); font-size: 0.8em; }
        .chart { position: relative; width: 100%; margin-top: 10px; }
        svg { display: block; width: 100%; overflow: visible; touch-action: pan-y; }
        svg text { fill: var(--secondary-text-color); font-size: 11px; font-family: inherit; }
        .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-top: 6px; font-size: 0.8em; color: var(--secondary-text-color); }
        .legend span { display: inline-flex; align-items: center; gap: 5px; }
        .sw { width: 12px; height: 12px; border-radius: 3px; display: inline-block; }
        .ln { width: 16px; height: 0; border-top: 2px solid; display: inline-block; }
        .tip { position: absolute; pointer-events: none; background: var(--card-background-color, #fff);
               color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 8px;
               padding: 6px 8px; font-size: 0.82em; line-height: 1.45; box-shadow: 0 2px 6px rgba(0,0,0,.15);
               white-space: nowrap; display: none; z-index: 1; }
        .tip i { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 5px; }
        .empty { color: var(--secondary-text-color); padding: 24px 0; }
        ha-card.mono { --primary-text-color: #000; --secondary-text-color: #000; --divider-color: #000;
          --card-background-color: #fff; --ha-card-background: #fff; --ha-card-box-shadow: none;
          background: #fff; color: #000; box-shadow: none; border: 1px solid #000; }
        .mono .kpi .value.accent { color: #000; text-decoration: underline; }
        .mono .sw { border: 1px solid #000; box-sizing: border-box; }
        .legend svg { display: inline-block; width: 18px; height: 6px; overflow: visible; }
      </style>
      <ha-card>
        <div class="title"></div>
        <div class="kpis"></div>
        <div class="chart"><div class="tip"></div></div>
        <div class="legend"></div>
      </ha-card>`;
  }

  _render() {
    if (!this._config || !this._hass) return;
    this._ensureDom();
    const t = this._t();
    const root = this.shadowRoot;
    const state = resolvePlanState(this._hass, this._config.entity);
    root.querySelector("ha-card").classList.toggle("mono", this._mono);
    const title = root.querySelector(".title");
    title.textContent = this._config.title || "";
    title.style.display = this._config.title ? "" : "none";
    const chart = root.querySelector(".chart");
    chart.querySelectorAll("svg, .empty").forEach((el) => el.remove());
    root.querySelector(".kpis").innerHTML = "";
    root.querySelector(".legend").innerHTML = "";

    if (!state) {
      this._empty(chart, `${t.noEntity}: ${this._config.entity}`);
      return;
    }
    if (state.attributes.forecast === undefined) {
      this._empty(chart, `${state.attributes.friendly_name || this._config.entity} ${t.wrongEntity}`);
      return;
    }
    const fc = state.attributes.forecast;
    if (!fc || !fc.t || !fc.t.length) {
      const reason = state.attributes.status && state.attributes.status !== "ok" ? ` (${state.attributes.status})` : "";
      this._empty(chart, `${t.noPlan}${reason}`);
      return;
    }
    this._kpis(fc, t);
    this._chart(chart, fc, t);
  }

  _empty(chart, text) {
    const div = document.createElement("div");
    div.className = "empty";
    div.textContent = text;
    chart.appendChild(div);
  }

  _kpi(label, value, extra, right, accent, wide) {
    const box = document.createElement("div");
    box.className = `kpi${right ? " right" : ""}${wide ? " wide" : ""}`;
    const l = document.createElement("div");
    l.className = "label";
    l.textContent = label;
    const v = document.createElement("div");
    v.className = `value${accent ? " accent" : ""}`;
    v.textContent = value;
    box.append(l, v);
    if (extra) {
      const e = document.createElement("div");
      e.className = "extra";
      e.textContent = extra;
      box.appendChild(e);
    }
    return box;
  }

  _kpis(fc, t) {
    const kpis = this.shadowRoot.querySelector(".kpis");
    kpis.style.display = this._config.show_kpis ? "" : "none";
    if (!this._config.show_kpis) return;
    const time = this._fmt({ hour: "2-digit", minute: "2-digit" });
    const n = fc.t.length;
    const ends = fc.t.slice(1).map((v) => v * 1000).concat([fc.end * 1000]);
    // current
    kpis.appendChild(this._kpi(t.current, t.actions[fc.a[0]], `${Math.round(fc.s[0])} %`, false, false));
    // next (or running) grid charging block
    const first = fc.a.indexOf("c");
    if (first >= 0) {
      let last = first;
      while (last + 1 < n && fc.a[last + 1] === "c") last++;
      const label = first === 0 ? t.chargingUntil : t.nextCharge;
      const value = first === 0
        ? time.format(new Date(ends[last]))
        : `${time.format(new Date(fc.t[first] * 1000))}–${time.format(new Date(ends[last]))}`;
      kpis.appendChild(this._kpi(label, value, `→ ${Math.round(fc.s[last + 1])} %`, false, true, true));
      const prices = [];
      for (let i = 0; i < n; i++) if (fc.a[i] === "c") prices.push(fc.p[i]);
      const avg = prices.reduce((a, b) => a + b, 0) / prices.length;
      kpis.appendChild(this._kpi(t.avgChargePrice, `${fmtNum(avg * 100, 1)} ct`, null, true, true));
    } else {
      kpis.appendChild(this._kpi(t.nextCharge, t.none, null, false, false, true));
      kpis.appendChild(this._kpi(t.currentPrice, `${fmtNum(fc.p[0] * 100, 1)} ct`, null, true, false));
    }
  }

  _legend(t, hasHistoryPv, hasHistorySoc, hasRuns) {
    const cfg = this._config;
    const col = this._colors;
    const items = [this._mono
      ? `<span><i class="sw" style="background:#fff"></i>${t.price}</span>`
      : `<span><i class="sw" style="background:${col.price};opacity:.8"></i>${t.price}</span>`];
    for (const code of ["c", "d", "f"]) {
      if (this._showsAction(code)) {
        items.push(`<span><i class="sw" style="background:${this._fill[code]}"></i>${t.actions[code]}</span>`);
      }
    }
    if (this._mono) {
      items.push(...this._monoLegendLines(t, hasHistoryPv, hasHistorySoc)); // the runs carry their names
      this.shadowRoot.querySelector(".legend").innerHTML = items.join("");
      return;
    }
    if (cfg.show_pv_forecast) {
      items.push(`<span><i class="ln" style="border-color:${col.pv_forecast}"></i>${t.pvForecast}</span>`);
    }
    if (hasHistoryPv) {
      items.push(`<span><i class="sw" style="background:${col.pv_actual};opacity:.6"></i>${t.pvActual}</span>`);
    }
    if (cfg.show_soc) {
      items.push(`<span><i class="ln" style="border-color:${col.soc};border-top-style:dashed"></i>${t.socPlan}</span>`);
    }
    if (hasHistorySoc) {
      items.push(`<span><i class="ln" style="border-color:${col.soc}"></i>${t.soc}</span>`);
    }
    if (cfg.show_load) {
      items.push(`<span><i class="ln" style="border-color:${col.load};border-top-style:dotted"></i>${t.load}</span>`);
    }
    if (cfg.show_stored_cost) {
      items.push(`<span><i class="ln" style="border-color:${col.stored_cost}"></i>${t.storedCost}</span>`);
    }
    if (hasRuns) items.push(`<span><i class="sw" style="background:${col.devices}"></i>${t.devices}</span>`);
    this.shadowRoot.querySelector(".legend").innerHTML = items.join("");
  }

  // Legend lines in black and white: the same dash patterns as in the chart.
  _monoLegendLines(t, hasHistoryPv, hasHistorySoc) {
    const cfg = this._config;
    const line = (dash, label, width = 2) =>
      `<span><svg width="18" height="6"><line x1="0" x2="18" y1="3" y2="3" stroke="#000" stroke-width="${width}"${dash ? ` stroke-dasharray="${dash}"` : ""}/></svg>${label}</span>`;
    return [
      cfg.show_pv_forecast || hasHistoryPv ? line(MONO_DASH.pv, t.pvForecast + (hasHistoryPv ? ` / ${t.pvActual}` : "")) : "",
      cfg.show_soc ? line("5 3", t.socPlan) : "",
      hasHistorySoc ? line("", t.soc, 2.5) : "",
      cfg.show_load ? line(MONO_DASH.load, t.load, 1.5) : "",
      cfg.show_stored_cost ? line(MONO_DASH.stored_cost, t.storedCost, MONO_COST_WIDTH) : "",
    ].filter(Boolean);
  }

  _showsAction(code) {
    const key = ACTION_KEYS[code];
    return !key || this._config[`show_${key}`] !== false;
  }

  _historySeries(fc, start, end, size) {
    const out = { pv: null, soc: null, sc: null };
    if (!this._history || !this._config.show_history) return out;
    if (this._config.show_stored_cost && fc.sc_entity && this._history[fc.sc_entity]) {
      out.sc = bucketAverage(this._history[fc.sc_entity], start, end, size, 1);
    }
    const pvIds = this._config.show_pv_actual ? (fc.pv_entities || []).filter((id) => this._history[id]) : [];
    if (pvIds.length) {
      let sum = null;
      for (const id of pvIds) {
        const unit = ((this._hass.states[id] || {}).attributes || {}).unit_of_measurement;
        const factor = unit === "kW" ? 1 : 0.001;
        const series = bucketAverage(this._history[id], start, end, size, factor);
        sum = sum
          ? sum.map((v, i) => (v === null && series[i] === null ? null : (v || 0) + (series[i] || 0)))
          : series;
      }
      out.pv = sum;
    }
    if (this._config.show_soc) out.soc = this._socHistory(fc, start, end, size);
    return out;
  }

  // Planning SoC (incl. fallback sensor and estimate); the configured sensor
  // fills the time before the planning sensor was recorded.
  _socHistory(fc, start, end, size) {
    const series = [fc.soc_entity, fc.soc_raw]
      .filter((id, i, all) => id && this._history[id] && all.indexOf(id) === i)
      .map((id) => bucketAverage(this._history[id], start, end, size, 1))
      .filter((values) => values.length);
    if (!series.length) return null;
    return series[0].map((v, i) => (v !== null ? v : series.slice(1).map((x) => x[i]).find((x) => x !== null) ?? null));
  }

  _chart(container, fc, t) {
    const width = Math.max(280, this._chartWidth() || 360);
    const now = Date.now();
    const slotMs = fc.t.length > 1 ? (fc.t[1] - fc.t[0]) * 1000 : 15 * 60 * 1000;
    const { t0, t1, visible } = this._chartWindow(fc, this._chartSlots(fc), now);
    if (!visible.length) {
      this._empty(container, t.noPlan);
      return;
    }
    const hist = this._historySeries(fc, t0, Math.min(now, t1), slotMs);
    const g = this._geometry(fc, visible, hist, { t0, t1, width, slotMs });
    const runs = this._placeRuns(g, fc);
    const planVisible = visible.filter((s) => s.plan !== undefined);
    const timeAxis = this._drawTimeAxis(g);
    const parts = [
      ...this._hatchDefs(),
      ...this._drawAxes(g),
      ...this._drawPrices(g, visible),
      ...this._drawPvActual(g, hist),
      ...this._drawPvForecast(g, fc, planVisible),
      ...this._drawLoad(g, fc, planVisible),
      ...this._drawSoc(g, fc, hist, planVisible),
      ...this._drawStoredCost(g, fc, planVisible),
      ...this._drawStoredCostHistory(g, hist),
      ...timeAxis.parts,
      ...this._drawRuns(g, runs),
      ...this._drawNow(g, now, t),
      `<line class="hover" x1="0" x2="0" y1="${g.m.t}" y2="${g.lanesBottom}" stroke="var(--secondary-text-color)" visibility="hidden"/>`,
      `<rect class="hit" x="${g.m.l}" y="${g.m.t}" width="${g.innerW}" height="${g.lanesBottom - g.m.t}" fill="transparent"/>`,
    ];
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${g.height}`);
    svg.setAttribute("height", String(g.height));
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", this._config.title || t.name);
    svg.innerHTML = (this._mono ? parts.flatMap(withHalo) : parts).join("");
    container.insertBefore(svg, container.firstChild);
    this._legend(t, Boolean(hist.pv), Boolean(hist.soc), runs.length > 0);
    this._interact(svg, container, {
      runs, visible, fc, hist, t0, t1, slotMs, width, m: g.m, innerW: g.innerW, t, hourFmt: timeAxis.hourFmt,
    });
  }

  // Unified slot list: past prices (today) + planned slots.
  _chartSlots(fc) {
    const slots = [];
    const past = (fc.past && fc.past.t) || [];
    for (let i = 0; i < past.length; i++) {
      const start = past[i] * 1000;
      const end = i + 1 < past.length ? past[i + 1] * 1000 : fc.t[0] * 1000;
      slots.push({ start, end, price: fc.past.p[i], code: this._pastCode(start, end) });
    }
    fc.t.forEach((v, i) => {
      slots.push({
        start: v * 1000,
        end: i + 1 < fc.t.length ? fc.t[i + 1] * 1000 : fc.end * 1000,
        price: fc.p[i],
        code: this._showsAction(fc.a[i]) ? fc.a[i] : "h",
        action: fc.a[i],
        plan: i,
      });
    });
    return slots;
  }

  // Past slot: hatched action color if the past actions are shown, else plain grey.
  _pastCode(start, end) {
    if (!this._config.show_past_actions || !this._history) return "past";
    const code = STATE_CODES[stateAt(this._history[this._config.entity], (start + end) / 2)];
    return code && code !== "h" && this._showsAction(code) ? `past_${code}` : "past";
  }

  // Diagonal hatching for past actions: action color stripes on the grey of the past.
  _hatchDefs() {
    if (this._mono) return [this._monoDefs()];
    if (!this._config.show_past_actions) return [];
    const patterns = Object.entries(ACTION_KEYS).map(([code, key]) =>
      `<pattern id="${this._uid}-past_${code}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">`
      + `<rect width="6" height="6" fill="${this._colors.past}"/><rect width="2.5" height="6" fill="${this._colors[key]}"/></pattern>`);
    return [`<defs>${patterns.join("")}</defs>`];
  }

  // Patterns for the price areas in black and white: discharge hatched, feed-in dotted.
  _monoDefs() {
    const id = (code) => `${this._uid}-mono_${code}`;
    return `<defs><pattern id="${id("d")}" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">`
      + `<rect width="5" height="5" fill="#fff"/><rect width="2" height="5" fill="#000"/></pattern>`
      + `<pattern id="${id("f")}" width="4" height="4" patternUnits="userSpaceOnUse">`
      + `<rect width="4" height="4" fill="#fff"/><circle cx="2" cy="2" r="1" fill="#000"/></pattern></defs>`;
  }

  // Price area fill in black and white; past actions look like planned ones.
  _monoPriceFill(code) {
    const action = code.startsWith("past_") ? code.slice(5) : code;
    if (action === "d" || action === "f") return `url(#${this._uid}-mono_${action})`;
    return action === "c" ? "#000" : "#fff";
  }

  _chartWindow(fc, slots, now) {
    const showHistory = this._config.show_history && fc.day_start;
    const t0 = showHistory && slots.length ? Math.min(slots[0].start, fc.day_start * 1000) : fc.t[0] * 1000;
    const hours = Number(this._config.hours);
    const t1 = hours > 0 ? Math.min(fc.end * 1000, now + hours * 3600 * 1000) : fc.end * 1000;
    return { t0, t1, visible: slots.filter((s) => s.end > t0 && s.start < t1) };
  }

  // Scales: price (ct/kWh, left), power (kW, right), state of charge (%).
  _geometry(fc, visible, hist, { t0, t1, width, slotMs }) {
    const m = { l: 40, r: this._config.show_soc_axis ? 76 : 40, t: 14, b: 34 };
    const plotH = 190;
    const bottom = m.t + plotH;
    const innerW = width - m.l - m.r;
    const x = (ms) => m.l + ((Math.min(Math.max(ms, t0), t1) - t0) / (t1 - t0)) * innerW;
    const histCost = (hist.sc || []).filter((v) => v !== null).map((v) => v * 100);
    const prices = visible.map((s) => s.price * 100).concat(this._storedCostValues(fc, visible), histCost);
    const pMin = Math.min(0, ...prices);
    let pMax = Math.max(...prices);
    if (pMax - pMin < 1) pMax = pMin + 1;
    pMax += (pMax - pMin) * 0.08;
    const planned = visible.filter((s) => s.plan !== undefined);
    const planPv = this._config.show_pv_forecast ? planned.map((s) => fc.pv[s.plan] || 0) : [];
    const planLoad = this._config.show_load ? planned.map((s) => fc.l[s.plan] || 0) : [];
    const histPv = (hist.pv || []).filter((v) => v !== null);
    const kMax = Math.max(0.2, ...planPv, ...planLoad, ...histPv) * 1.12;
    return {
      m, plotH, bottom, lanesBottom: bottom, innerW, width, height: m.t + plotH + m.b, t0, t1, slotMs, pMin, pMax, kMax, x,
      yP: (v) => bottom - ((v - pMin) / (pMax - pMin)) * plotH,
      yK: (v) => bottom - (Math.max(0, v) / kMax) * plotH,
      yS: (v) => bottom - (Math.min(100, Math.max(0, v)) / 100) * plotH,
      bucketX: (i) => x(t0 + i * slotMs + slotMs / 2),
    };
  }

  _drawAxes(g) {
    const parts = [];
    for (const v of niceTicks(g.pMin, g.pMax, 4)) {
      const y = g.yP(v);
      const dash = this._mono ? ' stroke-dasharray="1 3"' : "";
      parts.push(`<line x1="${g.m.l}" x2="${g.width - g.m.r}" y1="${y}" y2="${y}" stroke="var(--divider-color)"${dash}/>`);
      parts.push(`<text x="${g.m.l - 6}" y="${y + 4}" text-anchor="end">${fmtNum(v, 0)}</text>`);
    }
    parts.push(`<text x="${g.m.l - 6}" y="${g.m.t - 4}" text-anchor="end">ct/kWh</text>`);
    for (const v of niceTicks(0, g.kMax, 4)) {
      if (v <= 0) continue;
      parts.push(`<text x="${g.width - g.m.r + 6}" y="${g.yK(v) + 4}">${fmtNum(v, v < 1 ? 1 : 0)}</text>`);
    }
    parts.push(`<text x="${g.width - g.m.r + 6}" y="${g.m.t - 4}">kW</text>`);
    if (this._config.show_soc_axis) {
      const style = `fill:${this._colors.soc}`;
      for (const v of [0, 25, 50, 75, 100]) {
        const label = v === 100 ? "100 %" : String(v);
        parts.push(`<text x="${g.width - 4}" y="${g.yS(v) + 4}" text-anchor="end" style="${style}">${label}</text>`);
      }
    }
    return parts;
  }

  // Price areas (step), colored by planned action.
  _drawPrices(g, visible) {
    const parts = [];
    const base = g.yP(Math.max(g.pMin, 0));
    for (let i = 0; i < visible.length; ) {
      let j = i;
      while (j + 1 < visible.length && visible[j + 1].code === visible[i].code) j++;
      let d = `M${g.x(visible[i].start)},${base}`;
      for (let k = i; k <= j; k++) {
        const y = g.yP(visible[k].price * 100);
        d += `L${g.x(visible[k].start)},${y}L${g.x(visible[k].end)},${y}`;
      }
      d += `L${g.x(visible[j].end)},${base}Z`;
      const code = visible[i].code;
      if (this._mono) {
        parts.push(`<path d="${d}" fill="${this._monoPriceFill(code)}" stroke="#000" stroke-width="1"/>`);
      } else {
        const fill = code.startsWith("past_") ? `url(#${this._uid}-${code})` : this._fill[code];
        parts.push(`<path d="${d}" fill="${fill}" opacity="${PRICE_OPACITY[code]}"/>`);
      }
      i = j + 1;
    }
    if (g.pMin < 0) {
      parts.push(`<line x1="${g.m.l}" x2="${g.width - g.m.r}" y1="${base}" y2="${base}" stroke="var(--secondary-text-color)"/>`);
    }
    return parts;
  }

  // Actual PV (history) as green area.
  _drawPvActual(g, hist) {
    if (!hist.pv) return [];
    const pts = [];
    hist.pv.forEach((v, i) => {
      if (v !== null) pts.push([g.bucketX(i), g.yK(v)]);
    });
    if (pts.length < 2) return [];
    const line = smoothPath(pts, g.m.t, g.bottom);
    if (this._mono) return [`<path d="${line}" fill="none" stroke="#000" stroke-width="2" stroke-dasharray="${MONO_DASH.pv}"/>`];
    return [
      `<path d="${line}L${pts[pts.length - 1][0]},${g.bottom}L${pts[0][0]},${g.bottom}Z" fill="${this._colors.pv_actual}" opacity="0.25"/>`,
      `<path d="${line}" fill="none" stroke="${this._colors.pv_actual}" stroke-width="2"/>`,
    ];
  }

  // PV forecast as orange curve, only where sun is expected.
  _drawPvForecast(g, fc, planVisible) {
    if (!this._config.show_pv_forecast) return [];
    const parts = [];
    let run = [];
    const flushRun = () => {
      if (run.length > 1) {
        const dash = this._mono ? ` stroke-dasharray="${MONO_DASH.pv}"` : "";
        parts.push(`<path d="${smoothPath(run, g.m.t, g.bottom)}" fill="none" stroke="${this._colors.pv_forecast}" stroke-width="2"${dash}/>`);
      }
      run = [];
    };
    const pvAt = (k) => (k >= 0 && k < planVisible.length ? fc.pv[planVisible[k].plan] || 0 : 0);
    planVisible.forEach((s, k) => {
      if (pvAt(k) > 0 || pvAt(k - 1) > 0 || pvAt(k + 1) > 0) {
        run.push([g.x((s.start + s.end) / 2), g.yK(pvAt(k))]);
      } else {
        flushRun();
      }
    });
    flushRun();
    return parts;
  }

  _drawLoad(g, fc, planVisible) {
    if (!this._config.show_load) return [];
    const pts = planVisible.map((s) => [g.x((s.start + s.end) / 2), g.yK(fc.l[s.plan] || 0)]);
    return [`<path d="${smoothPath(pts, g.m.t, g.bottom)}" fill="none" stroke="${this._colors.load}" stroke-width="1.5" stroke-dasharray="${this._mono ? MONO_DASH.load : "2 3"}"/>`];
  }

  // State of charge: actual (solid) + plan (dashed).
  _drawSoc(g, fc, hist, planVisible) {
    if (!this._config.show_soc) return [];
    const soc = this._colors.soc;
    const parts = [];
    const polyline = (pts, extra) =>
      `<polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="${soc}" stroke-width="2"${extra}/>`;
    if (hist.soc) {
      for (const run of splitRuns(hist.soc, MAX_HISTORY_GAP)) {
        const pts = run.map(([i, v]) => [g.bucketX(i), g.yS(v)]);
        if (pts.length > 1) parts.push(polyline(pts, ""));
        else parts.push(`<circle cx="${pts[0][0]}" cy="${pts[0][1]}" r="2.5" fill="${soc}"/>`);
      }
    }
    const socPts = planVisible.map((s) => [g.x(s.start), g.yS(fc.s[s.plan])]);
    const lastPlan = planVisible[planVisible.length - 1];
    socPts.push([g.x(lastPlan.end), g.yS(fc.s[lastPlan.plan + 1])]);
    parts.push(polyline(socPts, ` stroke-dasharray="5 3"`));
    const endSoc = Math.round(fc.s[lastPlan.plan + 1]);
    const endX = socPts[socPts.length - 1][0];
    parts.push(`<text x="${endX - 2}" y="${g.yS(endSoc) - 5}" text-anchor="end" fill="${soc}" style="fill:${soc}">${endSoc} %</text>`);
    return parts;
  }

  // Planned cost of the stored energy (ct/kWh) for the visible plan slots.
  _storedCostValues(fc, visible) {
    if (!this._config.show_stored_cost || !fc.sc) return [];
    return visible
      .filter((s) => s.plan !== undefined && fc.sc[s.plan] !== null && fc.sc[s.plan] !== undefined)
      .map((s) => fc.sc[s.plan] * 100);
  }

  // Cost of the stored energy as a step line on the price axis; gaps when empty.
  _drawStoredCost(g, fc, planVisible) {
    if (!this._config.show_stored_cost || !fc.sc || !planVisible.length) return [];
    const parts = [];
    let pts = [];
    const flush = () => {
      if (pts.length > 1) {
        const width = this._mono ? MONO_COST_WIDTH : 2;
        const style = this._mono ? ` stroke-dasharray="${MONO_DASH.stored_cost}"` : "";
        parts.push(`<polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="${this._colors.stored_cost}" stroke-width="${width}"${style}/>`);
      }
      pts = [];
    };
    for (const s of planVisible) {
      const v = fc.sc[s.plan];
      if (v === null || v === undefined) {
        flush();
        continue;
      }
      const y = g.yP(v * 100);
      pts.push([g.x(s.start), y], [g.x(s.end), y]);
    }
    flush();
    return parts;
  }

  // Today's cost of the stored energy (sensor history) as step line on the price axis.
  _drawStoredCostHistory(g, hist) {
    if (!this._config.show_stored_cost || !hist.sc) return [];
    const color = this._colors.stored_cost;
    return splitRuns(hist.sc, MAX_HISTORY_GAP).map((run) => {
      const pts = [];
      for (const [i, v] of run) {
        const y = g.yP(v * 100);
        pts.push([g.x(g.t0 + i * g.slotMs), y], [g.x(g.t0 + (i + 1) * g.slotMs), y]);
      }
      const width = this._mono ? MONO_COST_WIDTH : 2;
      const style = this._mono ? ` stroke-dasharray="${MONO_DASH.stored_cost}"` : ` opacity="0.6"`;
      return `<polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="${color}" stroke-width="${width}"${style}/>`;
    });
  }

  // Time axis: hours + date at midnight.
  _drawTimeAxis(g) {
    const parts = [];
    const hourFmt = this._fmt({ hour: "2-digit", minute: "2-digit" });
    const hourOnly = this._fmt({ hour: "numeric", hourCycle: "h23" });
    const hourOf = (date) => {
      const part = hourOnly.formatToParts(date).find((p) => p.type === "hour");
      return part ? Number(part.value) % 24 : date.getHours();
    };
    const dateFmt = this._fmt({ day: "2-digit", month: "short" });
    const hourMs = 3600 * 1000;
    const maxLabels = Math.max(3, Math.floor(g.innerW / 58));
    const stepH = [1, 2, 3, 4, 6, 12].find((s) => (g.t1 - g.t0) / hourMs / s <= maxLabels) || 12;
    for (let tick = Math.ceil(g.t0 / hourMs) * hourMs; tick <= g.t1; tick += hourMs) {
      const date = new Date(tick);
      const hour = hourOf(date);
      const tx = g.x(tick);
      if (hour === 0) {
        parts.push(`<line x1="${tx}" x2="${tx}" y1="${g.m.t}" y2="${g.bottom}" stroke="var(--divider-color)" stroke-dasharray="2 3"/>`);
        parts.push(`<text x="${tx}" y="${g.bottom + 16}" text-anchor="middle" style="font-weight:600">${dateFmt.format(date)}</text>`);
      } else if (hour % stepH === 0) {
        parts.push(`<text x="${tx}" y="${g.bottom + 16}" text-anchor="middle">${hourFmt.format(date)}</text>`);
      }
    }
    return { parts, hourFmt };
  }

  // Runs of the appliances and charging of the cars below the time axis, one lane
  // per device; the chart grows by the lanes.
  _placeRuns(g, fc) {
    if (this._config.show_devices !== true) return [];
    const lanes = new Map();
    for (const r of fc.runs || []) {
      const [start, end] = [Number(r.start) * 1000, Number(r.end) * 1000];
      if (!(end > start && end > g.t0 && start < g.t1)) continue;
      const x1 = g.x(start);
      const name = String(r.name ?? "");
      if (!lanes.has(name)) lanes.set(name, []);
      const lane = [...lanes.keys()].indexOf(name);
      lanes.get(name).push({ name, start, end, state: r.state, lane, x1, x2: Math.max(g.x(end), x1 + 3) });
    }
    if (!lanes.size) return [];
    lanes.forEach((runs) => this._placeRunLabel(g, runs));
    g.runsTop = g.bottom + 24;
    g.lanesBottom = g.runsTop + lanes.size * LANE_H;
    g.height = g.lanesBottom + 8;
    return [...lanes.values()].flat();
  }

  // The name stands once per lane: in a bar, else in the first gap that is wide enough.
  _placeRunLabel(g, runs) {
    const text = runs[0].name.length * RUN_CHAR + 8;
    const wide = runs.find((r) => r.x2 - r.x1 >= text);
    if (wide) {
      wide.label = { x: (wide.x1 + wide.x2) / 2, anchor: "middle", inside: true };
      return;
    }
    const free = runs.find((r, i) => (i + 1 < runs.length ? runs[i + 1].x1 : g.width) - r.x2 >= text);
    if (free) free.label = { x: free.x2 + 4, anchor: "start" };
    else runs[0].label = { x: runs[0].x1 - 4, anchor: "end" };
  }

  _drawRuns(g, runs) {
    return runs.flatMap((r) => {
      const y = g.runsTop + r.lane * LANE_H;
      const look = this._runLook(r.state);
      const bar = `<rect x="${r.x1}" y="${y}" width="${r.x2 - r.x1}" height="${RUN_H}" rx="3" ${look.bar}/>`;
      if (!r.label) return [bar];
      const color = r.label.inside ? look.text : "var(--primary-text-color)";
      return [bar, `<text x="${r.label.x}" y="${y + 11.5}" text-anchor="${r.label.anchor}" style="fill:${color}">${esc(r.name)}</text>`];
    });
  }

  // Certain runs are filled, expected ones outlined, finished ones pale (white in black and white).
  _runLook(state) {
    const color = this._colors.devices;
    const plain = "var(--primary-text-color)";
    if (RUN_OPEN.includes(state)) {
      return { bar: `fill="${color}" fill-opacity="${this._mono ? 0 : 0.15}" stroke="${color}" stroke-dasharray="3 2"`, text: plain };
    }
    if (state !== "done") return { bar: `fill="${color}"`, text: "#fff" };
    return this._mono
      ? { bar: `fill="#fff" stroke="#000"`, text: "#000" }
      : { bar: `fill="${color}" fill-opacity="0.35"`, text: plain };
  }

  // "Now" marker with vertical tag.
  _drawNow(g, now, t) {
    if (now < g.t0 || now > g.t1) return [];
    const nx = g.x(now);
    const color = this._mono ? "#000" : "#1e88e5";
    return [
      `<line x1="${nx}" x2="${nx}" y1="${g.m.t}" y2="${g.bottom}" stroke="${color}" stroke-width="1.5"/>`,
      `<rect x="${nx - 8}" y="${g.m.t}" width="16" height="40" rx="3" fill="${color}"/>`,
      `<text transform="translate(${nx + 4},${g.m.t + 20}) rotate(-90)" text-anchor="middle" style="fill:#fff;font-size:10px;font-weight:600">${t.now}</text>`,
    ];
  }

  _tipLines(ctx, s) {
    return this._tipSlot(ctx, s).concat(this._tipRuns(ctx, s));
  }

  _tipRuns(ctx, s) {
    const time = (ms) => ctx.hourFmt.format(new Date(ms));
    return ctx.runs.filter((r) => r.start < s.end && r.end > s.start).map((r) => {
      const state = ctx.t.runs[r.state] ? ` (${ctx.t.runs[r.state]})` : "";
      return `<i style="background:${this._colors.devices}"></i>${esc(r.name)}: ${time(r.start)}–${time(r.end)}${state}`;
    });
  }

  _tipSlot(ctx, s) {
    const { fc, t } = ctx;
    const cfg = this._config;
    const col = this._colors;
    const sw = (color) => `<i style="background:${color}"></i>`;
    const lines = [
      `<b>${ctx.hourFmt.format(new Date(s.start))}–${ctx.hourFmt.format(new Date(s.end))}</b>`,
      `${sw(this._swatch(s.code))}${t.price}: ${fmtNum(s.price * 100, 1)} ct/kWh`,
    ];
    if (s.code.startsWith("past_")) lines.push(`${sw(this._swatch(s.code))}${t.actions[s.code.slice(5)]}`);
    if (s.plan === undefined) return lines.concat(this._tipHistory(ctx, s));
    lines.push(`${sw(this._fill[s.code])}${t.actions[s.action]}`);
    if (cfg.show_soc) {
      lines.push(`${sw(col.soc)}${t.socPlan}: ${Math.round(fc.s[s.plan])} → ${Math.round(fc.s[s.plan + 1])} %`);
    }
    if (cfg.show_pv_forecast) lines.push(`${sw(col.pv_forecast)}${t.pvForecast}: ${fmtNum(fc.pv[s.plan] || 0, 2)} kW`);
    if (cfg.show_load) lines.push(`${sw(col.load)}${t.load}: ${fmtNum(fc.l[s.plan] || 0, 2)} kW`);
    const sc = fc.sc && fc.sc[s.plan];
    if (cfg.show_stored_cost && sc !== null && sc !== undefined) {
      lines.push(`${sw(col.stored_cost)}${t.storedCost}: ${fmtNum(sc * 100, 1)} ct/kWh`);
    }
    return lines;
  }

  _swatch(code) {
    return code.startsWith("past_") ? this._fill[code.slice(5)] : this._fill[code];
  }

  _tipHistory(ctx, s) {
    const lines = [];
    const idx = Math.floor((s.start - ctx.t0) / ctx.slotMs);
    const at = (series) => (series && series[idx] !== null && series[idx] !== undefined ? series[idx] : null);
    const soc = at(ctx.hist.soc);
    const pv = at(ctx.hist.pv);
    const cost = this._config.show_stored_cost ? at(ctx.hist.sc) : null;
    if (soc !== null) {
      lines.push(`<i style="background:${this._colors.soc}"></i>${ctx.t.soc}: ${Math.round(soc)} %`);
    } else if (ctx.hist.soc) {
      // History was loaded but this quarter hour has no value (e.g. battery offline).
      lines.push(`<i style="background:${this._colors.soc};opacity:.4"></i>${ctx.t.soc}: ${ctx.t.noValue}`);
    }
    if (pv !== null) lines.push(`<i style="background:${this._colors.pv_actual}"></i>${ctx.t.pvActual}: ${fmtNum(pv, 2)} kW`);
    if (cost !== null) {
      lines.push(`<i style="background:${this._colors.stored_cost}"></i>${ctx.t.storedCost}: ${fmtNum(cost * 100, 1)} ct/kWh`);
    }
    return lines;
  }

  _interact(svg, container, ctx) {
    const tip = container.querySelector(".tip");
    const hover = svg.querySelector(".hover");
    const hit = svg.querySelector(".hit");
    const hide = () => {
      tip.style.display = "none";
      hover.setAttribute("visibility", "hidden");
    };
    const show = (evt) => {
      const rect = svg.getBoundingClientRect();
      const px = ((evt.clientX - rect.left) / rect.width) * ctx.width;
      const ms = ctx.t0 + ((px - ctx.m.l) / ctx.innerW) * (ctx.t1 - ctx.t0);
      const s = ctx.visible.find((slot) => slot.start <= ms && ms < slot.end);
      if (!s) return hide();
      hover.setAttribute("x1", px);
      hover.setAttribute("x2", px);
      hover.setAttribute("visibility", "visible");
      const lines = this._tipLines(ctx, s);
      tip.innerHTML = lines.join("<br>");
      tip.style.display = "block";
      const cx = (px / ctx.width) * rect.width;
      const left = cx + 12 + tip.offsetWidth > rect.width ? Math.max(0, cx - tip.offsetWidth - 12) : cx + 12;
      tip.style.left = `${left}px`;
      tip.style.top = "4px";
    };
    hit.addEventListener("pointermove", show);
    hit.addEventListener("pointerdown", show);
    hit.addEventListener("pointerleave", hide);
  }
}

const sameColor = (a, b) => JSON.stringify(hexToRgb(a)) === JSON.stringify(hexToRgb(b));

// Keep the YAML short: options that equal the default are not stored.
function compactConfig(value) {
  const config = { ...value };
  for (const [key, def] of Object.entries(DEFAULT_OPTIONS)) {
    if (config[key] === def) delete config[key];
  }
  const colors = {};
  for (const [key, color] of Object.entries(config.colors || {})) {
    if (color && !sameColor(color, DEFAULT_COLORS[key])) colors[key] = color;
  }
  if (Object.keys(colors).length) config.colors = colors;
  else delete config.colors;
  return config;
}

class SmartBatteryPlannerCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _formData() {
    const colors = {};
    for (const key of Object.keys(DEFAULT_COLORS)) {
      colors[key] = hexToRgb((this._config.colors || {})[key] || DEFAULT_COLORS[key]);
    }
    return { ...DEFAULT_OPTIONS, ...this._config, colors };
  }

  _schema(t) {
    const toggle = (name) => ({ name, selector: { boolean: {} } });
    return [
      { name: "entity", required: true, selector: { entity: { filter: { domain: "sensor", integration: "smart_battery_planner", device_class: "enum" } } } },
      { name: "title", selector: { text: {} } },
      { name: "hours", selector: { number: { min: 6, max: 48, step: 1, mode: "box" } } },
      {
        type: "expandable",
        name: "",
        flatten: true,
        title: t.display,
        schema: ["show_charge", "show_discharge", "show_feed_in", "show_pv_forecast", "show_pv_actual", "show_soc",
          "show_load", "show_history", "show_kpis", "show_soc_axis", "show_stored_cost", "show_past_actions", "show_devices", "monochrome"].map(toggle),
      },
      {
        type: "expandable",
        name: "colors",
        title: t.colors,
        schema: Object.keys(DEFAULT_COLORS).map((name) => ({ name, selector: { color_rgb: {} } })),
      },
    ];
  }

  _render() {
    if (!this._hass || !this._config) return;
    const t = TEXT[lang(this._hass)];
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => t[s.name] || t[`color_${s.name}`] || s.title || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        this.dispatchEvent(
          new CustomEvent("config-changed", { detail: { config: compactConfig(ev.detail.value) }, bubbles: true, composed: true }),
        );
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = this._formData();
    this._form.schema = this._schema(t);
  }
}

// Card picker names follow the browser's Home Assistant language (no hass yet at load).
const pickerLang = function pickerLang() {
  let l = "";
  try {
    l = document.querySelector("home-assistant")?.hass?.language || JSON.parse(window.localStorage.getItem("selectedLanguage") || "null") || "";
  } catch (err) {
    l = "";
  }
  return String(l || navigator.language || "en").toLowerCase().startsWith("de") ? "de" : "en";
};

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, SmartBatteryPlannerCard);
  customElements.define(`${CARD_TYPE}-editor`, SmartBatteryPlannerCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD_TYPE,
    name: `${TEXT[pickerLang()].name} (Smart Battery Planner)`,
    description: TEXT[pickerLang()].description,
    preview: true,
    documentationURL: "https://github.com/xaxix/smart-battery-planner",
  });
}
