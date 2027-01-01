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
const DEFAULTS = { monochrome: false, font_size: 100, hide_background: false, hide_share: false, hide_details: false, show_devices: false, window_hours: 2,
  design: "standard", building: "house", weather: "", show_pv_forecast: false };
const DESIGN_KEYS = ["standard", "tablet", "dark", "simple", "house"];
const DRAWN_HERE = ["standard", "dark"]; // the others live in a file of their own, loaded on demand
const MAX_DEVICES = 4; // more of them are added up in the last one
const HOUR_MS = 3600000;
const WAIT_COST = 0.001; // per hour of waiting, ranking only: of two equal windows the earlier wins
// Layout: the house in the middle, PV above, grid left, battery right; the direct
// connections between the outer nodes curve around the house (control point c).
const NODES = {
  pv: { x: 180, y: 42, r: 34 },
  house: { x: 180, y: 140, r: 40 },
  grid: { x: 48, y: 140, r: 34 },
  battery: { x: 312, y: 140, r: 34 },
};
// Connections: positive power flows from a to b.
const EDGES = [
  { key: "pvHouse", a: "pv", b: "house" },
  { key: "gridHouse", a: "grid", b: "house" },
  { key: "batteryHouse", a: "battery", b: "house" },
  { key: "pvGrid", a: "pv", b: "grid", c: [52, 38] },
  { key: "pvBattery", a: "pv", b: "battery", c: [308, 38] },
  { key: "gridBattery", a: "grid", b: "battery", c: [180, 255] },
];
const COLORS = { pv: "#f4b400", grid: "#5c7cfa", battery: "#2fb36b" };
const DARK_COLORS = { pv: "#ffd23f", grid: "#5da8ff", battery: "#2dffa8" };
const DEVICE_COLORS = { standard: "#e0709a", dark: "#ff6fb5" };
const DEVICE_ROW = { y: 272, r: 26, x: { 1: [180], 2: [120, 240], 3: [80, 180, 280], 4: [48, 136, 224, 312] } };
// States of a weather entity as the house view draws them; anything else counts as clear.
const WEATHER = {
  cloudy: "clouds", windy: "clouds", "windy-variant": "clouds", fog: "fog", rainy: "rain", pouring: "rain", snowy: "snow",
  "snowy-rainy": "snow", lightning: "storm", "lightning-rainy": "storm", hail: "storm",
};

