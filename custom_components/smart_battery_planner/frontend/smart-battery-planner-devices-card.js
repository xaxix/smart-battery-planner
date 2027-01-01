/*
 * Smart Battery Planner "planned devices" card: when the appliances run and the car
 * charges, and whether that falls into the cheap time. Display only.
 * Data: attribute "forecast" of the integration's "Action" sensor.
 */
{ // block scope: nothing leaks into the page (the other cards use their own names)
const CARD_TYPE = "smart-battery-planner-devices-card";
const HOUR_MS = 3600000;
const MIN_MS = 60000;
const DEFAULTS = { monochrome: false, font_size: 100, hide_timeline: false, hide_empty: false };
const BUSY = ["running", "charging"];

const TEXT = {
  de: {
    name: "Geplante Geräte",
    description: "Wann Haushaltsgeräte laufen und das Auto lädt, und ob das in die günstige Zeit fällt.",
    starts: "startet {start}",
    latest: "startet spätestens {start}",
    expected: "voraussichtlich {start}",
    due: "Start war {start}",
    running: "läuft",
    charging: "lädt",
    charges: "lädt ab {start}",
    ends: "fertig {end}",
    left: "noch {left} h",
    idle: "nicht geplant",
    about: "rund {value}",
    soFar: "bisher {value}",
    rest: "noch rund {value}",
    nothing: "Gerade ist nichts geplant.",
    noDevices: "Noch keine Haushaltsgeräte oder Wallbox angelegt. Das geht in der Seitenleiste unter Batterieplaner → Geräte.",
    band: "Strompreis",
    tomorrow: "morgen",
    noPlan: "Noch kein Plan vorhanden (keine Preise?).",
    noEntity: "Entität nicht gefunden",
    wrongEntity: "liefert keine Plandaten. Bitte in den Karteneinstellungen den Sensor „Aktion“ des Batterieplaners wählen.",
    entity: "Batterieplaner (Sensor „Aktion“)",
    title: "Titel",
    devices: "Geräte",
    devicesHint: "Ohne Haken zeigt die Karte alles, was läuft oder geplant ist, nach Uhrzeit sortiert. Mit Haken zeigt sie nur diese Geräte, in der Reihenfolge, die du mit den Pfeilen festlegst.",
    up: "{name} nach oben",
    down: "{name} nach unten",
    monochrome: "Schwarz-Weiß (für E-Ink-Displays)",
    font_size: "Schriftgröße (%)",
    hide_timeline: "Strompreis-Leiste und Balken ausblenden",
    hide_empty: "Karte ausblenden, wenn nichts läuft oder geplant ist",
  },
  en: {
    name: "Planned devices",
    description: "When appliances run and the car charges, and whether that is in the cheap time.",
    starts: "starts {start}",
    latest: "starts {start} at the latest",
    expected: "expected {start}",
    due: "start was {start}",
    running: "running",
    charging: "charging",
    charges: "charges from {start}",
    ends: "done {end}",
    left: "{left} h left",
    idle: "not scheduled",
    about: "about {value}",
    soFar: "{value} so far",
    rest: "about {value} to go",
    nothing: "Nothing is scheduled right now.",
    noDevices: "No appliances or wallbox added yet. Add them in the sidebar under Battery planner → Devices.",
    band: "Electricity price",
    tomorrow: "tomorrow",
    noPlan: "No plan yet (no prices?).",
    noEntity: "Entity not found",
    wrongEntity: "provides no plan data. Please select the battery planner's \"Action\" sensor in the card settings.",
    entity: "Battery planner (“Action” sensor)",
    title: "Title",
    devices: "Devices",
    devicesHint: "With nothing ticked, the card shows everything that is running or scheduled, sorted by time. With ticks it shows only these devices, in the order you set with the arrows.",
    up: "Move {name} up",
    down: "Move {name} down",
    monochrome: "Black and white (for e-ink displays)",
    font_size: "Font size (%)",
    hide_timeline: "Hide electricity price bar and device bars",
    hide_empty: "Hide the card when nothing is running or scheduled",
  },
};

const lang = function lang(hass) {
  const l = (hass && ((hass.locale && hass.locale.language) || hass.language)) || "en";
  return l.toLowerCase().startsWith("de") ? "de" : "en";
};

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const fill = (text, values) => String(text).replace(/\{(\w+)\}/g, (m, key) => (key in values ? values[key] : m));

const findPlannerEntity = function findPlannerEntity(hass) {
  return Object.keys(hass.states).find(
    (id) => id.startsWith("sensor.") && hass.states[id].attributes.forecast !== undefined,
  );
};

// The plan lives on the "Action" sensor; another sensor of the same device works too.
const resolvePlanState = function resolvePlanState(hass, entityId) {
  const state = hass.states[entityId];
  if (!state || state.attributes.forecast !== undefined) return state;
  const device = hass.entities && hass.entities[entityId] && hass.entities[entityId].device_id;
  if (!device) return state;
  const sibling = Object.keys(hass.entities).find(
    (id) => hass.entities[id].device_id === device && hass.states[id] && hass.states[id].attributes.forecast !== undefined,
  );
  return sibling ? hass.states[sibling] : state;
};

// Configured devices (id or name) that the integration knows, in the configured order.
const chosenDevices = function chosenDevices(wanted, known) {
  const list = Array.isArray(wanted) ? wanted : [wanted].filter(Boolean);
  const found = list.flatMap((key) => (known || []).filter((d) => d.id === key || d.name === key));
  return [...new Set(found)];
};

// Plan slots -> price segments. PV surplus the battery cannot take counts at the feed-in price.
const segments = function segments(fc, powerKw) {
  const feedIn = (i) => Number(Array.isArray(fc.fi) ? fc.fi[i] : fc.fi) || 0;
  return fc.t.map((t, i) => {
    const sun = powerKw > 0 ? Math.min(1, Math.max(0, Number((fc.ex || [])[i]) || 0) / powerKw) : 0;
    return {
      s: t * 1000,
      e: (i + 1 < fc.t.length ? fc.t[i + 1] : fc.end) * 1000,
      price: sun * feedIn(i) + (1 - sun) * fc.p[i],
    };
  });
};

// Rough cost of a run still to come; null while the prices do not cover it.
const runCost = function runCost(fc, run, now) {
  const start = Math.max(run.start, now);
  const hours = (run.end - start) / HOUR_MS;
  if (!(hours > 0) || !(run.kwh > 0)) return null;
  let sum = 0;
  let covered = 0;
  for (const g of segments(fc, run.kwh / hours)) {
    const part = Math.min(run.end, g.e) - Math.max(start, g.s);
    if (part <= 0) continue;
    sum += g.price * part;
    covered += part;
  }
  return covered >= run.end - start - 1000 ? (sum / covered) * run.kwh : null;
};

// One row per run; the pieces of a charging plan of the same car belong together.
const toRows = function toRows(fc, wanted, now) {
  const chosen = chosenDevices(wanted, fc.devices);
  const rows = [];
  for (const raw of fc.runs || []) {
    if (chosen.length && !chosen.some((d) => d.id === raw.id)) continue;
    const run = { ...raw, start: Number(raw.start) * 1000, end: Number(raw.end) * 1000, kwh: raw.kwh === null ? null : Number(raw.kwh) };
    if (!(run.end > now)) continue;
    const car = rows.find((r) => r.id === run.id && r.car);
    if (car) car.runs.push(run);
    else rows.push({ id: run.id, name: run.name, car: isCar(fc, run), runs: [run] });
  }
  if (!chosen.length) return rows;
  return chosen.flatMap((d) => {
    const own = rows.filter((r) => r.id === d.id);
    return own.length ? own : [{ id: d.id, name: d.name, runs: [] }];
  });
};

// How far a running appliance is, in % of the time from its start to the expected end.
// A car charges in several pieces with breaks: no progress there.
const progress = function progress(row, now) {
  const run = row.runs[0];
  if (row.car || run.state !== "running" || !(run.end > run.start)) return null;
  return Math.min(99, Math.max(0, Math.round(((now - run.start) / (run.end - run.start)) * 100)));
};

const isCar = function isCar(fc, run) {
  const device = (fc.devices || []).find((d) => d.id === run.id);
  return Boolean(device && device.kind === "wallbox");
};

// Green (cheapest) .. red (dearest); black and white: white, hatched and black.
const HATCH = "repeating-linear-gradient(45deg, #000 0 2px, #fff 2px 6px)";
const bandFill = function bandFill(value, min, max, mono) {
  const t = max > min ? (value - min) / (max - min) : 0.5;
  if (!mono) return `hsl(${Math.round(120 * (1 - t))}, 62%, 48%)`;
  if (t < 1 / 3) return "#fff";
  return t < 2 / 3 ? HATCH : "#000";
};

const STYLE = `
  ha-card { display: block; padding: 16px; }
  .title { font-size: 1.2em; font-weight: 500; margin-bottom: 10px; }
  .scale { margin-bottom: 6px; }
  .scale .label { font-size: .8em; color: var(--secondary-text-color); margin-bottom: 3px; }
  .band { position: relative; height: calc(14px * var(--s, 1)); border-radius: 5px; overflow: hidden; background: var(--divider-color); }
  .band i { position: absolute; top: 0; bottom: 0; }
  .ticks { position: relative; height: calc(16px * var(--s, 1)); font-size: .75em; color: var(--secondary-text-color); }
  .ticks span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
  .row { padding: 10px 0; border-top: 1px solid var(--divider-color); }
  .row:first-of-type { border-top: none; }
  .line { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 0 12px; }
  .line b { font-weight: 500; min-width: 0; overflow-wrap: anywhere; }
  .line .state { text-align: right; margin-left: auto; }
  .busy .state { color: var(--success-color, #43a047); font-weight: 500; }
  .sub { font-size: .85em; color: var(--secondary-text-color); margin-top: 1px; }
  .sub .state { white-space: nowrap; }
  .idle { color: var(--secondary-text-color); }
  .busy .sub .state { color: inherit; font-weight: inherit; }
  .track { position: relative; height: calc(8px * var(--s, 1)); margin-top: 6px; border-radius: 4px; background: var(--divider-color); overflow: hidden; }
  .track i { position: absolute; top: 0; bottom: 0; min-width: 3px; border-radius: 4px; box-sizing: border-box; background: var(--primary-color); }
  .track.progress::before { content: ""; position: absolute; inset: 0; background: var(--success-color, #43a047); opacity: .22; }
  .track i.busy { background: var(--success-color, #43a047); }
  .track i.open { background: repeating-linear-gradient(45deg, var(--primary-color) 0 3px, transparent 3px 6px); }
  .empty { font-size: .9em; color: var(--secondary-text-color); }
  /* Black and white for e-ink: no color, no gray. */
  ha-card.mono { --primary-text-color: #000; --secondary-text-color: #000; --divider-color: #000; --primary-color: #000;
    --success-color: #000; --ha-card-background: #fff; --ha-card-box-shadow: none; background: #fff; color: #000;
    box-shadow: none; border: 1px solid #000; }
  .mono .band, .mono .track { background: #fff; border: 1px solid #000; }
  .mono .track.progress::before { display: none; }
`;

class SmartBatteryPlannerDevicesCard extends HTMLElement {
  static getStubConfig(hass) {
    return { entity: findPlannerEntity(hass) || "" };
  }

  static getConfigElement() {
    return document.createElement(`${CARD_TYPE}-editor`);
  }

  setConfig(config) {
    if (!config || !config.entity) throw new Error("entity is required");
    this._config = { ...DEFAULTS, ...config };
    this._key = null;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  // Set by the dashboard: while editing, a card that hides itself stays visible.
  set preview(preview) {
    if (this._preview === preview) return;
    this._preview = preview;
    this._key = null;
    this._render();
  }

  // Keeps getting data while it is hidden.
  get connectedWhileHidden() {
    return true;
  }

  getCardSize() {
    return 4;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  _render() {
    if (!this._hass || !this._config || !this.shadowRoot) return;
    const state = resolvePlanState(this._hass, this._config.entity);
    // Re-render when the plan changes and every minute only.
    const key = `${state ? state.last_updated : ""}|${Math.floor(Date.now() / MIN_MS)}|${lang(this._hass)}`;
    if (key === this._key) return;
    this._key = key;
    const t = TEXT[lang(this._hass)];
    const title = this._config.title ? `<div class="title">${esc(this._config.title)}</div>` : "";
    const mono = this._config.monochrome === true ? ' class="mono"' : "";
    const scale = Math.min(400, Math.max(50, Number(this._config.font_size) || 100)) / 100;
    const size = scale === 1 ? "" : ` style="font-size:${scale * 100}%;--s:${scale}"`;
    this._setHidden(this._config.hide_empty === true && !this._preview && this._isEmpty(state));
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card${mono}${size}>${title}${this._body(state, t)}</ha-card>`;
  }

  // Nothing runs or is scheduled. Without a plan or devices the card explains itself instead.
  _isEmpty(state) {
    const fc = state && state.attributes.forecast;
    if (!fc || !fc.t || !fc.t.length || !(fc.devices || []).length) return false;
    return toRows(fc, this._config.devices, Date.now()).every((row) => !row.runs.length);
  }

  // The dashboard leaves no gap for a card with the attribute "hidden".
  _setHidden(hidden) {
    if (this.hidden === hidden) return;
    this.hidden = hidden;
    this.dispatchEvent(new CustomEvent("card-visibility-changed", { detail: { value: !hidden }, bubbles: true, composed: true }));
  }

  _body(state, t) {
    const note = (html) => `<div class="empty">${html}</div>`;
    if (!state) return note(`${esc(t.noEntity)}: ${esc(this._config.entity)}`);
    const fc = state.attributes.forecast;
    if (fc === undefined) return note(`${esc(state.attributes.friendly_name || this._config.entity)} ${esc(t.wrongEntity)}`);
    if (!fc || !fc.t || !fc.t.length) return note(esc(t.noPlan));
    if (!(fc.devices || []).length) return note(esc(t.noDevices));
    const now = Date.now();
    const rows = toRows(fc, this._config.devices, now);
    if (!rows.length) return note(esc(t.nothing));
    const ctx = { t, fc, now, scale: this._scale(fc, rows, now) };
    return (ctx.scale ? this._band(ctx) : "") + rows.map((row) => this._row(ctx, row)).join("");
  }

  // Common time scale of the price band and all rows; none without anything to show on it.
  _scale(fc, rows, now) {
    const ends = rows.flatMap((r) => r.runs.map((run) => run.end));
    if (this._config.hide_timeline === true || !ends.length) return null;
    const end = Math.max(fc.end * 1000, ...ends);
    return { start: now, end, pct: (ms) => ((Math.min(end, Math.max(now, ms)) - now) / (end - now)) * 100 };
  }

  _band(ctx) {
    const { start, end, pct } = ctx.scale;
    const cells = segments(ctx.fc, 0).filter((g) => g.e > start);
    const prices = cells.map((g) => g.price);
    const [min, max] = [Math.min(...prices), Math.max(...prices)];
    const mono = this._config.monochrome === true;
    const areas = []; // neighbours with the same fill in one piece: no seams in the pattern
    for (const g of cells) {
      const color = bandFill(g.price, min, max, mono);
      const last = areas[areas.length - 1];
      if (last && last.color === color) last.e = g.e;
      else areas.push({ s: g.s, e: g.e, color });
    }
    const bars = areas.map((g) => `<i style="left:${pct(g.s)}%;width:${pct(g.e) - pct(g.s) + 0.05}%;background:${g.color}"></i>`).join("");
    const step = (end - start > 30 * HOUR_MS ? 6 : 3) * HOUR_MS;
    const ticks = [];
    for (let ms = Math.ceil(start / HOUR_MS) * HOUR_MS; ms < end; ms += HOUR_MS) {
      const p = pct(ms);
      if (this._hour(ms) % (step / HOUR_MS) === 0 && p > 6 && p < 94) ticks.push(`<span style="left:${p}%">${esc(this._time(ms))}</span>`);
    }
    return `<div class="scale"><div class="label">${esc(ctx.t.band)}</div><div class="band">${bars}</div><div class="ticks">${ticks.join("")}</div></div>`;
  }

  _row(ctx, row) {
    if (!row.runs.length) {
      return `<div class="row"><div class="line"><b>${esc(row.name)}</b><span class="state idle">${esc(ctx.t.idle)}</span></div></div>`;
    }
    const busy = BUSY.includes(row.runs[0].state);
    const track = ctx.scale ? this._track(ctx, row) : "";
    return `<div class="row${busy ? " busy" : ""}">
      <div class="line"><b>${esc(row.name)}</b><span class="state">${esc(this._state(ctx, row))}</span></div>
      <div class="line sub"><span>${esc(this._details(ctx, row))}</span><span class="state">${esc(this._end(ctx, row))}</span></div>${track}</div>`;
  }

  // Green: how far a running appliance is. Blue: when it runs or charges, on the scale of the price band.
  _track(ctx, row) {
    const done = progress(row, ctx.now);
    if (done !== null) return `<div class="track progress"><i class="busy" style="left:0;width:${done}%"></i></div>`;
    return `<div class="track">${row.runs.map((run) => this._bar(ctx.scale, run)).join("")}</div>`;
  }

  _bar(scale, run) {
    const kind = ["expected", "latest"].includes(run.state) ? "open" : "";
    const left = scale.pct(run.start);
    return `<i class="${kind}" style="left:${left}%;width:${scale.pct(run.end) - left}%"></i>`;
  }

  // "startet 01:30", "läuft", "voraussichtlich 23:42"
  _state(ctx, row) {
    const t = ctx.t;
    const run = row.runs[0];
    const done = progress(row, ctx.now);
    if (done !== null) return `${t[run.state]} · ${done} %`;
    if (BUSY.includes(run.state)) return t[run.state];
    const start = this._when(run.start, ctx.now);
    if (run.state === "expected") return fill(t.expected, { start });
    if (run.start <= ctx.now) return fill(t.due, { start });
    if (run.state === "latest") return fill(t.latest, { start });
    return fill(row.car ? t.charges : t.starts, { start });
  }

  _end(ctx, row) {
    const last = row.runs[row.runs.length - 1];
    // The day is only named if it is not the one of the start.
    const from = row.runs[0].start;
    const sameDay = from > ctx.now && this._day(from) === this._day(last.end);
    const end = fill(ctx.t.ends, { end: sameDay ? this._time(last.end) : this._when(last.end, ctx.now) });
    if (!BUSY.includes(row.runs[0].state)) return end;
    const minutes = Math.max(0, Math.round((last.end - ctx.now) / MIN_MS));
    const left = `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, "0")}`;
    return `${fill(ctx.t.left, { left })}, ${end}`;
  }

  // "Eco 50 °C · rund 0,89 kWh, 0,17 €"
  _details(ctx, row) {
    const t = ctx.t;
    const run = row.runs[0];
    const kwh = row.runs.reduce((sum, r) => (sum === null || r.kwh === null ? null : sum + r.kwh), 0);
    const values = kwh === null ? [] : [`${this._num(kwh)} kWh`];
    // The energy of a running appliance is what it has used so far: no cost of the rest.
    const costs = run.state === "running" ? [null] : row.runs.map((r) => runCost(ctx.fc, r, ctx.now));
    if (!costs.includes(null)) values.push(this._money(costs.reduce((a, b) => a + b, 0), ctx.fc.cur || "EUR"));
    const text = { running: t.soFar, charging: t.rest }[run.state] || t.about;
    const energy = values.length ? fill(text, { value: values.join(", ") }) : "";
    return [this._program(run), energy].filter(Boolean).join(" · ");
  }

  _program(run) {
    if (!run.program) return "";
    const state = run.program_entity && this._hass.states[run.program_entity];
    return state && this._hass.formatEntityState ? this._hass.formatEntityState(state, run.program) : run.program;
  }

  _locale() {
    return (this._hass.locale && this._hass.locale.language) || this._hass.language || undefined;
  }

  _timeZone() {
    return (this._hass.config && this._hass.config.time_zone) || undefined;
  }

  _time(ms) {
    return new Date(ms).toLocaleTimeString(this._locale(), { hour: "2-digit", minute: "2-digit", timeZone: this._timeZone() });
  }

  _hour(ms) {
    return Number(new Date(ms).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: this._timeZone() }).slice(0, 2));
  }

  _day(ms) {
    return new Date(ms).toLocaleDateString("en-CA", { timeZone: this._timeZone() });
  }

  // "13:15" today, "morgen 03:00" on the next day, weekday and time otherwise.
  _when(ms, now) {
    const days = Math.round((Date.parse(this._day(ms)) - Date.parse(this._day(now))) / 86400000);
    if (days === 0) return this._time(ms);
    if (days === 1) return `${TEXT[lang(this._hass)].tomorrow} ${this._time(ms)}`;
    return new Date(ms).toLocaleString(this._locale(), { weekday: "short", hour: "2-digit", minute: "2-digit", timeZone: this._timeZone() });
  }

  _num(v) {
    return Number(v).toLocaleString(this._locale(), { maximumFractionDigits: 2 });
  }

  _money(value, currency) {
    try {
      return value.toLocaleString(this._locale(), { style: "currency", currency });
    } catch (err) {
      return `${value.toFixed(2)} ${currency}`;
    }
  }
}

// Keep the YAML short: options that equal the default are not stored.
const compactConfig = function compactConfig(value) {
  const config = { ...value };
  for (const [key, def] of Object.entries(DEFAULTS)) {
    if (config[key] === def) delete config[key];
  }
  if (!config.title) delete config.title;
  if (!config.devices || !config.devices.length) delete config.devices;
  return config;
};

const EDITOR_STYLE = `
  .sbp-devices { margin: 16px 0; }
  .sbp-devices .head { font-weight: 500; }
  .sbp-devices .hint { font-size: .85em; color: var(--secondary-text-color); margin: 2px 0 6px; }
  .sbp-devices .device { display: flex; align-items: center; gap: 4px; min-height: 44px; border-top: 1px solid var(--divider-color); }
  .sbp-devices label { flex: 1; display: flex; align-items: center; gap: 10px; min-height: 44px; cursor: pointer; }
  .sbp-devices input { width: 20px; height: 20px; margin: 0; accent-color: var(--primary-color); }
  .sbp-devices button { width: 44px; height: 40px; font: inherit; border: 1px solid var(--divider-color); border-radius: 8px;
    background: none; color: var(--primary-text-color); cursor: pointer; }
  .sbp-devices button:disabled { opacity: .3; cursor: default; }
`;

class SmartBatteryPlannerDevicesCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _change(values) {
    const config = compactConfig({ ...this._config, ...values });
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }

  _build(t) {
    const form = () => {
      const el = document.createElement("ha-form");
      el.computeLabel = (s) => t[s.name] || s.name;
      el.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        this._change(ev.detail.value);
      });
      return el;
    };
    const style = document.createElement("style");
    style.textContent = EDITOR_STYLE;
    this._forms = [form(), form()];
    this._list = document.createElement("div");
    this._list.className = "sbp-devices";
    this.append(style, this._forms[0], this._list, this._forms[1]);
  }

  _render() {
    if (!this._hass || !this._config) return;
    const t = TEXT[lang(this._hass)];
    if (!this._forms) this._build(t);
    const schemas = [
      [
        { name: "entity", required: true, selector: { entity: { filter: { domain: "sensor", integration: "smart_battery_planner", device_class: "enum" } } } },
        { name: "title", selector: { text: {} } },
      ],
      [
        { name: "monochrome", selector: { boolean: {} } },
        { name: "font_size", selector: { number: { min: 50, max: 400, step: 10, mode: "box", unit_of_measurement: "%" } } },
        { name: "hide_timeline", selector: { boolean: {} } },
        { name: "hide_empty", selector: { boolean: {} } },
      ],
    ];
    this._forms.forEach((form, i) => {
      form.hass = this._hass;
      form.schema = schemas[i];
      form.data = Object.fromEntries(schemas[i].map(({ name }) => [name, this._config[name] ?? DEFAULTS[name]]));
    });
    this._renderDevices(t);
  }

  // Ticked devices first, in their order, with arrows; works with a finger as well as with a mouse.
  _renderDevices(t) {
    const state = resolvePlanState(this._hass, this._config.entity);
    const known = ((state && state.attributes.forecast) || {}).devices || [];
    const chosen = chosenDevices(this._config.devices, known);
    const rows = [...chosen, ...known.filter((d) => !chosen.includes(d))];
    const key = JSON.stringify([rows.map((d) => [d.id, d.name]), chosen.length]);
    if (key === this._listKey) return; // keeps the focus while new data arrives
    this._listKey = key;
    this._list.hidden = !known.length;
    this._list.innerHTML = `<div class="head">${esc(t.devices)}</div><div class="hint">${esc(t.devicesHint)}</div>${rows
      .map((d, i) => {
        const on = i < chosen.length;
        const arrow = (by, sign, label, off) =>
          `<button type="button" data-i="${i}" data-by="${by}" aria-label="${esc(fill(label, { name: d.name }))}"${off ? " disabled" : ""}>${sign}</button>`;
        const arrows = on ? arrow(-1, "▲", t.up, i === 0) + arrow(1, "▼", t.down, i === chosen.length - 1) : "";
        return `<div class="device"><label><input type="checkbox" data-i="${i}"${on ? " checked" : ""}>${esc(d.name)}</label>${arrows}</div>`;
      })
      .join("")}`;
    const ids = chosen.map((d) => d.id);
    this._list.querySelectorAll("input").forEach((box) =>
      box.addEventListener("change", () => {
        const { id } = rows[Number(box.dataset.i)];
        this._change({ devices: box.checked ? [...ids, id] : ids.filter((other) => other !== id) });
      }),
    );
    this._list.querySelectorAll("button").forEach((button) =>
      button.addEventListener("click", () => {
        const from = Number(button.dataset.i);
        const order = [...ids];
        order.splice(from + Number(button.dataset.by), 0, ...order.splice(from, 1));
        this._change({ devices: order });
      }),
    );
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
  customElements.define(CARD_TYPE, SmartBatteryPlannerDevicesCard);
  customElements.define(`${CARD_TYPE}-editor`, SmartBatteryPlannerDevicesCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD_TYPE,
    name: `${TEXT[pickerLang()].name} (Smart Battery Planner)`,
    description: TEXT[pickerLang()].description,
    preview: true,
    documentationURL: "https://github.com/xaxix/smart-battery-planner",
  });
}
}
