/*
 * Smart Battery Planner "energy flow" card: what the planner does right now and
 * where the house gets its power from - grid, PV and battery around the house.
 * Live values: the power sensors of the integration's settings (attribute
 * "forecast.live" of the "Action" sensor), read directly from Home Assistant.
 *
 * Balance used (kW): inverter output = PV into the house + battery output;
 * house = grid + inverter output - AC charging; PV beyond the inverter output
 * goes into the battery (DC coupled).
 */
{ // block scope: nothing leaks into the page (the other cards use their own names)
const CARD_TYPE = "smart-battery-planner-flow-card";
const IDLE_KW = 0.02; // below this a line counts as idle (20 W)
const DEFAULTS = { monochrome: false, font_size: 100, hide_share: false, hide_details: false, window_hours: 2 };
const HOUR_MS = 3600000;
const WAIT_COST = 0.001; // per hour of waiting, ranking only: of two equal windows the earlier wins
// Layout: the house in the middle of PV (top), grid (bottom left) and battery (bottom right).
const NODES = {
  pv: { x: 180, y: 34, r: 24 },
  house: { x: 180, y: 134, r: 40 },
  grid: { x: 56, y: 212, r: 28 },
  battery: { x: 304, y: 212, r: 28 },
};
// Connections: positive power flows from a to b.
const EDGES = [
  { key: "pvHouse", a: "pv", b: "house" },
  { key: "gridHouse", a: "grid", b: "house" },
  { key: "batteryHouse", a: "battery", b: "house" },
  { key: "pvGrid", a: "pv", b: "grid" },
  { key: "pvBattery", a: "pv", b: "battery" },
  { key: "gridBattery", a: "grid", b: "battery" },
];
const COLORS = { pv: "#f2a900", grid: "#4f7fd1", battery: "#3a9a4a", house: "var(--primary-text-color)" };

const TEXT = {
  de: {
    name: "Energiefluss",
    description: "Was der Batterieplaner gerade macht und woher der Strom im Haus kommt.",
    actions: { charge: "Lädt aus dem Netz", hold: "Hält die Ladung", discharge: "Versorgt das Haus", feed_in: "Speist Sonnenstrom ein" },
    modes: { recommend_only: "Nur empfehlen", self_consumption: "Eigenverbrauch", force_charge: "Jetzt laden", hold: "Ladung halten", charge_once: "Einmal günstig voll laden" },
    mode: "Modus",
    grid: "Netz",
    pv: "PV",
    battery: "Batterie",
    house: "Haus",
    importing: "Bezug",
    exporting: "Einspeisung",
    charging: "lädt",
    holding: "hält",
    discharging: "liefert",
    share: "Haus versorgt aus",
    price: "Preis jetzt",
    levels: { low: "günstig", mid: "mittel", high: "teuer" },
    soc: "Ladestand",
    savings: "Ersparnis heute",
    next: "Als Nächstes",
    nextAction: "{action} ab {time}",
    window: "Günstigstes Zeitfenster ({hours} h)",
    windowNow: "jetzt bis {end}",
    windowPrice: "rund {price}",
    window_hours: "Laufzeit für das günstigste Zeitfenster (Stunden)",
    noEntity: "Entität nicht gefunden",
    wrongEntity: "liefert keine Plandaten. Bitte in den Karteneinstellungen den Sensor „Aktion“ der Integration wählen.",
    noPower: "Für den Energiefluss braucht die Integration die Netzleistung (Einstellungen → Messung & Prognose).",
    entity: "Aktions-Sensor",
    title: "Titel",
    monochrome: "Schwarz-Weiß (für E-Ink-Displays)",
    font_size: "Schriftgröße (%)",
    hide_share: "Balken „Haus versorgt aus“ ausblenden",
    hide_details: "Preis, Ladestand, nächsten Schritt und Zeitfenster ausblenden",
  },
  en: {
    name: "Energy flow",
    description: "What the battery planner is doing right now and where the house gets its power from.",
    actions: { charge: "Charging from the grid", hold: "Holding the charge", discharge: "Supplying the house", feed_in: "Feeding in solar power" },
    modes: { recommend_only: "Recommend only", self_consumption: "Self-consumption", force_charge: "Charge now", hold: "Hold charge", charge_once: "Charge full once" },
    mode: "Mode",
    grid: "Grid",
    pv: "PV",
    battery: "Battery",
    house: "House",
    importing: "import",
    exporting: "export",
    charging: "charging",
    holding: "holding",
    discharging: "supplying",
    share: "House supplied by",
    price: "Price now",
    levels: { low: "cheap", mid: "medium", high: "expensive" },
    soc: "State of charge",
    savings: "Savings today",
    next: "Next",
    nextAction: "{action} from {time}",
    window: "Cheapest time window ({hours} h)",
    windowNow: "now until {end}",
    windowPrice: "about {price}",
    window_hours: "Run time for the cheapest time window (hours)",
    noEntity: "Entity not found",
    wrongEntity: "provides no plan data. Please select the integration's \"Action\" sensor in the card settings.",
    noPower: "The energy flow needs the grid power sensor (Settings → Measurement & forecast).",
    entity: "Action sensor",
    title: "Title",
    monochrome: "Black and white (for e-ink displays)",
    font_size: "Font size (%)",
    hide_share: "Hide the \"House supplied by\" bar",
    hide_details: "Hide price, state of charge, next step and time window",
  },
};
const NEXT_LABELS = {
  de: { c: "Laden", h: "Halten", d: "Entladen", f: "Einspeisen" },
  en: { c: "Charging", h: "Holding", d: "Discharging", f: "Feeding in" },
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

// Power of one sensor in kW (W, kW or MW), null when unknown.
const powerKw = function powerKw(state) {
  const value = state ? Number(state.state) : NaN;
  if (!Number.isFinite(value)) return null;
  const unit = String(state.attributes.unit_of_measurement || "W").toLowerCase();
  if (unit === "kw") return value;
  if (unit === "mw") return value * 1000;
  return value / 1000;
};

// Sum of the sensors; null when one is missing, 0 when none is configured.
const sumKw = function sumKw(hass, ids) {
  let total = 0;
  for (const id of ids || []) {
    const kw = powerKw(hass.states[id]);
    if (kw === null) return null;
    total += kw;
  }
  return total;
};

// Live readings (kW); null without a grid power sensor.
const readPowers = function readPowers(hass, live) {
  const grid = sumKw(hass, live.grid);
  if (grid === null || !(live.grid || []).length) return null;
  const positive = (ids) => Math.max(0, sumKw(hass, ids) || 0);
  return {
    net: grid - (sumKw(hass, live.export) || 0), // import positive
    hasOut: (live.out || []).length > 0,
    out: positive(live.out),
    charge: positive(live.charge),
    pv: positive(live.pv),
  };
};

// Split what enters the house wiring (PV, battery output, grid import) over what
// leaves it (house, battery charger, export): the charger takes grid first, the
// export PV first. All kW, >= 0.
const splitFlows = function splitFlows(pvIn, batteryOut, net, charge) {
  const imp = Math.max(0, net);
  const exp = Math.max(0, -net);
  const gridToBattery = Math.min(charge, imp);
  const pvToCharger = Math.min(charge - gridToBattery, pvIn);
  const pvToGrid = Math.min(exp, pvIn - pvToCharger);
  const batteryToGrid = Math.min(exp - pvToGrid, batteryOut);
  return {
    pvToHouse: Math.max(0, pvIn - pvToCharger - pvToGrid),
    batteryToHouse: Math.max(0, batteryOut - batteryToGrid),
    gridToHouse: Math.max(0, imp - gridToBattery),
    gridToBattery,
    pvToCharger,
    pvToGrid,
    batteryToGrid,
  };
};

// Flows between PV, grid, battery and house from the live sensors.
const computeFlows = function computeFlows(hass, live) {
  const r = readPowers(hass, live);
  if (r === null) return null;
  const { net, hasOut, out, charge, pv } = r;
  const pvToBatteryDc = hasOut ? Math.max(0, pv - out) : 0; // PV straight into the battery
  const batteryOut = hasOut ? Math.max(0, out - pv) : 0;
  const s = splitFlows(pv - pvToBatteryDc, batteryOut, net, charge);
  const pvToBattery = pvToBatteryDc + s.pvToCharger;
  return {
    net,
    pv,
    house: Math.max(0, net + (hasOut ? out : pv) - charge),
    battery: s.batteryToHouse + s.batteryToGrid - pvToBattery - s.gridToBattery, // + supplies, - charges
    hasBattery: hasOut || (live.charge || []).length > 0,
    hasPv: (live.pv || []).length > 0,
    edges: {
      pvHouse: s.pvToHouse,
      gridHouse: s.gridToHouse,
      batteryHouse: s.batteryToHouse,
      pvBattery: pvToBattery,
      pvGrid: s.pvToGrid,
      gridBattery: s.gridToBattery - s.batteryToGrid, // + grid to battery, - battery to grid
    },
    sources: { pv: s.pvToHouse, battery: s.batteryToHouse, grid: s.gridToHouse },
  };
};

// Shares of the house supply.
const supplyShares = function supplyShares(sources) {
  const total = sources.pv + sources.battery + sources.grid;
  if (total < IDLE_KW) return null;
  return { pv: sources.pv / total, battery: sources.battery / total, grid: sources.grid / total };
};

// Plan slots with the price an appliance really pays: PV surplus that would go to
// the grid costs the feed-in tariff (as in the "cheap times" card, 1 kW appliance).
const segments = function segments(fc) {
  const feedIn = Number(fc.fi) || 0;
  return fc.t.map((t, i) => {
    const sun = Math.min(1, Math.max(0, Number((fc.ex || [])[i]) || 0));
    const end = (i + 1 < fc.t.length ? fc.t[i + 1] : fc.end) * 1000;
    return { s: t * 1000, e: end, eff: sun * feedIn + (1 - sun) * fc.p[i], sun };
  });
};

// Time-weighted average over [start, end]; null if the plan does not cover it.
const average = function average(segs, start, end) {
  let sum = 0;
  let sun = 0;
  let covered = 0;
  for (const g of segs) {
    const part = Math.min(end, g.e) - Math.max(start, g.s);
    if (part <= 0) continue;
    sum += g.eff * part;
    sun += g.sun * part;
    covered += part;
  }
  if (covered < end - start - 1000) return null;
  return { start, end, avg: sum / covered, sun: sun / covered };
};

// Cheapest window of the given length, starting now or at a slot start.
const cheapestWindow = function cheapestWindow(fc, hours) {
  if (!fc || !fc.t || !fc.t.length || !fc.p) return null;
  const segs = segments(fc);
  const now = Date.now();
  const length = hours * HOUR_MS;
  const rank = (w) => w.avg + ((w.start - now) / HOUR_MS) * WAIT_COST;
  const options = [now, ...segs.map((g) => g.s).filter((x) => x > now)].map((x) => average(segs, x, x + length)).filter(Boolean);
  return options.reduce((best, w) => (best === null || rank(w) < rank(best) ? w : best), null);
};

// Whole percentages that add up to 100 (largest remainders get the rest).
const wholePercents = function wholePercents(shares) {
  const raw = shares.map((v) => v * 100);
  const result = raw.map(Math.floor);
  const order = raw.map((v, i) => [v - Math.floor(v), i]).sort((x, y) => y[0] - x[0]);
  const missing = 100 - result.reduce((a, v) => a + v, 0);
  for (let k = 0; k < missing; k += 1) result[order[k % order.length][1]] += 1;
  return result;
};

// Cheap / medium / expensive compared with the next 24 hours of the plan.
const priceLevel = function priceLevel(fc, price) {
  if (!fc || !fc.p || !fc.p.length || price === null) return null;
  const now = Date.now() / 1000;
  const next = fc.p.filter((_p, i) => fc.t[i] >= now - 3600 && fc.t[i] <= now + 86400);
  if (next.length < 4) return null;
  const min = Math.min(...next);
  const max = Math.max(...next);
  if (max - min < 0.005) return "mid";
  const pos = (price - min) / (max - min);
  return pos < 1 / 3 ? "low" : pos > 2 / 3 ? "high" : "mid";
};

// First planned slot whose action differs from the current one.
const nextChange = function nextChange(fc) {
  if (!fc || !fc.a || !fc.t) return null;
  const now = Date.now() / 1000;
  let index = fc.t.findIndex((t, i) => t <= now && (fc.t[i + 1] ?? fc.end) > now);
  if (index < 0) index = 0;
  const current = fc.a[index];
  for (let i = index + 1; i < fc.a.length; i += 1) {
    if (fc.a[i] !== current) return { code: fc.a[i], t: fc.t[i] };
  }
  return null;
};

const STYLE = `
  ha-card { display: block; padding: 16px; }
  .title { font-size: 1.2em; font-weight: 500; margin-bottom: 6px; }
  .head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; }
  .head .action { font-size: 1.35em; font-weight: 500; }
  .head .mode { font-size: .85em; color: var(--secondary-text-color); }
  svg.flow { display: block; width: 100%; height: auto; margin: 6px 0 2px; overflow: visible; }
  .flow text { fill: var(--primary-text-color); font-family: inherit; }
  .flow .label { font-size: 12px; fill: var(--secondary-text-color); }
  .flow .value { font-size: 13px; font-weight: 500; }
  .flow .big { font-size: 17px; font-weight: 500; }
  .flow .edge { font-size: 11px; font-weight: 500; fill: var(--primary-text-color); paint-order: stroke; stroke: var(--card-background-color, #fff); stroke-width: 5px; stroke-linejoin: round; }
  .flow .node { fill: var(--card-background-color, #fff); stroke-width: 2.5; }
  .flow .line { fill: none; stroke-width: 3; stroke-linecap: round; }
  .flow .line.idle { stroke: var(--divider-color, #ccc); stroke-dasharray: 2 6; }
  .flow .line.run { stroke-dasharray: 6 8; animation: sbp-flow 1s linear infinite; }
  @keyframes sbp-flow { to { stroke-dashoffset: -14; } }
  @media (prefers-reduced-motion: reduce) { .flow .line.run { animation: none; } }
  .share { margin-top: 8px; }
  .share .cap { font-size: .85em; color: var(--secondary-text-color); margin-bottom: 4px; }
  .share .bar { display: flex; height: 12px; border-radius: 6px; overflow: hidden; background: var(--divider-color, #ddd); }
  .share .bar i { display: block; height: 100%; }
  .share .keys { display: flex; flex-wrap: wrap; gap: 2px 14px; font-size: .85em; margin-top: 4px; }
  .share .keys b { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; }
  .details { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 8px; margin-top: 12px; }
  .details div { font-size: .85em; color: var(--secondary-text-color); }
  .details.pair { grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); }
  .details strong { display: block; font-size: 1.15em; font-weight: 500; color: var(--primary-text-color); }
  .empty { color: var(--secondary-text-color); }
  /* Black and white for e-ink: no color, no gray, no motion. */
  ha-card.mono { --primary-text-color: #000; --secondary-text-color: #000; --divider-color: #000;
    --card-background-color: #fff; --ha-card-background: #fff; --ha-card-box-shadow: none;
    background: #fff; color: #000; box-shadow: none; border: 1px solid #000; }
  .mono .flow .line.run { animation: none; stroke-dasharray: none; }
  .mono .share .bar { border: 2px solid #000; background: #fff; }
`;

class SmartBatteryPlannerFlowCard extends HTMLElement {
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

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  _render() {
    if (!this._hass || !this._config || !this.shadowRoot) return;
    const state = resolvePlanState(this._hass, this._config.entity);
    const t = TEXT[lang(this._hass)];
    const body = this._body(state, t);
    if (body === this._key) return; // nothing visible changed
    this._key = body;
    const title = this._config.title ? `<div class="title">${esc(this._config.title)}</div>` : "";
    const mono = this._mono() ? ' class="mono"' : "";
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card${mono}${this._sizeStyle()}>${title}${body}</ha-card>`;
  }

  _body(state, t) {
    if (!state) return `<div class="empty">${esc(t.noEntity)}: ${esc(this._config.entity)}</div>`;
    const fc = state.attributes.forecast;
    if (fc === undefined) return `<div class="empty">${esc(state.attributes.friendly_name || this._config.entity)} ${esc(t.wrongEntity)}</div>`;
    const live = (fc && fc.live) || {};
    const flows = computeFlows(this._hass, live);
    this._action = state.state;
    const soc = this._number(fc && fc.soc_entity);
    let html = this._head(state, t);
    html += flows ? this._diagram(flows, soc, t) : `<div class="empty">${esc(t.noPower)}</div>`;
    if (flows && this._config.hide_share !== true) html += this._share(flows, t);
    if (this._config.hide_details !== true) html += this._details(fc, live, soc, t);
    return html;
  }

  _head(state, t) {
    const mode = state.attributes.mode;
    const modeText = mode && mode !== "auto" ? `<span class="mode">${esc(t.mode)}: ${esc(t.modes[mode] || mode)}</span>` : "";
    return `<div class="head"><span class="action">${esc(t.actions[state.state] || state.state)}</span>${modeText}</div>`;
  }

  _diagram(f, soc, t) {
    const color = (key) => (this._mono() ? "#000" : COLORS[key]);
    const show = (key) => (key !== "pv" || f.hasPv) && (key !== "battery" || f.hasBattery);
    // Lines first (below the nodes), each drawn in the direction the power flows.
    const lines = EDGES.filter((e) => show(e.a) && show(e.b)).map((e) => this._edge(e, f.edges[e.key], color(e.a === "house" ? e.b : e.a)));
    const n = NODES;
    const parts = [...lines.map((l) => l.line), ...lines.map((l) => l.label)];
    if (f.hasPv) parts.push(this._node(n.pv, color("pv"), this._sun(n.pv.x, n.pv.y), t.pv, this._kw(f.pv), true));
    parts.push(this._node(n.grid, color("grid"), this._pylon(n.grid.x, n.grid.y), t.grid, this._gridText(f.net, t)));
    if (f.hasBattery || soc !== null) {
      const label = soc === null ? t.battery : `${t.battery} ${Math.round(soc)} %`;
      parts.push(this._node(n.battery, color("battery"), this._battery(n.battery.x, n.battery.y, soc), label, this._batteryText(f, t)));
    }
    const h = n.house;
    parts.push(`<circle class="node" cx="${h.x}" cy="${h.y}" r="${h.r}" stroke="${this._mono() ? "#000" : "var(--primary-text-color)"}"/>
      ${this._house(h.x, h.y - 10)}<text class="big" x="${h.x}" y="${h.y + 22}" text-anchor="middle">${esc(this._kw(f.house))}</text>
      <text class="label" x="${h.x}" y="${h.y + h.r + 15}" text-anchor="middle">${esc(t.house)}</text>`);
    return `<svg class="flow" viewBox="0 0 360 272" role="img" aria-label="${esc(t.share)}">${this._markers()}${parts.join("")}</svg>`;
  }

  _markers() {
    if (!this._mono()) return "";
    return `<defs><marker id="sbp-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M0 0 L10 5 L0 10 z" fill="#000"/></marker></defs>`;
  }

  // One connection: idle (dotted) or running from the giving to the receiving node, with its value.
  _edge(edge, kw, color) {
    const [from, to] = kw >= 0 ? [NODES[edge.a], NODES[edge.b]] : [NODES[edge.b], NODES[edge.a]];
    const dx = to.x - from.x;
    const dy = to.y - from.y;
    const len = Math.hypot(dx, dy);
    const p = (node, sign) => `${(node.x + (sign * dx * (node.r + 3)) / len).toFixed(1)} ${(node.y + (sign * dy * (node.r + 3)) / len).toFixed(1)}`;
    const d = `M${p(from, 1)} L${p(to, -1)}`;
    if (Math.abs(kw) < IDLE_KW) return { line: `<path class="line idle" d="${d}"/>`, label: "" };
    const arrow = this._mono() ? ' marker-end="url(#sbp-arrow)"' : "";
    // The value sits on the middle of its line (with a halo), drawn above all lines.
    const mx = (from.x + (dx * from.r) / len + to.x - (dx * to.r) / len) / 2;
    const my = (from.y + (dy * from.r) / len + to.y - (dy * to.r) / len) / 2;
    return {
      line: `<path class="line run" d="${d}" stroke="${color}"${arrow}/>`,
      label: `<text class="edge" x="${mx.toFixed(1)}" y="${(my + 4).toFixed(1)}" text-anchor="middle">${esc(this._kw(Math.abs(kw)))}</text>`,
    };
  }

  // Value and label below the node, or beside it (PV: its lines leave downwards).
  _node(node, color, icon, label, value, beside = false) {
    const { x, y, r } = node;
    const tx = beside ? x + r + 10 : x;
    const ty = beside ? y - 2 : y + r + 16;
    const anchor = beside ? "start" : "middle";
    return `<circle class="node" cx="${x}" cy="${y}" r="${r}" stroke="${color}"/>${icon}
      <text class="value" x="${tx}" y="${ty}" text-anchor="${anchor}">${esc(value)}</text>
      <text class="label" x="${tx}" y="${ty + 15}" text-anchor="${anchor}">${esc(label)}</text>`;
  }

  // Simple drawn icons (no icon font inside SVG).
  _sun(x, y) {
    const rays = [0, 45, 90, 135, 180, 225, 270, 315].map((a) => {
      const r = (a * Math.PI) / 180;
      return `M${(x + Math.cos(r) * 10).toFixed(1)} ${(y + Math.sin(r) * 10).toFixed(1)} L${(x + Math.cos(r) * 14).toFixed(1)} ${(y + Math.sin(r) * 14).toFixed(1)}`;
    }).join(" ");
    return `<circle cx="${x}" cy="${y}" r="6" fill="none" stroke="var(--primary-text-color)" stroke-width="2"/>
      <path d="${rays}" stroke="var(--primary-text-color)" stroke-width="2" stroke-linecap="round"/>`;
  }

  _pylon(x, y) {
    return `<path d="M${x - 9} ${y + 13} L${x} ${y - 13} L${x + 9} ${y + 13} M${x - 12} ${y - 5} L${x + 12} ${y - 5} M${x - 6} ${y + 3} L${x + 6} ${y + 3}"
      fill="none" stroke="var(--primary-text-color)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
  }

  _battery(x, y, soc) {
    const level = soc === null ? 0 : Math.max(0, Math.min(100, soc)) / 100;
    const h = 22 * level;
    return `<rect x="${x - 8}" y="${y - 12}" width="16" height="26" rx="2" fill="none" stroke="var(--primary-text-color)" stroke-width="2"/>
      <rect x="${x - 4}" y="${y - 15}" width="8" height="3" fill="var(--primary-text-color)"/>
      <rect x="${x - 6}" y="${(y + 12 - h).toFixed(1)}" width="12" height="${h.toFixed(1)}" fill="var(--primary-text-color)"/>`;
  }

  _house(x, y) {
    return `<path d="M${x - 13} ${y - 1} L${x} ${y - 13} L${x + 13} ${y - 1} M${x - 9} ${y - 4} L${x - 9} ${y + 11} L${x + 9} ${y + 11} L${x + 9} ${y - 4}"
      fill="none" stroke="var(--primary-text-color)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
  }

  _gridText(net, t) {
    if (Math.abs(net) < IDLE_KW) return this._kw(0);
    return `${this._kw(Math.abs(net))} ${net > 0 ? t.importing : t.exporting}`;
  }

  _batteryText(f, t) {
    if (!f.hasBattery) return "";
    if (Math.abs(f.battery) < IDLE_KW) return this._action === "hold" ? t.holding : this._kw(0);
    return `${this._kw(Math.abs(f.battery))} ${f.battery > 0 ? t.discharging : t.charging}`;
  }

  _share(f, t) {
    const shares = supplyShares(f.sources);
    if (!shares) return "";
    const mono = this._mono();
    const fills = mono
      ? { pv: "radial-gradient(#000 1.2px, #fff 1.6px) 0 0 / 5px 5px", battery: "repeating-linear-gradient(45deg,#000 0 2px,#fff 2px 5px)", grid: "#000" }
      : { pv: COLORS.pv, battery: COLORS.battery, grid: COLORS.grid };
    const keys = ["pv", "battery", "grid"].filter((k) => shares[k] > 0.005);
    const bar = keys.map((k) => `<i style="width:${(shares[k] * 100).toFixed(1)}%;background:${fills[k]}"></i>`).join("");
    const dot = (k) => `<b style="background:${fills[k]}${mono ? ";border:1px solid #000" : ""}"></b>`;
    const names = { pv: t.pv, battery: t.battery, grid: t.grid };
    const pct = wholePercents(keys.map((k) => shares[k]));
    const legend = keys.map((k, i) => `<span>${dot(k)}${esc(names[k])} ${pct[i]} %</span>`).join("");
    return `<div class="share"><div class="cap">${esc(t.share)}</div><div class="bar">${bar}</div><div class="keys">${legend}</div></div>`;
  }

  _details(fc, live, soc, t) {
    const items = [];
    const price = this._number(live.price);
    if (price !== null) {
      const level = priceLevel(fc, price);
      items.push([t.price, `${(price * 100).toFixed(1).replace(".", this._decimal())} ct`, level ? t.levels[level] : ""]);
    }
    if (soc !== null) items.push([t.soc, `${Math.round(soc)} %`, ""]);
    const savings = this._number(live.savings);
    if (savings !== null) items.push([t.savings, this._money(savings, fc && fc.cur), ""]);
    // What comes next, side by side: the next step and the cheapest window.
    const later = [];
    const next = nextChange(fc);
    if (next) later.push([t.next, NEXT_LABELS[lang(this._hass)][next.code] || next.code, this._time(next.t)]);
    const cheap = this._window(fc, t);
    if (cheap) later.push(cheap);
    const cell = ([label, value, extra]) => `<div>${esc(label)}<strong>${esc(value)}</strong>${extra ? esc(extra) : ""}</div>`;
    const rows = [items.length ? `<div class="details">${items.map(cell).join("")}</div>` : "", later.length ? `<div class="details pair">${later.map(cell).join("")}</div>` : ""];
    return rows.join("");
  }

  // The cheapest window for an appliance, over the whole row.
  _window(fc, t) {
    const hours = Math.min(12, Math.max(0.25, Number(this._config.window_hours) || DEFAULTS.window_hours));
    const w = cheapestWindow(fc, hours);
    if (!w) return null;
    const end = this._clock(w.end / 1000);
    const when = w.start - Date.now() < 60000 ? fill(t.windowNow, { end }) : `${this._time(w.start / 1000)}–${end}`;
    const price = `${(w.avg * 100).toFixed(1).replace(".", this._decimal())} ct${w.sun >= 0.3 ? " ☀" : ""}`;
    const label = fill(t.window, { hours: String(hours).replace(".", this._decimal()) });
    return [label, when, fill(t.windowPrice, { price })];
  }

  _number(entityId) {
    const state = entityId && this._hass.states[entityId];
    const value = state ? Number(state.state) : NaN;
    return Number.isFinite(value) ? value : null;
  }

  _decimal() {
    return lang(this._hass) === "de" ? "," : ".";
  }

  _kw(kw) {
    const v = Math.abs(kw) < 1 ? `${Math.round(kw * 1000)} W` : `${kw.toFixed(2)} kW`;
    return v.replace(".", this._decimal());
  }

  _money(value, currency) {
    const sign = { EUR: "€", USD: "$", GBP: "£" }[currency || "EUR"] || currency || "€";
    return `${value.toFixed(2).replace(".", this._decimal())} ${sign}`;
  }

  _clock(ts) {
    const tz = this._hass.config && this._hass.config.time_zone;
    return new Intl.DateTimeFormat(lang(this._hass), { hour: "2-digit", minute: "2-digit", timeZone: tz || undefined }).format(new Date(ts * 1000));
  }

  _time(ts) {
    const tz = this._hass.config && this._hass.config.time_zone;
    const when = new Date(ts * 1000);
    const day = new Intl.DateTimeFormat("en-CA", { timeZone: tz || undefined, year: "numeric", month: "2-digit", day: "2-digit" });
    const sameDay = day.format(when) === day.format(new Date());
    const options = { hour: "2-digit", minute: "2-digit", timeZone: tz || undefined, ...(sameDay ? {} : { weekday: "short" }) };
    return new Intl.DateTimeFormat(lang(this._hass), options).format(when);
  }

  // Font size in percent; nothing is added at 100 %.
  _sizeStyle() {
    const s = Math.min(400, Math.max(50, Number(this._config.font_size) || 100));
    return s === 100 ? "" : ` style="font-size:${s}%"`;
  }

  _mono() {
    return this._config.monochrome === true;
  }
}

// Keep the YAML short: options that equal the default are not stored.
const compactConfig = function compactConfig(value) {
  const config = { ...value };
  for (const [key, def] of Object.entries(DEFAULTS)) {
    if (config[key] === def || config[key] === "" || config[key] === undefined) delete config[key];
  }
  return config;
};

class SmartBatteryPlannerFlowCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    const t = TEXT[lang(this._hass)];
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => t[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: compactConfig(ev.detail.value) }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = { ...DEFAULTS, ...this._config };
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { filter: { domain: "sensor", integration: "smart_battery_planner", device_class: "enum" } } } },
      { name: "title", selector: { text: {} } },
      { name: "monochrome", selector: { boolean: {} } },
      { name: "font_size", selector: { number: { min: 50, max: 400, step: 10, mode: "box", unit_of_measurement: "%" } } },
      { name: "window_hours", selector: { number: { min: 0.25, max: 12, step: 0.25, mode: "box", unit_of_measurement: "h" } } },
      { name: "hide_share", selector: { boolean: {} } },
      { name: "hide_details", selector: { boolean: {} } },
    ];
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
  customElements.define(CARD_TYPE, SmartBatteryPlannerFlowCard);
  customElements.define(`${CARD_TYPE}-editor`, SmartBatteryPlannerFlowCardEditor);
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