const TEXT = {
  de: {
    name: "Energiefluss",
    description: "Was der Batterieplaner gerade macht und woher der Strom im Haus kommt.",
    actions: { charge: "Lädt aus dem Netz", hold: "Hält die Ladung", discharge: "Versorgt das Haus", feed_in: "Speist Sonnenstrom ein" },
    modes: { recommend_only: "Nur empfehlen", self_consumption: "Eigenverbrauch", force_charge: "Jetzt laden", hold: "Ladung halten", charge_once: "Einmal günstig voll laden" },
    mode: "Modus",
    away: "lange Abwesenheit",
    grid: "Netz",
    pv: "PV",
    battery: "Batterie",
    house: "Haus",
    importing: "Bezug",
    exporting: "Einspeisung",
    charging: "lädt",
    holding: "hält",
    idle: "ruht",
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
    wrongEntity: "liefert keine Plandaten. Bitte in den Karteneinstellungen den Sensor „Aktion“ des Batterieplaners wählen.",
    noPower: "Für den Energiefluss braucht die Integration die Netzleistung (Geräte → Stromzähler).",
    entity: "Batterieplaner (Sensor „Aktion“)",
    title: "Titel",
    monochrome: "Schwarz-Weiß (für E-Ink-Displays)",
    font_size: "Schriftgröße (%)",
    hide_background: "Himmel im Hintergrund ausblenden",
    hide_share: "Anteile „Haus versorgt aus“ ausblenden",
    hide_details: "Preis, Ladestand, nächsten Schritt und Zeitfenster ausblenden",
    show_devices: "Geräte (Wärmepumpe, Wallbox, weitere Großverbraucher, Haushaltsgeräte)",
    deviceModes: { off: "Nicht anzeigen", active: "Einzeln, solange sie Strom brauchen", always: "Immer einzeln", list: "Nur als Textzeile darunter" },
    show_pv_forecast: "Erwarteten Solarstrom für heute und morgen anzeigen",
    pvToday: "Solarstrom heute (Prognose)",
    pvTomorrow: "Solarstrom morgen (Prognose)",
    design: "Design",
    designs: { standard: "Standard", tablet: "Tablet (große Zahlen, wenig Text)", dark: "Dunkel", simple: "Schlicht (Kacheln)", house: "Hausansicht" },
    building: "Gebäude in der Hausansicht",
    buildings: { house: "Haus", flat: "Wohnung mit Balkon" },
    weather: "Wetterdienst für die Hausansicht (ohne Auswahl immer klarer Himmel)",
    rest: { house: "Übriges Haus", flat: "Übrige Wohnung" },
    homes: { house: "Haus", flat: "Wohnung" },
    gridLong: { in: "Netzbezug", out: "Einspeisung" },
    modules: "Solarmodule",
    off: "aus",
    more: "Weitere ({count})",
    producing: "Erzeugung",
    inverters: "Wechselrichter",
    consuming: "Verbraucher",
    until: "bis {time}",
  },
  en: {
    name: "Energy flow",
    description: "What the battery planner is doing right now and where the house gets its power from.",
    actions: { charge: "Charging from the grid", hold: "Holding the charge", discharge: "Supplying the house", feed_in: "Feeding in solar power" },
    modes: { recommend_only: "Recommend only", self_consumption: "Self-consumption", force_charge: "Charge now", hold: "Hold charge", charge_once: "Charge full once" },
    mode: "Mode",
    away: "long absence",
    grid: "Grid",
    pv: "PV",
    battery: "Battery",
    house: "House",
    importing: "import",
    exporting: "export",
    charging: "charging",
    holding: "holding",
    idle: "idle",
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
    wrongEntity: "provides no plan data. Please select the battery planner's \"Action\" sensor in the card settings.",
    noPower: "The energy flow needs the grid power sensor (Devices → grid meter).",
    entity: "Battery planner (“Action” sensor)",
    title: "Title",
    monochrome: "Black and white (for e-ink displays)",
    font_size: "Font size (%)",
    hide_background: "Hide the sky background",
    hide_share: "Hide the \"House supplied by\" shares",
    hide_details: "Hide price, state of charge, next step and time window",
    show_devices: "Devices (heat pump, wallbox, other large consumers, appliances)",
    deviceModes: { off: "Do not show", active: "Separately while they use electricity", always: "Always separately", list: "Only as a line of text below" },
    show_pv_forecast: "Show the expected solar power for today and tomorrow",
    pvToday: "Solar power today (forecast)",
    pvTomorrow: "Solar power tomorrow (forecast)",
    design: "Design",
    designs: { standard: "Standard", tablet: "Tablet (large numbers, little text)", dark: "Dark", simple: "Simple (tiles)", house: "House view" },
    building: "Building in the house view",
    buildings: { house: "House", flat: "Flat with a balcony" },
    weather: "Weather service for the house view (always a clear sky if empty)",
    rest: { house: "Rest of the house", flat: "Rest of the flat" },
    homes: { house: "House", flat: "Flat" },
    gridLong: { in: "Grid import", out: "Grid export" },
    modules: "Solar panels",
    off: "off",
    more: "Others ({count})",
    producing: "Production",
    inverters: "Inverters",
    consuming: "Consumers",
    until: "until {time}",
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
  // Hybrid systems: signed battery power (discharging positive), not in the inverter output.
  const battery = (live.battery || []).length ? (sumKw(hass, live.battery) || 0) * (live.battery_sign || 1) : 0;
  return {
    net: grid - (sumKw(hass, live.export) || 0), // import positive
    hasOut: (live.out || []).length > 0 || (live.battery || []).length > 0,
    out: positive(live.out) + Math.max(0, battery),
    charge: positive(live.charge) + Math.max(0, -battery),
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
  const feedIn = (i) => Number(Array.isArray(fc.fi) ? fc.fi[i] : fc.fi) || 0;
  return fc.t.map((t, i) => {
    const sun = Math.min(1, Math.max(0, Number((fc.ex || [])[i]) || 0));
    const end = (i + 1 < fc.t.length ? fc.t[i + 1] : fc.end) * 1000;
    return { s: t * 1000, e: end, eff: sun * feedIn(i) + (1 - sun) * fc.p[i], sun };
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

// Cheap / medium / expensive compared with the next 24 hours, with the same
// calculation as the "cheap times" card: the rank among the prices, not the distance.
const priceLevel = function priceLevel(fc) {
  if (!fc || !fc.p || !fc.p.length) return null;
  const segs = segments(fc);
  const now = Math.max(Date.now(), segs[0].s);
  const current = segs.find((g) => g.s <= now && g.e > now);
  const prices = segs.filter((g) => g.e > now && g.s < now + 24 * HOUR_MS).map((g) => g.eff).sort((a, b) => a - b);
  if (!current) return null;
  if (prices.length < 3) return "mid";
  const third = (q) => prices[Math.min(prices.length - 1, Math.floor(prices.length * q))];
  if (current.eff <= third(1 / 3)) return "low";
  return current.eff >= third(2 / 3) ? "high" : "mid";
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

// Tablet, Simple and House view come from a second file, loaded once when needed.
let designs = null;
let designsLoading = null;
const loadDesigns = function loadDesigns() {
  const here = new URL(import.meta.url);
  const url = new URL("./smart-battery-planner-flow-designs.js", here);
  url.search = here.search; // the version: browsers load the new file after an update
  designsLoading = designsLoading || import(url.href).then((module) => { designs = module; });
  return designsLoading;
};

// Season of the date, the other way round south of the equator.
const seasonOf = function seasonOf(date, latitude) {
  const index = Math.floor(((date.getMonth() + 1) % 12) / 3);
  return ["winter", "spring", "summer", "autumn"][(index + (Number(latitude) < 0 ? 2 : 0)) % 4];
};

// Day, night and the time around sunrise and sunset, from the sun entity.
const phaseOf = function phaseOf(sun, night) {
  const elevation = sun ? Number(sun.attributes.elevation) : NaN;
  if (!Number.isFinite(elevation)) return night ? "night" : "day";
  if (elevation < -4) return "night";
  if (elevation > 6) return "day";
  return sun.attributes.rising === true ? "dawn" : "dusk";
};

// At most MAX_DEVICES: the largest consumers, the others added up.
const combineDevices = function combineDevices(devices, t) {
  if (devices.length <= MAX_DEVICES) return devices;
  const rank = (d) => (d.kw === null ? (d.on ? IDLE_KW : -1) : d.kw);
  const sorted = [...devices].sort((a, b) => rank(b) - rank(a));
  const rest = sorted.slice(MAX_DEVICES - 1);
  const known = rest.filter((d) => d.kw !== null);
  const kw = known.length ? known.reduce((sum, d) => sum + d.kw, 0) : null;
  return [...sorted.slice(0, MAX_DEVICES - 1), { kind: "more", name: fill(t.more, { count: rest.length }), kw, on: rest.some((d) => d.on), until: null }];
};

const STYLE = `
  ha-card { display: block; padding: 16px; }
  .title { font-size: 1.2em; font-weight: 500; margin-bottom: 6px; }
  .head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; }
  .head .action { font-size: 1.35em; font-weight: 500; }
  .head .mode { font-size: .85em; color: var(--secondary-text-color); }
  svg.flow { display: block; width: 100%; height: auto; margin: 8px 0 4px; color: var(--primary-text-color); }
  svg.flow.night { color: #eef2ff; }
  .flow text { fill: currentColor; font-family: inherit; }
  .flow .value { font-size: 13px; font-weight: 600; }
  .flow .state { font-size: 9.5px; opacity: .8; }
  .flow .big { font-size: 15px; font-weight: 600; }
  .flow .node { fill-opacity: .16; stroke-width: 2.5; }
  .flow.night .node { fill-opacity: .28; }
  .flow .house { fill: var(--card-background-color, #fff); stroke: none; }
  .flow.night .house { fill: #1a2a52; }
  .flow .ring { stroke: var(--divider-color, #ddd); }
  .flow.night .ring { stroke: rgba(255,255,255,.18); }
  .flow .icon, .flow .icon * { stroke: currentColor; stroke-width: 1.8; }
  .flow .icon .solid { fill: currentColor; stroke: none; }
  .flow .track { fill: none; stroke-width: 3; stroke-opacity: .3; stroke-linecap: round; }
  .flow .track.solid { stroke-opacity: 1; stroke-width: 2.5; }
  .flow .dot { filter: drop-shadow(0 0 3px currentColor); }
  .flow .edge { font-size: 10.5px; font-weight: 600; paint-order: stroke; stroke: var(--card-background-color, #fff); stroke-width: 4px; stroke-linejoin: round; }
  .flow.night .edge { stroke: #1a2a52; }
  .flow.dark { color: #eef2ff; }
  .flow.dark .node { fill: #121a30; fill-opacity: 1; filter: drop-shadow(0 0 5px currentColor); }
  .flow.dark .house { fill: #121a30; }
  .flow.dark .ring { stroke: rgba(255,255,255,.18); }
  .flow.dark .edge { stroke: #0b1020; }
  .flow .device { font-size: 11px; font-weight: 600; }
  .flow .device.long { font-size: 9px; }
  .flow .name { font-size: 9.5px; opacity: .85; }
  .part { display: contents; }
  .loading { aspect-ratio: 360 / 300; }
  .share { display: flex; flex-wrap: wrap; justify-content: center; gap: 2px 14px; font-size: .85em; margin-top: 2px; }
  .share .cap { color: var(--secondary-text-color); }
  .share b { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; }
  .devices { display: flex; flex-wrap: wrap; justify-content: center; gap: 2px 14px; font-size: .85em; margin-top: 6px; }
  .devices .cap { color: var(--secondary-text-color); }
  .devices strong { font-weight: 500; }
  .details { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 8px; margin-top: 12px; }
  .details div { font-size: .85em; color: var(--secondary-text-color); }
  .details.pair { grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); }
  .details strong { display: block; font-size: 1.15em; font-weight: 500; color: var(--primary-text-color); }
  .empty { color: var(--secondary-text-color); }
  /* Black and white for e-ink: no color, no gray, no motion. */
  ha-card.mono { --primary-text-color: #000; --secondary-text-color: #000; --divider-color: #000;
    --card-background-color: #fff; --ha-card-background: #fff; --ha-card-box-shadow: none;
    background: #fff; color: #000; box-shadow: none; border: 1px solid #000; }
  .mono .flow .node { fill-opacity: 1; }
  .mono .flow .ring { stroke: #000; stroke-width: 2; }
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
    const parts = this._parts(state, t);
    const frame = this._frame(parts);
    if (frame !== this._key) {
      this._key = frame;
      this._shown = [];
      this.shadowRoot.innerHTML = frame;
    }
    // Only what changed is drawn again: running animations and pictures stay.
    const slots = this.shadowRoot.querySelectorAll(".part");
    parts.forEach((part, i) => {
      if (this._shown[i] === part.html) return;
      this._shown[i] = part.html;
      slots[i].innerHTML = part.html;
    });
  }

  // The card around the parts; layers of a picture lie on top of each other.
  _frame(parts) {
    const title = this._config.title ? `<div class="title">${esc(this._config.title)}</div>` : "";
    const mono = this._mono() ? ' class="mono"' : "";
    const slot = (layer) => parts.filter((p) => p.layer === layer).map(() => '<div class="part"></div>').join("");
    const layers = slot("stage");
    const style = designs ? STYLE + designs.STYLE : STYLE;
    return `<style>${style}</style><ha-card${mono}${this._sizeStyle()}>${title}${slot("top")}${layers ? `<div class="stage">${layers}</div>` : ""}${slot("bottom")}</ha-card>`;
  }

  // The parts from top to bottom: "top", "stage" (layers) and "bottom".
  _parts(state, t) {
    const note = (html) => [{ layer: "top", html: `<div class="empty">${html}</div>` }];
    if (!state) return note(`${esc(t.noEntity)}: ${esc(this._config.entity)}`);
    const fc = state.attributes.forecast;
    if (fc === undefined) return note(`${esc(state.attributes.friendly_name || this._config.entity)} ${esc(t.wrongEntity)}`);
    const live = (fc && fc.live) || {};
    const flows = computeFlows(this._hass, live);
    this._action = state.state;
    const soc = this._number(fc && fc.soc_entity);
    const top = [this._head(state, t)];
    const stage = flows ? this._picture(flows, live, soc, t, top) : [];
    if (!flows) top.push(`<div class="empty">${esc(t.noPower)}</div>`);
    const as = (layer, list) => list.map((html) => ({ layer, html }));
    return [...as("top", top), ...as("stage", stage), ...as("bottom", this._below(flows, fc, live, soc, t))];
  }

  // The lines below the picture, each only if wanted.
  _below(flows, fc, live, soc, t) {
    const wordy = this._design() !== "tablet"; // the tablet design gets by with less text
    return [
      flows && wordy && this._config.hide_share !== true ? this._share(flows, t) : "",
      this._config.show_pv_forecast === true ? this._expected(live, t) : "",
      this._deviceMode() === "list" ? this._devices(live, t) : "",
      wordy && this._config.hide_details !== true ? this._details(fc, live, soc, t) : "",
    ];
  }

  // Black and white always uses the standard drawing.
  _design() {
    const design = this._config.design;
    return this._mono() || !DESIGN_KEYS.includes(design) || this._failed ? "standard" : design;
  }

  // The drawing of the chosen design: added to "top", or returned as layers.
  _picture(flows, live, soc, t, top) {
    const design = this._design();
    const devices = this._pictureDevices(live, t);
    const used = devices.reduce((sum, d) => sum + (d.kw || 0), 0);
    const rest = Math.max(0, flows.house - used);
    if (DRAWN_HERE.includes(design)) {
      top.push(this._diagram(flows, soc, t, devices, rest));
      return [];
    }
    if (!designs) {
      loadDesigns().catch(() => { this._failed = true; }).then(() => this._render());
      top.push('<div class="loading"></div>');
      return [];
    }
    const layers = designs.DESIGNS[design](this._view(flows, live, soc, t, devices, rest));
    if (layers.length > 1) return layers;
    top.push(layers[0]);
    return [];
  }

  // Finished values and texts for the designs of the second file.
  _view(f, live, soc, t, devices, rest) {
    const building = this._config.building === "flat" ? "flat" : "house";
    const hasBattery = f.hasBattery || soc !== null;
    const gridOn = Math.abs(f.net) >= IDLE_KW;
    const home = t[devices.some((d) => d.kw !== null) ? "rest" : "homes"][building];
    const power = this._kw(Math.abs(f.battery));
    const icons = { pv: () => this._sun(0, 0), grid: () => this._pylon(0, 0), battery: () => this._battery(0, 0, soc), house: () => this._house(0, 0) };
    return {
      label: t.share,
      colors: COLORS,
      edges: f.edges,
      still: this._still(),
      icon: (kind, x, y) => (icons[kind] ? icons[kind]() : this._deviceIcon(kind, x, y)),
      pv: { show: f.hasPv, on: f.pv >= IDLE_KW, text: this._kw(f.pv), name: t.pv, long: t.modules },
      grid: { on: gridOn, text: this._kw(Math.abs(f.net)), name: t.grid, state: gridOn ? this._gridState(f.net, t) : "", long: gridOn ? t.gridLong[f.net > 0 ? "in" : "out"] : t.grid },
      battery: {
        show: hasBattery,
        on: Math.abs(f.battery) >= IDLE_KW,
        text: f.hasBattery ? power : "–",
        soc: soc === null ? "" : `${Math.round(soc)} %`,
        name: t.battery,
        state: this._batteryState(f, soc, t),
        short: f.hasBattery ? `${this._batteryWord(f, t)}${Math.abs(f.battery) >= IDLE_KW ? ` ${power}` : ""}` : "",
      },
      house: { text: this._kw(rest), name: home },
      devices: devices.map((d) => ({ kind: d.kind, name: d.name, text: this._deviceText(d, t) })),
      scene: {
        building,
        season: seasonOf(new Date(), this._hass.config && this._hass.config.latitude),
        weather: WEATHER[(this._hass.states[this._config.weather] || {}).state] || "sun",
        phase: phaseOf(this._hass.states["sun.sun"], this._night(f)),
        present: this._present(live, hasBattery),
      },
    };
  }

  // What the house view shows in the picture; the car comes with the wallbox.
  _present(live, hasBattery) {
    const has = (kind) => (live.devices || []).some((d) => d.kind === kind);
    return [hasBattery && "battery", has("heat_pump") && "heatpump", has("wallbox") && "wallbox", has("wallbox") && "car"].filter(Boolean);
  }

  // false, "active", "always" or true (the list below, as in earlier versions).
  _deviceMode() {
    const mode = this._config.show_devices;
    if (mode === true) return "list";
    return ["active", "always", "list"].includes(mode) ? mode : "off";
  }

  // Large consumers and appliances for the picture, at most four.
  _pictureDevices(live, t) {
    const mode = this._deviceMode();
    if (mode !== "active" && mode !== "always") return [];
    const devices = (live.devices || []).filter((d) => !["pv", "inverter"].includes(d.kind)).map((d) => {
      if (d.kind === "appliance") {
        const on = Number(d.end) * 1000 > Date.now();
        return { kind: d.kind, name: d.name, kw: null, on, until: on ? Number(d.end) : null };
      }
      const kw = sumKw(this._hass, d.power);
      return { kind: d.kind, name: d.name, kw: kw === null ? null : Math.max(0, kw), on: kw !== null && kw >= IDLE_KW, until: null };
    });
    return combineDevices(devices.filter((d) => mode === "always" || d.on), t);
  }

  _deviceText(d, t) {
    if (d.kw !== null) return this._kw(d.kw);
    if (d.until) return fill(t.until, { time: this._clock(d.until) });
    return d.kind === "appliance" || d.kind === "more" ? t.off : "–";
  }

  // Expected production of today and tomorrow.
  _expected(live, t) {
    const days = live.pv_days || [];
    const cell = (label, kwh) => (Number.isFinite(kwh) ? `<div>${esc(label)}<strong>${esc(kwh.toFixed(1).replace(".", this._decimal()))} kWh</strong></div>` : "");
    const cells = cell(t.pvToday, days[0]) + cell(t.pvTomorrow, days[1]);
    return cells ? `<div class="details">${cells}</div>` : "";
  }

  _head(state, t) {
    const mode = state.attributes.mode;
    const modeText = mode && mode !== "auto" ? `<span class="mode">${esc(t.mode)}: ${esc(t.modes[mode] || mode)}</span>` : "";
    const awayText = state.attributes.away ? `<span class="mode">🏖 ${esc(t.away)}</span>` : "";
    return `<div class="head"><span class="action">${esc(t.actions[state.state] || state.state)}</span>${modeText}${awayText}</div>`;
  }

  _diagram(f, soc, t, devices, rest) {
    const mono = this._mono();
    const dark = this._design() === "dark";
    const night = !mono && !dark && this._night(f);
    const scene = !mono && !dark && this._config.hide_background !== true;
    const height = devices.length ? 320 : 236;
    const palette = dark ? DARK_COLORS : COLORS;
    const color = (key) => (mono ? "#000" : palette[key]);
    this._crowded = devices.length > 0;
    const show = (key) => (key !== "pv" || f.hasPv) && (key !== "battery" || f.hasBattery || soc !== null);
    const edges = EDGES.filter((e) => show(e.a) && show(e.b) && Math.abs(f.edges[e.key]) >= IDLE_KW)
      .map((e) => this._edge(e, f.edges[e.key], color(e.a === "house" ? e.b : e.a)));
    const n = NODES;
    const nodes = [];
    if (f.hasPv) nodes.push(this._node(n.pv, color("pv"), this._sun(n.pv.x, n.pv.y - 9), this._kw(f.pv), t.pv));
    nodes.push(this._node(n.grid, color("grid"), this._pylon(n.grid.x, n.grid.y - 9), this._kw(Math.abs(f.net)), this._gridState(f.net, t)));
    if (show("battery")) {
      nodes.push(this._node(n.battery, color("battery"), this._battery(n.battery.x, n.battery.y - 9, soc), f.hasBattery ? this._kw(Math.abs(f.battery)) : "–", this._batteryState(f, soc, t)));
    }
    nodes.push(this._houseNode(f, mono, rest, palette));
    const row = this._deviceRow(devices, mono ? "#000" : DEVICE_COLORS[this._design()], t);
    const cls = `flow${night ? " night" : ""}${dark ? " dark" : ""}`;
    const back = dark ? `<rect x="0" y="0" width="360" height="${height}" rx="14" fill="#0b1020"/>` : "";
    return `<svg class="${cls}" viewBox="0 0 360 ${height}" role="img" aria-label="${esc(t.share)}">${this._defs(mono)}
      ${back}${scene ? this._scene(night, height) : ""}${row.lines}${edges.map((e) => e.line).join("")}${row.nodes}${nodes.join("")}${edges.map((e) => e.label).join("")}</svg>`;
  }

  // The devices below the house, each connected to it while it runs.
  _deviceRow(devices, color, t) {
    const { y, r } = DEVICE_ROW;
    const xs = DEVICE_ROW.x[devices.length] || [];
    const fill = this._mono() ? "#fff" : color;
    const lines = devices.filter((d) => d.on).map((d) => {
      const x = xs[devices.indexOf(d)];
      const length = Math.hypot(x - NODES.house.x, y - NODES.house.y);
      const point = (from, distance) => [from.x + ((x - NODES.house.x) * distance) / length, from.y + ((y - NODES.house.y) * distance) / length].map((v) => v.toFixed(1)).join(" ");
      const path = `M${point(NODES.house, NODES.house.r + 9)} L${point({ x, y }, -(r + 2))}`;
      return this._track(path, color, d.kw || 0.1);
    }).join("");
    const nodes = devices.map((d, i) => `<g class="node-g"><circle class="node" cx="${xs[i]}" cy="${y}" r="${r}" fill="${fill}" stroke="${color}" style="color:${color}"/>${this._deviceIcon(d.kind, xs[i], y - 7)}
      <text class="device${this._deviceText(d, t).length > 7 ? " long" : ""}" x="${xs[i]}" y="${y + 15}" text-anchor="middle">${esc(this._deviceText(d, t))}</text>
      <text class="name" x="${xs[i]}" y="${y + r + 13}" text-anchor="middle">${esc(d.name.length > 16 ? `${d.name.slice(0, 15).trim()}…` : d.name)}</text></g>`).join("");
    return { lines, nodes };
  }

  // Day or night for the background: the sun entity, else whether PV produces.
  _night(f) {
    const sun = this._hass.states["sun.sun"];
    if (sun) return sun.state === "below_horizon";
    return !f.hasPv || f.pv < IDLE_KW;
  }

  _defs(mono) {
    const arrow = `<marker id="sbp-arrow" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M0 0 L10 5 L0 10 z" fill="${mono ? "#000" : "context-stroke"}"/></marker>`;
    return `<defs>${arrow}
      <linearGradient id="sbp-day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8ec5ff" stop-opacity=".35"/><stop offset="1" stop-color="#8ec5ff" stop-opacity="0"/></linearGradient>
      <linearGradient id="sbp-night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1b3d"/><stop offset="1" stop-color="#243b6b"/></linearGradient>
      <radialGradient id="sbp-glow"><stop offset="0" stop-color="#ffd54f" stop-opacity=".55"/><stop offset="1" stop-color="#ffd54f" stop-opacity="0"/></radialGradient></defs>`;
  }

  // Soft sky behind the diagram: light by day with a warm glow, dark blue with moon and stars by night.
  _scene(night, height) {
    if (!night) {
      return `<rect x="0" y="0" width="360" height="${height}" rx="14" fill="url(#sbp-day)"/><circle cx="40" cy="34" r="46" fill="url(#sbp-glow)"/>`;
    }
    const stars = [[34, 30], [70, 18], [112, 40], [252, 22], [292, 52], [96, 210], [270, 206]]
      .map(([x, y]) => `<circle cx="${x}" cy="${y}" r="1.2" fill="#fff" opacity=".7"/>`).join("");
    return `<rect x="0" y="0" width="360" height="${height}" rx="14" fill="url(#sbp-night)"/>${stars}
      <path d="M330 18 a14 14 0 1 0 10 24 a11 11 0 1 1 -10 -24 z" fill="#f4f1de" opacity=".9"/>`;
  }

  // One running connection: a faint track, travelling dots (faster with more power) and its value.
  _edge(edge, kw, color) {
    const [a, b] = kw >= 0 ? [NODES[edge.a], NODES[edge.b]] : [NODES[edge.b], NODES[edge.a]];
    const c = edge.c ? { x: edge.c[0], y: edge.c[1] } : null;
    const towards = (node, target) => {
      const dx = target.x - node.x;
      const dy = target.y - node.y;
      const len = Math.hypot(dx, dy) || 1;
      return { x: node.x + (dx * (node.r + 2)) / len, y: node.y + (dy * (node.r + 2)) / len };
    };
    const p = towards(a, c || b);
    const q = towards(b, c || a);
    const fmt = (pt) => `${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`;
    const d = c ? `M${fmt(p)} Q${c.x} ${c.y} ${fmt(q)}` : `M${fmt(p)} L${fmt(q)}`;
    const at = (v) => ({ x: (1 - v) ** 2 * p.x + 2 * v * (1 - v) * c.x + v * v * q.x, y: (1 - v) ** 2 * p.y + 2 * v * (1 - v) * c.y + v * v * q.y });
    let mid = c ? { x: 0.25 * p.x + 0.5 * c.x + 0.25 * q.x, y: 0.25 * p.y + 0.5 * c.y + 0.25 * q.y } : { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 };
    if (edge.key === "gridBattery" && this._crowded) mid = at(a === NODES.grid ? 0.15 : 0.85); // clear of the devices
    // Values sit on curves; next to the short straight lines (clear of dots and arrows).
    let lx = mid.x;
    let ly = mid.y + 4;
    let anchor = "middle";
    if (!c && Math.abs(q.x - p.x) > Math.abs(q.y - p.y)) ly = mid.y - 8;
    else if (!c) [lx, anchor] = [mid.x + 9, "start"];
    const label = `<text class="edge" x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="${anchor}">${esc(this._kw(Math.abs(kw)))}</text>`;
    return { line: this._track(d, color, kw), label };
  }

  // A running line: a faint track with travelling dots, or an arrow without motion.
  _track(d, color, kw) {
    if (this._mono() || this._still()) return `<path class="track solid" d="${d}" stroke="${color}" marker-end="url(#sbp-arrow)"/>`;
    const dur = Math.max(0.8, Math.min(5, 2.2 / Math.sqrt(Math.abs(kw) + 0.05)));
    const dots = [0, 1, 2].map((k) => `<circle class="dot" r="3.6" fill="${color}" style="color:${color}">
      <animateMotion dur="${dur.toFixed(2)}s" begin="-${((k * dur) / 3).toFixed(2)}s" repeatCount="indefinite" path="${d}"/></circle>`).join("");
    return `<path class="track" d="${d}" stroke="${color}"/>${dots}`;
  }

  _still() {
    try {
      return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    } catch (err) {
      return false;
    }
  }

  // A filled circle with its symbol, value and state inside.
  _node(node, color, icon, value, state) {
    const { x, y, r } = node;
    const fill = this._mono() ? "#fff" : color;
    return `<g class="node-g"><circle class="node" cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${color}" style="color:${color}"/>${icon}
      <text class="value" x="${x}" y="${y + 13}" text-anchor="middle">${esc(value)}</text>
      <text class="state" x="${x}" y="${y + 25}" text-anchor="middle">${esc(state)}</text></g>`;
  }

  // The house: consumption inside, its ring colored by where the power comes from.
  _houseNode(f, mono, rest, palette) {
    const h = NODES.house;
    const ringR = h.r + 4;
    const circumference = 2 * Math.PI * ringR;
    const shares = supplyShares(f.sources);
    let offset = 0;
    const segments = !shares || mono ? "" : ["pv", "battery", "grid"].filter((k) => shares[k] > 0.005).map((k) => {
      const len = shares[k] * circumference;
      const seg = `<circle cx="${h.x}" cy="${h.y}" r="${ringR}" fill="none" stroke="${palette[k]}" stroke-width="6"
        stroke-dasharray="${len.toFixed(1)} ${circumference.toFixed(1)}" stroke-dashoffset="${(-offset).toFixed(1)}" transform="rotate(-90 ${h.x} ${h.y})"/>`;
      offset += len;
      return seg;
    }).join("");
    return `<circle class="ring" cx="${h.x}" cy="${h.y}" r="${ringR}" fill="none" stroke-width="6"/>${segments}
      <circle class="house" cx="${h.x}" cy="${h.y}" r="${h.r}"/>${this._house(h.x, h.y - 12)}
      <text class="big" x="${h.x}" y="${h.y + 20}" text-anchor="middle">${esc(this._kw(rest))}</text>`;
  }

  // Simple drawn icons (no icon font inside SVG); they take the text color.
  _sun(x, y) {
    const rays = [0, 45, 90, 135, 180, 225, 270, 315].map((a) => {
      const r = (a * Math.PI) / 180;
      return `M${(x + Math.cos(r) * 8).toFixed(1)} ${(y + Math.sin(r) * 8).toFixed(1)} L${(x + Math.cos(r) * 11).toFixed(1)} ${(y + Math.sin(r) * 11).toFixed(1)}`;
    }).join(" ");
    return `<g class="icon"><circle cx="${x}" cy="${y}" r="5" fill="none"/><path d="${rays}" stroke-linecap="round"/></g>`;
  }

  _pylon(x, y) {
    return `<path class="icon" d="M${x - 7} ${y + 10} L${x} ${y - 10} L${x + 7} ${y + 10} M${x - 9} ${y - 4} L${x + 9} ${y - 4} M${x - 5} ${y + 2} L${x + 5} ${y + 2}"
      fill="none" stroke-linejoin="round" stroke-linecap="round"/>`;
  }

  _battery(x, y, soc) {
    const level = soc === null ? 0 : Math.max(0, Math.min(100, soc)) / 100;
    const h = 15 * level;
    return `<g class="icon"><rect x="${x - 6}" y="${y - 9}" width="12" height="19" rx="2" fill="none"/>
      <rect x="${x - 3}" y="${y - 11.5}" width="6" height="2.5" class="solid"/>
      <rect x="${x - 4}" y="${(y + 8 - h).toFixed(1)}" width="8" height="${h.toFixed(1)}" class="solid"/></g>`;
  }

  _house(x, y) {
    return `<path class="icon" d="M${x - 11} ${y - 1} L${x} ${y - 11} L${x + 11} ${y - 1} M${x - 8} ${y - 4} L${x - 8} ${y + 9} L${x + 8} ${y + 9} L${x + 8} ${y - 4}"
      fill="none" stroke-linejoin="round" stroke-linecap="round"/>`;
  }

  _deviceIcon(kind, x, y) {
    const shapes = {
      heat_pump: `<rect x="-10" y="-8" width="20" height="16" rx="2"/><circle cx="-2" cy="0" r="5"/><path d="M-2 -5v10M-7 0h10M6 -4v8"/>`,
      wallbox: `<path d="M-10 5v-5l3 -1l3 -5h7l4 5l3 1v5zM-6 -1h10"/><circle cx="-5" cy="5" r="2"/><circle cx="5" cy="5" r="2"/>`,
      appliance: `<rect x="-8" y="-9" width="16" height="18" rx="2"/><circle cx="0" cy="2" r="4.6"/><path d="M-5 -6h3"/>`,
      more: `<circle cx="-7" cy="0" r="1.5"/><circle cx="0" cy="0" r="1.5"/><circle cx="7" cy="0" r="1.5"/>`,
    };
    const plug = `<path d="M-4 -9v5M4 -9v5M-7 -4h14v3a7 7 0 0 1 -14 0zM0 6v4"/>`;
    return `<g class="icon" transform="translate(${x} ${y})" fill="none" stroke-linecap="round" stroke-linejoin="round">${shapes[kind] || plug}</g>`;
  }

  _gridState(net, t) {
    if (Math.abs(net) < IDLE_KW) return t.grid;
    return net > 0 ? t.importing : t.exporting;
  }

  _batteryState(f, soc, t) {
    const pct = soc === null ? "" : `${Math.round(soc)} % · `;
    if (!f.hasBattery) return soc === null ? t.battery : `${Math.round(soc)} %`;
    return `${pct}${this._batteryWord(f, t)}`;
  }

  _batteryWord(f, t) {
    if (Math.abs(f.battery) < IDLE_KW) return this._action === "hold" ? t.holding : t.idle;
    return f.battery > 0 ? t.discharging : t.charging;
  }

  // Where the house gets its power from, as a legend to the colored ring.
  _share(f, t) {
    const shares = supplyShares(f.sources);
    if (!shares) return "";
    const mono = this._mono();
    const keys = ["pv", "battery", "grid"].filter((k) => shares[k] > 0.005);
    const pct = wholePercents(keys.map((k) => shares[k]));
    const names = { pv: t.pv, battery: t.battery, grid: t.grid };
    const dot = (k) => (mono ? "" : `<b style="background:${COLORS[k]}"></b>`);
    const legend = keys.map((k, i) => `<span>${dot(k)}${esc(names[k])} ${pct[i]} %</span>`).join("");
    return `<div class="share"><span class="cap">${esc(t.share)}:</span>${legend}</div>`;
  }

  // The single devices: what produces, what is switched on in the house.
  _devices(live, t) {
    const row = (caption, devices) => (devices.length ? `<div class="devices"><span class="cap">${esc(caption)}:</span>${devices.join("")}</div>` : "");
    const chip = (name, value) => `<span>${esc(name)} <strong>${esc(value)}</strong></span>`;
    const powered = (kinds, idle) => (live.devices || []).filter((d) => kinds.includes(d.kind))
      .map((d) => ({ name: d.name, kw: sumKw(this._hass, d.power) }))
      .filter((d) => idle || d.kw === null || Math.abs(d.kw) >= IDLE_KW)
      .map((d) => chip(d.name, d.kw === null ? "–" : this._kw(Math.max(0, d.kw))));
    const running = (live.devices || []).filter((d) => d.kind === "appliance" && Number(d.end) * 1000 > Date.now())
      .map((d) => chip(d.name, fill(t.until, { time: this._clock(Number(d.end)) })));
    return row(t.producing, powered(["pv"], true)) + row(t.inverters, powered(["inverter"], true))
      + row(t.consuming, [...powered(["heat_pump", "wallbox", "other"], false), ...running]);
  }

  _details(fc, live, soc, t) {
    const items = [];
    const price = this._number(live.price);
    if (price !== null) {
      const level = priceLevel(fc);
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
    if (key === "show_devices" && config[key] === "off") config[key] = false;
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
    const data = { ...DEFAULTS, ...this._config };
    this._form.data = { ...data, show_devices: { true: "list", false: "off" }[String(data.show_devices)] || data.show_devices };
    const design = data.monochrome === true ? "standard" : data.design;
    const choice = (name, labels) => ({ name, selector: { select: { mode: "dropdown", options: Object.entries(labels).map(([value, label]) => ({ value, label })) } } });
    const house = [choice("building", t.buildings), { name: "weather", selector: { entity: { filter: { domain: "weather" } } } }];
    const wordy = [{ name: "hide_share", selector: { boolean: {} } }, { name: "hide_details", selector: { boolean: {} } }];
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { filter: { domain: "sensor", integration: "smart_battery_planner", device_class: "enum" } } } },
      { name: "title", selector: { text: {} } },
      choice("design", t.designs),
      ...(design === "house" ? house : []),
      choice("show_devices", t.deviceModes),
      { name: "show_pv_forecast", selector: { boolean: {} } },
      { name: "monochrome", selector: { boolean: {} } },
      { name: "font_size", selector: { number: { min: 50, max: 400, step: 10, mode: "box", unit_of_measurement: "%" } } },
      { name: "window_hours", selector: { number: { min: 0.25, max: 12, step: 0.25, mode: "box", unit_of_measurement: "h" } } },
      ...(design === "standard" ? [{ name: "hide_background", selector: { boolean: {} } }] : []),
      ...(design === "tablet" ? [] : wordy),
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
